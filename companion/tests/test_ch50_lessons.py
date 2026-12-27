"""Numbers printed in chapter 50, computed again by a second route."""
from __future__ import annotations

import cmath
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import norm

from companion.ch50 import lessons as les
from companion.ch50 import sources as src
from plantp import control, protection

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "50").glob("_50-*.qmd")))


def printed(*items: str) -> None:
    for x in items:
        assert x in TEXT, f"not printed in the chapter: {x}"


def test_string_voltage_and_current():
    a = 1.9243                                     # n k T / q of the module fit at 45 C
    v = 26 * (49.9 * (1 - 0.0027 * 20) + a * math.log(0.82))
    assert v == pytest.approx(1217, abs=1)
    printed("1217")
    hot = lambda n, t, g: n * (49.9 * (1 - 0.0027 * (t - 25))
                               + a * (t + 273.15) / 318.15 * math.log(g))
    assert hot(24, 50, 0.9) == pytest.approx(1112, abs=1)
    assert hot(26, 50, 0.9) == pytest.approx(1205, abs=1)
    assert hot(26, 60, 1.0) == pytest.approx(1175, abs=1)
    assert hot(26, 10, 0.82) == pytest.approx(1341, abs=2)
    printed("1112", "1205 V", "1175", "1341 V")


def test_false_alarms_by_sampling():
    rng = np.random.default_rng(50)
    x = rng.normal(0, 1, 400_000)
    assert np.mean(np.abs(x) > 2) == pytest.approx(0.0455, abs=2e-3)
    assert 4200 * 2 * norm.sf(2) == pytest.approx(191, abs=1)
    printed("4.6 %", "۱۹۱")


def test_insulation_scaled():
    ref = lambda r, km, t: r * km * 2 ** ((t - 20) / 10)
    assert ref(500, 2.0, 35) == pytest.approx(2828, abs=1)
    assert ref(1400, 0.8, 25) == pytest.approx(1584, abs=1)
    printed("2828", "1584")
    assert 1 / (19 / 120 + 1 / 3.1) == pytest.approx(2.08, abs=0.01)


def test_relay_curve():
    c = 0.14 / (5 ** 0.02 - 1)
    assert protection.trip_time(5.0, 1.0, 0.10) == pytest.approx(0.1 * c)
    assert 0.1 * c == pytest.approx(0.428, abs=5e-4)
    assert 0.25 * c == pytest.approx(1.07, abs=5e-3)
    assert 0.12 * c == pytest.approx(0.514, abs=1e-3)
    printed("0.428 s", "1.07 s", "0.514")
    tol = max(0.05 * 0.428, 0.030) + 0.01 * 0.428   # rule of chapter 26 plus the instrument
    assert (round(0.428 - tol, 3), round(0.428 + tol, 3)) == (0.394, 0.462)
    assert max(0.05 * 0.514, 0.030) + 0.01 * 0.514 == pytest.approx(0.035, abs=5e-4)
    printed("0.394", "0.462", r"\pm0.035")


def test_phasing_with_complex_numbers():
    u = 33 / math.sqrt(3)
    ph = [cmath.rect(u, math.radians(-120 * k)) for k in range(3)]
    moved = [abs(ph[k] - ph[(k + 1) % 3]) for k in range(3)]
    assert moved == pytest.approx([33.0] * 3)
    swap = [abs(ph[k] - ph[j]) for k, j in enumerate((2, 1, 0))]
    assert swap == pytest.approx([33.0, 0, 33.0], abs=1e-9)
    assert abs(ph[0] - ph[0] * cmath.exp(1j * math.pi / 3)) == pytest.approx(u)


def test_reversed_transformer():
    x = 0.20 / 1.70                                # 2x = 0.20 + 0.3 x
    assert 2 * x == pytest.approx(0.20 + 0.3 * x)
    assert 63 * x == pytest.approx(7.4, abs=0.05)
    assert 63 * 0.30 / 1.70 == pytest.approx(11.1, abs=0.05)
    printed("7.4", "11.1 MVA")


def test_droop_fit():
    f = np.array([.06, .10, .14, .18, .22, .26, .30, .34])
    p = np.array([-2.3, -3.9, -6.8, -8.3, -11.1, -12.6, -15.2, -16.8])
    b, a = np.polyfit(f, p, 1)
    assert b == pytest.approx(-53.0, abs=0.05)
    assert 100 * 110 / 50 / -b == pytest.approx(4.15, abs=0.01)
    assert -110 / 50 / 0.04 == pytest.approx(-55)
    assert float(control.droop_power(0.2, 110.0, 0.04, 0.02)) == pytest.approx(-9.9)
    b2, a2 = np.polyfit([.1, .2, .3, .4], [4, 10, 15, 21], 1)
    assert b2 == pytest.approx(56) and -a2 / b2 == pytest.approx(0.027, abs=1e-3)
    printed("56 MW/Hz", "0.027")


def test_reactive_requirement():
    k = math.tan(math.acos(0.95))
    assert 100 * k == pytest.approx(32.9, abs=0.05)
    assert 20 * k == pytest.approx(6.57, abs=0.005)
    printed("32.9", "6.57", "22.6")


