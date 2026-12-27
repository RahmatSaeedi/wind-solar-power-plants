"""Chapter 46 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import itertools
import math
import pathlib
import random

import pytest

from companion.ch24 import lessons as l24
from companion.ch46 import lessons as ls

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/46-cable-switchgear-manufacturing.qmd",
         *sorted((ROOT / "chapters/46").glob("_46-[rxyz]*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")
OUT = ROOT / "companion/ch46/expected/lessons.txt"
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


# ---------------------------------------------------------------- the cable
def test_resistance_forward_again():
    """Warm the 20 degC value back up and find the reading."""
    for d, (raw, t) in ls.DRUMS.items():
        assert val(f"drum {d}", "r20") * (1 + .00403 * (t - 20)) == pytest.approx(raw, rel=1e-4)
    printed("[0.0777]", "[0.0781]", "[0.0810]")


def test_insulation_field_adds_up_to_the_voltage():
    n = 4000
    dx = (ls.R2 - ls.R1) / n
    c = ls.cm.field_kv_mm(ls.U0, ls.R1, ls.R1, ls.R2) * ls.R1
    volts = sum(c / (ls.R1 + (k + .5) * dx) * dx for k in range(n))
    assert volts == pytest.approx(33 / math.sqrt(3), rel=1e-5)


def test_missed_drums_by_listing_samples():
    def miss(n, bad, k):
        s = list(itertools.combinations(range(n), k))
        return sum(min(x) >= bad for x in s) / len(s)
    assert miss(14, 2, 3) == pytest.approx(val("sample of three", "miss"), abs=1e-5)
    assert miss(12, 2, 4) == pytest.approx(val("ex sample", "miss"), abs=1e-5)


def test_string_one_uses_chapter_24():
    assert l24.WS[1][0] == pytest.approx(1.88, abs=.005)
    assert ls.R20_MAX[630] == .0469
    printed("[1.88 km]", "[390 A]", "[47 kW]")


def test_void_factor_between_ball_and_slot():
    """Second route: depolarisation integral of an oblate void instead of its closed form."""
    def n_axis(q, steps=20000):                             # q = diameter / thickness, axes q, q, 1
        total, top = 0.0, 1.0
        for k in range(steps):                              # s = x/(1-x) maps 0..inf on 0..1
            x = (k + .5) / steps * top
            s = x / (1 - x)
            total += 1 / ((1 + s) ** 1.5 * (q * q + s)) / (1 - x) ** 2 / steps
        return q * q / 2 * total
    for q in (1.0, 2.0, 10.0):
        n = n_axis(q)
        assert ls.void_factor(q) == pytest.approx(ls.EPS / (ls.EPS - (ls.EPS - 1) * n), rel=2e-3)
    inner = ls.cm.field_kv_mm(ls.U0, ls.R1, ls.R1, ls.R2) * math.sqrt(2)
    assert inner * ls.void_factor(1) < 5.76 < inner * ls.EPS      # the ball stays quiet, the slot sparks
    printed("[1.23]", "[5.4 kV/mm]")


def test_pieces_after_cutting_out_the_thin_wall():
    assert val("cut", "piece1") + 50 + val("cut", "piece2") == 1400
    assert val("cut", "piece2") < 905 < val("cut", "need_ws1w2")
    assert val("cut", "need_pvf1w2") < val("cut", "piece2")
    printed("[905 m]", "[1224 m]")


def test_laid_drums_are_not_the_rejected_ones():
    assert not set(ls.PIECES) & set(ls.DRUMS)
    for d, cuts in ls.PIECES.items():
        assert sum(c[2] for c in cuts) <= 1400, d


# ---------------------------------------------------------------- joints
def test_contact_spots_from_one_disc():
    """Two half-spaces per spot, n spots in parallel, area set by the force."""
    f, rho, h = 29.17e3, 1.72e-8, .9e9
    for n, key in ((1, "r1"), (10, "r10")):
        a = math.sqrt(f / h / n / math.pi)
        assert 1e6 * 2 * rho / (4 * a) / n == pytest.approx(val("contact", key), rel=1e-4)


# ---------------------------------------------------------------- switchgear
def test_interlock_by_all_sixteen_states():
    legal = {s for s in itertools.product((0, 1), repeat=4) if not ls.forbidden(s)}
    good = set(ls.explore(ls.RULES))
    assert good <= legal and len(good) == 5
    bad = ls.explore({**ls.RULES, "truck in": lambda b, t, e, d: not b})
    assert len(bad) == 9 and sum(map(ls.forbidden, bad)) == 4
    assert val("interlock good", "allowed") == 8 and val("interlock good", "blocked") == 12
    for gone in ls.RULES:
        assert any(map(ls.forbidden, ls.explore({k: v for k, v in ls.RULES.items() if k != gone})))


def test_rise_of_the_incomer_for_every_exponent():
    for p in ("1.6", "1.8", "2.0"):
        assert val(f"rise {p}", "at1600") > 65 > val(f"rise {p}", "at1212")
        x = float(p)
        assert val(f"rise {p}", "limit_a") == pytest.approx(1250 * math.exp(math.log(65 / 55) / x), rel=1e-4)
        worst = 55 * math.exp(x * math.log(1276 / 1250))
        assert val(f"rise {p}", "at1276") == pytest.approx(worst, rel=1e-4)
        assert 55 < worst < 60                              # above the report, inside a 45 degC room
    printed("[1276 A]", "[57 K]")


def test_taking_out_the_third_rule_needs_three_moves():
    """Breadth-first by hand over the printed table of rules, without the module's rules."""
    def moves(s):
        b, t, e, d = s
        if t:
            yield (1, t, e, d)
        yield (0, t, e, d)
        if not b and not e:
            yield (b, 1, e, d)
        yield (b, 0, e, d)                                  # rule three is gone
        if not t:
            yield (b, t, 1, d)
        if not d:
            yield (b, t, 0, d)
        if e:
            yield (b, t, e, 1)
        yield (b, t, e, 0)
    level, seen, steps = {(0, 0, 0, 0)}, {(0, 0, 0, 0)}, 0
    while not any(map(ls.forbidden, level)):
        level = {n for s in level for n in moves(s)} - seen
        seen |= level
        steps += 1
    assert steps == 3
    assert LINES["ex truck out"]["path"].count(">") == 2


