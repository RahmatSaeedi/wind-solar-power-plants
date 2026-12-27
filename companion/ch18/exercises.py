"""Chapter 18 (rewrite): numbers of the exercise answers.

    python -m companion.ch18.exercises  ->  expected/exercises.txt
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import poisson

from companion.ch18 import lessons as le
from companion.ch18.common import EXPECTED

OUT: list[str] = []


def say(key, **kw):
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.6g}" for k, v in kw.items()))


def amp(mw, kv=33.0, pf=0.95):
    return 1000 * mw / (math.sqrt(3) * kv * pf)


def string(sections, unit_mw=5.0, ohm=0.160):
    """kW: exact loss at full power, and the bound."""
    n = len(sections)
    exact = sum(3 * ohm * x * amp(unit_mw * (n - k)) ** 2 for k, x in enumerate(sections))
    return exact / 1e3, 3 * ohm * sum(sections) * amp(unit_mw * n) ** 2 / 1e3


def main() -> None:
    p = le.export()
    mean, pv = float(p.mean()), float(le.year()["pv_av"].mean())
    Y = le.YEARLY
    say("int-1 ratings", bus=109.2 / 126, half=55 / le.PF_BUS / 63, line=amp(100, 132) / 612,
        first=amp(20, pf=le.PF_UNIT) / 445.5, three=amp(15, pf=le.PF_UNIT) / 351,
        two=amp(10, pf=le.PF_UNIT) / 276.75, thin=amp(15, pf=le.PF_UNIT) / 276.75,
        thin_nominal=amp(15) / 276.75, line_a=amp(100, 132))
    clean, people = 60 * 10, 15 * .12 * 365
    dry = 60 * 5 + 15 * .12 * 92
    say("int-2 water", clean=clean, people=people, year=clean + people, dry=dry,
        well=clean / .75 + people, brine=clean / .75 - clean)
    lam = .01
    one, two = lam * 720 * mean, 2 * lam * 4380 * float(np.clip(p - le.ONE_OUT, 0, None).mean())
    say("int-3 spare", one=one, two=two, diff=two - one, value=le.value(two - one),
        saved=700 * Y, net=700 * Y + le.value(two - one) - 40,
        fee=700 * Y + le.value(two - one), event=720 * mean, event_value=le.value(720 * mean))
    say("ex11", run=120 / .9, margin=1.25 * 120 / .9, direct=le.dip(200, 200),
        soft=le.dip(130, 200))
    say("ex12", ac=.985 * .975 * .92 * .975, dc=.99 * .92 * .99 * .985)
    say("ex13", value=3500 * 70 / 1e3, cost=2000 * Y, net=245 - 2000 * Y)
    say("ex14", event=1080 * pv / 10, year=10 * .02 * 1080 * pv / 10)
    say("ex15", rate=.006 * 7.06, p=1 - (1 - .006 * 7.06) ** 25)
    say("ex17", can=18 * math.sqrt(5.5 ** 2 - 25))
    e, b = string([2.0, .7, .7])
    say("ex18", exact=e, bound=b, ratio=e / b, eq=2 + .7 * 4 / 9 + .7 / 9)
    say("ex19", r240=410 * .72, r630=660 * .72, i3=amp(15), i4=amp(20), i5=amp(25), i6=amp(30))
    say("ex21", q132=2 * math.pi * 50 * 12 * .22e-6 * 132e3 ** 2 / 1e6,
        q66=2 * math.pi * 50 * 12 * .22e-6 * 66e3 ** 2 / 1e6)
    say("ex22", mwh=.002 * 7.06 * 96 * mean, hours=.006 / .002 * 12,
        with_tower=40.96 / (.002 * 7.06 * mean))
    m = 20 * .3 * 6 / 52
    say("ex23", m=m, s0=poisson.cdf(0, m), s1=poisson.cdf(1, m), s2=poisson.cdf(2, m))
    say("ex25", gb=500 * 10 * 16 * 86400 / 1e9, tb=500 * 10 * 16 * 86400 * 365 / 1e12)
    say("ex26", year=1275 + 109.2, dry=426 + 109.2)
    late = 900 / 1.07 ** 4
    say("ex27", today=late, p=250 / late, plain=250 / 900)
    f1 = .06 * 1.06 ** 20 / (1.06 ** 20 - 1) + .02
    say("ex29", old=f1, new=Y, restated=45 * Y / f1)
    say("ex34", x=370, y=350, w=1.6 / 3.6)
    say("ex40", dc=145.55, single=700 * Y + le.value(two - one) - 40,
        both=145.55 + 700 * Y + le.value(two - one) - 40)
    m = 40 * .125 * 4 / 52
    say("self spares", m=m, one=poisson.cdf(1, m))
    say("self island", dip=le.dip(77.4, 125))
    say("self reactive", can=20 * math.sqrt(5.5 ** 2 - 25))
    say("self limit year10", p=400 / (1670 / 1.07 ** 10))
    say("self matrix", total=265 + 50, w=1.8 / 2.8)
    say("self availability", total=807.8 - 445.3 + 148.4, share=445.3 / 807.8)
    say("self collector price", net=114.22 * 140 / 1e3 - 49.39)
    say("self two units", ratio=(1 + .25) / 2)
    say("self ring", radial=81.9 * 6)
    say("self bus", mva=75 / le.PF_BUS)
    say("self tank two", m3=326 * 2)
    say("self clean", less=14 * 109.2 * .4)
    say("self brine", m3=1529 / .8 - 1529)
    say("self data", tb=6.238 * 10)
    say("self staged", p=904 / (3177 - 720))
    say("ex20", half=65 / le.PF_BUS, limit=le.ONE_BUS)
    # exercise 34, second part: the other side writes its own scores
    say("ex34b", leila=4 * 25 + 4 * 20 + 3 * 15 + 4 * 10 + 4 * 10 + 5 * 10 + 4 * 10,
        compact=5 * 25 + 2 * 20 + 3 * 15 + 3 * 10 + 4 * 10 + 5 * 10 + 4 * 10)
    say("project", fire=1600 + 1200, line=144.2)
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
