"""Chapter 51 (rewrite): results of lessons.py by a second route, inputs compared
with earlier chapters, and the values printed in the text."""
import math
import pathlib

import numpy as np
import pytest

from companion.ch20 import sources as s20
from companion.ch51 import lessons as le

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/51-operations.qmd", *sorted((ROOT / "chapters/51").glob("_51-*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES)
LINES = {}
for ln in (ROOT / "companion/ch51/expected/lessons.txt").read_text(encoding="utf-8").splitlines():
    k, v = ln.split(": ", 1)
    LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)
P = [87.283, 98.4945, 97.6867, 89.0474]            # the four capped hours, as printed (rounded) in the chapter
ETA = 0.927


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


@pytest.fixture(scope="module")
def day():
    return np.asarray(s20.poc_actual(), float).reshape(365, 24)


def test_inputs_are_those_of_earlier_chapters(day):
    assert day[34, 11:15] == pytest.approx(P, abs=1e-3)
    assert s20.LIMITS["e_min"] == le.E_MIN and s20.LIMITS["e_max"] == le.E_MAX
    assert s20.LIMITS["eta"] == pytest.approx(le.ETA, abs=1e-3)
    printed("[87.3]", "[98.5]", "[97.7]", "[89.0 MW]")


def test_staffing_by_hours():
    assert val("staffing", "person") == 2184 - 200 - 120 - 60 == 1804
    assert val("staffing", "four") == pytest.approx(4 * 365 * 24 / 1804, rel=1e-4)
    assert val("staffing", "over") == pytest.approx(35040 / 15 - 1804)
    printed("[19.4]", "=4.86$", "[532]")


def test_cap_by_the_printed_hours():
    cut = [7.3, 18.5, 17.7, 9.0]
    assert sum(cut) == pytest.approx(val("cap", "spill"), abs=0.06)
    assert val("cap", "u") == pytest.approx(52.5117 * 70, abs=1)
    printed("52.5\\,\\text{MWh}", "[47.6 MWh]")


def test_two_shifts_by_energy_balance():
    cells = 33 - 20 / ETA
    room = 36 - cells
    assert val("shift L", "e11") == pytest.approx(cells, abs=0.02)
    assert val("shift L", "absorbed") == pytest.approx(room / ETA, abs=0.05)
    assert val("shift L", "cut") == pytest.approx(52.51 - room / ETA, abs=0.05)
    assert val("shift K", "cut") - val("shift L", "cut") == pytest.approx(20 / ETA ** 2, abs=0.05)
    assert cells > val("empty at ten", "floor")
    printed("[11.4 MWh]", "26.5\\,\\text{MWh}", "[49.3]", "[1,400]")


def test_best_room_by_search_equals_the_ratio():
    ratio = 0.927 * 70 / (0.927 * 70 + 70 / 0.927 - 0.927 * 70)
    assert val("ratio", "ratio") == pytest.approx(ratio, abs=1e-3) == pytest.approx(0.927 ** 2, abs=1e-3)
    assert abs(val("room cost 90", "best") - val("room 90", "cells")) <= 0.5
    assert val("room 90", "cells") == pytest.approx(23.85 * ETA, abs=0.05)
    assert (87.1 - 8.6, 100.4 - 9.4) == pytest.approx((78.5, 91.0))
    printed("=0.86", "22.1\\,\\text{MWh}", "[17.7 MW]", "[23.8 MWh]", "[−9.4]")


def test_better_rule_is_judged_on_other_days():
    g = np.loadtxt(ROOT / "diagrams/data/ch51-r-judge.csv", delimiter=",", skiprows=1)[:, 1]
    assert len(g) == val("judge", "days") == 62
    assert (g < 0).sum() == val("judge", "worse") == 19
    assert g.mean() == pytest.approx(val("judge", "mean"), abs=0.5) == pytest.approx(420, abs=0.5)
    assert val("judge", "room_even") != val("judge", "room_odd")     # each half uses the rule of the other
    printed("[+420]", "[1,285]", "[209]", "۱۹ روز از ۶۲ روز")


def test_programme_penalties_from_the_figure_data():
    d = np.loadtxt(ROOT / "diagrams/data/ch51-r-prog.csv", delimiter=",", skiprows=1)
    d = d[(d[:, 0] >= 12) & (d[:, 0] <= 21)]
    for col, name in ((1, "old"), (2, "new")):
        e = d[:, 3] - d[:, col]
        pen = 10 * e[e > 0].sum() - 30 * e[e < 0].sum()
        assert pen == pytest.approx(val(f"programme {name}", "penalty"), abs=25)
    assert val("offer q0.25", "ku") < val("offer q0.1", "ku") < val("offer q0.5", "ku") < val("offer q0.02", "ku")
    printed("[1,099]", "[1,195]", "[1,288]", "[1,737]", "[279 MWh]", "=453$", "[14.7 MWh]")


