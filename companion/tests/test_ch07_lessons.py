"""Chapter 7 (rewrite): the printed numbers, checked by a second route."""
import cmath
import math

import numpy as np
import pytest

from companion.ch07 import exercises as ex
from companion.ch07 import lessons as le

S3 = math.sqrt(3)
A = cmath.exp(2j * math.pi / 3)


def test_feeder_drop_by_the_exact_phasor():
    r, x, i = .125 * 5, .116 * 5, 20e6 / (S3 * 33e3 * .95)
    exact = abs(33e3 / S3 + i * complex(.95, -math.sin(math.acos(.95)))
                * complex(r, x)) * S3 - 33e3
    approx = (r * 20e6 + x * 20e6 * math.tan(math.acos(.95))) / 33e3
    assert approx == pytest.approx(494.3, abs=.5)
    assert exact == pytest.approx(approx, rel=.02)


def test_two_wattmeters_unbalanced_load():
    v = [230.94, 230.94 * A ** 2, 230.94 * A]
    z = [8 + 6j, 20, 5 - 3j]
    y = [1 / k for k in z]
    star = sum(a * b for a, b in zip(v, y)) / sum(y)
    i = [(a - star) * b for a, b in zip(v, y)]
    w = ((v[0] - v[1]) * i[0].conjugate()).real
    w += ((v[2] - v[1]) * i[2].conjugate()).real
    assert w == pytest.approx(sum(abs(a) ** 2 * b.real for a, b in zip(i, z)))


def test_two_wattmeters_printed_values():
    i = 230.94 / 10
    phi = math.atan2(6, 8)
    w1 = 400 * i * math.cos(phi + math.pi / 6)
    w2 = 400 * i * math.cos(phi - math.pi / 6)
    assert (w1, w2) == pytest.approx((3630, 9170), abs=6)
    assert S3 * (w2 - w1) == pytest.approx(3 * 6 * i * i)


def test_first_peak_by_integration():
    xr, w = 14.3, 2 * math.pi * 50
    dt, i, peak = 1e-6, 0.0, 0.0
    for k in range(20000):  # L = 1, R = w / xr, X = w
        i += dt * (math.sin(w * k * dt) - w / xr * i)
        peak = max(peak, i)
    steady = 1 / math.hypot(w, w / xr)
    assert peak / steady == pytest.approx(1.81, abs=.01)
    tau = xr / w * 1e3
    assert tau == pytest.approx(45.5, abs=.2)


def test_neutral_without_complex_numbers():
    a, b, c = 53.8, 26.9, 14.4
    want = math.sqrt(a * a + b * b + c * c - a * b - b * c - c * a)
    got = le.neutral((a * .23, b * .23, c * .23), (0, 0, 0))
    assert got == pytest.approx(want)
    assert le.neutral((10, 10, 10), (0, 0, 0)) == pytest.approx(0, abs=1e-9)
    assert le.neutral((2.3, 0, 0), (0, 0, 0)) == pytest.approx(10)
    assert le.neutral((2.3, 2.3, 0), (0, 0, 0)) == pytest.approx(10)


def test_project_sheet():
    p, q = le.schedule([d for d in le.LOADS if d.scenario == "S1"])
    assert p["a"] == pytest.approx(51.1, abs=.05)
    # proposal one: control load to b
    p1, q1 = dict(p), dict(q)
    p1["a"] -= 8
    p1["b"] += 8
    q1["a"] -= le.q_of(8, .95)
    q1["b"] += le.q_of(8, .95)
    assert [p1[k] for k in "abc"] == pytest.approx(
        [43.1, 48.7, 46.4], abs=.05)
    n1 = le.neutral(p1.values(), q1.values())
    assert n1 == pytest.approx(30.7, abs=.05)
    i1 = 6000 / (230 * .95)
    all_h = i1 * math.sqrt(1.43576 ** 2 - 1)
    assert math.hypot(n1, all_h) == pytest.approx(41.7, abs=.1)
    # proposal two: 2 kW of lamps on each phase
    p, q = le.lamps_only()
    assert [p[k] for k in "abc"] == pytest.approx([47.1, 42.7, 48.4], abs=.05)
    assert [q[k] for k in "abc"] == pytest.approx([26.4, 25.5, 25.2], abs=.05)
    amps = [1e3 * math.hypot(p[k], q[k]) / 230 for k in "abc"]
    assert amps == pytest.approx([235, 216, 237], abs=.5)
    # neutral by complex sum, triplens of the three lamps in phase
    z = sum(complex(p[k], -q[k]) * t / .23
            for k, t in zip("abc", (1, A ** 2, A)))
    assert abs(z) == pytest.approx(17.9, abs=.1)
    third = i1 * math.hypot(.80, .15)
    assert math.hypot(abs(z), third) == pytest.approx(28.6, abs=.1)
    worst = max(math.hypot(p[k], q[k]) for k in "abc")
    assert 160 < 3.75 * worst < 250
    assert 3 * worst / 250 == pytest.approx(.655, abs=.005)
    assert sum(p.values()) == pytest.approx(138.2)


