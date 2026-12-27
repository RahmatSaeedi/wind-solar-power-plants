"""Appendix X - numbers of the Part VIII mastery test (chapters 38 to 50).

Run from the project root:   python -m companion.appx.mastery_part8
Writes companion/appx/expected/mastery_part8.txt and the table of the figure.
Invented plant "Gardaneh"; every input is a teaching value.
"""
from __future__ import annotations

import math
import random

from companion.appx.common import csv
from companion.appx.mastery import Sheet

SLOPE = 0.45          # micro-ohm a joint, wrench B from its eighth joint on


def joints():
    """Thirty joints in order: (number, wrench, micro-ohm)."""
    rng = random.Random(8)
    rows = []
    for n in range(1, 31):
        tool = "A" if n % 2 else "B"
        use = (n + 1) // 2
        value = 14.0 + rng.uniform(-0.6, 0.6)
        if tool == "B" and use >= 8:
            value += SLOPE * (use - 7)
        rows.append((n, tool, value))
    return rows


def pass_chance(lot, bad, n):
    """Chance that a sample of n from the lot shows no bad piece."""
    return math.comb(lot - bad, n) / math.comb(lot, n)


def offer(price, p0, pk, late):
    """Evaluated cost and the same with the mean delay (k u)."""
    base = price + 6.0 * p0 + 1.2 * pk
    return base, late, base + 25 * late


def network(ready_for_check):
    """Day on which the block is tested: trench 5, cable 4, check 1,
    backfill 3, termination 4 (skid on day 14), test 3."""
    check_end = max(9, ready_for_check) + 1
    fill = check_end + 3
    term = max(fill, 14) + 4
    return check_end, fill, term, term + 3


def sheet() -> Sheet:
    s = Sheet(8)
    # 1 one load, five documents
    s.put(1, "current of 265 kVA", 265 / (math.sqrt(3) * 0.4), ".0f", "A")
    s.put(1, "current of 315 kVA", 315 / (math.sqrt(3) * 0.4), ".0f", "A")
    # 2 two offers
    a = offer(900, 22, 180, 0.2 * 2 + 0.1 * 4)
    b = offer(960, 18, 155, 0.05 * 2)
    for name, x in (("A", a), ("B", b)):
        s.put(2, f"{name} evaluated", x[0], ".0f", "k u")
        s.put(2, f"{name} mean delay", x[1], ".1f", "weeks")
        s.put(2, f"{name} with delay", x[2], ".1f", "k u")
    s.put(2, "gap", a[2] - b[2], ".1f", "k u")
    # 3 what fifty good pieces prove
    s.put(3, "pass with 5 bad", 100 * pass_chance(500, 5, 50), ".0f", "%")
    s.put(3, "pass with 25 bad", 100 * pass_chance(500, 25, 50), ".0f", "%")
    # 4 temperatures by paste lot
    s.put(4, "mean of K1 and K2", (71 + 72 + 70 + 71) / 4, ".0f", "C")
    s.put(4, "mean of K3", (80 + 79) / 2, ".1f", "C")
    # 5 a container that waited
    used = 120 * 24 * 62 / 1e6
    s.put(5, "energy used", used * 1000, ".0f", "kWh")
    s.put(5, "share", 100 * used / 3.0, ".0f", "%")
    s.put(5, "left", 30 - 100 * used / 3.0, ".0f", "%")
    # 6 the guarantee and the sensor
    pr = 0.835 * 0.975
    s.put(6, "corrected", pr, ".3f")
    s.put(6, "low", pr * 0.985, ".3f")
    s.put(6, "high", pr * 1.015, ".3f")
    # 7 a day of notice
    for name, day in (("late notice", 12), ("early notice", 9)):
        x = network(day)
        s.put(7, f"{name}, filled", x[1], ".0f")
        s.put(7, f"{name}, tested", x[3], ".0f")
    s.put(7, "gained", network(12)[3] - network(9)[3], ".0f", "days")
    # 8 one chart, two wrenches
    last = [v for _, t, v in joints() if t == "B"][-3:]
    s.put(8, "last three of B", sum(last) / 3, ".1f", "micro-ohm")
    first = [v for _, t, v in joints() if t == "B"][:7]
    s.put(8, "first seven of B", sum(first) / 7, ".1f", "micro-ohm")
    alla = [v for _, t, v in joints() if t == "A"]
    s.put(8, "all of A", sum(alla) / len(alla), ".1f", "micro-ohm")
    return s


def main() -> None:
    sheet().emit()
    for t in "AB":
        csv(f"appx-p8-joint{t.lower()}.csv", "n,r",
            [(n, f"{v:.2f}") for n, u, v in joints() if u == t])


if __name__ == "__main__":
    main()
