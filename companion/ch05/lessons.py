"""Chapter 5 (rewrite 2026-12): numbers printed in the lessons.

Run from the project root:   python -m companion.ch05.lessons
Writes companion/ch05/expected/lessons.txt and diagrams/data/ch05-r-*.csv.
Data: Plant P Reference Data Pack 1.1.0 (synthetic), scenario S0 (S1 for the battery).
Money follows chapters 3, 15 and 21, transformers chapters 25 and 43, the feeder chapter 3.
"""
from __future__ import annotations

import copy
import math
import sys

import numpy as np

from companion.ch03 import lessons as c3
from companion.ch05 import step2_reader, step3_model as m
from companion.ch05.common import EXPECTED, csv
from companion.ch05.examples_c import beam_frequency, beam_frequency_spring
from companion.ch05.resource_tool import rawdata as rd
from plantp import datapack, dataio, dispatch, money, screening as sc

CURVE = datapack.load_power_curve()
VS, PK = CURVE["wind_speed_ms"].to_numpy(), CURVE["power_kw"].to_numpy()
RAW = datapack.raw_path("met_mast_10min_raw.csv")
P0, PKL, SR = 0.042, 0.290, 63.0              # MW, MW, MVA: one main transformer, offer B
CAPEX, OPEX, E1, PRICE = 170.2e6, 4.0e6, 295.1e3, 70.0
SHARE, R_DEBT, N_DEBT = 0.71, 0.06, 15


def farm(v, rho):
    return np.asarray(m.wind_farm_mw(v, rho, VS, PK))


def hourly():
    """(frame, PV MW, wind MW) of the year with the models of this chapter."""
    h = datapack.load_hourly()
    pv = np.asarray(m.pv_ac_mw(h["ghi_wm2"], h["t_air_c"]))
    return h, pv, farm(h["ws_100m_ms"], m.air_density(h["p_hpa"], h["t_air_c"]))


def two_answers():
    """The puzzle: every step from the first number to the second (label, MWh)."""
    raw = rd.parse(rd.read_logger(RAW)[1])
    v = np.array([r["ws100_avg"] for r in raw])
    t = np.array([r["t_air"] for r in raw])
    p = np.array([r["p_air"] for r in raw])

    def one_density(speed, temp, press):
        rho = float(m.air_density(press.mean(), temp.mean()))
        return float(farm(speed, rho).sum() / 6), rho
    good_t, good_p = t[t > -100], np.where(p < 100, 10 * p, p)
    steps = [("as read", *one_density(v, t, p)),
             ("no-value marker removed", *one_density(v, good_t, p)),
             ("pressure in one unit", *one_density(v, good_t, good_p))]
    kept, _ = rd.clean(copy.deepcopy(raw))
    vk = np.array([r["ws100_avg"] for r in kept])
    steps.append(("duplicate removed", *one_density(vk, good_t, good_p)))
    rd.flag(kept)
    total, filled = 0.0, 0.0
    ref = datapack.load_hourly()
    for hour, row in rd.hourly(kept).items():
        if math.isnan(row["ws100_avg"] + row["t_air"] + row["p_air"]):
            r = ref.loc[hour.astimezone(rd.LOCAL)]
            filled += float(farm(r["ws_100m_ms"], m.air_density(r["p_hpa"], r["t_air_c"])))
        else:
            total += float(farm(row["ws100_avg"], m.air_density(row["p_air"], row["t_air"])))
    steps += [("hour by hour, incomplete hour left out", total, math.nan),
              ("incomplete hour filled", total + filled, math.nan)]
    return steps, (t.mean(), p.mean(), good_t.mean(), good_p.mean(), len(raw))


def averaging():
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    e = [float(np.interp(x, VS, PK).sum()) * 12 / 1e6 for x in
         (v, np.repeat(v.reshape(365, 24).mean(axis=1), 24), np.full(8760, v.mean()))]
    return v, e