def test_every_reading_after_transport_uses_the_factory_value():
    assert val("site", "before") == ls.CONTACTS["BESS-A"][0] == 35
    assert val("site", "pct") == pytest.approx(100 * 9 / 35, rel=1e-4)
    printed("[1.4 kW]")


def test_bending_below_the_gland_plate():
    fits = {s: 12 * d <= 1300 for s, d in ls.DIAM.items()}
    assert fits == {240: True, 400: True, 630: False}
    printed("۱۱۰۴", "۱۲۷۲", "۱۴۵۲")


def test_battery_and_the_whole_line_up():
    assert val("dc half opens", "total") < 150 < val("dc all open", "total")
    n = val("dc springs", "at_once")
    assert 45 + 8 * n <= 100 < 45 + 8 * (n + 1)
    printed(r"8\times2\times5+45=125", r"15\times8+45=165")


# ---------------------------------------------------------------- panels
def test_wire_faults_by_drawing_panels():
    rng = random.Random(46)
    n, clean, left = 4000, 0, 0
    for _ in range(n):
        faults = sum(rng.random() < .001 for _ in range(1800))
        clean += faults == 0
        left += sum(rng.random() > .95 for _ in range(faults))
    assert clean / n == pytest.approx(val("wire faults", "none"), abs=.025)
    assert left / n == pytest.approx(val("wire faults", "left"), abs=.02)


