"""Chapter 1 (rewrite 2026-12): every number printed in the lessons.

Run from the project root:   python -m companion.ch01.lessons
Writes companion/ch01/expected/lessons.txt and diagrams/data/ch01-les-*.csv.
Data: Plant P Reference Data Pack 1.0.0 (synthetic year), scenarios S0 and S1.
Prices and costs are teaching values in a fictional unit (chapter 21 uses the same).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plantp import datapack, project as pj, screening as sc  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "diagrams" / "data"

HOURS = 8760
FLAT, PEAK, OFF = 70.0, 126.0, 56.0        # u/MWh; peak 18:00-22:00
CAPITAL, DEVELOPMENT = 156.45, 6.5         # million u, with the battery; chapters 21 and 22
NETWORK = (("A", 3, ()), ("B", 14, ("A",)), ("C", 12, ("A",)), ("D", 8, ("A",)),
           ("E", 12, ("A",)), ("F", 6, ("D", "E")), ("G", 2, ("B",)),
           ("H", 6, ("G", "C")), ("I", 4, ("F", "H")))


def series():
    """Hourly PV and wind power (MW) of the synthetic year, and the hour of day."""
    s0, curve = datapack.load_scenario("S0"), datapack.load_power_curve()
    h = datapack.load_hourly()
    pv = np.asarray(sc.pv_ac_power_mw(h["ghi_wm2"], s0["pv"]["dc_mwp"], s0["pv"]["ac_mw"]))
    wind = np.asarray(sc.wind_power_mw(h["ws_100m_ms"], curve["wind_speed_ms"],
                                       curve["power_kw"], s0["wind"]["turbines"]))
    return pv, wind, h.index.hour.to_numpy()


def curtailed(total, limit):
    """Energy above the limit (MWh) and the number of hours."""
    over = np.maximum(total - limit, 0.0)
    return float(over.sum()), int((over > 0).sum())


def network(**changes):
    """Critical path; changes such as C=18 or E=(12, ("D",)) replace an activity."""
    acts = []
    for name, dur, pre in NETWORK:
        new = changes.get(name, (dur, pre))
        dur, pre = new if isinstance(new, tuple) else (new, pre)
        acts.append(pj.Activity(name, dur, pre))
    return pj.critical_path(acts)


def income(export, pv_share, hour):
    """Yearly income (million u) with both tariffs; mean value of PV and wind."""
    price = np.where((hour >= 18) & (hour < 22), PEAK, OFF)
    e_pv, e_w = export * pv_share, export * (1 - pv_share)
    return {"flat": export.sum() * FLAT / 1e6, "tou": float((export * price).sum()) / 1e6,
            "mean_price": float(price.mean()),
            "pv": float((e_pv * price).sum() / e_pv.sum()),
            "wind": float((e_w * price).sum() / e_w.sum()),
            "peak_share": float(export[price == PEAK].sum() / export.sum())}


def daily_cycle(stored=32.0, roundtrip=0.86):
    """One full charge at the low price sold at the high price, every day of a year."""
    one_way = roundtrip ** 0.5
    bought, sold = stored / one_way, stored * one_way
    day = sold * PEAK - bought * OFF
    return bought, sold, day, day * 365 / 1e6


def shuffled(pv, wind, runs=200, seed=1):
    """Same hours of wind in random order: hours below 10 MW and surplus over 100 MW."""
    rng = np.random.default_rng(seed)
    low, cut = [], []
    for _ in range(runs):
        t = pv + rng.permutation(wind)
        low.append((t < 10).sum())
        cut.append(curtailed(t, 100.0)[0])
    return float(np.mean(low)), float(np.mean(cut)), float(np.min(cut)), float(np.max(cut))


def main() -> None:
    out: list[str] = []
    p = out.append
    pv, wind, hour = series()
    total = pv + wind
    export = np.minimum(total, 100.0)

    p("== capacity factor")
    p(f"100 MW all year {100 * HOURS:,} MWh; hand PV {0.20 * 50 * HOURS:,.0f}, "
      f"wind {0.35 * 60 * HOURS:,.0f}, sum {(0.20 * 50 + 0.35 * 60) * HOURS / 1000:.1f} GWh")
    p(f"program PV {pv.sum() / 1000:.1f} GWh CF {pv.sum() / 50 / HOURS:.3f} "
      f"(on 60 MWp {pv.sum() / 60 / HOURS:.3f}); wind {wind.sum() / 1000:.1f} GWh "
      f"CF {wind.sum() / 60 / HOURS:.3f}; sum {total.sum() / 1000:.1f}")
    p(f"PV at the inverter limit {int((pv >= 50 - 1e-9).sum())} h; highest total {total.max():.1f} MW")
    for lim in (100, 90, 80):
        e, n = curtailed(total, lim)
        p(f"limit {lim} MW: {e:.1f} MWh in {n} h, {100 * e / total.sum():.3f} %")

    p("== land")
    p(f"PV {60 * 1.8:.0f} ha (1.5-2.5: {60 * 1.5:.0f}-{60 * 2.5:.0f}); wind envelope "
      f"{12 * 1050 * 600 / 1e4:.0f} ha; ratio {12 * 1050 * 600 / 1e4 / 108:.1f}")

    p("== money at risk")
    p(f"development {DEVELOPMENT} of {CAPITAL} million u = {100 * DEVELOPMENT / CAPITAL:.1f} %; "
      f"30 % spent at G2: {0.3 * DEVELOPMENT:.1f}")

    p("== network")
    for label, kw in (("base", {}), ("C = 18", {"C": 18}), ("B = 11", {"B": 11}),
                      ("E after D", {"E": (12, ("D",))}), ("D = 17", {"D": 17})):
        r = network(**kw)
        fl = " ".join(f"{k}{v:.0f}" for k, v in r.total_float.items())
        p(f"{label:10s} {r.project_duration:.0f} months {'-'.join(r.critical_path)}; float {fl}")

    p("== two sources, one connection")
    p(f"zero hours PV {int((pv <= 0).sum())}, wind {int((wind <= 0).sum())}, both {int((total <= 0).sum())}")
    p(f"below 10 MW: PV {int((pv < 10).sum())}, wind {int((wind < 10).sum())}, "
      f"both {int((total < 10).sum())}")
    p(f"use of the 100 MW connection: PV {pv.sum() / 1000 / 876:.3f}, wind "
      f"{wind.sum() / 1000 / 876:.3f}, hybrid {export.sum() / 1000 / 876:.3f}")
    p(f"correlation {np.corrcoef(pv, wind)[0, 1]:+.3f}")
    low, cut, cmin, cmax = shuffled(pv, wind)
    p(f"wind hours shuffled (200 runs): below 10 MW {low:.0f} h; surplus {cut:.0f} MWh "
      f"({cmin:.0f}-{cmax:.0f})")

    p("== income")
    share = np.divide(pv, total, out=np.zeros_like(pv), where=total > 0)
    r = income(export, share, hour)
    p(f"flat {r['flat']:.2f}, time-of-use {r['tou']:.2f} million u; mean price {r['mean_price']:.1f}; "
      f"value PV {r['pv']:.1f}, wind {r['wind']:.1f}; peak hours carry {100 * r['peak_share']:.1f} %")

    p("== battery")
    s1 = datapack.load_scenario("S1")
    b = sc.shift_surplus_with_battery(np.maximum(total - 100, 0), 100 - export, 20.0,
                                      s1["bess"]["usable_energy_mwh_bol"], 0.86)
    p(f"surplus stored {b.charged_mwh:.1f}, returned {b.delivered_mwh:.1f} MWh a year; "
      f"{(total - export).sum() / 34.5:.2f} fillings (34.5 MWh each)")
    bought, sold, day, year = daily_cycle()
    p(f"one cycle a day: takes {bought:.1f}, returns {sold:.1f} MWh; {day:,.0f} u a day, "
      f"{year:.2f} million u a year, {100 * year / r['tou']:.1f} % of income")
    e80, n80 = curtailed(total, 80)
    p(f"limit 80 MW: surplus {e80:.0f} MWh = at most {e80 / 34.5:.0f} fillings a year")

    text = "\n".join(out) + "\n"
    (HERE / "expected" / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
