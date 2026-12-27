"""Chapter 12 (rewrite): results by a second route, and the printed numbers."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch12 import exercises as ex
from companion.ch12 import lessons as ls
from companion.ch12 import sources
from plantp import irradiance as ir

TEXT = "\n".join(p.read_text(encoding="utf-8") for p in sorted(
    Path(__file__).parents[2].joinpath("chapters/12").glob("_12-*.qmd"))).replace(chr(160), " ")


def printed(*tokens):
    missing = [t for t in tokens if t not in TEXT]
    assert not missing, missing


# ------------------------------------------------------------ sun geometry
def test_solar_noon_of_the_two_sites():
    assert 60 * (ex.noon(57, 3.5, 16.4) - 12) == pytest.approx(-34.4)
    assert 60 * (ex.noon(60, 4, ex.e_t(42)) - 12) == pytest.approx(14.6, abs=0.1)
    printed("[11:26]{.ltr}", "[12:14]{.ltr}")


def test_sun_of_the_hour_by_hand():
    st = 10.5 + ex.e_t(174) / 60
    cz = ex.cosz(34, 23.44, 15 * (st - 12))
    assert cz == pytest.approx(0.923, abs=0.0005)
    printed("10.468", "-22.98^\\circ", "=0.923")


def test_h0_closed_form_against_a_sum_over_the_day():
    t = (np.arange(1440) + 0.5) / 60
    a, d = math.radians(34), math.radians(23.44)
    mu = (math.sin(a) * math.sin(d)
          + math.cos(a) * math.cos(d) * np.cos(np.radians(15 * (t - 12))))
    total = ex.g0n(174) * np.clip(mu, 0, None).sum() / 60 / 1e3
    assert ex.h0(34, 23.44, 174) == pytest.approx(total, rel=1e-4)
    assert total == pytest.approx(11.5, abs=0.02)


def test_erbs_example():
    k = 500 / (1350 * 0.70)
    assert k == pytest.approx(0.529, abs=0.0005)
    assert ex.erbs(k) == pytest.approx(0.597, abs=0.0005)
    assert ex.erbs(0.22) == pytest.approx(0.98, abs=0.005)


def test_sky_view_by_integration_over_the_hemisphere():
    beta = math.radians(25)
    th = (np.arange(400) + 0.5) / 400 * math.pi / 2
    ph = (np.arange(800) + 0.5) / 800 * 2 * math.pi
    t, p = np.meshgrid(th, ph)
    cos_i = (np.cos(t) * math.cos(beta)
             + np.sin(t) * np.cos(p) * math.sin(beta))
    w = np.sin(t) * (th[1] - th[0]) * (ph[1] - ph[0])
    got = (np.clip(cos_i, 0, None) * w).sum() / math.pi
    assert got == pytest.approx(ex.sky(25), abs=2e-4)
    printed("0.953", "0.047")


# ------------------------------------------------------------------ station
def test_error_of_a_sum_by_random_draws():
    rng = np.random.default_rng(5)
    bias = 1.787 * rng.standard_normal(20_000)
    noise = 0.5 * rng.standard_normal((20_000, 365)).mean(axis=1)
    assert np.std(bias + noise) == pytest.approx(ls.sensor_u(365), rel=0.02)
    assert ls.sensor_u(1) == pytest.approx(1.85, abs=0.005)
    printed("1.79\\ \\%", "1.85\\ \\%")


def test_stopped_tracker_passes_the_closure_test():
    ghi, dhi, dni, mu = 955.0, 157.0, 867.0, 0.921
    assert ghi / (dni * mu + dhi) == pytest.approx(1, abs=0.005)
    assert ghi / (0.0 * mu + ghi) == 1            # beam lost, disk unshaded
    assert ex.erbs(0.79) < 0.2                    # but no such sky exists


# --------------------------------------------------------------- the record
def test_limits_and_the_noon_spike():
    rare7, phys7 = ex.limits(0.507, 1317)
    rare12, _ = ex.limits(0.975, 1317)
    assert phys7 == pytest.approx(975, abs=2) and 1450 > phys7
    assert rare12 == pytest.approx(1583, abs=2) and 1450 < rare12
    clear = 1098 * 0.975 * math.exp(-0.057 / 0.975)
    assert 1450 / clear > 1.4


def test_clock_by_symmetry():
    assert 60 * ((8.05 + 17.92) / 2 - 12.02) == pytest.approx(58, abs=0.5)
    d = sources.faulty_clear_day()
    good = sources.minute_days()["clear"]["true"]
    late = np.roll(good, 60)
    up = np.argmax(late > 400) / 60
    down = (1440 - np.argmax(late[::-1] > 400)) / 60
    ref = (np.argmax(good > 400) + 1440 - np.argmax(good[::-1] > 400)) / 120
    assert 60 * ((up + down) / 2 - ref) == pytest.approx(60, abs=0.6)
    assert np.isnan(d["measured"]).sum() == 25


def test_a_missing_sample_is_not_zero():
    lag = ls.clock_test()
    assert lag["gap as zero+dust"] == 50 and lag["gap missing+dust"] == 57
    assert lag["gap missing"] == lag["shift only"] == 60


def test_late_day_flags():
    fl = ls.late_day_flags()
    assert (fl["phys"], fl["after sunset"], fl["all"]) == (64, 15, 144)


def test_gap_methods_on_the_same_hours():
    g = ls.gap_filling()
    assert g["noon GHI"][2] == g["noon k_t"][2] == 451
    assert g["edge GHI"][2] == g["edge k_t"][2] == 151
    assert g["noon k_t"][1] < g["noon GHI"][1]
    assert g["edge k_t"][1] > g["edge GHI"][1]


def test_low_dni_and_the_closure_limit():
    c = ls.closure_of_low_dni()[0.90]
    assert c[0] == pytest.approx(0.55, abs=0.01)
    assert c[2] == pytest.approx(1.085, abs=0.005)
    printed("[55 %]{.ltr}")


def test_gap_by_hand():
    k = 0.788 + (0.804 - 0.788) / 3
    assert k * 1282 == pytest.approx(1017, abs=1)
    assert 955 + (980 - 955) / 3 == pytest.approx(964, abs=1)


def test_faulty_year_steps():
    steps = ls.clean_year()
    err = [s[3] for s in steps[:8]]
    assert err[0] == pytest.approx(-4.32, abs=0.01)
    assert err[1] == pytest.approx(-5.81, abs=0.01)
    assert steps[4][1] == 0                    # nothing new after the clock
    assert err[7] == pytest.approx(-0.06, abs=0.01)


# --------------------------------------------------------------- twenty years
def test_long_term_factor_and_the_bank_numbers():
    f = 1910.5 / 1937.8
    assert f == pytest.approx(0.9859, abs=5e-5)
    p50 = 1947.2 * f
    uc = ex.rss(2.0, 1.0, 1.5, 2.66 / math.sqrt(20))
    assert uc == pytest.approx(2.76, abs=0.005)
    assert ex.p90(p50, uc) == pytest.approx(1852, abs=0.7)
    assert ex.p90(p50, ex.rss(uc, 2.66)) == pytest.approx(1825, abs=0.7)
    lt = sources.long_term()["annual"]
    assert lt.mean() / lt[-1] == pytest.approx(f, abs=1e-4)
    assert (lt < 1825).sum() == 2


def test_years_below_the_one_year_p90():
    y = ls.years_below()
    assert y["share"] == pytest.approx(0.033, abs=0.001)
    assert y["two of 20"] == pytest.approx(0.14, abs=0.01)


def test_cloudier_days_against_a_level_error():
    r = ls.resampled_years(400)
    assert 1.0 < r["slope"] < 1.1
    assert r["level"] == pytest.approx(110082, abs=1)
    assert r["mwh"] == pytest.approx(109700, abs=80)
    printed("109 700 MWh")


def test_washing_day_of_the_reference():
    assert ls.washing_days() == [27, 28, 29, 30, 31, 32, 33]


def test_plane_of_array_rows_of_the_sheet():
    u = ex.rss(2.76, 1.5, 1.0)
    p = 2150 * 0.9859
    assert p == pytest.approx(2120, abs=0.5)
    assert ex.p90(p, u) == pytest.approx(2030, abs=1)
    assert ex.p90(p, ex.rss(u, 2.66)) == pytest.approx(2005, abs=1)
    assert 111402 * (1 - 0.83 * 0.0141) == pytest.approx(110100, abs=20)


def test_provider_difference_sits_in_low_sun():
    p, pr = sources.pack(), sources.provider()["ghi"]
    low = p["cz"] < math.sin(math.radians(5))
    d = (pr - p["ghi"]) / 1e3
    assert d.sum() == pytest.approx(-9.3, abs=0.1)
    assert d[low].sum() == pytest.approx(-8.6, abs=0.1)


# ------------------------------------------------------------------ answers
def test_first_complete_example():
    cos_i = (math.sin(math.radians(9)) * 0.3978
             + math.cos(math.radians(9)) * 0.9174 * 0.9206)
    assert cos_i == pytest.approx(0.896, abs=0.0005)
    total = 867 * cos_i + 157 * ex.sky(25) + 0.2 * 955 * (1 - ex.sky(25))
    assert total == pytest.approx(936, abs=1)


def test_printed_answers():
    r = ex.results()
    assert r["7"] == pytest.approx(12.54, abs=0.005)
    assert r["9"][1] == pytest.approx(8.67, abs=0.005)
    assert sum(r["12"]) == pytest.approx(778.5, abs=0.5)
    assert r["17"][2] == pytest.approx(1.25, abs=0.005)
    assert r["22"][3] == pytest.approx(1776, abs=0.5)
    assert r["int2"][5] == pytest.approx(1933, abs=0.5)
    assert r["B8.2"] == pytest.approx(1.51, abs=0.005)
    assert r["15"] == pytest.approx((13.14, 0.675), abs=0.005)
    assert r["39"][:2] == pytest.approx((51.1, -7.6), abs=0.05)
    printed("12.54", "8.67", "[779 W/m²]", "[1.25]", "[1776 kWh/m²]", "=1933")


def test_library_limits_match_the_printed_form():
    lim = ir.qc_limits(np.array([0.6]), np.array([1400.0]))
    rare, phys = ex.limits(0.6, 1400)
    assert float(lim["ghi_rare"][0]) == pytest.approx(rare)
    assert float(lim["ghi_phys"][0]) == pytest.approx(phys)
