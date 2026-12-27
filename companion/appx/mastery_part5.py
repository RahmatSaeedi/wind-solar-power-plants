"""Appendix X - numbers of the Part V mastery test (chapters 23 to 28).

Run from the project root:   python -m companion.appx.mastery_part5
Writes companion/appx/expected/mastery_part5.txt and the data of one figure.
The test goes on with the invented plant "Gardaneh": two 40 MVA transformers
of 12 %, 33 kV, a grid of 600 MVA (least) or 1,100 MVA (greatest).
"""
from __future__ import annotations

import math

from companion.appx.common import csv
from companion.appx.mastery import Sheet
from companion.appx.mastery_part1 import annuity

KV = 33.0


def level(grid, units):
    """Fault level (MVA) of the 33 kV bus behind `units` transformers in parallel."""
    return 1 / (1 / grid + 0.12 / (40 * units))


def ka(mva):
    return mva / (math.sqrt(3) * KV)


def relay(i, start, tms):
    """Standard inverse curve, seconds."""
    return 0.14 * tms / ((i / start) ** 0.02 - 1)


def step(grid, p=60.0, q=19.8, xr=8.0):
    z = math.hypot(1, xr)
    return 100 * (p / z + q * xr / z) / grid


def sheet() -> Sheet:
    s = Sheet(5)
    # 1 two reports, two fault currents
    lo, hi = level(600, 1), level(1100, 2)
    s.put(1, "one transformer", 40 / 0.12, ".0f", "MVA")
    s.put(1, "low level", lo, ".0f", "MVA")
    s.put(1, "low current", ka(lo), ".1f", "kA")
    s.put(1, "high level", hi, ".0f", "MVA")
    s.put(1, "high current", ka(hi), ".1f", "kA")
    s.put(1, "with converters", ka(hi) + 1.1 * 70 / 0.95 / (math.sqrt(3) * KV), ".1f", "kA")
    s.put(1, "converters", 1.1 * 73.7 / (math.sqrt(3) * KV), ".1f", "kA")
    s.put(1, "two-phase", 0.87 * 3.7, ".1f", "kA")
    # 2 a slower relay
    s.put(2, "screen time", (143 * 25 / 5500) ** 2, ".2f", "s")
    s.put(2, "conductor time", (94 * 240 / 5500) ** 2, ".0f", "s")
    s.put(2, "arc", 1.0 / 0.25, ".0f")
    s.put(2, "needed screen", 5500 * math.sqrt(1.0) / 143, ".1f", "mm2")
    s.put(2, "time of 50 mm2", (143 * 50 / 5500) ** 2, ".1f", "s")
    # 3 curves of feeder and incomer
    i = 3700.0
    f, c = relay(i, 500, 0.10), relay(i, 900, 0.10)
    s.put(3, "feeder", f, ".2f", "s")
    s.put(3, "incomer", c, ".2f", "s")
    s.put(3, "margin", c - f, ".2f", "s")
    tms = 0.10 * (f + 0.30) / c
    s.put(3, "TMS needed", tms, ".3f")
    top = relay(4500, 500, 0.10)                  # greatest current both relays see
    s.put(3, "feeder at 4.5 kA", top, ".3f", "s")
    s.put(3, "incomer at 4.5 kA", relay(4500, 900, 0.10), ".3f", "s")
    s.put(3, "TMS needed at 4.5 kA", 0.10 * (top + 0.30) / relay(4500, 900, 0.10), ".3f")
    s.put(3, "0.14 at 4.5 kA", relay(4500, 900, 0.14) - top, ".2f", "s")
    s.put(3, "0.15 at 4.5 kA", relay(4500, 900, 0.15) - top, ".2f", "s")
    s.put(3, "0.15 at 3.7 kA", relay(i, 900, 0.15) - f, ".2f", "s")
    # 4 two transformer offers
    a = 8760 * 62 * annuity(0.07, 25) / 1e6
    b = 0.18 * a
    s.put(4, "A factor", a, ".2f")
    s.put(4, "B factor", b, ".2f")
    ta, tb = 1050 + 22 * a + 170 * b, 1120 + 16 * a + 150 * b
    s.put(4, "offer 1", ta, ",.0f")
    s.put(4, "offer 2", tb, ",.0f")
    s.put(4, "difference", tb - ta, ".0f")
    s.put(4, "price", 62 * 70 / (6 * a + 20 * b), ".0f")
    # 5 reactive power from the units to the grid
    qu = 0.06 * 63 ** 2 / 77
    qm = 2 * 0.12 * 32 ** 2 / 40
    net = 24 - qu - qm + 2 + 0.5
    s.put(5, "asked", 60 * 0.33, ".1f", "Mvar")
    s.put(5, "unit transformers", qu, ".1f", "Mvar")
    s.put(5, "main transformers", qm, ".1f", "Mvar")
    s.put(5, "at the grid", net, ".1f", "Mvar")
    s.put(5, "short", 19.8 - net, ".1f", "Mvar")
    # 7 sequence of events, milliseconds after 12:04:31
    s.put(7, "fault lasts", 910 - 210, ".0f", "ms")
    s.put(7, "after the contact", 910 - 290, ".0f", "ms")
    s.put(7, "incomer", 850 - 210, ".0f", "ms")
    # 8 a stronger grid
    s.put(8, "step 600", step(600), ".1f", "%")
    s.put(8, "step 1100", step(1100), ".1f", "%")
    s.put(8, "level 600", lo, ".0f", "MVA")
    s.put(8, "level 1100", level(1100, 1), ".0f", "MVA")
    s.put(8, "current 1100", ka(level(1100, 1)), ".1f", "kA")
    s.put(8, "order 600", math.sqrt(lo / 2.1), ".1f")
    s.put(8, "order 1100", math.sqrt(level(1100, 1) / 2.1), ".1f")
    return s


def main() -> None:
    sheet().emit()
    csv("appx-p5-relay.csv", "i,feeder,incomer",
        [[f"{x / 1000:.2f}", f"{relay(x, 500, 0.1):.4f}", f"{relay(x, 900, 0.1):.4f}"] for x in range(1500, 8001, 100)])


if __name__ == "__main__":
    main()
