"""Chapter 10 (rewrite): results by a second route, and the printed numbers."""
import math
import re
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import brentq

from companion.ch10 import exercises as ex
from companion.ch10 import lessons as ls
from companion.ch10.string_check import string_check
from plantp import pvcell as pc

TEXT = "\n".join(p.read_text(encoding="utf-8") for p in sorted(
    Path(__file__).parents[2].joinpath("chapters/10").glob("_10-*.qmd")))


def printed(*tokens):
    missing = [t for t in tokens if t not in TEXT]
    assert not missing, missing


# ------------------------------------------------------------ module model
def test_open_circuit_voltage_full_equation_against_the_log():
    m = ls.REF
    vt_mod = ex.A
    full = brentq(lambda v: m.i_l - m.i_0 * (math.exp(v / vt_mod) - 1)
                  - v / m.r_sh, 30, 60)
    assert full == pytest.approx(49.90, abs=0.03)
    assert vt_mod * math.log(m.i_l / m.i_0) == pytest.approx(full, abs=0.07)


def test_fixed_point_of_exercise_10_solves_the_equation():
    i, p = ex.results()["10"]
    assert float(ls.REF.i(38.0)) == pytest.approx(i, abs=0.01)
    assert p == pytest.approx(38 * i)
    printed("13.65 A", "519 W")


def test_voltage_and_power_coefficients_of_the_model():
    v0, i0, p0 = ls.REF.mpp()
    v1, i1, p1 = ls.at(1000, 65).mpp()
    gv, gi, gp = (100 * (b / a - 1) / 40 for a, b in
                  ((v0, v1), (i0, i1), (p0, p1)))
    assert gv == pytest.approx(-0.34, abs=0.01)
    assert gi > 0 and gv < gp          # voltage falls faster than power


# --------------------------------------------------------------- one hour
def test_the_letter_hour_and_the_worked_example():
    h = ls.one_hour()
    assert h["p"] == pytest.approx(465, abs=0.5)
    assert ex.t_cell(961, 37.4, 2.77) == pytest.approx(h["tc"], abs=0.1)
    v = 41.96 * 0.880
    i = 13.11 * 0.948
    assert 26 * v == pytest.approx(960, abs=0.5)
    v_inv = 26 * v - i * ls.R_PER_STRING
    assert v_inv == pytest.approx(942.5, abs=1)
    assert 20 * i * v_inv / 1e3 == pytest.approx(234, abs=0.6)
    exact = 26 * h["v"] - h["i"] * ls.R_PER_STRING
    assert exact == pytest.approx(947, abs=1)
    assert 20 * h["i"] * exact / 1e3 == pytest.approx(237, abs=1)
    assert ls.R_PER_STRING == pytest.approx(1.411, abs=1e-3)


def test_hours_below_the_window_with_and_without_cable():
    assert ls.below_floor(cable=False)["hours"] == 17
    r = ls.below_floor()
    assert (r["hours"], r["strong"]) == (48, 39)
    printed("بیش از [500 W/m²]{.ltr} روی ماژول", "[906 V]{.ltr}", "[10 W/m²]{.ltr}")
    w = ls.coldest_window_hour()
    assert (round(w["v"]), round(w["g"]), round(w["tc"])) == (906, 10, 32)
    printed("[17]{.ltr}", "[48]{.ltr}", "[39]{.ltr}")


# ------------------------------------------------------------------ array
def shade_by_rays(tilt, gcr, prof, n=20001):
    """Share of the row whose line of sight to the sun hits the row ahead."""
    b, a, d = math.radians(tilt), math.radians(prof), 1 / gcr
    s = np.linspace(0, 1, n)
    x, y = d + s * math.cos(b), s * math.sin(b)
    # ray toward the sun: (x - t cos a, y + t sin a); front row from origin
    den = math.sin(a) * math.cos(b) + math.cos(a) * math.sin(b)
    u = (y * math.cos(a) + x * math.sin(a)) / den
    return float(np.mean(u < 1))


@pytest.mark.parametrize("tilt,gcr,prof", [(25, .4, 10), (20, .45, 10),
                                           (30, .45, 12), (25, .4, 20)])
