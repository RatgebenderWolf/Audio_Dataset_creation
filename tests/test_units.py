"""Unit-Tests ohne Echtzeit: Tabellen, Szenarien, StreamRecorder, QC."""

from __future__ import annotations

import numpy as np
import pytest

from funkdataset import config, qc
from funkdataset.capture.stream_recorder import Block, StreamRecorder
from funkdataset.dataset.people import check_cast, load_casts, load_speakers
from funkdataset.dataset.scenario import load_scenario
from funkdataset.dataset.tables import TableError
from funkdataset.dsp.demod import cu8_to_iq, iq_to_cu8

SCENARIO = """nr;phase;funkverkehr;funkstelle;rolle;text;hinweis
01;P1;;Florian Melk;;Kommando Marbach von Florian Melk — kommen.;
02;P1;;Kommando Marbach;;Hier Kommando Marbach — kommen.;
03;P1;;Florian Melk;;Hier Florian Melk — verstanden — ende.;
04;P2;;Einsatzleitung Marbach;Kommando Marbach;Florian Melk von Einsatzleitung Marbach — kommen.;Rufzeichen gewechselt
05;P2;;Florian Melk;;Hier Florian Melk — verstanden — ende.;
"""


@pytest.fixture
def scenario_file(tmp_path):
    p = tmp_path / "test_szenario.csv"
    p.write_text(SCENARIO, encoding="utf-8")
    return p


def test_scenario_loading_and_auto_funkverkehr(scenario_file):
    sc = load_scenario(scenario_file)
    assert sc.id == "test_szenario"
    assert [l.nr for l in sc.lines] == ["01", "02", "03", "04", "05"]
    assert [l.funkverkehr for l in sc.lines] == ["FV01", "FV01", "FV01", "FV02", "FV02"]
    assert sc.roles() == ["Florian Melk", "Kommando Marbach"]
    assert sc.line("04").rolle == "Kommando Marbach"
    assert sc.line("04").funkstelle == "Einsatzleitung Marbach"


def test_auto_funkverkehr_sammelruf_quittungen(tmp_path):
    p = tmp_path / "sammelruf.csv"
    p.write_text(
        "nr;funkstelle;text\n"
        "01;Einsatzleitung Leiben;Alle Funkstellen von Einsatzleitung Leiben — Durchsage — ende.\n"
        "02;Pumpe Lehen;Hier Pumpe Lehen — verstanden — ende.\n"
        "03;Tank Leiben;Hier Tank Leiben — verstanden — ende.\n"
        "04;Florian Melk;Tank Leiben von Florian Melk — kommen.\n"
        "05;Tank Leiben;Hier Tank Leiben — kommen.\n", encoding="utf-8")
    sc = load_scenario(p)
    assert [l.funkverkehr for l in sc.lines] == ["FV01", "FV01", "FV01", "FV02", "FV02"]


def test_scenario_comma_separated_with_bom(tmp_path):
    p = tmp_path / "komma.csv"
    p.write_text("﻿Nr,Funkstelle,Funkspruch\n1,A,Hallo kommen.\n2,B,Hier B ende.\n",
                 encoding="utf-8")
    sc = load_scenario(p)
    assert [l.text for l in sc.lines] == ["Hallo kommen.", "Hier B ende."]


def test_scenario_errors(tmp_path):
    p = tmp_path / "dup.csv"
    p.write_text("nr;funkstelle;text\n1;A;x\n1;B;y\n", encoding="utf-8")
    with pytest.raises(TableError, match="doppelt"):
        load_scenario(p)
    bad = tmp_path / "mit leerzeichen.csv"
    bad.write_text("nr;funkstelle;text\n1;A;x\n", encoding="utf-8")
    with pytest.raises(TableError, match="Dateiname"):
        load_scenario(bad)


def test_casts_and_check(tmp_path, scenario_file):
    sc = load_scenario(scenario_file)
    (tmp_path / "speakers.csv").write_text("sprecher;dialektregion\nS01;Mostviertel\nS02;Waldviertel\n",
                                           encoding="utf-8")
    (tmp_path / "casts.csv").write_text(
        "szenario;besetzung;rolle;sprecher\n"
        "test_szenario;A;Florian Melk;S01\n"
        "test_szenario;A;Kommando Marbach;S01\n", encoding="utf-8")
    speakers = load_speakers(tmp_path / "speakers.csv")
    casts = load_casts(tmp_path / "casts.csv")
    cast = casts[("test_szenario", "A")]
    assert cast.roles_of("S01") == {"Florian Melk", "Kommando Marbach"}
    problems = check_cast(sc, cast, speakers)
    assert any("beide Seiten" in p for p in problems)


def test_cu8_roundtrip():
    raw = np.arange(256, dtype=np.uint8).repeat(2)
    assert np.array_equal(iq_to_cu8(cu8_to_iq(raw)), raw)


class _ListSink:
    def __init__(self):
        self.parts = []
        self.closed = False

    def write(self, x):
        self.parts.append(np.asarray(x))

    def close(self):
        self.closed = True

    @property
    def data(self):
        return np.concatenate(self.parts) if self.parts else np.zeros(0)


