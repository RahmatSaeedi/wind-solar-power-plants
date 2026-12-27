"""Chapter 21 (rewrite): answers of the exercises, self-tests and the
project sheet FIN-001. Teaching values; money in k u unless stated.

Run from the project root:   python -m companion.ch21.exercises
"""
from __future__ import annotations

from math import erf, sqrt

import numpy as np

from companion.ch21 import model, sources as src
from companion.ch21.common import EXPECTED
from companion.ch21.lessons import crf
from plantp import finance as fn

OUT: list[str] = []


def say(key: str, text: str) -> None:
    OUT.append(f"{key:5s} {text}")


def af(r: float, n: int) -> float:
    return 1 / crf(r, n)


def main() -> None:
    base = model.run()
    say("S1", f"200 at 10 %, 3 yr: {200 * crf(.1, 3):.2f}; 121/1.21 = {121 / 1.21:.0f}")
    say("S2", f"-100, 60, 60: IRR {fn.irr([-100, 60, 60]) * 100:.2f}; at 13 {60 * af(.13, 2) - 100:+.2f}, at 14 {60 * af(.14, 2) - 100:+.2f}")
    say("S3", f"real 4 %, infl 2.5 %: {(1.04 * 1.025 - 1) * 100:.1f}; ten years flat price, 4 %: {1.04 ** -10 * 100:.0f} %")
    say("S4", f"1,000 for 80/yr quick: {80 * af(.07, 25) - 1000:+.0f}")
    say("S5", f"inverters 1,500 in year 12: {1500 * 1.025 ** 11:,.0f}")
    say("S6", f"fixed volume, 260 GWh: {280 * 66 + (260 - 280) * 40:,}")
    say("S7", f"80 flat, year 11, 2.5 %: {80 / 1.025 ** 10:.1f}")
    say("S8", f"LCOE 100 M, 3 M, 200 GWh, 5 %: {(100 * crf(.05, 25) + 3) / .2:.1f}")
    v = {"truck30": (6991, 2797, 0), "truck4": (8366, 3251, 0), "robot": (8610, 2812, 2600)}
    say("S9", "half tariff: " + ", ".join(f"{k} {a / 2 - b - c:,.0f}" for k, (a, b, c) in v.items()))
    per = 1 + .04 * fn.pv(fn.index(.025, 25), .075)
    say("S9b", f"robot price to tie: enough water {2600 - (5114 - 3198) / per:,.0f}; shortage {2600 - (3739 - 3198) / per:,.0f}")
    say("S10", f"leverage 50 %, 9 %: {(9 - 3) / .5:.0f} %")
    say("S11", f"sculpted 10, 10, 5 at 10 %: {fn.pv([10, 10, 5], .1):.2f}; level 5: {5 * af(.1, 3):.2f}")
    say("S12", f"balance year 13: 45,111 - 9,497 = {45111 - 9497:,}")
    say("S13", f"hard loan after 14 yr at -3 %/yr: {.97 ** -14:.2f}; one receivable day: {base['revenue'][0] / 365:.0f}")
    say("S14", f"equity end year 2: 47,365 + 915 - 4,405 = {47365 + 915 - 4405:,}")
    say("S15", f"wrap: tie at p = {(.06 - .015) / .12:.3f}")
    loss, ld, cap = 1527, 1995, 13298      # the printed month values
    for m in (2, 4, 10, 14):
        say("S16", f"delay {m} mo: loss {m * loss:,.0f}, damages {min(m * ld, cap):,.0f}, left {max(0, m * loss - min(m * ld, cap)):,.0f}, cash to find {m * 783.1:,.0f}")
    say("S17", f"30 days x 56 = {30 * 56:,}; reserve 65.7 k u / 9 u = {65700 / 9:,.0f} MW-h; 12 months, LC of 4: {4 * 1767 + 5757:,} against 11,891")
    say("S18", f"4 % of 295.14 GWh x 70 = {.04 * 295.14 * 70:,.0f}; service a month {11891 / 12:,.0f}; both shields {(5301 + 5757) / (11891 / 12):.1f} months")
    say("S19", f"overrun 10 % of 149,000: left {14900 - 7450 - 4916:,}; tree with 0.5: {.7 * (.5 * (.65 * 8159 - 1000) - 1200) - 800:,.0f}")
    # exercises
    say("E13", f"500 in 6 yr at 8 %: {500 / 1.08 ** 6:.1f}")
    say("E14", f"5/2: {(1.05 * 1.02 - 1) * 100:.2f}; 3/4: {(1.03 * 1.04 - 1) * 100:.2f}")
    a = 1000 * crf(.06, 10)
    say("E15", f"1,000 at 6 %, 10 yr: {a:.1f}, interest 60, principal {a - 60:.1f}, balance {1060 - a:.1f}, interest 2 {(1060 - a) * .06:.1f}")
    say("E16", f"-1000, 150 x 10: 8 % {150 * af(.08, 10) - 1000:+.1f}, 9 % {150 * af(.09, 10) - 1000:+.1f}, IRR {fn.irr([-1000] + [150] * 10) * 100:.2f}")
    say("E17", f"2,000 for 190/yr quick {190 * af(.07, 25) - 2000:+.0f}")
    say("E19", f"IDC 1,000 40/60, 70 %, 6 %: {(200 + 700) * .7 * .06:.1f}")
    for d, n in ((1.25, 10), (1.40, 10), (1.25, 8)):
        say("E20", f"150 a year, {d}, {n} yr: {150 / d * af(.06, n):.1f}")
    wc = base["revenue"][0] * 60 / 365 - 4270 * 30 / 365
    say("E21", f"60 days: {wc:,.0f}; DSCR {(16183 - 175 - wc) / 11514:.2f}")
    say("E22", f"tax {fn.tax_schedule([40, 40], [60, 0], [0, 0], .25)}")
    say("E23", f"WACC 50 %: {.5 * 10 + .5 * 6 * .75:.2f}")
    say("E24", f"real tariff yr 10, 3 % vs 5 %: {70 * (1.03 / 1.05) ** 9:.1f}")
    say("E25", f"fund 8 yr: {4522.0 * .03 / (1.03 ** 8 - 1):.0f}")
    say("E26", f"currency -20 %: factor {.3 + .7 / .8:.3f}, {156450 * (.3 + .7 / .8):,.0f}, extra {156450 * (.7 / .8 - .7):,.0f}")
    say("E27", f"year 10: {64722 * .06:,.0f}, {64722 - 9416:,}, {17024 / 13299:.2f}")
    say("E28", f"P(pay) 3, 1, 2: {.5 * (1 + erf(1 / sqrt(2))):.2f}")
    e29 = 292.2 * .0763 * .5 * 70
    say("E29", f"one of two transformers out, above 57 MW: {e29:,.0f} a failure, {.02 * e29:.1f} a year; PV with a 720 h spare 173")
    say("E31", f"termination yr 5, equity 41,298: {101243 + 41298 / 2:,.0f}")
    say("E33", f"300 shifting + 65 absorbing cycles: {300 * 469 / 336 + 65 * 389 / 292:.0f}")
    o = model.operating_lines(model.DEFAULT)
    cf = (o["revenue"] - o["opex"] - o["repl"])[:15] * .93
    d120 = fn.pv(cf, .06) / 1.20
    r = model.run(debt=d120)
    say("E35", f"P50 at 1.20: {d120:,.0f} (+{(d120 / base['debt'] - 1) * 100:.0f} %), same shape of service: min P50 {r['min_dscr']:.2f}, "
        f"P90 {model.run(debt=d120, energy_scale=src.P90_1Y)['min_dscr']:.2f}")
    say("E36", f"8 % infl, 2 % index: yr 10 {70 * (1.02 / 1.08) ** 9:.1f}, yr 20 {70 * (1.02 / 1.08) ** 19:.1f}")
    say("E39", f"0.02 %/day: {.0002 * 132983 * 30:,.0f} a month = {.0002 * 132983 * 30 / loss * 100:.0f} % of loss")
    op = model.operating_lines(dict(model.DEFAULT, energy_scale=src.P90_1Y))
    cf9 = (op["revenue"] - op["opex"] - op["repl"])[:15] * .93
    say("E41", f"12 yr at 5.5 %, 1.20 on P90: {fn.pv(cf9[:12], .055) / 1.2:,.0f}; on P50 at 1.30 {fn.pv(cf[:12], .055) / 1.3:,.0f}")
    say("E48", f"60 days x 56 = {60 * 56:,}; 90 days {90 * 56:,}; reserve 5,757; year 1 owners' cash 2,323")
    say("E49", f"extension: ({13812 * af(.075, 5):,.0f} - 22,638) / 1.075^25 = {(13812 * af(.075, 5) - 22638) / 1.075 ** 25:,.0f}")
    q = 1.025 / 1.075
    say("E51", f"growing annuity: {(1 - q ** 25) / (.075 - .025):.2f}")
    k = fn.breakeven(lambda k: _cap(k) - fn.pv(cf, .06) / 1.30, .90, .99, 0, 1e-7)
    say("E53", f"P90/P50 where both tests tie: {k:.4f} -> sigma {(1 - k) / 1.2816 * 100:.2f} %")
    say("E56", f"refinancing inside the first cap: 124,378 - 112,078 = {124378 - 112078:,} before fee and reserve")
    project()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


