"""Chapter 19 (rewrite): numbers of the answers to the exercises, the
half-done example and the self-tests.

    python -m companion.ch19.exercises        -> expected/exercises.txt
"""
from __future__ import annotations

import math

from scipy.stats import binom, norm

from companion.ch19 import lessons as le
from companion.ch19.common import emit
from companion.ch19.examples_p import lcos
from plantp import storage as st

ETA = le.ETA


def pulse_v(i: float, soc: float, t: float) -> float:
    """Terminal voltage t seconds after a current step from rest."""
    c = le.C
    return float(st.ocv(soc)) - i * c.r0 - i * c.r1 * (1 - math.exp(-t / (c.r1 * c.c1)))


def chain_inf(p: float) -> float:
    return 1 + 2 * p / (1 - p)


def silent(lam: float, t_yr: float, beta: float = 0.0) -> tuple[float, float]:
    """Mean unavailability of one detector and of a pair (1 of 2) with a
    share beta of common failures."""
    one = lam * t_yr / 2
    return one, (lam * t_yr) ** 2 / 3 + beta * one


def bases(dis_ac: float, nominal: float = 40.13) -> tuple[float, float, float]:
    dc = dis_ac / ETA
    return dis_ac / nominal, dc / nominal, dc / (0.8 * nominal)