def test_row_shade_formula_against_ray_tracing(tilt, gcr, prof):
    assert ex.shade(tilt, gcr, prof) == pytest.approx(
        shade_by_rays(tilt, gcr, prof), abs=2e-3)


def test_no_shade_angle_is_the_root_of_the_shade_formula():
    for tilt, gcr in ((20, .45), (30, .45), (25, .5)):
        a = ex.a0(tilt, gcr)
        assert ex.shade(tilt, gcr, a - 0.1) > 0 == ex.shade(tilt, gcr, a + 0.1)
    assert ex.a0(30, 4.556 / ex.pitch(30, 25)) == pytest.approx(25)


def test_mismatch_parabola_against_two_curves():
    c = ls.curvature()
    assert c == pytest.approx(22.5, abs=0.6)
    assert ls.two_modules(0.05)["loss_pct"] == pytest.approx(
        100 * c * 0.05**2 / 8, rel=0.05)
    assert ls.two_modules(0.10)["loss_pct"] < 100 * c * 0.10**2 / 8


def test_reader_sheet_site_b():
    voc = ex.voc(1, -22)
    assert voc == pytest.approx(56.23, abs=0.01)
    assert math.floor(1500 / voc) == 26
    assert math.ceil((900 + 18.5) / 35.88) == 26
    assert float(ls.at(1000, 68).mpp()[0]) == pytest.approx(35.88, abs=0.02)
    assert ls.t_limit(26) == pytest.approx(-32.8, abs=1)
    assert ls.voc_line(26, -33) > 1500      # the warning of the sheet
    assert 1.2 * 4400 / 14.3 == pytest.approx(369, abs=0.5)
    assert 360 * 14.3 / 4400 == pytest.approx(1.17, abs=1e-3)
    assert 380 * 14.3 / 4400 > 1.2
    assert ex.pitch(30, 20) == pytest.approx(10.2, abs=0.05)
    assert 10.3 - 4.556 * math.cos(math.radians(30)) == pytest.approx(6.35, abs=.01)
    assert 17 * 20 * 13.98 == pytest.approx(4753, abs=1)
    y = ls.site_b_year()
    assert y["pr"] == pytest.approx(.873, abs=5e-4)
    assert y["mwh"] == pytest.approx(7860, abs=5)
    assert (y["t"], y["trigger"]) == pytest.approx((31.3, 6.6), abs=.05)
    printed("[7.9 GWh]{.ltr}", "[6.6 %]{.ltr}")


def test_string_check_at_the_boundaries():
    cases = {(26, -15, 72): (1438, True, 911, False),
             (27, -15, 72): (1493, True, 947, True),
             (27, -25, 72): (1529, False, 947, True),
             (28, -15, 72): (1548, False, 982, True),
             (26, -15, 80): (1438, True, 881, False)}
    for (n, tc, th), want in cases.items():
        assert tuple(string_check(n, 49.90, 41.96, tc, th).values()) == want
        printed(f"{want[0]} V", f"{want[2]} V")
    # with the cable drop the verdict of 27 modules changes
    for n, volt, ok in ((26, 893, False), (27, 928, False), (28, 963, True)):
        got = tuple(string_check(n, 49.90, 41.96, -15, 72, v_drop=18.5).values())
        assert got[2:] == (volt, ok)
        printed(f"[{volt} V]{{.ltr}}")
    vmp = float(ls.at(1000, 72).mpp()[0])
    assert vmp == pytest.approx(35.32, abs=.01)
    assert (933 + 18.5) / vmp == pytest.approx(26.9, abs=.05)


