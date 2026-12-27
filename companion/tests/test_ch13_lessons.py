"""Chapter 13 (rewrite): printed numbers, checked by a second route."""
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch13 import exercises as ex

ROOT = Path(__file__).resolve().parents[2]
ALL = "\n".join(p.read_text(encoding="utf-8")
                for p in sorted((ROOT / "chapters" / "13").glob("_13-*.qmd")))
ALL += (ROOT / "chapters" / "13-wind-measurement.qmd").read_text(encoding="utf-8")
OUT = (ROOT / "companion/ch13/expected/lessons.txt").read_text(encoding="utf-8")


def printed(*items):
    for item in items:
        assert item in ALL, item


def test_puzzle_pairs_from_the_three_means():
    v = {60: 6.268, 80: 6.483, 100: 7.065}
    found = [ex.shear(v[a], v[b], a, b) for a, b in ((60, 80), (60, 100), (80, 100))]
    assert found == pytest.approx([0.117, 0.2345, 0.386], abs=0.001)
    printed("[0.117]", "[0.235]", "[0.386]", "[193.5]", "[200.5]", "[209.5 GWh]")
    assert "193.51" in OUT and "200.49" in OUT and "209.50" in OUT


def test_rotor_expansion_against_the_integral():
    """Mean of (1 + y/H)^(3a) over the disc, by strips."""
    r, h = 75.0, 100.0
    y = np.linspace(-r, r, 200001)
    width = np.sqrt(np.maximum(r * r - y * y, 0))
    for a in (0.12, 1 / 6, 0.32):
        exact = np.trapezoid((1 + y / h) ** (3 * a) * width, y) / np.trapezoid(width, y)
        series = 1 + 3 * a * (3 * a - 1) / 8 * (r / h) ** 2
        assert series == pytest.approx(exact, abs=0.0035)
    line = np.trapezoid((1 + y / h) * width, y) / np.trapezoid(width, y)
    assert line == pytest.approx(1.0, abs=1e-9)


