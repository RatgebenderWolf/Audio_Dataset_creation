"""Export: Einzel-Takes zu Gesprächen zusammensetzen + Labels erzeugen.

Pro Szenario × Besetzung × Variante entstehen zwei zeitgleiche Spuren
(Mikrofon und Funk/SDR) mit **identischen** Labels::

    export/<szenario>/<besetzung>/<variante>/
        <szenario>_<besetzung>_<variante>_mic.wav
        <szenario>_<besetzung>_<variante>_sdr.wav
        labels.csv            start;end;nr;funkverkehr;…;text
        labels.json           Labels + Metadaten (Sprecher, Takes, Parameter)
        labels_audacity.txt   in Audacity: Datei → Importieren → Textmarken
        funkverkehre/         (optional) jedes Gespräch einzeln
        segments/             (optional) jeder Funkspruch einzeln + manifest.jsonl

Ablauf je Funkspruch: aktiven Take laden, Sprache per VAD finden, Rand
(``EXPORT_MARGIN_*``) anhängen, Funkspur mit dem gemessenen Versatz
ausrichten und außerhalb des Trägers stummschalten (wie der Squelch eines
echten Funkgeräts). Zwischen den Sprüchen liegt eine zufällige, aber per
Seed reproduzierbare Pause.

Aufruf (Beispiele)::

    python -m funkdataset.export                         # alles, 16 kHz
    python -m funkdataset.export --scenario hochwasser_donau --variant std
    python -m funkdataset.export --rate 48000 --per-funkverkehr --segments
"""

from __future__ import annotations

import argparse
import json
import sys
import zlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from . import __version__, config, qc, texts
from .dataset.people import Cast, Speaker
from .dataset.scenario import Line, Scenario
from .dataset.store import SUFFIX_IQ25K, SUFFIX_MIC, SUFFIX_SDR, Dataset, Take
from .dataset.tables import write_table


class ExportError(Exception):
    pass


@dataclass
class Segment:
    line: Line
    speaker: str
    take: Take
    mic: np.ndarray
    sdr: np.ndarray
    warnings: list[str]


# ---------------------------------------------------------------------------
# Einzelner Funkspruch
# ---------------------------------------------------------------------------
def _gate(x: np.ndarray, mask: np.ndarray, rate: int) -> np.ndarray:
    """Stummschalten außerhalb ``mask`` mit kurzen Blenden (kein Knacken)."""
    n = max(1, int(config.EXPORT_FADE_SECONDS * rate))
    win = np.hanning(2 * n + 1)
    win /= win.sum()
    smooth = np.convolve(mask.astype(np.float64), win, mode="same")
    return x * smooth


