"""End-to-End mit simulierten Geräten (läuft in Echtzeit, ~15 s).

Aufnahme zweier Sprecher -> Wiederholung -> Verwerfen -> Export mit Labels.
"""

from __future__ import annotations

import json
import time

import numpy as np
import pytest
import soundfile as sf

from funkdataset.capture.mic_capture import MicCapture
from funkdataset.capture.mock import MockMicInput, MockSdrSource, MockWorld
from funkdataset.capture.sdr_capture import SdrCapture
from funkdataset.dataset.store import Dataset
from funkdataset.export import main as export_main
from funkdataset.session import RecordingSession

SCENARIO = """nr;phase;funkstelle;text
01;P1;Florian Melk;Tank Marbach von Florian Melk — kommen.
02;P1;Tank Marbach;Hier Tank Marbach — kommen.
03;P1;Florian Melk;Hier Florian Melk — verstanden — ende.
"""


@pytest.fixture(scope="module")
def rig():
    world = MockWorld()
    mic = MicCapture(MockMicInput(world))
    sdr = SdrCapture(MockSdrSource(world))
    sdr.open(446_006_250, False, 20.0, -40.0)
    mic.open()
    yield world, mic, sdr
    mic.close()
    sdr.close()


def _record(session, world, ds, line, speaker, variant="std"):
    """Aufnahme so starten, dass ein kompletter Mock-„Funkspruch“ enthalten ist."""
    phase = (time.monotonic() - world.epoch) % world.cycle
    time.sleep((world.cycle - phase + 0.1) % world.cycle)
    session.start("uebung", line, speaker, variant, "A")
    time.sleep(3.2)
    return session.stop()


def test_record_and_export(tmp_path, rig):
    world, mic, sdr = rig
    ds = Dataset(tmp_path)
    ds.ensure_layout()
    (ds.scenarios_dir / "uebung.csv").write_text(SCENARIO, encoding="utf-8")
    ds.speakers_path.write_text("sprecher;dialektregion\nS01;Mostviertel\nS02;Waldviertel\n",
                                encoding="utf-8")
    ds.casts_path.write_text("szenario;besetzung;rolle;sprecher\n"
                             "uebung;A;Florian Melk;S01\nuebung;A;Tank Marbach;S02\n",
                             encoding="utf-8")
    ds.reload()
    assert not ds.errors
    sc = ds.scenarios["uebung"]
    session = RecordingSession(ds, mic, sdr, channel=1)

    t1 = _record(session, world, ds, sc.line("01"), "S01")
    assert t1.number == 1
    assert t1.qc_status == "ok", t1.meta["qc"]
    assert t1.meta["qc"]["sdr_offset_s"] == pytest.approx(world.radio_latency, abs=0.03)
    for suffix in (".mic.wav", ".sdr.wav", ".iq25k.cf32", ".iq250k.cu8", ".json"):
        assert t1.path(suffix).exists()

    # Wiederholung -> neuer Take, alter bleibt erhalten
    t2 = _record(session, world, ds, sc.line("01"), "S01")
    assert t2.number == 2 and t1.path(".mic.wav").exists()
    takes = ds.takes_for_line("uebung", "01", "S01", "std")
    assert Dataset.active_take(takes).number == 2
    takes[-1].set_rejected(True)
    takes = ds.takes_for_line("uebung", "01", "S01", "std")
    assert Dataset.active_take(takes).number == 1

    _record(session, world, ds, sc.line("02"), "S02")
    _record(session, world, ds, sc.line("03"), "S01")

    assert export_main(["--dataset", str(tmp_path), "--variant", "std",
                        "--per-funkverkehr", "--segments"]) == 0
    out = tmp_path / "export" / "uebung" / "A" / "std"
    mic_wav, rate = sf.read(str(out / "uebung_A_std_mic.wav"))
    sdr_wav, rate2 = sf.read(str(out / "uebung_A_std_sdr.wav"))
    assert rate == rate2 == 16_000 and len(mic_wav) == len(sdr_wav)

    labels = json.loads((out / "labels.json").read_text(encoding="utf-8"))
    segs = labels["segments"]
    assert [s["nr"] for s in segs] == ["01", "02", "03"]
    assert [s["speaker"] for s in segs] == ["S01", "S02", "S01"]
    assert segs[0]["take"].endswith("_t01")      # t02 wurde verworfen
    assert segs[1]["dialektregion"] == "Waldviertel"
    for a, b in zip(segs, segs[1:]):
        assert 0.5 <= b["start"] - a["end"] <= 2.0 + 1e-3
    # In jedem Label-Bereich ist auf beiden Spuren Signal, in den Pausen nicht.
    for s in segs:
        i, j = int(s["start"] * rate), int(s["end"] * rate)
        assert np.sqrt(np.mean(mic_wav[i:j] ** 2)) > 0.01
        assert np.sqrt(np.mean(sdr_wav[i:j] ** 2)) > 0.01
    gap = mic_wav[int(segs[0]["end"] * rate) + 10: int(segs[1]["start"] * rate) - 10]
    assert np.max(np.abs(gap)) == 0.0
    assert (out / "labels_audacity.txt").read_text(encoding="utf-8").count("\n") == 3
    assert (out / "funkverkehre" / "FV01" / "uebung_A_std_FV01_mic.wav").exists()
    assert len((out / "segments" / "manifest.jsonl").read_text().splitlines()) == 6

    # Dialekt fehlt komplett -> Export schlägt (ohne --allow-missing) fehl
    assert export_main(["--dataset", str(tmp_path), "--variant", "dial"]) == 1