# --------------------------------------------------------------- cleaning
def test_best_interval_against_a_search():
    # the search washes a dry season day by day; it never sees the formula
    for cost, price, energy, rate, eta in ((3276, 70, 350, .003, .90),
                                           (16380, 50, 350, .003, .95),
                                           (16380, 50, 350, .0015, .95),
                                           (1404, 50, 26, .002, .95)):
        best = ls.interval_by_search(cost, energy, rate, eta, price)
        assert best == pytest.approx(ex.t_star(cost, price, energy, rate, eta),
                                     abs=.2)
    assert ls.t_star(16380, 350, eta=1.0) == pytest.approx(25.0, abs=.05)
    assert ls.t_star(16380, 350, eta=.95) == pytest.approx(23.8, abs=.05)
    assert ls.t_star(16380, 310, eta=.95) == pytest.approx(25.25, abs=.05)
    assert 0.3 * ls.t_star(16380, 350, eta=.95) / .95 == pytest.approx(7.5, abs=.05)
    r = ex.results()
    assert r["int-3"] == pytest.approx((8.54, 2.85), abs=.01)
    assert r["21"] == pytest.approx((33.6, 5.3), abs=.05)
    printed("=25.0\\ \\text{d}", "=23.8\\ \\text{d}", "[33.6]{.ltr}", "[5.3 %]{.ltr}",
            "[8.5]{.ltr}", "[2.8 %]{.ltr}")


def test_steady_cleaning_cycle_by_simulation():
    x = 0.0
    for _ in range(50):
        x += 0.3 * 10
        peak, x = x, x * 0.15
    want = ex.results()["35"]
    assert (peak, x, (peak + x) / 2) == pytest.approx(want, rel=1e-6)


def test_trigger_at_eight_percent_beats_four():
    four, eight = (ls.policy("truck wet", trigger=t)["total"] for t in (.04, .08))
    assert four == pytest.approx(310025, abs=2)
    assert eight == pytest.approx(240894, abs=2)
    printed("240,894", "310,025", "69,131")
    scan = [ls.policy("truck wet", trigger=t / 100)["total"] for t in range(6, 12)]
    assert min(scan) == pytest.approx(eight)
    assert max(scan) < 262e3


def test_robot_price_over_many_years():
    r = ls.robot_spread()
    assert [round(r[k]) for k in ("mean", "lo", "hi", "mean3", "lo3", "hi3")] == [
        465, 386, 539, 365, 303, 424]
    # another set of years: same mean within 4 %, 477 u of the book's year inside
    assert ls.robot_spread(150, 7000)["mean"] == pytest.approx(r["mean"], rel=.04)
    assert r["lo"] < 477 < r["hi"]
    printed("[465 u]{.ltr}", "[386]{.ltr}", "[539 u]{.ltr}", "[365 u]{.ltr}")


def test_soiling_rate_of_the_wet_season():
    out = Path(ls.__file__).with_name("expected").joinpath("d_soildata.txt")
    t = out.read_text(encoding="utf-8")
    assert "dry season 0.295" in t and "wet season 0.094" in t
    printed("[0.295]{.ltr}", "[0.094]{.ltr}", "[0.070]{.ltr}", "[0.119]{.ltr}")


# ------------------------------------------------------ light, heat, cracks
def test_light_budget_and_heat_by_hand():
    b = ls.light_budget()
    assert b["photons"] + b["ideal_cell"] + b["module"] + b["module_eff"] == (
        pytest.approx(100))
    assert [round(b[k], 1) for k in ("photons", "ideal_cell", "module")] == [
        51.5, 19.1, 8.1]
    h = ls.heat_by_hand()
    full = ls.at(1000, 65).voc             # the implicit equation, with leakage
    assert h["voc"] == pytest.approx(44.5, abs=.05)
    assert h["voc"] == pytest.approx(full, abs=.1)
    assert h["wrong_a"] == pytest.approx(39.2, abs=.06)
    printed("44.5", "39.2 V")


def test_temperature_maxima_are_two_hours():
    m = ls.temperature_maxima()
    a, b = m["faiman max"], m["rule max"]
    assert a["hour"] != b["hour"]
    assert (round(a["faiman"]), round(a["rule"])) == (72, 68)
    assert (round(b["rule"]), round(b["faiman"])) == (71, 60)
    assert a["wind"] == pytest.approx(.5, abs=.05)
    assert b["wind"] == pytest.approx(3.5, abs=.05)


def test_crack_loss_depends_on_leakage_and_cell_size():
    got = [ls.crack_by_leakage(r)["string"] for r in (10, 100, 300)]
    assert got[0] == pytest.approx(13.0, abs=.1)
    assert got[2] == pytest.approx(28.5, abs=.1)
    assert got == sorted(got)
    h = ls.crack_by_leakage(half=True)
    assert (h["string"], h["alone"]) == pytest.approx((2.9, 1.4), abs=.06)
    printed("[28 %]{.ltr}", "[1.4 %]{.ltr}")