def test_reactive_balance_from_the_units_outwards():
    # both power factors, outwards: units, unit transformers, cables, mains
    for q_unit, q_poc in ((48.9, 32.9), (35.2, 20.3)):
        q, s = q_unit, 0
        for _ in range(40):       # S on the outer side of each transformer
            q = q_unit - 22 * .06 * (math.hypot(100, q) / 22) ** 2 / 5.5
        q = q + 1.5 - .7
        bus = q
        for _ in range(40):
            q = bus - .003 * 126 - .12 * math.hypot(100, q) ** 2 / 126
        assert q == pytest.approx(q_poc, abs=.25)
    assert 22 * math.sqrt(5.5 ** 2 - (100 / 22) ** 2) == pytest.approx(
        68.1, abs=.1)


def poc(q):
    """Voltage at the POC by phasors, 1 pu grid behind 1000 MVA, X/R 10."""
    x = .1 / math.hypot(1, .1)
    z, v = complex(.1 * x, x), 1 + 0j
    for _ in range(60):
        v = 1 + z * (complex(1, q) / v).conjugate()
    return 100 * (abs(v) - 1)


def test_poc_voltage():
    assert [poc(q) for q in (.329, 0, -.329)] == pytest.approx(
        [3.7, .5, -2.9], abs=.05)


def test_resonance_orders():
    for sc, q, h in ((512, 1.51, 18.4), (512, 5.91, 9.3), (512, 16.5, 5.6),
                     (512, 20.9, 4.95), (344, 15.75, 4.7), (344, 17.95, 4.4)):
        xs, xc = 33 ** 2 / sc, 33 ** 2 / q
        assert h * xs == pytest.approx(xc / h, rel=.02)


def test_one_phase_feeder_drop():
    z, v = complex(.625, .58), 33e3 / S3
    for sign, pair in ((-1, 286), (1, 152)):
        i = 368 * complex(.95, sign * math.sin(math.acos(.95)))
        assert abs(v + z * i) - v == pytest.approx(pair, abs=2)


def test_load_flow_by_hand():
    # closed form for Q = 0 at the bus: 1 = V^2 + (X P / V)^2
    x = .1 + .12 / 1.26
    v2 = (1 + math.sqrt(1 - 4 * x * x)) / 2
    rows = le.ladder()
    assert rows[1]["bus"] == pytest.approx(.981, abs=5e-4)
    assert rows[1]["Q"] == pytest.approx(-9.2, abs=.05)
    assert rows[-1]["bus"] == pytest.approx(math.sqrt(v2), abs=2e-4)
    assert rows[-1]["Q"] == pytest.approx(-100 * .12 / 1.26 / v2, abs=.05)


def test_int_1_currents():
    assert 5e6 / S3 / 600 == pytest.approx(4811, abs=1)
    assert 5e6 / S3 / 690 == pytest.approx(4184, abs=1)
    assert 5e6 / S3 / 33e3 == pytest.approx(87.5, abs=.05)


def test_true_power_factor_and_harmonic_sum():
    n = np.arange(4000) * 2 * np.pi / 4000
    i = np.sin(n) + .75 * np.sin(3 * n)
    pf = np.mean(np.sin(n) * i) / math.sqrt(.5) / np.sqrt(np.mean(i * i))
    assert pf == pytest.approx(.8)
    one = .195
    for alpha, total in ((1, 4.30), (1.4, 1.78), (2, .92)):
        assert one * 22 ** (1 / alpha) == pytest.approx(total, abs=.02)


def test_exercise_line_current():
    assert ex.line(90e3, 400, .75) == pytest.approx(173, abs=.5)
    p = 57.142
    assert p ** 2 + (le.q_of(p, .95) + 7.749) ** 2 == pytest.approx(
        63 ** 2, rel=1e-3)
