"""Chapter 45 (rewrite): results of lessons.py by a second route, inputs compared
with chapter 19, and the values printed in the text."""
import math
import pathlib
import random

import numpy as np
import pytest
from scipy import stats

from companion.ch19 import sources as src19
from companion.ch45 import lessons as le
from plantp import cellmfg as cf
from plantp import storage as sto

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/45-battery-manufacturing.qmd", *sorted((ROOT / "chapters/45").glob("_45-*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")
OUT = ROOT / "companion/ch45/expected/lessons.txt"
LINES = {}
for ln in OUT.read_text(encoding="utf-8").splitlines():
    if ": " in ln and not ln.startswith("#"):
        k, v = ln.split(": ", 1)
        LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


def test_the_cell_is_that_of_chapter_19():
    c = src19.LFP
    assert (c.q_ah, c.v_min, c.v_max, c.r0) == (314.0, 2.5, 3.6, .00025)
    assert val("product", "cells") == 39936 and val("window", "hi") == pytest.approx(1497.6)
    printed("[39936]", "[1518 V]", "1498\\ \\text{V}")


def ocv(s):
    """Open-circuit voltage written out again from chapter 19's text."""
    return 3.20 + .10 * s - .35 * math.exp(-25 * s) + .25 * math.exp(-25 * (1 - s))


def test_rest_drop_by_the_written_curve():
    for ma, d in ((11, 7), (11, 3), (35, 7), (35, 3), (60, 3)):
        ds = ma / 1000 * 24 * d / 314
        assert 1000 * (ocv(.3) - ocv(.3 - ds)) == pytest.approx(val(f"rest {ma} mA {d} d", "mv"), rel=1e-3)
        assert cf.k_value(ocv(.3), ocv(.3 - ds), d) * 1000 == pytest.approx(val(f"rest {ma} mA {d} d", "k"), rel=.01) \
            or cf.k_value(ocv(.3), ocv(.3 - ds), d) == pytest.approx(val(f"rest {ma} mA {d} d", "k"), rel=.01)
    printed("[0.62 mV]", "[1.99 mV]", "[0.85 mV]", "[1.46 mV]")


def test_short_rest_by_drawing_lots():
    rng = np.random.default_rng(3)
    n = 400_000
    lim = 1.5 * 3 / 7
    bad = rng.normal(val("rest 35 mA 3 d", "mv"), .12, n)
    good = rng.normal(val("rest 11 mA 3 d", "mv"), .12, n)
    assert (bad < lim).mean() == pytest.approx(val("apart 3 d", "miss"), abs=.002)
    assert 2000 * (good > lim).mean() == pytest.approx(val("apart 3 d", "false"), abs=.4)
    printed("1.5\\times\\frac37=0.64", "[4.8]", "[11.4]")


def test_lot_flags_only_the_story_cell():
    r = le.lot()
    assert [int(i) for i in np.flatnonzero(r["z"] > 3.5)] == [412]
    assert not (r["x"] > 1.5).any()
    s = [.25, .31, .18, .27, .91, .22, .29]
    med = sorted(s)[3]
    mad = sorted(abs(x - med) for x in s)[3]
    assert (.91 - med) / (1.4826 * mad) == pytest.approx(val("seven", "z"), abs=.01)
    printed("[5.3]", "=10.8")


def test_receiving_sample_by_drawing():
    rng = random.Random(5)
    seen = sum(any(k < 5 for k in rng.sample(range(2000), 50)) for _ in range(20_000)) / 20_000
    assert seen == pytest.approx(val("receiving 5 bad", "seen"), abs=.01)
    printed("۷۳۸ سلول")


def test_weakest_of_a_string_by_drawing():
    rng = np.random.default_rng(6)
    m = -rng.normal(0, 1, (20_000, 52)).min(axis=1).mean()
    assert m == pytest.approx(val("weakest", "of52"), abs=.02)


def test_weld_neighbours_by_counting():
    pairs = [(a, b) for a in range(102) for b in range(a + 1, 102)]
    assert len(pairs) == 5151 and sum(b - a == 1 for a, b in pairs) == 101
    printed("\\frac{101}{5151}", "0.52", "1.58")


def test_temperature_settings():
    assert 50 + 2 + 1 + 4 * .4 == pytest.approx(val("8 sensors", "hottest"))
    assert 55 - 2 - 1 - 7 * .4 == pytest.approx(val("4 sensors", "highest")) == pytest.approx(49.2)
    printed("[54.6 °C]", "[55.8 °C]", "[62.6 °C]", "=49.2")


def test_waiting_hour_by_hour():
    for name, ma, day in (("healthy", 11, 297), ("healthy + bms", 61, 54), ("leaker + bms", 85, 38)):
        q, h = .30 * 314, 0
        while q > .05 * 314:
            q -= ma / 1000
            h += 1
        assert h / 24 == pytest.approx(val(f"drain {name}", "days"), abs=.1)
        assert round(h / 24) == day


