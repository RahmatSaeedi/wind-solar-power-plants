"""Chapter 3 (rewrite 2026-12): answers of the exercises, self-tests and closing examples.

Run from the project root:   python -m companion.ch03.exercises
"""
from __future__ import annotations

import cmath
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plantp import datapack  # noqa: E402

HERE = Path(__file__).resolve().parent


def above(z):
    """Share of a normal distribution above z."""
    return 0.5 * math.erfc(z / math.sqrt(2))


def bayes(prior, sensitivity, false):
    return prior * sensitivity / (prior * sensitivity + (1 - prior) * false)


def gain(r, zeta):
    return 1 / math.hypot(1 - r * r, 2 * zeta * r)


def annuity(r, n):
    return (1 - (1 + r) ** -n) / r


def answers() -> dict:
    d = math.radians
    curve = datapack.load_power_curve()
    p71 = float(np.interp(7.103, curve["wind_speed_ms"], curve["power_kw"]))
    i_batt = (1200 - math.sqrt(1200**2 - 4 * 0.04 * 2e6)) / 0.08
    h, g = 4.6 * math.sin(d(30)), 4.6 * math.cos(d(30))
    s = h / math.tan(d(32.55))
    x3 = np.linalg.solve([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]], [8, -11, -3])
    fit = np.polyfit([0, 1, 2, 3], [1, 2, 2, 4], 1)
    sv = 230 * (10 * cmath.exp(-1j * d(36.87))).conjugate()
    return {
        "battery A": i_batt, "doubling years at 6 %": math.log(2) / math.log(1.06),
        "four sources of 90 dB": 90 + 10 * math.log10(4), "yearly payment M": 50 / annuity(0.06, 15),
        "row pitch m": g + s, "coverage": 4.6 / (g + s), "incidence cos": math.cos(d(9)),
        "three unknowns": [round(float(v), 6) for v in x3], "fit slope, intercept": [round(float(v), 3) for v in fit],
        "S": [round(sv.real), round(sv.imag)], "gain 1P, 3P": [gain(2 / 3, 0.02), gain(2.0, 0.02)],
        "weibull < 4, > 12, median": [1 - math.exp(-0.25), math.exp(-2.25), 8 * math.log(2) ** 0.5],
        "n_eff": 1000 * 0.1 / 1.9, "2 of 3": 3 * 0.81 * 0.1 + 0.729, "above 130": above(1.25),
        "bayes 1 %": bayes(0.01, 0.95, 0.02), "bayes dust": bayes(0.05, 0.95, 0.10),
        "bayes dust twice": bayes(bayes(0.05, 0.95, 0.10), 0.95, 0.10),
        "bayes 10 %": bayes(0.1, 0.9, 0.05), "bayes better sensor": bayes(0.02, 0.99, 0.05),
        "bayes fewer false": bayes(0.02, 0.9, 0.01), "100-year in 25 a": 1 - 0.99**25,
        "x100": 25.19 - 2.61 * math.log(-math.log(0.99)), "mean speed GWh": p71 * 12 * 8760 / 1e6,
        "MW for 468 A": 468 * math.sqrt(3) * 33e3 * 0.95 * 3 / 1e6,
        "pair with common cause": 1 - (0.0005 + 0.0045**2),
        "day length h": 2 * math.degrees(math.acos(-math.tan(d(34)) * math.tan(d(23.45)))) / 15,
        "transformer 6 h K, hours to 50 K": [72 * (1 - math.exp(-1.5)), -4 * math.log(1 - 50 / 72)],
        "two farms r 0.6, 0.2": [math.sqrt(450 + 450 * r) for r in (0.6, 0.2)],
        "80 MW: A, K, h": [80e6 / 3 / (math.sqrt(3) * 33e3 * 0.95), 40 * (491.1 / 369) ** 2,
                           -3 * math.log(1 - (369 / 491.1) ** 2)],
        "above 300 GWh": above((300 - 289.8) / 10.1), "damping doubled": gain(0.871, 0.02),
        "annuity 10 %, 10 a": annuity(0.10, 10), "wind only MW": 290 / 3.209,
    }


def main() -> None:
    def show(v):
        return ", ".join(f"{x:.4g}" for x in v) if isinstance(v, list) else f"{v:.4g}"
    text = "\n".join(f"{k}: {show(v)}" for k, v in answers().items()) + "\n"
    (HERE / "expected" / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
