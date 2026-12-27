"""Chapter 33: results of the lessons checked by a second route."""
import math
from pathlib import Path

import numpy as np
from scipy import integrate, stats

from companion.ch33 import exercises as ex
from companion.ch33 import lessons as le

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "chapters/33").glob("_33-*.qmd")))


def test_expected_files_are_current():
    for mod in ("lessons", "exercises"):
        txt = (ROOT / f"companion/ch33/expected/{mod}.txt").read_text(encoding="utf-8")
        assert "Traceback" not in txt and len(txt) > 1000


def test_carcass_share_by_simulation():
    rng = np.random.default_rng(33)
    age = rng.uniform(0, 14, 200_000)
    left = rng.exponential(25, age.size) > age
    assert abs(left.mean() - ex.persist(25, 14)) < .005
    assert abs(2 / (.85 * left.mean() * .7) - 4.4) < .06


def test_survey_power_by_counts():
    rng = np.random.default_rng(1)
    for days, want in ((20, .50), (44, .80)):
        a, b = rng.poisson(3 * days, 40_000), rng.poisson(2.1 * days, 40_000)
        got = np.mean(a - b > 1.645 * math.sqrt(6 * days))      # limit fixed before counting
        assert abs(got - want) < .05
    # limit built afterwards from both counts: 39 days are enough
    a, b = rng.poisson(117, 80_000), rng.poisson(2.1 * 39, 80_000)
    assert abs(np.mean(a - b > 1.645 * np.sqrt(a + b)) - .80) < .02


def test_theis_by_integration_and_late_form():
    q, t, s, r, sec = 4e-4, 1.5e-4, 2e-4, 3000, 540 * 86400.0
    f = lambda x: q / (4 * math.pi * t * x) * math.exp(-r * r * s / (4 * t * x))
    val, _ = integrate.quad(f, sec / 500, sec, limit=200)
    assert abs(val - le.theis(q, t, s, r, sec)) < 1e-3
    assert abs(le.cj(q, t, s, 100, sec) / le.theis(q, t, s, 100, sec) - 1) < 1e-3
    assert le.two_wells(404) < 1.0005 and le.two_wells(406) > 1.0
    assert le.two_wells(134) < .5 < le.two_wells(136)


def test_noise_subtraction_and_traffic():
    lt = 10 * math.log10(10 ** 4.12 - 10 ** 3.2)
    assert abs(le.add(lt, 32.0) - 41.2) < 1e-9 and round(lt, 1) == 40.6
    assert round(ex.road(116), 1) == 6.2 and round(ex.road(58), 1) == 4.2


def test_footprint_from_the_rows():
    rows = [(60_000, .450), (50_000, .045), (2_900, 2.0), (60, 300.0), (4_464, 2.0), (10_716, .3),
            (1_068, 1.9), (450, 9.0), (60, 4.0), (40_000, .025), (900, 2.7)]
    made = sum(a * b for a, b in rows)
    total = made * 1.08 + 169 * .5 * 25 + 8 * 2.7 * 25
    assert abs(made - 74_942) < 2 and abs(total - 83_590) < 5
    assert round(total / (25 * 288.89), 1) == 11.6
    assert abs(ex.footprint() - total / 7222) < .01


def test_poisson_interval_covers():
    lo, hi = le.poisson_ci(2)
    assert abs(stats.poisson.cdf(2, hi) - .05) < 1e-9
    assert abs(stats.poisson.sf(1, lo) - .05) < 1e-9


def test_numbers_printed_in_the_text():
    for s in ("41.4", "40.1", "83,590", "[11.6]", "147,570", "30,326", "57,130", "روز ۴۰۵", "18,662", "55,546", "3,279", "34,179", "162,000", "6.1 %", "39.99", "6.2\\ \\mathrm{dB}"):
        assert s in TEXT, s
    for old in ("90,252", "112 %", "38.5]", "147,550", "رواناب", "34,359", "3,459", "نهاد مسئول", "چاه پایشی"):
        assert old not in TEXT, old


def test_second_round_shares():
    """45 km2 with 3 % of 120 mm, spring users counted; shares by plain arithmetic."""
    rec = 45e6 * .120 * .03
    users = 21_900 + 9_000 + 80_000
    assert math.isclose(rec, 162_000)
    for extra, share in ((0, 68), (3_279, 70), (2_031, 70), (30_326 / 1.5, 81), (87_457 / 1.5, 104), (23_279, 83)):
        assert round(100 * (users + extra) / rec) == share, extra
    for extra, share in ((0, 137), (3_279, 141), (30_326 / 1.5, 162), (87_457 / 1.5, 209)):
        assert round(200 * (users + extra) / rec) == share, extra
    assert round(1000 * (115_700 + 30_900) / (20e6 * .120)) == 61        # 6.1 % on the first basin
    assert round((115_700 + 30_900) / (.120 * .03) / 1e6) == 41


def test_neighbours_drawdown_by_integration():
    """W-1 alone, 0.40 L/s, 540 days: Theis by numerical integration."""
    from scipy.integrate import quad
    q, t, s, d = .40e-3, 1.5e-4, 2e-4, 540 * 86400
    for r, want in ((3000, .47), (2912, .49), (1834, .67), (1566, .74), (300, 1.44)):
        u = r * r * s / (4 * t * d)
        w = quad(lambda x: math.exp(-x) / x, u, 60, limit=300)[0]
        assert abs(q / (4 * math.pi * t) * w - want) < .006, r


def test_studio_arithmetic():
    z = (-8.5 + math.sqrt(8.5 ** 2 + 4 * (2400 / 51.4 - 15))) / 2
    assert 2.5 < z < 2.9                                                   # deeper than the clay
    v = 50 * 35 * 2.5 + 100 * 16 * 2.5
    assert v == 8375 and v * 2 / 25 == 670 and round(v * 31 / 1000) == 260
    assert 21 + 42 + 35 + 14 == 112 and 21 + 90 + 42 + 35 + 14 == 202
    assert round(math.hypot(800, 500)) == 943 and round(math.hypot(1100, 500)) == 1208
    assert round(10 * math.log10((820 + 20 * 34) / 760), 1) == 3.0


def test_studio_dates_and_bypass():
    """Approvals of chapter 31: before the first convoy, day 75 and day 140 of the campaign."""
    first, crane, pad = 70 - 21, 70 + 6 * 10 + 5 * 3, 70 + 11 * 10 + 10 * 3
    assert (first, crane, pad) == (49, 145, 210)
    assert (crane - 112, pad - 112, pad - 202, first - 45) == (33, 98, 8, 4)
    assert 21 + 42 > first                                                  # digging cannot even start in time
    h = .8
    assert 59.5 / (.3 + h) ** 2 < 51.4 < 59.5 / (.3 + h - .05) ** 2         # 0.8 m is enough, 0.75 is not
    w = 60 - math.sqrt(60 ** 2 - 26 ** 2)
    assert round(w, 1) == 5.9 and round(math.hypot(60 - w, 48) - 60, 1) == 12.3
    assert 26.7 < 25.9 + .4 / 25 * 60 < 27
    studio = Path("chapters/33/_33-l-studio.qmd").read_text(encoding="utf-8")
    for old in ("۷۸", "۱۴۳", "۲۱۳", "۱۴۸", "۳۶ روز", "۱۱ روز", "هنوز نهایی"):
        assert old not in studio, old
