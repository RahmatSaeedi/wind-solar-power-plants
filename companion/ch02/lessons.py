"""Chapter 2 (rewrite 2026-12): numbers printed in the lessons.

Run from the project root:   python -m companion.ch02.lessons
Writes companion/ch02/expected/lessons.txt. Data: Plant P Reference Data Pack 1.0.0
(synthetic year), scenario S0. Tolerances, instrument limits and prices are teaching values.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plantp import datapack, screening as sc  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "diagrams" / "data"
R_DRY_AIR = 287.05                     # J/(kg K)
PRICE = 70.0                           # u/MWh, as in chapters 1 and 21


def phi(z: float) -> float:
    """Normal distribution: probability of a value below z standard deviations."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def data():
    h, curve = datapack.load_hourly(), datapack.load_power_curve()
    ws = h["ws_100m_ms"].to_numpy()
    raw = float(np.interp(ws, curve["wind_speed_ms"], curve["power_kw"]).sum())
    return h, curve, ws, raw


def page_steps(h, raw_kwh):
    """The consultant's page, then one correction at a time; energies in MWh."""
    ghi = float(h["ghi_wm2"].sum()) / 1000
    loss = sc.PR_DC * sc.ETA_INVERTER
    wind = raw_kwh * 12 * (1 - sc.WIND_LOSS)            # kWh
    day = round(ghi / 365, 3) * 365                     # rounded daily mean, times 365
    draft_pv = 50 * day * loss * 0.93
    steps = [("page", draft_pv + wind / 1e6)]
    steps.append(("wind in MWh", draft_pv + wind / 1e3))
    steps.append(("temperature once", 50 * day * loss + wind / 1e3))
    steps.append(("60 MWp", 60 * day * loss + wind / 1e3))
    steps.append(("no early rounding", 60 * ghi * loss + wind / 1e3))
    pv = np.asarray(sc.pv_ac_power_mw(h["ghi_wm2"], 60, 50))
    steps.append(("inverter limit", float(pv.sum()) + wind / 1e3))
    return steps


