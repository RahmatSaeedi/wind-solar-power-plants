"""Appendix X - numbers of the Part IX mastery test (chapters 51 to 53).

Run from the project root:   python -m companion.appx.mastery_part9
Writes companion/appx/expected/mastery_part9.txt and the tables of the figure.
Invented plant "Gardaneh"; every input is a teaching value.
"""
from __future__ import annotations

import math
import random

from companion.appx.common import csv
from companion.appx.mastery import Sheet
from companion.appx.mastery_part1 import annuity

PRICE = 0.062         # k u/MWh


def vibration():
    """Two campaigns: (group, power MW, vibration mm/s)."""
    rng = random.Random(9)
    rows = []
    for g, powers, extra in (
            (1, (1.4, 2.0, 2.6, 3.0, 3.4, 3.7, 4.0, 4.3, 4.6, 4.8), 0.0),
            (2, (0.8, 1.0, 1.2, 1.5, 1.7, 1.9, 2.2, 2.8, 3.4, 4.0), 0.2)):
        for p in powers:
            rows.append((g, p, 1.0 + (0.3 + extra) * p + rng.uniform(-.05, .05)))
    return rows


def mean(g, k):
    v = [r[k] for r in vibration() if r[0] == g]
    return sum(v) / len(v)


def poisson_tail(m, k):
    """Chance of k or more events when m are expected."""
    return 1 - sum(math.exp(-m) * m ** i / math.factorial(i) for i in range(k))


def sheet() -> Sheet:
    s = Sheet(9)
    # 2 a claim with two owners
    cap = sum(x - 40 for x in (52, 55, 50, 47))
    s.put(2, "cap", cap, ".0f", "MWh")
    s.put(2, "error", 0.05 * (52 + 55 + 50 + 47), ".0f", "MWh")
    s.put(2, "claim", cap * 62, ",.0f", "u")
    own = 2 * (2.8 - 1.0) * 18
    s.put(2, "own", own, ".1f", "MWh")
    s.put(2, "own money", own * 62, ",.0f", "u")
    # 3 the same power, two seasons
    for g in (1, 2):
        s.put(3, f"mean vibration {g}", mean(g, 2), ".1f", "mm/s")
        s.put(3, f"mean power {g}", mean(g, 1), ".1f", "MW")
    a, b = 1 + 0.3 * 4, 1 + 0.5 * 4
    s.put(3, "at 4 MW, before", a, ".1f", "mm/s")
    s.put(3, "at 4 MW, after", b, ".1f", "mm/s")
    s.put(3, "a week", (b - a) / 10, ".2f", "mm/s")
    s.put(3, "weeks left", (4.5 - b) / ((b - a) / 10), ".0f", "weeks")
    s.put(3, "weeks left today", (4.5 - b) / ((b - a) / 10) - 2, ".0f", "weeks")
    # 4 what a mean time says
    m = 10 * 8760 / 40000
    s.put(4, "failures a year", m, ".1f")
    s.put(4, "no failure", 100 * math.exp(-m), ".0f", "%")
    s.put(4, "one unit to its mean", 100 * math.exp(-1), ".0f", "%")
    # 5 three times the same cabinet
    m = 0.3 * 5 / 12
    s.put(5, "expected", m, ".3f")
    s.put(5, "chance", 100 * poisson_tail(m, 3), ".2f", "%")
    s.put(5, "any of eight", 100 * (1 - (1 - poisson_tail(m, 3)) ** 8), ".1f", "%")
    # 6 a spare transformer
    week = 5 * 0.35 * 168
    s.put(6, "energy of a week", week, ".0f", "MWh")
    one = 39 * week * PRICE
    s.put(6, "one failure", one, ".0f", "k u")
    s.put(6, "a year", 0.08 * one, ".0f", "k u")
    hold = 180 / annuity(0.07, 20) + 3
    s.put(6, "holding", hold, ".0f", "k u")
    s.put(6, "break-even rate", 100 * hold / (8 * one), ".2f", "%")
    s.put(6, "upper bound", 100 * 3 / 16, ".0f", "%")
    # 7 a sample and its answer
    s.put(7, "interval, slow", 10 - 3 - 2, ".0f", "weeks")
    s.put(7, "interval, quick", 10 - 1 - 2, ".0f", "weeks")
    s.put(7, "cost, slow", 52 / 5 * 8 * 0.15, ".1f", "k u")
    s.put(7, "cost, quick", 52 / 7 * 8 * 0.20, ".1f", "k u")
    # 8 the repair waits for the tower
    for n in (3, 7):
        s.put(8, f"worth of {n} years", 85 * annuity(0.07, n), ".0f", "k u")
    s.put(8, "factor needed", 320 / 85, ".2f")
    n = -math.log(1 - 0.07 * 320 / 85) / math.log(1.07)
    s.put(8, "years needed", n, ".1f", "years")
    # 9 selling the spare early
    s.put(9, "loss without it", 2 * 0.08 * one, ".0f", "k u")
    return s


def main() -> None:
    sheet().emit()
    for g in (1, 2):
        csv(f"appx-p9-vib{g}.csv", "p,v",
            [(p, f"{v:.2f}") for h, p, v in vibration() if h == g])


if __name__ == "__main__":
    main()
