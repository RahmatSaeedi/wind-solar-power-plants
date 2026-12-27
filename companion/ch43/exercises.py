"""Chapter 43: answers of the worked examples, the project sheet TRF-001 (PV unit
no. 1, synthetic factory records) and the exercises. Teaching values.

Run from the project root:   python -m companion.ch43.exercises
Writes companion/ch43/expected/exercises.txt.
"""
from __future__ import annotations

import math

from scipy.optimize import brentq

from companion.ch43.common import EXPECTED
from plantp import xfmrdesign as xd

OUT: list[str] = []


def say(name: str, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()))


def hand_r0(r1: float, r2: float, r3: float) -> float:
    """Resistance at shut-down from readings at 2, 4 and 6 minutes: the steps of
    an exponential shrink by one ratio, so the missing step is (r1-r2)^2/(r2-r3)."""
    return r1 + (r1 - r2) ** 2 / (r2 - r3)


def temp(r: float, r_cold: float, t_cold: float) -> float:
    return r / r_cold * (235 + t_cold) - 235


def loss75(ohmic: float, rest: float, theta: float) -> float:
    k = 310 / (235 + theta)
    return ohmic * k + rest / k


def worked() -> None:
    # 40 MVA, 132/33 kV, YNd: 95 V a turn, 1.65 T
    e = 95.0
    s = 40e6
    n_lv, n_hv = 33e3 / e, 132e3 / math.sqrt(3) / e
    nl = round(n_lv)
    e2 = 33e3 / nl
    nh = round(132e3 / math.sqrt(3) / e2)
    i = s / 3 / 33e3
    say("w1 turns", lv=n_lv, nl=nl, e=e2, nh=nh, err=100 * (nh / nl / (132 / math.sqrt(3) / 33) - 1))
    a = e2 / (222 * 1.65)
    d = math.sqrt(4 * a / (.97 * .94 * math.pi))
    say("w1 core", a=a, d=d, ihv=s / math.sqrt(3) / 132e3, ilv=i, ni=nl * i)
    kr = 1 - (.055 + .07 + .09) / (math.pi * 1.55)
    say("w1 ux", kr=kr, u=xd.ux_pct(50, nl * i, e2, .80, .07, .055, .09, 1.55), width=.07 + .145 / 3)
    ni = nl * i / .12 * math.sqrt(2) * 1.9
    say("w1 ux target", d1=100 * .07)
    u = xd.ux_pct(50, nl * i, e2, .80, .07, .055, .09, 1.55)
    nip = nl * i / (u / 100) * math.sqrt(2) * 1.9
    b = xd.MU0 * nip / 1.55
    say("w1 force", ni=nip / 1e6, b=b, p=b * b / 2 / xd.MU0 / 1e6, flux110=1.1 * 1.65)
    say("w1 gap", per_mm=u / (70 + 145 / 3), extra=(11 - u) / (u / (70 + 145 / 3)))
    _ = ni
    # the step for the reader: loss correction
    say("w2", k=310 / 255, right=loss75(150, 40, 20), ohmic=150 * 310 / 255, rest=40 * 255 / 310, wrong=190 * 310 / 255)


def project() -> None:
    e = 600 / math.sqrt(3) / 16
    say("p1", e=e, a16=e / (222 * 1.6), a17=e / (222 * 1.7), b118=1.18 * 1.6, b118_17=1.18 * 1.7)
    for tap, n in ((-5, 1448), (-2.5, 1486), (0, 1524), (2.5, 1562), (5, 1600)):
        say(f"p2 {tap}", n=n, err=100 * (n / (33e3 / e * (1 + tap / 100)) - 1))
    say("p2 found", b=e / (222 * .0574), b118=1.18 * e / (222 * .0574), left=100 * (2.03 / (1.18 * e / (222 * .0574)) - 1),
        lead=100 * (1562 / (33e3 / e * 1.05) - 1))
    say("p3", k=310 / 265, pk=loss75(30.6, 8.0, 30), ohmic=30.6 * 310 / 265, rest=8 * 265 / 310,
        cut=.2 * 6.84 + (loss75(30.6, 8.0, 30) - 41) * 1.0, total=4.3 + loss75(30.6, 8.0, 30), total_pct=100 * ((4.3 + loss75(30.6, 8.0, 30)) / 45.1 - 1))
    r = (2.1213, 2.0988, 2.0817)
    r0 = hand_r0(*r)
    rise = temp(r0, 1.7410, 20) - 24
    first = temp(r[0], 1.7410, 20) - 24
    say("p4", r0=r0, theta=temp(r0, 1.7410, 20), rise=rise, first=first)
    hs = lambda g: 45 + 1 + 2.5 + 46 + 1.3 * g
    g, g1 = rise - 37, first - 37
    say("p5", g=g, hs=hs(g), g_first=g1, hs_first=hs(g1))
    k = brentq(lambda x: 48.5 + 46 * ((1 + 10 * x * x) / 11) ** .8 + 1.3 * g * x ** 1.6 - 118, .5, 1.2)
    say("p6", k=k, mva=5.5 * k, need=5.06)


