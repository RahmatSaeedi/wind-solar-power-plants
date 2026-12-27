"""Appendix X - numbers of the Part II mastery test (chapters 6 to 11).

Run from the project root:   python -m companion.appx.mastery_part2
Writes companion/appx/expected/mastery_part2.txt and the data of one figure.
All situations are invented for the test; the module is PVM-550 of chapter 10.
"""
from __future__ import annotations

import math

import numpy as np

from companion.appx.common import csv
from companion.appx.mastery import Sheet
from companion.appx.mastery_part1 import annuity
from plantp import pvcell as pc

DS = pc.PVM_550_DS
# question 6: hours, wind MW, sun MW at 33 kV
DAY = [(10, 22, 0), (4, 35, 30), (5, 57, 48), (5, 40, 10)]
FIXED, SQUARE, OWN, CAP = 0.15, 1.9, 0.40, 100.0


def strings(g=820.0, t=48.0, n=26):
    """Voltage of four strings on one current grid: sound, one module short,
    6 ohm extra in a joint, 8 % less light."""
    ref = pc.fit(DS)
    m = pc.at_conditions(ref, g, t, DS.alpha_isc)
    dim = pc.at_conditions(ref, 0.92 * g, t, DS.alpha_isc)
    i = np.linspace(0, m.isc, 1200)
    with np.errstate(all="ignore"):
        v = n * m.v(i)
        w = n * dim.v(np.minimum(i, dim.isc))
    return i, {"1": v, "2": v * (n - 1) / n, "3": v - 6 * i, "4": np.where(i <= dim.isc, w, np.nan)}


def best(i, v):
    p = np.where(np.isnan(v), 0, i * v)
    k = int(p.argmax())
    return p[k] / 1000, v[k], i[k]


def poc(wind, sun):
    """Power at the connection point (MW): (before the cap, after the cap)."""
    p = wind + sun
    x = p - FIXED - SQUARE * (p / 100) ** 2 - OWN
    return x, min(x, CAP)


def day(extra_sun=0.0):
    gross = sum(h * (w + s * (1 + extra_sun)) for h, w, s in DAY)
    before = sum(h * poc(w, s * (1 + extra_sun))[0] for h, w, s in DAY)
    after = sum(h * poc(w, s * (1 + extra_sun))[1] for h, w, s in DAY)
    return gross, before, after


