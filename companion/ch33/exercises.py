"""Chapter 33: numbers of the worked examples, the project sheet and the exercises.

Run from the project root:  python -m companion.ch33.exercises
"""
from __future__ import annotations

import math
from pathlib import Path

from scipy import stats

from companion.ch33 import lessons as le
from companion.ch14 import lessons as l14

OUT: list[str] = []
LN, LG, E = math.log, math.log10, math.exp


def put(line: str) -> None:
    OUT.append(line)
    print(line)


def persist(t: float, i: float) -> float:
    return t / i * (1 - E(-i / t))


def road(trucks: float, cars: float = 60) -> float:
    return 10 * LG((760 + cars + 20 * trucks) / 760)


def footprint(modules=.450, battery=0.0, energy=7222.0) -> float:
    made = 74942 - 27000 + 60000 * modules + battery
    return (made * 1.08 + 2652) / energy


def survey_days(ratio: float, lam: float = 3.0, disp: float = 1.0) -> float:
    a, b = stats.norm.ppf(.95), stats.norm.ppf(.80)
    x = (a * math.sqrt(2 * lam) + b * math.sqrt(lam * (1 + ratio))) / (lam * (1 - ratio))
    return disp * x * x


def steps() -> None:
    put(f"S1 trucks 116: {road(116):.1f} dB; limit 3 dB: {(760 * 10 ** .3 - 820) / 20:.1f} trucks; 34 trucks {road(34):.2f};"
        f" 58 each side {road(58):.1f}; days x{116 / 34:.1f}")
    s = persist(4, 7)
    put(f"S2 s = {s:.3f}, chance {.40 * .70 * s:.3f}, estimate {9 / (.40 * .70 * s):.0f}")
    lo, hi = le.poisson_ci(9)
    put(f"S2 interval {lo / (.28 * s):.0f} to {hi / (.28 * s):.0f}")
    put(f"S3 base {footprint():.2f}; modules 350 {footprint(.350):.2f}; + battery {footprint(.350, 4320, 7182):.2f}; base + battery {footprint(.45, 4320, 7182):.2f}")


def sheet() -> None:
    for nm, q, off in (("quiet T05 T06 T10 T11", (5, 6, 10, 11), ()), ("T06 off, quiet T05 T10 T11", (5, 10, 11), (6,)),
                       ("T06 off, quiet T05 T07 T08 T10 T11", (5, 7, 8, 10, 11), (6,)),
                       ("T06 T07 off, quiet T05 T10 T11", (5, 10, 11), (6, 7)),
                       ("T06 T07 off, quiet T05 T08 T10 T11", (5, 8, 10, 11), (6, 7)),
                       ("all quiet", tuple(range(1, 13)), ()), ("T07 off, quiet T05 T06 T08 T10 T11", (5, 6, 8, 10, 11), (7,))):
        lw = le.quiet(*q, off=off)
        v = {h: float(l14.noise(le.XY, p, lw=lw)) for h, p in le.HOUSES.items()}
        put(f"P noise {nm}: " + ", ".join(f"{h} {x:.1f}" for h, x in v.items()))
    one = {f: le.two_wells(540) for f in (1,)}[1]
    a, b = le.theis(4e-4, 1.5e-4, 2e-4, 3000, 540 * 86400.), le.theis(2.5e-4, 6e-5, 1e-4, 3000, 540 * 86400.)
    put(f"P wells at 540 d: W-1 {a:.3f}, W-2 {b:.3f}, both {one:.3f} m")
    put(f"P volumes full: W-1 {.4 * 86.4 * 540:,.0f}, W-2 {.25 * 86.4 * 540:,.0f}, both {.65 * 86.4 * 540:,.0f} m3")
    for f1, f2 in ((1, 0), (.8, 0), (.5, .5), (0, 1), (.43, .43)):
        vol = (.4 * f1 + .25 * f2) * 86.4 * 540
        put(f"P wells x{f1}, x{f2}: {a * f1 + b * f2:.2f} m, {vol:,.0f} m3, bring {87457 - vol:,.0f}; tankers of 20 m3 a day {(87457 - vol) / 20 / 540:.1f}")


