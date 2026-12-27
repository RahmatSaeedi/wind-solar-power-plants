"""Appendix X - numbers of the Part VI mastery test (chapters 29 to 33).

Run from the project root:   python -m companion.appx.mastery_part6
Writes companion/appx/expected/mastery_part6.txt.
Eight turbines of the invented plant "Gardaneh"; every input is a teaching value.
"""
from __future__ import annotations

import math

from companion.appx.mastery import Sheet
from plantp import structures, wind


def crane_chart(r):
    """Rated load (t) between the points of a small teaching chart."""
    pts = [(22, 160.0), (26, 130.0), (30, 105.0)]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if a <= r <= b:
            return x + (y - x) * (r - a) / (b - a)
    raise ValueError(r)


def sheet() -> Sheet:
    s = Sheet(6)
    # 1 a foundation and a water level nobody asked for
    lift = 9.81 * 1.5 * math.pi * 100 / 1000
    s.put(1, "uplift", lift, ".1f", "MN")
    for name, v in (("dry", 34.0), ("wet", 34.0 - lift)):
        e, a, p = structures.foundation_pressure(v * 1000, 160e3, 10.0)
        s.put(1, f"weight {name}", v, ".1f", "MN")
        s.put(1, f"e {name}", e, ".1f", "m")
        s.put(1, f"area {name}", a, ".0f", "m2")
        s.put(1, f"pressure {name}", p, ".0f", "kPa")
    # 2 one long pour
    rate = 8 * 8 * 60 / 80
    s.put(2, "rate", rate, ".0f", "m3/h")
    s.put(2, "hours", 500 / rate, ".1f", "h")
    s.put(2, "sound", wind.sound_pressure_level(108, 500, 0.002), ".1f", "dB(A)")
    s.put(2, "three trucks", 3 * 8 / rate * 60, ".0f", "min")
    # 3 no accidents yet
    s.put(3, "hours", 40 * 25 * 40, ".0f", "h")
    s.put(3, "upper rate", 3 / 40000 * 200000, ".0f")
    # 4 the crane steps back from the soft half of the pad
    load = 120 + 14
    s.put(4, "hook load", load, ".0f", "t")
    s.put(4, "use at 22 m", 100 * load / crane_chart(22), ".0f", "%")
    s.put(4, "chart at 28 m", crane_chart(28), ".1f", "t")
    s.put(4, "use at 28 m", 100 * load / crane_chart(28), ".0f", "%")
    # 6 water for a fire and after it
    s.put(6, "duration", 100000 / 1800, ".0f", "min")
    s.put(6, "missing time", 70 - 100000 / 1800, ".0f", "min")
    s.put(6, "missing water", 1.8 * 70 - 100, ".0f", "m3")
    s.put(6, "runoff", 0.8 * 100 + 0.020 * 1500, ".0f", "m3")
    s.put(6, "runoff 70", 0.8 * 126 + 30, ".0f", "m3")
    # 7 construction water
    wells = 0.9 * 86.4 * 300
    s.put(7, "wells", wells, ",.0f", "m3")
    s.put(7, "missing", 45000 - wells, ",.0f", "m3")
    s.put(7, "with half the dust water", 45000 - 14000 - wells, ",.0f", "m3")
    s.put(7, "a day", (31000 - wells) / 300, ".0f", "m3")
    s.put(7, "share mean year", 100 * (45000 + wells) / 60000, ".0f", "%")
    s.put(7, "share dry year", 100 * (45000 + wells) / 30000, ".0f", "%")
    # 8 more steel for more energy
    more = 60 * 2.2 + 20
    s.put(8, "more carbon", more, ".0f", "t")
    s.put(8, "more energy", 1.2 * 25, ".0f", "GWh")
    s.put(8, "of the addition", more / 30, ".1f", "g/kWh")
    s.put(8, "plant before", 61500 / (212 * 25), ".1f", "g/kWh")
    s.put(8, "plant after", (61500 + 8 * more) / (212 * 25 + 8 * 30), ".1f", "g/kWh")
    return s


def main() -> None:
    sheet().emit()


if __name__ == "__main__":
    main()