def test_silence_uses_the_battery_time_of_chapter_34():
    usable = 300 / 1.526 - 4.2
    assert val("silent charger", "hours") == pytest.approx(usable / 44.7, abs=0.05)
    assert 22 + val("silent charger", "hours") - 24 == pytest.approx(val("silent charger", "end"), abs=0.01)
    room = 5.6 * math.log((60.7 - 24) / (60.7 - 35))
    assert val("room 40.7 C outside", "minutes") == pytest.approx(60 * room, abs=0.5)
    printed("=4.3\\,\\text{h}", "=2.0\\,\\text{h}", "[54.0 °C]")


def test_every_forecast_is_issued_before_it_is_used():
    """Leads of the two paths: hour of delivery minus lead = hour of issue."""
    p, da = np.asarray(s20.poc_actual(), float), le.grid(le.day_ahead())
    lead24 = np.asarray(s20.poc_forecast(24), float).reshape(365, 24)
    assert da[34, 10] == pytest.approx(lead24[34, 10])                  # lead 24 at hour 10 only
    assert not np.allclose(da[34, 11:15], lead24[34, 11:15])
    for issue in (8, 10):
        up = le.grid(le.update(issue))
        assert np.isnan(up[34, :issue]).all() and not np.isnan(up[34, issue:]).any()
        err = [np.nanstd(up[:, h] - p.reshape(365, 24)[:, h]) for h in (issue + 1, issue + 10)]
        assert err[1] > err[0]


def test_reactive_answer():
    for mw, mvar in ((83, 27), (57, 19), (51, 17)):
        assert round(mw * math.tan(math.acos(0.95))) == mvar
    assert val("reactive", "q83") == pytest.approx(27.3, abs=0.05)
    printed("[27 Mvar]", "[17 Mvar]", "[1.045 pu]")


def test_fallback_and_skill():
    assert val("fallback", "median") < val("fallback", "mean") < val("fallback", "q90")
    assert val("skill 1 h", "rmse") < val("skill 3 h", "rmse") < val("skill 24 h", "rmse")
    printed("[20,000]", "[38,000]", "[7.4 MW]", "[7.8 MW]", "[10.6 MW]")


def test_one_sided_sum_of_noise():
    """Half-normal mean: sum of positive parts = sum sigma / sqrt(2 pi)."""
    possible = val("week", "possible")
    expected = 0.03 * possible / math.sqrt(2 * math.pi)
    assert val("week noise", "plus") == pytest.approx(expected, rel=0.25)
    assert val("week noise", "minus") == pytest.approx(-expected, rel=0.25)
    w = {k: val("week", k) for k in ("cap", "T09", "block4", "T02", "gap")}
    assert val("week", "net") == pytest.approx(sum(w.values()) + val("week", "noise"), abs=0.01)
    assert val("week causes", "silent") == pytest.approx(w["block4"] + w["T02"] + val("week", "noise"), abs=0.01)
    assert val("week error", "random") == pytest.approx(0.03 * math.sqrt((val("week error", "good") ** 2 / 164) * 1.47), rel=0.15)
    printed("[533 MWh]", "[481 MWh]", "58.2\\,\\text{MWh}", "[49.8]", "[8.4]", "[56 MWh]", "[16 MWh]")


def test_claim_and_invoice():
    assert val("claim", "common") == pytest.approx(0.03 * sum(P), abs=0.01)
    assert val("claim", "indep") == pytest.approx(0.03 * math.hypot(*P), abs=0.01)
    limited = (P[2] / 1, P[3] / 1)                 # hours 13 and 14: block 4 held at 2 MW
    assert all(x - 5 > 80 for x in limited)            # the cap still binds with block 4 held
    own = val("claim corrected", "b13") + val("claim corrected", "b14")
    late = (83.55 - val("claim corrected", "b15") - 80) / 3
    assert val("claim corrected", "mwh") == pytest.approx(52.51 - own + late, abs=0.02)
    assert val("invoice", "ours") - val("invoice", "bill") == pytest.approx(4 * 79.07, abs=0.05)
    # the invoice compares delivered energy: every cause of the week is already outside it
    assert val("invoice", "gap") == pytest.approx(val("week", "gap"), abs=0.01)
    printed("[21 %]", "49.3\\,\\text{MWh}", "[668]", "[24,976]", "[24,660 MWh]")


