"""Appendix X - numbers of the Part I mastery test (chapters 1 to 5).

Run from the project root:   python -m companion.appx.mastery_part1
Writes companion/appx/expected/mastery_part1.txt and the data of one figure.
All situations are invented for the test; question 4 uses the hourly solar
model of chapter 5 on data pack 1.1.0 (synthetic).
"""
from __future__ import annotations

import math

import numpy as np

from companion.appx.common import csv
from companion.appx.mastery import Sheet
from companion.ch05 import lessons

DAY = "2023-06-16"                      # the smoothest day of the synthetic year


def cable_rise(r_ohm_km=0.0778, amps=400.0, h=12.0, d_m=0.040):
    """Temperature rise (K) of a bare cable in air: heat made = heat given off."""
    return (r_ohm_km / 1000 * amps ** 2) / (h * math.pi * d_m)


def clock_shift():
    """Solar power of one day (MW) and the same day with labels one hour late."""
    h, pv, _ = lessons.hourly()
    day = np.asarray(pv, float)[h.index.strftime("%Y-%m-%d") == DAY]
    return day, np.roll(day, 1)


def pump(volume_m3_month=300.0, head_m=60.0, eff=0.45, price=70.0):
    """(kWh a year, money units a year) of a well pump."""
    kwh = 1000 * 9.81 * volume_m3_month * 12 * head_m / eff / 3.6e6
    return kwh, kwh / 1000 * price


def annuity(rate, years):
    return (1 - (1 + rate) ** -years) / rate


def heating(step_h, start=20.0, final=38.0, tau=3.0, hours=2.0):
    """Explicit Euler for dT/dt = (final - T)/tau."""
    t = start
    for _ in range(round(hours / step_h)):
        t += (final - t) / tau * step_h
    return t


def sheet() -> Sheet:
    s = Sheet(1)
    # 1 cable: ohm per kilometre
    s.put(1, "heat per metre", 0.0778e-3 * 400 ** 2, ".1f", "W/m")
    s.put(1, "rise", cable_rise(), ".1f", "K")
    s.put(1, "wrong rise", cable_rise() * 1000, ",.0f", "K")
    # 2 the same cable at its own temperature
    base = cable_rise()                       # r = base (1 + a (20 + r)) with air at 40 C
    s.put(2, "rise with hot resistance", base * (1 + 0.00403 * 20) / (1 - 0.00403 * base), ".1f", "K")
    # 3 capacity factors
    mean = 60 * 0.36 + 50 * 0.22
    s.put(2, "sun on the cable", 0.9 * 1000 * 0.040, ".0f", "W/m")
    s.put(2, "sun, rise alone", 0.9 * 1000 * 0.040 / (12 * math.pi * 0.040), ".0f", "K")
    s.put(3, "mean power", mean, ".1f", "MW")
    s.put(3, "on 110 MW", 100 * mean / 110, ".1f", "%")
    s.put(3, "on 100 MW", 100 * mean / 100, ".1f", "%")
    s.put(3, "energy", mean * 8.76, ".1f", "GWh")
    # 4 clock
    s.put(4, "daily sum", clock_shift()[0].sum(), ".0f", "MWh")
    # 5 uncertainty of a sum
    wind, sun = 177.08, 273.52 - 177.08
    uw, us = 1.6 * 0.03 * wind, 0.02 * sun
    s.put(5, "sun energy", sun, ".2f", "GWh")
    s.put(5, "wind part", uw, ".1f", "GWh")
    s.put(5, "sun part", us, ".1f", "GWh")
    s.put(5, "together", math.hypot(uw, us), ".1f", "GWh")
    s.put(5, "relative", 100 * math.hypot(uw, us) / 273.52, ".1f", "%")
    s.put(5, "capacity factor", 100 * 273.52 / 876, ".1f", "%")
    s.put(5, "density", 100 * (1 - 1.056 / 1.225), ".1f", "%")
    # 6 pumps
    ka, ca = pump(eff=0.45)
    kb, cb = pump(eff=0.62)
    s.put(6, "energy A", ka, ",.0f", "kWh")
    s.put(6, "energy B", kb, ",.0f", "kWh")
    s.put(6, "saving", ca - cb, ".1f")
    s.put(6, "annuity", annuity(0.07, 15), ".3f")
    s.put(6, "value", (ca - cb) * annuity(0.07, 15), ".0f")
    s.put(6, "times", 2500 / ((ca - cb) * annuity(0.07, 15)), ".0f")
    # 7 step length
    exact = 38 - 18 * math.exp(-2 / 3)
    s.put(7, "exact", exact, ".2f")
    for dt in (2, 1, 0.5):
        s.put(7, f"step {dt}", heating(dt), ".2f")
        s.put(7, f"error {dt}", heating(dt) - exact, ".2f")
    s.put(7, "step for 0.1", 0.5 * 0.1 / (heating(0.5) - exact), ".2f", "h")
    s.put(7, "check 5 min", heating(1 / 12) - exact, ".2f")
    # 8 programme
    s.put(8, "expected cost", 0.3 * 3 * 35, ".1f")
    s.put(8, "break-even", 100 * 60 / (3 * 35), ".0f", "%")
    # 9 a wind number without its height
    r = (100 / 60) ** 0.2
    s.put(9, "at the hub", 7.4 * r, ".1f", "m/s")
    s.put(9, "power", 100 * (r ** 3 - 1), ".0f", "%")
    return s


def main() -> None:
    sheet().emit()
    true, late = clock_shift()
    csv("appx-p1-clock.csv", "hour,diff", [(h, f"{late[h] - true[h]:.2f}") for h in range(5, 20)])


if __name__ == "__main__":
    main()