def _fade(x: np.ndarray, rate: int) -> np.ndarray:
    n = min(len(x) // 2, int(config.EXPORT_FADE_SECONDS * rate))
    if n > 0:
        ramp = np.linspace(0.0, 1.0, n)
        x = x.copy()
        x[:n] *= ramp
        x[-n:] *= ramp[::-1]
    return x


def _cut(x: np.ndarray, rate: int, start_s: float, end_s: float) -> np.ndarray:
    """Ausschnitt [start, end) in Sekunden; außerhalb der Daten wird mit 0 aufgefüllt."""
    a, b = int(round(start_s * rate)), int(round(end_s * rate))
    out = np.zeros(max(0, b - a))
    lo, hi = max(a, 0), min(b, len(x))
    if hi > lo:
        out[lo - a: hi - a] = x[lo:hi]
    return out


def build_segment(take: Take, line: Line, rate: int, sdr_squelch: bool = True) -> Segment:
    warnings: list[str] = []
    audio = qc.load_take_audio(take.path(SUFFIX_MIC), take.path(SUFFIX_SDR), take.path(SUFFIX_IQ25K))
    q = take.meta.get("qc", {})
    squelch_db = take.meta.get("sdr", {}).get("squelch_db", config.SQUELCH_DEFAULT_DB)
    if q.get("speech_start_s") is None or "sdr_offset_s" not in q:
        q = qc.analyze(audio, squelch_db)
    mic_dur = audio.mic.size / audio.mic_rate

    if q.get("speech_start_s") is None:
        warnings.append(f"{take.base}: keine Sprache erkannt – ganzer Take verwendet.")
        s0, s1 = 0.0, mic_dur
    else:
        s0, s1 = q["speech_start_s"], q["speech_end_s"]
    a = max(0.0, s0 - config.EXPORT_MARGIN_BEFORE)
    b = min(mic_dur, s1 + config.EXPORT_MARGIN_AFTER)

    offset = q.get("sdr_offset_s")
    if offset is None:
        offset = 0.0
        warnings.append(f"{take.base}: Versatz Mikro/Funk unbekannt – 0 angenommen.")
    if take.meta.get("text", line.text) != line.text:
        warnings.append(f"{take.base}: {texts.QC_TEXT_CHANGED}")

    sdr = audio.sdr
    if sdr_squelch:
        mask, _ = qc.detect_carrier(audio.iq25k, squelch_db)
        sdr = _gate(sdr, qc.mask_to_samples(mask, sdr.size, audio.sdr_rate), audio.sdr_rate)

    mic_seg = qc.resample(_cut(audio.mic, audio.mic_rate, a, b), audio.mic_rate, rate)
    sdr_seg = qc.resample(_cut(sdr, audio.sdr_rate, a + offset, b + offset), audio.sdr_rate, rate)
    n = len(mic_seg)
    sdr_seg = np.pad(sdr_seg, (0, max(0, n - len(sdr_seg))))[:n]
    return Segment(line, take.speaker, take, _fade(mic_seg, rate), _fade(sdr_seg, rate), warnings)


# ---------------------------------------------------------------------------
# Montage
# ---------------------------------------------------------------------------
def _rng(*parts: str) -> np.random.Generator:
    return np.random.default_rng(zlib.crc32("|".join(parts).encode("utf-8")))


def assemble(segments: list[Segment], rate: int, rng: np.random.Generator,
             pause_min: float, pause_max: float) -> tuple[np.ndarray, np.ndarray, list[tuple[float, float]]]:
    """Segmente mit Pausen aneinanderreihen. Rückgabe: (mic, sdr, [(start, end)])."""
    lead = int(config.EXPORT_LEAD_SECONDS * rate)
    pauses = [int(rng.uniform(pause_min, pause_max) * rate) for _ in segments[1:]]
    total = 2 * lead + sum(len(s.mic) for s in segments) + sum(pauses)
    mic = np.zeros(total)
    sdr = np.zeros(total)
    spans = []
    pos = lead
    for i, seg in enumerate(segments):
        if i > 0:
            pos += pauses[i - 1]
        n = len(seg.mic)
        mic[pos: pos + n] = seg.mic
        sdr[pos: pos + n] = seg.sdr
        spans.append((pos / rate, (pos + n) / rate))
        pos += n
    return mic, sdr, spans


def _write_outputs(out_dir: Path, stem: str, mic: np.ndarray, sdr: np.ndarray, rate: int,
                   segments: list[Segment], spans: list[tuple[float, float]],
                   speakers: dict[str, Speaker], header: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    peak = max(np.max(np.abs(mic)) if mic.size else 0, np.max(np.abs(sdr)) if sdr.size else 0)
    if peak > 1.0:   # nur bei Übersteuerung herunterskalieren, sonst Pegel unverändert
        mic, sdr = mic / peak, sdr / peak
    sf.write(str(out_dir / f"{stem}_mic.wav"), mic.astype(np.float32), rate, subtype="PCM_16")
    sf.write(str(out_dir / f"{stem}_sdr.wav"), sdr.astype(np.float32), rate, subtype="PCM_16")

    labels = []
    for seg, (start, end) in zip(segments, spans):
        spk = speakers.get(seg.speaker, Speaker(seg.speaker))
        labels.append({
            "start": round(start, 3), "end": round(end, 3),
            "nr": seg.line.nr, "funkverkehr": seg.line.funkverkehr, "phase": seg.line.phase,
            "funkstelle": seg.line.funkstelle, "rolle": seg.line.rolle,
            "speaker": seg.speaker, "geschlecht": spk.geschlecht,
            "altersgruppe": spk.altersgruppe, "dialektregion": spk.dialektregion,
            "text": seg.line.text, "take": seg.take.base,
        })
    cols = ["start", "end", "nr", "funkverkehr", "phase", "funkstelle", "rolle",
            "speaker", "dialektregion", "text", "take"]
    write_table(out_dir / "labels.csv", cols,
                [[f"{l[c]:.3f}" if c in ("start", "end") else str(l[c]) for c in cols] for l in labels])
    with open(out_dir / "labels_audacity.txt", "w", encoding="utf-8") as f:
        for l in labels:
            f.write(f"{l['start']:.3f}\t{l['end']:.3f}\t[{l['nr']}] {l['funkstelle']}: {l['text']}\n")
    meta = dict(header, audio={"mic": f"{stem}_mic.wav", "sdr": f"{stem}_sdr.wav", "rate": rate,
                               "duration_s": round(len(mic) / rate, 3)},
                segments=labels)
    with open(out_dir / "labels.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


def export_one(ds: Dataset, scenario: Scenario, cast: Cast, variant: str, rate: int,
               seed: int, pause_min: float, pause_max: float, allow_missing: bool,
               per_funkverkehr: bool, segments_out: bool, sdr_squelch: bool,
               log=print) -> list[str]:
    """Exportiert ein Szenario × Besetzung × Variante. Rückgabe: Warnungen."""
    warnings: list[str] = []
    missing: list[str] = []
    segments: list[Segment] = []
    takes_cache: dict[str, dict[str, list[Take]]] = {}
    for line in scenario.lines:
        speaker = cast.roles.get(line.rolle)
        if speaker is None:
            missing.append(f"Nr. {line.nr}: Rolle „{line.rolle}“ ohne Sprecher")
            continue
        if speaker not in takes_cache:
            takes_cache[speaker] = ds.list_takes(scenario.id, speaker, variant)
        take = Dataset.active_take(takes_cache[speaker].get(line.nr, []))
        if take is None:
            missing.append(f"Nr. {line.nr} ({line.funkstelle}, {speaker})")
            continue
        if take.qc_status == "error":
            warnings.append(f"{take.base}: QC-Fehler – {'; '.join(take.meta['qc'].get('messages', []))}")
        seg = build_segment(take, line, rate, sdr_squelch)
        warnings += seg.warnings
        segments.append(seg)

    if missing and not allow_missing:
        raise ExportError(
            f"{scenario.id}/{cast.id}/{variant}: {len(missing)} Funksprüche fehlen:\n  "
            + "\n  ".join(missing)
            + "\n(mit --allow-missing trotzdem exportieren)"
        )
    warnings += [f"fehlt: {m}" for m in missing]
    if not segments:
        raise ExportError(f"{scenario.id}/{cast.id}/{variant}: keine Aufnahmen vorhanden.")

    out_dir = ds.export_dir / scenario.id / cast.id / variant
    stem = f"{scenario.id}_{cast.id}_{variant}"
    header = {
        "software": f"funkdataset {__version__}",
        "created": datetime.now().isoformat(timespec="seconds"),
        "scenario": scenario.id, "cast": cast.id, "variant": variant,
        "variant_name": texts.VARIANT_NAMES.get(variant, variant),
        "label_language": "de (Hochdeutsch, Wortlaut des Skripts)",
        "params": {"seed": seed, "pause_min_s": pause_min, "pause_max_s": pause_max,
                   "margin_before_s": config.EXPORT_MARGIN_BEFORE,
                   "margin_after_s": config.EXPORT_MARGIN_AFTER,
                   "sdr_squelch": sdr_squelch},
        "speakers": {s: ds.speakers.get(s, Speaker(s)).as_dict() for s in cast.speakers},
        "warnings": warnings,
    }

    mic, sdr, spans = assemble(segments, rate, _rng(str(seed), scenario.id, cast.id, variant),
                               pause_min, pause_max)
    _write_outputs(out_dir, stem, mic, sdr, rate, segments, spans, ds.speakers, header)
    log(f"✔ {out_dir}  ({len(segments)} Sprüche, {len(mic) / rate:.1f} s)")

    if per_funkverkehr:
        groups: dict[str, list[Segment]] = {}
        for seg in segments:
            groups.setdefault(seg.line.funkverkehr, []).append(seg)
        for fv, segs in groups.items():
            m, s, sp = assemble(segs, rate, _rng(str(seed), scenario.id, cast.id, variant, fv),
                                pause_min, pause_max)
            _write_outputs(out_dir / "funkverkehre" / fv, f"{stem}_{fv}", m, s, rate, segs, sp,
                           ds.speakers, dict(header, funkverkehr=fv))
        log(f"  + {len(groups)} Funkverkehre einzeln")

    if segments_out:
        seg_dir = out_dir / "segments"
        seg_dir.mkdir(parents=True, exist_ok=True)
        with open(seg_dir / "manifest.jsonl", "w", encoding="utf-8") as f:
            for seg in segments:
                for source, data in (("mic", seg.mic), ("sdr", seg.sdr)):
                    name = f"{stem}_{seg.line.nr}_{source}.wav"
                    sf.write(str(seg_dir / name), np.clip(data, -1, 1).astype(np.float32),
                             rate, subtype="PCM_16")
                    f.write(json.dumps({
                        "audio_filepath": name, "source": source,
                        "duration": round(len(data) / rate, 3), "text": seg.line.text,
                        "nr": seg.line.nr, "speaker": seg.speaker, "variant": variant,
                        "funkstelle": seg.line.funkstelle, "take": seg.take.base,
                    }, ensure_ascii=False) + "\n")
        log(f"  + {len(segments)} Einzelsegmente")
    return warnings


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    from .settings import Settings

    p = argparse.ArgumentParser(description="Gespräche zusammensetzen und Labels erzeugen.")
    p.add_argument("--dataset", type=Path, help="Datensatz-Ordner (Standard: zuletzt im Tool verwendet)")
    p.add_argument("--scenario", nargs="*", help="Szenario-IDs (Standard: alle)")
    p.add_argument("--cast", nargs="*", help="Besetzungen (Standard: alle)")
    p.add_argument("--variant", nargs="*", choices=config.VARIANTS, help="Varianten (Standard: beide)")
    p.add_argument("--rate", type=int, default=config.EXPORT_RATE, help="Samplerate (Standard 16000)")
    p.add_argument("--seed", type=int, default=config.EXPORT_SEED)
    p.add_argument("--pause-min", type=float, default=config.EXPORT_PAUSE_MIN)
    p.add_argument("--pause-max", type=float, default=config.EXPORT_PAUSE_MAX)
    p.add_argument("--allow-missing", action="store_true", help="fehlende Sprüche überspringen")
    p.add_argument("--per-funkverkehr", action="store_true", help="zusätzlich jedes Gespräch einzeln")
    p.add_argument("--segments", action="store_true", help="zusätzlich jeden Spruch einzeln")
    p.add_argument("--no-sdr-squelch", action="store_true",
                   help="Funkspur nicht außerhalb des Trägers stummschalten")
    args = p.parse_args(argv)

    root = args.dataset or Path(Settings().get("dataset_dir"))
    ds = Dataset(root.expanduser())
    ds.reload()
    for err in ds.errors:
        print(f"⚠ {err}", file=sys.stderr)

    failures = 0
    jobs = 0
    for sid, scenario in sorted(ds.scenarios.items()):
        if args.scenario and sid not in args.scenario:
            continue
        for cast in ds.casts_for(sid):
            if args.cast and cast.id not in args.cast:
                continue
            for variant in args.variant or config.VARIANTS:
                jobs += 1
                try:
                    warns = export_one(ds, scenario, cast, variant, args.rate, args.seed,
                                       args.pause_min, args.pause_max, args.allow_missing,
                                       args.per_funkverkehr, args.segments, not args.no_sdr_squelch)
                    for w in warns:
                        print(f"  ⚠ {w}")
                except ExportError as exc:
                    failures += 1
                    print(f"✗ {exc}", file=sys.stderr)
    if jobs == 0:
        print("Nichts zu exportieren (Szenario/Besetzung in casts.csv vorhanden?).", file=sys.stderr)
        return 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