def test_trip_matrix_counts():
    wrong = {(r, b) for r in ls.INTENT for b in ls.INTENT[r] ^ ls.BUILT[r]}
    assert wrong == {("failure WS1", "T1-Q2"), ("failure WS1", "T2-Q2")}
    assert (val("matrix", "cells"), val("matrix", "must"), val("matrix", "stay")) == (21, 7, 14)
    assert len(set(ls.ALL_BREAKERS)) == 17 and 20 * 17 == val("full matrix", "cells")
    assert sum(not b.endswith("Q1") for b in ls.ALL_BREAKERS) == 15
    # the intent follows from the one-line diagram: everything else on the stuck breaker's half
    feeds = {"T1-Q2", "WS2", "PVF3", "BC"}
    assert ls.INTENT["failure WS1"] == feeds and feeds - {"BC"} <= set(ls.HALF_A)
    printed("۳۴۰ خانه")


def test_earths_counted_by_walking_the_wires():
    """Second route: flood each circuit from its transformer core."""
    near = {}
    for a, b in ls.CT_WIRES:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    count = {}
    for core in (t for t in near if ":T1-" in t):
        seen, todo = {core}, [core]
        while todo:
            for x in near[todo.pop()] - seen:
                seen.add(x)
                todo.append(x)
        count[core.replace(":T1-", " core ")[:-2]] = sum(t.startswith("PE:") for t in seen)
    assert count == {"WS1 core 1": 1, "WS1 core 2": 2, "PVF2 core 1": 0, "PVF2 core 2": 1}
    for k, n in count.items():
        assert val(f"earths {k}", "n") == n


def test_added_relay_eats_two_margins():
    assert .30 - .012 == pytest.approx(.288)
    assert 60 + 20 + 60 + 12 == val("failure timer", "after") > val("failure timer", "set")
    assert val("failure timer", "spare_after") == 58


def test_relay_digest_ignores_order_only():
    d = {k: LINES[f"digest {k}"]["d"] for k in ("approved", "WS2", "other order")}
    assert d["approved"] == d["other order"] != d["WS2"]
    printed(d["approved"], d["WS2"])
    assert 100 * (1 - .800 / .8333) == pytest.approx(4, abs=.05)


# ---------------------------------------------------------------- traceability
def test_schedule_program_misses_the_sixth_fault():
    assert val("schedule", "faults") == 5 and val("schedule", "clean") == 0
    changed = sum(a != b for a, b in zip(ls.schedule_rows(), ls.planted()))
    assert changed == 6
    assert l24.BASE  # sizes come from chapter 24


def test_dossier_counts_from_the_list_of_missing_papers():
    ids = {r["id"] for r in ls.schedule_rows()}
    assert len(ids) == 22 and {c for c, _ in ls.MISSING} <= ids
    assert len(set(ls.MISSING)) == 6 and len({c for c, _ in ls.MISSING}) == 5
    assert val("dossier", "complete") == 17
    printed("132", "۱۷ مدار")


def test_project_label_turns_a_fail_into_a_pass():
    assert val("project drum", "label_r20") < .125 < val("project drum", "r20")
    assert abs(val("project tool C", "mean") - val("project tool D", "mean")) < 1
    assert val("project tool D", "s") > 4 * val("project tool C", "s")
    assert val("project suspects D", "lugs") == 3 * 6 and val("project suspects C", "lugs") == 0
    assert .96 < val("project ct", "load110") / val("project ct", "primary") < 1
    printed("[0.1235]", "[0.1253", "333", "[321 A]", "۱۸ کابل‌شویی")


def test_values_in_exercises():
    printed("0.0489", "[4.2 %]", "10.5", "[9.6 %]", "=0.42", "[1406 m]", "3333", "z=6/1.48=4.0",
            "0.48", "=140", "97.5", "87.5", "=22.6", "13.8")
    assert val("ex loss", "kw") == pytest.approx(50, abs=.5)


def test_outputs_current():
    before = OUT.read_text(encoding="utf-8")
    ls.main()
    assert OUT.read_text(encoding="utf-8") == before
