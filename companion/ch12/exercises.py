"""Chapter 12 (rewrite): answers of the self-tests, blank steps and exercises.

Every value is computed from the numbers printed in the question.
Run:  python -m companion.ch12.exercises
"""
from __future__ import annotations

import math

import numpy as np

GSC = 1361.0


def e_t(n: int) -> float:
    b = math.radians(360 * (n - 81) / 364)
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


def noon(lon: float, zone: float, et: float) -> float:
    """Clock time (h) of solar noon."""
    return 12 - (4 * (lon - 15 * zone) + et) / 60


def g0n(n: int) -> float:
    return GSC * (1 + 0.033 * math.cos(math.radians(360 * n / 365)))


def cosz(lat: float, dec: float, ha: float) -> float:
    a, d, h = map(math.radians, (lat, dec, ha))
    return math.sin(a) * math.sin(d) + math.cos(a) * math.cos(d) * math.cos(h)


def h0(lat: float, dec: float, n: int) -> float:
    a, d = math.radians(lat), math.radians(dec)
    ws = math.acos(-math.tan(a) * math.tan(d))
    return 24 / math.pi * g0n(n) / 1e3 * (
        math.cos(a) * math.cos(d) * math.sin(ws) + ws * math.sin(a) * math.sin(d))


def erbs(k: float) -> float:
    if k <= 0.22:
        return 1 - 0.09 * k
    if k <= 0.80:
        return (0.9511 - 0.1604 * k + 4.388 * k**2 - 16.638 * k**3
                + 12.336 * k**4)
    return 0.165


def sky(tilt: float) -> float:
    return (1 + math.cos(math.radians(tilt))) / 2


def limits(mu: float, g: float) -> tuple[float, float]:
    x = g * mu**1.2
    return 1.2 * x + 50, 1.5 * x + 100


def rss(*u: float) -> float:
    return math.sqrt(sum(x * x for x in u))


def p90(p50: float, u_pct: float) -> float:
    return p50 * (1 - 1.28 * u_pct / 100)


def errors(e) -> tuple[float, float]:
    e = np.asarray(e, float)
    return float(e.mean()), float(np.sqrt((e**2).mean()))


def results() -> dict:
    r: dict = {}
    # self-tests
    r["A1.3"] = noon(66, 4.5, 0)
    r["A2.3"] = cosz(34, 23.44, 15 * (13.5 - 1.92 / 60 - 12))
    r["A3.2"] = 24 / math.pi
    r["A3.3"] = 300 / (1400 * 0.40)
    r["A4.3"] = erbs(0.20) * 150
    r["A5.3"] = 1098 * 0.5 * math.exp(-0.057 / 0.5)
    r["A6.1"] = sky(60)
    r["A8.3"] = math.sqrt(100 + 100 - 100)
    r["A9.3"] = 1 / math.sin(math.radians(30))
    r["B3.2"] = (650 * 0.80 + 120, 700 / (650 * 0.80 + 120))
    r["B4.1"] = math.degrees(math.atan(6 / 80))
    r["B5.1"] = 6120 / 10.2
    r["B6.1"] = 0.3 * 9 / 2
    r["B8.2"] = rss(1.2, 0.5, 0.3, 0.4, 0.3, 0.3, 0.4)
    r["C1.2"] = limits(0.30, 1400)[0]
    r["C2.2"] = ((9.10 + 15.50) / 2 - 12.20) * 60
    k12 = 0.788 + 2 / 3 * (0.804 - 0.788)
    r["C3.1"] = (k12, k12 * 1284)
    r["C6.2"] = 2050 * 2142 / 2100
    r["C7.2"] = p90(2000, 4)
    r["C9.1"] = 840 / 20
    r["D1.2"] = 0.83 * 3
    r["E1.1"] = 0.80 / 0.96
    r["E2.1"] = 1 - 0.91 / 0.98
    # blank steps of int-2
    m = 3.5 / math.sqrt(20)
    uc = rss(2.5, 1.0, 2.0, m)
    p50 = 2105 * 2038 / 2080
    u1 = rss(uc, 3.5)
    r["int2"] = (m, uc, p50, p90(p50, uc), u1, p90(p50, u1))
    # exercises
    r["7"] = noon(63, 4.5, e_t(42))
    c8 = cosz(34, -23.45, 0)
    r["8"] = (c8, g0n(355), 480 / (g0n(355) * c8))
    r["9"] = (g0n(80), h0(34, 0, 80))
    r["10"] = (640 * 0.80 + 140, 620 / (640 * 0.80 + 140))
    k = 400 / (1367 * 0.65)
    r["11"] = (k, erbs(k), erbs(k) * 400, 400 * (1 - erbs(k)) / 0.65)
    r["12"] = (700 * 0.95, 110 * sky(40), 0.25 * 560 * (1 - sky(40)))
    r["13"] = (math.degrees(math.atan(12 / 90)), 12 / math.tan(math.radians(5)))
    r["14"] = (6300 / 9.00, 6300 / 8.935)
    r["15"] = (3 * 4380 / 1000, 3 * 4380 / 1000 / 1947 * 100)
    r["16"] = (0.2 * 13, 0.2 * 13 / 2)
    us = rss(1.0, 0.6)
    r["17"] = (us, rss(us, 2.5), rss(us, 2.5 / math.sqrt(30)),
               rss(us, 2.5 / math.sqrt(365)))
    r["18"] = limits(0.60, 1400)
    r["19"] = ((7.10 + 16.30) / 2 - 12.05) * 60
    r["20"] = (0.66 * 1100, (560 + 740) / 2)
    r["21"] = errors([30, -20, 50, -10, 20])
    lt = 1820 * 1851 / 1790
    u22 = rss(3.2, 3.0)
    r["22"] = (lt, p90(lt, 3.2), u22, p90(lt, u22))
    side = math.sqrt(350_000)
    r["23"] = (side, side / 8, 20 * 60 / (side / 8))
    r["24"] = 0.83 * 0.95
    r["25"] = 1 - 0.935 * 0.985
    r["34"] = (sky(10), 1 - sky(10))
    slope = 210.0                              # W/m2 per hour near 400
    r["35"] = (0.03 * 400 / slope * 60, 0.03 * 400 / slope * 60 / 2)
    r["36"] = (rss(2.0, 1.0, 1.5, 0.6),
               math.sqrt(4 + 1 + 2.25 + 0.36 + 2 * 0.5 * 2.0 * 1.5))
    r["37"] = (2.66 / 0.5) ** 2
    r["38"] = (20 * 0.1, 0.9**20)
    high = 90 - 34 - 23.45                     # sun at noon, 21 December
    c0 = math.sin(math.radians(high))
    c25 = math.sin(math.radians(high + 25))
    r["39"] = (100 * (349.9 / 231.6 - 1), 100 * (90.7 / 98.2 - 1), c0, c25, c0 / c25)
    return r


if __name__ == "__main__":
    for key, v in results().items():
        v = v if isinstance(v, tuple) else (v,)
        print(f"{key:5s}", "  ".join(f"{x:.4g}" for x in v))