def calc() -> None:
    r = math.hypot(1000, 100)
    lv = 106 - 10 * LG(2 * math.pi * r * r) - .002 * r
    put(f"X13 r {r:.0f}: {lv:.1f}; with 30: {le.add(lv, 30):.1f}")
    put(f"X14 2500 m: {math.degrees(math.atan(175 / 2500)):.1f} deg")
    n = 6000 * E(-1500 / 900)
    put(f"X15 N {n:.0f}, C {n * .08 * .02:.2f}; a .97: {n * .08 * .03:.2f}")
    put(f"X16 none at 1.8: {100 * E(-1.8):.0f} %; at least one {100 - 100 * E(-1.8):.0f} %")
    put(f"X17 bats: 2,252/750 = {2252 / 750:.2f} MWh/h; 500 h {500 * 2252 / 750:,.0f} MWh, {500 * 2252 / 750 * .07:.0f} k u")
    put(f"X18 loss {72 * .40 * 45 / 214:.1f} k u; family {72 * .40 * 45 / 214 / 5:.2f}")
    put(f"X19 clinic {22 + 300 * .02:.0f}, {100 * (22 + 6) / 30:.0f} %; medic {22 + 6 / 4:.1f}, {100 * 23.5 / 30:.0f} %")
    put(f"X20 80 trucks {road(80):.1f} dB")
    put(f"X21 supplier {.4 * .7 + .3 + .2:.2f}")
    put(f"X22 44-38: {10 * LG(10 ** 4.4 - 10 ** 3.8):.1f}")
    p = stats.norm.cdf((36 - 1.6449 * math.sqrt(240)) / math.sqrt(204))
    put(f"X23 40 d: threshold {1.6449 * math.sqrt(240):.1f}, spread {math.sqrt(204):.1f}, power {100 * p:.0f} %")
    s = persist(10, 7)
    put(f"X24 s {s:.3f}, p {.6 * .8 * s:.3f}, C {3 / (.48 * s):.1f}; interval {le.poisson_ci(3)[0] / (.48 * s):.1f} to {le.poisson_ci(3)[1] / (.48 * s):.1f}")
    put(f"X25 recharge 1 %: {100 * 34179 / 24000:.0f} %; 5 %: {100 * 34179 / 120000:.0f} %; before the plant 1 %: {100 * 30900 / 24000:.0f} %")
    t = 2 * 365 * 86400
    put(f"X26 cj 0.2 L/s 1500 m 2 y: arg {2.25 * 1.5e-4 * t / (1500 ** 2 * 2e-4):.1f}, {le.cj(2e-4, 1.5e-4, 2e-4, 1500, t):.2f} m; u {1500 ** 2 * 2e-4 / (4 * 1.5e-4 * t):.4f}")
    put(f"X27 salinity 4 %: {LN(2000 / 1450) / LN(1.04):.1f} y; 1700: {LN(1700 / 1450) / LN(1.04):.1f}")
    put(f"X28 reuse 8 x .7 x 365 = {8 * .7 * 365:,.0f}")
    put(f"X29 spill 5000/30 = {5000 / 30:.0f} m3, {5000 / 30 * 1.7:.0f} t")
    add5 = 5995 / 25 * 5 + 2652 / 25 * 5
    put(f"X30 30 y: {83590 + add5:,.0f} t / {30 * 288.89:,.0f} = {(83590 + add5) / (30 * 288.89):.1f}; without extra {83590 / 8666.7:.1f}")
    v = math.sqrt(10130 ** 2 - 8100 ** 2 + 4050 ** 2)
    put(f"X31 modules .15: {v:,.0f} t = {100 * v / 74942:.1f} %")
    put(f"X32 .4: {295140 * .4:,.0f} t; {83590 / 295140 / .4 * 12:.1f} months")
    put(f"X33 content 50 %: cut-off {.5 * 2300 + .5 * 600:.0f}, end of life {2300 - .9 * 1700:.0f}, 50:50 {(1450 + 770) / 2:.0f}")
    put(f"X34 months: 6 - 11 = {6 - 11}")


def challenge() -> None:
    for i in (1, 14, 200):
        put(f"X50 T 25, I {i}: {persist(25, i):.3f}; 1 - I/2T {1 - i / 50:.3f}; T/I {25 / i:.3f}")
    put(f"X51 days 30 %: {survey_days(.7):.1f}; 15 %: {survey_days(.85):.0f}; 50 %: {survey_days(.5):.0f}; 30 %, scatter 3: {survey_days(.7, disp=3):.0f}")
    a = le.theis(4e-4, 1.5e-4, 2e-4, 3000, 540 * 86400.)
    put(f"X52 W-1 alone 0.4 L/s: {a:.3f} m; for 0.5 m: {.4 * .5 / a:.2f} L/s, {.4 * .5 / a * 86.4 * 540:,.0f} m3")
    tot = sum(288.89 * (.5 - .3 * (y - .5) / 25) for y in range(1, 26)) / 1000
    put(f"X53 falling grid: mean factor .35, {288.89 * 25 * .35 / 1000:.2f} Mt; year by year {tot:.2f}")
    bat, sd = 4666 / 7182, .3 * 4666 / 7182
    put(f"X54 battery {bat:.2f}, sd at 30 % {sd:.2f}; plan sd {.135 * 11.57:.2f}; if independent {math.sqrt(2) * .135 * 11.57:.2f}")



def answers() -> None:
    """Numbers used only in the short answers of the self-tests."""
    put(f"T livelihood 30 d {72 * .3 * 30 / 214:.1f}; T clinic 40 % outsiders {22 + 180 * .02:.1f} = {100 * 25.6 / 30:.0f} %")
    put(f"T road 50 trucks {road(50):.1f}; heritage 30 km {100 * E(-1.2):.0f} %; T noise 43-40 {10 * LG(10 ** 4.3 - 10 ** 4):.1f}")
    put(f"T survey 40 d: 120, threshold {1.6449 * math.sqrt(240):.0f}; persist 25, 7 {persist(25, 7):.2f}")
    put(f"T dry year {100 * 34179 / 36000:.0f} %; salinity 5 y {1450 * 1.03 ** 5:.0f}; salt 281 m3 {281 * 8.333 / 1000:.1f} t")
    put(f"T soil factor 2: {E(3.988 + 2 * .266):.0f}; spill 500 L {500 / 30 * 1.7:.0f} t; pond {18000 / 160:.0f}, tanker {45000 / 160:.0f} u/m3")
    put(f"T 30 y {83590 / 30 / 288.89:.1f}; tower spread {math.sqrt(10130 ** 2 - 1786 ** 2 + 893 ** 2):,.0f}; battery -30 % {.65 * .7:.2f}")
    put(f"T avoided .4 {295140 * .4:,.0f}; modules 300: {74942 - 9000:,}; end of life 70 %: {2300 - .7 * 1700:.0f}")


def main() -> None:
    steps(), sheet(), calc(), challenge(), answers()
    path = Path(__file__).parent / "expected" / "exercises.txt"
    path.write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
