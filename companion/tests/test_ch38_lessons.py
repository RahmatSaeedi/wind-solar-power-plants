"""Chapter 38 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import math
import pathlib
import random
import re
from fractions import Fraction

import pytest

from companion.ch38 import lessons, sources as src

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/38-detailed-design-documents.qmd", *sorted((ROOT / "chapters/38").glob("_38-*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")
LINES = {}
for ln in (ROOT / "companion/ch38/expected/lessons.txt").read_text(encoding="utf-8").splitlines():
    if ": " in ln and not ln.startswith("#"):
        k, v = ln.split(": ", 1)
        LINES[k] = dict(x.split("=", 1) for x in v.split(", "))


def val(line, key):
    return float(LINES[line][key])


def neighbour(path):
    return (ROOT / path).read_text(encoding="utf-8").replace("\u00a0", " ")


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


# ---------------------------------------------------------------- register
def test_status_counts_from_the_ids_alone():
    """Recount with a plain regex: which documents fall out of the table by discipline?"""
    good = [d for d in src.DOCS if re.fullmatch(r"PLP-(GEN|ELE|CIV|MEC|CTL|ENV|PRJ)-[A-Z]{3}-\d{4}", d["id"])]
    assert len(src.DOCS) == 120 and len(good) == 118 == val("maturity counted", "total")
    assert sum(d["status"] == "IFC" for d in src.DOCS) == 22
    printed("[118]", "[120]")


def test_late_documents_recounted_from_the_rows():
    due = [d for d in src.DOCS if d["planned_week"] < 40]
    assert sum(d["planned_week"] == 40 for d in src.DOCS) == 1    # the one document of this very week
    late = [d for d in due if d["status"] not in ("IFC", "ASB")]
    assert (len(late), len(due)) == (50, 72) == (val("late", "n"), val("late", "of"))
    assert sum(d["status"] in ("WIP", "IFR") for d in late) == 24
    by = {k: [sum(d["id"].startswith(f"PLP-{k}-") and d["status"] == s for d in late)
              for s in ("WIP", "IFR", "IFA", "APP")] for k in ("ELE", "CIV", "CTL", "MEC")}
    assert by == {"ELE": [1, 15, 8, 3], "CIV": [0, 3, 7, 0], "CTL": [0, 2, 4, 0], "MEC": [0, 0, 2, 0]}
    assert sum(map(sum, by.values())) == 45
    waiting = [d for d in src.DOCS if re.fullmatch(r"PLP-CIV-DWG-\d{4}|PLP-CIV-(?!DWG)[A-Z]{3}-\d{4}", d["id"]) and d["status"] == "WIP"]
    assert len(waiting) == 7 and all(d["planned_week"] > 40 for d in waiting)
    printed("پس ۵۰ سند، حدود [70 %]", "| برق | ۲۷ | ۱ | ۱۵ | ۸ | ۳ | ۲۰ |", "| عمران | ۱۰ | ۰ | ۳ | ۷ | ۰ | ۷ |")


def test_histories_end_where_the_register_is():
    today = {d["id"]: d["status"] for d in src.DOCS}
    assert all(h[-1] == today[k] for k, h in src.HISTORY.items())
    direct = [k for k, h in src.HISTORY.items() if "IFC" in h and h[h.index("IFC") - 1] != "APP"]
    assert direct == ["PLP-ELE-CAL-0101", "PLP-CTL-DWG-0104"]
    printed(*(f"[{k}]" for k in direct), "[PLP-ELE-DWG-0119]")


def test_review_rounds_by_summing_the_series():
    for dis, p in lessons.P_BACK.items():
        mean = sum(k * p ** (k - 1) * (1 - p) for k in range(1, 200))
        assert val(f"cycle {dis}", "rounds") == pytest.approx(mean, rel=1e-5)
        weeks = sum((2 * k + (k - 1)) * p ** (k - 1) * (1 - p) for k in range(1, 200))
        assert val(f"cycle {dis}", "weeks") == pytest.approx(weeks, rel=1e-5)
    printed("[1.33]", "[3.0]")


def test_backlog_from_cumulative_curves():
    """Largest backlog = largest surplus over any run of consecutive weeks."""
    arr = [18 + 14 * math.exp(-((w - 42) / 5) ** 2) for w in range(30, 53)]
    for cap in (25, 30):
        best = max(sum(arr[i:j]) - cap * (j - i) for i in range(23) for j in range(i + 1, 24))
        assert val(f"queue {cap}", "peak") == pytest.approx(best, rel=1e-4)


# ------------------------------------------------------------ requirements
def test_requirement_rows_follow_chapter_17():
    register = neighbour("chapters/17/_17-e-registers.qmd")
    for number in range(1, 13):
        assert f"[{number:03d}]" in register
    assert {r[0][:3] for r in lessons.REQ_ROWS} == {f"{n:03d}" for n in range(1, 13)}
    for word in ("100 MW", "97 %", "0.95", "1.1 %", "80 kW"):
        assert word in register
    printed("[76 %]", "[82 %]", "[83 %]", "[100 %]")


def test_split_rows_hold_a_gap_the_whole_row_hides():
    empty = {r[0] for r in lessons.REQ_ROWS if not r[2]}
    assert empty == {"008", "009a", "010", "011b"}
    evidence = [r for r in lessons.REQ_ROWS if r[4]]
    assert [r[0] for r in evidence] == ["004b"] and evidence[0][3] == "analysis"
    assert next(r for r in lessons.REQ_ROWS if r[0].startswith("012"))[3] == "test"
    assert 13 / 17 == pytest.approx(val("rvtm split", "design_pct") / 100, abs=1e-5)


def test_inverter_values_of_chapters_9_and_23():
    assert "5292" in neighbour("chapters/09/_09-b-sine.qmd")
    assert "84.3 kW" in neighbour("chapters/09/_09-c-heat.qmd")
    assert 5292 / 620 > 8 and 5292 / 620 < 9
    assert re.search(r"13\.5\s*(kA|\\ \\text\{kA\})", neighbour("chapters/23/_23-g1-grid.qmd"))
    printed("[84.3 kW]", "[13.5 kA]", "5292")


def test_open_interface_items_have_a_stated_gap():
    gaps = [k + 1 for k, row in enumerate(src.ICD) if row[4]]
    assert len(src.ICD) == 12 and gaps == [3, 4, 5, 7, 12]
    table = TEXT[TEXT.index("| ۱ | مکانیکی"):TEXT.index("{#tbl-ch38-icd}")]
    assert table.count("**تعیین‌نشده**") == 5 and table.count("| بسته |") == 7


def test_limit_of_requirement_003_is_that_of_chapter_28():
    assert "[83 MW]" in neighbour("chapters/28/_28-f-promise.qmd")
    printed("[83 MW]")


# ---------------------------------------------------------------- drawings
def test_revision_two_is_the_schedule_of_chapter_23():
    text = neighbour("chapters/23/_23-d1-workshop.qmd")
    for tag, (_, new) in lessons.SCHEDULE.items():
        if tag.startswith("=WS1"):
            row = next(ln for ln in text.splitlines() if ln.startswith(f"| [{tag}]"))
            assert f"[{new[0]} mm²]" in row and f"[{new[1]:.2f} km]" in row


def test_silent_changes_by_hand():
    assert LINES["revision diff"]["which"] == "=WS1-W1:km/=PVF2-W3:km/=PVF2-W5:row"
    assert "0.0613" in neighbour("chapters/24/_24-a-cable.qmd")
    extra = 3 * 0.0613 * 0.78 * 368 ** 2 / 1000
    assert val("string loss kW", "w1_extra") == pytest.approx(extra, rel=1e-4)
    printed("[19.4 kW]")


def test_six_gaps_in_five_title_blocks():
    assert sum(map(len, lessons.TITLES.values())) == 6 and len(lessons.TITLES) == 5
    printed("شش کمبود در پنج نقشه")


# -------------------------------------------------------------- one number
def test_tower_numbers_are_those_of_chapter_30():
    text = neighbour("chapters/30/_30-a-actions.qmd")
    shown = TEXT + neighbour("diagrams/ch38-r-tower.tex")
    for n in (341, 371, 373, 417):
        assert f"[{n} t]" in text
        assert re.search(rf"(?<!\d){n}(?!\d)", shown)
    assert 373 * 1.12 == pytest.approx(417.8, abs=.1)


def test_unit_plate_values_of_chapter_25():
    text = neighbour("companion/ch25/expected/lessons.txt")
    for x in ("mva56=5.16737", "mva56=4.87941", "plate45=5.41045", "at_100=5.05981"):
        assert x in text
    printed("[5.17 MVA]", "[4.88]", "[5.06 MVA]")


def closure(graph):
    """Reach by repeated squaring of a set relation, not by walking a queue."""
    reach = {k: set(v) for k, v in graph.items()}
    changed = True
    while changed:
        changed = False
        for k in reach:
            new = set().union(reach[k], *(reach[x] for x in reach[k]))
            if new != reach[k]:
                reach[k], changed = new, True
    return reach


def test_change_c017_by_closure():
    """Close the relation without the arrows that leave a document signed "no effect"."""
    full, cut = {}, {}
    for a, b, _ in src.ARROWS:
        full.setdefault(a, set()).add(b)
        full.setdefault(b, set())
        cut.setdefault(b, set())
        cut.setdefault(a, set())
        if a not in src.NO_EFFECT:
            cut[a].add(b)
    assert len(src.ARROWS) == 17
    every = closure(full)[src.ROOT] | {src.ROOT}
    opened = closure(cut)[src.ROOT] | {src.ROOT}
    fixed = opened - src.NO_EFFECT
    assert (len(every), len(opened), len(fixed)) == (16, 15, 14)
    correct = sum(src.CORRECT_H[d] for d in fixed)
    assert (len(opened), correct) == (15, 100)
    assert (15 + 100) * 95 == 10_925 and 10_925 + 10 * 6000 == 70_925
    three = {"equipment list", "transformer data sheet", "one-line diagram"}
    assert sum(src.CORRECT_H[d] for d in three) + 3 == 19
    printed("| جمع | ۱۵ سند باز شد، ۱۴ سند اصلاح شد | [15]{.ltr} | [100]{.ltr} |", "[70.9]", "۹۶ ساعت", "۱۲۷ ساعت")


def test_arrow_table_and_figure_hold_the_same_arrows():
    table = TEXT[TEXT.index("| **مشخصات فنی** |"):TEXT.index(": هفده پیکان")]
    assert sum(ln.startswith("| ") for ln in table.splitlines()) == len(src.ARROWS)
    fig = neighbour("diagrams/ch38-r-impact.tex")
    solid = re.search(r"\\foreach .a/.b in \{(.*?)\}", fig, re.S)[1]
    assert len(solid.split(",")) == 16 and "(cs.west) -- (pp.east)" in fig


def test_change_c018_by_closure():
    two = closure(lessons.C018)[lessons.C018_ROOT] | {lessons.C018_ROOT}
    assert (len(two), sum(lessons.C018_H[d] for d in two)) == (13, 70)
    assert 70 * 95 + 9000 == 15_650
    printed("| جمع | ۱۳ سند | [70]{.ltr} |", "[15.7]")


def test_battery_of_chapter_34():
    assert "277" in neighbour("chapters/34/_34-r5-supply.qmd")
    need = (150 + 44.7 * 238 + 100) / 60 * 1.11 * 1.25 * 1.10
    assert need == pytest.approx(277, abs=.5) and 250 < need < 300


# ----------------------------------------------------------------- control
def test_earned_value_with_exact_fractions():
    credit = {"WIP": Fraction(1, 10), "IFR": Fraction(3, 10), "IFA": Fraction(3, 5),
              "APP": Fraction(4, 5), "IFC": Fraction(9, 10)}
    ev = sum(d["hours"] * credit[d["status"]] for d in src.DOCS)
    due = sum(d["hours"] for d in src.DOCS if d["planned_week"] <= 40)
    assert ev == 3012 and due == 4451
    assert float(ev / (due * Fraction(9, 10))) == pytest.approx(0.752, abs=5e-4)
    # the older comparison could not reach 1: every document on time gives 0.9
    assert Fraction(9, 10) * due / due < 1
    printed("=0.75", "=0.85", "=4006")


def test_due_documents_only_and_the_road_to_issue():
    credit = src.CREDIT
    ev_due = sum(d["hours"] * credit[d["status"]] for d in src.DOCS if d["planned_week"] <= 40)
    assert ev_due / 4005.9 == pytest.approx(0.659, abs=5e-4)
    assert (0.9 * 7342 - 3012) / (7342 - 3553) == pytest.approx(0.949, abs=5e-4)
    printed("$2641/4006$", "[0.66]", "3596/3789=0.95", "[7795]")


def test_question_ages():
    t = src.TQS
    bins = [sum(a < x <= b for x in t) for a, b in ((0, 7), (7, 14), (14, 30), (30, 99))]
    assert sum(bins) == len(t) == 42 and bins[2] + bins[3] == 18 and max(t) == 47
    fa = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    printed("| تعداد | " + " | ".join(str(b).translate(fa) for b in bins) + " |", "15\\times2=30", "42/15=2.8")


def test_forecasts_by_remaining_work():
    bac, ev, ac = 7342, 3012, 3553
    rest = bac - ev
    assert ac + rest * ac / ev == pytest.approx(val("eac", "same"), abs=.1)      # same cost per hour earned
    assert ac + rest == val("eac", "over")
    assert rest / (bac - ac) == pytest.approx(1.14, abs=.005)


def test_sample_chance_by_drawing_one_by_one_and_by_simulation():
    for m in (10, 20, 40, 80):
        miss = 1.0
        for i in range(m):
            miss *= (194 - i) / (200 - i)
        assert val(f"check {m}", "chance") == pytest.approx(100 * (1 - miss), abs=1e-3)
    rng = random.Random(38)
    hits = sum(any(x < 6 for x in rng.sample(range(200), 20)) for _ in range(20000)) / 20000
    assert hits == pytest.approx(0.473, abs=.015)
    printed("[47 %]", "[96 %]")


def test_unit_transformer_order_by_listing_every_path():
    work = lessons.ORDER_WORK
    after = {t: [n for n, (_, pre) in work.items() if t in pre] for t in work}

    def paths(t):
        return [[t, *q] for n in after[t] for q in paths(n)] or [[t]]
    length = {tuple(q): sum(work[t][0] for t in q) for q in paths(next(iter(work)))}
    assert sorted(length.values()) == [3, 3, 4]
    assert 40 + max(length.values()) == 44 == lessons.ORDER_DUE == val("order end", "week")
    assert 40 + 1 + 1 + 1 + 2 + 1 == 46 == val("order end two", "week")
    printed("40+1+1+1+2+1=46", "44-46=-2")


def test_desk_order():
    order = sorted(lessons.DESK, key=lambda d: (lessons.DESK[d][0], -lessons.DESK[d][1]))
    assert "/".join(order[:4]) == LINES["desk"]["first"]


def test_order_week_by_listing_every_path():
    from companion.ch38.examples_s import WORK
    after = {t: [s for s, (_, pre) in WORK.items() if t in pre] for t in WORK}

    def longest(t):
        return WORK[t][0] + max((longest(s) for s in after[t]), default=0)
    assert 10 + longest("load flow") == 26 == val("cpm end", "week")
    through = 3 + 2 + 4 + 2
    assert (26 - 10) - through == 5 == val("cpm earthing study", "slack")


def test_faults_that_reach_the_site_as_products():
    left = 40 * .5 * .4 * .4 * .5 + 50 * .4 * .4 * .5 + 30 * .4 * .5
    assert val("contain base", "site") == pytest.approx(left)
    better60 = 40 * .5 * .3 * .4 * .5 + 50 * .3 * .4 * .5 + 30 * .4 * .5
    better_ifc = left / .5 * .4
    before90 = 20 * .4 + 50 * .4 + 30
    better90 = before90 * .3 * .5
    assert better60 == pytest.approx(10.2) and better_ifc == pytest.approx(9.28)
    assert better90 == pytest.approx(8.7) and better90 < better_ifc < better60
    # hours saved by the better 90 % review: 5.8 more found there (6 h), 2.9 fewer later (10 h) and on site (60 h)
    assert 2.9 * 10 + 2.9 * 60 - 5.8 * 6 == pytest.approx(val("contain +10 at 90 %", "saved"), abs=.01)
    # with equal shares the two last reviews tie in number
    assert before90 * .4 * .5 == pytest.approx(before90 * .5 * .4)
    printed("[11.6]", "[10.2]", "[9.3]", "[8.7]", "| ۳۱ | ۱۰۲ | ۱۶۸ | ۱۱۶ |")


def test_loops_and_marks_of_the_matrix():
    needs = lessons.DSM
    pairs = {frozenset((a, b)) for a in needs for b in needs[a] if a in needs[b]}
    assert pairs == {frozenset(("short circuit", "transformer spec")), frozenset(("cable sizing", "protection"))}
    table = TEXT[TEXT.index("| ۱. پخش بار | ·"):TEXT.index("{#tbl-ch38-dsm}")]
    assert table.count("×") == sum(map(len, needs.values())) == 10


# ------------------------------------------------------------- information
def test_raci_rows_and_the_line_relay():
    count = [sum("A" in c for c in row.split()) for row in lessons.RACI.values()]
    assert (count.count(0), count.count(2), len(count)) == (2, 1, 7)
    assert 400 / 800 * 600 == 300
    printed("سه مورد از هفت مورد", "0.500\\times600=300")


def test_transmittals_against_the_register():
    today = {d["id"]: d["status"] for d in src.DOCS}
    wrong = {k: (v, today[k]) for k, v in lessons.SENT.items() if today[k] != v}
    assert wrong == {"PLP-ELE-CAL-0104": ("IFA", "IFR"), "PLP-CIV-DWG-0109": ("IFC", "IFA")}
    for k, (a, b) in wrong.items():
        printed(f"| [{k}]{{.ltr}} | [{a}]{{.ltr}} | [{b}]{{.ltr}} |")


def test_release_gate_follows_the_other_tables():
    r = lessons.RELEASE
    assert len(r) == 8 and sum(r.values()) == 3 and not r["specification approved"]
    table = TEXT[TEXT.index("| مشخصات فنی تأیید شده |"):TEXT.index("{#tbl-ch38-release}")]
    assert table.count("**نه") == 5 and "سه شرط از هشت شرط" in table



def test_clean_rows_and_bounds():
    fails = [400 - val("data quality", k) for k in
             ("tag_format", "tag_unique", "parent_exists", "serial_present", "unit_valid")]
    assert fails == [5, 6, 4, 12, 6]
    assert 400 - sum(fails) <= val("data quality", "clean") <= 400 - max(fails)
    printed("شمارش واقعی ۳۶۷ داد", "۳۳ سطر رد")


def test_mean_hides_a_missing_critical_item():
    w = [3, 3, 2, 3, 1, 2, 1]
    full = [1, 1, 1, 0, 1, 1, 1]
    assert sum(a * b for a, b in zip(w, full)) / sum(w) == pytest.approx(.8)
    assert (1301 - 300) / 15 == pytest.approx(66.7, abs=.05)
    printed("=86.7", "[80 %]", "1001/15=66.7")


def test_no_figure_data_is_stale():
    data = ROOT / "diagrams/data"
    assert (data / "ch38-r-queue.csv").read_text().splitlines()[0] == "week,arrivals,cap25,cap30"
    last = (data / "ch38-r-scurve.csv").read_text().splitlines()[-1].split(",")
    assert float(last[1]) == pytest.approx(.9 * 7342)
