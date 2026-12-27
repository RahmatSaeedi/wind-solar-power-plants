"""Chapter 29 (rewrite): numbers of the steps, exercises and self-test answers.

    python -m companion.ch29.exercises  ->  expected/exercises.txt
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from companion.ch29 import lessons as le
from companion.ch29 import sources as src
from companion.ch29.common import EXPECTED
from plantp import civil as cv

OUT: list[str] = []
PIPE = cv.pipe_full_q(0.024, 0.9, 0.01)
AREA = math.pi * 0.9 ** 2 / 4


def say(key, **kw):
    OUT.append(f"{key}: " + ", ".join(
        f"{k}={v:.6g}" if isinstance(v, (int, float)) else f"{k}={v}" for k, v in kw.items()))


def headwater(q, pipes):
    """m above the invert: inlet as an orifice, Cd 0.6 (0.9 m pipes)."""
    return 0.45 + (q / (pipes * 0.6 * AREA)) ** 2 / (2 * 9.81)


def mix(agg, cem, water, ice=0.0, batch=165.0):
    """Fresh concrete temperature, C; `ice` is the share of the batch water."""
    heat = 0.22 * (1900 * agg + 380 * cem) + batch * (1 - ice) * water + 40 * agg
    return (heat - 80 * batch * ice) / (0.22 * 2280 + batch + 40)


def spread_depth(load, a, b, allow):
    """Depth at which load/((a+z)(b+z)) falls to `allow`."""
    p, q = a + b, a * b - load / allow
    return (-p + math.sqrt(p * p - 4 * q)) / 2


def esal(axles):
    return sum((x / 80) ** 4 for x in axles)


def pass_share(mean, sd, n=6, runs=200_000, seed=29):
    """Chance that a lot passes: mean - 0.5 s >= 95 and lowest >= 92."""
    x = np.random.default_rng(seed).normal(mean, sd, (runs, n))
    ok = (x.mean(1) - 0.5 * x.std(1, ddof=1) >= 95) & (x.min(1) >= 92)
    return 100 * ok.mean()


def main() -> None:
    tc = cv.kirpich_tc(1800, 0.012)
    i = 27.3 * (60 / tc) ** 0.6
    q = 0.278 * 0.35 * i * 1.4
    say("int-1", tc=tc, factor=(60 / tc) ** 0.6, i=i, q=q, pipe=PIPE, n=q / PIPE,
        hw5=headwater(q, 5), hw3=headwater(q, 3), hw2=headwater(q, 2))
    t2 = mix(36, 42, 6, 0.3)
    say("int-2", solids=0.22 * (1900 * 36 + 380 * 42), wet=40 * 36, water=165 * 0.7 * 6,
        ice=80 * 165 * 0.3, t=t2, t0=mix(36, 42, 6), hours=893 / 70, trucks=70 * 45 / 60 / 8,
        rise=52.25 * 0.85, core=t2 + 0.85 * 52.25)
    for n in (14, 9, 7, 6):
        say(f"int-3 {n} washes", raw=1095 + n * 156, spare=2400 - 1095 - n * 156)
    say("int-3 most", room=2400 - 1095, washes=(2400 - 1095) / 156)
    # project steps with their own numbers
    say("step T02 pad", kpa=2400 / (3.5 * 6.5), z=spread_depth(2400, 3, 6, 90))
    say("step T08", d=600.0, idw=(1.5 + 2.5) / 2)
    say("step road", fall=1202.98 - 1194.37, pct=100 * (1202.98 - 1194.37) / 300)
    for name, need in (("4 %", 3279), ("8 %", 2031)):
        say(f"step permit 180, {name}", supply=12 * 180, balance=12 * 180 - need)
    lo, hi = 0.0, 5.0
    for _ in range(60):
        y = (lo + hi) / 2
        a = 40 * y
        flow = a / 0.035 * (a / (40 + 2 * y)) ** (2 / 3) * 0.006 ** 0.5
        lo, hi = (y, hi) if flow < 240 else (lo, y)
    say("news 240", depth=y, level=1201.65 + y, over=1201.65 + y - 1203.42, pipes=240 / PIPE)
    # self tests
    say("self rain", ten=100 * (1 - 0.9 ** 25), q1=0.278 * 0.35 * 40, second=(10 / 12) ** 2, dam3=0.3 / 0.03)
    say("self heat", pct=100 * (17.6 / 10.8 - 1))
    say("self proctor", rel=100 * 1.92 / 1.987)
    v = np.array([95.5, 96, 96.5, 95, 96, 97])
    say("self lot", mean=v.mean(), s=v.std(ddof=1), judged=v.mean() - 0.5 * v.std(ddof=1))
    say("self fck", s3=42 - 1.645 * 3, s6=42 - 1.645 * 6)
    say("self agg", dt=mix(40, 45, 32) - mix(30, 45, 32))
    say("self dust", share=25 * 40 / 50)
    say("self well", s30=0.2122 * math.log(874.8 / (30 ** 2 * 2e-4)), wash=109.2 / 0.7,
        half=87457 - 37800, month=1382 + 120 - 2 * 109.2)
    say("self brine", x80=1 / 0.2, x95=1 / 0.05, pond8=280.8 / 1.85)
    say("self corridor", fire=2000 * 90 / 1000, half=14 * 250 * 4 / 1e4)
    say("self spt", n60=20 * 0.75 / 0.6, mm=107 * 8 / 40)
    say("self slope", f=2 * math.tan(math.radians(32)))
    say("self mean", phi=33 - 2.35 * 2 / 2)
    say("self rules", pct=100 * (24 / 29) ** 2)
    say("self curve", w=100 - math.sqrt(100 ** 2 - 30 ** 2))
    say("self mass", left=0.9 * 5000 - 4800)
    say("self esal", x90=(90 / 80) ** 4, over=1.2 ** 4 / 1.2)
    say("self stone", h=math.sqrt(60 / 150) - 0.3)
    say("self pad", kpa=2400 / (4.5 * 8.5))
    say("self takeoff", less=6.2 * 1000 * 25 * (6 * 0.3 - 4 * 0.2) / 1000)
    say("self a", loop=12 * 2, h=100 * 1.4 / 2.73864,
        depth=10 * math.sqrt(800 / 1600), idw=(1 / 0.09 + 2 / 0.36) / (1 / 0.09 + 1 / 0.36))
    # exercises
    say("ex11", gsd=2.73864 * 0.8, width=149.858 * 0.8)
    say("ex12", z=cv.refraction_depth(35, 500, 1500))
    a = math.pi * 100
    u = 9.81 * a * 2 / 1000
    say("ex13", area=a, u=u, left=30 - u, e=50 / (30 - u), dry=50 / 30)
    say("ex14", mm=80 * 5 / 30)
    say("ex15", steered=90 - math.sqrt(8100 - 625), fixed=90 - math.sqrt(8100 - 2500))
    full, back = esal([70, 110, 110]), esal([50, 40, 40])
    say("ex16", full=full, back=back, total=2000 * (full + back), over=esal([77, 121, 121]) + back)
    say("ex17", z=spread_depth(1800, 3, 5, 80), top=1800 / 15)
    q = 0.278 * 0.45 * 40 * 0.8
    say("ex18", q=q, n=q / PIPE, hw5=headwater(q, 5), hw3=headwater(q, 3))
    say("ex19", build=100 * (1 - 0.9 ** 1.5), life25=100 * (1 - 0.96 ** 25), t=1 / (1 - 0.9 ** (1 / 25)))
    d = 2 * 9.81 * 1.65
    say("ex20", rest=2.5 ** 2 / (d * 1.2 ** 2), alone=2.5 ** 2 / (d * 0.86 ** 2), v=math.sqrt(0.3 * d * 1.44))
    say("ex21", rel=100 * 1.93 / 2.05, water=0.95 * 2.05 * 1500 * 0.05)
    say("ex22", a=40 - 1.645 * 3, b=40 - 1.645 * 3.5, need=35 + 1.645 * 3.5)
    say("ex23", plain=mix(35, 50, 10), ice30=mix(35, 50, 10, 0.3))
    for r in (0.2, 150):
        say(f"ex24 r {r}", s=cv.cooper_jacob(2.5e-4, 1.5e-4, 2e-4, r, 10 * 86400))
    raw = 1000 / 0.65
    say("ex25", raw=raw, brine=raw - 1000, mg=1800 / 0.35, pond=(raw - 1000) / 1.6)
    say("ex26", f=2 * 30 * math.sin(math.radians(30)), spans=3 + 5 + 3)
    say("ex27", trucks=50 * 75 / 60 / 8, hours=600 / 50)
    r28 = [0.4 * 86.4 * 365 * 0.6, 280 * 12]
    say("ex28", pump=r28[0], permit=r28[1])
    say("ex32", per_pipe=150 / PIPE)
    say("ex34", half=2335 + 9521 + 37800 + 5889, cap=min(27000, 30326),
        short=2335 + 9521 + 37800 + 5889 - 27000, tank=(2335 + 9521 + 37800 + 5889 - 27000) / 20)
    # challenge
    keep = AREA * 0.6 * math.sqrt(2 * 9.81 * (1.5 - 0.45))
    say("ex40", per_pipe=keep, open=9.78 / keep, n=2 * 9.78 / keep)
    for m, s in ((97, 1), (96, 2), (95.5, 2), (94.5, 1)):
        say(f"ex41 {m} {s}", passed=pass_share(m, s), below=100 * stats.norm.cdf((95 - m) / s))
    y = np.asarray(src.extremes()["t_max"], float)
    f = stats.linregress(np.arange(len(y)), y)
    say("ex42", slope=10 * f.slope, se=10 * f.stderr, z=(f.slope - 0.03) / f.stderr, n=len(y),
        low=10 * (f.slope - 2.048 * f.stderr), high=10 * (f.slope + 2.048 * f.stderr))
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
