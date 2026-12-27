"""Appendix X - numbers of the Part III mastery test (chapters 12 to 16).

Run from the project root:   python -m companion.appx.mastery_part3
Writes companion/appx/expected/mastery_part3.txt and the data of one figure.
The plant "Gardaneh" (40 MW wind, 30 MW sun, cap 60 MW) is invented for the test.
"""
from __future__ import annotations

import math

from companion.appx.common import csv
from companion.appx.mastery import Sheet

S = 1.7                                           # energy sensitivity to wind speed
WIND, SUN, NET = 150.0, 64.0, 212.0               # GWh
# duration curve of the available power: hour, MW
CURVE = [(0, 70), (300, 60), (900, 50), (3000, 30), (6500, 10), (8000, 0), (8760, 0)]
Z90 = 1.2816


def clipped(cap):
    """Energy above the cap (MWh) under a piecewise linear duration curve."""
    e = 0.0
    for (h1, p1), (h2, p2) in zip(CURVE, CURVE[1:]):
        a, b = max(p1 - cap, 0), max(p2 - cap, 0)
        width = h2 - h1 if b > 0 or p1 == p2 else (h2 - h1) * a / (p1 - p2)
        e += width * (a + b) / 2
    return e


def parts(cup=1.2, long=2.2, shear=1.8, sun=3.5):
    """Uncertainty shares (GWh); speed shares in % of speed."""
    k = S * WIND / 100
    return {"cup": cup * k, "long": long * k, "shear": shear * k,
            "wake": 0.03 * WIND, "sun": sun / 100 * SUN, "plant": 0.01 * 210}


def total(**kw):
    return math.sqrt(sum(v * v for v in parts(**kw).values()))


def sheet() -> Sheet:
    s = Sheet(3)
    # 1 from the mast to the long term
    f = 0.992 / 1.03
    s.put(1, "speed at hub", 6.9 * 1.5 ** 0.18, ".2f", "m/s")
    s.put(1, "speed factor", f, ".3f")
    s.put(1, "long-term speed", 6.9 * 1.5 ** 0.18 * f, ".2f", "m/s")
    s.put(1, "energy factor", f ** S, ".3f")
    s.put(1, "energy", 160 * f ** S, ".0f", "GWh")
    # 2 loss register: thin air counted twice, soiling already in the sensor
    given = [0.06, 0.05, 0.03, 0.025, 0.01]
    keep = [0.05, 0.03, 0.025, 0.01]
    s.put(2, "sum", 100 * sum(given), ".1f", "%")
    net = math.prod(1 - x for x in keep)
    s.put(2, "net", 170 * net, ".1f", "GWh")
    s.put(2, "loss", 100 * (1 - net), ".1f", "%")
    s.put(2, "draft", 170 * (1 - sum(given)), ".1f", "GWh")
    # 3 duration curve
    all_e = clipped(0)
    s.put(3, "available", all_e / 1000, ".0f", "GWh")
    for cap in (60, 50):
        s.put(3, f"clipped {cap}", clipped(cap) / 1000, ".1f", "GWh")
        s.put(3, f"share {cap}", 100 * clipped(cap) / all_e, ".1f", "%")
    # 4 what to measure better
    p = parts()
    for k, v in p.items():
        s.put(4, k, v, ".1f", "GWh")
    s0 = total()
    s.put(4, "sigma", s0, ".1f", "GWh")
    for name, cost, kw in (("mast year", 120, {"long": 1.7}), ("lidar", 90, {"shear": 0.6}),
                           ("solar station", 60, {"sun": 2.0})):
        x = total(**kw)
        s.put(4, f"{name} sigma", x, ".1f", "GWh")
        s.put(4, f"{name} P90 gain", Z90 * (s0 - x), ".1f", "GWh")
        s.put(4, f"{name} cost", cost / (Z90 * (s0 - x)), ".0f")
    # 5 time and energy availability of one turbine
    s.put(5, "hours", 0.03 * 8760, ".0f", "h")
    s.put(5, "lost", 263 * 3.9, ",.0f", "MWh")
    s.put(5, "year", 1.9 * 8760, ",.0f", "MWh")
    s.put(5, "share", 100 * 263 * 3.9 / (1.9 * 8760), ".1f", "%")
    # 6 layouts
    s.put(6, "yearly worth", 9 * 60, ".0f")
    s.put(6, "delay cost", 129 * 60, ",.0f")
    s.put(6, "expected delay", 0.35 * 129 * 60, ",.0f")
    s.put(6, "expected gain", 0.65 * 9 * 60, ".0f")
    s.put(6, "years to win back", 0.35 * 129 / (0.65 * 9), ".1f")
    # 7 forecasts
    for h, a, b, per in ((1, 5.1, 4.0, 3.6), (6, 5.2, 6.3, 8.0), (24, 5.1, 8.1, 10.5), (48, 5.3, 9.0, 12.0)):
        s.put(7, f"skill {h}", 100 * (1 - b / per), ".0f", "%")
    s.put(7, "skill A", 100 * (1 - 5.1 / 10.5), ".0f", "%")
    # 8 first year
    w, x = WIND * 0.97 ** S, SUN * 1.01
    s.put(8, "wind of the year", w, ".1f", "GWh")
    s.put(8, "sun of the year", x, ".1f", "GWh")
    # only the part of a loss beyond the allowance of the model
    cable, orders = 3.4 - 0.4, 3.5 - 0.01 * WIND
    s.put(8, "cable beyond the model", cable, ".1f", "GWh")
    s.put(8, "orders beyond the model", orders, ".1f", "GWh")
    y = w + x - cable - orders - 1.5
    s.put(8, "expected", y, ".1f", "GWh")
    s.put(8, "rest", 203 - y, ".1f", "GWh")
    s.put(8, "rest share", 100 * (203 - y) / y, ".1f", "%")
    s.put(8, "simple gap", 100 * (1 - 203 / NET), ".1f", "%")
    # 9 statement
    s1 = math.hypot(s0, 8)
    s.put(9, "one-year sigma", s1, ".1f", "GWh")
    s.put(9, "P90 one year", NET - Z90 * s1, ".0f", "GWh")
    s10 = math.hypot(s0, 8 / math.sqrt(10))
    s.put(9, "P90 ten years", NET - Z90 * s10, ".0f", "GWh")
    return s


def main() -> None:
    sheet().emit()
    csv("appx-p3-duration.csv", "h,p", CURVE)


if __name__ == "__main__":
    main()
