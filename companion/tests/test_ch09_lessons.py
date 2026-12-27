"""Chapter 9 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch09 import exercises as ex
from companion.ch09 import lessons as le

S2, S3, PI = math.sqrt(2), math.sqrt(3), math.pi


def test_rectifier_mean_by_averaging_and_closed_form():
    assert le.six_pulse_mean(400) == pytest.approx(3 * S2 / PI * 400, rel=1e-5)
    assert le.six_pulse_mean(690) == pytest.approx(932, abs=0.5)


def test_third_harmonic_limit_by_search():
    a = np.linspace(0, 2 * PI, 200001)
    ks = np.linspace(0, 0.4, 401)
    peaks = [np.max(np.sin(a) + k * np.sin(3 * a)) for k in ks[::4]]
    best = ks[::4][int(np.argmin(peaks))]
    assert best == pytest.approx(1 / 6, abs=0.005)
    assert 1 / min(peaks) == pytest.approx(2 / S3, rel=1e-3)
    assert ex.floor_dc(600) == pytest.approx(933, abs=0.5)
    assert ex.floor_dc(630) == pytest.approx(980, abs=0.5)
    assert ex.floor_dc(690) == pytest.approx(1073, abs=0.5)


def test_conduction_loss_by_integration():
    v0, r, i_pk, m, phi = 0.90, 0.55e-3, 6224.0, 0.98, math.acos(0.95)
    n = 200000
    th = (np.arange(n) + 0.5) * PI / n
    i = i_pk * np.sin(th)
    duty = 0.5 * (1 + m * np.sin(th + phi))
    p = np.sum((v0 * i + r * i * i) * duty) / n / 2
    assert p == pytest.approx(6311, abs=3)
    assert ex.cond_igbt(v0, r, i_pk, 0.931) == pytest.approx(p, rel=1e-4)


def test_efficiency_peak_and_one_hour():
    p = np.linspace(0.02, 1, 5000)
    eta = p / (p + ex.loss3(p))
    assert p[np.argmax(eta)] == pytest.approx(0.49, abs=0.005)
    assert eta.max() == pytest.approx(0.9860, abs=5e-5)
    assert 5000 * ex.loss3(0.968) == pytest.approx(82.3, abs=0.1)
    assert 4842e3 / S3 / 600 == pytest.approx(4659, abs=1)


def test_link_short_circuit_step_by_step():
    c, l, r, dt = 12e-3, 20e-6, 50e-3, 1e-8
    v, i, top, when = 1000.0, 0.0, 0.0, 0.0
    for k in range(150000):
        i += dt * (v - r * i) / l
        v -= dt * i / c
        if i > top:
            top, when = i, k * dt
    assert top == pytest.approx(12.1e3, rel=0.005)
    assert when == pytest.approx(0.56e-3, rel=0.02)


def test_precharge_heat_does_not_depend_on_r():
    def heat(r, v_src, v0, c=12e-3):
        dt, v, q = r * c / 20000, v0, 0.0
        for _ in range(400000):
            i = (v_src - v) / r
            q += i * i * r * dt
            v += i * dt / c
        return q
    one = heat(55, 1100, 0)
    assert one == pytest.approx(0.5 * 12e-3 * 1100 ** 2, rel=1e-3)
    assert heat(550, 1100, 0) == pytest.approx(one, rel=1e-3)
    two = heat(55, 550, 0) + heat(55, 1100, 550)
    assert two == pytest.approx(one / 2, rel=1e-3)          # exercise 37


def test_current_loop_follows_the_first_order_answer():
    l, r, w = 106.6e-6, 1.31e-3, 2 * PI * 300
    kp, ki, dt, i, z = w * l, w * r, 1e-7, 0.0, 0.0
    for _ in range(int(1e-3 / dt)):
        e = 1 - i
        z += e * dt
        i += dt * (kp * e + ki * z - r * i) / l
    assert i == pytest.approx(1 - math.exp(-w * 1e-3), abs=1e-3)
    assert kp == pytest.approx(0.20, abs=0.005)


def test_project_sheet():
    k = 600 / 630
    semi = 21.2 * k + 14.3 * k * k + 14.0 * k * 2.5 / 3
    assert semi == pytest.approx(44.3, abs=0.1)
    assert semi + 34.2 == pytest.approx(78.5, abs=0.1)
    assert 5000 / 5078.5 == pytest.approx(0.9845, abs=5e-5)
    l1 = 55.7 * 1.05 * 3 / 2.5
    assert l1 == pytest.approx(70.1, abs=0.1)
    par = l1 * 50.9 / (l1 + 50.9) * 1e-6
    assert 1 / (2 * PI * math.sqrt(par * 608e-6)) == pytest.approx(1188, abs=1)
    assert 192 * (1 - 78.5 / 83.8) == pytest.approx(12.1, abs=0.1)
    assert 11574 * 0.0015 > 12.1


def test_dip_rule_and_island():
    assert ex.dip(0.5) == pytest.approx((1.0, 0.458, 0.229), abs=1e-3)
    assert ex.dip(0.2)[1] == 0
    assert ex.dip(0.95)[0] == 0
    v = 1.0
    for _ in range(200):                        # constant power into R
        v = 0.5 * (v + 1.04 / v)
    assert v == pytest.approx(1.02, abs=5e-4)


def test_random_phase_sum():
    rng = np.random.default_rng(9)
    th = rng.uniform(0, 2 * PI, (20000, 40))
    s = np.abs(np.exp(1j * th).sum(axis=1))
    assert math.sqrt((s ** 2).mean()) == pytest.approx(math.sqrt(40), rel=0.02)
    t = np.abs(1 + np.exp(1j * th[:, 0]))
    assert t.mean() == pytest.approx(4 / PI, abs=0.02)


def test_weak_grid_by_iteration():
    want = {10: (.5, 3.2), 5: (0, 6.2), 3: (-2.6, 9.9), 2: (-11.8, 14.3)}
    for scr, pair in want.items():
        z = (1 + 10j) / math.sqrt(101) / scr
        for s, pct in zip((1 + 0j, 0.33j), pair):
            v = 1 + 0j
            for _ in range(3000):
                v += 0.3 * (1 + z * (s / v).conjugate() - v)
            assert 100 * (abs(v) - 1) == pytest.approx(pct, abs=0.06)
            assert le.two_bus(scr, s.real, s.imag) == pytest.approx(abs(v),
                                                                   abs=1e-6)


@pytest.mark.parametrize("v_dc, mirrored, want",
                         [(1300, False, 462), (1000, False, 311),
                          (1000, True, 676)])
def test_ripple_from_harmonics(v_dc, mirrored, want):
    m, n = 2 * S2 * 600 / S3 / v_dc, 200000
    x = np.arange(n) / n
    tri = np.abs(2 * ((60 * x) % 1) - 1)
    leg = []
    for k in range(3):
        a = 2 * PI * (x - k / 3)
        ref = m * (np.sin(a) + np.sin(3 * a) / 6)
        leg.append(np.where(ref > 0, (ref > tri) * 1.0,
                            (-ref > (tri if mirrored else 1 - tri)) * -1.0)
                   * v_dc / 2)
    c = np.fft.rfft(leg[0] - sum(leg) / 3)
    h = np.arange(len(c))
    c[:20] = 0
    c[1:] /= 2j * PI * 50 * h[1:] * 55.7e-6
    ripple = np.fft.irfft(c, n)
    peak = max(np.ptp(ripple[j:j + n // 60]) for j in range(0, n, n // 240))
    assert peak == pytest.approx(want, rel=0.03)


def test_ripple_values_printed_in_the_filter_lesson():
    for v_dc, want in ((1000, 299), (1151, 367), (1300, 462)):
        m = 2 * S2 * 600 / S3 / v_dc
        top = le.peak_to_peak(le.stack_ripple(m=m, v_dc=float(v_dc)))
        assert top == pytest.approx(want, abs=1)


def test_link_ripple_worst_point():
    m = 2 * S2 * 600 / S3 / 1300
    f = 2 * m * (S3 / (4 * PI)
                 + 0.909 ** 2 * (S3 / PI - 9 * m / 16))
    assert 1323 * math.sqrt(f) == pytest.approx(801, abs=2)


def test_link_fault_closed_form():
    a, w0 = 0.05 / 40e-6, 1 / math.sqrt(12e-3 * 20e-6)
    w = math.sqrt(w0 ** 2 - a ** 2)

    def v(t):
        return 1000 * math.exp(-a * t) * (math.cos(w * t)
                                          + a / w * math.sin(w * t))
    assert v(0.565e-3) == pytest.approx(604, abs=2)
    assert v(1e-3) == pytest.approx(209, abs=2)
    assert v(1.38e-3) == pytest.approx(0, abs=4)


def test_night_reactive_power():
    q = 5000 * ex.loss3(0.4)
    assert q == pytest.approx(28.9, abs=0.1)
    assert q * 4380 / 100 == pytest.approx(1267, abs=3)


def test_delayed_current_loop_as_a_difference_equation():
    b, h = 100 * PI / 0.128, 1 / 6000               # l 0.128, r 0.005 pu
    p = math.exp(-0.005 * b * h)
    g = (1 - p) / 0.005
    for bw, over in ((300, 2.3), (600, 49)):
        w = 2 * PI * bw
        i = z = old = top = 0.0
        for _ in range(60):
            e = 1 - i
            z += 0.005 * w * e * h
            new = 0.128 / (100 * PI) * w * e + z
            i, old = p * i + g * old, new
            top = max(top, i)
        assert 100 * (top - 1) == pytest.approx(over, abs=1.5)


def test_hotter_cells_months_and_aged_interface():
    assert le.hotter_cells(0.0) == 48
    assert le.hotter_cells(3.0) == 93
    a, b = le.thermal_year(), le.thermal_year(1.25)
    assert np.median(a["swing"]) == pytest.approx(46, abs=0.5)
    assert np.median(b["swing"]) == pytest.approx(53, abs=0.5)
    assert b["damage"] / a["damage"] == pytest.approx(2.1, abs=0.05)
    assert sum(a["share"]) == pytest.approx(1)


def test_sequences_clocks_spares_and_cut():
    assert 0.33 * 1.25e6 / (200 * PI * 12) == pytest.approx(55, abs=0.5)
    assert 1 - (0.7 * 0.77 - 0.3 * 0.33) / 0.77 == pytest.approx(0.43, abs=.01)
    rng = np.random.default_rng(3)
    s = np.exp(2j * PI * rng.random((40000, 10))).sum(axis=1) / 10
    rms = math.sqrt(np.mean(np.abs(s) ** 2))
    assert 1.42 * rms == pytest.approx(0.45, abs=0.01)
    more = (rng.poisson(1.31, 200000) > 2).mean()
    assert more == pytest.approx(0.146, abs=0.005)
    cut, wind, pv = le.share_the_cut()
    assert (cut, round(wind, 2), round(pv, 2)) == (8.0, 1.64, 1.36)
    assert wind + pv + 5 == pytest.approx(cut)


def test_filtered_current():
    f = le.filtered_current()
    assert 100 * f["thd"] == pytest.approx(1.42, abs=0.01)
    assert set(np.round(np.unique(f["leg"]))) == {-500, 0, 500}
    assert np.sqrt(np.mean(f["i"] ** 2)) == pytest.approx(1323 / 1.1, rel=0.01)


def test_exercise_file_is_current():
    assert ex.OUT.read_text(encoding="utf-8").splitlines() == ex.lines()