def test_service():
    assert val("service", "factor") == pytest.approx((113 / 120 - 0.85) / 0.10, abs=1e-4)
    assert val("service", "pay") == pytest.approx(4400, abs=0.5)
    printed("[4,400]", "[1.35 MWh]", "[5.3 MWh]")


def test_sellers():
    for s in ("A", "B", "A corrected", "B corrected"):
        assert val(f"seller {s}", "rmse") == pytest.approx(math.hypot(val(f"seller {s}", "bias"), val(f"seller {s}", "sd")), rel=1e-4)
    assert val("seller A", "rmse") < val("seller B", "rmse")
    assert val("seller B corrected", "ku") < val("seller A corrected", "ku")
    printed("[434]", "[696]", "[361]", "=3600$", "=1200$")


def test_stops(day):
    lost = np.minimum(day, 100)[:, 8:14].sum(1)
    assert val("stop choice", "mean") == pytest.approx(lost[:360].mean(), abs=0.01)
    assert val("stop choice", "best") == pytest.approx(lost[:360].reshape(72, 5).min(1).mean(), abs=0.01)
    assert val("stop choice", "best") < val("stop choice", "pick") < val("stop choice", "mean")
    assert [round(x) for x in lost[330:335]] == [172, 120, 208, 164, 150]
    assert sum(x[1] for x in le.OUTAGES) == 226 and sum(x[2] for x in le.OUTAGES) == 138
    assert (10 - 6) * val("joined", "mw") + val("joined", "tap") == pytest.approx(val("joined", "saved"), abs=0.01)
    pm = np.minimum(day, 100)[:, 8:13]
    assert np.maximum(pm - 57, 0).sum(1).mean() == pytest.approx(val("joined", "tap"), abs=0.05)
    printed("[319]", "[251]", "[213]", "[37 MWh]", "[232 MWh]")


def test_calls_by_drawing_lots():
    rng = np.random.default_rng(7)
    n = 400_000
    mast = rng.random(n) < 0.05
    nobody = (rng.random((n, 3)) < 0.3).all(1)
    assert (mast | nobody).mean() == pytest.approx(val("one mast", "none"), abs=0.002)
    printed("0.076", "0.0015")


def test_wilson_by_the_quadratic():
    for k, n in ((17, 24), (68, 96), (24, 24)):
        z2, ph = 1.96 ** 2, k / n
        r = np.sort(np.roots([1 + z2 / n, -(2 * ph + z2 / n), ph * ph]).real)
        assert le.wilson(k, n) == pytest.approx(tuple(r), abs=1e-6)
    printed("از ۵۱ تا ۸۵ درصد", "۶۱ تا ۷۹")


def test_project_sheet(day):
    p = np.minimum(day[293, 10:15], 100)
    assert np.maximum(p - 75, 0).sum() == pytest.approx(48.83, abs=0.01)
    assert val("project", "left") == pytest.approx(36.8, abs=0.05)
    printed("58.3\\,\\text{MWh}", "[36.8 MWh]", "[2,580]")


def test_exercises():
    assert math.ceil(3 * 8760 / 1750) == 16
    assert sum(max(x - 75, 0) for x in (72, 84, 91, 78)) == 28
    assert (36 - (30 - 12 / ETA)) / ETA == pytest.approx(20.4, abs=0.05)
    cu, co = ETA * 60, 70 / ETA - ETA * 60
    assert (cu, co, cu / (cu + co)) == pytest.approx((55.6, 19.9, 0.74), abs=0.05)
    assert 6.8 / 44 == pytest.approx(0.15, abs=0.006)
    assert 3600 * (84 / 90 - 0.85) / 0.10 == pytest.approx(3000)
    assert (250 - 201) / (26 / 5) == pytest.approx(9.4, abs=0.05) and round(16400 / 70) == 234
    assert 1 - 566 / (8 * 8760) == pytest.approx(0.992, abs=5e-4)
    assert math.hypot(5, 6) == pytest.approx(7.8, abs=0.05)
    assert (0.1 + 0.9 * 0.04) * 0.05 == pytest.approx(0.0068)


def test_no_old_words_or_numbers_left():
    for old in ("بریده‌شده", "گمشده", "روش‌نامه", "دستورکار", "[479", "57.3", "[35.2", "[02:50]", "[445]", "[25,080]"):
        assert old not in TEXT, old