def sheet() -> Sheet:
    s = Sheet(2)
    # 1 trace of one block at one hour
    dc = 6.006 * 0.82 * (1 - 0.0034 * 27) * 0.98 * 0.97
    s.put(1, "expected DC", dc, ".2f", "MW")
    s.put(1, "DC ratio", 100 * 3.96 / dc, ".0f", "%")
    s.put(1, "AC ratio", 100 * 3.89 / 3.96, ".1f", "%")
    # 2 inverter on a hot day with low voltage
    limit = 5.0 * 0.93
    q = math.sqrt(limit ** 2 - 4.6 ** 2)
    need = 4.6 * math.tan(math.acos(0.95))
    s.put(2, "MVA limit", limit, ".2f", "MVA")
    s.put(2, "Q available", q, ".2f", "Mvar")
    s.put(2, "Q needed", need, ".2f", "Mvar")
    s.put(2, "P allowed", limit * 0.95, ".2f", "MW")
    s.put(2, "power given up", 10 * (4.6 - limit * 0.95), ".1f", "MW")
    # 3 gearbox with ratio 80
    p, w = 5.21e6, 1155 * 2 * math.pi / 60
    s.put(3, "ratio", 1155 / 11.5, ".1f")
    s.put(3, "torque now", p / w / 1e3, ".1f", "kN m")
    n2 = 11.5 * 80
    s.put(3, "speed", n2, ".0f", "rpm")
    s.put(3, "torque new", p / (n2 * 2 * math.pi / 60) / 1e3, ".1f", "kN m")
    s.put(3, "increase", 100 * (1155 / n2 - 1), ".0f", "%")
    s.put(3, "frequency", 57.75 * n2 / 1155, ".0f", "Hz")
    s.put(3, "voltage", 690 * n2 / 1155, ".0f", "V")
    s.put(3, "current", 4518 * 1155 / n2, ",.0f", "A")
    s.put(3, "power at the old current", 5.0 * n2 / 1155, ".2f", "MW")
    # 4 four strings
    i, v = strings()
    base = round(best(i, v["1"])[0], 2)
    for k in "1234":
        s.put(4, f"power {k}", best(i, v[k])[0], ".2f", "kW")
        if k != "1":
            s.put(4, f"loss {k}", 100 * (1 - round(best(i, v[k])[0], 2) / base), ".1f", "%")
    # 5 converters in a fault
    unit = 5.5e6 / (math.sqrt(3) * 33e3)
    s.put(5, "rated", unit, ".0f", "A")
    s.put(5, "eleven units", 11 * 1.1 * unit / 1e3, ".2f", "kA")
    s.put(5, "wrong", 11 * 6 * unit / 1e3, ".1f", "kA")
    # 6 gross and delivered
    gross, before, after = day()
    s.put(6, "gross", gross, ",.0f", "MWh")
    s.put(6, "noon before the cap", poc(57, 48)[0], ".1f", "MW")
    s.put(6, "clipped", before - after, ".0f", "MWh")
    s.put(6, "delivered", after, ",.0f", "MWh")
    s.put(6, "losses and own use", gross - before, ".0f", "MWh")
    s.put(6, "share", 100 * (1 - after / gross), ".1f", "%")
    for h, w, x in DAY:
        s.put(6, f"poc {w}+{x}", poc(w, x)[1], ".1f", "MW")
    # 7 cleaner glass on the same day
    g2, _, a2 = day(0.03)
    s.put(7, "extra at 33 kV", g2 - gross, ".1f", "MWh")
    s.put(7, "extra delivered", a2 - after, ".1f", "MWh")
    s.put(7, "share", 100 * (a2 - after) / (g2 - gross), ".0f", "%")
    # 8 quiet mode at 10 rpm
    s.put(8, "sound", 50 * math.log10(10 / 11.5), ".1f", "dB")
    s.put(8, "torque at full power", 100 * (11.5 / 10 - 1), ".0f", "%")
    s.put(8, "power", 5 * 10 / 11.5, ".2f", "MW")
    s.put(8, "1P", 10 / 60, ".3f", "Hz")
    s.put(8, "3P", 3 * 10 / 60, ".2f", "Hz")
    s.put(8, "tip speed", 10 * 2 * math.pi / 60 * 75, ".1f", "m/s")
    s.put(8, "speed that leaves best tip ratio", 10 * 2 * math.pi / 60 * 75 / 8.5, ".1f", "m/s")
    # 9 three ways to more energy
    yaw = 0.7 * (1 - math.cos(math.radians(6)) ** 2) * 188.2
    s.put(9, "yaw", yaw, ".2f", "GWh")
    s.put(9, "cable", 0.003 * 111, ".2f", "GWh")
    s.put(9, "glass", 0.01 * 111, ".2f", "GWh")
    for name, cost, e in (("yaw", 60, yaw), ("cable", 900, 0.333), ("glass", 85, 1.11)):
        s.put(9, f"{name} cost", cost / e, ",.0f")
    s.put(9, "cable, 20 years", 900 / (20 * 0.333), ".0f")
    s.put(9, "cable, 20 years at 7 %", 900 / (annuity(0.07, 20) * 0.333), ".0f")
    return s


def main() -> None:
    sheet().emit()
    i, v = strings()
    pick = range(0, len(i), 12)
    csv("appx-p2-iv.csv", "i,v1,v2,v3,v4",
        [[f"{i[k]:.3f}"] + [("nan" if not v[n][k] >= 600 else f"{v[n][k]:.1f}") for n in "1234"] for k in pick if v["1"][k] > 0])


if __name__ == "__main__":
    main()
