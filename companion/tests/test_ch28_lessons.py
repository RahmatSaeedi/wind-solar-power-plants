"""Chapter 28 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch18 import lessons as l18
from companion.ch26 import lessons as l26
from companion.ch27 import lessons as l27
from companion.ch28 import exercises as ex
from companion.ch28 import lessons as le
from companion.ch28 import targets as tg
from companion.ch28.network import Plant
from plantp import gridstudy as gs

S3 = math.sqrt(3)


def test_fixed_point_and_newton_agree():
    net = Plant(900)
    p, q = {"wind": 5.0, "pv": 4.2}, {"wind": 1.0, "pv": 1.5}
    a, b = net.solve(p, q, .95), net.solve(p, q, .95, newton=True)
    assert np.allclose(a["v"], b["v"], atol=1e-5)
    # power balance: what the units give is what arrives plus what is lost
    assert 12 * 5 + 10 * 4.2 == pytest.approx(a["poc"].real + a["loss"], abs=.02)


def test_units_reactive_power_by_hand():
    """I^2 X of every part against the load flow (worked example 1)."""
    hand = ex.q_needed_by_hand()["total"]
    lo, hi = 40.0, 60.0
    for _ in range(20):
        m = (lo + hi) / 2
        r = Plant(1000).solve({"wind": 4.7, "pv": 4.57}, {"wind": m / 22, "pv": m / 22})
        lo, hi = (m, hi) if r["poc"].imag < 32.87 else (lo, m)
    assert hand == pytest.approx(lo, rel=.03)


def least_at(share, target, derate=1.0, bank=(0.0, 0.0), volts=(.90, 1.0, 1.05)):
    return min(tg.hold(e, share, target, derate, bank)[1]["poc"].imag for e in volts)


def test_reactive_answer_of_the_letter():
    assert least_at(.33, 1.04) == pytest.approx(22.7, abs=.1)
    assert least_at(.45, 1.04) > 32.87          # the first answer, as new


def test_the_final_check_of_the_studio_can_fail():
    """Hot day and an aged capacitor, both routes, target 1.04."""
    aged = lambda q: (.95 * q, .95 * q)
    assert least_at(.33, 1.04, bank=(5.5, 5.5)) > 32.87          # chosen as new
    assert least_at(.33, 1.04, .9, aged(5.5)) < 32.87            # and rejected
    assert least_at(.33, 1.04, .9, aged(6)) > 32.87
    assert least_at(.33, 1.03, .9, aged(6)) < 32.87              # the target is part of it
    assert least_at(.45, 1.04, .9) < 32.87 and least_at(.55, 1.04, .9) < 32.87
    assert least_at(.55, 1.05, .9) > 32.87


def test_four_voltages_do_not_show_the_worst_case():
    """Same bank, 61 voltages: 1.04 fails between the round points, 1.045 holds."""
    fine = [.90 + .0025 * k for k in range(61)]
    q = lambda goal, der=.9, b=5.7: [tg.hold(e, .33, goal, der, (b, b))[1]["poc"].imag for e in fine]
    low = q(1.04)
    assert min(low) == pytest.approx(31.2, abs=.05) and sum(x < 32.87 for x in low) == 14
    assert min(q(1.045)) == pytest.approx(33.06, abs=.05)
    assert min(q(1.045, 1.0, 6.0)) == pytest.approx(34.5, abs=.05)


def test_tap_changer_holds_its_target():
    for e, goal in ((.90, 1.04), (1.05, 1.0)):
        r = tg.hold(e, .33, goal)[1]
        assert max(abs(v - goal) for v in r["v"][2:4]) < .013
        assert r["poc"].real == pytest.approx(100, abs=.05)


def test_one_node_with_reactive_power():
    """The quartic of the lesson against a plain fixed point on V = E + Z (S/V)*."""
    z = gs.thevenin(900, 6)
    v = 1 + 0j
    for _ in range(200):
        v = 1 + z * np.conj((1 + .329j) / v)
    b, c = 1 + 2 * (z.real + .329 * z.imag), abs(z) ** 2 * (1 + .329 ** 2)
    assert abs(v) == pytest.approx(math.sqrt((b + math.sqrt(b * b - 4 * c)) / 2), abs=1e-6)
    assert abs(v) == pytest.approx(1.047, abs=.0005)


def test_grid_returns_before_the_tap_moves():
    net = tg.net_with((-.0875, -.0875), (6, 6))
    def unit(q):
        return max(net.solve({"wind": 5, "pv": 4.2}, {"wind": q, "pv": q}, 1.0)["vu"])
    assert unit(1.815) == pytest.approx(1.18, abs=.003)
    assert unit(0) > 1.1 > unit(-1.815)


def test_one_transformer_out():
    p = math.sqrt(63 ** 2 - (.33 * 57 + .12 * 63) ** 2)          # by hand, 132 kV side to 33 kV side
    r = Plant(coupler=True, out=("T1",)).solve({"wind": 2.62, "pv": 2.62}, {"wind": 1.25, "pv": 1.25})
    assert p == pytest.approx(57, abs=1)
    assert r["poc"].real == pytest.approx(57, abs=.6)
    ex_ = np.asarray(l18.export())
    assert 87.6 * np.clip(ex_ - 57, 0, None).mean() == pytest.approx(223, abs=6)


def test_one_bank_out():
    """92 MW: hot day, the remaining bank aged."""
    q = min(tg.hold(e, .33, 1.04, .9, (5.7, 0), 92.0)[1]["poc"].imag for e in (.90, .95, 1.0, 1.05))
    assert q >= 92 * le.QREQ / 100


def test_losses_of_one_hour_by_hand():
    """Full output: I^2 R of line, main and unit transformers and cables adds to the load flow."""
    r = Plant().solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0})
    parts = 100 * sum(f["loss"].real for f in r["fl"])
    fixed = (2 * 42 + 12 * 7 + 10 * 4.5) / 1e3
    assert r["loss"] == pytest.approx(parts + fixed, rel=.03)


def test_islanding_hours():
    from companion.ch17 import sources as s17
    p, load = np.asarray(l18.export()), np.asarray(s17.regional()["total"])
    u = np.sqrt(np.divide(p, load))                              # voltage of a resistive island
    assert int(((p > 1) & (u >= .85) & (u <= 1.10)).sum()) == pytest.approx(1482, abs=2)


def test_ride_through_end_values():
    """Quasi-steady end value during the dip, solved as a circuit."""
    z = gs.thevenin(900, 6, 121)
    t = np.arange(0, 1.5, .001)
    o = gs.frt_sim(t, np.where((t >= .1) & (t < .25), .2, 1.0), z, 100 / 121, k=2.0)
    assert o["u"][t < .249][-1] == pytest.approx(.34, abs=.01)
    assert o["u"][t < .249][-1] <= .2 + 1.2 * abs(z)             # limit current through the grid


def test_frequency_needs_held_power():
    t = np.arange(0, 40, .01)
    run = lambda plant: gs.freq_event(t, 2000, 3.0, 150.0, gov=(.05, 6.0, .2), plant=plant)
    none, full = run(None), run((110.0, .04, .2, 0.0, 1.0, 100.0))
    batt = run((110.0, .04, .2, 20.0, .5, 100.0))
    assert full["nadir"] == pytest.approx(none["nadir"], abs=1e-6) and batt["nadir"] > none["nadir"] + .1
    assert none["rocof"] == pytest.approx(-150 * 50 / (2 * 3 * 2000), rel=.04)


def test_earth_fault_by_symmetrical_components():
    zg, zl = gs.thevenin(900, 6), complex(.847, 2.824) / 174.24
    z1, z0 = zg + zl, 1.4 * zg + 3 * zl
    z0 = 1 / (1 / z0 + 1 / complex(0, .12 * 100 / 63))
    assert abs(3 / (2 * z1 + z0)) * 100 / S3 / 132 == pytest.approx(3.70, abs=.01)


def test_relay_sees_the_fault_far_away():
    zl, own = complex(.847, 2.824), 582.2
    far = 132e3 / S3 / abs(gs.thevenin(900, 6) * 174.24 + zl / 2 + 2)
    seen = abs(gs.apparent_impedance(zl / 2, 2.0, own, far))
    assert seen > 5 * abs(zl)


def test_bank_tuning():
    def worst(q, tune, h):
        return max(l27.amp(h, n, g, filters=((q, tune, 1.5, "across"),)) for n in range(12) for g in l27.GRID)
    assert worst(5, 7.0, 5) > 3
    assert max(worst(6, 4.7, h) for h in (5, 7, 11, 13)) < 1.4


def test_hours_above_the_limit():
    p = np.asarray(l18.export())
    assert int((p > 83.4).sum()) == 353
    assert np.clip(p - 83.4, 0, None).sum() * .07 == pytest.approx(245, abs=1)


def test_half_bus_fault_with_chapter_26():
    x = .1 + 2.824 / 174.24 + .12 * 100 / 63
    assert 100 / S3 / 33 / x == pytest.approx(l26.ik_bus(1000) / 1e3, rel=.01)


def test_small_formulas():
    assert gs.wscr([900, 900, 657], [100, 80, 60]) == pytest.approx(3.5, abs=.01)
    assert gs.phase_jump_current(20, .15) == pytest.approx(2.32, abs=.01)
    assert -100 * 50 / (2 * 3 * 2000) == pytest.approx(-.417, abs=.001)
    # non-detection zone of the voltage relay
    assert 1 / 1.1 ** 2 - 1 == pytest.approx(-.174, abs=.001)
    assert 1 / .85 ** 2 - 1 == pytest.approx(.384, abs=.001)


def test_voltage_loop_margin():
    """Phase margins, checked on the open loop itself."""
    for gain, deg in ((1.0, 73), (3.0, 44), (4.5, 27), (7.5, 3)):
        w, pm = le.phase_margin(gain)
        g = gain * np.exp(-.1j * w) / (1j * w * (1 + .05j * w) * (1 + .15j * w))
        assert abs(g) == pytest.approx(1, abs=.01)
        assert pm == pytest.approx(180 + math.degrees(np.angle(g)), abs=.5)
        assert pm == pytest.approx(deg, abs=2)
