"""Chapter 11 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch11 import lab_d, lessons, rotor
from plantp import wind as w

ROOT = Path(__file__).resolve().parents[2]
TEXT = {p.stem: p.read_text(encoding="utf-8")
        for p in (ROOT / "chapters" / "11").glob("_11-*.qmd")}
ALL = "\n".join(TEXT.values())


def printed(*items):
    for item in items:
        assert item in ALL, item


def test_inertia_from_the_mass_distribution():
    r = np.linspace(0, lessons.L_BLADE, 20001)
    mass_per_m = 2 * lessons.M_BLADE / lessons.L_BLADE * (1 - r / lessons.L_BLADE)
    assert np.trapezoid(mass_per_m, r) == pytest.approx(lessons.M_BLADE, rel=1e-6)
    j = 3 * np.trapezoid(mass_per_m * r ** 2, r)
    assert j == pytest.approx(lessons.J_ROTOR, rel=1e-6)
    assert j == pytest.approx(58.6e6, rel=1e-3)
    omega = 11.5 * math.pi / 30
    assert 0.5 * j * omega ** 2 / 1e6 == pytest.approx(42.5, abs=0.05)
    printed("[42.5 MJ]", "[58.6]", "[62.6]")


def test_best_inflow_angle_by_search():
    for ratio in (0.5, 2.0, 4.8, 8.0):
        phi1 = math.atan(1 / ratio)
        phi = np.linspace(1e-4, phi1, 200001)
        best = phi[np.argmax(np.sin(phi) ** 2 * np.sin(2 * (phi1 - phi)))]
        assert best == pytest.approx(2 / 3 * phi1, abs=1e-4)


def test_ring_power_coefficient_reaches_betz():
    ring = lambda p: 2 * math.sin(2 * p / 3) ** 3 / (math.sin(p) ** 2 * math.tan(p))
    assert ring(1e-3) == pytest.approx(16 / 27, rel=1e-5)
    # energy balance: annular rings of a whole rotor give Glauert's limit
    lam, x = 8.5, np.linspace(0.002, 1, 4000)
    cp = np.trapezoid([ring(math.atan(1 / (lam * q))) * 2 * q for q in x], x)
    assert cp == pytest.approx(w.glauert_cp_max(lam), abs=0.004)


def test_chord_and_twist_at_45_m():
    phi = 2 / 3 * math.atan(75 / (8 * 45))
    chord = 8 * math.pi * 45 * (1 - math.cos(phi)) / (3 * 0.88)
    assert chord == pytest.approx(4.0, abs=0.05)
    assert math.degrees(phi) == pytest.approx(7.85, abs=0.01)


def test_six_blades_give_less_power():
    b = rotor.blade()
    six = w.Blade(b.r, b.dr, b.chord, b.twist, b.radius, b.hub, 6)
    half = w.Blade(b.r, b.dr, b.chord / 2, b.twist, b.radius, b.hub, 6)
    three = w.bem(b, 8.0).cp
    assert w.bem(six, 8.0).cp == pytest.approx(0.40, abs=0.005)
    assert w.bem(six, 8.0).cp < three
    assert w.bem(half, 8.0).cp / three == pytest.approx(1.035, abs=0.015)
    assert three < w.glauert_cp_max(8.0) < 16 / 27


def test_time_constant_against_a_step():
    k = 3.107e6
    w0 = 8.5 * 9 / 75
    tau = lessons.J_M / (3 * k * w0)
    assert tau == pytest.approx(6.6, abs=0.05)
    # small step: linear theory and simulation with constant aerodynamic power
    p, om, t, dt = k * w0 ** 3, 0.99 * w0, 0.0, 0.001
    while w0 - om > 0.01 * w0 / math.e:
        om += dt * (p / om - k * om ** 2) / lessons.J_M
        t += dt
    assert t == pytest.approx(tau, rel=0.02)


def test_energy_series_and_bins():
    v, wd, rho = lab_d.hourly()
    c, h, e = lab_d.energy_by_bins(v, lab_d.pack_power)
    series = lab_d.pack_power(v).sum() / 1e3
    assert series == pytest.approx(18233, abs=1)
    assert e.sum() == pytest.approx(series, rel=0.001)
    site = lab_d.pack_power(w.density_equivalent_speed(v, rho)).sum() / 1e3
    assert site == pytest.approx(16769, abs=1)
    assert 12 * site / 1e3 == pytest.approx(201.23, abs=0.01)
    share = e[(c > 7) & (c < 13)].sum() / e.sum()
    assert share == pytest.approx(0.72, abs=0.001)
    printed("[16,769 MWh]", "[18,233 MWh]", "[201.2]", "[188.2]")


def test_jensen_conserves_volume_flow():
    ct, x, d, k = 0.852, 1200.0, 150.0, 0.05
    delta = w.jensen_deficit(ct, x, d, k)
    r0, rw = d / 2, d / 2 + k * x
    left = rw ** 2 * (1 - delta)
    right = r0 ** 2 * math.sqrt(1 - ct) + rw ** 2 - r0 ** 2
    assert left == pytest.approx(right, rel=1e-9)
    assert delta == pytest.approx(0.19, abs=0.001)


def test_worked_hour_and_the_turbine_behind():
    rho = 87500 / (287.05 * 304.15)
    assert rho == pytest.approx(1.002, abs=0.001)
    wind = 0.5 * rho * rotor.AREA * 9.5 ** 3
    assert 0.94 * 0.485 * wind / 1e6 == pytest.approx(3.46, abs=0.01)
    f = (1.002 / 1.225) ** (1 / 3)
    front, back = lab_d.pack_power(9.5 * f), lab_d.pack_power(9.5 * 0.81 * f)
    assert front == pytest.approx(3417, abs=5)
    assert back / front == pytest.approx(0.54, abs=0.01)


def test_planetary_ratio_by_rolling():
    # seen from the carrier: teeth passed on ring and sun are equal
    carrier, ring, sun = 1.0, 99, 21
    assert carrier + ring * carrier / sun == pytest.approx(w.planetary_ratio(21, 99))
    total = (1 + 99 / 21) * (1 + 97 / 23) * 101 / 30
    assert total == pytest.approx(100.4, abs=0.05)


def test_bearing_del_and_unbalance():
    assert (11 / 2.128) ** (10 / 3) == pytest.approx(239, abs=1)
    cycles = ((8, 100), (4, 1000), (2, 10000))
    for m, want in ((10, 6.7), (4, 6.1)):
        assert (sum(n * s ** m for s, n in cycles) / 600) ** (1 / m) == pytest.approx(want, abs=0.05)
    s = [22.00 * 22, 22.10 * 22, 21.95 * 22]
    vec = sum(q * complex(math.cos(a), math.sin(a)) for q, a in zip(s, (0, 2.0944, 4.18879)))
    assert abs(vec) == pytest.approx(2.91, abs=0.01)


def test_project_sheet():
    area = math.pi * 81 ** 2
    k = 0.5 * 1.056 * math.pi * 81 ** 5 * 0.4847 / 8.5 ** 3
    assert k / 1e3 == pytest.approx(4568, rel=0.002)
    v = (2 * 5e6 / (0.94 * 0.4847 * 1.056 * area)) ** (1 / 3)
    assert v == pytest.approx(10.03, abs=0.01)
    omega = 8.5 * v / 81
    assert k * omega ** 2 / 1e6 == pytest.approx(5e6 / 0.94 / omega / 1e6, rel=0.002)
    printed("[4568]", "[10.03]", "[5.06]", "[19,967]")


def test_exercise_answers():
    assert 0.5 * 1.056 * rotor.AREA * 343 / 1e6 == pytest.approx(3.20, abs=0.005)
    printed("[3.20 MW]", "[1.55 MW]", "[1.46 MW]")
    a = (1 - math.sqrt(0.3)) / 2
    assert 4 * a * (1 - a) ** 2 == pytest.approx(0.542, abs=0.0005)
    x = 75 / 0.05 * (math.sqrt((1 - math.sqrt(0.148)) / 0.1) - 1)
    assert w.jensen_deficit(0.852, x, 150.0, 0.05) == pytest.approx(0.1, abs=1e-6)
    g, c = 47.0, 94.0
    t = np.linspace(0.5, 6, 5501)
    assert t[np.argmin(c / t + g * t / 2)] == pytest.approx(2.0, abs=0.001)
    assert 1.15 ** (-10 / 3) == pytest.approx(0.63, abs=0.005)


def test_peak_thrust_at_the_true_rated_wind():
    cp, ct = 0.4847, 0.8523
    for rho, v_want, f_want in ((1.056, 10.56, 886), (1.225, 10.05, 931)):
        v = (2 * 5e6 / (0.94 * cp * rho * rotor.AREA)) ** (1 / 3)
        assert v == pytest.approx(v_want, abs=0.01)
        assert ct * 0.5 * rho * rotor.AREA * v ** 2 / 1e3 == pytest.approx(f_want, abs=1.5)
    printed("[931 kN]", "[886 kN]", "[93 MN·m]")


def test_tower_stress_and_bolt():
    m = 0.931 * 100
    assert m / 0.732 + 9.2 == pytest.approx(136, abs=0.6)
    f = 4 * m / (120 * 4.3) - 5.99 / 120
    assert f == pytest.approx(0.67, abs=0.005)
    # second route: sum of the bolt moments over the circle
    th = 2 * np.pi * np.arange(120) / 120
    pull = 4 * m / (120 * 4.3) * np.cos(th)
    assert (pull * 4.3 / 2 * np.cos(th)).sum() == pytest.approx(m, rel=1e-9)
    assert 0.12 * f * 1e3 == pytest.approx(80, abs=1)
    assert f * 120 / 144 == pytest.approx(0.56, abs=0.005)
    assert "923 kN" not in ALL and "92.3}" not in ALL


def test_rotor_sizes_from_the_blade_model():
    base = 931.0
    for thrust, want in ((874.0, -6.1), (973.0, 4.6)):
        assert 100 * (thrust / base - 1) == pytest.approx(want, abs=0.15)
    for d, want in ((136, -6.3), (162, 5.3)):
        assert 100 * ((d / 150) ** (2 / 3) - 1) == pytest.approx(want, abs=0.05)
    out = (ROOT / "companion/ch11/expected/lessons.txt").read_text(encoding="utf-8")
    assert "peak thrust 874 kN (-6.1 %)" in out and "peak thrust 973 kN (+4.6 %)" in out
    assert "1713 moves, 73 turns" in out and "18125 MWh" in out
    printed("[−6.1 %]", "[+4.6 %]", "۱۷۱۳ ساعت", "۷۳ دور", "[18,125 MWh]")


def test_bent_strip_and_cap():
    t = 13.5e6 / (45e9 * 0.005 * 0.9 * 1.39)
    assert t * 1e3 == pytest.approx(48, abs=0.5)
    kappa, x = 2 * 0.005 / 1.39, np.linspace(0, 73, 7301)
    assert np.trapezoid(kappa * x, x) == pytest.approx(19, abs=0.3)


def test_unbalance_by_components_and_speed():
    s = (484.0, 486.2, 482.9)
    u = math.hypot(s[0] - (s[1] + s[2]) / 2, math.sqrt(3) / 2 * (s[1] - s[2]))
    assert u == pytest.approx(2.91, abs=0.01)
    for rpm, want in ((11.5, 3.2), (9.74, 2.3)):
        assert 100 * 22 * (rpm * math.pi / 30) ** 2 / 1e3 == pytest.approx(want, abs=0.05)


def test_project_sheet_new_rows():
    top = 90.3 / 81 * 30 / math.pi
    assert top == pytest.approx(10.65, abs=0.02)
    assert top / 20 == pytest.approx(0.532, abs=0.001)
    assert 5 / 20 == 0.25 and 0.215 * 20 == pytest.approx(4.3)
    for d, hub, want in ((150, 100, 1.7), (162, 106, 2.0)):
        n = 2 * math.pi * (3 * (hub + d / 2) / 1e3) ** 2
        assert n == pytest.approx(want, abs=0.05)
        s = math.hypot(700, hub)
        assert 106 - 10 * math.log10(2 * math.pi * s * s) - 0.002 * s == pytest.approx(39.6, abs=0.05)


def test_cage_speed_by_rolling():
    # contact on the inner ring moves with the shaft, on the outer ring it rests
    d, big, beta = 0.2, 1.0, 0.3
    inner = (big - d * math.cos(beta)) / 2
    cage = 0.5 * inner / (big / 2)
    assert cage == pytest.approx(0.5 * (1 - d / big * math.cos(beta)))
    assert 6 * 19.25 * 0.8 == pytest.approx(92.4)


def test_two_wakes_and_the_wind_speed_uncertainty():
    assert math.hypot(0.1, 0.1) == pytest.approx(0.14, abs=0.002)
    assert 0.0079 / 0.1206 == pytest.approx(0.065, abs=0.001)
    assert 17183 / 16769 - 1 == pytest.approx(0.025, abs=0.0005)
