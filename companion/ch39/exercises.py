"""Chapter 39 - numbers of the project sheet PRC-001 and of the exercises.

PRC-001: three fictional offers for the 110 V station battery of change
C-018 (chapter 38: 277 Ah needed, 300 Ah ordered, ten-hour rate).
All prices, lives and durations are teaching assumptions (A-425, A-427).

Run from the project root:   python -m companion.ch39.exercises
Writes companion/ch39/expected/exercises.txt.
"""
from __future__ import annotations

import math

from companion.ch39 import lessons as ls
from companion.ch39.common import emit

LINES: list[str] = []


def say(title: str, **values) -> None:
    LINES.append(f"{title}: " + ", ".join(
        f"{k} {v:,.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in values.items()))


# [start: battery]
BATTERY = {       # k u; design life in years; quoted weeks; foreign share
    "B1": dict(price=21.0, add=0.0, life=12, week=10, fx=0.0),
    "B2": dict(price=22.0, add=2.0, life=15, week=11, fx=0.30),
    "B3": dict(price=17.0, add=0.0, life=8, week=16, fx=0.0),
}
WEEK_COST, WEEK_NEED = 0.6, 12     # a rented battery, k u a week


def battery_price(o: dict, life: int | None = None) -> dict[str, float]:
    """Price today with the renewals of 25 years, lateness and currency."""
    first = o["price"] + o["add"]
    life = life or o["life"]
    renew = sum(first * (1 + ls.RATE) ** -t for t in range(life, 25, life))
    late = max(0, o["week"] - WEEK_NEED) * WEEK_COST
    cur = first * o["fx"] * .08
    return dict(first=first, renew=renew, late=late, currency=cur, total=first + renew + late + cur)
# [end: battery]


def tie_rule(life: int) -> str:
    """Winner of B1 and B2 by the rule of the sheet: 2 % band, then delivery."""
    p1 = battery_price(BATTERY["B1"])["total"]
    p2 = battery_price(BATTERY["B2"], life)["total"]
    if abs(p1 - p2) / min(p1, p2) < .02:
        return "B1 (tie, delivery)" if BATTERY["B1"]["week"] < BATTERY["B2"]["week"] else "B2 (tie, delivery)"
    return "B1" if p1 < p2 else "B2"


def project() -> None:
    for k, o in BATTERY.items():
        say(f"PRC-001 {k}", **battery_price(o))
        say(f"  on time {k}", p=ls.phi(math.log(WEEK_NEED / o["week"]) / ls.SIGMA))
    b1, b2 = battery_price(BATTERY["B1"])["total"], battery_price(BATTERY["B2"])["total"]
    say("PRC-001 gap", k_u=b1 - b2, share=(b1 - b2) / b2)
    for life in (12, 13, 14, 15):
        say(f"PRC-001 B2 with life {life}", total=battery_price(BATTERY["B2"], life)["total"])
    say("PRC-001 rule", **{f"life{n}": tie_rule(n) for n in (12, 13, 14, 15)})
    say("PRC-001 damages", a_week=.005 * 24, share=.005 * 24 / WEEK_COST, cap=2.4)
    say("PRC-001 B1 factor", f12=1.075 ** -12, f24=1.075 ** -24, f15=1.075 ** -15, f8=1.075 ** -8, f16=1.075 ** -16)
    say("PRC-001 yearly", B1=b1 / ls.ANN, B2=b2 / ls.ANN)


def worked() -> None:
    d = dict(price=1120.0, dev=10.0, p0=3.6, pk=44.0, week=35, fx=.40)
    say("offer U-E", **ls.evaluated(d))
    p = ls.p_on_time(20, 24)
    say("lead 20 for 24", p=p, p90=20 * math.exp(.15 * 1.2816))


def exercises() -> None:
    a, b = ls.OFFERS["U-A"], ls.OFFERS["U-B"]
    say("x13", n4=4 * 3 // 2, n8=8 * 7 // 2)
    c = .98 * .97 * .95 * .99
    say("x14 chain", p=c, weakest=c / .95 * .99, best=c / .99 * 1.0)
    own = (.15 - .05) / .95
    say("x15 two suppliers", independent=.15 ** 2, own=own, shared=.05 + .95 * own ** 2)
    say("x17 queue", before=2 * .8 / .2, after=2 * .92 / .08)
    fixed = a["price"] + a["dev"] + 812 * .08 - b["price"] - b["dev"] - 202 * .08
    saved = 10 * ((b["p0"] - a["p0"]) * ls.A + (b["pk"] - a["pk"]) * ls.B)
    say("x19 A against B", fixed=fixed, saved=saved, price=70 * fixed / saved)
    say("x20 the main transformers' factor", B=ls.B_MAIN, gap=ls.gap(b=ls.B_MAIN), own=ls.gap(),
        flip=ls.bisect(lambda p: ls.gap(p, b=ls.B_MAIN), 20, 150))
    for w in (12, 30):
        say(f"x21 {w} weeks", damages=min(w * 10.0, 200.0), loss=w * 90.0)
    say("x17 U-B on time", **{k: float(v) for k, v in ls.evaluated(dict(b, week=34)).items()})
    say("x22 exposure", w0=.2 * 800, w10=(.5 - .25) * 800, w24=(.8 - .9) * 800)
    say("x23 witness", p=1 - math.comb(9, 4) / math.comb(12, 4))
    say("x24 claim", prolong=4 * 9.5, hours=3000 / .75 - 3000, disrupt=(3000 / .75 - 3000) * .045)
    tot = 53.76
    say("x26 target 99.2", hours=.008 * 8760, transformer=.008 * 8760 * 3.36 / tot, days=.008 * 8760 * 3.36 / tot / .01 / 24)
    say("x27 service", late=8 * 72 / 24 * ls.BLOCK_DAY, fast=8 * 24 / 24 * ls.BLOCK_DAY)
    for lam in (.002, .005, .02):
        n = 10 * lam
        prem = 1.3 * n * 150 * ls.BLOCK_DAY
        say(f"x28 rate {lam}", nothing=n * 210 * ls.BLOCK_DAY * ls.ANN,
            policy=(n * 60 * ls.BLOCK_DAY + prem) * ls.ANN, spare=136 + n * 14 * ls.BLOCK_DAY * ls.ANN)
    mu = 40 * .03 * 15
    k = next(k for k in range(99) if ls.poisson_le(k, mu) >= .95)
    say("x29 last buy", mean=mu, k=k, reached=ls.poisson_le(k, mu), before=ls.poisson_le(k - 1, mu))
    say("x31 audits", n=math.ceil(math.log(.05) / math.log(.85)), raw=math.log(.05) / math.log(.85))
    say("x32 none of 40", upper=1 - .1 ** (1 / 40))
    say("x33 footprint", u=math.hypot(30 * .10, 24 * .30), gap=6.0)
    say("x34 modules", low=549.6 - 1.677 * 2.0 / math.sqrt(50), low2=550.9 - 1.677 * 2.0 / math.sqrt(50))
    s = 800 * .60
    say("x35 currency", foreign=s, allowance=.08 * s, p90=.12 * 1.2816 * s, enough=ls.phi(.08 / .12))
    say("x36", B_total=ls.evaluated(b, late_week=5.05)["total"])
    for d in (0, 6):
        say(f"x37 delay {d}", performance=60 - (50 + d), defects=160 - (50 + d + 104))
    g, f, p = 60, 200, 80
    say("x41 guarantees", epc=1 - f / (8760 - g), om=1 - (f + p) / (8760 - g), ppa=1 - (g + f + p) / 8760)
    say("x25 warranty A over B", k_u=6 * (ls.pr.annuity(.075, 5) - ls.pr.annuity(.075, 2)))


def main() -> None:
    LINES.clear()
    project(), worked(), exercises()
    emit("exercises", LINES)


if __name__ == "__main__":
    main()
