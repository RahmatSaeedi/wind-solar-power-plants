"""Chapter 16 (rewrite 2026-12): worked examples 1-3, project sheet GEN-016 and the exercises.

Run from the project root:  python -m companion.ch16.exercises
Writes companion/ch16/expected/exercises.txt.
"""
from __future__ import annotations

import math
from pathlib import Path

from companion.ch16 import lessons as ls
from companion.ch16.lessons import P50, Z90, Z99, cash, loan, phi, rss

OUT = Path(__file__).parent / "expected" / "exercises.txt"
Z75 = 0.6745
_lines: list[str] = []


def put(line: str = "") -> None:
    _lines.append(line)
    print(line)


def worked() -> None:
    put("[worked]")
    # 1: a solar plant alone
    e = 100.0
    lt = rss(.9 * 2.0, .9 * 1.5, 1.5, 1.0, .8)
    y = 1.05 * 2.6
    one, ten = rss(lt, y), rss(lt, y / math.sqrt(10))
    put(f"int-1: long term {lt:.2f} %, year {y:.2f} %; one year {one:.2f}, ten {ten:.2f};"
        f" P90 {e * (1 - Z90 * one / 100):.1f} and {e * (1 - Z90 * ten / 100):.1f}")
    # 2: a small hybrid plant
    w, pv = 120.0, 50.0
    lw, lp = .06 * w, .032 * pv
    yw, yp = .05 * w, .028 * pv
    l_ = rss(lw, lp)
    y = math.sqrt(yw ** 2 + yp ** 2 + 2 * .1 * yw * yp)
    s = rss(l_, y)
    put(f"int-2: long term {lw:.2f} {lp:.2f} -> {l_:.2f}; years {yw:.2f} {yp:.2f} -> {y:.2f};"
        f" one year {s:.2f}; P90 {170 - Z90 * s:.1f}")
    a, b = w - Z90 * rss(lw, yw), pv - Z90 * rss(lp, yp)
    put(f"  apart {a:.1f} + {b:.1f} = {a + b:.1f}")
    # 3: debt of another plant
    p50, s = 210.0, 13.0
    f = 9.7122
    for n, x, c in (("P50", p50, 1.35), ("P90", p50 - Z90 * s, 1.25), ("P99", p50 - Z99 * s, 1.0)):
        put(f"int-3 {n}: {x:.1f} GWh, cash {x * 65 - 3000:,.0f}, service {(x * 65 - 3000) / c:,.0f},"
            f" debt {(x * 65 - 3000) / c * f:,.0f}")


def step_boxes() -> None:
    put("[steps]")
    u = 1.5 / math.sqrt(3)
    put(f"module power: {u:.2f} %, energy {.83 * u:.2f} %")
    b = ls.base()
    x = .012 * b["w"]
    s = math.sqrt((ls.sig() / b["ratio"]) ** 2 - (.02 * b["w"]) ** 2 + x ** 2) * b["ratio"]
    put(f"power-curve test: part {x:.2f} GWh, sigma {s:.2f}, P90 {ls.p90(s):.2f} ({ls.p90(s) - ls.p90(ls.sig()):+.2f})")


def plan(row: float, year: float, mast: float = 1.35, curve: float = 2.0) -> tuple:
    """Corrected P50 and the sigmas of one and ten years, GWh at the POC."""
    b, r = ls.base(), ls.base()["ratio"]
    lw = rss(2.57, row, 1.82 * mast, 1.0, .3, curve, 1.0, .5)
    lt = rss(lw / 100 * b["w"], 3.09 / 100 * b["pv"], .42 / 100 * b["mv"])
    yw, yp = year / 100 * b["w"], .028 * b["pv"]
    y = math.sqrt(yw ** 2 + yp ** 2 + 2 * .12 * yw * yp)
    return lw, lt, yw, yp, y, rss(lt, y) * r, rss(lt, y / math.sqrt(10)) * r


