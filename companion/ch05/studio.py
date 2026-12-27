"""Part I design studio: 80 MW today or 100 MW one year later.

Run from the project root:   python -m companion.ch05.studio
Writes companion/ch05/expected/studio.txt and diagrams/data/ch05-r-studio.csv.
Data: Plant P Reference Data Pack 1.1.0 (synthetic), hourly model of chapter 5.
"""
from __future__ import annotations

import numpy as np

from companion.ch05 import lessons, step3_model as m
from companion.ch05.common import EXPECTED, csv
from plantp import datapack, screening as sc

PRICE, OPEX, CAPEX, RATE, YEARS = 70.0, 4000.0, 170_200.0, 0.07, 25     # u/MWh, k u, k u
SHARE = 900.0                                                            # k u, network share


def annuity(rate=RATE, n=YEARS):
    return (1 - (1 + rate) ** -n) / rate


def value(energy_gwh):
    """Net present value (k u) of the plant for a constant yearly energy."""
    return (energy_gwh * PRICE - OPEX) * annuity() - CAPEX


def compare(energy_gwh, above_mwh, share=SHARE):
    """(gain of the higher cap, cost of one year, cost of waiting) in k u, today's money."""
    gain = above_mwh * PRICE / 1000 * annuity()
    year = value(energy_gwh) * (1 - 1 / (1 + RATE))
    return gain, year, year + share


def main():
    out = []
    say = out.append
    h, pv, wind = lessons.hourly()
    gen = pv + wind
    above = np.maximum(gen - 80, 0)
    say(f"energy {gen.sum() / 1000:.2f} GWh, above 80 MW {above.sum():.1f} MWh in {(gen > 80).sum()} h, "
        f"largest {gen.max():.1f} MW, largest wind {wind.max():.1f}, largest solar {pv.max():.1f} MW")
    for lo in (80, 85, 90, 95):
        k = (gen > lo) & (gen <= lo + 5)
        say(f"  {lo}-{lo + 5} MW: {k.sum()} h, mean {gen[k].mean():.1f} MW")
    hours = sorted(set(h.index.hour[gen > 80]))
    say(f"  hours of the day: {hours[0]} to {hours[-1]}")
    say(f"annuity {annuity():.3f}")
    old = np.asarray(sc.pv_ac_power_mw(h["ghi_wm2"], 60, 50)) + 0.88 * 12 * np.interp(
        h["ws_100m_ms"], lessons.VS, lessons.PK) / 1000
    e_old, a_old = old.sum() / 1000, float(np.maximum(old - 80, 0).sum())
    rho = m.air_density(h["p_hpa"], h["t_air_c"])
    rows = [("chapter 5 model", gen.sum() / 1000, float(above.sum())),
            ("chapter 1 model", e_old, a_old),
            ("mixed: energy 5, above 1", gen.sum() / 1000, a_old)]
    for s in (0.97, 1.03):
        x = pv + lessons.farm(h["ws_100m_ms"] * s, rho)
        rows.append((f"wind speed x {s}", x.sum() / 1000, float(np.maximum(x - 80, 0).sum())))
    for name, e, a in rows:
        gain, year, wait = compare(e, a)
        say(f"{name:26s} {e:7.2f} GWh {a:6.0f} MWh  value {value(e):7.0f}  gain {gain:5.0f}  "
            f"year {year:5.0f}  waiting {wait:5.0f}  80 MW better by {wait - gain:5.0f} k u")
    e, a = rows[0][1:]
    direct = value(e - a / 1000) - (value(e) / (1 + RATE) - SHARE)
    say(f"direct difference of the two values {direct:.0f} k u; share for equal value "
        f"{compare(e, a)[0] - compare(e, a)[1]:.0f} k u")
    tail = np.sort(gen)[::-1][:260]
    csv("ch05-r-studio.csv", "h,p", [(k, f"{x:.2f}") for k, x in enumerate(tail)])
    text = "\n".join(out) + "\n"
    (EXPECTED / "studio.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
