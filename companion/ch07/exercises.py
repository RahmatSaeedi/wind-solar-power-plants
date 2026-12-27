"""Chapter 7 (rewrite of 2026-12): answers of the exercises and self-tests.

    python -m companion.ch07.exercises
"""
from __future__ import annotations

import math

from companion.ch07.common import EXPECTED
from companion.ch07.lessons import S3, W, neutral, q_of

OUT: list[str] = []


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def line(p, v, pf):
    return p / (S3 * v * pf)


def exercises() -> None:
    say("2", total=60 * 2 * math.cos(math.radians(60)))
    say("3", I60=5 * 50 / 60)
    say("9", V=155.6 / math.sqrt(2), f=377 / 2 / math.pi,
        v0=155.6 * math.sin(math.radians(40)))
    say("10", I=30 * math.sqrt(.2), mean=6)
    z = math.hypot(12, 5)
    say("11", I=230 / z, phi=math.degrees(math.atan2(5, 12)),
        P=(230 / z) ** 2 * 12, Q=(230 / z) ** 2 * 5)
    i = line(15e6, 33e3, 1)
    say("12", I=i, dV=.125 * 2.2 * 15e6 / 33e3,
        pct=100 * .125 * 2.2 * 15e6 / 33e3 ** 2,
        loss_kW=3 * .275 * i * i / 1e3)
    ic = 33e3 / S3 * W * .30e-6 * 10
    say("13", I=ic, Mvar=S3 * 33e3 * ic / 1e6)
    say("14", h=math.sqrt(400 / 8), f=50 * math.sqrt(50))
    say("15", n=33 / .4, hv=.06 * 33 ** 2 / 2.5, lv_mohm=.06 * .16 / 2.5e-3)
    say("16", star=400 / S3 / 20, Pstar=8, line=20 * S3, Pdelta=24)
    say("17", I=line(40e6, 33e3, .95), Q=q_of(40, .95), S=40 / .95)
    say("18", z=8 * .4 / 174.24, drop_pct=100 * .33 * 8 * .4 / 174.24)
    say("19", IN=math.sqrt(100 + 25 - 50),
        check=neutral((2.3, 1.15, 0), (0, 0, 0)))
    vl = 230 * S3
    say("20", V23=vl * 23 / 69, V46=vl * 46 / 69)
    s = 1 / (1 / 900 + .12 / 63)
    say("21", S=s, Ik=s / S3 / 33)
    q = q_of(90, .75) - q_of(90, .95)
    say("22", Qc=q, I1=line(90e3, 400, .75), I2=line(90e3, 400, .95))
    say("23", IN=120 * math.hypot(.3, .05),
        Iph=40 * math.sqrt(1 + .09 + .0025))
    say("24", E=6 * 20 + 12 * 80 + 6 * 40, LF=1320 / 24 / 80)
    for c in (8, 12, 20):
        say("34", Qc=c, h_off=math.sqrt(512 / (c + 1.51)),
            h_on=math.sqrt(512 / (c + 1.51 + 22 * .2)))
    say("28", full=.03 * 4800, fifth=.12 * 960)
    say("33", left=1.51 - .003 * 126)
    say("38", each=math.sqrt((.95 * 5.5) ** 2 - (100 / 22) ** 2),
        all=22 * math.sqrt((.95 * 5.5) ** 2 - (100 / 22) ** 2))
    say("40", form=math.pi / 2 / math.sqrt(2))


def self_tests() -> None:
    say("a drop 10 km", dV=2 * 494.3)
    say("transient 200/46", left=math.exp(-200 / 45.55))
    say("per phase 66 kW", I=line(66e3, 400, .95))
    say("pu 2.5 MVA", z=.06 * 100 / 2.5)
    s = 1 / (1 / 1500 + .12 / 126)
    say("fault 1500", S=s, Ik=s / S3 / 33)
    say("aux fault", Ik=.25 / .06 / S3 / .4)
    say("4 mm2", dV=11.9 * 2.5 / 4)
    say("pf thd 75", pf=1 / math.sqrt(1 + .5625))
    say("sheet 5 MVA", need=5 / .95)
    say("tx 2500", I=2500 / S3 / .4)
    say("eta 98", heat=5000 / .98 - 5000)
    say("qc to 1", dI=100 * (1 - .95), Q=q_of(180, .95))
    p = 57.0
    while p ** 2 + (q_of(p, .95) + .12 * 63 + .003 * 63) ** 2 < 63 ** 2:
        p += .001
    say("one 63 MVA", P=p, naive=63 * .95)
    say("qk sign test", right=neutral((2.3, 0, 0), (0, 2.3, 0)),
        wrong=neutral((2.3, 0, 0), (0, -2.3, 0)))
    say("copper 400", metal=3 / 4)
    say("triangle", b_heaters=20.7 + 6.3, c=26.4 - 6.3)


def main() -> None:
    exercises()
    self_tests()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8",
                                            newline="\n")
    print(text)


if __name__ == "__main__":
    main()
