"""Chapter 43 rewrite: numbers of the lessons checked by a second route."""
import math
import re
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import curve_fit

from companion.ch43 import examples_t, exercises as ex, lessons as le, sources as src
from plantp import transformer as tr, xfmrdesign as xd

ROOT = Path(__file__).resolve().parents[2]
TEXT = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "chapters/43").glob("_43-*.qmd")}
ALL = "\n".join(TEXT.values())


def test_design_keeps_impedance_and_optimum():
    fam = {e: le.design(e) for e in (70, 100, 110, 120, 170)}
    assert all(abs(g["ux"] - 12) < 1e-6 for g in fam.values())
    assert min(fam, key=lambda e: fam[e]["cost"]) == 110
    assert fam[120]["cost"] - fam[110]["cost"] < 3
    # chapter 25's sketch and ours: the same no-load loss from two cores
    assert 40.6 * .90 * 1.15 == pytest.approx(fam[110]["p0"], abs=.4)
    assert fam[170]["core"] == pytest.approx(40.6, abs=.5)


def test_copper_mass_by_resistance():
    g = le.design(110, h=2.05)
    r1, r2 = (xd.resistance_ohm(n, d, i / 3.5) for n, d, i in ((300, g["d1"], le.I_LV), (693, g["d2"], le.I_HV)))
    assert 3 * (le.I_LV ** 2 * r1 + le.I_HV ** 2 * r2) / 1e3 == pytest.approx(g["ohmic"], rel=2e-3)


def test_impedance_by_field_energy():
    g = le.design(110, h=2.05)
    e, _ = le.field_2d(le.windings(), g["ni"])
    u = 100 * 4 * math.pi * 50 * e * math.pi * g["dm"] / 21e6
    assert u == pytest.approx(g["ux"], rel=.02)


def test_forces():
    g = le.design(110, h=2.05)
    ni = 21e6 / 110 / .12 * math.sqrt(2) * 1.9
    b = xd.MU0 * ni / 2.05
    j = 3.5e6 / .12 * math.sqrt(2) * 1.9
    assert b / 2 * j * g["d2"] / 2 / 1e6 == pytest.approx(55.3, abs=.2)
    # pressure route: half the field pressure times radius over copper thickness, inner winding
    t_cu = ni / (j * 2.05)
    assert b * b / 2 / xd.MU0 * g["d1"] / 2 / t_cu / 1e6 == pytest.approx(38.7, abs=.2)
    _, a = le.field_2d(le.windings(.0055), ni)
    _, c = le.field_2d(le.windings(.011), ni)
    assert a[0][0] < 0 < a[1][0]                       # the raised HV is pushed further up
    assert c[1][0] == pytest.approx(2 * a[1][0], rel=.01)
    assert a[1][0] * math.pi * g["dm"] / 1e3 == pytest.approx(170, abs=2)


def test_tap_fault_is_two_turns_and_not_one_step():
    extra = .62 - 100 * (756 / (693 * 1.0875) - 1) - .04
    assert extra / 100 * 756 == pytest.approx(2, abs=.1)
    assert 100 * 9 / 756 > 4 * extra


def test_shutdown_resistance():
    t, r = map(np.array, (src.TESTS["cool_t_min"], src.TESTS["cool_r_hv"]))
    (a, b, tau), _ = curve_fit(lambda x, a, b, tau: a + b * np.exp(-x / tau), t, r, p0=(.62, .04, 8))
    assert ex.hand_r0(*r[:3]) == pytest.approx(a + b, abs=3e-4)
    assert ex.temp(a + b, .5293, 22) - 21 == pytest.approx(66.5, abs=.1)
    assert ex.temp(r[0], .5293, 22) - 21 == pytest.approx(62.0, abs=.05)


def test_loss_reference():
    ohmic = 3 * (le.I_HV ** 2 * .5293 + le.I_LV ** 2 * .0693) * 260 / 257 / 1e3
    assert ohmic == pytest.approx(207.2, abs=.1)
    assert ex.loss75(ohmic, 268 - ohmic, 25) == pytest.approx(298.0, abs=.1)
    assert .2 * 6.84 + 8 * .88 == pytest.approx(8.4, abs=.02)


def test_critical_path_by_all_paths():
    acts = examples_t.ACTS

    def paths(a):
        w, pre = acts[a]
        return [[a] + p for b in pre for p in paths(b)] or [[a]]
    every = paths("preparation for shipment")
    length = {tuple(p): sum(acts[a][0] for a in p) for p in every}
    best = max(length, key=length.get)
    assert length[best] == 32 and "core steel delivered" in best
    assert 32 - max(v for p, v in length.items() if "windings" in p) == 2
    assert 32 - max(v for p, v in length.items() if "tank and radiators" in p) == 13


