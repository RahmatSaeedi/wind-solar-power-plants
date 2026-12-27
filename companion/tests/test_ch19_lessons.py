"""Chapter 19 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch19 import exercises as ex
from companion.ch19 import lab_d
from companion.ch19 import lessons as le
from plantp import storage as st


def test_current_solves_the_power_equation():
    for p, s, g, d in ((le.P_DIS, .5, 1, True), (le.P_DIS, .1, 1.8, True),
                       (le.P_CHG, .5, 1.3, False)):
        i = le.current(p, s, g, d)
        v = float(st.ocv(s)) - (1 if d else -1) * i * le.R * g
        assert v * i * le.N / 1e6 == pytest.approx(p, rel=1e-9)
    assert le.current(le.P_DIS, .5) == pytest.approx(161.2, abs=.05)
    assert le.current(le.P_DIS, .1, 1.8) == pytest.approx(167.8, abs=.05)


def test_the_year_closes_in_energy_and_heat():
    y = le.duty()
    ch, dis = y["ch"].sum(), y["dis"].sum()
    assert dis == pytest.approx(10817, abs=1)
    assert ch * le.ETA - dis / le.ETA == pytest.approx(y["soc"][-1] - 4, abs=1e-6)
    q = 8 * le.heat_year(1.0).sum() / 1000
    dc = le.ledger(1.0)["cell"]
    # heat of the cells against the DC loss of the 0.5 C cycle
    assert q == pytest.approx(dis / le.ETA * (1 / dc - 1), rel=.08)


def test_container_balance_with_small_steps():
    t, _, sun = le.weather()
    q = le.heat_year(1.8)
    k0 = int(np.argmax(le.cooling(1.8, 120.0)[0]))
    k = np.arange(k0 - 48, k0 + 6)
    x, top = 25.0, 0.0
    for j in k:
        for _ in range(60):
            gain = q[j] + 3 + sun[j] + 1.5 * (t[j] - x)
            r = min(max(gain + 6 * 60 * (x - 25), 0), 120)
            x += (gain - r) / 6 / 60
            top = max(top, x)
    assert le.cooling(1.8, 120.0)[0].max() == pytest.approx(25.0, abs=.05)
    assert top == pytest.approx(25.0, abs=1.0)
    assert le.cooling(1.8, 60.0)[0].max() == pytest.approx(34.9, abs=.05)


def test_auxiliaries():
    a = le.aux()
    assert a["cool_mwh"] == pytest.approx(216, abs=.6)
    assert a["heat_mwh"] == pytest.approx(169, abs=.6)
    assert le.aux(1.8)["cool_kw"] == pytest.approx(320, abs=1)
    assert a["heat_kw"] == pytest.approx(223, abs=.6)
    assert a["cool_mean_kw"] == pytest.approx(25, abs=.5)


def test_rise_time_step_by_step():
    x, t = 0.0, 0.0
    while x < 10:
        x += (61 - 1.5 * x) / 6 / 3600
        t += 1 / 60
    assert le.rise_time(61) == pytest.approx(t, abs=.1)
    assert t == pytest.approx(68, abs=.5)


def test_sizing_and_blocks():
    assert le.usable(40, 1) == pytest.approx(29.7, abs=.05)
    assert le.short_year(40, 25, .02) == pytest.approx(7.9, abs=.05)
    assert min(le.with_blocks(y, (8, 13)) for y in range(16)) > 25
    assert le.with_blocks(8, []) < 25 < le.with_blocks(7, [])
    assert le.with_blocks(12, (8,)) > 25 > le.with_blocks(13, (8,))


def test_offer_of_the_sheet():
    e = 13 * 8 * 416 * 314 * 3.2 / 1e6
    assert e == pytest.approx(43.47, abs=.01)
    assert le.usable(e, .75) == pytest.approx(24.2, abs=.05)
    assert le.short_year(e, 25, .025) == pytest.approx(9.0, abs=.02)
    i = le.current(le.P_DIS, .5, 1.8, True, 13 * 8 * 416)
    assert le.box_heat(i, 1.8, 13 * 416) == pytest.approx(89, abs=.5)


def test_health_band_and_mean_path():
    b = le.health_band([10])[10]
    assert b[1] == pytest.approx(float(le.health(10)), abs=.01)
    assert b[0] == pytest.approx(.736, abs=.002)
    assert b[3] == pytest.approx(.48, abs=.01)


def test_soc_error():
    e = le.month_of_counting(.05, False)
    assert abs(e[-1]) == pytest.approx(100 * .05 * 720 / 314, abs=.05)
    assert np.abs(le.month_of_counting(.05, True)).max() == pytest.approx(.88, abs=.01)


def test_chain_by_simulation():
    rng = np.random.default_rng(7)
    for p in (.5, .9):
        n = 1 + sum(np.minimum(rng.geometric(1 - p, 200000) - 1, 26).mean() for _ in range(2))
        assert le.chain(p) == pytest.approx(n, rel=.01)


def test_pair_of_detectors_by_simulation():
    rng, lam, t = np.random.default_rng(3), .4, 1.0      # large rate for speed
    a, b = rng.exponential(1 / lam, (2, 400000))
    both = np.clip(t - np.maximum(a, b), 0, None).mean() / t
    assert both == pytest.approx(ex.silent(lam, t)[1], rel=.3)
    assert ex.silent(.05, 1, .05)[1] == pytest.approx(.0021, abs=5e-5)


def test_controller_rule_and_limits():
    y = lab_d.year()
    assert (y["soc"] >= 4 - 1e-9).all() and (y["soc"] <= 36 + 1e-9).all()
    assert ((y["ch"] > 0) & (y["dis"] > 0)).sum() == 0


def test_exercise_answers():
    assert ex.pulse_v(100, .5, 60) == pytest.approx(3.212, abs=5e-4)
    assert [round(x) for x in ex.bases(8000)] == [199, 215, 269]
    assert ex.chain_inf(.5) == 3
    assert math.ceil(1150 / 3.060) == 376
    assert le.series_voltage(377) < 1150 < le.series_voltage(378)


def test_pulse_by_small_steps():
    c, v1, dt = le.C, 0.0, 0.01
    for _ in range(6000):
        v1 += dt * (100 * c.r1 - v1) / (c.r1 * c.c1)
    assert float(ex.st.ocv(.5)) - 100 * c.r0 - v1 == pytest.approx(ex.pulse_v(100, .5, 60), abs=1e-4)


def test_lot_acceptance_by_drawing_samples():
    rng = np.random.default_rng(11)
    for p, want in ((.005, .870), (.01, .644), (.02, .284)):
        bad = rng.binomial(125, p, 200000)
        assert (bad <= 1).mean() == pytest.approx(want, abs=.005)


def _text():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / "chapters"
    files = [root / "19-battery-storage.qmd", *sorted((root / "19").glob("_19-r*.qmd"))]
    return "\n".join(f.read_text(encoding="utf-8") for f in files)


def test_numbers_printed_in_the_chapter():
    t = _text()
    i = le.current(le.P_DIS, .5, 1.8)
    heat = le.box_heat(i, 1.8)
    n6 = 4000 * .8 ** -1.3
    for s in (f"[{i:.0f} A]", f"= {heat:.0f}", f"[{heat + 24:.0f} kW]", f"= {n6:.0f}",
              f"[{100 * le.health_band([10])[10][0]:.1f} %]",
              f"[{8 * 120 / 3:.0f} kW]", f"{75 - 35 / .86:.1f}"):
        assert s in t, s


def test_one_cycle_closes_in_energy():
    """Charge less delivery equals the sum of the separate losses."""
    for g in (1.0, 1.3, 1.8):
        r = le.cycle(g)
        lost = r["heat_in"] + r["heat_out"] + r["path"]
        assert r["in"] - r["out"] == pytest.approx(lost, abs=.02)
    assert le.cycle(1.0)["out"] == pytest.approx(31.17, abs=.02)


def test_leak_is_seen_first_at_the_floor():
    assert le.leak_gap(8, .1) < 30 < le.leak_gap(9, .1)
    assert le.leak_gap(34, .9) < 30.5 and le.leak_gap(36, .9) > 29.5


def test_cost_of_storage_by_hand():
    v = [1.07 ** -y for y in range(1, 16)]
    for cost, om, eta, fade, want in ((12500, .025, .85, .025, 187.7),
                                      (14000, .02, .88, .018, 188.2)):
        c = cost + sum(om * cost * x for x in v)
        e = sum(40.13 * .8 * eta ** .5 * 365 * (1 - fade * y) * x
                for y, x in enumerate(v, 1))
        assert 1000 * c / e == pytest.approx(want, abs=.1)