def _cap(k: float) -> float:
    o = model.operating_lines(dict(model.DEFAULT, energy_scale=k))
    return fn.pv((o["revenue"] - o["opex"] - o["repl"])[:15] * .93, .06) / 1.20


def project() -> None:
    """Sheet FIN-001: S0 with 294.0 GWh, level instalments by hand."""
    e = 295.14 - 1.14
    s0 = src.capex_total(False)
    rev = e * .99 * 70
    marg = rev - 4110
    loan = model.run(battery=False)["debt"]
    a = loan * crf(.06, 15)
    say("P1", f"revenue {rev:,.0f}, margin {marg:,.0f}, payback {s0 / marg:.1f} yr")
    say("P2", f"loan {loan:,.0f}, level payment {a:,.0f}, simple cover {marg / a:.2f}; interest yr 1 {loan * .06:,.0f}")
    k = e / 295.14
    r = model.run(battery=False, debt=loan, energy_scale=k)
    r9 = model.run(battery=False, debt=loan, energy_scale=k * src.P90_1Y)
    cf = r["cfads"][:15] / a
    say("P3", f"model, level payments: cover yr 1 {cf[0]:.2f}, min {cf.min():.2f} in yr {int(cf.argmin()) + 1}; P90 min {(r9['cfads'][:15] / a).min():.2f}")
    dep = (s0 + r["idc"] + r["fee"]) / 20
    tax = .25 * max(0, marg - dep - loan * .06)
    wc = rev * 45 / 365 - 4110 * 30 / 365
    say("P3b", f"by hand: depreciation {dep:,.0f}, tax {tax:,.0f}, working capital {wc:,.0f}, cash {marg - tax - wc:,.0f}, cover {(marg - tax - wc) / a:.2f}")
    mean = model.run(battery=False)["energy"].mean() * k
    say("P4", f"LCOE by hand 5 %: ({s0:,.0f} x {crf(.05, 25):.4f} + 4,110) / {mean:.1f} GWh = {(s0 * crf(.05, 25) + 4110) / mean:.1f}; construction x 1.0563: {(s0 * 1.0563 * crf(.05, 25) + 4110) / mean:.1f}")
    say("P5", f"model S0, 294.0 GWh, sculpted: IRR {r['equity_irr'] * 100:.2f}, NPV {r['npv']:,.0f}, min DSCR {r['min_dscr']:.2f}, P90 {r9['min_dscr']:.2f}, project IRR {r['project_irr'] * 100:.2f}")
    say("P6", f"uses {r['uses']:,.0f}, IDC {r['idc']:,.0f}, fee {r['fee']:,.0f}, reserve {r['dsra']:,.0f}, equity {r['equity']:,.0f}, gearing {loan / r['uses'] * 100:.0f} %")


if __name__ == "__main__":
    main()
