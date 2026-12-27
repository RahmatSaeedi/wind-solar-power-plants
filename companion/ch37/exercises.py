"""Chapter 37 (rewrite): answers of the step examples, the project sheet,
the self-tests and the exercises.

    python -m companion.ch37.exercises
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from companion.ch37.common import EXPECTED
from plantp import performance as pf

OUT: list[str] = []
PHI = stats.norm.cdf


def put(name: str, *values) -> None:
    OUT.append(f"{name}: " + "  ".join(f"{v:.5g}" if isinstance(v, float) else str(v) for v in values))


def day_rule(c, sd, drop, visit, faults, loss):
    """False alarms a year, delay in days, cost in k u of a one-day limit."""
    p0, p1 = PHI(-c / sd), PHI(-(c - drop) / sd)
    return 365 * p0, 1 / p1, (365 * p0 * visit + faults * loss / p1) / 1e3


def limits(n):
    return stats.chi2.ppf(.05, 2 * n) / 2, stats.chi2.ppf(.95, 2 * n + 2) / 2


def cusum(r, k):
    s, out = 0.0, []
    for x in r:
        s = max(0.0, s - x - k)
        out.append(round(s, 6))
    return out


def merge(rows):
    out = []
    for a, b in sorted(rows):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def mad_z(x):
    x = np.asarray(x, float)
    m = np.median(x)
    d = np.median(np.abs(x - m))
    return m, d, (x - m) / (1.4826 * d)


def main() -> None:
    put("step 1", 12.06 - 11.30, 11.30 / 12.06, 600 / 8640, 1 - 6.48 / 7.20, 19.26 - 17.78, (19.26 - 17.78) * 70)
    put("step 1 stops", 600 / 8640 - .019, (600 / 8640 - .019) * 12.06, .76 - (600 / 8640 - .019) * 12.06)
    t = 60_000 + 20 * 26_280.0
    put("step 2", t, t / 4, t / 9.15, t / 1.37, 24 * 8760 / (t / 4))
    put("step 3 c=4", *day_rule(4, 2, 5, 800, 4, 900))
    put("step 3 c=5", *day_rule(5, 2, 5, 800, 4, 900))
    put("sheet 1", 283.1 / 288.4, 288.4 - 283.1)
    put("sheet 2", 288.4 - 3.45 - .35, 283.1 / 284.6, 284.6 - 283.1, 1.5 * 70)
    lines = [3.45, .35, 2.60 + .60 + .15 - 4.25, .05 * 12.0, 16.0 - 15.6]
    put("sheet 2 cases", *(5.30 - .35 - x for x in (1.5865, 3.445, 4.6365)))
    put("sheet balance", *lines, sum(lines), 5.30 - sum(lines), (5.30 - sum(lines)) * 70)
    put("sheet balance cases", *(5.30 - sum(lines[1:]) - x for x in (1.5865, 3.445, 4.6365)))
    put("sheet 3", 1 - (1460 + 576) / 105120, 1 - 1460 / 104544, 1 - 480 / 103564)
    for c in (3, 4):
        put(f"sheet 5 c={c}", *day_rule(c, 1.5, 3, 500, 6, 623))
    put("sheet 6", .869 * .95)
    lo, hi = limits(4)
    put("sheet 7", 4 / 310_000 * 1e5, lo / 3.1, hi / 3.1, 310_000 / 4)
    put("sheet 9", 113 / 116, 113 / 120, 117 / 120)
    put("self a-expected", 21.9 / 22.8, .9 * 70)
    put("self a-indicators", 66_000 / 40 / 2010)
    put("self a-avail", 1 - 340 / 17520, 1 - 250 / (17520 - 90))
    put("self tags", 210 * PHI(-2.0), 1 / 210 / 365)
    put("self peers", *mad_z([11.2, 11.4, 11.3, 10.1, 11.5])[:2], float(mad_z([11.2, 11.4, 11.3, 10.1, 11.5])[2][3]))
    put("self trend", (1.645 * 1.2 / .25) ** (2 / 3))
    put("self rate", 10 / 2.5, limits(10)[0] / 2.5, limits(10)[1] / 2.5)
    put("self censored", (15_000 + 170_000) / 3)
    put("self weibull", 1 - math.exp(-(40_000 / 56_200) ** 2.9))
    put("self repair", (1402 - 715) / (1873 - 880))
    put("ex pr", 7_240 / 45 / 198, 7_240 / 45 / 198 / (1 - .0035 * (44 - 25)))
    put("ex avail", 1 - (420 + 160) / (6 * 8760), 1 - 420 / (6 * 8760 - 160))
    put("ex energy avail", 1 - 72 / 720, 1 - 310 / 1450, 1 - 24 / 1450)
    put("ex curtail", 96 - 70, 70 - 66)
    put("ex complete", 4_100 / 30 / 160, 4_100 / 30 / 142, 27 / 30)
    put("ex cusum", *cusum([-.5, -2.5, -1.5, -3, 1, -2, -4], 1))
    put("ex cusum days", *cusum([-2.5] * 5, 1))
    put("ex threshold", *day_rule(3, 1.3, 3, 2000, 6, 623), *day_rule(3.5, 1.3, 3, 2000, 6, 623))
    put("ex close", 100 - 96.5, 1.2 + (.9 - .6) + (2.8 - 1.5) + .04 * 10, 3.5 - 3.2)
    put("year on year", float(np.median([-.9, -.1, -.6, .4, -.5, -.7])))
    put("warranty", .75 - .20, .75 + .20, .75 - .13, .75 + .13)
    m, d, z = mad_z([1810, 1795, 1802, 1690, 1799, 1806])
    put("ex peers", m, d, float(z[3]))
    put("ex sensor", 1 / .95 - 1, .84 * .95)
    u = math.sqrt(1.2 ** 2 + .5 ** 2 + 1.5 ** 2)
    put("ex pr unc", u, .81 * u / 100, (.81 - .79) / (.81 * u / 100), float(PHI(-(.81 - .79) / (.81 * u / 100))))
    put("ex trend", *(1.645 * 1.5 / n ** 1.5 for n in (3, 5, 8)))
    put("ex merge", str(merge([(3, 9), (7, 12), (30, 34), (30, 34), (50, 56)])), 15 + 0)
    put("ex exposure", 9 / (15 * 8760 * .8) * 1e5, 2 / (10 * 8760 * .3) * 1e5)
    ta, tb = 15 * 8760 * .8, 10 * 8760 * .3
    put("ex exposure chance", tb / (ta + tb), float(1 - stats.binom.cdf(1, 11, tb / (ta + tb))))
    t = 4_000 + 9_000 + 16_000 + 22_000 + 26_000 + 45 * 26_280.0
    put("ex censored", t, t / 5, 50 * 8760 / (t / 5), *(t / x for x in limits(5)[::-1]))
    f = lambda x: 1 - math.exp(-(x / 70_000) ** 2.2)
    put("ex weibull", f(30_000), f(50_000), (f(38_760) - f(30_000)) / (1 - f(30_000)), (f(58_760) - f(50_000)) / (1 - f(50_000)))
    put("ex growth", pf.crow_amsaa_beta(np.array([900, 2500, 3900, 5200, 6300, 7200, 8000, 8600.0]), 8760.0))
    put("ex repair", 1 - 640 / 43800, 1 - (640 - 120) / 43800, 1 - (640 - 200) / 43800)
    put("ex forecast", math.sqrt((900 * 81 + 100 * 625) / 1000), 1 - 9 / 24, 1 - math.sqrt((900 * 81 + 100 * 625) / 1000) / 24)
    put("ex drift", 18 * 1 / 10, 30 * 2 / 12)
    put("ex service", (8 - 4) * .927, (8 - 4) * .927 / 5 * 60, .4 + 2.5 * math.log(10))
    put("ex month", 116 - 0.0, (124 - 3 - 4) / 120, (124 - 3 - 4) / 124, (124 - 3) / 124)
    put("ex lots", float(1 - stats.binom.cdf(5, 8, 1 / 4)), 1 - (1 - float(1 - stats.binom.cdf(5, 8, 1 / 4))) ** 4)
    put("ex block", 180 - 172.8, .9 + 1.6 + 1.1 + 2.0, 7.2 - 5.6)
    put("ex guarantee", 12 * .05, math.exp(-12 * .05), 1440 / 105120, 1 - .010 - 1440 / 105120)
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
