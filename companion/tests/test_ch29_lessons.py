"""Chapter 29 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch29 import exercises as ex
from companion.ch29 import lessons as le
from companion.ch29 import sources as src
from companion.ch29.common import EXPECTED


@pytest.fixture(scope="module")
def out():
    rows = {}
    for name in ("lessons", "exercises"):
        for line in (EXPECTED / f"{name}.txt").read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(": ")
            rows[key] = dict(x.split("=", 1) for x in rest.split(", ") if "=" in x)
    return rows


def num(out, key, name):
    return float(out[key][name])


def test_boreholes_stand_clear_of_the_overhead_line():
    pv = [b for b in src.BOREHOLES if "PV" in str(b)]
    assert len(pv) == 2
    text = (EXPECTED / "lessons.txt").read_text(encoding="utf-8")
    assert text.count("to_line=350") == 2


def test_lens_by_throwing_random_lenses(out):
    rng = np.random.default_rng(1)
    r, big = 5.0, 12.0
    xy = rng.uniform(-17, 17, (400_000, 2))
    d = np.hypot(*xy.T)
    under = d < big + r
    assert 100 * (d[under] < r).mean() == pytest.approx(num(out, "lens found 10 m", "one"), abs=.3)


def test_uplift_and_eccentricity(out):
    u = 9.81 * math.pi * 144 * 3 / 1000
    assert u == pytest.approx(13.3, abs=.05)
    assert 95.5 / (48.2 - u) == pytest.approx(2.74, abs=.01)
    assert num(out, "ex13", "e") == pytest.approx(50 / (30 - 9.81 * .314159 * 2), rel=1e-4)


def test_rain_flow_and_pipes(out):
    x = 13.76 - 3.465 * math.log(-math.log(1 - 1 / 50))
    assert x == pytest.approx(27.3, abs=.05)
    q = .35 * (x * num(out, "gumbel rain", "scale") / 1000 / 3600) * 3.2e6
    assert q == pytest.approx(num(out, "storm 50", "q"), rel=2e-3)
    v = 1 / .024 * (.9 / 4) ** (2 / 3) * .1
    assert v * math.pi * .81 / 4 == pytest.approx(.98, abs=.005)
    assert 1 - (49 / 50) ** 25 == pytest.approx(.40, abs=.005)


def test_headwater_balances_energy(out):
    for n, hw in ((7, 1.13), (5, 1.79)):
        q = .6 * math.pi * .2025 * math.sqrt(2 * 9.81 * (hw - .45)) * n
        assert q == pytest.approx(9.78, rel=.01)
    assert ex.headwater(5.196, 3) == pytest.approx(1.50, abs=.005)


def test_wadi_depth_satisfies_manning(out):
    for q in (50, 150, 300):
        y = num(out, f"wadi {q}", "depth")
        a = 40 * y
        assert a / .035 * (a / (40 + 2 * y)) ** (2 / 3) * .006 ** .5 == pytest.approx(q, rel=1e-3)
    assert 1201.65 + num(out, "wadi 300", "depth") > 1203.42


def test_construction_water(out):
    total = 8340 * .28 + 28_000 * 6 * .0015 * 300 + 4534 * 30 * .07
    assert total == pytest.approx(87_457, abs=1)
    assert total - .65 * 86.4 * 540 == pytest.approx(57_130, abs=2)
    assert total - 37_800 + 5_889 - 27_000 == pytest.approx(num(out, "ex34", "short"), abs=2)


RAW = {"4 %": 14, "8 %": 6}


def ten_years(permit, washes, battery=0.0):
    """The tank again with plain arithmetic instead of tank()."""
    stock, done, low = 1600.0, [], []
    for _ in range(10):
        n, least = 0, 1600.0
        for m in range(12):
            spare = permit - le.PEOPLE[m] - battery
            stock = min(1600, stock + (.7 * spare if spare > 0 else spare))
            for _ in range(washes[m]):
                if stock >= 109.2:
                    stock -= 109.2
                    n += 1
            least = min(least, stock)
        done.append(n)
        low.append(least)
    return done, low


@pytest.mark.parametrize("permit", [150, 200, 300])
@pytest.mark.parametrize("level", ["4 %", "8 %"])
def test_tank_for_ten_years(out, permit, level):
    done, _ = ten_years(permit, le.WASH4 if level == "4 %" else le.WASH8)
    assert done == [int(x) for x in out[f"permit {permit} {level} battery False by year"]["done"].split()]


@pytest.mark.parametrize("permit", [150, 180, 200, 300])
@pytest.mark.parametrize("level", ["4 %", "8 %"])
def test_yearly_balance_decides_if_the_tank_lasts(permit, level):
    """Enough permitted water in a year, or washes are lost within ten years."""
    need = 25 * .12 * 365 + RAW[level] * 109.2 / .7
    done, low = ten_years(permit, le.WASH4 if level == "4 %" else le.WASH8)
    if 12 * permit >= need:
        assert done == [RAW[level]] * 10 and low[1] == pytest.approx(low[9], abs=1)
    else:
        assert min(done) < RAW[level] and low[1] < low[0]


def test_wadi_banks_stand_above_the_three_flows(out):
    """Heights read from the ground model itself, not from lessons.py."""
    from companion.ch14 import sources as s14
    z = s14.terrain()
    for x in (6000.0, 6500.0, 7500.0, 9000.0, 12_000.0):
        line = float(np.interp(x, [w[0] for w in src.WADI], [w[1] for w in src.WADI]))
        ys = np.arange(line - 400, line + 401, 25.0)
        h = s14.GRID.interp(z, np.full_like(ys, x), ys)
        k = int(h.argmin())
        assert min(h[k:].max(), h[:k + 1].max()) - h[k] >= 6.0
    assert num(out, "wadi 300", "depth") < 6.0


def test_every_hole_stands_where_the_text_says():
    """BH-xx (T05) is at T05 of layout W2b; BH-08 is at the substation."""
    from companion.ch14 import sources as s14
    turbines = {f"T{k + 1:02d}": xy for k, xy in enumerate(sorted(
        [(3600 + 1200 * i, 1500 + 1200 * i + 600 * j) for i in range(2) for j in range(6)]))}
    seen = 0
    for b in src.BOREHOLES:
        text = str(b)
        for name, xy in turbines.items():
            if name in text:
                assert str(xy[0]) in text and str(xy[1]) in text, (name, xy, text[:80])
                seen += 1
    assert seen >= 6
    assert s14.GRID is not None


def test_slope_table_uses_the_sand_that_the_text_names(out):
    for m in (1.0, 1.5, 2.0, 3.0):
        assert num(out, f"cut 1:{m}", "dry") == pytest.approx(m * math.tan(math.radians(36)), rel=1e-4)
    assert num(out, "T07 sand cut 1:1.5", "dry") == pytest.approx(
        1.5 * math.tan(math.radians(num(out, "spt T07", "phi"))), rel=1e-3)
    assert num(out, "spt T07", "phi") < 32


def test_corrected_estimate(out):
    more = 1580 * .3 * 6 * 25 + 12 * 25 * .5 * (45 * 30 - 1600) + 1580 * 40
    more += 3276 * (180 + .09 * 1200)
    assert more / 1000 == pytest.approx(num(out, "takeoff total", "more"), abs=.01)


def test_fresh_concrete_by_energy_balance():
    """Sum of heat given and taken is zero at the mixed temperature."""
    t = ex.mix(40, 45, 5, .5)
    given = .22 * (1900 * (40 - t) + 380 * (45 - t)) + 40 * (40 - t)
    taken = 82.5 * (t - 5) + 82.5 * (80 + t)
    assert given == pytest.approx(taken, rel=1e-9)
    assert t == pytest.approx(22.5, abs=.05)


def test_lot_rule_random_lots():
    assert ex.pass_share(96, 2, runs=50_000, seed=7) == pytest.approx(52, abs=1)
    assert ex.pass_share(97, 1, runs=50_000, seed=7) > 99.5


def test_well_and_brine(out):
    s = 4e-4 / (4 * math.pi * 1.5e-4) * math.log(2.25 * 1.5e-4 * 30 * 86400 / (.09 * 2e-4))
    assert s == pytest.approx(3.76, abs=.01)
    assert 2500 / .3 == pytest.approx(num(out, "RO 70 %", "mg"), rel=1e-3)


def test_strategy_table():
    assert .0807050 * 1.4 * 1000 + 229.32 == pytest.approx(342.3, abs=.1)
    assert 14 * 109.2 / .7 == pytest.approx(2184)
