"""Chapter 8 (rewrite): answers of the exercises, self-tests, project steps
and half-finished examples.

    python -m companion.ch08.exercises

Writes expected/exercises.txt.
"""
from __future__ import annotations

import math

from companion.ch08 import lessons as le
from companion.ch08.common import EXPECTED
from plantp import machines as m

PSI = 1.553


def point(rotor_mw, rotor_rpm):
    """One operating point from the rotor power of the blade model;
    the gearbox efficiency is held at its rated value."""
    shaft = rotor_mw * le.E_GEAR
    n = rotor_rpm * 100.4
    t = shaft * 1e6 / (n * 2 * math.pi / 60)
    iq = t / (4.5 * PSI)
    cu = 54.7 * (iq / 6168) ** 2
    return dict(shaft=shaft, n=n, f=n / 20, e=690 * n / 1155, t=t / 1e3,
                iq=iq, irms=iq / math.sqrt(2), cu=cu, tw=40 + .8 * cu)


def year(p_loss_kw, a):
    """MWh a year from the equivalent hours of the speed and torque parts."""
    return p_loss_kw / 1e3 * (a * 4830 + (1 - a) * 3340)


def offer(eta, a):
    p = 5076 * (1 / eta - 1)
    return p, year(p, a)


def answers() -> dict:
    a: dict = {}
    a["medium: A pole, flux, N kw, E at N 10"] = (
        math.pi * 1.236 ** 2 / 24, 2 / math.pi * .9 * math.pi * 1.236 ** 2 / 24,
        398.4 / (4.44 * 84 * 2 / math.pi * .9 * math.pi * 1.236 ** 2 / 24),
        4.44 * 84 * 9.33 * 2 / math.pi * .9 * math.pi * 1.236 ** 2 / 24)
    a["160 kVA: dip %, margin %, start torque"] = (100 * .2 / 2.26, 100 * (160 / 129 - 1), 50 * (1 - .2 / 2.26) ** 2)
    pa, pb = offer(.975, .35), offer(.973, .20)
    a["offers A, B: kW, MWh; diff, u"] = (*pa, *pb, pa[1] - pb[1], (pa[1] - pb[1]) * 70 * 11.65)
    a["int-1 at 7 m/s"] = tuple(point(1.551, 7.6).values())
    a["int-2 at 9 m/s"] = tuple(point(3.297, 9.7).values())
    for t in (-10, 100):
        k = 1 - .0012 * (t - 20)
        a[f"int-3 magnet {t} C: ratio, control rpm, diode rpm, A"] = (k, 1293 / k, 1361 / k, 4362 / k)
    a["medium sheet: T, Vr, d shaft, e um, eddy ratio"] = (
        118.5, 118.5 / 80, .18 * (118.5 / 43.1) ** (1 / 3), 2500 / (420 * math.pi / 30), (84 / 57.75) ** 2)
    a["shear check: A kA/m peak, sigma kPa"] = (
        6 * 5.885 * 4362 * math.sqrt(2) / (math.pi * .8) / 1e3,
        .45 * 6 * 5.885 * 4362 * math.sqrt(2) / (math.pi * .8) / 1e3)
    # self-tests
    a["st soft gap 4 to 5"] = (6160 / 7592,)
    a["st half star-delta on 200"] = (100 * .16 / (.16 + 3 * .688),)
    a["st two fans at half"] = (2 * 15 / 8,)
    a["st E 2, P .4"] = (30.0, (2 * math.cos(math.pi / 6) - 1) / 2.5)
    a["st lambda 6 m/s rpm, Hz"] = (8.5 * 6 / 75 * 30 / math.pi, 8.5 * 6 / 75 * 30 / math.pi * 100.4 / 20)
    a["st DFIG 1650, 4 MW"] = (4 / 1.1, 4 - 4 / 1.1)
    a["st DC 1100: control, diode rpm"] = (1155 * .95 * 1100 / math.sqrt(3) / 563.4, 1155 * 1100 / 975.8)
    a["st iq 32 kNm"] = (32e3 / 4.5 / PSI,)
    a["st dip .3 s"] = (5.32 * .3, 100 * 5.32 * .3 / 42.5 / 2)
    a["st year 100 kW, 50 %"] = (year(100, .5),)
    a["st coolant 50"] = (50 + 43.8 + 10, math.sqrt((94 - 60) / 43.76))
    a["st crit length .05 us"] = (150 * .05 / 2,)
    a["st eddy 84"] = ((84 / 57.75) ** 2,)
    a["st magnet 100 C"] = (700 * .904,)
    a["st e 420 um"] = (2500 / (420 * math.pi / 30),)
    a["st bearing 1.2^-3"] = (1.2 ** -3,)
    a["st heat run"] = (2.5 / 2 * 254.5 - 234.5,)
    a["st bpfo 900"] = (5.727 * 15,)
    a["st IR 3200 at 10"] = (3200 * 2 ** -3,)
    a["st 7 days"] = (599 * 13 / 20,)
    # exercises
    v = math.pi * 1.236 * 7
    a["x9"] = (v, .9 * 1.236 * v)
    a["x10"] = (.9 / le.MU0 * .01, 100 * .9 / le.MU0 * .01 / (.9 / le.MU0 * .01 + 429.7))
    a["x11"] = (77.0,)
    a["x12"] = (math.sin(math.radians(30)) / 2 / math.sin(math.radians(15)), m.winding_factor(48, 8, 5, 1))
    t = 3e6 / (14 * math.pi / 30)
    a["x13"] = (t / 1e6, t / 80e3)
    a["x14"] = (6.3e6 / le.S3 / 690, 6.3 * .92)
    a["x15"] = (.03, 1.2, 38.8, 40e3 / 157.08)
    a["x16"] = (623 * .85 ** 2,)
    a["x17"] = (.25 * 1.6, 100 * .4 / 1.8)
    a["x18"] = (.5 * 4 * 157.08 ** 2 / 1e3, .5 * 4 * 78.54 ** 2 / 1e3)
    a["x19"] = (100 * .85 ** 3,)
    a["x20"] = (17.5, 1.175 ** 2)
    d = math.asin(.6 * 2 / 2.2)
    a["x21"] = (math.degrees(d), (2.2 * math.cos(d) - 1) / 2)
    a["x22"] = (2 * math.sin(math.radians(7.5)), 2 * math.sin(math.radians(7.5)) / .15)
    a["x23"] = (3.333 * math.exp(-.5 / .03) + 4.6 * math.exp(-1.25) + .4,)
    q = 80 * math.tan(math.acos(.85))
    a["x24"] = (q, math.hypot(100, q), 1.25 * math.hypot(100, q))
    a["x25"] = (math.sqrt(314.16 * 1.2 / 6), math.sqrt(314.16 * 1.2 / 6) / 2 / math.pi)
    a["x26"] = (8 * 8 / 60 * 30 / math.pi,)
    a["x27"] = (4.5 / (1 + 2 / 15), 4.5 - 4.5 / (1 + 2 / 15))
    a["x28"] = (.95 * 1200 / le.S3, 1155 * .95 * 1200 / le.S3 / 563.4)
    a["x29"] = (25e3 / 4.5 / PSI, 25e3 / 4.5 / PSI / math.sqrt(2))
    a["x30"] = (1.2 * 48e6 / le.S3 / 33e3,)
    a["x31"] = (110 * .3 * 4.83, 110 * .7 * 3.34, year(110, .3))
    a["x32"] = (.8 * 54.7 * 1.44, 40 + .8 * 54.7 * 1.44, 50 + .8 * 54.7 * 1.44)
    a["x33"] = (m.life_factor(110, 125, 1e5),)
    a["x34"] = (3000.0, 160 * .1 / 2)
    a["x35"] = (.3953 * (.27 / .35) ** 2 * (84 / 57.75) ** 2,)
    a["x36"] = (1 - .0012 * 90, 1 / (1 - .0012 * 90))
    w = 50 * math.pi
    a["x37"] = (2.5 / w * 1e3, 5000 * 2.5e-3 * w / 1e3)
    a["x38"] = (.5 * .6 ** 3 + .5 * .9 ** 3, 1000 / (.5 * .6 ** 3 + .5 * .9 ** 3) / 500)
    a["x39"] = (3.8 / 3.1 * 256.5 - 234.5, 3.8 / 3.1 * 256.5 - 234.5 - 38)
    a["x40"] = (8 * 16 * (1 - 1 / 6), 8 * 16 * (1 + 1 / 6))
    a["x41"] = (900 * 2 ** -1.5,)
    pa, pb = offer(.972, .25), offer(.976, .45)
    a["x46"] = (*pa, *pb, pa[1] - pb[1], (pa[1] - pb[1]) * 70 * 11.65)
    zb = 400 ** 2 / 315e3
    a["x47 DOL, soft on 315 kVA x' .2"] = (100 * .2 * zb / (.2 * zb + .688), 100 * .2 * zb / (.2 * zb + 1.424))
    a["x51 aluminium: area, mass"] = (2.82 / 1.72, 2.82 / 1.72 * 2.70 / 8.96)
    cu1 = 3 * 98 ** 2 * .052 / 1e3
    ag = 58.6 - .9 - cu1
    out = ag * (1 - .015) - .5 - .3
    a["x52 separated losses: Cu1, Pag, Cu2, out, eff %"] = (cu1, ag, .015 * ag, out, 100 * out / 58.6)
    a["x50"] = (5.727 * 20.6,)
    return a


def main() -> None:
    text = "".join(f"{k}: " + ", ".join(f"{x:.4g}" for x in v) + "\n" for k, v in answers().items())
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
