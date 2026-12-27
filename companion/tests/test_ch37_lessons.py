"""Chapter 37 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from companion.ch37 import exercises as ex, lessons as ls

ROOT = Path(__file__).resolve().parents[2]
ALL = (ROOT / "chapters" / "37-performance-analytics.qmd").read_text(encoding="utf-8")
ALL += "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "37").glob("_37-*.qmd")))
SAVED = (ROOT / "companion" / "ch37" / "expected" / "lessons.txt").read_text(encoding="utf-8")
EXER = (ROOT / "companion" / "ch37" / "expected" / "exercises.txt").read_text(encoding="utf-8")


def printed(*items):
    for item in items:
        assert item in ALL, item


def saved(*items):
    for item in items:
        assert item in SAVED, item


def field(line: str, name: str) -> float:
    row = next(r for r in SAVED.splitlines() if r.startswith(line + ":"))
    return float(row.split(name + "=")[1].split(",")[0])


def test_the_bridge_closes():
    parts = [field("bridge", n) for n in ("soil", "b04", "t07", "cap", "stops", "loss", "own", "noise")]
    gap = field("year", "expected") - field("year", "measured")
    assert gap == pytest.approx(4.55, abs=0.005)
    assert sum(parts) + field("bridge", "rest") == pytest.approx(gap, abs=0.001)
    printed("[295.14", "[291.70]", "[0.996]", "[4.55 GWh]", "[290.59")


def test_the_balance_by_hand():
    """Built from the plant's own data and other chapters' results, not from
    lessons.txt: lines the reader can work out with a pocket calculator."""
    y = ls.year()
    r, _ = ls.residual()
    april = np.asarray(y["month"]) == 3
    healthy = 0.991 * 10383
    assert healthy * 0.041 / 1e3 == pytest.approx(0.42, abs=0.01)
    assert r[90:120].mean() == pytest.approx(-0.041, abs=0.004)
    assert april.sum() == 720
    assert (456 * 1.99 + 424 * 1.71) / 1e3 == pytest.approx(1.63, abs=0.005)
    lines = [5.60 - 3.29, 3.48 - 2.34, 0.42, 0.36, 0.23, 0.10, (3.31 + 0.59 + 0.34) - (3.74 + 0.56)]
    gap = 295.14 - y["net"].sum() / 1e3
    rest = gap - sum(lines)
    assert abs(rest) < 0.10 < 2 * 0.67
    printed("[0.42]", "[0.36]", "[0.23]", "[0.10]", "[−0.06]", "[2.31]", "[1.14]")


def test_log_by_counting_minutes():
    """Turbine by turbine, on a one-minute grid: overlaps count once."""
    truth, raw = ls.clean_log()
    assert (len(truth), len(raw)) == (30, 35)

    def minutes(rows):
        grid = np.zeros((12, 8760 * 60), bool)
        for t, a, b, _ in rows:
            grid[t, round(a * 60):round(b * 60)] = True
        return grid.sum() / 60

    closed = [r for r in raw if r[2] is not None]
    assert minutes(truth) == pytest.approx(1873.2, abs=0.6)
    assert minutes(closed) == pytest.approx(1836.6, abs=0.6)
    assert sum(r[2] - r[1] for r in closed) == pytest.approx(1921.1, abs=0.6)
    printed("[1921 h]", "[1837 h]", "[98.17 %]", "[98.25 %]", "[98.22 %]")


def test_waiting_share_and_definitions():
    total = 12 * 8760
    w, r = field("waiting", "wait"), field("waiting", "repair")
    assert w + r == pytest.approx(field("log", "hours"), abs=0.05)
    assert w / (w + r) == pytest.approx(0.75, abs=0.002)
    assert 1 - (w + r + 576) / total == pytest.approx(0.9767, abs=1e-4)
    assert 1 - (w + r) / (total - 576) == pytest.approx(0.9821, abs=1e-4)
    assert 1 - r / (total - 576 - w) == pytest.approx(0.9955, abs=2e-4)
    printed("[97.67 %]", "[98.21 %]", "[99.54 %]", "[99.06 %]")


def test_poisson_limits_by_direct_search():
    for n, lo, hi in ((1, .05, 4.74), (4, 1.37, 9.15), (10, 5.43, 16.96), (26, 18.2, 36.1)):
        mu = np.arange(0.01, 40, 0.0025)
        low = mu[stats.poisson.sf(n - 1, mu) >= .05][0]
        high = mu[stats.poisson.cdf(n, mu) >= .05][-1]
        assert low == pytest.approx(lo, abs=0.06)
        assert high == pytest.approx(hi, abs=0.06)
        a, b = ex.limits(n)
        assert (a, b) == (pytest.approx(lo, abs=0.06), pytest.approx(hi, abs=0.06))


def test_fans_by_coin_flips():
    share = 128947 / (128947 + 42048)
    p = 7 * share ** 6 * (1 - share) + share ** 7
    assert p == pytest.approx(0.455, abs=0.001)
    assert share == pytest.approx(0.75, abs=0.005)
    printed("[46 %]", "\\frac{128947}{128947+42048}=0.75")


def test_censored_mean_and_likelihood():
    t = 3200 + 7900 + 12400 + 15100 + 8 * 17520
    lam = np.linspace(1e-6, 1e-4, 200_000)
    best = lam[np.argmax(4 * np.log(lam) - lam * t)]
    assert 1 / best == pytest.approx(44690, rel=1e-3)
    assert 12 * (1 - math.exp(-17520 / 9650)) == pytest.approx(10.05, abs=0.01)
    printed("[44690 h]", "[9650 h]", "44690")


def test_weibull_chance_next_year_by_simulation():
    rng = np.random.default_rng(5)
    x = 56180 * rng.weibull(2.894, 2_000_000)
    for age, want in ((10_000, .034), (30_000, .164), (50_000, .346)):
        alive = x[x > age]
        assert (alive < age + 8760).mean() == pytest.approx(want, abs=0.003)
    printed("[3.4 %]", "[16 %]", "[35 %]", "[9.9 %]")


def test_threshold_table_by_simulated_days():
    rng = np.random.default_rng(6)
    sd = 1.2817
    q = rng.normal(0, sd, 4_000_000)
    assert 365 * (q < -3).mean() == pytest.approx(3.5, abs=0.1)
    assert ex.day_rule(4, 2, 5, 800, 4, 900) == (pytest.approx(8.30, abs=.01), pytest.approx(1.446, abs=.001), pytest.approx(11.85, abs=.01))


def test_forecast_drift_size_is_the_missing_turbines():
    q = field("quiet months", "Dec")
    assert field("drift", "dec") - q == pytest.approx(field("drift", "dec_wind") / 6, abs=0.01)
    assert field("missing", "got") < field("forecast", "rmse") < field("missing", "all")
    assert field("supplier A", "best") < field("supplier B", "best")
    assert field("supplier A", "cost") > field("supplier B", "cost")


def test_service_by_hand():
    assert .4 + 1.6 * math.log(10) == pytest.approx(4.08, abs=0.01)
    miss = [(.4 + 1.6 + off) * 5 / 3600 for off in (0, 2, 4, 6)]
    full = 5 / 60
    for m, want in zip(miss, (96.6, 93.2, 89.9, 86.6)):
        assert 100 * (1 - m / full) == pytest.approx(want, abs=0.15)
    assert (9.4 - 4) * .927 == pytest.approx(5.0, abs=0.01)
    assert (113.4 / 115, 113.4 / 120, 118.4 / 120) == (pytest.approx(.986, abs=5e-4), pytest.approx(.945), pytest.approx(.987, abs=5e-4))


def test_lots_chance():
    p = stats.binom.sf(10, 16, 200 / 550)
    assert p == pytest.approx(0.0086, abs=0.0002)
    printed("[0.9 %]", "[3 %]")


def test_guarantee_table_matches_the_saved_run():
    for g, a, b in (("98.5", 51, 72), ("98.0", 36, 39), ("97.0", 17, 6), ("96.5", 12, 2)):
        assert 100 * field(f"guarantee {g}", "missed") == pytest.approx(a, abs=0.51)
        assert 100 * field(f"guarantee {g}", "five") == pytest.approx(b, abs=0.51)
        printed(f"| [{g} %]{{.ltr}} | [{a} %]{{.ltr}} | [{b} %]{{.ltr}} |")


def separate_years(n, seed, factor=1.0):
    """Another way to the same table: one long time line for the whole farm.
    Every stop is cut at each New Year it passes; stops may overlap."""
    kinds = [(.80, 12), (.50, 24), (.40, 36), (.10, 240), (.05, 480), (.05, 1440), (.30, 24), (.20, 24)]
    rng = np.random.default_rng(seed)
    down = np.zeros(n + 3)
    for per_year, hours in kinds:
        k = rng.poisson(12 * per_year * factor * n)
        start = rng.uniform(0, n * 8760.0, k)
        left = hours * rng.lognormal(-.245, .7, k)
        while len(start):
            year = np.floor(start / 8760).astype(int)
            stop = np.minimum(start + left, (year + 1) * 8760.0)
            np.add.at(down, year, stop - start)
            more = (start + left > stop + 1e-9) & (year + 1 < n)
            left, start = (start + left - stop)[more], stop[more] + 1e-7
    return 1 - down[:n] / 12 / 8760


def test_guarantee_by_a_separate_simulation():
    a = separate_years(100_000, 11)
    five = a.reshape(-1, 5).mean(axis=1)
    assert 100 * a.mean() == pytest.approx(98.1, abs=0.06)
    for g, one, many in ((.985, 51, 72), (.98, 36, 39), (.97, 17, 6), (.965, 12, 2)):
        assert 100 * (a < g).mean() == pytest.approx(one, abs=1.0)
        assert 100 * (five < g).mean() == pytest.approx(many, abs=1.5)
    worse = separate_years(50_000, 12, 2.0)
    assert 100 * worse.mean() == pytest.approx(96.2, abs=0.1)
    assert 100 * (worse >= .97).mean() == pytest.approx(40, abs=1.0)


def test_project_sheet():
    assert 288.40 - 3.45 - 0.35 == pytest.approx(284.60)
    assert 283.10 / 284.60 == pytest.approx(0.995, abs=5e-4)
    assert 1 - (1460 + 12 * 48) / 105120 == pytest.approx(0.981, abs=5e-4)
    assert 1 - 480 / (104544 - 980) == pytest.approx(0.995, abs=5e-4)
    lines = [3.45, 0.35, 2.60 + 0.60 + 0.15 - 4.25, 0.050 * 12.0, 16.00 - 15.60]
    assert 288.40 - 283.10 - sum(lines) == pytest.approx(1.40)
    printed("[1.40]", "[103564]", "[−0.90]")
    assert "sheet 7: 1.2903" in EXER
    printed("[0.995]", "[77500 h]", "94.2")


def test_planted_events_are_found():
    y = ls.year()
    r, _ = ls.residual()
    assert r[160:169].mean() == pytest.approx(-0.10, abs=0.02)
    assert field("two sensors", "during") == pytest.approx(0.92, abs=0.005)
    assert y["net"].sum() / 1e3 == pytest.approx(290.59, abs=0.01)
