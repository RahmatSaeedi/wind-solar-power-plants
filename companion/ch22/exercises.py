"""Chapter 22 (rewrite) - numbers of the project sheet DEV-001, the project
steps and the exercises. Teaching values A-311..A-315 and those named in the text.

Run from the project root:   python -m companion.ch22.exercises
Writes companion/ch22/expected/exercises.txt.
"""
from __future__ import annotations

from math import log, prod, sqrt

import numpy as np

from companion.ch22 import sources as src
from companion.ch22.common import emit
from companion.ch22.examples_h import rollback
from companion.ch22.lessons import CABLE_KM, C, DEVELOPMENT, S, STAGES, end_value, finance, restoration
from plantp import appraisal as ap

OUT: list[str] = []
say = OUT.append
GWH, KU = 1935 / 2.9514, 1412 / 1564.5      # NPV per GWh a year, per k u of cost


def tri(a: float, m: float, b: float) -> tuple[float, float]:
    return (a + m + b) / 3, sqrt((a * a + m * m + b * b - a * m - a * b - m * b) / 18)


def today(npv: float, months: float) -> float:
    return npv / 1.075 ** (months / 12)


def steps() -> None:
    say("-- project steps")
    m, s = tri(15_049 * 0.85, 15_049, 15_049 * 1.30)
    say(f"  substation: mean {m:,.0f}, sd {s:,.0f}, P80 {m + 0.842 * s:,.0f}, contingency {(m + 0.842 * s) / 15_049 * 100 - 100:.1f} %")
    out = 450 * 0.45
    say(f"  55 % local: {out:.1f} outside, influx {out / 3500 * 100:.1f} %")
    say(f"  route of 8.5 km: {8.5 * 450 + 2 * 60:,.0f}; ready month 21, float 1; refusal pays B above {(4_560 - 8.5 * 450 - 120) / 9_162 * 100:.1f} %")


def project() -> None:
    say("-- DEV-001, review at month 17")
    d_cost = 1_800 + 1_203 + 1_700
    fin = max(17 + 6, 21 + 3, 22, 17 + 6)
    close = fin + 6
    left = close + 18 - 17                 # months to the start of operation
    for lab, bat in (("with battery", True), ("without battery", False)):
        base = finance(C, extra=-DEVELOPMENT, battery=bat)["npv"]
        npv = base - 1.5 * GWH - d_cost * KU
        v = today(npv, left)
        g3 = 0.80 * v - 2_500
        now = 0.85 * max(0, g3) - 1_500
        say(f"  {lab}: at operation {base:,.0f} -> {npv:,.0f}; today {v:,.0f}; gate 3 {g3:,.0f}; today's stage {now:,.0f}, with the reservation {now - 400:,.0f}")
        v8 = today(npv - 1_993 * KU, left)
        say(f"    with the P80 cost (+1,993): {0.85 * max(0, 0.80 * v8 - 2_500) - 1_500 - 400:,.0f}")
    say(f"  extra cost {d_cost:,}; change {-1.5 * GWH - d_cost * KU:,.0f}; months to operation {left}")
    say(f"  dates: design 23, permits 24, sale 22, land 23; close {close}")
    say(f"  transformers: order month {close + 12 - 24}; building permit from 24 expires {24 + 24}, left {48 - close}")


def small_case() -> None:
    """The new worked example: two plots for a 30 MW solar plant."""
    say("-- worked example: plots K and L")
    k, l_ = 2_400.0, 2_400 + 4 * 600 - 1.5 * 900
    l2 = l_ - 3 * 600
    say(f"  at operation K {k:,.0f}, L {l_:,.0f}, L without displacement {l2:,.0f}")
    say(f"  today K (30) {today(k, 30):,.0f}, L (48) {today(l_, 48):,.0f}, lead {today(l_, 48) - today(k, 30):,.0f}, L without displacement {today(l2, 48):,.0f}")
    say(f"  10 % of 66 GWh is 6.6 GWh, worth {6.6 * 600:,.0f} at operation, {today(6.6 * 600, 48):,.0f} today")


