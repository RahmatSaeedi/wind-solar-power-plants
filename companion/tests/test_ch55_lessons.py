"""Numbers printed in chapter 55, computed again by a second route."""
from __future__ import annotations

import itertools
import math
from datetime import date
from pathlib import Path

import numpy as np
import pytest

from companion.ch55 import lessons as ls
from companion.ch55 import register as rg

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "chapters" / "55").glob("_55-*.qmd"))
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES)
OUT = (ROOT / "companion/ch55/expected/lessons.txt").read_text(encoding="utf-8")


def printed(*items: str) -> None:
    for x in items:
        assert x in TEXT, f"not printed in the chapter: {x}"


def longest(tasks: dict) -> float:
    """Longest path by trying every order-respecting chain."""
    def end(t):
        d, pre = tasks[t]
        return d + max((end(p) for p in pre), default=0)
    return max(end(t) for t in tasks)


def test_life_of_the_text():
    assert (date(2026, 6, 13) - date(2024, 3, 13)).days / 30.44 == pytest.approx(27, abs=0.1)
    years = (date(2026, 12, 24) - date(2024, 3, 13)).days / 365.25
    assert 8 / years == pytest.approx(2.88, abs=0.005)
    assert 1 - math.exp(-2.88 * 11.5 / 12) == pytest.approx(0.94, abs=0.005)
    # the phrase: 67 days and then 63 days
    assert 67 + 63 == (date(2024, 5, 19) - date(2024, 3, 13)).days + (date(2024, 8, 3) - date(2024, 6, 1)).days == 130
    # interval of the rate: Poisson tails at both ends
    def cdf(n, m):
        return sum(math.exp(-m) * m ** k / math.factorial(k) for k in range(n + 1))
    assert cdf(8, 5.19 * years) == pytest.approx(0.05, abs=0.002)
    assert 1 - cdf(7, 1.431 * years) == pytest.approx(0.05, abs=0.002)
    printed("[2.9]{.ltr}", "[1.4]{.ltr}", "[5.2]{.ltr}", "۱۳۰ روز")


def test_counting():
    r = ls.count_readings([("300", 300, "from"), ("100", 100, "over")], ls.SIZES)
    assert not any(r["300"].values())
    assert r["100"] == {"installed": True, "export": False, "two": False}
    assert [ls.service_class(x) for x in (10, 11, 50, 51, 100, 101)] == [1, 2, 3, 4, 4, 5]


def test_network_and_land():
    assert longest(ls.TASKS) == 11.5 == ls.network(ls.TASKS)[0]
    for late, end in (({"S4": 3}, 14.5), ({"S5": 3}, 13), ({"S4": 3, "S5": 3}, 14.5), ({"S7": 3}, 12.5)):
        assert ls.network(ls.TASKS, late)[0] == end
        assert longest({k: (d + late.get(k, 0), p) for k, (d, p) in ls.TASKS.items()}) == end
    assert ls.land({}, 0)["spare"] == 6.5 + 12 - 16.5 == 2
    assert ls.land({"S5": 3}, 0)["spare"] == .5
    assert ls.land({"S4": 3}, 0)["spare"] == ls.land({"S4": 3, "S5": 3}, 0)["spare"] == -1
    assert ls.land({"S5": 3}, 2)["spare"] == 2
    assert ls.land({}, 2)["work"] - ls.land({}, 0)["work"] == 2
    assert ls.land({"S5": 3}, 2)["work"] - ls.land({"S5": 3}, 0)["work"] == .5
    assert ls.land({"S4": 3}, 2)["spare"] == ls.land({"S4": 3}, 0)["spare"]
    assert longest(ls.PHASE) == 10.5
    printed("$11.5+4+1=16.5$", "[14.5]{.ltr}", "$2+0.5+4+2+3=11.5$", "$2+0.5+3+2+3=10.5$")