def test_day_22_step_by_step():
    """Rack with one leaking cell; the balancer lowers the others by at most 0.2 Ah a day."""
    others = cell = .9 * 314
    for _ in range(22):
        others -= .011 * 24
        cell -= .035 * 24
        others -= min(.2, others - cell)
    gap = (others - cell) / 314
    assert 100 * gap == pytest.approx(val("day 22", "behind"), abs=1e-3)
    assert 1000 * (ocv(.1) - ocv(.1 - gap)) == pytest.approx(val("day 22", "mv"), abs=.01)
    # a leak below the hidden limit never shows
    others = cell = 280.0
    for _ in range(400):
        others -= .011 * 24
        cell -= .016 * 24
        others -= min(.2, others - cell)
    assert others - cell == pytest.approx(0, abs=1e-9)
    printed("11\\ \\text{kWh}", "[19.3 mA]")


def test_two_routes_to_the_leak():
    assert val("two routes", "ratio") < 1
    assert val("trend error", "u") == pytest.approx(math.sqrt(sum(val("trend error", k) ** 2 for k in (
        "first", "last", "bleed", "healthy"))), rel=1e-3)
    assert abs(val("true gaps", "v22") - 31) < 2 and abs(val("true gaps", "v8") - 9) < 2
    printed("35.7\\ \\text{mA}", "37.9\\ \\text{mA}")


def test_soc_error_by_moving_the_voltage():
    for s in (10, 50, 90):
        ds = 2e-3 / ((ocv(s / 100 + .001) - ocv(s / 100 - .001)) / .002)
        assert 100 * ds == pytest.approx(val(f"soc error {s} %", "two_mv"), rel=.01)
    assert val("floor", "floor") == pytest.approx(9.4 + 1.2, abs=.01)
    printed("[10.6 MWh]", "[2.4 MWh]")