def compute() -> None:
    say("-- exercises")
    q = {"A": (40, .25), "B": (15, .05), "C": (200, .50)}
    def spend(order):
        t, live = 0.0, 1.0
        for k in order:
            t += live * q[k][0]
            live *= 1 - q[k][1]
        return t
    say("  13 " + ", ".join(f"{k} {c / p:.0f}" for k, (c, p) in q.items()) + f"; ABC {spend('ABC'):.1f}; CBA {spend('CBA'):.1f}; all 255")
    m, s = tri(18_000, 20_000, 28_000)
    say(f"  14 mean {m:,.0f} sd {s:,.0f} P80 {m + .842 * s:,.0f} contingency {(m + .842 * s) / 200 - 100:.1f} %")
    sd = [300, 400, 500, 1200]
    say(f"  15 independent {sqrt(sum(x * x for x in sd)):,.0f}, together {sum(sd):,}")
    c, e = np.array([90., 110, 150]), np.array([200., 260, 240])
    w = np.array([.6, .4])
    mat = np.array([ap.normalise(list(c), False), ap.normalise(list(e), True)]).T
    say(f"  16 {np.round(mat, 3).tolist()} -> {np.round(mat @ w, 3).tolist()}")
    c, e = np.append(c, 300), np.append(e, 200)
    mat = np.array([ap.normalise(list(c), False), ap.normalise(list(e), True)]).T
    say(f"  17 {np.round(mat, 3).tolist()} -> {np.round(mat @ w, 3).tolist()}")
    say(f"  19 weights 0.5 0.3 0.2; halved range {50 / 150:.3f} {60 / 150:.2f} {40 / 150:.3f}")
    say(f"  20 flip {(.9 - .2) / ((.9 - .2) + (1 - .4)):.3f}")
    say(f"  21 {.06 / .3:.2f} {.06 / .1:.2f}")
    say(f"  22 P90/P50 {1 - 1.282 * .07:.3f} -> {300 * (1 - 1.282 * .07):.0f}")
    say(f"  23 {today(8000, 30):,.0f} {today(7000, 10):,.0f}")
    say(f"  24 equal at month {10 + 12 * log(8 / 7) / log(1.075):.1f}")
    say(f"  25 {9 * GWH:,.0f} - {6000 * KU:,.0f} = {9 * GWH - 6000 * KU:,.0f}")
    net = {"A": (3, []), "B": (5, ["A"]), "C": (4, ["A"]), "D": (2, ["B", "C"]), "E": (6, [])}
    tot, crit, fl = ap.critical_path(net)
    say(f"  26 total {tot}, critical {crit}, float { {k: v for k, v in fl.items()} }")
    say(f"  28 {.9 ** 4:.3f}; each {.9 ** .25:.3f}")
    say(f"  29 {ap.risk_cost([(.3, 2000), (.1, 9000), (.5, 600)]):,.0f}; none {.7 * .9 * .5:.3f}; all 11,600")
    say(f"  30 value {.9 * .3 * 1200 - 150:.0f}; break-even {150 / 1080:.3f}")
    say(f"  31 {.7 * 9000 - 2000:,.0f}; {rollback([(1000, .6), (2000, .7)], 9000):,.0f}; break-even {1000 / 4300:.3f}")
    say(f"  32 fair premium {.4 * 1580:.0f}")
    say(f"  33 {150 / 1200 * 100:.1f} %; at most {0.08 * 1200:.0f} outside, local {100 - 96 / 3:.0f} %")
    say(f"  34 sum {2.1 + .9 + .8:.1f}; share left {(3.5 - 3.0) / .8:.3f} -> {12 * .5 / .8:.1f} turbines")
    say(f"  35 closed {20 * .95 + 5 * .2 + 15 * .8:.0f} of 40")
    dem = 18 * 3 * 200 + 150 * .1 * 400 + 1800
    say(f"  36 demand {dem:,.0f}, well {35 * 400:,}, short {dem - 14000:,.0f}, trucks {(dem - 14000) / 25:.0f}")
    say(f"  37 {9 * 450 + 3 * 60:,}; with 2 km cable {7 * 450 + 2 * CABLE_KM + 180:,.0f}")
    say(f"  39 order month {30 + 9 - 26}")
    say(f"  40 {1 + (24 - 18) / 20:.1f} months")
    say(f"  41 z {(1 - .82) / .08:.2f}, P99 {1 - 2.326 * .08:.3f}")
    # 43: P-South with the limit lifted, with and without the battery
    f = src.SITES[S]
    keep = f["energy"]
    f["energy"] = 275.0
    try:
        for lab, bat in (("with battery", True), ("without", False)):
            r = finance(S, battery=bat)
            tree = rollback(STAGES[S], end_value(S, bat))
            say(f"  43 P-South lifted, {lab}: tree {tree:,.0f}, with its 250 study first {.4 * tree - 250:,.0f}")
            say(f"  43 P-South lifted, {lab}: at operation {r['npv']:,.0f}, today {r['today']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}")
    finally:
        f["energy"] = keep
    own = restoration(C)
    de, dc = 310 - 295.14, 160_000 + 1_500 - 156_450 - own
    c0 = 5_158 - own * KU
    n = c0 + de * GWH - dc * KU
    say(f"  46 P-East: Central after its budget {c0:,.0f}; energy {de * GWH:,.0f}, extra cost {dc:,.0f} -> {dc * KU:,.0f}, at operation {n:,.0f}, today {today(n, 44):,.0f}; Central today {today(c0, 32):,.0f}")
    say(f"  46 evidence 0.3: 10 % of 310 GWh is worth {31 * GWH:,.0f} at operation")


def main() -> None:
    OUT.clear()
    steps()
    project()
    small_case()
    compute()
    emit("exercises", OUT)


if __name__ == "__main__":
    main()
