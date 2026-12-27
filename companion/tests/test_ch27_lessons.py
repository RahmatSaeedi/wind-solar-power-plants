"""Chapter 27 (rewrite): the printed numbers, checked by a second route."""
import cmath
import math

import numpy as np
import pytest

from companion.ch27 import examples_n as en
from companion.ch27 import exercises as ex
from companion.ch27 import lessons as le
from companion.ch27 import sources as src
from plantp import pq

A = cmath.exp(2j * math.pi / 3)


def test_resonance_by_hand_and_by_the_peak():
    # the units' transformers make their capacitors look larger
    for n in (7, 8, 11):
        h = le.h_peak(n)
        q = .8 + n * .2 / (1 - h * h * le.X_UNIT * .2 / 33 ** 2)
        assert math.sqrt(325.7 / q) == pytest.approx(h, rel=.01)
    assert le.h_peak(0) == pytest.approx(20.2, abs=.1)
    assert le.h_peak(11) == pytest.approx(9.6, abs=.05)


def test_worst_unit_count():
    assert max(range(12), key=lambda n: le.amp(11, n)) == 7
    assert max(range(12), key=lambda n: le.amp(13, n)) == 4
    # the count, not the height, survives another resistance rule
    assert ex.count(326, 11, .8, .2) == pytest.approx(7, abs=.5)
    assert ex.count(326, 13, .8, .2) == pytest.approx(3.6, abs=.1)


def test_both_halves_and_the_damped_filter():
    qb = le.cable_mvar()["B"]
    for qc in (.8, qb):
        w = max(le.amp(h, n, s, qc=qc, filters=(le.DAMPED,))
                for h in le.ORDERS for n in range(12) for s in le.GRID)
        assert 1.8 < w < 2.0
    # aimed at the 11th only it lifts the 7th
    assert le.amp(7, 11, filters=(le.DAMPED11,)) == pytest.approx(7.2, abs=.05)


def test_filter_parts_and_view_from_the_grid():
    c, l, xc, xl = pq.tuned_filter(5, 4.7, 33)
    assert 1 / (2 * math.pi * math.sqrt(c * 1e-6 * l * 1e-3)) / 50 == pytest.approx(4.7)
    assert 33 ** 2 / (xc - xl) == pytest.approx(5)
    assert math.sqrt(xc / (xl + .12 * 33 ** 2 / 63)) == pytest.approx(4.29, abs=.005)


def test_voltage_steps_closed_form():
    # V^2 solves a quadratic; compare with the iteration
    for s in (900, 1000, 1500):
        r, x = le.grid_pu(s)
        p, q = 1.0, .33
        b = 1 + 2 * (r * p + x * q)
        v2 = (b + math.sqrt(b * b - 4 * (r * r + x * x) * (p * p + q * q))) / 2
        assert le.solve_v(100, 33, s) == pytest.approx(math.sqrt(v2), abs=1e-6)
    assert 100 * (le.solve_v(100, 33, 900) - 1) == pytest.approx(4.7, abs=.05)
    assert 100 * (le.solve_v(100, 33, 1500) - 1) == pytest.approx(2.7, abs=.05)


def test_dip_through_the_delta():
    va, vb, vc = .3, A * A, A
    once = [abs(va - vb), abs(vb - vc), abs(vc - va)]
    assert sorted(k / math.sqrt(3) for k in once) == pytest.approx([.681, .681, 1.0], abs=.001)
    assert (.3 + 2) / 3 == pytest.approx(.767, abs=.001)


def test_share_of_the_plant_is_recovered():
    w = src.week()
    m = (w["hour"] >= 10) & (w["hour"] < 14)
    k, c = np.polyfit(w["p_mw"][m] ** 2, w["v5_pct"][m] ** 2, 1)
    assert math.sqrt(k) * 100 == pytest.approx(.80, abs=.03)
    assert math.sqrt(c) == pytest.approx(1.0, abs=.02)
    assert en.plant_coefficient(w["p_mw"], w["v5_pct"])[1] == pytest.approx(0, abs=1e-9)
    assert math.sqrt(1.84 ** 2 - .18 ** 2) == pytest.approx(1.83, abs=.002)


def test_reactive_power_at_low_voltage():
    assert math.sqrt((121 * .9) ** 2 - 1e4) == pytest.approx(43.1, abs=.05)
    assert 100 * math.tan(math.acos(.95)) == pytest.approx(32.9, abs=.05)


def test_damping_and_boost():
    lam = math.log(2.06 / 1.41)
    assert lam / math.sqrt(4 * math.pi ** 2 + lam ** 2) == pytest.approx(.06, abs=.001)
    u = .5
    for _ in range(200):                      # iterate instead of solving
        u = .5 * u + .5 * (.5 + 121 / 900 * 2 * (1 - u))
    assert u == pytest.approx(.606, abs=.001)


def test_allocations_fill_the_level():
    s = [100, 40, 260, 200]
    e = [3 * (k / 600) ** (1 / 1.4) for k in s]
    assert pq.summation(e, 1.4) == pytest.approx(3)


