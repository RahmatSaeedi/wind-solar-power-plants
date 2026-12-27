"""Chapter 1: results added after the first review round (second method where possible).

Run from the project root:   python -m companion.ch01.review_check
Writes companion/ch01/expected/review_check.txt
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from companion.ch01.lessons import OFF, PEAK, curtailed, series

HERE = Path(__file__).resolve().parent
WINDOW, ONE_WAY, POWER = 32.0, 0.86 ** 0.5, 20.0      # MWh, -, MW


def fillings(total, limit):
    """Hour-by-hour battery fed only by the surplus above the limit; empties when it can."""
    soc = stored = 0.0
    for p in total:
        charge = min(max(p - limit, 0.0), POWER, (WINDOW - soc) / ONE_WAY)
        soc += charge * ONE_WAY
        stored += charge * ONE_WAY
        out = min(max(limit - p, 0.0), POWER, soc * ONE_WAY)
        soc -= out / ONE_WAY
    return stored / WINDOW


def main() -> None:
    pv, wind, hour = series()
    t = pv + wind
    out = [f"largest wind {wind.max():.1f} MW, largest sum {t.max():.1f} MW"]
    for name, x in (("60 wind + 50 PV", t), ("110 wind", wind * 110 / 60), ("110 PV", pv * 2.2)):
        out.append(f"{name:16s} {x.sum() / 1e3:6.1f} GWh, use {x.sum() / 876e3:.2f}, "
                   f"below 10 MW {(x < 10).sum()} h, above 80 MW "
                   f"{100 * curtailed(x, 80)[0] / x.sum():.1f} %")
    for limit in (100, 80):
        s = curtailed(t, limit)[0]
        out.append(f"limit {limit}: surplus {s:.1f} MWh, at most {s * ONE_WAY / WINDOW:.2f} "
                   f"fillings, hour by hour {fillings(t, limit):.2f}")
    day = np.arange(t.size) // 24
    out.append("least energy before 18:00 on any day: "
               f"{np.bincount(day, t * (hour < 18)).min():.0f} MWh")
    price = np.where((hour >= 18) & (hour < 22), PEAK, OFF)
    sold, flat = (t * price).sum() / t.sum(), price.mean()
    out.append(f"tariff 2: mean of hours {flat:.1f}, mean of sales {sold:.1f}; below 70 by "
               f"{100 * (1 - sold / 70):.1f} %, of this price level {100 * (1 - flat / 70):.1f} %")
    month = np.repeat(np.arange(1, 13), np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) * 24)
    low = [m for m in range(1, 13) if pv[month == m].mean() < pv.mean()
           and wind[month == m].mean() < wind.mean()]
    out.append(f"months with both below their yearly mean power: {low}")
    out.append("wind by month: " + ", ".join(f"{wind[month == m].mean():.1f}" for m in range(1, 13))
               + f"; year {wind.mean():.1f}")
    out.append(f"hours with output: PV {(pv > 0).sum()}, sum {(t > 0).sum()}")
    text = "\n".join(out) + "\n"
    (HERE / "expected" / "review_check.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
