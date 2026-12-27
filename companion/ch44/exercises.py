"""Chapter 44 (rewrite): numbers of the step-by-step examples, the project sheet
CNV-001 and the exercises. All data are synthetic teaching values.

Run from the project root:   python -m companion.ch44.exercises
Writes companion/ch44/expected/exercises.txt.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from companion.ch44 import lessons as le
from companion.ch44.common import EXPECTED
from plantp import convmfg as cm

OUT: list[str] = []


def say(name: str, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (float, np.floating)) else f"{k}={v}" for k, v in kw.items()))


def robust(x) -> tuple[float, float]:
    med = float(np.median(x))
    return med, 1.4826 * float(np.median(np.abs(np.asarray(x) - med)))


# ------------------------------------------------------------ project CNV-001: INV-08
P8 = dict(coolant=38.0, median=67.9, s=1.3, hottest=72.6,
          outlet=(41.2, 41.3, 43.3, 41.2), plate_median=(67.4, 67.6, 70.6, 67.5),
          holdup=(2.7e-3, 372.0, 250.0, 640.0), offsets={"A": (4, 6, 5, 7), "B": (9, 8, 6, 5), "C": (-3, 2, 1, 4)},
          qv={.97: .80, .98: .55, 1.0: .05, 1.02: -.45, 1.03: -.70})


def project() -> dict:
    p, q = P8, 12.53
    flow = [q / (3.6 * (t - p["coolant"])) for t in p["outlet"]]
    c, v1, v2, w = p["holdup"]
    hold = [1e3 * c * k * (v1 ** 2 - v2 ** 2) / (2 * w) for k in (1.0, 0.9)]
    dc = {k: sum(v) for k, v in p["offsets"].items()}
    out = dict(z=(p["hottest"] - p["median"]) / p["s"], to45=p["hottest"] + 7, flow=flow, total=sum(flow),
               hold=hold, dc=dc, dc_pct={k: 100 * v / 5292 for k, v in dc.items()},
               qv={v: q_ - min(1, max(-1, -(v - 1) / .04)) for v, q_ in p["qv"].items()},
               excess=p["plate_median"][2] - 67.5, sigma_mean=1.3 / math.sqrt(12))
    return out


def main() -> None:
    OUT.append("worked example: a 2.5 MVA inverter")
    s, v = 2.5e6 / 2, 600.0
    i = s / (math.sqrt(3) * v)
    say("current", i=i)
    r = (0.030, 0.020, 0.018)
    say("sound", tj=42 + 460 * sum(r), print_k=460 * r[1])
    bare = r[1] / (1 - .4)
    say("40 % bare", r=bare, tj=42 + 460 * (r[0] + r[2] + bare), d=460 * (bare - r[1]))
    k = (r[0] + r[2] + bare) / sum(r)
    say("life", swing=44 * k, ratio=k ** -5)
    fam = (73.4, 72.8, 74.1, 73.0, 79.6, 73.7, 72.5, 73.9)
    m, sd = robust(fam)
    say("family", median=m, s=sd, z=(79.6 - m) / sd)
    say("step", hold=1e3 * 1.8e-3 * (360 ** 2 - 240 ** 2) / 1000, need=1e3 * 2 * 500 * .15 / (360 ** 2 - 240 ** 2))
    OUT.append("project CNV-001")
    for a, b in project().items():
        say(a, v=b)
    OUT.append("exercises")
    say("7", tj=40 + 420 * .062, share=.020 / .062, bare=40 + 420 * (.042 + .020 / .6))
    say("8", ratio=(40 / 46) ** 5)
    g = 3 ** -.5
    say("9", blocked=3 * g / (2 + g), other=3 / (2 + g), rise=10 / 3.6 / (3 * g / (2 + g)), sound=10 / 3.6)
    say("10", eq=10e-3, e=.5 * 10e-3 * 1400 ** 2, one=.5 * 2e-3 * 700 ** 2)
    lim = (960 - 650) / 6
    say("11", v=650 + 48 * 6, ratio=(650 + 48 * 6) / 1200, limit=lim, over=float(stats.norm.sf((lim - 48) / 3)))
    say("12", factor=1.5 ** (1 / .442), n=cm.cycles_to_failure(cm.solder_strain(2.8, 11, 30, .1)))
    say("13", ppm=1200 * .4 * .2 * .5, boards=800e-6 * 1200 * .4 * .2 * .5)
    say("14", target=300 * 80e-4 * 2.5)
    x = (71, 72, 70, 73, 71, 72, 80, 71)
    m, sd = robust(x)
    say("15", median=m, s=sd, z=(80 - m) / sd)
    say("16", ms=1e3 * 1e-3 * (370 ** 2 - 240 ** 2) / 800, need=1e3 * 800 * .15 / (370 ** 2 - 240 ** 2))
    say("18", p=1 - math.exp(-.05 * 2 * 20), one=math.log(20) / .05)
    tau = 40e3 * 8e-3
    say("19", t=tau * math.log(1300 / 50), v3=1300 * math.exp(-180 / tau), e=.5 * 8e-3 * 1300 ** 2)
    lam = 20 * 40 * 100e-9 * 8760
    say("20", a_year=lam, mu=lam / 2, p0=le.poisson_le(0, lam / 2), p1=le.poisson_le(1, lam / 2), p2=le.poisson_le(2, lam / 2))
    say("21", state=le.play(le.Release11, le.SYNC + [("grid_lost", {})]))
    say("24", saved=le.bad_print_cost(17.3)["pv"], cost=500 * .2)
    EXPECTED.joinpath("exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    print("\n".join(OUT))