def sheet() -> None:
    put("[sheet]")
    p50 = P50 - 1.14 - .35
    lw, lt, yw, yp, y, one, ten = plan(3.91, 6.2, .8, 1.2)
    put(f"wind long term {lw:.2f} % = {lw / 100 * ls.base()['w']:.2f}; plant {lt:.2f}; years {yw:.2f} {yp:.2f} -> {y:.2f}")
    put(f"P50 {p50:.2f}; one year {one:.2f} ({100 * one / p50:.1f} %), ten {ten:.2f};"
        f" P90 {p50 - Z90 * one:.1f}, P99 {p50 - Z99 * one:.1f}, ten-year P90 {p50 - Z90 * ten:.1f}")
    for n, x, c in (("P50", p50, 1.30), ("P90", p50 - Z90 * one, 1.25)):
        put(f"  {n}: cash {cash(x):,.0f}, service {cash(x) / c:,.0f}, debt {cash(x) / c * 9.7122:,.0f}")
    put(f"  share of the years {100 * (y / rss(lt, y)) ** 2:.0f} %")
    for name, a in (("without the two measurements", (3.91, 6.2)), ("yearly spread 2.6 %, measured", (3.79, 4.51, .8, 1.2)),
                    ("yearly spread 2.6 %, not measured", (3.79, 4.51))):
        s1 = plan(*a)[5]
        x = p50 - Z90 * s1
        put(f"  {name}: sigma {s1:.2f}, P90 {x:.1f}, debt {cash(x) / 1.25 * 9.7122:,.0f}"
            f" (at 1.20: {cash(x) / 1.20 * 9.7122:,.0f})")
    x = p50 - Z90 * one
    put(f"  measured, 3.5 %, at 1.20: {cash(x) / 1.20 * 9.7122:,.0f}")


