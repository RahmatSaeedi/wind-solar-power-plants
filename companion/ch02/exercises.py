"""Chapter 2 (rewrite 2026-12): numbers in the answers of the exercises and examples.

Run from the project root:   python -m companion.ch02.exercises
"""
from __future__ import annotations

import math
import statistics as st

H = 8760


def phi(z):
    """Share of a normal distribution below z standard deviations."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def rss(*parts):
    """Root of the sum of squares."""
    return math.sqrt(sum(p * p for p in parts))


def variant(cap=80, e_gen=289_842, lost=2_363, u=10.1):
    """The 80 MW page, corrected: delivered MWh, capacity factor, U and P90 in GWh."""
    e = e_gen - lost
    return e, e / (cap * H), 2 * u, e / 1000 - 1.2816 * u


def main():
    e = 20 * 1850 * 0.84
    print(f"small PV: {e:,.0f} MWh, u {rss(4, 3):.1f} %, U {2 * 0.05 * e:,.0f}, "
          f"P90 {e * (1 - 1.2816 * 0.05):,.0f}, CF {e / (16 * H):.3f}")
    v50 = 14.5 * 0.5144
    v = v50 * 2 ** 0.15
    p = 0.5 * 1.10 * v ** 3
    uv = rss(2.5, math.log(2) * 3)
    print(f"mast: v50 {v50:.2f}, v100 {v:.2f} m/s, {p:.0f} W/m2, u(v) {uv:.2f} %, "
          f"u(P) {3 * uv:.1f} % = {p * 3 * uv / 100:.0f} W/m2")
    u = 0.015 * 293
    print(f"loss test: u {u:.1f} kW, U {2 * u:.1f}, chance above 290 = {phi(3 / u):.2f}")
    d = variant()
    print(f"80 MW page: {d[0]:,} MWh, CF {d[1]:.3f}, U {d[2]:.1f}, P90 {d[3]:.1f} GWh; "
          f"page CF {289_840 / (110 * H):.3f}, page P90 {289.8 + 1.28 * 10.1:.1f}")
    print(f"E06 toe: {290 / 11.63:.1f} thousand t; fuel at 40 % {290 / 11.63 / 0.4:.1f}")
    print(f"E07 {328 * 0.3048:.1f} m, {30 * 0.5144:.1f} m/s, {14.7 * 6.895:.0f} kPa")
    print(f"E08 CF {289_842 / (100 * H):.4f} and {289_842 / (100 * 8784):.4f}")
    print(f"E09 cell {314 * 3.2:.1f} Wh, cells {40e6 / (314 * 3.2):,.0f}")
    print(f"E10 {(60 + 66 + 75 + 72) / 6:.1f} MWh")
    print(f"E11 {0.15 * 300e3 * 0.036:.0f} N m")
    print(f"E12 {(5 ** 3 + 11 ** 3) / 2:.0f} against {8 ** 3}: {(125 + 1331) / 2 / 512:.2f}")
    print(f"E13 worst {4 * 0.3 + 0.5:.1f}, rss {rss(0.3, 0.3, 0.3, 0.3, 0.5):.2f} mm")
    print(f"E14 {rss(3, 3):.2f} m/s")
    print(f"E16 worst 0.6 %, rss {rss(0.2, 0.2, 0.2):.3f} %, "
          f"{289.8 * rss(0.2, 0.2, 0.2) / 100:.2f} GWh")
    print(f"E17 {0.005 * 933 + 0.2:.2f} V = {(0.005 * 933 + 0.2) / 933:.2%}")
    r = [7.02, 7.10, 7.05, 7.12, 7.06]
    print(f"E18 mean {st.mean(r):.2f}, s {st.stdev(r):.3f}, u {st.stdev(r) / 5 ** 0.5:.3f}")
    parts = (0.75, 2 / 3 ** 0.5, 0.5 / 3 ** 0.5)
    print("E19 parts", [round(x, 2) for x in parts], f"u {rss(*parts):.2f} %, "
          f"U {2 * rss(*parts):.1f} %")
    print(f"E20 u {0.05 * 126:.1f}, U {0.1 * 126:.1f}, P90 {126 * (1 - 1.2816 * 0.05):.1f}")
    base, a, b = rss(9.35, 3.89), rss(9.35 * 2 / 3, 3.89), rss(9.35, 3.89 / 2)
    print(f"E21 u {base:.1f} -> A {a:.1f}, B {b:.1f}; P90 up A {1.2816 * (base - a):.1f}, "
          f"B {1.2816 * (base - b):.1f} GWh")
    print(f"E22 chance below 98.5 at 98.6: {phi(-0.1 / 0.139):.2f}")
    print(f"E23 u {0.008 * 550:.1f} W each, difference {rss(4.4, 4.4):.1f} W, "
          f"ratio {3.7 / rss(4.4, 4.4):.1f}")
    rho = 81_500 / (287.05 * 285.15)
    print(f"E24 rho {rho:.3f}, ratio {rho / 1.225:.3f}")
    print(f"E27 {2 * math.pi * math.sqrt(40 / 9.81):.1f} s")
    print("E28", [round(rss(3 / math.sqrt(n), 2), 2) for n in (1, 10, 100, 10_000)])
    print(f"self tests: 343 A {0.015 * 343 + 0.5:.2f} A; 7.10 mV "
          f"{7100 / 8.62:.0f} and {7100 / 9:.0f} W/m2; P90 {280 - 1.2816 * 14:.0f}; "
          f"94,000 MWh {94_000 / (60 * H):.3f} {94_000 / (40 * H):.3f}; "
          f"33 kV peak {33 * 2 ** 0.5:.1f}; torque")


if __name__ == "__main__":
    main()
