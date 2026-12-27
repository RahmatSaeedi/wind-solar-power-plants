"""Chapter 15 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch15 import exercises as ex, lessons as ls
from plantp import yieldmodel as ym

ROOT = Path(__file__).resolve().parents[2]
ALL = (ROOT / "chapters" / "15-energy-yield-losses.qmd").read_text(encoding="utf-8")
ALL += "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "15").glob("_15-*.qmd")))
MORE = (ROOT / "companion" / "ch15" / "expected" / "lessons_more.txt").read_text(encoding="utf-8")
SAVED = (ROOT / "companion" / "ch15" / "expected" / "lessons.txt").read_text(encoding="utf-8")


def printed(*items):
    for item in items:
        assert item in ALL, item


def saved(*items):
    for item in items:
        assert item in SAVED, item


def test_the_year_is_rebuilt_from_its_parts():
    r = ls.year()
    mv = r["w_av"] + r["pv_av"]
    own = 0.003 * r["pv_av"] + 12 * 168.2 / 8760
    poc = mv - (0.10 + 1.5e-4 * mv ** 2) - own
    net = np.where(r["outage"], 0.0, np.minimum(poc, 100.0))
    assert net.sum() / 1e3 == pytest.approx(295.14, abs=0.01)
    assert mv.sum() / 1e3 == pytest.approx(193.14 + 108.36, abs=0.02)
    assert own.sum() / 1e3 == pytest.approx(2.34, abs=0.005)
    over = np.clip(poc - 100, 0, None)
    assert (over.sum(), (over > 0).sum()) == (pytest.approx(227, abs=0.6), 79)
    assert np.clip(poc - 90, 0, None).sum() == pytest.approx(1795, abs=1)
    assert np.clip(poc - 80, 0, None).sum() == pytest.approx(4999, abs=1)
    assert np.clip(poc - 70, 0, None).sum() == pytest.approx(10126, abs=1)
    printed("[295.14 GWh]", "[227 MWh]", "1795-227=1568", "[5127 MWh]")


def test_first_step_example_is_an_hour_of_the_model():
    r = ls.year()
    k = int(np.argmin(np.abs(r["w_av"] - 60.41) + np.abs(r["pv_av"] - 46.97)))
    assert r["w_av"][k] == pytest.approx(60.41, abs=0.01)
    assert r["pv_av"][k] == pytest.approx(46.97, abs=0.01)
    assert ex.hour(60.41, 46.97)[1] == pytest.approx(105.18, abs=0.01)
    assert 100 - ex.loss(100) - 0.37 == pytest.approx(98.0, abs=0.05)
    printed("105.18", "[5.18 MW]", "[7.38 MW]", "[98.0]")


def test_project_sheet_adds_up():
    base = 193.14 + 108.36 - 3.29 - 2.34 - 0.23 - 0.49
    new = 193.14 + 107.01 - 3.29 - 2.34 - 0.84 - 0.49
    assert (round(base, 2), round(new, 2)) == (295.15, 293.19)
    saved("both: net 293.29 GWh, cut 754 MWh", "mean 288.89")
    life = 107.01 * (1 - 0.935 / 0.995)
    assert life == pytest.approx(6.45, abs=0.01)
    assert new - 6.2 == pytest.approx(287, abs=0.1)
    printed("[293.29]", "[287 GWh]", "[28.65]", "[52.65]")


def test_best_offer_is_a_third_by_direct_search():
    rng = np.random.default_rng(15)
    y = rng.normal(55, 12, 200_000)
    grid = np.arange(35, 70, 0.25)
    rev = [np.mean(50 * q - 100 * np.maximum(q - y, 0) + 25 * np.maximum(y - q, 0))
           for q in grid]
    best = grid[int(np.argmax(rev))]
    assert np.mean(y < best) == pytest.approx(1 / 3, abs=0.02)
    assert (60 - 30) / (110 - 30) == 0.375
    printed("0.375", "[42 MW]")


def test_two_step_example_and_exercises():
    wind = ex.chain(110, .94, .95, 1.01, .975)
    sun = ex.chain(52, .92, .97, .98, .98, .99)
    assert (round(wind, 2), round(sun, 2)) == (96.73, 44.12)
    assert (wind + sun) * .985 == pytest.approx(138.7, abs=0.05)
    assert 1568 * 70 / 1000 * 11.65 == pytest.approx(1279, abs=1)
    p = float(ym.ac_from_dc(np.array([0.30]), (ex.C0, ex.C1, ex.C2))[0])
    assert p == pytest.approx(0.2954, abs=1e-4)
    assert math.sqrt(63 / 5) == pytest.approx(3.55, abs=0.005)
    assert 2 * (6.27 / 7.75) ** 2 - 1 == pytest.approx(0.31, abs=0.005)
    printed("138.7", "[1200]", "=1279", "[0.2954]", "3.55", "0.31")


def test_same_hours_and_battery_energy():
    saved("n 1319: RMSE wind 10.09", "PV 4.29", "10.77", "hold 79 %", "10872 to 7600 MWh, 30 %")
    printed("10.09", "4.29", "10.77", "79", "7600")


def test_loss_does_not_move_with_the_limit():
    """100 MW: the old formula exactly. Other limits: the same losses."""
    from dataclasses import replace

    from companion.ch15 import sources
    cfg = sources.CONFIG if hasattr(sources, "CONFIG") else sources.ModelConfig()
    r = ls.year()
    mv = r["w_av"] + r["pv_av"]
    off = np.zeros(len(mv), bool)
    poc, _ = ym.plant_end(r["w_av"], r["pv_av"], cfg, off)
    old = (mv - (cfg.noload_mw + cfg.loadloss * 100.0 * (mv / 100.0) ** 2)
           - (cfg.aux_wind_mw + cfg.aux_pv * r["pv_av"]))
    assert np.array_equal(poc, old)
    poc90, net90 = ym.plant_end(r["w_av"], r["pv_av"], replace(cfg, export_mw=90.0), off)
    assert np.array_equal(poc90, poc)
    assert (poc90 - net90).sum() == pytest.approx(1795, abs=1)


def test_second_round_numbers():
    for line in ("PV alone: 529 MWh less at MV in 188 h", "2417 -> 2678 MWh",
                 "cut 184 MWh in 76 h", "both: net 295.57 GWh, cut 238 MWh",
                 "wind above 60 MW: 656 h, 250 MWh, highest 60.49",
                 "above 20 MW in 137 h", "unlimited energy: removes 90 %",
                 "trigger 6 %: 9 washes, lost 2395 MWh = 168 k u at 70",
                 "half the dust, truck every 14 d: gain at 70 -105 k u"):
        assert line in MORE, line
    printed("[529 MWh]", "[184 MWh]", "[238 MWh]", "[137]", "[90 %]", "[1.9 GWh]",
            "[3204 MWh]", "[60.49]")


def test_forecast_hour_by_hand():
    curve = np.genfromtxt(ROOT / "diagrams" / "data" / "ch15r-farmcurve.csv",
                          delimiter=",", names=True)
    wind = np.interp(7.85, curve["v"], curve["p"])
    assert wind == pytest.approx(23.6, abs=0.1)  # read to 0.1 MW
    assert wind + 0.764 * 40.99 == pytest.approx(54.9, abs=0.05)
    printed("54.9", "[80.5 MW]")


def test_no_ezafe_marks():
    assert not set("\u0650\u064e\u064f") & set(ALL)