def exercises() -> None:
    put("[exercises]")
    put(f"2: S {3.1 / 2:.2f}; {1.55 * 1.5:.2f} % = {.01 * 1.55 * 1.5 * 140:.2f} GWh")
    x = [1.7 * 1.4, 1.7 * 1.8, 1.7 * .9, 1.5, 2.5]
    put("3: " + " ".join(f"{v:.2f}" for v in x) + f" -> {rss(*x):.2f} % = {rss(*x) * .9:.2f} GWh")
    for n in (20, 10):
        put(f"4: reference {n} years: {rss(10 * math.sqrt(1 - .85 ** 2) / math.sqrt(18), 3.5 / math.sqrt(n)):.2f} %")
    put(f"5: {3 / math.sqrt(3):.2f} %; module of the text 0.83 x = {.83 * 3 / math.sqrt(3):.2f} %")
    put(f"6: year 20 {20 * .0015 * 80:.2f} GWh; equal to 2.0 GWh in year {2.0 / (.0015 * 80):.1f}")
    s = rss(9, 5, 4, 2)
    put(f"7: {s:.2f}; shares {81 / s ** 2:.3f} {4 / s ** 2:.3f}; without the 2: {rss(9, 5, 4):.2f}")
    put(f"8: half of 9: {rss(4.5, 5, 4, 2):.2f}; half of 4: {rss(9, 5, 2, 2):.2f}")
    for r in (0, .3, 1):
        put(f"9: r {r}: {math.sqrt(64 + 36 + 2 * r * 48):.2f}")
    put(f"10: apart {80 - Z90 * 4:.1f} {60 - Z90 * 3:.1f} sum {140 - Z90 * 7:.1f}; together {140 - Z90 * 5:.1f}")
    put(f"11: noise {1.71 * 20 / math.sqrt(5000):.2f}; for 0.2 GWh {(1.71 * 20 / .2) ** 2:,.0f}")
    put(f"12: {.97 ** 20:.3f}; one failure {100 * 45 / (20 * 365):.2f} %; mean {20 * .03 * 100 * 45 / 7300:.2f} %")
    for n in (1, 6, 60):
        put(f"14: {n} turbines {rss(1.5, 4 / math.sqrt(n)):.2f} %")
    p, s = 180.0, 12.6
    put(f"15: P75 {p - Z75 * s:.1f} P90 {p - Z90 * s:.1f} P99 {p - Z99 * s:.1f}; above 170: {100 * phi(10 / s):.0f} %")
    for n in (1, 5, 20):
        put(f"16: {n}: {rss(8, 10 / math.sqrt(n)):.2f}")
    ne = 15 * .7 / 1.3
    put(f"17: {ne:.1f} years; {rss(8, 10 / math.sqrt(15)):.2f} -> {rss(8, 10 / math.sqrt(ne)):.2f}")
    s1 = rss(8, 10)
    q = phi((-Z90 * s1 + 8) / 10)
    put(f"18: independent, none in 20: {.9 ** 20:.3f}; limit {200 - Z90 * s1:.1f}; mean 192: {100 * q:.1f} %, {20 * q:.1f} years")
    w = 36 / (81 + 36)
    put(f"20: weight {w:.2f}; {w * 150 + (1 - w) * 160:.1f} +/- {1 / math.sqrt(1 / 81 + 1 / 36):.2f}; gap {10 / rss(9, 6):.2f} sigma")
    put(f"21: sigma {21 / Z90:.1f} = {21 / Z90 / 2.1:.1f} %; P99 {210 - Z99 * 21 / Z90:.1f}")
    a, b = 1 / 144, 2 / 100
    m, sl = (240 * a + 230 * b) / (a + b), (a + b) ** -.5
    put(f"23: {m:.1f} +/- {sl:.1f}; P90 one year {m - Z90 * rss(sl, 10):.1f}, before {240 - Z90 * rss(12, 10):.1f}")
    put(f"24: healthy fails {100 * phi(-5 / 4):.1f} %; 8 % short caught {100 * phi(3 / 4):.0f} %")
    for n, x, c in (("P50", 180, 1.3), ("P90", 180 - Z90 * 12.6, 1.2)):
        put(f"26: {n} {x:.1f}: cash {x * 70 - 2500:,.0f}, debt {(x * 70 - 2500) / c * 9.7122:,.0f}")
    e = ((180 * 70 - 2500) * 1.2 / 1.3 + 2500) / 70
    put(f"27: P90 needed {e:.2f}; sigma {(180 - e) / Z90:.2f} = {(180 - e) / Z90 / 1.8:.2f} %")
    put(f"28: mean shortfall {.04734 * 10:.2f} GWh = {.04734 * 10 * 90:.0f} k u; P99 {(Z99 - Z90) * 10:.1f} GWh = {(Z99 - Z90) * 900:.0f} k u")
    put(f"29: price for cover 1 {(12776 + 4000) / 295.14:.1f} ({100 * ((12776 + 4000) / 295.14 / 70 - 1):.0f} %)")
    for n, x, s in (("A", 200, 20), ("B", 190, 9)):
        d = [(x * 70 - 2500) / 1.3, ((x - Z90 * s) * 70 - 2500) / 1.2]
        put(f"30: {n} P90 {x - Z90 * s:.1f}; debt P50 {d[0] * 9.7122:,.0f}, P90 {d[1] * 9.7122:,.0f}")
    lt, y = 4.0, 3.2
    put(f"31: one plant {rss(lt, y):.2f} %; two, all independent {rss(lt, y) / math.sqrt(2):.2f};"
        f" shared long term {rss(lt, y / math.sqrt(2)):.2f}")


