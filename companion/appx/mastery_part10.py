"""Appendix X - numbers of the Part X mastery test (chapters 54 to 59).

Run from the project root:   python -m companion.appx.mastery_part10
Writes companion/appx/expected/mastery_part10.txt.
Country Y, its rules and the plant "Gardaneh" are invented.
"""
from __future__ import annotations

import math

from companion.appx.mastery import Sheet
from companion.appx.mastery_part1 import annuity

LIMIT, U = 120.0, 3.0                      # kW, expanded uncertainty, k = 2
MEASURED = {"1": 115.0, "2": 118.2, "3": 119.4, "4": 121.8, "5": 124.6}


def verdict(x, edge):
    return "accepted" if x <= edge else "not accepted"


def above(x):
    """Chance that the true value is above the limit (normal)."""
    return 0.5 * math.erfc((LIMIT - x) / (U / 2) / math.sqrt(2))


def first_power(env=3, water=2, grid=8, land=3, build=14):
    """Months to first power: land follows environment; three branches meet."""
    return max(env + land, grid, water) + build


def sheet() -> Sheet:
    s = Sheet(10)
    # 1 two forms of one sentence
    t = math.tan(math.acos(0.95))
    s.put(1, "share of rated", 0.3 * 60, ".0f", "Mvar")
    s.put(1, "power factor at 60 MW", 60 * t, ".1f", "Mvar")
    s.put(1, "power factor at 15 MW", 15 * t, ".1f", "Mvar")
    # 6 five units and one limit
    s.put(6, "buyer's edge", LIMIT - U, ".0f", "kW")
    s.put(6, "seller's edge", LIMIT + U, ".0f", "kW")
    s.put(6, "risk of unit 3", 100 * above(MEASURED["3"]), ".0f", "%")
    s.put(6, "risk of unit 2", 100 * above(MEASURED["2"]), ".0f", "%")
    # 7 which certificate covers what we buy
    s.put(7, "heat grows by", 100 * ((1600 / 1250) ** 2 - 1), ".0f", "%")
    # 8 a cap or a hired bank
    s.put(8, "three months of cap", 3 * 480 * 62 / 1000, ".0f", "k u")
    s.put(8, "month", 480 * 62 / 1000, ".1f", "k u")
    s.put(8, "break-even", 75 / (480 * 62 / 1000), ".1f", "months")
    # 9 the file of country Y
    s.put(9, "all answers good", first_power(), ".0f", "months")
    s.put(9, "full study", first_power(env=10), ".0f", "months")
    s.put(9, "delay", first_power(env=10) - first_power(), ".0f", "months")
    s.put(9, "water slow", first_power(water=6), ".0f", "months")
    s.put(9, "both slow", first_power(env=10, water=6), ".0f", "months")
    s.put(9, "float of land and environment", 8 - (3 + 3), ".0f", "months")
    s.put(9, "float of water", 8 - 2, ".0f", "months")
    # 10 a number whose source has changed
    less = 0.03 * 150                             # GWh, wind part only
    cash = (196 - less) * 62 - 2900               # k u
    s.put(10, "less energy", less, ".1f", "GWh")
    s.put(10, "new P50", 212 - less, ".1f", "GWh")
    s.put(10, "new P90", 196 - less, ".1f", "GWh")
    s.put(10, "less income", less * 62, ".0f", "k u")
    s.put(10, "old ratio", (196 * 62 - 2900) / 7710, ".2f")
    s.put(10, "new ratio", cash / 7710, ".2f")
    s.put(10, "new loan", cash / 1.2 * annuity(0.065, 14) / 1000, ".1f", "M u")
    s.put(10, "wrong, on all energy", 0.03 * 212, ".1f", "GWh")
    return s


def main() -> None:
    sheet().emit()


if __name__ == "__main__":
    main()
