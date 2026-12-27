"""Chapter 17 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch17 import exercises as ex
from companion.ch17 import lessons as le
from companion.ch17 import sources as src


@pytest.fixture(scope="module")
def year():
    return le.load(), le.plant()


def test_area_under_duration_curve_is_the_energy(year):
    load, _ = year
    curve = np.sort(load)[::-1]
    assert np.trapezoid(curve) + (curve[0] + curve[-1]) / 2 == pytest.approx(245_178, abs=2)
    assert curve[0] == pytest.approx(51.83, abs=.01)
    assert load.sum() / curve[0] == pytest.approx(4730, abs=1)
    assert np.searchsorted(-curve, -45) == 142


def test_hour_is_the_mean_of_its_quarters(year):
    load, _ = year
    q = src.regional_15min()
    assert q.reshape(-1, 4).mean(axis=1) == pytest.approx(load)
    assert q.max() == pytest.approx(53.33, abs=.01)


def test_peaks_do_not_add():
    c = src.regional()
    parts = sum(c[k].max() for k in ("town", "pump", "industry"))
    assert parts == pytest.approx(56.92, abs=.01)
    assert c["total"].max() / parts == pytest.approx(.911, abs=.001)


def test_growth_year_by_year():
    s, n = 51.83 / .92, 0
    while s * 1.02 ** (n + 1) < 63:
        n += 1
    assert n == 5
    assert le.years_to(63, 51.83 / .92, .02) == pytest.approx(5.64, abs=.01)
    assert le.years_to(63, 51.83, .02) == pytest.approx(9.85, abs=.02)


def test_net_flow_balance(year):
    load, gen = year
    x = gen - load
    up, down = x[x > 0].sum(), -x[x < 0].sum()
    assert up - down == pytest.approx(gen.sum() - load.sum())
    assert (up / 1e3, down / 1e3) == pytest.approx((116.2, 66.1), abs=.05)
    assert np.minimum(gen, load).sum() / 1e3 == pytest.approx(179.1, abs=.05)
    assert x.max() == pytest.approx(82.8, abs=.05)


def test_guaranteed_cap_needs_the_minimum_of_the_same_interval(year):
    load, gen = year
    quarter = src.regional_15min()
    g4 = np.repeat(gen, 4)
    assert quarter.min() == pytest.approx(15.105, abs=.001)
    for limit in (50, 60, 90):
        good, bad = limit + quarter.min(), limit + load.min()
        assert (np.minimum(np.full(35040, 100.), good) - quarter).max() <= limit + 1e-9
        assert (np.minimum(np.full(35040, 110.), bad) - quarter).max() > limit
        assert (np.minimum(g4, good) - quarter).max() <= limit + 1e-9
    assert 90 + quarter.min() == pytest.approx(105.1, abs=.05)


def test_moving_cap_loses_less(year):
    _, gen = year
    g4, q = np.repeat(gen, 4), src.regional_15min()
    for limit, fixed, moving in ((50, 13.27, 4.51), (60, 7.01, 1.64)):
        a = np.maximum(g4 - limit - 15.105, 0).sum() / 4e3
        b = np.maximum(g4 - limit - q, 0).sum() / 4e3
        assert (a, b) == pytest.approx((fixed, moving), abs=.006)


def test_voltage_by_the_quadratic():
    """|V| at the plant with P, Q sent there:
    V^4 - V^2 (1 + 2(RP + XQ)) + |Z|^2 S^2 = 0; the regional bus follows
    from the plant end by subtracting the drop of the line."""
    z = le.grid_z() + le.Z_LINE
    for q, bus, plant in ((0, .3, .8), (32.87, 3.5, 4.5), (-32.87, -3.1, -3.2)):
        p, qq = 1.0, q / 100
        b = 1 + 2 * (z.real * p + z.imag * qq)
        v = math.sqrt((b + math.sqrt(b * b - 4 * abs(z) ** 2 * (p * p + qq * qq))) / 2)
        at_bus = abs(v - le.Z_LINE * complex(p, -qq) / v)
        assert (100 * (at_bus - 1), 100 * (v - 1)) == pytest.approx((bus, plant), abs=.05)
        assert le.ends(100, q) == pytest.approx((at_bus, v), abs=1e-6)


def test_line_loss_from_the_current(year):
    _, gen = year
    amp = gen * 1e6 / (math.sqrt(3) * 132e3)
    loss = (3 * .8472 * amp ** 2).sum() / 1e6
    assert loss == pytest.approx(754, abs=1)
    assert .8472 * (gen.mean() / 132) ** 2 * 8760 == pytest.approx(484, abs=1)


def test_hosting_limits():
    p = 107.955
    q = p * math.tan(math.acos(.95))
    assert (le.R * p + le.X * q) / 132 ** 2 == pytest.approx(.011, abs=1e-5)


def test_critical_load_hour_by_hour():
    soc, hours = .90, 0
    while soc - .3 / .93 / 40 >= .10 - 1e-12:
        soc -= .3 / .93 / 40
        hours += 1
    assert hours == 99                        # 99.2 h in the formula
    assert le.soc_needed(300, 24) == pytest.approx(29.35, abs=.05)
    assert le.BAT_MWH == 420 and 80 + le.BAT_WEEK == 195
    assert le.soc_needed(195, 24) == pytest.approx(22.6, abs=.05)


def test_worst_day_of_the_idle_battery():
    from companion.ch19.lessons import idle
    s = np.r_[idle(), idle()[:23]]
    slow = max(s[k:k + 24].sum() for k in range(8760)) / 1000
    assert le.worst_day() == pytest.approx(slow)
    assert slow == pytest.approx(3.44, abs=.005)
    assert slow < .223 * 24                    # an hour is not a day
    assert 4 + slow / .93 == pytest.approx(7.7, abs=.05)


def test_own_loads_row_by_row():
    rows = [45 * 24, 20 * 24, 15 * 12, 230 * 24, 60 * 8, 40 * 10, 50 * 14, 35 * 9, 25 * 16]
    assert sum(rows) * 365 / 1000 == pytest.approx(3488, abs=1)
    assert le.own_hourly().sum() == pytest.approx(3488, abs=1)
    assert 1000 * le.own_hourly().max() == pytest.approx(445)


def test_requirement_002_by_simulation():
    rng = np.random.default_rng(17)
    ratio = 1 + le.model_error() * rng.standard_normal(200_000)
    assert (ratio < .97).mean() == pytest.approx(1 / 7, abs=.015)
    assert (ratio < .95).mean() == pytest.approx(.044, abs=.004)


def test_lower_cap(year):
    """85 MW instead of 100 at the connection point, on the net series."""
    _, gen = year
    assert np.maximum(gen - 85, 0).sum() == pytest.approx(2949, abs=1)


def test_rooftop_panels_move_the_limit():
    assert ex.rooftop(0)[0] == pytest.approx(56.34, abs=.01)
    assert ex.rooftop(20) == pytest.approx((51.53, 17, 10.15), abs=.01)


def test_register_counts():
    reg = le.REGISTER
    assert len(reg) == 12
    assert sum(r[1] == "open" for r in reg) == 7
    assert sum(r[1] == "open" and r[2] == "must" for r in reg) == 5
    assert sum(r[2] == "must" for r in reg) == 9
    assert sum(r[5] in ("commissioning", "operation") for r in reg) == 12
    ids = [i for ph in le.FIRST_PROOF.values() for i in ph]
    assert sorted(ids) == [r[0] for r in reg]
    assert sum(len(le.FIRST_PROOF[k]) for k in ("design", "procurement", "construction")) == 7


def test_factory(year):
    _, gen = year
    f = src.factory()
    used = np.minimum(f, gen)
    assert used.sum() / f.sum() == pytest.approx(.762, abs=.001)
    assert (f - used).max() == pytest.approx(24.5, abs=.05)


def test_project_sheet(year):
    _, gen = year
    g4, q = np.repeat(gen, 4), src.regional_15min()
    for lim, want in ((60 + q.min(), 287.4), (60 + q, 292.8)):
        e = np.minimum(g4, lim)
        loss = .8472 * (e / 132) ** 2
        assert 295.14 - (g4 - e + loss).sum() / 4e3 == pytest.approx(want, abs=.06)


def test_pumps_at_night_raise_the_peak():
    assert ex.shifted_pumps(18)[0] > ex.shifted_pumps(6)[0] > ex.shifted_pumps(22)[0]
    assert ex.shifted_pumps(18) == pytest.approx((53.2, 18), abs=.05)