def raw_claims() -> None:
    """Exercise: a small budget from a certificate, a tolerance and two sentences."""
    put("[raw_claims]")
    a, b = 1.7 * 1.2 / 2, 4 / math.sqrt(3)
    lt = rss(a, b, 1.5)
    put(f"certificate {a:.2f} %, tolerance {b:.2f} %, wake 1.5 %: long term {lt:.2f} %, one year {rss(lt, 5):.2f} %,"
        f" P90 {100 * (1 - Z90 * rss(lt, 5) / 100):.1f} GWh; claimed 0.6 and 4 taken as they stand")
    lt2 = rss(lt, 1.7 * 2.0)
    put(f"  with a long-term correction of 2.0 % speed: {lt2:.2f} %, one year {rss(lt2, 5):.2f} %,"
        f" P90 {100 * (1 - Z90 * rss(lt2, 5) / 100):.1f}")


def tests_of_text() -> None:
    """Answers of the self-tests that need a number."""
    put("[self_tests]")
    put(f"sens 3: {.83 * 1.5 / 100 * 108.36:.2f} GWh; wind 2: {math.sqrt(33.37 - 4 + 9):.2f} %")
    q = .026 ** 2 / 20 * 1e4
    put(f"mcp 2: {rss(10 * math.sqrt(1 - .81) / 6, math.sqrt(q)):.2f} %, period share {100 * q / (19 / 36 + q):.0f} %")
    for m in (12, 24):
        put(f"mcp 3, {m} months: r 0.95 and 4 years {rss(math.sqrt(9.75 / m), 2.6 / 2):.2f};"
            f" r 0.8 and 20 years {rss(math.sqrt(36 / m), math.sqrt(q)):.2f}")
    put(f"pv 2: {.5 / math.sqrt(3):.2f} %")
    put(f"rate 2: year {2 / (.002 * 108.9):.1f}; rate 3: {25 * .001 * 108.9:.2f} GWh")
    put(f"rss 2: {100 * (1 - 1 / rss(1, 1 / 3)):.1f} %; 3: {rss(10, 10):.1f}")
    put(f"mc 2: {(1.71 * 14.81 / .1) ** 2:,.0f}")
    put(f"bell 2: {100 * .96 ** 50:.0f} %; 3: {100 - .98 * 5 * math.sqrt(3):.1f}")
    put(f"p 2: {295.14 + Z90 * 14.81:.1f}; 3: {10 / Z90:.1f} %")
    put(f"horizon 2: {rss(11.47, 9.36 / math.sqrt(3)):.1f}; 3: {rss(3, 8):.1f} -> {rss(3, 8 / math.sqrt(10)):.1f}")
    put(f"years 2: {100 * .9 ** 15:.1f} %")
    put(f"digits 2: P90 {-.1 * Z90 * 14.81:.1f}, P99 {-.1 * Z99 * 14.81:.1f}")
    put(f"two 2: 206 +/- {10 / math.sqrt(2):.1f}; months 1: {31.1 * 70 - 333:.0f}")
    put(f"budget 2: {100 * 11.2 / 228.9:.1f} %; 3: {rss(15.13, 3):.1f}")
    v, w = 1 / 11.47 ** 2, 1 / 9.36 ** 2
    put(f"update 2: {(295.1 * v + 288 * w) / (v + w):.1f}")
    put(f"bank 2: {14248 / 1.15 * 9.7122:,.0f}")
    b = [(( P50 - Z90 * s) * 70 - 4000) / 1.3 * 9.7122 for s in (14.81, 14.09)]
    put(f"value 2: {b[1] - b[0]:,.0f}")
    d = [loan(s)[0] for s in (.06 * P50, math.sqrt((.06 * P50) ** 2 - 14.81 ** 2 + 13.56 ** 2))]
    put(f"value 3: {d[0]:,.0f} -> {d[1]:,.0f} = {d[1] - d[0]:+,.0f}")
    put(f"guarantee 2: {100 * (1 - (12776 * 1.2 + 4000) / P50 / 70):.1f} %")
    put(f"pair 2: {5.02 / 2:.1f} %")


def main() -> None:
    for f in (worked, step_boxes, sheet, exercises, raw_claims, tests_of_text):
        f()
    OUT.write_text("\n".join(_lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
