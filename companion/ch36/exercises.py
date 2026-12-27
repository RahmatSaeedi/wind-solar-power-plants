"""Chapter 36 (rewrite): answers of the exercises, the three step-by-step
examples and the project sheet CY-001.

    python -m companion.ch36.exercises

Writes expected/exercises.txt. Synthetic numbers; no network is touched.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch36 import lessons as ls
from companion.ch36.common import EXPECTED
from plantp import ot_security as ot


def steps() -> None:
    chain = {"switch": (1.5, []), "servers": (5., ["switch"]), "clock": (.5, ["switch"]),
             "screens": (1.5, ["servers", "clock"]), "historian": (9., ["servers"])}
    r = ls.ready(chain)
    ls.say("example 1", **r)
    s = dict(chain, servers=(3., ["switch"]))
    ls.say("example 1 faster server", **ls.ready(s))
    ls.say("example 2", year=ls.unusable(.03, 12), quarter=ls.unusable(.03, 3), small4=.03 * 4 / 2,
           four=ls.unusable(.03, 4))
    rules = [dict(id="a", src="office", dst="middle", service="copy-read", action="allow"),
             dict(id="b", src="office", dst="any", service="any", action="allow"),
             dict(id="c", src="office", dst="control", service="any", action="deny"),
             dict(id="d", src="any", dst="any", service="any", action="deny")]
    ls.say("example 3", hit=ls.first_match(rules, "office", "control", "file-share")["id"],
           vendor=ls.first_match(rules, "vendor", "middle", "session")["id"])


def sheet() -> None:
    chain = dict(ls.STEPS, firewall=(1.2, []), servers=(3.5, ["directory"]), screens=(2.0, ["servers"]))
    par = dict(chain, screens=(2.0, ["directory"]))
    a, b = ls.ready(chain), ls.ready(par)
    ls.say("sheet chain", serial=a["screens"], parallel=max(b["servers"], b["screens"]))
    ls.say("sheet restore", year=ls.unusable(.02, 12), quarter=ls.unusable(.02, 3))
    m, x = ot.patch_exposure_days(14, 180)
    ls.say("sheet window", mean=m, worst=x)
    ls.say("sheet logs", need=129.0, have=400)
    ls.say("sheet supplier", generations=math.ceil(25 / 7))


def exercises() -> None:
    e = ls.hourly().mean()
    ls.say("ex stop 3 days", mwh=e * 72, u=e * 72 * 70)
    ls.say("ex pair 10 %", hours=ls.down(72, True, .10), with_version_min=60 * ls.down(72, True, .10, 2.2))
    ls.say("ex bits", ten=ot.entropy_bits(62, 10), letters=ot.entropy_bits(62, 10) / math.log2(26))
    ls.say("ex logs", gb=ot.log_volume_gb(100_000, 400, 365))
    m, x = ot.patch_exposure_days(10, 60)
    ls.say("ex window", mean=m, worst=x)
    ls.say("ex restore", six=ls.unusable(.02, 6), one_percent_months=1.)
    t, f = .9 * 10, .0005 * (500_000 - 10)
    ls.say("ex alerts", true=t, false=f, right=t / (t + f))
    ls.say("ex rules", twelve=3 * (1 - .95 ** 12) / .05, limit=3 / .05)
    ls.say("ex vendor", forgotten=10 * .2 * 3.5 * 24, planned=30)
    ls.say("ex copies", p=.02 + .98 * .1 ** 2)
    ls.say("ex quiet", upper=-math.log(.05) / 8, none_if_one_in_ten=math.exp(-.8))
    ls.say("ex support", generations=math.ceil(25 / 8), bought=38 * (math.ceil(25 / 8) - 1))
    ls.say("ex clock", s=10e-6 * 90 * 86400)
    jobs = [(2, 8), (4, 3), (1, 5)]                       # days, weight
    def cost(o):
        d = c = 0
        for a, w in o:
            d += a
            c += w * d
        return c
    best = sorted(jobs, key=lambda j: -j[1] / j[0])
    import itertools
    ls.say("ex queue", best=" ".join(f"{a}d" for a, _ in best), cost=cost(best), given=cost(jobs),
           brute=min(cost(p) for p in itertools.permutations(jobs)))
    ls.say("ex logins", n=math.ceil(math.log(.05) / math.log(.98)))
    ls.say("ex drift", quarter=12 * 45, week=12 * 3.5)
    ls.say("ex training", h=8 * 4 + 3 * 16 + 10 * 3 + 12 * 1)
    small = {"firewall": (1.5, []), "clock": (.5, []), "key": (.5, []), "directory": (1., ["clock", "key"]),
             "server": (3., ["directory"]), "screens": (1.5, ["directory"])}
    r = ls.ready(small)
    ls.say("ex small plant", **r, end=max(r["server"], r["screens"]), one=.5 + 1 + 3 + 1.5)


def main() -> None:
    ls.OUT.clear()
    steps()
    sheet()
    exercises()
    text = "\n".join(ls.OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
