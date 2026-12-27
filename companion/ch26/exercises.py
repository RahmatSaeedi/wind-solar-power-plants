"""Chapter 26 (rewrite): answers of the self-tests, step examples and exercises.

    python -m companion.ch26.exercises
"""
from __future__ import annotations

import math

from companion.ch26 import lessons as le
from companion.ch26.common import EXPECTED
from plantp import protection as pr

OUT: list[str] = []
S3 = math.sqrt(3)
W = 2 * math.pi * 50


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def ka(mva: float, kv: float, pu: float = 1.0) -> float:
    return mva / (S3 * kv * pu) * 1e3


def self_tests() -> None:
    say("s bus LL", ka=le.ik_bus(1000) * S3 / 2 / 1e3)
    say("s fault at PVF3", ka=(le.ik_bus(1000) + le.i_conv(8)) / 1e3)
    say("s CT incomer", v=2 * 12500 / 1600 * 6.5)
    say("s CT ratio", a=300 / 400 * 600)
    say("s PV feeder", lo=1.2 * ka(16.5, 33, .95))
    say("s fifth unit", lo=1.2 * ka(27.5, 33, .95))
    say("s relay 5 kA", t=pr.trip_time(5000, 500, .1))
    say("s screen backup", mm=(le.ik_bus(1500, True) + le.i_conv(22) + 4.4 * le.amp(5)) * S3 / 2
        * math.sqrt(pr.trip_time(le.ik_bus(1500, True) * S3 / 4, 1600, .12) + .06) / 143)
    say("s unit window", lo=.35, hi=.667 - .25)
    say("s withstand", t=(94 * 240 / 4000) ** 2)
    say("s high impedance", v=12.5 * 7)
    say("s three units", a=le.i_conv(3))
    say("s spill", pu=5.81 * .03)
    say("s half load", ms=2 * math.degrees(2 * math.asin(200 / 437.4)) / 18)
    say("s locator", km=.312 / .101)
    x3 = [d * le.s24.MV_CABLES[mm]["x"] for d, mm in le.sections("WS1")]
    say("s locator sections", first=x3[0], two=x3[0] + x3[1], km=1.88 + 1.2 + (.312 - x3[0] - x3[1]) / le.s24.MV_CABLES[240]["x"])
    say("s insulation", mo=47.6e3 * 420 / 1e6, back16=15 * 13.98)
    say("s 6 mm2", m=53.4 * 1.5)
    say("s c10", ohm=230 / 100)
    say("s wenner", rho=2 * math.pi * 2 * 14.3)
    say("s grid 300", r=pr.grid_resistance(300, 7000, 2400))
    say("s gpr 25", v=.25 * le_far() * .857)
    say("s sphere 30", m=pr.rolling_sphere_r(20, 30))
    say("s arrester 5", kv=330 + 2 * 1000 * 5 / 300)
    say("s hidden", pct=100 * .01 * 6 / 2)
    say("s wires", pct=100 * math.exp(-.9))
    say("s backup clearing", bf=.5 + .15 + .06, standby=1.56)
    say("s env 1 s", pu=.85 * .85 / 1.35)


def le_far() -> float:
    """Earth-fault current from the grid at 132 kV, one transformer, 1,500 MVA."""
    z1, z0 = 11.616 + le.X_LINE, 1.4 * 11.616 + le.X0_LINE
    zt = .9 * .12 * 132 ** 2 / 63
    zz = z0 * zt / (z0 + zt)
    return 3 * 132e3 / S3 / (2 * z1 + zz) * zz / z0


def steps() -> None:
    # trace: LL at the end of section 3 of WS1, 900 MVA, coupler open
    z = complex(0, le.x_bus(900) * le.ZB33) + le.z_cable("WS1", 3)
    i = 33e3 / 2 / abs(z)
    hv = i * 2 / S3 / 4
    tf, ti, th = le.t("feeder", i), le.t("incomer", i), le.t("hv", hv)
    say("trace", z=abs(z), i=i, hv=hv, m=i / 500, tf=tf, ti=ti, th=th, m1=ti - tf, m2=th - ti,
        clear=tf + .06, sec=i / 600, lo=tf - .03 - .01 * tf, hi=tf + .03 + .01 * tf,
        screen=i * math.sqrt(tf + .06) / 143, back=i * math.sqrt(ti + .06) / 94)
    # PVF2 with blanks: three units
    load = ka(16.5, 33, .95)
    fmin = le.ik_far("PVF2", 900) * S3 / 2
    head = le.ik_bus(1500) + le.i_conv(8)
    say("PVF2", load=load, lo=1.2 * load, hi=fmin / 1.5, fmin=fmin, head=head, t=pr.trip_time(head, 400, .1),
        ti=le.t("incomer", le.ik_bus(1500)), margin=le.t("incomer", le.ik_bus(1500)) - pr.trip_time(head, 400, .1),
        cap=1.2 * 7.23, t500=pr.trip_time(head, 500, .1),
        m500=le.t("incomer", le.ik_bus(1500)) - pr.trip_time(head, 500, .1))
    rg = pr.grid_resistance(80, 2500, 1200)
    v = .3 * 3000 * rg
    vt = .116 / math.sqrt(.3) * (1000 + 1.5 * 1000)
    say("small site", r=math.sqrt(2500 / math.pi), rg=rg, soil=900, gpr=v, touch=vt, pct=100 * vt / v)


