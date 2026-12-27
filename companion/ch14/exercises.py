"""Numbers of the worked steps and the exercises of the rewritten chapter 14.

    python -m companion.ch14.exercises

Writes companion/ch14/expected/exercises.txt.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch14 import lessons as ls, sources as src
from companion.ch14.common import EXPECTED
from plantp import siting as st, solar

OUT: list[str] = []


def put(line: str) -> None:
    OUT.append(line)


def level(d: float, lw: float = 106.0) -> float:
    """Sound level of one turbine, hub 100 m, half sphere, 2 dB/km."""
    r = math.hypot(d, 100.0)
    return lw - 10 * math.log10(2 * math.pi * r * r) - 0.002 * r


def total(*levels: float) -> float:
    return 10 * math.log10(sum(10 ** (v / 10) for v in levels))


def added(d: float, ct: float = 0.36) -> float:
    return 1 / (1.5 + 0.8 * d / math.sqrt(ct))


def pitch(s: float) -> float:
    return 3.020 / (0.2652 - s)


def score(x: float, x0: float, x10: float) -> float:
    return 10 * min(max((x - x0) / (x10 - x0), 0), 1)


def steps() -> None:
    xy = ls.lay()["W2b"]
    t07 = xy[6]
    d = ls.dist_all(*t07)
    put("int-1 T07 " + str(tuple(map(float, t07))) + ": " + ", ".join(f"{k} {v:.0f}" for k, v in d.items()))
    s = float(ls.G.interp(st.slope_percent(src.terrain(), 50.0), [t07[0]], [t07[1]])[0])
    put(f"int-1 slope {s:.2f} %, pad long side downhill {30 * s / 100 * 45 ** 2 / 8:.0f} m3; to farm 1 edge"
        f" {4900 - t07[0]:.0f} m; alone at A {level(d['dwelling']):.1f}; hub seen {math.degrees(math.atan(100 / d['dwelling'])):.1f} deg;"
        f" bearing from A {math.degrees(math.atan2(t07[0] - 5600, t07[1] - 2200)) % 360:.0f}")
    el, az, days, step = ls.ec.sun_year(2.0)
    zh = float(ls.ec.z_at([ls.FARM_A])[0])
    m = st.flicker_minutes(ls.FARM_A, [tuple(p) for p in xy], 100.0, 75.0, el, az, step, z_house=zh,
                           z_turb=ls.ec.z_at(xy), max_dist=1500.0)
    per = np.bincount(days, weights=m, minlength=366)[1:]
    put(f"int-1 flicker at farmhouse A within 1500 m: {m.sum() / 60:.1f} h, days {np.flatnonzero(per)[[0, -1]] + 1 if per.any() else '-'}")
    house = (2800.0, 2700.0)
    near = math.dist(house, xy[2])
    rest = np.delete(xy, 2, axis=0)
    put(f"int-2 house {house}: T03 at {near:.0f} m, alone {level(near):.1f}, the other eleven {ls.noise(rest, house):.1f},"
        f" all {ls.noise(xy, house):.1f}; hub {math.degrees(math.atan(100 / near)):.1f} deg up, r {math.hypot(near, 100):.1f};"
        f" rotor radius {math.degrees(math.asin(75 / math.hypot(near, 100))):.1f} deg")
    zh = float(ls.ec.z_at([house])[0])
    m = st.flicker_minutes(house, [tuple(p) for p in xy], 100.0, 75.0, el, az, step, z_house=zh,
                           z_turb=ls.ec.z_at(xy), max_dist=1500.0)
    m1 = st.flicker_minutes(house, [tuple(xy[2])], 100.0, 75.0, el, az, step, z_house=zh,
                            z_turb=ls.ec.z_at(xy[[2]]), max_dist=1500.0)
    per = np.bincount(days, weights=m, minlength=366)[1:]
    put(f"int-2 flicker {m.sum() / 60:.0f} h (T03 alone {m1.sum() / 60:.0f}), worst day {per.max():.0f} min;"
        f" sun at bearing 90 deg on the equinox at {solar.sun_position(34.0, np.array([80]), np.array([6.0]))[0][0]:.1f} deg")
    for day in (80, 90, 100, 110):
        t = np.arange(4, 12, 1 / 60)
        e2, a2 = solar.sun_position(34.0, np.full(t.shape, day), t)
        k = int(np.argmin(np.abs(a2 - 90)))
        put(f"int-2 day {day}: due east at {e2[k]:.1f} deg")
    cost = 3 * 0.9 * 150 + 0.9 * 250
    gain = 2.46 * 70
    put(f"int-3 cost {cost:.0f} k u, gain {gain:.1f} k u/yr, payback {cost / gain:.1f} yr;"
        f" six turbines {197 / 2:.0f} GWh, share {2.46 / (197 / 2) * 100:.1f} %, wind {2.46 / (197 / 2) * 100 / 1.82:.1f} %")


def problems() -> None:
    put(f"slope: {100 * math.hypot(14 / 200, 4 / 200):.1f} %")
    c = math.cos(math.radians(50))
    put(f"degrees at 50: 500 m -> {500 * c:.0f} m; area x{1 / c:.2f}")
    ds = 2 * 50 / 500 * math.exp(-3 * 120 / 500)
    put(f"hill: {100 * ds:.1f} %, energy {160 * ds:.0f} %; ground {200 * 50 / 500:.0f} %")
    q = 25000 / 86400
    put(f"water: need {q:.2f} L/s; spare July {2.4 - 1.2 - 1.0:.1f}, Jan {3.1 - 1.2:.1f}")
    lim = math.sqrt(0.184 ** 2 - 0.15 ** 2)
    put(f"turbulence: added 5D {added(5):.3f}, total {math.hypot(0.15, added(5)):.3f}; limit {lim:.3f},"
        f" d {(1 / lim - 1.5) * 0.6 / 0.8:.1f}")
    i1 = 4000 / (math.sqrt(3) * 33)
    put(f"cable: one {i1:.0f} A, six {6 * i1:.0f}, most on 277 A {int(277 // i1)}, four {4 * i1:.0f}")
    put(f"pitch 4 % north {pitch(.04):.2f} m, {100 * (pitch(.04) / pitch(0) - 1):+.0f} %; 8 % south {pitch(-.08):.2f} m")
    put(f"pad 50x25 at 6 %: long {25 * .06 * 2500 / 8:.0f}, short {50 * .06 * 625 / 8:.0f} m3")
    a, b = level(700), level(1200)
    put(f"noise: 700 m {a:.1f}, 1200 m {b:.1f}, two+one {total(a, a, b):.1f}; quiet two {total(a - 2, a - 2, b):.1f}")
    put(f"flicker: hub {math.degrees(math.atan(100 / 500)):.1f} deg, radius {math.degrees(math.asin(75 / math.hypot(500, 100))):.1f}")
    put(f"score: {score(38, 45, 35):.0f}; project step W1 {2.85 / .3 * .5 + 3.56 * .5 / .7:.2f}, W2b {.84 / .3 * .5 + 3.99 * .5 / .7:.2f}")
    put(f"weights threshold: {1 + 0.65 / 3.4:.2f}")
    put(f"weighted length: {14 + 2 + 1.6 * 6.5:.1f}")
    put(f"three sources 38 35 35: {total(38, 35, 35):.1f}; first -2: {total(36, 35, 35):.1f}")
    put(f"one turbine 1500 m {level(1500):.1f}; hub at 600 m {math.degrees(math.atan(1 / 6)):.1f} deg")
    put(f"ice/tip 1 deg {175 / math.tan(math.radians(1)) / 1000:.1f} km; shift 3 steps {12.68 * 3 / 6:.1f} GWh")
    put(f"added at 8D total {math.hypot(.132, added(8)):.3f}; hill L 700 {20 * math.exp(-300 / 700):.1f} %")
    put(f"pad 4 % short {45 * .04 * 900 / 8:.0f}; GCR .5 {28.2 / .5 * 1.25:.1f} ha; strip 120 m {119 - 120 * .085:.1f} ha")
    put(f"road 120 m at 8 %: {120 / .08:.0f} m; raster diag {math.sqrt(2) * 2:.2f}; slope 30 m cells {2.4 / 60 * 100:.0f} %")
    # field edge: half step, wake hits
    put(f"half step: angle {math.degrees(math.atan(300 / 1200)):.1f} deg, distance {math.hypot(1200, 300):.0f} m,"
        f" wake radius {75 + .05 * math.hypot(1200, 300):.0f} m,"
        f" half window {math.degrees(math.asin((75 + .05 * 1237) / 1237)):.1f} deg (to the hub)")
    # small site: four turbines, one line, dwelling at the end of the row
    put(f"design: loss of 3.2 GWh at 70 u: {3.2 * 70:.0f} k u")


def more() -> None:
    put(f"path: straight {3.5 + 6 + 3.5:.1f}, round {2 * 1.5 * math.sqrt(2) + 2:.2f}")
    put(f"corridor: {(4200 + 3100) / 7061 - 1:.3f}; self-test {(3500 + 3800) / 7061 - 1:.3f}")
    put(f"station A {12 + 3 + 1.6 * 8:.1f}, B {15 + 2 + 1.6 * 6:.1f}")
    s = (score(215, 180, 240), score(14, 20, 10), score(9, 12, 8), score(42, 45, 35), score(12, 30, 0), score(2, 5, 0))
    put("option Z " + " ".join(f"{v:.1f}" for v in s) + f" = {sum(a * b for a, b in zip(s, (.3, .1, .1, .15, .15, .2))):.2f}")
    ice = 5 * math.pi * 375 ** 2 / 1e4
    put(f"grazing {8 / 500:.1%}, ice {ice:.0f} ha {ice / 500:.0%}")
    put(f"twelve equal {10 * math.log10(12):.1f} dB, distance x{math.sqrt(12):.2f}")
    put(f"tank {40 * 30} m3, filled at 0.9 L/s in {1200e3 / 0.9 / 86400:.0f} days")
    put(f"38+38 = {total(38, 38):.1f}; slope limit to south none; s=0.2: {pitch(.2) / pitch(0):.1f} x")
    put(f"degree circle area at 50: {math.cos(math.radians(50)):.2f}")
    put(f"half step angle at farther pairs: 900 m {math.degrees(math.atan(900 / 1200)):.0f} deg")


def main() -> None:
    steps()
    problems()
    more()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
