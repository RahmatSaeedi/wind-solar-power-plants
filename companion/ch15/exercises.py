"""Answers of the step-by-step examples, self-tests and exercises of the
rewritten chapter 15.

    python -m companion.ch15.exercises
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch15.common import EXPECTED
from plantp import yieldmodel as ym

OUT: list[str] = []
C0, C1, C2 = 0.00275, 0.00298, 0.01154


def put(name: str, *values) -> None:
    OUT.append(f"{name}: " + "  ".join(f"{v:.4g}" if isinstance(v, float) else str(v)
                                      for v in values))


def loss(p: float, p0: float = 0.10, k: float = 1.5e-4) -> float:
    return p0 + k * p * p


def chain(x: float, *factors: float) -> float:
    for f in factors:
        x *= f
    return x


def hour(wind: float, pv: float, limit: float = 100.0) -> tuple[float, float, float]:
    """Losses with own use, POC power before the limit, cut."""
    mv = wind + pv
    out = loss(mv) + 0.003 * pv + 12 * 168.2 / 8760
    return out, mv - out, max(mv - out - limit, 0.0)


def self_tests() -> None:
    put("A2.2", max(120 - 100, 0) + max(70 - 100, 0), max(95 - 100, 0))
    put("B1.2 cell C", 36.3 + 1021 / (25 + 6.84 * 6))
    x = 0.5 + C0 + C1 * 0.5 + C2 * 0.25
    put("B2.2 input, eff", x, 0.5 / x)
    put("B3.2 pp", 0.187 * 4.9)
    put("B4.2 NOCT", 36.3 + 25 * 1021 / 800)
    put("B5.2 hours", 8760 * (math.exp(-1) - math.exp(-(9 / 8) ** 2)))
    put("B6.2 hours", 8760 * 0.09)
    put("B7.2 PR", 10100 / (60.06 * 200))
    put("C1.2 wind", chain(218.79, .9147, .9972, .9599, 1.0277, .9810))
    put("C2.2 MW", 49 - 49.4 * 0.97)
    put("C3.2 MWh", 4380 * loss(80) + 4380 * loss(0), 8760 * loss(40))
    lost = 0.02 * 8760 * 5 / 1000
    put("C4.2 lost, av", lost, 16.1 / (16.1 + lost))
    put("C5.2 share", (398.65 - 385.61) / 21.67)
    put("C5b.2 MWh, k u", 4999 - 1795, (4999 - 1795) * 70 / 1000)
    ice = 0.0057 * 193.1 * 1000
    put("C6.2 MWh, %", 485 + 2252 + 527 + ice, (485 + 2252 + 527 + ice) / 295140 * 100)
    put("C7.2 year 10", 108.36 * 0.95 / 0.995)
    put("C7.3 mean", 108.36 / .995 * (1 - .007 * 13), 100 * (1 - (1 - .091) / .935))
    s = math.sqrt(8.71 ** 2 + 2.89 ** 2 - 0.6 * 8.71 * 2.89)
    put("C8.2", s, 100 * s / 301.5)
    put("C9.2", 35 / 0.8)
    put("C10.2", 30 - 5 * 3)
    put("D1.2", 14.59 + 10.37 - .27 - .20 - .06)
    put("D2.2", 108.36 * (1 - 98 / 99), 5.58 * 2 / 3)
    put("D3.2", 300.0 - 295.14 - (3.1 - .9 + 1.8))
    put("E1.2", 33 / 36 * 8)
    put("E2.2", 1 - 10.72 / 26.10)
    put("E3.2", 4.29 * math.sqrt(1319 / 2928))
    put("E4.2", 1 - 120 / 500)
    put("E5.2 CRPS", 5 - 0.5 * 5.0)
    put("E7.2", 80 / 100, 120 / 200)
    put("E8.2 blend", 0.8 * 60 + 0.2 * 50)
    put("G1.2", 25 / 175)
    put("G1.3", "0/50")
    put("G2.2", 29.7 / 54)
    put("G3.2", 3 * 149)


def steps() -> None:
    a = hour(60.41, 46.97)
    put("int-1", 107.38, loss(107.38), .003 * 46.97, 12 * 168.2 / 8760, *a)
    w = chain(110, .94, .95, 1.01, .975)
    s = chain(52, .92, .97, .98, .98, .99)
    put("int-2", w, s, w + s, (w + s) * .985, 162 - (w + s) * .985)
    put("int-2 percent sums", 110 * (1 - .115), 52 * (1 - .16))
    t = (60 - 30) / (110 - 30)
    q = np.interp(t, [.1, .25, .5, .75, .9], [31, 38, 46, 54, 62])
    put("int-3", t, float(q), 5 * (float(q) - 37), 29.7)


def exercises() -> None:
    put("8", chain(100, .92, .95, .97, .98), 100 - (8 + 5 + 3 + 2))
    put("9", 41.0 + 980 / (25 + 6.84 * 1.5), 60.06 * .98 * .98 * (1 - .0032 * (41.0 + 980 / 35.26 - 25)))
    p = float(ym.ac_from_dc(np.array([0.30]), (C0, C1, C2))[0])
    put("10", p, p / .30, 50 * p)
    put("11", 8.0 * (1.08 / 1.225) ** (1 / 3))
    tot = (100 * 5 + 300 * 3 + 600 * 4) / 1000
    put("12", tot)
    put("13", loss(100), loss(60), 4 * loss(100) + 20 * loss(20), 24 * loss((400 + 400) / 24))
    put("14", *hour(58, 48), *hour(30, 40))
    put("15", 78 / 80 * 100, 40 * 5 / (80 * 1000) * 100)
    put("16 mean of 25", 50 * (1 - .006 * 13) / (1 - .006), 25 * 50, 25 * 50 * (1 - .078) / .994)
    put("17", math.hypot(6, 3), 100 * math.hypot(6, 3) / 250, 9 / 250 * 100)
    put("18", 40 * math.tan(math.acos(.9)), math.sqrt(44 ** 2 - (40 * math.tan(math.acos(.9))) ** 2))
    put("19 PR", 8200 / (60.06 * 165), 8200 / (60.06 * 165) / (1 - .0035 * (44 - 25)))
    put("20", 21 / 35 * 44)
    e = np.array([3., -1, -4, 6, 1])
    put("21", e.mean(), abs(e).mean(), math.sqrt((e ** 2).mean()))
    put("22", 1 - 6.3 / 9.0, 1 - 6.3 / 14.0)
    put("23", .9 * (70 - 62), .1 * (62 - 55), .1 * (62 - 40))
    put("24", (60 - 20) / (90 - 20), (60 - 50) / (90 - 50))
    put("25", 24 - 4 * 2, .5 * 16 * (2 + 4) / 60)
    put("26", 45 / 60, 55 / 100)
    put("27", 3105 - 1718, 8 * 16.4, 131.2 / 1.349)
    put("31", .04 * 16.1, .04 * 16.1 * 70, 4 / 12)
    y = (1795 - 227) * 70 / 1000
    put("35", y, y * 11.65, 1200 / 11.65 / 1.568)
    put("38", 3 * 228, 228 / 4)
    put("41", sum(max(x - 100, 0) for x in (120, 110, 60, 50)), max((120 + 110 + 60 + 50) / 4 - 100, 0))
    f = [10, 11, 13, 9, 12, 14, 8, 12]
    put("42", sum(f) / 8, 1 - math.sqrt(.5 ** 2 + .5 ** 2))
    d = np.array([12, 9, 7, 5, 3, 2.0])
    c = np.minimum(np.cumsum(d), 29.7)
    put("43", float(d.sum()), int(np.argmax(np.cumsum(d) > 29.7)) + 1, float(d.sum() - c[-1]))
    w = (1 / 7.8 ** 2) / (1 / 7.8 ** 2 + 1 / 7.7 ** 2)
    put("44", w, math.sqrt((w * 7.8) ** 2 + ((1 - w) * 7.7) ** 2))


def main() -> None:
    for f in (self_tests, steps, exercises):
        OUT.append(f"[{f.__name__}]")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