def test_stream_recorder_preroll_and_trim():
    rate = 1000
    rec = StreamRecorder(preroll_seconds=0.5)

    def block(i):  # Blöcke à 0,1 s; Samplewert = absolute Samplenummer
        return Block(i * 0.1, 0.1, {"a": np.arange(i * 100, (i + 1) * 100),
                                    "b": np.arange(i * 10, (i + 1) * 10)})

    for i in range(10):
        rec.feed(block(i))                       # t = 0 … 1,0 s
    sa, sb = _ListSink(), _ListSink()
    rec.start(0.75, {"a": sa, "b": sb})          # liegt im Vorlauf
    for i in range(10, 20):
        rec.feed(block(i))
        if i == 14:
            rec.stop(1.83)
    assert rec.wait(0.1)
    assert sa.closed and sb.closed
    assert sa.data[0] == 750 and sa.data[-1] == 1829
    assert len(sa.data) == int((1.83 - 0.75) * rate)
    assert sb.data[0] == 75 and sb.data[-1] == 182


def _speechlike(n, rate, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / rate
    env = 0.5 * (1 - np.cos(2 * np.pi * 3 * t)) * ((t > 0.3) & (t < n / rate - 0.3))
    return env * signal_filter(rng.standard_normal(n), rate)


def signal_filter(x, rate):
    from scipy import signal
    sos = signal.butter(4, (300, 3000), "bandpass", fs=rate, output="sos")
    return signal.sosfilt(sos, x)


@pytest.mark.parametrize("delay_ms,polarity", [(80, 1), (-35, 1), (120, -1), (0, 1)])
def test_estimate_offset(delay_ms, polarity):
    rate = 48_000
    x = _speechlike(int(2.5 * rate), rate)
    d = int(delay_ms / 1000 * rate)
    y = polarity * np.roll(x, d) * 0.7 + 0.001 * np.random.default_rng(1).standard_normal(x.size)
    offset, conf = qc.estimate_offset(x, rate, y, rate)
    assert offset == pytest.approx(delay_ms / 1000, abs=0.0005)
    assert conf > 0.5


def test_detect_speech():
    rate = 48_000
    x = np.zeros(3 * rate)
    x[rate: 2 * rate] = 0.3 * np.sin(2 * np.pi * 440 * np.arange(rate) / rate)
    x += 0.0005 * np.random.default_rng(0).standard_normal(x.size)
    start, end = qc.detect_speech(x, rate)
    assert start == pytest.approx(1.0, abs=0.03)
    assert end == pytest.approx(2.0, abs=0.03)


def test_detect_carrier():
    iq = np.zeros(config.IQ_SAMPLE_RATE * 2, dtype=np.complex64) + 0.001
    iq[config.IQ_SAMPLE_RATE // 2: config.IQ_SAMPLE_RATE] = 0.5
    _, span = qc.detect_carrier(iq, -40.0)
    assert span == pytest.approx((0.5, 1.0), abs=0.011)


def _dataset_with_scenario(tmp_path):
    from funkdataset.dataset.store import Dataset
    ds = Dataset(tmp_path / "ds")
    ds.ensure_layout()
    (ds.scenarios_dir / "uebung.csv").write_text(SCENARIO, encoding="utf-8")
    ds.reload()
    return ds


def test_add_speaker_keeps_name_local(tmp_path):
    ds = _dataset_with_scenario(tmp_path)
    assert ds.add_speaker("Max", geschlecht="m", dialektregion="Mostviertel") == "S01"
    assert ds.add_speaker("Anna") == "S02"
    assert list(ds.speakers) == ["S01", "S02"]
    assert ds.speakers["S01"].dialektregion == "Mostviertel"
    assert "Max" not in ds.speakers_path.read_text(encoding="utf-8")
    assert ds.speaker_names == {"S01": "Max", "S02": "Anna"}
    assert ds.speaker_label("S01") == "Max (S01)"


def test_cast_for_role_and_assign(tmp_path):
    ds = _dataset_with_scenario(tmp_path)
    maxi, anna = ds.add_speaker("Max"), ds.add_speaker("Anna")
    # noch keine Besetzung -> A
    assert ds.cast_for_role("uebung", "Florian Melk", maxi) == "A"
    ds.assign_role("uebung", "A", "Florian Melk", maxi)
    # Anna will dieselbe Rolle -> A ist belegt -> B
    assert ds.cast_for_role("uebung", "Florian Melk", anna) == "B"
    # andere Rolle ist in A noch frei
    assert ds.cast_for_role("uebung", "Kommando Marbach", anna) == "A"
    ds.assign_role("uebung", "B", "Florian Melk", anna)
    assert ds.casts[("uebung", "A")].roles == {"Florian Melk": maxi}
    assert ds.casts[("uebung", "B")].roles == {"Florian Melk": anna}
    # Max behält seine Besetzung
    assert ds.cast_for_role("uebung", "Florian Melk", maxi) == "A"
    with pytest.raises(ValueError):
        ds.assign_role("uebung", "A", "Florian Melk", anna)


def test_assign_role_fills_template_row(tmp_path):
    ds = _dataset_with_scenario(tmp_path)
    sid = ds.add_speaker("Max")
    ds.casts_path.write_text("szenario;besetzung;rolle;sprecher\r\n"
                             "uebung;A;Florian Melk;\r\nuebung;A;Kommando Marbach;\r\n",
                             encoding="utf-8")
    ds.reload()
    ds.assign_role("uebung", "A", "Kommando Marbach", sid)
    rows = ds.casts_path.read_text(encoding="utf-8").splitlines()
    assert rows == ["szenario;besetzung;rolle;sprecher", "uebung;A;Florian Melk;",
                    f"uebung;A;Kommando Marbach;{sid}"]