def main() -> None:
    o = []
    a = o.append
    e = 280 * 3.2 / 1000
    a(f"9 cell {e:.3f} kWh; series {int(1500 / 3.6)}; rack {416 * e:.1f} kWh; racks for 30 MWh"
      f" {30000 / (416 * e):.1f}")
    a(f"10 {30 / 120:.2f} C; {0.8 * 4:.1f} h in the window")
    a(f"11 at once {pulse_v(100, .5, 0):.3f} V; 60 s {pulse_v(100, .5, 60):.3f};"
      f" long {pulse_v(100, .5, 1e4):.3f}")
    rt = .97 * .975 ** 2 * .995 ** 2
    a(f"12 round trip {100 * rt:.1f} %; one way {100 * math.sqrt(rt):.1f} %")
    a(f"13 {100 * .1 * 720 / 314:.1f} %")
    a(f"14 {3 / (10 * float(st.ocv_slope(.2))):.1f} % at 20 %;"
      f" {3 / (10 * float(st.ocv_slope(.1))):.2f} % at 10 %")
    a(f"15 {100 * float(st.calendar_fade(5, 25, .5)):.2f} %, {100 * float(st.calendar_fade(5, 35, .5)):.2f} %;"
      f" factor {float(st.calendar_fade(5, 35, .5) / st.calendar_fade(5, 25, .5)):.2f}")
    n6 = 4000 * .6 ** -1.3
    a(f"16 N(60 %) {n6:.0f}; {100 * .2 * 365 / n6:.2f} %/yr")
    a(f"17 {1000 * .110 / 314:.3f} mohm; {100 * (.110 / 314 / .293e-3 - 1):.0f} % above")
    a(f"18 new {10 * 1352 / .108 / 1000:.0f} kA; cells x1.8"
      f" {10 * 1352 / (416 * .25e-3 * 1.8 + .004) / 1000:.0f} kA")
    a(f"19 {1400 / 10:.0f} ohm, tau {140 * .03:.1f} s, {.5 * .03 * 1400 ** 2 / 1000:.1f} kJ,"
      f" {1400 * 10 / 1000:.0f} kW; 5 tau {5 * 4.2:.0f} s, left {1400 * math.exp(-5):.1f} V")
    a(f"20 {1498 / 50e3 * 1000:.0f} mA")
    i = le.current(le.P_DIS / 2, .5)
    a(f"21 half power {i:.1f} A, {le.box_heat(i, 1):.1f} kW against"
      f" {le.box_heat(le.current(le.P_DIS, .5), 1):.1f}")
    q = le.hottest()["evening"]["sum"]
    a(f"22 net {q:.0f} - 100 = {q - 100:.0f} kW; end rise {(q - 100) / 1.5:.1f} K")
    a(f"23 {40 / (.8 * ETA * (1 - .018 * 12)):.1f} MWh")
    a(f"24 new {le.usable(60, 1):.1f}; health {35 / le.usable(60, 1):.3f};"
      f" {le.short_year(60, 35, .02):.1f} y")
    a("25 " + ", ".join(f"{x:.0f}" for x in bases(8000)))
    for ph in (60, 50):
        a(f"26 high {ph}: {ph - 30 / .86 - 20:.1f} u/MWh")
    a(f"27 accept {binom.pmf(0, 80, .01):.3f}; one cell in the sample {100 * 80 / 5000:.1f} %")
    a(f"28 p 0.4 {le.chain(.4):.2f}; p 0.8 {le.chain(.8):.2f} (long row {chain_inf(.8):.0f})")
    for b in (0, .05):
        u = silent(.02, .5, b)
        a(f"29 beta {b}: one {100 * u[0]:.2f} %, pair {100 * u[1]:.4f} %")
    a(f"30 {5 / (10 * float(st.ocv_slope(.78))):.1f} %-points")
    a(f"31 sd {.01 * 35.11:.2f}; below {norm.cdf((35.11 - 34.9) / .3511):.2f}")
    v = le.P_DIS * 1e6 / le.N / le.current(le.P_DIS, .1, 1.8)
    n = next(k for k in range(300, 417) if le.series_voltage(k) >= 1150)
    a(f"37 {v:.3f} V a cell: first guess {math.ceil(1150 / v)}; with the same racks {n}"
      f" ({le.series_voltage(n - 1):.0f} V with {n - 1}) to {int(1500 / 3.6)} cells")
    a(f"38 T <= {2 * .01 / .05:.2f} yr = {12 * 2 * .01 / .05:.1f} months")
    a(f"39 {1.5 * 30:.0f} kW a container, {8 * 1.5 * 30:.0f} kW")
    a("41 " + ", ".join(f"s {s}: {(4 * 6.1 + 3 * s) * (2 * 2.4 + s):.0f} m2" for s in (1.5, 3, 6)))
    a(f"42 {49 * 24 / 2:.0f} mA; {415 * .049 * 24 * 3.3 / 1000:.1f} kWh a day a rack")
    a(f"43 energy to end of life, depth 50 against 80 %: {(.5 / .8) ** -.3:.2f};"
      f" same daily energy: battery {.8 / .5:.1f} times larger")
    a(f"44 p = {(3 - 1) / (3 + 1):.2f}")
    x, y = (lcos(*o_, rate=le.RATE)[0] for o_ in ((12500., .025, .85, .025),
                                                  (14000., .020, .88, .018)))
    a(f"45 X {x:.1f} -> {x + 35 / .85:.1f}, Y {y:.1f} -> {y + 35 / .88:.1f}; equal at"
      f" {(y - x) / (1 / .85 - 1 / .88):.1f} u/MWh")
    a("-- half-done example: 30 MWh system, 12 MW, need 18 MWh")
    a(f"new {le.usable(30, 1):.2f}; health {18 / le.usable(30, 1):.3f};"
      f" {le.short_year(30, 18, .02):.1f} y; oversize for year 15"
      f" {18 / (.8 * ETA * .7):.1f} MWh; DC {12 / le.PATH:.2f} MW, {12 / le.PATH / 30:.2f} C")
    a("-- self-tests")
    a(f"LFP mass for 280 Ah: {280 / .170 / 1000:.2f} kg")
    a(f"628 A pulse at once: {pulse_v(628, .5, 0):.3f} V, heat {628 ** 2 * 4e-4:.0f} W")
    a(f"three stages 95 x 97 x 97 x 99 %: {95 * .97 * .97 * .99:.1f} %")
    a(f"offset 0.02 A, one week: {100 * .02 * 168 / 314:.2f} %")
    a(f"calendar 4 y at 25 C, 50 %: {100 * float(st.calendar_fade(4, 25, .5)):.1f} %")
    a(f"PCS floor 1,000 V / 2.5 V: {1000 / 2.5:.0f} cells")
    a(f"dev 36.0 MWh of 40.13: {100 * 36 / 40.13:.1f} %")
    a(f"accept 125/1 at 0.5 %: {binom.cdf(1, 125, .005):.3f}")
    emit("exercises", o)


if __name__ == "__main__":
    main()