def test_reactive_model_is_called_with_the_right_target():
    """One point of chapter 28's model for each target, not the whole scan."""
    day = les.poc(les.DAY_E, les.OLD)
    assert day["q"] == pytest.approx(23.0, abs=0.1)
    right, old = (les.poc(0.90, t, (5.7, 5.7), 0.9)["q"] for t in (les.NEW, les.OLD))
    assert right > 100 * math.tan(math.acos(0.95))
    assert les.NEW == 1.045 and les.OLD == 1.04
    assert day["vu"] <= 1.10 + 1e-6 and old == old


def test_swap_ahead_of_the_transformer():
    """Two phases exchanged at 132 kV: phasors by hand through a YNd11."""
    a = cmath.rect(1, 2 * math.pi / 3)
    hv = [1, a ** 2, a]
    low = lambda v: [(v[k] - v[(k + 1) % 3]) * 33 / 3 for k in range(3)]
    bad = [hv[0], hv[2], hv[1]]
    got = sorted(abs(x - y) for x, y in zip(low(hv), low(bad)))
    assert got == pytest.approx(sorted(les.across_hv((0, 2, 1))))
    assert got == pytest.approx([19.05, 19.05, 38.1], abs=0.05)


def test_pr_days_by_sampling():
    rng = np.random.default_rng(7)
    n, uc, s = 5, 0.7, 1.5
    mean = rng.normal(0, uc, 200_000) + rng.normal(0, s, (200_000, n)).mean(axis=1)
    assert 2 * mean.std() == pytest.approx(2 * math.sqrt(uc ** 2 + s ** 2 / n), rel=0.01)
    assert 2 * mean.std() < 2.0
    assert 2 * math.sqrt(uc ** 2 + s ** 2 / 4) > 2.0
    printed("4.4")


def test_survey_scaling():
    assert 9 / 0.5 ** 2 == 36 and 2 / 0.5 ** 2 == 8
    assert 12 / 0.5 ** 2 == 48
    printed("36 K", r"48\pm8")


def test_thermometer_and_pr():
    pr = np.mean([les.pr43(d) for d in les.PR_DAYS if d[2] >= 0.95])
    u = 2 * math.sqrt(0.9 ** 2 + 0.35 ** 2 + 0.45 ** 2 / 9)
    assert u == pytest.approx(1.95, abs=0.01)
    assert pr * (1 - u / 100) == pytest.approx(0.811, abs=1e-3)
    assert les.days_needed(2.14, 0.9, 2.35) == pytest.approx(16.4, abs=0.2)
    assert les.days_needed(1.7, 0.9, 2.35) == math.inf
    printed("0.811")


def test_call_tree():
    rounds, tree, alone = les.call_tree(12, 3, 4.0)
    assert (rounds, tree, alone) == (2, 24.0, 48.0)     # 3 + 9 people


def test_grid_requirements_counted():
    got = [r for _, r in src.GRID_TESTS.values()]
    # 24 in chapter 28: four of them have no test at all, so no row here
    assert len(got) == 24 - 4
    assert (got.count(None), got.count("fail"), got.count("pass")) == (3, 2, 15)
    assert all(k in src.GRID_TESTS for k in src.CONDITIONAL)


def test_conditions_and_punch_list():
    assert (sum(v is True for v in src.PREREQ.values()), len(src.PREREQ)) == (4, 8)
    n = src.PUNCH_OPEN_START
    left = [n := n + o - c for o, c in src.PUNCH50.values()]
    assert left[-1] == 76
    falls = [a - b for a, b in zip(left[-4:], left[-3:])]
    assert falls == [23, 19, 17]
    assert 76 / 17 == pytest.approx(4.5, abs=0.05) and 76 / np.mean(falls) == pytest.approx(3.9, abs=0.05)


def test_ups_and_fire_chain():
    assert les.runtime(1.0, 25, 8) == pytest.approx(3.71, abs=0.01)
    assert 3.2 / les.runtime(1.0, 25, 8) == pytest.approx(0.86, abs=5e-3)
    assert 3.2 * (8 / 25) ** 1.15 * 60 == pytest.approx(52, abs=0.5)
    assert 2 * (12 / 20) ** 1.15 * 60 == pytest.approx(67, abs=0.5)
    assert 0.99 ** 5 == pytest.approx(0.951, abs=5e-4)
    printed("۵۲ دقیقه", "۶۷ دقیقه")


def test_small_lessons():
    assert 35.4 / 41.8 == pytest.approx(0.847, abs=5e-4)
    assert 35.4 / 42.9 == pytest.approx(0.825, abs=5e-4)
    assert 1.71 * 0.93 == pytest.approx(1.59, abs=5e-3)
    assert np.mean([38, 41, 36, 120, 39]) == pytest.approx(54.8)
    assert 30 / (84 / 60) == pytest.approx(21.4, abs=0.05)
    assert round(100 * 273 / 330) == 83
    printed("84.7", "82.5", "1.59", "21.4 MW/min", "83 %")


def test_telemetry():
    hours = 7 * 24
    assert hours * 0.01 == pytest.approx(1.68)
    assert 720 * 0.01 == pytest.approx(7.2)
    assert math.exp(-70 / 30) == pytest.approx(0.097, abs=5e-4)
    printed("1.68", "7.2", "9.7")
