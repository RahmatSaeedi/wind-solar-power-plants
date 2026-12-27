"""Numbers printed in chapter 57, computed again by a second route."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch57 import lessons as ls
from companion.ch57 import register as rg

ROOT = Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/57-tajikistan-dossier.qmd", *sorted((ROOT / "chapters/57").glob("_57-*.qmd"))]
FILES.append(ROOT / "companion/ch57/expected/three.md")  # included by the supplementary part
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES)
OUT = (ROOT / "companion/ch57/expected/lessons.txt").read_text(encoding="utf-8")


def printed(*items: str) -> None:
    for x in items:
        assert x in TEXT, f"not printed in the chapter: {x}"


def near(a, b, tol=0.006):
    assert a == pytest.approx(b, rel=tol)


def longest(tasks: dict) -> float:
    def end(t):
        d, pre = tasks[t]
        return d + max((end(p) for p in pre), default=0)
    return max(end(t) for t in tasks)


def line(name: str) -> dict:
    """One line of the kept output as numbers."""
    row = next(x for x in OUT.splitlines() if x.startswith(name + ":"))
    out = {}
    for part in row[len(name) + 2:].split(", "):
        k, v = part.split("=")
        try:
            out[k] = float(v)
        except ValueError:
            out[k] = v
    return out


def test_water():
    near(100 * 3.6e9 / (0.9 * 1000 * 9.81 * 200), 204000)
    near(ls.kept_water(100), 204000)
    near(ls.kept_water(100, head=100), 408000)
    near(ls.kept_water(40, head=150), 109000)
    y = line("year")
    near(y["gwh_summer"], 125)
    assert round(100 * y["summer"]) == 42 and round(100 * y["winter"]) == 49
    near(y["gwh_summer"] * 1000 / 40, 3118)
    printed("204\\,000", "[408,000]{.ltr}", "سه هزار برابر", "109\\,000")


def test_two_readings():
    gwh = line("year")["net"]
    for cut, year, a, b, ia, ib in ((10, 4.2, 1.22, 1.25, 11.5, 12.2), (20, 8.5, 1.17, 1.25, 10.2, 12.2),
                                    (30, 12.7, 1.10, 1.25, 8.9, 12.2), (40, 16.9, 1.03, 1.25, 7.5, 12.2)):
        r = line(f"cut {cut}%")
        near(cut * line("year")["summer"], year, 0.01)
        assert round(r["a_dscr"], 2) == a and round(r["b_dscr"], 2) == b
        assert round(100 * r["a_irr"], 1) == ia and round(100 * r["b_irr"], 1) == ib
        printed(f"| [{cut} %]{{.ltr}} | [{year} %]{{.ltr}} | [{a:.2f}]{{.ltr}} | [{b:.2f}]{{.ltr}} |")
    near(0.2 * line("year")["summer"] * gwh * 70, 1746)
    near(0.02 * gwh * 70, 413)
    near(0.05 * 295 * 70, 1033)
    # exercise: price 70 without, price 67 with compensation
    near(gwh * 0.9155 * 70, 18915, 0.0003)
    near(gwh * 0.98 * 67, 19380, 0.0003)
    edge = 1 - 0.98 * 67 / 70
    near(edge, 0.062)
    near(edge / line("year")["summer"], 0.147)


def test_buyer():
    b = 0.040 * 9.2027
    near(b, 0.368)
    assert round(100 * b / 0.4137) == 89 and round(0.4137 - b, 3) == 0.046
    assert math.log(0.4137 / b) / math.log(1.03) == pytest.approx(4, abs=0.06)
    assert math.log(0.4137 / b) / math.log(1.06) == pytest.approx(2, abs=0.01)
    near(b * 1.06 ** 10 - 0.4137, 0.25, 0.02)
    near(math.log(0.4137 / (0.035 * 9.2027)) / math.log(1.03), 8.5)
    near(math.log(0.4137 / (0.038 * 9.2027)) / math.log(1.04), 4.3)


def test_bid_and_route():
    p = {k: line(f"price with {k} km")["price"] for k in ("3", "7.06", "20.6")}
    assert [round(v, 1) for v in p.values()] == [63.2, 63.8, 66.0]
    near((7.06 - 3) * 450, 1827)
    near((20.6 - 7.06) * 450, 6093)
    near(4.94 * 450 * (p["20.6"] - p["7.06"]) / 6093, 0.8, 0.05)
    d = 2 * math.hypot(9, 5)
    near(d, 20.6)
    near((d - 18) * 450, 1166)
    near(2 * math.hypot(9, 8), 24.1)
    near(2 * math.hypot(9, 3), 19.0)
    near((2 * math.hypot(5, 4) - 10) * 450, 1263)
    near(1166 / 142800, 0.0082)
    with_pay, no_pay = line("reading with pay"), line("reading no pay")
    assert round(with_pay["price"], 1) == 65.2 and round(no_pay["price"], 1) == 70.0
    # same money for the same energy sold: price times energy left is about constant
    near(p["7.06"] / 0.98, 65.2)
    near(p["7.06"] / (1 - 0.0845), 70.0)
    near(no_pay["loan70"], 109489)
    near(8320 - 8500, -180)
    printed("[109,489]{.ltr}", "[65.2]{.ltr}", "[70.0]{.ltr}")
    assert (20.6 - 3) * 450 == pytest.approx(7920)
    for kv, amps, drop, loss in ((110, 552, 4.3, 3170), (220, 276, 1.1, 790)):
        r = line(f"line {kv} 20.6")
        near(100e6 / (math.sqrt(3) * kv * 1e3 * 0.95), amps, 0.01)
        near(r["amps"], amps)
        near(r["drop"], drop, 0.03)
        near(r["year"], loss, 0.01)


def test_network_and_risk():
    t = {"S1": (6, []), "S6": (6, ["S1"]), "S8": (2, ["S6"]), "S9": (2, ["S8"])}
    assert longest(t) == 16 == line("network")["total"]
    r = line("runs")
    assert round(r["p50"], 1) == 20.6 and round(r["p90"], 1) == 23.6 and round(1000 * r["within"]) == 3
    near((0.8 + 1 + 2) / 3, 1.27)
    near(16 * 3.8 / 3, 20.3)
    b = line("branches")
    assert [round(100 * b[k]) for k in ("ecology", "land", "grid", "contract")] == [64, 28, 8, 0]
    assert line("change {'S8': 3}")["total"] == 19 and line("change {'S7': 3}")["total"] == 18
    assert line("report early")["total"] == 15
    after = {"S1": (6, []), "S6": (6, ["S1"]), "S7": (4, ["S6"]), "S11": (2, ["S7"])}
    assert longest(after) == 18 == line("land after the conclusion")["total"]
    # opinion ends month 12 and lives for the building time plus a year; loan 4, contractor 1, building 18
    for total, left in ((16, 3), (18, 1)):
        assert 12 + 18 + 12 - (total + 5 + 18) == left == 12 - (total + 5 - 12)
    a = line("runs, land after")
    assert round(a["p50"], 1) == 22.7 and round(a["p90"], 1) == 26.1
    assert round(100 * line("calendar parallel")["negative"]) == 8
    assert round(100 * line("calendar after")["negative"]) == 67
    near(0.8 ** 3, 0.51)
    near(0.9 ** (1 / 3), 0.965)


def test_land():
    near(20 - (39 - 13) / 12, 17.83)
    near(line("lease 20")["run"], 17.83)
    near(25 - 17.83, 7.17)
    near(20 - (45 - 13) / 12, 17.3)
    near(20 - (28 - 11) / 12, 18.6)
    near(25 - 26 / 12, 22.8)
    assert round(100 * line("owner")["short"], 1) == 10.5
    assert [round(100 * line(f"contract {n}")["irr"], 1) for n in (15, 20, 25)] == [11.8, 12.8, 13.2]
    assert round(line("paid after 90")["dscr"], 2) == 1.04
    x = line("ten per cent on the purchase")
    assert round(100 * x["irr"], 1) == 10.1 and round(x["equity"]) == 14291


def test_quake():
    w = 95 * 9.81
    for zone, a, f in ((7, .1, 233), (8, .2, 466), (9, .4, 932), (10, .6, 1398)):
        near(2.5 * a * w, f)
    near(0.3 * w, 280)
    near(932 / 582, 1.6)
    assert 0.25 < 0.30 < 0.5 and 1.0 < 1.13 < 1.5
    near(0.5 * 40 * 9.81, 196)
    for m, a, f in ((95, 0.2, 815), (40, 0.2, 343), (40, 0.4, 687), (60, 0.2, 515)):
        near(0.35 * 5 * 2.5 * a * m * 9.81, f)
    assert 0.35 * 5 * 2.5 * 0.2 * w > 582
    near(1.6 * 31.4 + 92.3, 143)
    near(0.5 * 60 * 9.81, 294)
    near(60 * 9.81, 589)


def test_quality_week():
    v = np.asarray(ls.week(), float)
    out = np.abs(v) > 5 if np.abs(np.median(v)) < 50 else np.abs(v - 100) > 5
    if out.mean() > 0.5:  # per unit
        out = np.abs(v - 1) > 0.05
    assert v.size == 1008 and out.sum() == 28
    near(1 - 28 / 1008, 0.972)
    assert 28 * 10 == 4 * 60 + 40
    near(948 / 1008, 0.940)
    near(963 / 1008, 0.955)


def test_small_project():
    e, inc = 82, 82 * 60
    assert e * 60 == 4920
    near(.066 * inc, 325)
    assert round((inc - 900) / 3100, 2) == 1.30
    assert round((inc * .934 - 900) / 3100, 2) == 1.19
    assert round((inc * .98 - 900) / 3100, 2) == 1.27
    t = {"S1": (5, []), "S6": (5, ["S1"]), "S5": (4, ["S1"]), "S8": (2, ["S5", "S6"]), "S9": (1, ["S8"]),
         "S7": (6, ["S1"])}
    assert longest(t) == 13
    assert 13 - (5 + 6) == 2 and 13 - (5 + 4 + 2 + 1) == 1
    assert 13 + 5 + 10 == 28 and 10 + 10 + 12 == 32
    near(40e6 / (math.sqrt(3) * 110e3 * .95), 221)


def test_register_and_countries():
    assert len(rg.FACTS) == 92
    n = [sum(f["status"] == s for f in rg.FACTS) for s in (rg.V, rg.P, rg.T, rg.C)]
    assert n == [64, 1, 26, 1]
    for name in ("iran", "afghanistan", "tajikistan"):
        r = line(name)
        cells = " | ".join(f"[{int(r[k])}]{{.ltr}}" for k in ("rows", "n0", "n1", "n2", "n3"))
        printed(cells)
    ids = [f["id"] for f in rg.FACTS]
    assert len(set(ids)) == 92
