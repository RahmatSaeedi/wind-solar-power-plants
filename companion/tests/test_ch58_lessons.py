"""Chapter 58 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import csv
import pathlib
import random
import re

import numpy as np
import pytest

from companion.ch43 import sources as s43
from companion.ch58 import lessons as le
from plantp import stdreg

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/58-international-standards.qmd",
         *sorted((ROOT / "chapters/58").glob("_58-[rxyz]*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u2011", "-").replace("\u00a0", " ")


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


def test_three_counts_of_one_morning():
    """The register of the morning is rebuilt from the list of changed cells."""
    rows = le.morning()
    joined = {r["id"]: (r["edition"] + " " + r["adoption_or_legal_status"] + " " + r["note"]).lower() for r in rows}
    letters = {i for i, t in joined.items() if "confirm" in t}
    words = {i for i, t in joined.items()
             if "confirm" in t.replace("confirmed", "").replace("confirmation", "")}
    assert (len(rows), len(letters), len(words)) == (197, 41, 26)
    dropped = letters - words
    assert [i for i in dropped if "not confirmed" in joined[i]] == ["STD-105"] and len(dropped) == 15
    assert "STD-187" not in letters and "check publication" in joined["STD-187"]
    check = {i for i, t in joined.items() if "check" in t.split() or " check " in t.replace(";", " ").replace(",", " ")}
    assert len(words | check) == len(stdreg.open_items(rows, le.OPEN)) == 34
    printed("| ۴۱ |", "| ۲۶ |", "| ۳۴ |", "پانزده ردیف")


def test_register_after_the_check():
    rows = stdreg.load(le.REGISTER)
    assert len(rows) == 198 and len(stdreg.open_items(rows, le.OPEN)) == 16
    names = [stdreg.key(r["designation"]) for r in rows]
    assert len(set(names)) == 195
    notes = [r["note"].lower() for r in rows]
    assert sum("not reviewed" in n or "no clause" in n or "not quoted" in n for n in notes) > len(rows) / 2
    printed("شانزده ردیف", "سه سند دو بار", "بیش از نیمی")


def test_topic_table_agrees_with_the_register():
    """Every designation and id of the topic table stands on one register row."""
    by = {r["id"]: r["designation"] for r in stdreg.load(le.REGISTER)}
    part = TEXT[TEXT.index("سندهای کلیدی برای شروع"):TEXT.index("{#tbl-ch58-topics}")]
    lines = [x for x in part.splitlines() if "STD-" in x]
    assert len(lines) == 11
    for line in lines:
        names = re.findall(r"\[([^\]]+)\]\{\.ltr\}", line)
        ids = [n for n in names if n.startswith("STD-")]
        docs = [n for n in names if not n.startswith("STD-")]
        assert len(ids) == len(docs)
        for i, d in zip(ids, docs):
            assert by[i].startswith(d), (i, d, by[i])


def test_open_items_reads_whole_words():
    r = dict(id="A", edition="reviewed and confirmed 2022", adoption_or_legal_status="", note="")
    assert stdreg.open_items([r]) == []
    assert stdreg.open_items([dict(r, note="Confirm before use")]) == ["A"]


def test_editions_of_five_years_from_the_dates():
    with open(le.PAGES, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    new = [r for r in rows if r["current_from"] > "2021-12-24"]
    first = [r for r in new if int(r["edition"]) == 1]
    assert (len(rows), len(rows) - len(first), len(new) - len(first)) == (117, 114, 32)
    by = {r["id"]: r for r in rows}
    assert by["STD-057"]["current_from"] == "2023-09-13" and by["STD-058"]["current_from"] == "2023-09-12"
    assert by["STD-173"]["stage"] == "Preparation of RVC" and by["STD-173"]["current_from"] == "2011-02-23"
    assert sum(r["stage"] != "" for r in rows) == 50
    amended = [r for r in rows if r["last_amendment"] > "2021-12-24" >= r["current_from"]]
    soon = [r for r in rows if r["next"] == "edition" and r["forecast"] <= "2028-12-24"]
    assert (len(amended), len(soon)) == (7, 35) and round(100 * 39 / 114) == 34
    assert by["STD-173"]["forecast"] == "2027-11-12" and by["STD-045"]["forecast"] == "2027-01-15"
    printed("۱۱۷", "۱۱۴", "\\frac{32}{114}=0.28", "هفت سند دیگر", "۳۵ سند از ۱۱۷", "۳۴ درصد", "[2027-11-12]", "[2027-01-15]")


def test_range_of_the_share_by_scanning():
    """Shares p whose own two-sigma band reaches 32/114."""
    n, seen = 114, 32 / 114
    fits = [p for p in np.arange(.001, 1, .0005) if abs(seen - p) <= 1.96 * np.sqrt(p * (1 - p) / n)]
    assert (min(fits), max(fits)) == pytest.approx(le.wilson(32, 114), abs=.001)
    assert (round(100 * min(fits)), round(100 * max(fits))) == (21, 37)
    assert (round(100 * (1 - (1 - min(fits)) ** 10)), round(100 * (1 - (1 - max(fits)) ** 10))) == (90, 99)
    printed("۲۱ تا ۳۷ درصد", "[90]{.ltr} تا [99]{.ltr}")


def test_heat_run_by_direct_search():
    """Second route to the temperature at switch-off: scan the end value and
    the time constant, solve r0 by least squares, keep the best curve."""
    t = np.array(s43.TESTS["cool_t_min"], float)
    y = np.array(s43.TESTS["cool_r_hv"], float)

    def search(n):
        best = (1e9, 0.0)
        for tau in np.arange(3, 30, .1):
            a = np.column_stack([np.ones(n), np.exp(-t[:n] / tau)])
            c, *_ = np.linalg.lstsq(a, y[:n], rcond=None)
            best = min(best, (float(((a @ c - y[:n]) ** 2).sum()), float(c.sum())))
        return best[1]
    assert le.rise(search(8)) == pytest.approx(66.5, abs=.1) and le.TRUE == 66.5
    assert le.rise(search(4)) == pytest.approx(66.8, abs=.1)
    assert le.rise(search(8), 225.0) == pytest.approx(64.0, abs=.1)
    assert .6643 / .5293 * 257 - 256 == pytest.approx(66.5, abs=.06)
    printed("[62.0 K]", "[66.5 K]", "[66.8 K]", "[64.0 K]", "[0.6643 Ω]", "[0.5293 Ω]", "=66.5\\ ")


def test_watch_by_simulation():
    rng = random.Random(58)
    p = 32 / 114
    hits = sum(any(rng.random() < p for _ in range(10)) for _ in range(20000)) / 20000
    assert hits == pytest.approx(.96, abs=.01)
    q = 1 - (1 - p) ** .4
    hits = sum(any(rng.random() < q for _ in range(10)) for _ in range(20000)) / 20000
    assert hits == pytest.approx(.73, abs=.015)
    assert 1 - .72 ** 3.6 == pytest.approx(.69, abs=.005) and 1 - .72 ** .6 == pytest.approx(.18, abs=.005)
    printed("=0.96$", "1-0.72^{4}=0.73", "=0.69$", "=0.18$", "=0.93$", "=0.65$")


def test_gap_in_logarithms():
    oil = np.exp(np.log(42.5) + .8 * np.log(332 / 300))
    g = np.exp(np.log(17.8) + 1.6 * np.log(3.5 / 3.2))
    assert round(oil, 1) == 46.1 and round(g, 1) == 20.5 and round(oil + g, 1) == 66.6
    assert s43.MAIN_B["p0_kw"] + s43.MAIN_B["pk_kw"] == le.OURS["loss"]
    printed("46.1+20.5=66.6", "[60.3 K]", "[65.6 K]", "[68.3 K]")
    rng = np.random.default_rng(1)
    a, b = rng.uniform(.7, 1, 50_000), rng.uniform(1.3, 2, 50_000)
    x = 42.5 * (332 / 300) ** a + 17.8 * (3.5 / 3.2) ** b
    assert (x.min(), x.max()) == pytest.approx((65.6, 68.3), abs=.1) and x.min() > 65
    assert 41 * 1.1 ** .8 == pytest.approx(44.2, abs=.1) and 15 * (3 / 2.8) ** 1.6 == pytest.approx(16.8, abs=.05)


def test_rules_by_random_draws():
    rng = np.random.default_rng(4)
    true = 66.5 + .8 * rng.standard_normal(400_000)
    assert 100 * np.mean(true > 65) == pytest.approx(97, abs=.2) and np.quantile(true, .05) > 65
    assert 65 - 2 * 1.6 == pytest.approx(61.8)
    printed("[97 %]", "[61.8 K]", "[64.9 K]")
    for edge, share in ((63.4, 2.3), (65.0, 50.0), (66.6, 97.7)):
        true = edge + .8 * rng.standard_normal(400_000)
        assert 100 * np.mean(true > 65) == pytest.approx(share, abs=.4)
        printed(f"[{edge} K]")
    assert 100 * np.mean(58.9 + .75 * rng.standard_normal(400_000) > 60) == pytest.approx(7, abs=.4)
    assert [le.decide(66.5, 65, 1.6, r) for r in ("buyer_safe", "simple", "seller_safe")] == \
        ["reject", "reject", "accept"]
    assert s43.MAIN_B["winding_rise"] == 65 and s43.MAIN_B["sound_lwa"] == 86


def test_clean_sample_by_bisection():
    def solve(n):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if (1 - mid) ** n > .05 else (lo, mid)
        return 100 * lo
    for n, shown in ((1, "95 %"), (3, "63 %"), (10, "26 %"), (59, "5.0 %"), (299, "1.0 %")):
        assert solve(n) == pytest.approx(float(shown.split()[0]), abs=.5 if n < 50 else .06)
    printed("$p=0.95$", "۵۹ نمونه")
    assert .9 ** 29 < .05 < .9 ** 28
    assert 7 / 10 * 6 / 9 == pytest.approx(.47, abs=.005)


def test_project_sheet():
    assert 52 * 1.1 ** 2 == pytest.approx(62.9, abs=.05)
    assert 58.9 + 1.5 > 60 > 58.9
    printed("=62.9", "58.9+1.5=60.4", "77.2+2=79.2", "[2026-11-27]", "[2026-12-18]")
    assert 70 * 1.05 ** 2 == pytest.approx(77.2, abs=.05)


def test_outputs_are_current():
    assert (ROOT / "companion/ch58/expected/lessons.txt").read_text(encoding="utf-8").splitlines() == le.main()