def test_flux_states():
    assert 1.7 * 1.151 == pytest.approx(1.957, abs=.001)
    assert 1.18 * 1.7 < le.B_SAT < 1.2 * 1.7
    g = le.pv_design(1.6)
    assert 4.44 * 50 * 1.6 * g["a_net"] * 16 * math.sqrt(3) == pytest.approx(600, rel=1e-3)
    assert g["p0_good"] < 4.1 < g["p0"]


def test_lead_map_by_counting_turns():
    """Follow the current turn by turn instead of subtracting lead numbers."""
    def count(leads, n, reversing):
        turn = np.arange(72)                             # the turns of the tap winding
        if n >= 0:
            return 693 + int(((turn >= leads[0]) & (turn < leads[n])).sum())
        if reversing:                                    # joined to the last lead, current runs back
            return 693 - int(((turn >= leads[8 + n]) & (turn < leads[8])).sum())
        return 693 - int(((turn >= leads[0]) & (turn < leads[-n])).sum())

    good = [9 * i for i in range(9)]
    late = [0, 9, 18, 27, 36, 45, 54, 65, 72]
    for leads in (good, late):
        for rev in (True, False):
            table = le.lead_map(leads, rev)
            assert sorted(table) == list(range(-8, 9))
            assert all(table[n] == count(leads, n, rev) for n in table)
    base = le.lead_map(good)
    changed = {n for n in base if base[n] != le.lead_map(late)[n]}
    assert changed == {7, -1}                            # +8.75 % and -1.25 %, not -8.75 %
    assert {n for n in base if base[n] != le.lead_map(late, False)[n]} == {7, -7}
    assert 100 * (686 / (693 * .9875) - 1) + .04 == pytest.approx(.28, abs=.005)


def test_tap_step_limits_the_volts_per_turn():
    def works(nh):
        return [s for s in range(5, 13) if all(abs((nh + n * s) / (nh * (1 + .0125 * n)) - 1) <= .005 for n in range(-8, 9))]
    assert works(762) == [] and works(725) == [9] and works(693) == [9] and works(635) == [8]


def test_calculator():
    u = le.T1
    assert u.hot_spot(1, 45) == pytest.approx(45 + 1 + 2.5 + 57 + 25.5)
    assert u.hot_spot(0, 20) == pytest.approx(23.5 + 57 / 7 ** .8)          # no load: the core still heats the oil
    for air in (0, 20, 45):                              # the inverse, against a fine table
        k = np.linspace(.3, 1.45, 20001)
        top = 57 * ((1 + 6 * k * k) / 7) ** .8 + 25.5 * k ** 1.6 + air + 3.5
        assert u.allowed(air) == pytest.approx(np.interp(118, top, k), abs=1e-4)
    assert u.allowed(114.6) < .1                         # hardly any room left
    assert 63 * u.allowed(45) == pytest.approx(55.9, abs=.05)
    assert u.cut([.6, 1, 1], [45, 30, 45]) == pytest.approx(1 - 55.853 / 63, abs=1e-4)
    assert u.cut([.6, 1, 1], [45, 30, 45], u.allowed(45)) == pytest.approx(2 * (1 - 55.853 / 63), abs=1e-4)
    assert u.loss(.5) == pytest.approx(42.2 + 298 / 4)


def test_fixed_and_moving_limit_over_the_year():
    from companion.ch25.lessons import hourly_loads
    from plantp import datapack
    air = datapack.load_hourly()["t_air_c"].to_numpy(float)
    k = np.asarray(hourly_loads()["one left"], float)
    grid = np.linspace(.3, 1.45, 4001)
    room = 118 - 3.5 - 57 * ((1 + 6 * grid ** 2) / 7) ** .8 - 25.5 * grid ** 1.6    # air temperature each load allows
    allowed = np.interp(-air, -room, grid)
    moving = np.maximum(0, k - allowed).sum() * 63 * .916
    fixed = np.maximum(0, k - np.interp(-45, -room, grid)).sum() * 63 * .916
    assert moving == pytest.approx(181, abs=1) and fixed == pytest.approx(14650, abs=15)
    assert "14650" in ALL


