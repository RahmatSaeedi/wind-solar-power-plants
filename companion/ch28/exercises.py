"""Chapter 28: answers of the exercises, step examples and sheet GS-001.

    python -m companion.ch28.exercises
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch17 import sources as s17
from companion.ch18 import lessons as l18
from companion.ch26 import lessons as l26
from companion.ch28 import lessons as L
from companion.ch28 import network as nw
from companion.ch28.common import EXPECTED
from companion.ch28.network import Plant
from plantp import gridstudy as gs

S3 = math.sqrt(3)
OUT: list[str] = []


def say(key: str, **kw) -> None:
    OUT.append(key + ": " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def q_needed_by_hand(p: float = 100.0, q: float = 32.87, v33: float = 1.05) -> dict:
    """Reactive power of the units for (p, q) at the connection point: I^2 X
    of every part, without a load flow."""
    s2 = (p * p + q * q) / 1e4
    line = 100 * s2 * 2.824 / 174.24 - 0.35
    hv = math.hypot(p, q + line) / 100
    mains = 100 * hv ** 2 / 2 * 0.1905
    unit_q = (q + line + mains) / 22
    unit = 22 * 100 * ((p / 22 / 100) ** 2 + (unit_q / 100) ** 2) / v33 ** 2 * 0.06 * 100 / 5.5
    mag = 0.002 * 126 + 12 * 0.012 * 5.5 + 10 * 0.008 * 5.5
    return dict(line=line, mains=mains, unit=unit, mag=mag, cable=-1.4,
                total=q + line + mains + unit + mag - 1.4)


def examples() -> None:
    h = q_needed_by_hand()
    say("int 1", **h, each=h["total"] / 22, share=h["total"] / 121)
    # int 2: one transformer, power factor 0.98
    k = math.tan(math.acos(0.98))
    a, b, c = 1 + k * k, 2 * k * 7.5, 7.5 ** 2 - 63 ** 2
    p = (-b + math.sqrt(b * b - 4 * a * c)) / 2 / a
    e = l18.export()
    x = float(np.clip(e - (p - .5), 0, None).sum())
    lo, hi = .3, 1.0
    net = Plant(coupler=True, out=("T1",))
    for _ in range(14):
        m, q = (lo + hi) / 2, 0.0
        for _ in range(6):
            r = net.solve({"wind": 5 * m, "pv": 5 * m}, {"wind": q, "pv": q})
            q += (r["poc"].real * k - r["poc"].imag) / 22
        lo, hi = (m, hi) if abs(r["fl"][2]["s_ji"]) * 100 <= 63 else (lo, m)
    say("int 2", k=k, p33=p, poc=p - .5, model=r["poc"].real, year=x, mwh=x * .5 * .02)
    # int 3: under-voltage limit 0.90 instead of 0.85
    load = s17.regional()["total"]
    ok = e > 1
    r = (load - e) / e.clip(1e-6)
    for v in (.85, .90):
        say(f"int 3 limit {v}", hi=1 / v ** 2 - 1, hours=int((ok & (r >= 1 / 1.21 - 1) & (r <= 1 / v ** 2 - 1)).sum()))


def sheet() -> None:
    z = gs.thevenin(1000, 10)
    say("sheet grid", z=abs(z), r=z.real, x=z.imag, ohm=abs(z) * 174.24, ka=1000 / S3 / 132)
    x = .1 + .0162 + .1905
    say("sheet fault", x=x, hand=1.75 / x, model=l26.ik_bus(1000) / 1e3, mva=100 / x)
    zg = z * 174.24
    zl = complex(.847, 2.824)
    ir = 132e3 / S3 / abs(zg + .5 * zl + 2)
    say("sheet relay", grid=ir, ratio=ir / 582, r=2 * (1 + ir / 582), z=abs(.5 * zl + 2 * (1 + ir / 582)))
    say("sheet loop", ki=1000.0, same=900 / 1000)
    say("sheet neighbours", wscr=gs.wscr([1000, 1000, 730], [100, 80, 60]))
    say("sheet frt", hand=.2 + z.imag * 1.21 * 1.1)
    p = Plant(1000).solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0})
    say("sheet corner", bus=p["v"][2], poc=p["v"][0])
    t, r = L.auto_tap({"wind": 5.0, "pv": 4.2}, {"wind": 0.0, "pv": 0.0}, .95, 1000)
    say("sheet corner low", tap=100 * t, bus=r["v"][2], before=Plant(1000).solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0}, .95)["v"][2])


def exercises() -> None:
    z = gs.thevenin(1200, 7)
    say("10", z=abs(z), r=z.real, x=z.imag, ohm=abs(z) * 174.24, ka=1200 / S3 / 132)
    z = gs.thevenin(300, 6)
    b, c = 1 + 2 * z.real, abs(z) ** 2
    g = 1 - b + c
    say("11", r=z.real, x=z.imag, b=b, c=c, g=g, dg=4 - 2 * b, v1=1 - g / (4 - 2 * b),
        exact=math.sqrt((b + math.sqrt(b * b - 4 * c)) / 2))
    i = 5e6 / S3 / 33e3
    say("12", share=14 / 27, r=.3 * 14 / 27, i=3 * i, kw=3 * (3 * i) ** 2 * .3 * 14 / 27 / 1e3, check=3 * i * i * .1 * 14 / 1e3)
    say("13", t=1 - .915, steps=(1 - .915) / .0125)
    w, s = math.sqrt((5.5 * 1.05) ** 2 - 25), math.sqrt((5.5 * 1.05) ** 2 - 4.2 ** 2)
    say("14", wind=w, pv=s, total=12 * w + 10 * s, maker=22 * 1.815)
    kw = 3 * 437.4 ** 2 * .847 / 1e3
    say("15", kw=kw, mwh=kw * 1.553)
    x = 100 / 1500 + .0162 + .1 * 100 / 63
    say("16", x=x, ka=1.1 * 1.75 / x + 1.164)
    say("17", z=abs(complex(.4235 + 7.16, 1.412)))
    say("18", event=22674 / 12, year=22674 / 12 * .02)
    say("19", x=.06615 * 1.21, u=.2 + .06615 * 1.21 * 1.1)
    say("20", rocof=300 * 50 / 2 / 4 / 5000, mw=.4 / 2 * 110)
    say("21", gain=900 / 450, ki=450)
    say("22", a=math.sqrt(60 / 50), b=math.sqrt(60 / 40))
    say("23", pair=.005 ** 2 * 8760, blind=.005 ** 2 * 1482, one=.005 * 8760)
    say("24", over=1.5 * .4)
    say("25", wscr=gs.wscr([1000, 1000], [100, 50]), third=gs.wscr([1000, 1000, 1000], [100, 50, 50]))
    say("26", di=gs.phase_jump_current(15, .2))
    # self-tests
    say("self", unit_x=.06 * 100 / 5.5, eq3=14 / 27, v44=math.sqrt(40 / 44), jump10=gs.phase_jump_current(10, .15),
        frt10=.2 + .1326 * 1.0, two99=.01 ** 2 * 8760, tap90=(1 - .885) / .0125, margin02=2 * .2, ku=190 * .07)
    r = Plant(900).solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0}, .90)
    t, a = L.auto_tap({"wind": 5.0, "pv": 4.2}, {"wind": 0.0, "pv": 0.0}, .90)
    say("source 0.90", bus=r["v"][2], tap=100 * t, after=a["v"][2], cur=max(a["cur"].values()))
    r = Plant().solve({"wind": 5, "pv": 4.2}, {"wind": 1.2, "pv": 1.2})
    say("check of the hand budget", units=26.4, poc=r["poc"].imag)


def main() -> None:
    OUT.clear()
    for f in (examples, sheet, exercises):
        OUT.append(f"# {f.__name__}")
        f()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
