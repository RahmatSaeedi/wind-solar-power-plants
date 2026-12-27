"""Appendix X - numbers of the Part IV mastery test (chapters 17 to 22).

Run from the project root:   python -m companion.appx.mastery_part4
Writes companion/appx/expected/mastery_part4.txt.
The test goes on with the invented plant "Gardaneh" of the Part III test.
"""
from __future__ import annotations

import math

from companion.appx.mastery import Sheet
from companion.appx.mastery_part1 import annuity
from companion.appx.mastery_part3 import clipped

# question 2: hours, production, regional load (MW)
DAY = [(3, 60, 14), (3, 58, 30), (12, 25, 28), (6, 40, 35)]
UP = 40.0


def cut(moving: bool):
    """Energy cut in the day (MWh) with a fixed or a moving cap."""
    low = min(x[2] for x in DAY)
    return sum(h * max(p - ((load if moving else low) + UP), 0) for h, p, load in DAY)


def sheet() -> Sheet:
    s = Sheet(4)
    # 1 where the cap is measured
    s.put(1, "line loss", 3 * (60e6 / (math.sqrt(3) * 132e3)) ** 2 * 1.6 / 1e6, ".2f", "MW")
    own = 1.9 * 0.6 ** 2 * 0.55 + 0.1
    s.put(1, "transformer and bus", own, ".2f", "MW")
    s.put(1, "at 33 kV", 60 + 0.33 + own, ".1f", "MW")
    s.put(1, "at the bay", 60 - 0.33 - own, ".1f", "MW")
    # 2 fixed or moving cap
    s.put(2, "fixed cap", 14 + UP, ".0f", "MW")
    s.put(2, "cut fixed", cut(False), ".0f", "MWh")
    s.put(2, "cut moving", cut(True), ".0f", "MWh")
    s.put(2, "saved", cut(False) - cut(True), ".0f", "MWh")
    # 3 one-line diagram: wind on one half, sun and battery on the other
    s.put(3, "half A", 40 / 0.95, ".1f", "MVA")
    s.put(3, "mixed half", 35 / 0.95, ".1f", "MVA")
    s.put(3, "one transformer", 40 * 0.95, ".0f", "MW")
    s.put(3, "above 38", (clipped(38) - clipped(60)) / 1000, ".1f", "GWh")
    lost = 24.4e3 / 3                             # MWh, from the printed yearly value
    s.put(3, "four months", lost / 1000, ".1f", "GWh")
    s.put(3, "expected", 0.02 * lost, ".0f", "MWh")
    # 4 three duties of one battery
    one = math.sqrt(0.86)
    use = 0.8 * 20
    left = use - 4 / one - 2.4 / one
    s.put(4, "one way", one, ".3f")
    s.put(4, "usable", use, ".0f", "MWh")
    s.put(4, "reserve", 4 / one, ".1f", "MWh")
    s.put(4, "critical", 2.4 / one, ".1f", "MWh")
    s.put(4, "left", left, ".1f", "MWh")
    sold = left * one
    s.put(4, "sold", sold, ".1f", "MWh")
    bought = sold / 0.86
    s.put(4, "bought", bought, ".1f", "MWh")
    gain = sold * 90 - bought * 40
    s.put(4, "gain a day", gain, ".0f")
    s.put(4, "gain a year", gain * 300 / 1000, ".0f")
    cost = 8000 / annuity(0.07, 15)
    s.put(4, "yearly cost", cost, ".0f")
    s.put(4, "share", 100 * gain * 0.3 / cost, ".0f", "%")
    s.put(4, "reserve price", (cost - gain * 0.3) * 1000 / (4 * 8760), ".0f")
    # 5 one way of the round trip
    s.put(5, "from the cells", 14 / one, ".1f", "MWh")
    s.put(5, "wrong", 14 / 0.86, ".1f", "MWh")
    # 6 two sale contracts
    nominal = 1.07 * 1.025 - 1
    s.put(6, "nominal rate", 100 * nominal, ".2f", "%")
    a, b = 62 * annuity(nominal, 20), 56 * annuity(0.07, 20)
    s.put(6, "value A", a, ".0f")
    s.put(6, "value B", b, ".0f")
    s.put(6, "B better", 100 * (b / a - 1), ".0f", "%")
    k = annuity(0.065, 14)
    s.put(6, "annuity", k, ".3f")
    for name, price in (("A", 62.0), ("B", 56.0 * 1.025)):
        c50, c90 = 212 * price - 2900, 196 * price - 2900
        s.put(6, f"service P50 {name}", c50 / 1.30, ",.0f")
        s.put(6, f"service P90 {name}", c90 / 1.20, ",.0f")
        s.put(6, f"loan {name}", min(c50 / 1.3, c90 / 1.2) * k / 1000, ".1f")
    s.put(6, "weakest year of B", 56 * 1.025, ".1f")
    # the same loans if the running cost (money of today) grows with inflation
    last = 196 * 62 - 2900 * 1.025 ** 14          # A: income fixed, cost grows
    first = 196 * 56 * 1.025 - 2900 * 1.025       # B: both grow
    s.put(6, "loan A, growing cost", min(last / 1.2, (212 * 62 - 2900 * 1.025 ** 14) / 1.3) * k / 1000, ".1f")
    s.put(6, "loan B, growing cost", min(first / 1.2, (212 * 57.4 - 2972.5) / 1.3) * k / 1000, ".1f")
    s.put(6, "loan B, growing instalments", min(sum((e * 56 * 1.025 ** t - 2900) / c / 1.065 ** t for t in range(1, 15))
                                                for e, c in ((212, 1.3), (196, 1.2))) / 1000, ".1f")
    # 7 cover ratios
    s.put(7, "short", 8000 - 0.98 * 8000, ".0f")
    s.put(7, "free year 6", 1.22 * 8000 - 8000, ",.0f")
    s.put(7, "to owners year 6", 0.22 * 8000 - 160, ",.0f")
    s.put(7, "free year 3", 0.08 * 8000, ".0f")
    hit = round(lost / 1000, 1) * 62              # k u, the failure of question 3
    s.put(7, "failure", hit, ".0f")
    s.put(7, "in the ratio", hit / 8000, ".2f")
    s.put(7, "year 7 with the failure", 1.25 - hit / 8000, ".2f")
    s.put(7, "year 5 without it", 0.98 + hit / 8000, ".2f")
    # 8 a smaller connection; the price of contract A is fixed, so nominal rate
    more = (clipped(50) - clipped(60)) / 1000
    s.put(8, "more cut", more, ".0f", "GWh")
    s.put(8, "a year", more * 62, ".0f")
    s.put(8, "annuity", annuity(nominal, 20), ".3f")
    s.put(8, "real rate, wrong here", more * 62 * annuity(0.07, 20), ",.0f")
    s.put(8, "value", more * 62 * annuity(nominal, 20), ",.0f")
    s.put(8, "loan", more * 62 / 1.2 * k / 1000, ".1f")
    return s


def main() -> None:
    sheet().emit()


if __name__ == "__main__":
    main()