def exercises() -> None:
    x = 100 / 1200 + 10 * .4 / 132 ** 2 * 100 + .12 * 100 / 80
    say("6", x=x, i3=ka(100, 33) / x, i2=ka(100, 33) / x * S3 / 2)
    say("7", one=1.1 * ka(6.2, 33), five=5.5 * ka(6.2, 33))
    e33 = 33e3 / S3
    ic = 3 * W * .25e-6 * 30 * e33
    say("8", ic=ic, r=e33 / 400, ratio=400 / ic)
    e20 = 20e3 / S3
    say("9", r=e20 / 300, i=e20 / (e20 / 300 + 100), rmax=e20 / 30 - e20 / 300)
    rl = .0184 * 300 / 2.5
    say("10", rl=rl, v=2 * 16000 / 800 * (4 + rl + .1))
    say("11", tau=10 / W * 1e3, kappa=1.02 + .98 * math.exp(-.3), peak=(1.02 + .98 * math.exp(-.3)) * S3 / S3 * math.sqrt(2) * 8)
    ld = ka(18.6, 33, .95)
    say("12", load=ld, lo=1.2 * ld, hi=3600 / 1.5)
    tf = pr.trip_time(5000, 600, .15)
    f = pr.trip_time(4500, 1800, 1)
    say("13", t=tf, need=(tf + .3) / f, f=f)
    say("15", t=(143 * 25 / 8000) ** 2)
    say("16", lo=.08 + .25, hi=.75 - .25)
    m, p = (350 / 277) ** 2, (200 / 277) ** 2
    say("17", cold=40 * math.log(m / (m - 1)), warm=40 * math.log((m - p) / (m - 1)))
    say("18", v=20000 / 1500 * (4 + 3), set=1.2 * 20000 / 1500 * 7)
    say("19", n=750 / le.i_conv(1))
    a, b = 4.0, 4 * .92 * .98
    say("20", d=a - b, limit=.2 + .3 * (a + b) / 2, flat=.2 / (1 - .92 * .98))
    say("21", z=25 * .42, z1=.8 * 25 * .42, pct=100 * 2 / (25 * .42))
    d = 360 * 50 * 1.5e-3 / 2
    say("22", deg=d, a=2 * 600 * math.sin(math.radians(d) / 2))
    say("23", need=48 + 15 + 50, all=20 + 120 + 60)
    say("24", deg=360 * .3 * .8, env=.85 * (.6 - .15) / 1.35)
    zt = complex(24.49e-3 * .25, 24.49e-3 * math.sqrt(1 - .0625))
    r = .0181 / 2.5 * (1 + .00393 * 50) * 90
    say("25", a=230 / abs(zt + r), need=200)
    say("26", lo=1.5 * 14.5, back=23 * 14.5)
    say("27", r=math.sqrt(24000 / math.pi), rg=pr.grid_resistance(80, 24000, 4000))
    rg = pr.grid_resistance(80, 24000, 4000)
    say("28", gpr=.35 * 5000 * rg, touch=.116 / math.sqrt(.4) * (1000 + 3000))
    n = 3 * math.pi * .6 ** 2
    say("29", n=n, life=n * 20 * 25, d=pr.rolling_sphere_r(15, 30), at6=pr.rolling_sphere_r(15, 30) - pr.rolling_sphere_r(6, 30))
    say("30", kv=330 + 2 * 1200 * 20 / 300, margin=650 / (330 + 160), lead=1.5 + 10 * .4)
    say("31", e=2.0, m=.455 * math.sqrt(2 / 1.2))
    say("32", q=100 * .03 * 3 / 2, w=100 * .03 * 3 / 2 * .25)
    say("33", n=2400 * .8e-3, p=100 * math.exp(-2400 * .8e-3))
    ih = le.ik_bus(1500) * S3 / 2
    say("34", inc=le.t("incomer", ih), naive=le.t("hv", ih / 4) - le.t("incomer", ih),
        real=le.t("hv", ih * 2 / S3 / 4) - le.t("incomer", ih))
    say("synch", deg=360 * .2 * .06, slip05=360 * .5 * .06)
    say("35", relay=.262, open=.262 + .002 + .058)


def main() -> None:
    OUT.clear()
    self_tests()
    steps()
    exercises()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