def test_racks_by_placing_every_cell():
    racks = {}
    for k in range(39936):
        lot = 4497 + k // 2000
        racks.setdefault(lot, set()).add((k // 4992 + 1, k % 4992 // 416 + 1))
    three = racks[4507] | racks[4508] | racks[4509]
    assert len(three) == 15 == val("racks rest", "n")
    assert len(racks[4507]) == 5 and (5, 3) in racks[4507]
    assert len(three | racks[4503]) == 21 == val("union", "n")
    second = set().union(*(racks[n] for n in range(4511, 4517)))
    assert len(second) == 29 == val("second factory racks", "n") and min(second) == (6, 8)
    assert not second & three
    printed("۲۹ رک")


def test_other_leakers_by_counting():
    mean = 51 / 34000 * 6000
    assert mean == pytest.approx(9)
    p = sum(math.exp(-9) * 9 ** k / math.factorial(k) for k in range(8))
    assert p == pytest.approx(val("search", "p_le7"), rel=1e-3)
    assert stats.poisson.cdf(14, 9) - stats.poisson.cdf(3, 9) > .9


def test_simulator_and_the_planted_fault():
    good = le.random_runs(cf.SocSim, runs=80, seed=9)
    bad = le.random_runs(le.LossyCount, runs=80, seed=9)
    assert good == {"window": 0, "balance": 0}
    assert bad["window"] == 0 and bad["balance"] > 0
    assert val("sim random faulty", "balance") == 105
    printed("| ۲۰۰ | ۰ | ۱۰۵ |")


def test_project_sheet():
    assert val("BM rest", "limit") > 1.05 and val("BM rest", "z") > 3.5
    assert val("BM rest", "leak") == pytest.approx(1.05 / .0401, abs=.1)
    assert val("BM balance", "alarm") == 51
    assert val("BM wait", "bad_bms") < 5 < val("BM wait", "bms")
    printed("[26 ± 3 mA]", "[26.2 %]", "[21.1 %]", "[9.0 %]", "[3.9 %]")


def test_later_container_is_not_one_of_the_twenty_lots():
    assert LINES["BM racks"]["first"] == "C9-R01" and val("BM racks", "all") == 12
    assert "[L4512" not in TEXT and "[C7-R" not in TEXT
    # alarm day and its range, from the leak and its uncertainty
    def day(extra_ma):
        return 2.6737 / (100 * (extra_ma * .024 - .2) / 314)
    assert [math.ceil(day(x)) for x in (15.201, 18, 12)] == [51, 37, 96]     # 26, 29 and 23 mA
    printed("از روز ۳۷ تا روز ۹۶", "[C9-R01]")


def test_first_charge_alarm_hour_by_hour():
    """60 days of waiting, then charge until the healthy cells reach 90 %."""
    ok, bad = .30 * 314 - .011 * 24 * 60, .30 * 314 - .035 * 24 * 60
    assert 1000 * (ocv(ok / 314) - ocv(bad / 314)) == pytest.approx(21.03, abs=.01)
    bad += .9 * 314 - ok
    ok = .9 * 314
    assert 1000 * (ocv(ok / 314) - ocv(bad / 314)) == pytest.approx(30.2, abs=.05)
    first_below, h = None, 0
    while ok > bad:                          # balancer day and night at 0.1 A
        ok -= .011 + .1
        bad -= .035
        h += 1
        if first_below is None and 1000 * (ocv(ok / 314) - ocv(bad / 314)) < 30:
            first_below = h
    assert first_below in (1, 2)
    assert h / 24 == pytest.approx(19, abs=.1)
    printed("=0.0302", "=0.0211", "=19", "۱۹ روز")


def test_days_without_supply_lift_the_gap():
    ok, bad = .30 * 314 - .011 * 24 * 60 - .05 * 240, .30 * 314 - .035 * 24 * 60 - .05 * 240
    assert 1000 * (ocv(ok / 314) - ocv(bad / 314)) == pytest.approx(37.06, abs=.05)
    printed("[21.1]", "[10.1]", "[37 mV]")


def test_two_degrees_of_the_hall():
    lim, sd = 1.5 * 3 / 7, .12
    assert 2000 * stats.norm.sf((lim - .2648 - .2) / sd) == pytest.approx(138, abs=1)
    assert stats.norm.cdf((lim - .8456 + .2) / sd) == pytest.approx(.49, abs=.01)
    printed("حدود ۱۴۰ سلول")


def simulate(leaks, days=60, hours=2):
    """Independent hourly balancer: bleed 0.1 A while above the lowest cell."""
    q = np.full(len(leaks), 280.0)
    on = np.zeros(len(leaks))
    steps = 120                              # one-minute steps in the two hours
    for d in range(days):
        q = q - np.asarray(leaks) * .024
        for _ in range(steps):
            out = np.minimum(q - q.min(), .1 * hours / steps)
            q = q - out
            on += out / .1 * (d >= days - 10)
    return on / 10


def test_log_betrays_only_the_lowest_cell():
    for second, hours in ((11, 2), (30, 1.2), (25, 2)):
        h = simulate([35, second] + [11] * 6)
        assert h[0] == 0 and h[1] == pytest.approx(hours, abs=.06) and h[2] == pytest.approx(2, abs=.02)
    h = simulate([60, 35] + [11] * 6)
    assert h[0] == 0 and h[1] == pytest.approx(2, abs=.02)


def test_healthy_racks_are_not_flagged():
    rng = np.random.default_rng(45)
    for sd in (.2, 1.0):
        med = [np.median(simulate(rng.normal(11, sd, 416), days=30)) for _ in range(6)]
        assert max(med) < 1.5 * np.median(med)
        assert np.median(med) == pytest.approx(val(f"scatter {sd:g} mA", "hours"), rel=.2)
        assert 1.2 > 1.5 * np.median(med)    # a leak of 16 mA is still found


def test_cost_of_the_cells_found():
    assert val("cost of the escapes", "cells") * 25 == 125 == val("cost of the escapes", "ku")
    printed("۱۲۵ هزار", "۵۰ هزار دیگر")


def test_farthest_cell_on_the_sensor_map():
    for n, far in ((8, 4), (4, 7)):
        at = le.SENSOR_AT[n]
        assert len(at) == n and max(min(abs(c - a) for a in at) for c in range(1, 53)) == far


def test_one_container_by_hand():
    out = 5.016 * .8 * math.sqrt(.86)
    assert out == pytest.approx(val("one box", "out"), abs=1e-3)
    assert out / 2.5 == pytest.approx(1.49, abs=.005) and out * .9 == pytest.approx(3.35, abs=.005)
    printed("=3.72", "=4.33", "=3.35")


def test_storage_ageing_is_chapter_19():
    assert 100 * float(sto.calendar_fade(1, 35, .5)) == pytest.approx(val("store 12 months 35 C 50 %", "loss"), rel=1e-3)
    assert val("store 3 months 25 C", "loss") == pytest.approx(val("store 12 months 25 C", "loss") / 2, rel=1e-3)


def test_no_process_value_and_no_first_draft_error():
    for bad in ("نقطه شبنم", "mg/cm", "دوغاب", "گریز", "غیرفعال", "کارفرما", "نسخه نخست کتاب"):
        assert bad not in TEXT, bad


def test_output_is_current(monkeypatch):
    monkeypatch.setattr(le, "csv", lambda *a, **k: None)
    le.OUT.clear()
    for ln in OUT.read_text(encoding="utf-8").splitlines():
        if ln.startswith("# "):
            le.OUT.append(ln)
            getattr(le, ln[2:])()
    assert "\n".join(le.OUT) + "\n" == OUT.read_text(encoding="utf-8")