def test_cup_overspeeding_by_stepping_the_equation():
    """Square wind 10.4 / 5.6 m/s, four seconds each, distance 3 m."""
    dt, v_cup, total, n = 1e-3, 8.0, 0.0, 0
    for i in range(80000):
        v = 10.4 if (i // 4000) % 2 == 0 else 5.6
        v_cup += dt * v / 3.0 * (v - v_cup)
        if i >= 40000:
            total, n = total + v_cup, n + 1
    assert total / n == pytest.approx(8.15, abs=0.01)
    printed("[8.15 m/s]", "[2.3 %]")


def test_lidar_beams_both_ways():
    s, c = math.sin(math.radians(28)), math.cos(math.radians(28))
    u, w = 7.5, 0.2
    assert u * s + w * c == pytest.approx(3.70, abs=0.005)
    assert -u * s + w * c == pytest.approx(-3.34, abs=0.005)
    # west beam sees 0.2 m/s more vertical wind
    seen = ((u * s) - (-u * s + 0.2 * c)) / (2 * s)
    assert seen - u == pytest.approx(-0.19, abs=0.003)


def test_variance_ratio_keeps_mean_and_spread():
    rng = np.random.default_rng(3)
    x = rng.weibull(2, 20000) * 7
    y = 0.6 + 1.05 * x + rng.normal(0, 1.2, x.size)
    vr = y.mean() + y.std() / x.std() * (x - x.mean())
    b = np.polyfit(x, y, 1)
    r = np.corrcoef(x, y)[0, 1]
    assert (vr.mean(), vr.std()) == pytest.approx((y.mean(), y.std()))
    assert np.polyval(b, x).std() == pytest.approx(r * y.std())
    assert 7.066 + 3.528 / 3.248 * (6.662 - 6.494) == pytest.approx(7.248, abs=0.001)


def test_storm_level_by_simulation():
    rng = np.random.default_rng(7)
    lam, beta, years = 4.15, 1.04, 200000
    n = rng.poisson(lam * years)
    peaks = 25.3 + rng.exponential(beta, n)
    level = 25.3 + beta * math.log(lam * 50)
    assert level == pytest.approx(30.85, abs=0.02)
    assert (peaks > level).sum() / years == pytest.approx(1 / 50, rel=0.05)


def test_budget_and_years():
    uv = ex.rss(1, 1, 2, 2.6 / math.sqrt(20))
    ue = 1.82 * uv
    assert (uv, ue) == pytest.approx((2.52, 4.58), abs=0.01)
    assert 191.87 * (1 - 1.2816 * ue / 100) == pytest.approx(180.6, abs=0.06)
    for years, p90 in ((1, 175.7), (5, 179.4), (10, 180.0), (20, 180.3)):
        u = ex.rss(ue, 1.82 * 2.6 / math.sqrt(years)) / 100
        assert 191.87 * (1 - 1.2816 * u) == pytest.approx(p90, abs=0.1)
        printed(f"[{p90}]")


def test_cautious_spread():
    """The named cautious case, 3.5 % from year to year."""
    ue = 1.82 * ex.rss(1, 1, 2, 3.5 / math.sqrt(20))
    one = ex.rss(ue, 1.82 * 3.5)
    p = [191.87 * (1 - 1.2816 * u / 100) for u in (ue, one)]
    assert p == pytest.approx([180.3, 172.3], abs=0.15)
    printed("[180.3 GWh]", "[172.3 GWh]", "[1.9]{.ltr} و [3.7 %]")
    assert "95 % interval 1.9 .. 3.7 %" in OUT


def test_old_budget_does_not_return():
    for old in ("181.8", "174.8", "180.9", "194.5", "0.78^2", "0.78 %", "[4.1 %]"):
        assert old not in ALL, old


def test_effect_of_the_suspect_cup():
    good = ex.rss(2.52, 3 * math.log(1.2))
    bad = ex.rss(2.52, 2 / math.log(1.25) * math.log(1.2))
    assert (1.69 * good, 1.69 * bad) == pytest.approx((4.4, 5.1), abs=0.05)


def test_ceiling_price_of_the_tower():
    annuity = (1 - 1.07 ** -25) / 0.07
    assert annuity == pytest.approx(11.65, abs=0.01)
    limit = [gwh * 1000 * 70 * annuity / 12 / 1000 for gwh in (13.3, 29.9)]
    assert limit == pytest.approx([904, 2033], abs=5)
    assert limit[0] / 20 == pytest.approx(45, abs=0.5)
    assert limit[1] / 50 == pytest.approx(41, abs=0.5)
    assert limit[0] > 700 and 0.9 * limit[0] > 700 and limit[1] < 2300


def test_project_sheet():
    p = ex.project()
    assert p["v"] == pytest.approx(7.56, abs=0.006)
    assert (p["p50"], p["p90"], p["p90_1"]) == pytest.approx((205.5, 194, 189), abs=0.5)
    assert (p["uv"], p["ue"], p["u1"]) == pytest.approx((2.6, 4.4, 6.2), abs=0.05)
    assert p["check"] == pytest.approx(207, abs=0.3) and p["check"] / p["p50"] < 1.01


def test_step_examples_and_exercises():
    v, p50, ue, p90 = ex.step_2()
    assert (v, p50, ue, p90) == pytest.approx((7.03, 158.5, 5.3, 147.8), abs=0.06)
    assert ex.step_3() == pytest.approx((0.239, 7.19, 0.5, 2.65), abs=0.006)
    a = ex.answers()
    printed("نما [0.231]{.ltr} و باد [7.86 m/s]", "[848 hPa]", "[1.011 kg/m³]",
            "[8.90 m/s]", "[7.67]", "[7.69 m/s]", "[200.9 GWh]", "[190.7]",
            "[182.4 GWh]", "[67.5]")
    assert a[12] == pytest.approx((0.231, 7.86), abs=0.002)
    assert a[13][1] == pytest.approx(0.46, abs=0.001)
    assert a[17] == pytest.approx((848, 1.011, 1.022), abs=0.3)
    assert a[25][:2] == pytest.approx((7.67, 7.69), abs=0.005)
    assert (a[26], a[27][3], a[27][4]) == pytest.approx((200.9, 190.7, 182.4), abs=0.06)


def test_months_with_independent_years():
    """Third route: a new random stream, and the closed form for 12 and 24 months."""
    rms = {int(m[0]): float(m[1]) for m in re.findall(r"\n(\d+),[-\d.]+,[-\d.]+,([\d.]+)",
           (ROOT / "diagrams/data/ch13r-months.csv").read_text(encoding="utf-8"))}
    assert (rms[3], rms[12], rms[24], rms[36]) == pytest.approx((11.1, 4.6, 3.3, 2.6), abs=0.06)
    assert rms[12] / rms[24] == pytest.approx(math.sqrt(2), abs=0.06)
    assert rms[12] / rms[36] == pytest.approx(math.sqrt(3), abs=0.08)


def test_chance_of_the_fifty_year_wind():
    assert 1 - 0.98 ** 25 == pytest.approx(0.40, abs=0.005)
    assert 1 - 0.98 ** 5 == pytest.approx(0.096, abs=0.001)


def test_class_ice_and_buying():
    assert 0.015 * (5 + 5) == pytest.approx(0.15)
    a = ex.answers()
    assert a[44] == pytest.approx((9.40, 0.46, 36.75), abs=0.005)
    s, c = math.sin(math.radians(30)), math.cos(math.radians(30))
    assert (a[44][0] * s + a[44][1] * c, -a[44][0] * s + a[44][1] * c) == pytest.approx((5.10, -4.30))
    assert a[46] == pytest.approx((-0.31, -0.93), abs=0.005)
    assert a[49][0] * 1.7 + 13 == pytest.approx(18.2)
    assert a[50] == pytest.approx((0.960, -2.6, -3.8), abs=0.05)
    assert a[54][2] < 1 < a[54][5]
    assert a[56] == pytest.approx((168.5, 7.8, 162.0), abs=0.05)
    printed("=0.960", "=168.5", "[162.0", "[1.64 %]", "[29.4 m/s]")


def test_first_draft_faults_do_not_return():
    for wrong in ("واسنجی", "2.5 %]{.ltr} زیر", "هٔ"):
        assert wrong not in ALL
    lessons = "\n".join(p.read_text(encoding="utf-8")
                        for p in (ROOT / "chapters" / "13").glob("_13-[a-e]*.qmd"))
    assert not re.search(r"\b(?:A-25\d|U-0\d\d|D-017|PLP-)", lessons)