def test_small_design_by_a_second_route():
    g = le.small(1.1)
    assert 4.44 * 50 * 1.7 * g["a_net"] * 748 == pytest.approx(33000, rel=1e-3)
    x0 = .02
    z = (.075, 1.175)
    wins = [(x0, x0 + g["a1"], *z, 1), (x0 + g["a1"] + .035, x0 + g["a1"] + .035 + g["a2"], *z, -1)]
    e, _ = le.field_2d(wins, g["ni"], height=1.25)
    assert 100 * 4 * math.pi * 50 * e * math.pi * g["dm"] / (10e6 / 3) == pytest.approx(g["u"], rel=.02)
    r = sum((10e6 / 3 / v) ** 2 * xd.resistance_ohm(n, d, 10e6 / 3 / v / 3) for v, n, d in ((11e3 / 3 ** .5, 144, g["d1"]), (33e3, 748, g["d2"])))
    assert 3 * r / 1e3 == pytest.approx(g["ohmic"], rel=2e-3)


def test_core_mass_piece_by_piece():
    g = le.design(110, h=2.05)
    limbs, yokes = 3 * 2.40, 2 * (2 * g["centres"] + g["d"])
    assert 7650 * g["a_net"] * (limbs + yokes) / 1e3 == pytest.approx(29.8, abs=.05)
    assert g["d"] + 2 * .025 + 2 * .065 + .075 == pytest.approx(g["dm"], abs=1e-6)


def test_strand_between_sticks_is_an_euler_column():
    span = math.pi * .753 / 24
    for t, value in ((1.2e-3, 54), (1.5e-3, 84), (2.5e-3, 233)):
        width = .01
        load = 4 * math.pi ** 2 * 110e9 * (width * t ** 3 / 12) / span ** 2
        assert load / (width * t) / 1e6 == pytest.approx(value, abs=.6)


def test_distorted_voltage_on_a_real_wave():
    x = np.linspace(0, 2 * math.pi, 20001)
    def ratio(a):
        u = np.sin(x) - a * np.sin(3 * x)
        return math.sqrt(np.mean(u ** 2)) / (np.mean(abs(u)) * math.pi / (2 * math.sqrt(2)))
    a = min(np.linspace(0, .3, 3001), key=lambda v: abs(ratio(v) - 1.03))
    extra = .5 + .5 * ratio(a) ** 2                      # flux follows the mean, eddy loss the square of the rms
    assert 43.5 / extra == pytest.approx(42.2, abs=.05)


def test_sound_power_from_the_hemisphere():
    assert 72 + 10 * math.log10(2 * math.pi * 2 ** 2) == pytest.approx(86.0, abs=.05)
    assert 10 * math.log10(sum(10 ** 6.8 for _ in range(84))) == pytest.approx(87.2, abs=.05)


def test_proof_costs_turn_round():
    def cheapest(p, q):
        return min((p * q * 3500, "none"), (30 + .3 * p * q * 3500, "review"), (220, "test"))[1]
    assert cheapest(.05, 1) == "review" and cheapest(.05, .23) == "none" and cheapest(.05, .26) == "review"
    assert cheapest(.17, 1) == "review" and cheapest(.19, 1) == "test"


def test_project_sheet():
    r0 = ex.hand_r0(2.1213, 2.0988, 2.0817)
    rise = ex.temp(r0, 1.7410, 20) - 24
    assert rise == pytest.approx(56.0, abs=.1)
    assert 94.5 + 1.3 * (rise - 37) == pytest.approx(119.2, abs=.1)
    assert 1600 - 1562 == 38 == round(.025 * 1524)


def test_printed_numbers():
    for f, words in {"_43-r6-bench.qmd": ("66.5", "298.0", "55.9 MVA", "57.3", "17.6", "+0.28", "87.2"),
                     "_43-r3-force.qmd": ("170 kN", "55 MPa", "39 MPa", "54 MPa"), "_43-r2-copper.qmd": ("7.9", "2.5 t", "6.8 t"),
                     "_43-r4-heat.qmd": ("5.96 MVA", "423", "2.09"), "_43-r7-judge.qmd": ("1285", "8.4")}.items():
        for w in words:
            assert w in TEXT[f], (f, w)
    for old in ("59.6", "0.65 %", "0.69 %", "127.5", "920 MWh", "11300"):
        assert old not in ALL, old


def test_inputs_from_other_chapters():
    def read(n):
        return "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / f"chapters/{n}").glob("*.qmd"))
    c25, c28, c39 = read(25), read(28), read(39)
    for w in ("6.84", "0.88", "1,860", "5.06"):
        assert w in c25, w
    assert "1.18 pu" in c28 and "1.15 pu" in c28 and "4.1" in c39


def test_no_ezafe_marks_and_ids():
    assert not re.search("[\u064e-\u0650\u0654]|ۀ", ALL)
    for i in range(458, 466):
        assert f"A-{i}" in ALL
    assert "D-047" in ALL and "U-124" in ALL
