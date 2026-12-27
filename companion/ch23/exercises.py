"""Chapter 23 (rewrite): answers of the exercises and step examples.

    python -m companion.ch23.exercises
"""
from __future__ import annotations

import math

from companion.ch23 import lessons as le
from companion.ch23.common import EXPECTED
from plantp import auxpower as ax

OUT: list[str] = []


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def dip(s: float, gen: float, x: float = 0.2) -> float:
    return 100 * ax.start_dip(s, gen, x)


def main() -> None:
    # step examples
    say("night", a=8 * 4, b=4 * 4, mva=48 / le.PF_BUS, load=100 * 48 / le.PF_BUS / 63,
        noon=90 - 57)
    say("small plant", need=1.25 * 55, kw=80 * .8, direct=dip(88, 80),
        soft=dip(88 * 4 / 6.2, 80), litre=50 * 24 * .27)
    x = 100 / 1500 + le.X_LINE + .10 * 100 / 63
    say("fault 1500, 10 %", x=x, mva=100 / x, ka=100 / x / (le.S3 * 33))
    # exercises
    say("e8", i33=le.amp(6.2, 33), i069=le.amp(6.2, .69), ratio=(33 / .69) ** 2)
    x = 100 / 1200 + 12 * .4 / 174.24 + .125 * 100 / 80
    say("e9", line=12 * .4 / 174.24, t=.125 * 100 / 80, x=x, mva=100 / x,
        ka=100 / x / (le.S3 * 33))
    say("e10", p=80 * .93, i=le.amp(80, 33))
    say("e11", i3=le.amp(3 * 6 / .95, 33), i2=le.amp(2 * 6 / .95, 33))
    say("e12", j=math.ceil(2.3 / .5) - 1, j1000=math.ceil(2.3) - 1)
    r = math.sqrt(3) * .1732
    say("e13", rise=100 * (.0997 * 1.2 * 15) / 33 ** 2 + 0 * r)
    s = math.hypot(150, 80)
    say("e14", kva=s, need=1.25 * s, cf=150 / 240, df=240 / 150)
    i = 45000 / (le.S3 * 400 * .85)
    say("e15", i=i, need=1.25 * i)
    for m, st in (("direct", 180), ("soft", 180 * 4 / 6.2)):
        say(f"e16 {m}", d200=dip(st, 200), smallest=.2 * st * .85 / .15)
    say("e16 market", soft160=dip(180 * 4 / 6.2, 160), direct250=dip(180, 250))
    say("e17", litre=80 * 72 * .27, tank=1.2 * 80 * 72 * .27)
    raw = (200 + 30 * 478 + 80) / 60
    say("e18", raw=raw, sized=raw * 1.11 * 1.25 * 1.1)
    say("e19", low=108 * 1.75, high=108 * 2.33, pl=100 * 108 * 1.75 / 220,
        ph=100 * 108 * 2.33 / 220)
    a, b, c = 60, 40, 20
    say("e20", n=math.sqrt(a * a + b * b + c * c - a * b - b * c - c * a))
    say("e21", r=20000 / le.S3 / 300, mj=300 ** 2 * 20000 / le.S3 / 300 * 5 / 1e6)
    say("e22", u=math.sqrt(.5 ** 2 + .2 ** 2 + .2 ** 2),
        mwh=math.sqrt(.33) / 100 * 295140)
    loss = {p: (p / 132) ** 2 * .847 for p in (30, 100, 130)}
    say("e26", ours=loss[130] / 1.3, last=loss[130] - loss[100], both=loss[130],
        own=loss[100], other=loss[30], shared=loss[130] - loss[100] - loss[30])
    say("e23", hidden=100 * .5 * 8 / 52 / 2, weeks=52 * 2 * .01 / .5)
    say("e24", peak=2.5 * 12.5363)
    say("e27", u=le.amp(.4, .4), k=ax.sc_current_ka(400, .4, .06, 1e9))
    # lighting and drainage from area and rain (first draft, m_lighting)
    say("e25", yard=5000 * 2 / 1000, rooms=400 * 10 / 1000, kw=14,
        flow=600 * 30 / 3600, pump=600 * 30 / 3600 / 1000 * 9810 * 10 / .5 / 1000)
    # unseen drawing: one 40 MVA transformer, ring with an open point
    a = le.amp(4 * 6 / .95, 33)
    say("e36", all4=a, two=a / 2, load=100 * 24 / .95 / 40)
    # answers of the self-tests
    say("self", i132=le.amp(5, 132), v132=132 / le.S3,
        i3_pf1=le.amp(15, 33), t10=100 / (.1 + le.X_LINE + 10 / 63),
        double=(.1 + le.X_LINE + le.X_T + .0604 + le.X_UNIT)
        / (.05 + le.X_LINE + le.X_T + .0604 + le.X_UNIT),
        night_all=217 + 40, day_no_pump=217 - 40, ac400_4=le.amp(.4, .4) / .04 / 1000,
        fuel100=100 * 24 * .27, raw60=(150 + 60 * 238 + 100) / 60,
        life35=10 * .5 ** 1.5, ner200=33000 / le.S3 / 200,
        inf=100 / (le.X_T / 2) / (le.S3 * 33), ct05=math.sqrt(.25 + .08),
        q500=100 * .2 * .329, gen100=.8 * 100)


if __name__ == "__main__":
    main()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8",
                                            newline="\n")
    print("\n".join(OUT))