def test_sky_hidden_by_the_row_ahead_by_random_rays():
    rng = np.random.default_rng(9)
    n, b = 400000, math.radians(25)
    for gcr, want in ((.40, .40), (.60, .80)):
        s = rng.random(n)                  # place on the table, from below
        x, z = 1 / gcr + s * math.cos(b), s * math.sin(b)
        r, az = np.sqrt(rng.random(n)), 2 * np.pi * rng.random(n)
        u, w = r * np.cos(az), np.sqrt(1 - r * r)    # cosine law about the normal
        dx = -(u * math.cos(b) + w * math.sin(b))    # toward the row ahead
        dz = -u * math.sin(b) + w * math.cos(b)
        sky = dz > 0
        with np.errstate(divide="ignore", invalid="ignore"):
            den = dx * math.sin(b) - dz * math.cos(b)
            t = (z * math.cos(b) - x * math.sin(b)) / den
            hit_x = x + t * dx
        hit = sky & (t > 0) & (hit_x >= 0) & (hit_x <= math.cos(b))
        hidden = hit.sum() / sky.sum()
        # the year: isotropic part of the sky light over all light on the plane
        ratio = ls.diffuse_row_loss(gcr) / hidden
        assert ls.diffuse_row_loss(gcr) == pytest.approx(want, abs=.01)
        assert 13 < ratio < 15             # the same share of light at both pitches
    printed("[0.4 %]{.ltr}", "[0.8 %]{.ltr}")


# --------------------------------------------------------------- evidence
def test_energy_chain_product():
    y = ls.yearly_steps()
    assert y["poa"] == pytest.approx(2150, abs=1)
    assert y["eff"] == pytest.approx(2086, abs=1)
    assert y["low"] == pytest.approx(2078, abs=1)
    assert y["temp"] == pytest.approx(1986, abs=1)
    f = .970 * .996 * .956 * .970 * .977 * .985
    assert f == pytest.approx(0.862, abs=1e-3)
    assert 60.06 * 1854 == pytest.approx(111000, rel=0.005)


def test_lot_uncertainty_by_monte_carlo():
    rng = np.random.default_rng(3)
    m = rng.normal(0, 4.4, 40000) + rng.normal(0, 4.6, (12, 40000)).mean(axis=0)
    assert ex.u_mean(4.4, 4.6, 12) == pytest.approx(2 * m.std(), rel=0.02)
    assert ex.u_mean(4.4, 4.6, 112) == pytest.approx(8.8, abs=0.05)


def test_field_translation_table():
    def stc(p, g, t):
        return p / ex.power(g, t, 1)
    assert stc(433, 850, 48) == pytest.approx(554.0, abs=.1)
    assert stc(433, 850 * 1.015, 48) == pytest.approx(545.8, abs=.1)
    assert stc(433, 850, 46) == pytest.approx(549.8, abs=.1)
    assert stc(433, 850 * 1.015, 46) == pytest.approx(541.7, abs=.1)


def test_acceptance_plan_by_simulation():
    rng = np.random.default_rng(5)
    bad = rng.binomial(200, .05, 200000)
    assert (bad <= 5).mean() == pytest.approx(ex.accept(200, 5, .05), abs=.004)


def test_answers_printed_in_the_chapter():
    r = ex.results()
    printed("26.3 A", "1573 kWh/kW", "0.828", "31.5 GWh", "5704", "548.0 W")
    assert r["23"][1] == pytest.approx(1573, abs=1)
    assert r["20"][2] == pytest.approx(5704, abs=1)
    assert r["22"][1] == pytest.approx(548.0, abs=.05)
    assert r["34 0.693"][0] == pytest.approx(-1.99, abs=.01)
    assert r["34 0.76"][1] == pytest.approx(-.23, abs=.005)


def test_no_old_errors_left():
    assert not re.search(r"(?<!\d)332 A", TEXT)
    assert "265.6 A" in TEXT
    assert pc.K_B > 0