def missing():
    ghi = datapack.load_hourly()["ghi_wm2"].to_numpy()
    rng = np.random.default_rng(5)
    rng.random(8760)                                  # keeps the gaps of the first draft
    hour = np.arange(8760) % 24
    gap = (hour >= 10) & (hour < 14) & (rng.random(8760) < 0.40)
    return ghi, gap


def losses(p_mw, r_feeder, n=6, pf=0.95):
    """(cable MW, transformer MW): n equal 33 kV feeders and two main transformers."""
    p = np.asarray(p_mw, dtype=float)
    i = p * 1e6 / n / (math.sqrt(3) * 33e3 * pf)
    return 3 * n * i ** 2 * r_feeder / 1e6, 2 * P0 + 2 * PKL * (p / pf / 2 / SR) ** 2


def cash(energy=E1, price=PRICE, capex=CAPEX, opex=OPEX, rate=0.075):
    cf = money.project_cash_flow(energy, price, capex, opex, 25, 0.005, SHARE, R_DEBT, N_DEBT)
    return cf, money.npv(rate, [-capex] + cf["cfads"][1:])


def main():
    out = []
    say = lambda s="": out.append(s)                                    # noqa: E731
    say("PUZZLE")
    steps, (t0, p0, t1, p1, n) = two_answers()
    say(f"  rows {n}; mean of the columns as read {t0:.2f} C, {p0:.1f} hPa; cleaned {t1:.2f} C, {p1:.1f} hPa")
    for name, e, rho in steps:
        say(f"  {name:40s} {e:8.1f} MWh  density {rho:.4f}  against the last {100 * (e / steps[-1][1] - 1):+.2f} %")
    say(f"  shift of the mean by one marker: (-9999 - {t1:.2f}) / {n} = {(-9999 - t1) / n:.2f} K")
    csv("ch05-r-steps.csv", "k,e", [(k, f"{s[1]:.0f}") for k, s in enumerate(steps)])

    say("A. numbers")
    say(f"  0xFF9C = {0xFF9C}, signed {dataio.to_int16(0xFF9C)}; 37 = {37:b}; 45 = {45:b}")
    say(f"  2^32 Wh = {2 ** 32 / 1e6:.1f} MWh; 5 MW at cf 0.366: {2 ** 32 / (5e6 * 0.366 * 24):.1f} d; "
        f"60 MW at full power {2 ** 32 / 60e6:.1f} h")
    e_wh = 2.951e11
    say(f"  float32 spacing: 1 {np.spacing(np.float32(1)):.2e}, 1e6 {np.spacing(np.float32(1e6)):.4f}, "
        f"2.95e8 {np.spacing(np.float32(2.951e8)):.0f}, 2.95e11 {np.spacing(np.float32(e_wh)):.0f}")
    say(f"  float32 readings 295100345.6 and 295100100.2: {float(np.float32(295100345.6))} "
        f"{float(np.float32(295100100.2))} difference {float(np.float32(295100345.6) - np.float32(295100100.2))}")

    say("B. time and averages")
    h, pv, wind = hourly()
    day = h.loc["2023-04-03"]
    local = pv[h.index.get_indexer(day.index)]
    say("  3 April PV by local hour: " + " ".join(f"{x:.1f}" for x in local))
    csv("ch05-r-clock.csv", "local,utc,p", [(k + 0.5, k + 0.5 - 4, f"{x:.2f}") for k, x in enumerate(local)])
    rms = math.sqrt(np.mean((pv - np.roll(pv, 1)) ** 2))
    say(f"  PV one hour late: total the same {pv.sum():.0f} = {np.roll(pv, 1).sum():.0f}; rms {rms:.2f} MW, "
        f"mean daylight {pv[pv > 0].mean():.1f} MW, ratio {rms / pv[pv > 0].mean():.3f}")
    csv("ch05-r-curve.csv", "wind_speed_ms,power_kw", [(x, y) for x, y in zip(VS, PK)])
    v, e = averaging()
    say(f"  gross energy hourly/daily/yearly means: {e[0]:.1f} {e[1]:.1f} {e[2]:.1f} GWh; "
        f"{100 * (e[1] / e[0] - 1):+.1f} % {100 * (e[2] / e[0] - 1):+.1f} %; mean {v.mean():.3f}, sd {v.std():.3f}")
    say(f"  4 and 10 m/s: P {np.interp([4, 7, 10], VS, PK)} kW; mean of cubes {(4 ** 3 + 10 ** 3) / 2}, "
        f"cube of mean {7 ** 3}, second order 3*7*9 = {3 * 7 * 9}")
    vd = v.reshape(365, 24)
    say(f"  second-order for v^3 over the year: 1+3(s/m)^2 = {1 + 3 * v.var() / v.mean() ** 2:.3f}, exact "
        f"{np.mean(v ** 3) / v.mean() ** 3:.3f}; within-day sd {math.sqrt(vd.var(axis=1).mean()):.2f}, "
        f"between days {vd.mean(axis=1).std():.2f}")
    say(f"  mean direction of 350,355,5,10: {dataio.vector_mean_deg([350, 355, 5, 10]):.1f}")

    say("C. quality")
    ghi, gap = missing()
    f, seen, lost, true = gap.mean(), ghi[~gap].mean(), ghi[gap].mean(), ghi.mean()
    say(f"  midday gaps: {gap.sum()} h, share {f:.4f}; mean seen {seen:.1f}, missing {lost:.1f}, true {true:.1f} W/m2; "
        f"f*(seen-lost) = {f * (seen - lost):.1f}, seen-true = {seen - true:.1f}; year {seen * 8.76:.0f} against "
        f"{true * 8.76:.0f} kWh/m2 ({100 * (seen / true - 1):.1f} %)")
    zero = ghi == 0
    say(f"  nights dropped: share {zero.mean():.3f}, mean {ghi[~zero].mean():.1f}, year {ghi[~zero].mean() * 8.76:.0f} "
        f"({100 * (ghi[~zero].mean() / true - 1):+.0f} %)")
    table = ghi.reshape(365, 24)
    mask = gap.reshape(365, 24)
    fill = np.array([table[~mask[:, k], k].mean() for k in range(24)])
    say(f"  filled with the mean of the same hour: {np.where(mask, fill, table).sum() / 1000:.0f} kWh/m2")

    say("G. models")
    say(f"  PV {pv.sum() / 1000:.2f}, wind {wind.sum() / 1000:.2f}, sum {(pv + wind).sum() / 1000:.2f} GWh; "
        f"largest hour {(pv + wind).max():.1f} MW")
    pv1 = np.asarray(sc.pv_ac_power_mw(h["ghi_wm2"], 60, 50))
    noon = h.index.get_loc(h.loc["2023-06-23 12:00"].name)
    g, ta = float(h["ghi_wm2"].iloc[noon]), float(h["t_air_c"].iloc[noon])
    tc = ta + 25 / 800 * g
    say(f"  23 June 12:00: G {g}, T {ta}, cell {tc:.2f}, factor {1 - 0.0035 * (tc - 25):.4f}, P {pv[noon]:.2f} "
        f"against {pv1[noon]:.2f} MW ({100 * (pv1[noon] / pv[noon] - 1):+.1f} %); year {pv1.sum() / 1000:.2f} "
        f"({100 * (pv1.sum() / pv.sum() - 1):+.1f} %)")
    diff = pv1 - pv
    say(f"  hours with more than 3 MW between the models: {(abs(diff) > 3).sum()}; winter Dec-Feb "
        f"{diff[(h.index.month == 12) | (h.index.month < 3)].sum():.0f} MWh, summer Jun-Aug "
        f"{diff[(h.index.month > 5) & (h.index.month < 9)].sum():.0f} MWh")
    rows, _ = step2_reader.read_scada(datapack.raw_path("pv_scada_export.csv"))
    say(f"  meter file: {len(rows)} hours, {sum(r['energy_mwh'] for r in rows):.1f} MWh")
    gen, hour = pv + wind, h.index.hour.to_numpy()
    price = np.where((hour >= 18) & (hour < 22), 90.0, 40.0)
    r = dispatch.rule_based_shift(gen, range(9, 15), range(18, 22), 20.0, 32.0, 0.86, 100.0)
    s0 = np.minimum(gen, 100)
    gain = float(((r.export_mw - s0) * price).sum())
    say(f"  battery: charged {r.charge_mw.sum():.0f}, delivered {r.discharge_mw.sum():.0f} MWh, export "
        f"{(r.export_mw - s0).sum():.0f} MWh, revenue {gain / 1e3:.0f} k u ({100 * gain / (s0 * price).sum():+.1f} %), "
        f"per MWh {gain / r.discharge_mw.sum():.2f}; break-even price ratio {1 / 0.86:.3f}")
    say(f"  battery, first hours: stored {20 * math.sqrt(.86):.2f} MWh after 1 h; full after "
        f"{32 / (20 * math.sqrt(.86)):.2f} h; delivers {32 * math.sqrt(.86):.2f} MWh")
    r_f = float(c3_feeder_r())
    cab, trf = losses(gen, r_f)
    c100, t100 = losses(100.0, r_f)
    for name, x, top_mw in (("wind", wind, 60 * 0.88), ("solar", pv, 50.0)):
        x = np.asarray(x)
        full = float(losses(top_mw, r_f, n=3)[0]) / top_mw
        loss = losses(x, r_f, n=3)[0].sum()
        say(f"  three {name} feeders: full {top_mw:.1f} MW, loss there {100 * full:.2f} %, mean of x {x.mean() / top_mw:.4f}, "
            f"mean of x^2 {(x ** 2).mean() / top_mw ** 2:.4f}, year {loss:.0f} of {x.sum():.0f} MWh = {100 * loss / x.sum():.2f} %")
    both = losses(pv, r_f, n=3)[0].sum() + losses(wind, r_f, n=3)[0].sum()
    say(f"  both groups {both:.0f} MWh = {100 * both / gen.sum():.2f} %")
    lf = float((gen ** 2).mean() / 100 ** 2)
    say(f"  feeder R {r_f:.4f} ohm; at 100 MW cable {1000 * c100:.0f} kW ({c100:.2f} %), transformers {1000 * t100:.0f} kW; "
        f"year cable {cab.sum():.0f} MWh ({100 * cab.sum() / gen.sum():.2f} %), transformers {trf.sum():.0f} "
        f"({100 * trf.sum() / gen.sum():.2f} %), of which no load {2 * P0 * 8760:.0f}")
    say(f"  mean power {gen.mean():.2f} MW, load factor {gen.mean() / 100:.4f}, mean square ratio {lf:.4f}, "
        f"ratio of percentages {lf / (gen.mean() / 100):.3f}; best load of a transformer {math.sqrt(P0 / PKL):.3f} "
        f"= {math.sqrt(P0 / PKL) * SR * 2 * 0.95:.1f} MW for two")
    cf, npv = cash()
    d = cf["dscr"][1:N_DEBT + 1]
    say(f"  money: revenue {cf['revenue'][1] / 1e6:.3f}, free {cf['cfads'][1] / 1e6:.3f}, instalment "
        f"{cf['debt_service'][1] / 1e6:.3f} M; cover {d[0]:.3f} to {d[-1]:.3f}; NPV {npv / 1e6:.2f} M; IRR "
        f"{100 * money.irr([-CAPEX] + cf['cfads'][1:]):.2f} %")
    csv("ch05-r-dscr.csv", "year,dscr", [(k + 1, f"{x:.4f}") for k, x in enumerate(d)])
    cases = [("price -10", dict(price=63)), ("price +10", dict(price=77)), ("energy -10", dict(energy=.9 * E1)),
             ("capex +10", dict(capex=1.1 * CAPEX)), ("capex -10", dict(capex=.9 * CAPEX)),
             ("opex +20", dict(opex=1.2 * OPEX)), ("opex -20", dict(opex=.8 * OPEX)),
             ("rate 8.5", dict(rate=.085)), ("rate 6.5", dict(rate=.065))]
    say("  NPV change: " + "; ".join(f"{a} {(cash(**k)[1] - npv) / 1e6:+.2f}" for a, k in cases))
    lo = PRICE - npv / ((cash(price=PRICE + 1)[1] - npv))
    say(f"  price for NPV 0: {lo:.2f}; price for cover 1.30 in year 15: "
        f"{(1.3 * cf['debt_service'][15] + OPEX) / (E1 * .995 ** 14):.2f}")
    ei, mpl = 210e9 * 1.015, 3333.0          # the equivalent uniform tower of chapter 4
    from scipy.optimize import brentq
    beta = brentq(lambda b: math.cos(b) * math.cosh(b) + 1, 1.5, 2.5, xtol=1e-14)
    exact = beta ** 2 / 2 / math.pi * math.sqrt(ei / (mpl * 1e8))
    errs = []
    for k in (1, 2, 4, 8):
        fr = beam_frequency(k, 100.0, ei, mpl, 0.0)
        errs.append(fr - exact)
        say(f"  beam {k} elements {fr:.6f} Hz error {100 * errs[-1] / exact:.5f} %"
            + (f" order {math.log2(errs[-2] / errs[-1]):.2f}" if k > 1 else ""))
    csv("ch05-r-convergence.csv", "n,err", [(2 ** k, f"{100 * x / exact:.3e}") for k, x in enumerate(errs)])
    top = beam_frequency(8, 100.0, ei, mpl, 271e3)
    meas = 0.208
    k_rot = 10 ** brentq(lambda x: beam_frequency_spring(8, 100.0, ei, mpl, 271e3, 10 ** x) - meas, 10, 14)
    say(f"  exact {exact:.6f} Hz; with 271 t on top {top:.4f} Hz")
    say(f"  spring for {meas} Hz: {k_rot / 1e9:.0f} GN m/rad (by hand {hand(top, meas, 351e3) / 1e9:.1f} with M = 351 t); model {100 * (top / meas - 1):+.1f} %")
    say(f"  same frequency from a clamped tower with stiffness x {(meas / top) ** 2:.3f}; second mode clamped "
        f"/ spring / softer: {second(ei, mpl, None):.3f} {second(ei, mpl, k_rot):.3f} "
        f"{second(ei * (meas / top) ** 2, mpl, None):.3f} Hz")
    text = "\n".join(out) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


