"""Chapter 20 (rewrite): numbers of the answers to the exercises, of the
step-by-step examples and of the sheet CTL-001.

    python -m companion.ch20.exercises        -> expected/exercises.txt
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch20 import examples_a as ea
from companion.ch20 import lab_e
from companion.ch20 import lessons as le
from companion.ch20.common import emit
from plantp import control as ct

ETA, OUT = le.ETA, []


def say(name: str, **kw) -> None:
    OUT.append(f"{name}: " + " ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                                      for k, v in kw.items()))


def offered_year(mw: float, hours: float, w0: int, w1: int, mode: str) -> dict:
    """lab_e.run_year with another daily window; the module's own window
    is put back afterwards."""
    old = lab_e.W0, lab_e.W1
    lab_e.W0, lab_e.W1 = w0, w1
    try:
        return lab_e.run_year(mode, mw=mw, hours=hours)
    finally:
        lab_e.W0, lab_e.W1 = old


def sheet() -> None:
    tau, d = 2.4, 0.60
    w, z = le.zeta(1.5, .8, tau)
    wc, lim = le.delay_limit(1.5, .8, tau)
    y = ea.delayed_loop(1.5, .8, tau, d)
    say("sheet loop as is", wn=w, zeta=z, limit=lim, share=d / lim, over=(y.max() - 1) * 100)
    for kp, ki in ((1.0, .5), (1.2, .6), (0.9, .45)):
        w, z = le.zeta(kp, ki, tau)
        wc, lim = le.delay_limit(kp, ki, tau)
        y = ea.delayed_loop(kp, ki, tau, d)
        t90 = float(np.argmax(y > .9) * .05)
        say(f"sheet loop {kp}/{ki}", wn=w, zeta=z, limit=lim, share=d / lim,
            over=max(0., (y.max() - 1) * 100), t90=t90)
    R = 35 / (100 / 60)
    for r in (8., 10.):
        say(f"sheet cloud 35 MW in 100 s, limit {r}", R=R, p=35 * (1 - r / R),
            e=.5 * 35 ** 2 * (1 / r - 1 / R) / 60)
    say("sheet holdable limit with 20 and 12 MW", r20=R * (1 - 20 / 35), r12=R * (1 - 12 / 35))
    fl = 4 + 8 * 1.5 / ETA
    say("sheet floor", floor=fl, share=(fl - 4) / 32, recharge=8 * 1.5 / ETA ** 2,
        min20=8 * 1.5 / ETA ** 2 / 20 * 60)
    say("sheet battery Q while 8 and 20 MW", q8=math.sqrt(20 ** 2 - 8 ** 2),
        q20=math.sqrt(20 ** 2 - 20 ** 2))
    say("sheet island 24 h", floor300=4 + 7.2 / ETA)
    act, fc, cap, price = le.base()
    room = [cap[t] - act[t] for t in range(8760) if 17 <= t % 24 < 21]
    none = lab_e.run_year("none")
    say("sheet export room in window", least=float(min(room)))
    for m in ("controller", "plan"):
        o = offered_year(8., 1.5, 17, 21, m)
        c = none["rev"] - o["rev"]
        say(f"sheet year {m}", held=o["held"], window=o["window"],
            share=o["held"] / o["window"] * 100, cost=c / 1e3,
            per=c / (o["window"] * 8), alarms=o["alarms"])


def steps() -> None:
    e, tot = 30.0, 0.0
    ch = min(16, 20, (36 - e) / ETA)
    say("int1 h12", charge=ch, curt=16 - ch)
    fl = 3 + 8 / .92
    say("int2", floor=fl, left=12 - 4, sell=(27 - fl) * .92, hours=(27 - fl) * .92 / 8,
        recharge=8 / .92 ** 2, hours12=8 / .92 ** 2 / 12)
    w, z = le.zeta(3., 1., 4.)
    wc, lim = le.delay_limit(3., 1., 4.)
    y = ea.delayed_loop(3., 1., 4., .35)
    say("int3", wn=w, zeta=z, limit=lim, quarter=lim / 4, over=(y.max() - 1) * 100)


def answers() -> None:
    say("p only with losses", y=.97 * 2 / (1 + .97 * 2))
    w, z = le.zeta(2., 1., 3.)
    say("loop tau 3", wn=w, zeta=z)
    say("ki for zeta 1", ki=2 ** 2 / (4 * 2))
    say("hour", charge=8 / ETA, curt=23 - 8 / ETA)
    say("cloud 24 MW in 90 s", p=24 * (1 - 6 / 16), e=.5 * 576 * (1 / 6 - 1 / 16) / 60)
    say("Q", poc=70 * math.tan(math.acos(.95)), unit=math.sqrt(5.5 ** 2 - 25))
    v = .03 / (1 + .1096 * .33 / .04)
    say("voltage droop 1.03", v=v, q=-33 * v / .04)
    say("floor 12 MW 45 min", floor=4 + 9 / ETA, top=36 - 9 * ETA)
    say("step", dis=(14 - 4 - 5 / ETA) * ETA)
    say("droop", a=float(ct.droop_power(-.3, 110, .04, .02)),
        b=float(ct.droop_power(.15, 110, .04, .02)))
    say("inertia", p=2 * 6 * 20 * .5 / 50)
    say("island 220 kW", e=5.28 / ETA, floor=4 + 5.28 / ETA, h20=16 * ETA / .22)
    say("sync .15", cycle=1 / .15, win=20 / 360 / .15)
    P = np.array([20., 60., 30., 70.])
    big = np.full(4, 50.)
    for n, f in (("free", None), ("floor", np.array([0, 10., 0, 0]))):
        val, _, _ = ct.dp_schedule(P, big, big, 20., 0., 20., 0, 1.0, wear=0.0,
                                   floor=f, e_end=0.0)
        say(f"dp {n}", value=float(val))
    say("quantile", q=15 / 55)
    say("evidence", held=(1460 - 24) / 1460 * 100)
    say("forecast error covered, triple penalties", net=3 * 387.87 - 86.83 - 93.19)
    say("margin 40/45", gain=45 - 40 / .86)
    say("self tests", floor10=4 + 5 / ETA, floor200=4 + 4.8 / ETA, big80=min(20., 24.9),
        q101=33 * .01 / .04, calls=(36 - 4) * ETA / 5, calls_after_floor=(36 - 4) * ETA)


def main() -> None:
    OUT.clear()
    for f in (sheet, steps, answers):
        f()
    emit("exercises", OUT)


if __name__ == "__main__":
    main()
