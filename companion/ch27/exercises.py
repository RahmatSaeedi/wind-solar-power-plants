"""Chapter 27: answers of the exercises, step examples and sheet PQ-001.

    python -m companion.ch27.exercises
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch27 import examples_y as ey
from companion.ch27 import lessons as L
from companion.ch27.common import EXPECTED
from plantp import pq

S3 = math.sqrt(3)
OUT: list[str] = []


def say(key: str, **kw) -> None:
    OUT.append(key + ": " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def count(s: float, h: int, qc: float, qu: float, transformer: bool = True) -> float:
    """Units that bring the resonance to order h (hand formula)."""
    f = 1 / (1 - h * h * L.X_UNIT * qu / L.KV ** 2) if transformer else 1.0
    return (s / h ** 2 - qc) / (qu * f)


def exercises() -> None:
    say("1", low=529.2 * .20, full=5292 * .022)
    say("2", step=1 / .16, cycles60=12)
    say("9", thd=math.sqrt(1.4 ** 2 + 1.1 ** 2 + .8 ** 2 + .6 ** 2))
    say("10", du=100 * (40 / 5 - 10) / 800)
    say("11", pst=4 * 3.3 / 500 * math.sqrt(20))
    say("12", plt=((10 * .4 ** 3 + 2 * .8 ** 3) / 12) ** (1 / 3), mean=(4 + 1.6) / 12)
    zs = 132 ** 2 / 600
    d = .6 / .4 * zs / .4
    say("13", zs=zs, d=d, year=3 * 1.5 * d / 100)
    a = ey.A
    v = ey.through_delta(np.array([.5, a * a, a]))
    say("14", low=min(abs(v)), high=max(abs(v)), pos=ey.positive_seq(v))
    say("15", a14=30 ** (1 / 1.4), a2=math.sqrt(30))
    say("16", n7=count(250, 7, 1.0, .3, False), n11=count(250, 11, 1.0, .3, False))
    say("17", factor=1 / (1 - 121 * L.X_UNIT * .275 / L.KV ** 2), n=count(326, 11, .8, .275), z=L.h_peak(4, q_unit=.275))
    c, l, xc, xl = pq.tuned_filter(4, 6.7, 33)
    say("18", xc=xc, xl=xl, c=c, l=l)
    say("19", h=6.7 / math.sqrt(.9))
    say("20", e=2 * math.sqrt(40 / 500))
    i = 100e3 / (S3 * 132 * .92)
    say("21", i=i, q=100 * math.tan(math.acos(.92)), kw=3 * .847 * i * i / 1e3)
    say("22", s=121 * .92, q=math.sqrt((121 * .92) ** 2 - 80 ** 2))
    say("23", f=1 / (1 + 400 / 800))
    say("24", bg=.7, plant=math.sqrt(.04 * 10), at50=math.sqrt(.49 + .04 * 2.5))
    say("25", dp=100 * .25 / (.05 * 50))
    lam = math.log(4 / 2.5)
    z = lam / math.sqrt(4 * math.pi ** 2 + lam ** 2)
    say("26", lam=lam, zeta=z, t10=math.log(10) / lam * 1.6)
    say("27", u=(.4 + .5) / 1.5)
    xs = 33 ** 2 / 326
    # filter of exercise 5: where its peak lies when new and with less capacitance
    for ht in (5.2, 5.3):
        _, _, xc, xl = pq.tuned_filter(5, ht, 33)
        for lost in (0, .05, .10, .20, .25):
            c = xc / (1 - lost)
            z = abs(1 / (1 / (5 * xs) + 1 / (5 * xl - c / 5))) / (5 * xs)
            say(f"5 tuned {ht} lost {lost}", peak=math.sqrt(c / (xl + xs)), z5=z)
    f = lambda t: .85 * (t - .15) / 1.35
    say("dips against the envelope", a=f(.3), b=f(1.2))
    say("35", xs=xs, h=math.sqrt(228.1 / (10.33 + xs)))


def steps() -> None:
    x = .06 * .4 ** 2 / .4                       # ohm, 400 V side of 400 kVA
    i1 = 160e3 / (S3 * 400)
    u = {h: 100 * i1 * s * h * x / (400 / S3) for h, s in ((5, .7), (7, .5), (11, .12), (13, .08))}
    say("step 1", x=x, i1=i1, **{f"u{h}": v for h, v in u.items()}, thd=math.sqrt(sum(v * v for v in u.values())))
    c, l, xc, xl = pq.tuned_filter(2, 7, 33)
    r = 1.5 * 7 * xl
    say("step 2", net=33 ** 2 / 2, xc=xc, xl=xl, r=r, i=2e3 / (S3 * 33), ul=2e3 / (S3 * 33) * xl,
        kw=3 * (2e3 / (S3 * 33) * xl) ** 2 / r / 1e3, tune=7 / math.sqrt(11 / 12))
    q = 100 * math.tan(math.acos(.98))
    say("step 3", q1=q, u=-100 * (30 / 6 + q) / 900, exact=100 * (L.solve_v(70, 0, 900) - L.solve_v(100, q, 900)))


def project() -> None:
    """Half B: WS3 (4 turbines), PVF1 and PVF2 (7 inverters), 0.69 Mvar."""
    qc = L.cable_mvar()["B"]
    say("half B cables", q=qc)
    for s in L.GRID:
        sb = L.ZB33 * 100 / abs(L.z_up(1, s))
        say(f"hand count {s}", s=sb, n11=count(sb, 11, qc, .2), n13=count(sb, 13, qc, .2))
        w = {h: max((L.amp(h, n, s, qc=qc), n) for n in range(12)) for h in L.ORDERS}
        say(f"program {s}", **{f"a{h}": w[h][0] for h in w}, **{f"n{h}": w[h][1] for h in w})
    for n in (4, 7, 11):
        say(f"state {n}", hand=math.sqrt(326 / (qc + .2 * n)), h=L.h_peak(n, qc=qc),
            **{f"a{h}": L.amp(h, n, qc=qc) for h in L.ORDERS})
    for name, f in (("tuned", L.FILTER5), ("damped", L.DAMPED)):
        w = {h: max((L.amp(h, n, s, qc=qc, filters=(f,)), n, s) for n in range(12) for s in L.GRID) for h in L.ORDERS}
        say(f"half B {name}", **{f"a{h}": w[h][0] for h in w}, **{f"n{h}": w[h][1] for h in w})


def main() -> None:
    OUT.clear()
    for f in (exercises, steps, project):
        OUT.append(f"# {f.__name__}")
        f()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