def test_auxiliary_board_scales_with_the_drives():
    ex.OUT.clear()
    ex.steps()
    assert "thd=12.545" in ex.OUT[0]
    assert 12.545 * 60 / 160 == pytest.approx(4.70, abs=.01)


def test_availability_and_telemetry():
    assert 100 * (1 - 53 / 8730) == pytest.approx(99.39, abs=.005)
    assert 100 * (1 - 44 / 8730) < 99.5
    assert 900 / (.009 * 151200) == pytest.approx(.66, abs=.005)


def test_percentile_of_two_weeks_together():
    rng = np.random.default_rng(3)
    for _ in range(50):
        a, b = rng.gamma(9, .15, 1008), rng.gamma(9, .13, 1008)
        lo, hi = sorted(np.percentile(k, 95) for k in (a, b))
        assert lo - 1e-3 <= np.percentile(np.r_[a, b], 95) <= hi + 1e-3


def quadratic(p, q, s):
    r, x = le.grid_pu(s)
    b = 1 + 2 * (r * p + x * q)
    return math.sqrt((b + math.sqrt(b * b - 4 * (r * r + x * x) * (p * p + q * q))) / 2)


def test_cloud_from_thirty_to_nothing():
    for s, want in ((900, -.49), (1000, -.25), (1500, -.23)):
        got = 100 * (le.solve_v(0, 0, s) - le.solve_v(30, 0, s))
        assert got == pytest.approx(100 * (1 - quadratic(.3, 0, s)), abs=1e-4)
        assert got == pytest.approx(want, abs=.006)


def test_two_reactive_limits():
    # by hand: apparent power at the connection point over its voltage
    assert math.hypot(100, 32.9) / .9 == pytest.approx(117, abs=.1)
    p, q, v, share = le.chain(.9, 100, 32.9)
    assert share < 1 and share == pytest.approx(math.hypot(p, q) / v / 121, rel=1e-6)
    assert v > .98          # the terminals are not at 0.9
    assert le.most_q(.9, "current") == pytest.approx(44.9, abs=.05)
    assert le.most_q(.9, "maker") == pytest.approx(20.7, abs=.05)
    assert le.most_q(1.0, "maker") == pytest.approx(24.6, abs=.05)


def test_resonance_rests_on_the_converter_model():
    worst = [max(le.amp(11, n, x_conv=x) for n in range(12)) for x in (0, .6, .3, .15)]
    assert worst == sorted(worst, reverse=True) and worst[-1] < 1.5
    # the damped filter does not depend on it
    for x in (0, .15, .3, .6, 1):
        assert max(le.amp(h, n, x_conv=x, filters=(le.DAMPED,)) for h in le.ORDERS for n in range(12)) < 2


def test_switching_a_filter_in():
    # exercise 35; peak = peak voltage over the root of (coil + grid) x capacitor
    _, _, xc, xl = pq.tuned_filter(5, 4.7, 33)
    h = math.sqrt(xc / (xl + 33 ** 2 / 325.7))
    assert h == pytest.approx(4.08, abs=.01)
    assert math.sqrt(2) * 33e3 / math.sqrt(3) / math.sqrt(xc * (xl + 33 ** 2 / 325.7)) == pytest.approx(480, abs=6)


def test_dead_band_points_spoil_the_droop():
    f = src.frequency_event()
    good = pq.droop_fit(f["f"] - 50, (f["p"] - 80) / 100, .2)
    over = f["f"] > 50
    bad = -100 / (np.polyfit(f["f"][over], f["p"][over], 1)[0] * 50)
    good = good if np.isscalar(good) else good[0]
    assert good == pytest.approx(3.98, abs=.02) and 100 * bad == pytest.approx(6.9, abs=.05)


def test_windy_evening():
    out = {h: pq.summation(le.at_connection(h, 1000, ((8, 0, .8), (4, 0, .8))), le.ALPHA[h]) for h in le.ORDERS}
    assert out[5] == pytest.approx(.29, abs=.005) and out[11] == pytest.approx(.98, abs=.006)
    assert out[11] > 3 * out[5]


def test_interval_from_whole_days():
    w = src.week()
    m = (w["hour"] >= 10) & (w["hour"] < 14)
    p, v = w["p_mw"][m], w["v5_pct"][m]
    # leave one day out: the spread between days is wider than the points say
    day = np.arange(len(w["p_mw"]))[m] // 144
    b = np.array([100 * en.plant_coefficient(p[day != k], v[day != k])[1] for k in range(7)])
    se = math.sqrt(6 / 7 * ((b - b.mean()) ** 2).sum())
    assert 2 * 1.645 * se > .86 - .74
    assert .6 < b.min() and b.max() < .95


def test_eye_is_slow_to_see_slow_changes():
    assert le.eye_response(8.8) == pytest.approx(1, abs=.01)
    assert le.eye_response(20) == pytest.approx(.36, abs=.02)
    assert le.eye_response(.575) < .12