def hand(f1, f2, mass, length=100.0):
    """Base spring (N m/rad) from two frequencies of one mass on a tower."""
    return mass * length ** 2 / ((2 * math.pi * f2) ** -2 - (2 * math.pi * f1) ** -2)


def second(ei, mpl, k_rot, n=16, length=100.0, tip=271e3):
    """Second natural frequency (Hz) of the test tower, clamped or on a base spring."""
    a = length / n
    k_e = ei / a ** 3 * np.array([[12, 6 * a, -12, 6 * a], [6 * a, 4 * a * a, -6 * a, 2 * a * a],
                                  [-12, -6 * a, 12, -6 * a], [6 * a, 2 * a * a, -6 * a, 4 * a * a]])
    m_e = mpl * a / 420 * np.array([[156, 22 * a, 54, -13 * a], [22 * a, 4 * a * a, 13 * a, -3 * a * a],
                                    [54, 13 * a, 156, -22 * a], [-13 * a, -3 * a * a, -22 * a, 4 * a * a]])
    k, mm = np.zeros((2 * n + 2,) * 2), np.zeros((2 * n + 2,) * 2)
    for e in range(n):
        s = slice(2 * e, 2 * e + 4)
        k[s, s] += k_e
        mm[s, s] += m_e
    mm[-2, -2] += tip
    k[1, 1] += k_rot or 1e18
    lam = np.linalg.eigvals(np.linalg.solve(mm[1:, 1:], k[1:, 1:])).real
    return math.sqrt(sorted(lam)[1]) / 2 / math.pi


def c3_feeder_r():
    """Hot resistance of one 33 kV feeder as in chapter 3 (ohm): loss 273 kW at 381.5 A."""
    return 273e3 / 3 / 381.5 ** 2


if __name__ == "__main__":
    sys.exit(main())