def exercises() -> None:
    from companion.ch43 import lessons as le
    # self-tests
    say("e square", a=2 * .319 ** 2 * .97, b=110 / (222 * 2 * .319 ** 2 * .97))
    say("e lap 45", share=100 / 12.0 / (100 / 12.0 + 100 / 12.6))
    say("e pk", kw=230 * 1.17)
    say("e field", oil=80 / (50 + 10 / 2), board=80 / (50 + 10 / 2) / 2)
    say("e axial", kn=170 / 5.5 * 8, clamp=2 - .25 * 3 * 1.5)
    say("e proof", none=.02 * 3500, review=30 + .02 * .3 * 3500, test=220)
    say("e flow", kg=180 / (1.9 * 18))
    say("e low freq", b=1.04 * 1.7 / .97)
    say("e pv 1.65", b=1.18 * 1.65, left=100 * (2.03 / (1.18 * 1.65) - 1))
    say("e core two", p=36 * .95 * 1.18)
    say("e water", rs=100 * 12 / 53)
    say("e lead", w=636.4 ** 2 * 30e-6, pct=100 * 30e-6 / .0824)
    say("e loss", pk=loss75(180, 50, 28), k=310 / 263)
    say("e gas", ml=.3 * 2600 / 1000)
    say("e cut", c=1.5 * 6.84 + 12 * 1.00)
    say("e copper only", j_double=3.5 * math.sqrt(9 * 8.376 / (2 * .88 * 287.1)))
    say("e site 35", hs=le.T1.hot_spot(1, 35), hs30=le.T1.hot_spot(1, 30), k40=le.T1.allowed(40), mva40=63 * le.T1.allowed(40))
    # exercises
    nl, nh = 314, 725
    say("x7", nl=33e3 / 105, nh=nh, step=nh * .0125, a=33e3 / nl / 377.4, low=100 * ((nh - 72) / (.9 * nh) - 1), high=100 * ((nh + 72) / (1.1 * nh) - 1))
    late = le.lead_map([9 * i + (2 if i == 4 else 0) for i in range(9)])
    for n in (4, -4):
        want = 693 * (1 + n * .0125)
        say(f"x8 tap {1.25 * n:+.2f}", late=late[n], design=100 * ((693 + 9 * n) / want - 1), error=100 * (late[n] / want - 1))
    say("x9", core=42 / (.9 * 1.12), left=45.1 - 8.4 - 6.0)
    say("x10", u=12.02 * (.090 + .175 / 3) / (.075 + .175 / 3))
    for h in (1.2, 1.3, 1.35, 1.4):
        say(f"x11 h={h}", **le.small(h, s=16e6, n_lv=114, a12=.040))
    span = math.pi * .753 / 24
    say("x12", one_loose=xd.buckling_supported_mpa(110e9, 2.5e-3, 2 * span), thin_loose=xd.buckling_supported_mpa(110e9, 1.2e-3, 2 * span))
    loads, airs = (.8, 1.0, .95), (45, 30, 40)
    mw = 63 * .916
    say("x13", a45=le.T1.allowed(45), a30=le.T1.allowed(30), a40=le.T1.allowed(40), fixed=mw * le.T1.cut(loads, airs, .887), moving=mw * le.T1.cut(loads, airs))
    say("x14", b=2.03 / 1.05 / 1.18)
    air = 2 * 1.7 / xd.MU0 * .05e-3
    say("x15", at=air, i0=100 * (181 + air) / (math.sqrt(2) * 190909))
    say("x16", tau=(48 - 24) / math.log(12 / 4), when=48 + 24 / math.log(3) * math.log(4 / .3), left=.3 * 24 / math.log(3))
    say("x17", extra=.5 + .5 * 1.04 ** 2, p=10.2 / (.5 + .5 * 1.04 ** 2), cut=(10.2 / (.5 + .5 * 1.04 ** 2) - 9.6) * 6.84)
    r0 = hand_r0(.4210, .4160, .4122)
    say("x18", r0=r0, th=temp(r0, .3400, 20), rise=temp(r0, .3400, 20) - 25, first=temp(.4210, .34, 20) - 25)
    say("x20", none=.05 * .15 * 3500, review=30 + .3 * .05 * .15 * 3500, test=220)


def main() -> None:
    OUT.clear()
    for f in (worked, project, exercises):
        OUT.append(f"# {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