def test_line():
    for kv, n, amps, drop, mwh in ((63, 2, 482, 2.2, 1655), (132, 1, 460, 1.0, 754), (230, 1, 264, 0.3, 248)):
        s = complex(100, 100 * math.tan(math.acos(.95)))
        i = abs(s) / (math.sqrt(3) * kv) * 1000 / n
        assert i == pytest.approx(amps, abs=0.6)
        z = complex(.847, 2.824) / n
        assert 100 * (z.real * s.real + z.imag * s.imag) / kv ** 2 == pytest.approx(drop, abs=0.05)
        assert ls.line_case(kv, n)["drop"] == pytest.approx(drop, abs=0.05)
        assert mwh == pytest.approx(754 * (i * n / 460.4) ** 2 / n, abs=2)
        printed(f"[{amps}]{{.ltr}}", f"[{mwh}]{{.ltr}}")
    assert 100 * 612 / 964.7 == pytest.approx(63.4, abs=0.1)
    assert 40e6 / (math.sqrt(3) * 63e3 * .95) == pytest.approx(386, abs=0.5)
    assert 80e6 / (math.sqrt(3) * 63e3 * .95) == pytest.approx(772, abs=0.5)
    assert 80e6 / (math.sqrt(3) * 132e3 * .95) == pytest.approx(368, abs=0.5)
    printed("[772 A]{.ltr}", "[368 A]{.ltr}", "965")


def test_certificate():
    assert 5.5 * .8 * .95 == pytest.approx(4.18)
    assert math.ceil(55 / 4.18) == 14 and math.ceil(50 / 4.455) == 12


def test_price():
    out = {l.split(":")[0]: l for l in OUT.splitlines()}
    assert "debt=90935" in out["price 56"] and "irr=6.81" in out["price 56"]
    assert "irr=12.756" in out["price 70"]
    assert "u=63.834" in out["least price for 10 %"] and "u=65.843" in out["least price for the full loan"]
    assert "dscr=0.97645" in out["loan of 70, price 56"]
    printed("[90.9]{.ltr}", "[6.8 %]{.ltr}", "[63.8]{.ltr}", "[65.8]{.ltr}", "[0.98]{.ltr}")


def test_presale_by_search_and_simulation():
    rng = np.random.default_rng(4)
    e = rng.normal(25.2, 1.3, 400_000)
    grid = np.arange(23, 27.5, .05)
    v = [np.mean(s - 1.4 * np.clip(s - e, 0, None) + .8 * np.clip(e - s, 0, None)) for s in grid]
    assert grid[int(np.argmax(v))] == pytest.approx(24.6, abs=0.12)
    best, mean, high = (ls.income(x)[0] * 70 for x in (24.64, 25.2, 27.72))
    assert best - mean == pytest.approx(2, abs=0.3)
    assert best - high == pytest.approx(51, abs=1)
    assert ls.presale(25.2, 1.3, 1.4, .95)[1] == pytest.approx(23.6, abs=0.05)
    assert ls.presale(12, .8, 1.2, .95)[1] == pytest.approx(11.3, abs=0.05)
    printed("24.6", "=11.3$", "[51]{.ltr}")


def test_hot_still_day():
    """Chapter 24's heat balance at the site of this chapter."""
    from companion.ch24.lessons import line_amps
    still = line_amps(50, 0, 845)
    assert still == pytest.approx(253, abs=1)
    assert 100 * still / 964.7 == pytest.approx(26, abs=0.5)
    assert line_amps(50, .36, 845) == pytest.approx(386, abs=4)
    assert 482 / 2 < still < 368 < 386
    printed("[253 A]{.ltr}", "[26 MW]{.ltr}", "[0.36 m/s]{.ltr}", "[241 A]{.ltr}")


def test_twin_conductor():
    s = complex(100, 32.87)
    assert ls.twin_x(.30) == pytest.approx(.29, abs=0.005)
    drop = (s.real * .847 / 2 + s.imag * ls.twin_x(.30) * 7.06) / 63 ** 2
    assert 100 * drop == pytest.approx(2.8, abs=0.05)


def test_register():
    ids = [f["id"] for f in rg.FACTS]
    assert sorted(ids) == [f"IR-{i:02d}" for i in range(1, 69)]
    n = rg.counts()
    still = n[rg.P] + n[rg.T]
    assert still == 26 and len(rg.by_addressee()) == 13
    assert all(f["ask"] for f in rg.FACTS if f["status"] in (rg.P, rg.T))
    assert next(iter(rg.by_addressee())) == rg.SATBA and len(rg.by_addressee()[rg.SATBA]) == 5
    printed("۲۶ سطر بی‌پاسخ", "۱۳ نهاد", *(f"[{i}]{{.ltr}}" for i in ids))


def test_no_removed_phrase_as_a_rule():
    row = next(f for f in rg.FACTS if f["id"] == "IR-43")
    assert row["status"] == rg.C