def row_stack(n=26, width=1134.0, t_w=2.0, gap=20.0, t_g=1.0, seed=2, draws=200_000):
    """Length of a row of n modules (mm): nominal, worst case, root of squares, and the
    half-width that holds 99.73 % of rows when every part is spread evenly in its limits."""
    nominal = n * width + (n - 1) * gap
    worst = n * t_w + (n - 1) * t_g
    rss = math.sqrt(n * t_w ** 2 + (n - 1) * t_g ** 2)
    rng = np.random.default_rng(seed)
    dev = np.zeros(draws)
    for _ in range(n):
        dev += rng.uniform(-t_w, t_w, draws)
    for _ in range(n - 1):
        dev += rng.uniform(-t_g, t_g, draws)
    even = float(np.quantile(np.abs(dev), 0.9973))
    if n == 26:
        dens, edges = np.histogram(dev, bins=np.arange(-30, 31, 1.0), density=True)
        rows = [f"{x:.1f},{y:.5f}" for x, y in zip(edges, list(dens) + [0.0])]
        (DATA / "ch02-les-tolerance.csv").write_text(
            "dev_mm,density\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    return dict(nominal=nominal, worst=worst, rss=rss, even=even)


def rotor_torque(p_mw=5.0, rpm=11.5):
    omega = rpm * 2 * math.pi / 60
    return omega, p_mw / omega           # rad/s, MN m


def below_guarantee(measured, limit=98.5, u=0.139):
    """Chance that the true efficiency is below the limit (normal, no other knowledge)."""
    return phi((limit - measured) / u)


def lender(limit=277.0, p50=273.3, u=10.0):
    """Chance that the long-term mean energy (GWh) is below the lender's limit."""
    return phi((limit - p50) / u)


def near_rated(curve, v0=12.0, u=0.6, draws=400_000, seed=5):
    """u of the power (kW) near rated speed: by the slope, by Monte Carlo, and the mean shift."""
    kw = lambda v: np.interp(v, curve["wind_speed_ms"], curve["power_kw"])
    slope = float(kw(v0 + 0.05) - kw(v0 - 0.05)) / 0.1
    p = kw(np.random.default_rng(seed).normal(v0, u, draws))
    return slope * u, float(p.std()), float(p.mean() - kw(v0))


def main() -> None:
    h, curve, ws, raw = data()
    out = ["page of the consultant, one correction at a time (MWh)"]
    prev = None
    for name, e in page_steps(h, raw):
        out.append(f"  {name:20s} {e:12,.1f}" + ("" if prev is None else f"  {e - prev:+12,.1f}"))
        prev = e
    omega, torque = rotor_torque()
    out += [f"rotor at 11.5 rpm: {omega:.3f} rad/s, torque {torque:.2f} MN m"]
    for n in (1, 4, 13, 26):
        s = row_stack(n)
        out.append(f"row of {n:2d}: nominal {s['nominal']:,.0f} mm, worst +-{s['worst']:.0f}, "
                   f"rss +-{s['rss']:.1f}, even spread 99.73 % +-{s['even']:.1f}")
    rss = math.sqrt(3) * 0.2 / 100
    e_mwh = page_steps(h, raw)[-1][1]
    out.append(f"metering chain: rss {100 * rss:.2f} %, {rss * e_mwh:,.0f} MWh, "
               f"{rss * e_mwh * PRICE:,.0f} u a year")
    eta_u = 98.5 * math.sqrt(2) * 0.10 / 100
    out.append(f"efficiency: u = {eta_u:.3f} points, U = {2 * eta_u:.2f}")
    for name, m in (("T1", 98.4), ("T2", 98.8), ("T3", 98.1)):
        out.append(f"  {name} {m}: chance below 98.5 = {100 * below_guarantee(m, u=eta_u):.1f} %")
    rho_h = h["p_hpa"] * 100 / (R_DRY_AIR * (h["t_air_c"] + 273.15))
    rho_m = h["p_hpa"].mean() * 100 / (R_DRY_AIR * (h["t_air_c"].mean() + 273.15))
    out.append(f"density: from means {rho_m:.4f}, mean of hours {rho_h.mean():.4f} kg/m3")
    curve_kw = lambda v: float(np.interp(v, curve["wind_speed_ms"], curve["power_kw"]))
    out.append(f"power curve: 4 m/s {curve_kw(4):.0f} kW, 7 m/s {curve_kw(7):.0f}, "
               f"10 m/s {curve_kw(10):.0f}, mean of 4 and 10 "
               f"{(curve_kw(4) + curve_kw(10)) / 2:.0f}")
    out.append(f"power curve: 11 m/s {curve_kw(11):.0f} kW, 12.5 m/s {curve_kw(12.5):.0f}, "
               f"14 m/s {curve_kw(14):.0f}, mean of 11 and 14 "
               f"{(curve_kw(11) + curve_kw(14)) / 2:.0f}")
    part = lambda f: float(np.interp(ws * f, curve["wind_speed_ms"], curve["power_kw"]).sum()
                           * 12 * (1 - sc.WIND_LOSS) / 1e6)
    lo, mid, hi = part(0.95), part(1.0), part(1.05)
    out.append(f"wind part: speeds x0.95 {lo:.1f}, x1 {mid:.1f}, x1.05 {hi:.1f} GWh, "
               f"slope {(hi - lo) / mid / 0.10:.2f}")
    a, b, c = near_rated(curve)
    out.append(f"12 m/s, u 0.6 m/s: u of power by slope {a:.0f} kW, Monte Carlo {b:.0f}, "
               f"mean shift {c:.0f}")
    out.append(f"chance below 277 GWh: centre 289.7 {100 * lender(p50=289.7, u=10.1):.0f} %, "
               f"centre 273.3 {100 * lender():.0f} %")
    text = "\n".join(out) + "\n"
    (HERE / "expected" / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
