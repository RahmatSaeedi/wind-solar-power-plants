"""Appendix X - numbers of the Part VII mastery test (chapters 34 to 37).

Run from the project root:   python -m companion.appx.mastery_part7
Writes companion/appx/expected/mastery_part7.txt and the table of the figure.
Invented plant "Gardaneh"; every input is a teaching value.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from companion.appx.mastery import Sheet

ROOT = Path(__file__).resolve().parents[2]


def engineering(ma, low, high):
    """Value of a 4 to 20 mA signal."""
    return low + (ma - 4) / 16 * (high - low)


def milliamp(value, low, high):
    return 4 + 16 * (value - low) / (high - low)


def ratios():
    """Sixty days: (day, ratio by pyranometer, ratio by reference cell), %."""
    rng = random.Random(7)
    rows = []
    for d in range(1, 61):
        true = 100.0
        if 10 <= d <= 14:
            true -= 12.0                       # one of the eight blocks is out
        if 36 <= d <= 54:
            true -= 0.3 * (d - 35)             # dust, washed off by rain
        noise = rng.gauss(0, 0.5)
        low = 0.94 if d >= 24 else 1.0         # pyranometer reads 6 % low
        rows.append((d, (true + noise) / low, true + noise + rng.gauss(0, 0.2)))
    return rows


def sheet() -> Sheet:
    s = Sheet(7)
    # 1 one signal, two ranges
    true = engineering(17.6, -80, 80)
    s.put(1, "true", true, ".0f", "MW")
    s.put(1, "shown", engineering(17.6, 0, 80), ".0f", "MW")
    ma = milliamp(60, 0, 80)
    s.put(1, "signal at the shown cap", ma, ".0f", "mA")
    end = engineering(ma, -80, 80)
    s.put(1, "true at the shown cap", end, ".0f", "MW")
    s.put(1, "lost", 3 * (true - end), ".0f", "MWh")
    s.put(1, "money", 3 * (true - end) * 62, ",.0f", "u")
    s.put(1, "shown at rest", engineering(12, 0, 80), ".0f", "MW")
    # 2 which came first
    s.put(2, "clock error", 5 * 86400 * 5e-6, ".1f", "s")
    # 3 noise and bias
    s.put(3, "noise of the year", 5 / math.sqrt(365), ".2f", "%")
    s.put(3, "bias of the year", 0.02 * 64, ".1f", "GWh")
    # 5 delays
    base = 0.10 + 2 * 0.10 + 0.04 + 0.10
    s.put(5, "today", base, ".2f", "s")
    s.put(5, "inspection only", base + 0.05, ".2f", "s")
    s.put(5, "filter only", base + 0.10, ".2f", "s")
    s.put(5, "both", base + 0.15, ".2f", "s")
    s.put(5, "both, short cycle", base + 0.15 - 0.10, ".2f", "s")
    # 7 back after the cabinet
    s.put(7, "one person", 1 + 3 + 2 + 1.5, ".1f", "h")
    s.put(7, "two people", 1 + max(3, 2) + 1.5, ".1f", "h")
    s.put(7, "bad copy", 1 + max(3 + 4, 2) + 1.5, ".1f", "h")
    s.put(7, "mean", 5.5 + 0.15 * 4, ".1f", "h")
    # 9 the balance of a year
    gap = 206.0 - 198.4
    # loss of the year, minus what the model had already set aside
    stops, orders, dust = 9.4 - 0.3 - 7.5, 3.9 - 1.5, 1.9 - 0.8
    known = stops + orders + dust + 1.2
    s.put(9, "stops", stops, ".1f", "GWh")
    s.put(9, "orders", orders, ".1f", "GWh")
    s.put(9, "dust", dust, ".1f", "GWh")
    s.put(9, "all lines, wrong", 9.4 + 3.9 + 1.9 + 1.2, ".1f", "GWh")
    s.put(9, "gap", gap, ".1f", "GWh")
    s.put(9, "known", known, ".1f", "GWh")
    s.put(9, "rest", gap - known, ".1f", "GWh")
    s.put(9, "uncertainty", 0.012 * 206, ".1f", "GWh")
    s.put(9, "contractor", 1.9 - 0.3, ".1f", "GWh")
    s.put(9, "money", (1.9 - 0.3) * 62, ".0f", "k u")
    s.put(9, "money of the gap", gap * 62, ".0f", "k u")
    return s


def main() -> None:
    sheet().emit()
    text = "day,pyr,cell\n" + "".join(
        f"{d},{a:.2f},{b:.2f}\n" for d, a, b in ratios())
    (ROOT / "diagrams" / "data" / "appx-p7-ratio.csv").write_text(
        text, encoding="ascii", newline="\n")


if __name__ == "__main__":
    main()
