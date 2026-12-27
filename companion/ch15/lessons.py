"""Numbers and plot data of the rewritten chapter 15 (December 2026).

    python -m companion.ch15.lessons

Writes companion/ch15/expected/lessons.txt and diagrams/data/ch15r-*.csv.
Model 15.1 is unchanged (295.14 GWh in year 1 at the POC); the first draft's
outputs in expected/ stay as they are, because later chapters and appendices
include some of them.

Corrected against the first draft:
* wind, PV and hybrid forecast errors are compared on the same hours;
* the clear-sky envelope of the forecast lab used days after the issue time;
  here it is also built from past days only, and the difference is printed;
* the reserve for a forecast that may be too high is an upward reserve;
* the battery is tested for energy as well as for power;
* the inverters' apparent-power limit is 55 MVA (ten units of 5.5 MVA);
* the ramp lesson starts from a cloud edge crossing the field (chapter 12),
  not from the three-minute smoothing of a synthetic day;
* the truck trigger of 8 % (chapter 10) is run beside the 4 % of the base.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch10 import lab_d as l10
from companion.ch10.integrated import EFF_POINTS
from companion.ch11 import lab_d as l11, studio
from companion.ch15 import examples_h as eh, examples_n as en, forecast as fc
from companion.ch15 import forecast2 as f2, lab_f, lab_g, sources as src
from companion.ch15.common import EXPECTED, csv
from plantp import pe, yieldmodel as ym

OUT: list[str] = []
CFG = src.ModelConfig()
NO_OUT = np.zeros(8760, bool)
HOUR = np.arange(8760) % 24
DAY = np.arange(8760) // 24
PRICE_FLAT = 70.0                    # u/MWh, the fixed teaching contract
PRICE = 50.0                         # u/MWh, teaching (A-268)


def put(line: str = "") -> None:
    OUT.append(line)


def gwh(x) -> float:
    return float(np.sum(x)) / 1e3


def year() -> dict:
    return src.plant_year()


# ------------------------------------------------------------- the chain
def time_step(hours: int) -> tuple[float, float]:
    """MWh cut by the 100 MW limit and by the 49 MW inverters when the
    model first averages its input over blocks of `hours`."""
    r = year()
    m = lambda x: np.repeat(x.reshape(-1, hours).mean(axis=1), hours)   # noqa: E731
    poc = ym.plant_end(m(r["w_av"]), m(r["pv_av"]), CFG, NO_OUT)[0]
    return (float(np.clip(poc - 100, 0, None).sum()),
            float(np.clip(m(r["pv_inv"]) - 49.0, 0, None).sum()))


def chain() -> None:
    r = year()
    g = {k: gwh(r[k]) for k in ("w_gross", "pv_stc", "w_av", "pv_av", "mv", "after_el", "poc",
                                "delivered", "net")}
    top = g["w_gross"] + g["pv_stc"]
    put(f"gross {g['w_gross']:.2f} + {g['pv_stc']:.2f} = {top:.2f} GWh; net {g['net']:.2f};"
        f" missing {top - g['net']:.2f} ({100 * (1 - g['net'] / top):.1f} %)")
    simple = 11.95, 17.16
    put(f"two columns of percentages added and used once: wind {simple[0]}, PV {simple[1]}")
    for h in (1, 3, 6, 24):
        a, b = time_step(h)
        put(f"averaging over {h:2d} h: cut at the limit {a:.0f} MWh, clipped {b:.0f} MWh")
    mv = r["mv"]
    put(f"hours above 100 MW at the POC: {(r['poc'] > 100).sum()}; clipping hours"
        f" {(r['pv_inv'] > 49.0).sum()}")
    s = np.sort(np.clip(r["poc"], 0, None))[::-1]
    csv("ch15r-duration.csv", "h,p", [(i, f"{s[i]:.2f}") for i in range(0, 8760, 40)])
    assert abs(mv.sum() - (r["w_av"] + r["pv_av"]).sum()) < 1e-6


def may_day() -> None:
    """1 May, the day with the most curtailment, hour by hour."""
    r = year()
    k = np.arange(120 * 24, 121 * 24)
    p = r["poc"][k]
    six = np.repeat(p.reshape(-1, 6).mean(axis=1), 6)
    csv("ch15r-mayday.csv", "h,p,six", [(i, f"{a:.2f}", f"{b:.2f}")
                                       for i, (a, b) in enumerate(zip(p, six))])
    put("1 May at the POC: " + " ".join(f"{x:.1f}" for x in p[6:18]) + " (06-17 h)")
    put(f"  cut {np.clip(p - 100, 0, None).sum():.1f} MWh in {(p > 100).sum()} h: "
        + " ".join(f"{max(x - 100, 0):.2f}" for x in p[8:15]) + f"; six-hour mean {six[8]:.1f} MW")


def shifted_hour() -> None:
    r = year()
    for name, pv in (("right", r["pv_av"]), ("one hour late", np.r_[0.0, r["pv_av"][:-1]]),
                     ("four hours late", np.r_[np.zeros(4), r["pv_av"][:-4]])):
        poc = ym.plant_end(r["w_av"], pv, CFG, NO_OUT)[0]
        put(f"labels {name}: PV {gwh(pv):.2f} GWh, cut at the POC"
            f" {np.clip(poc - 100, 0, None).sum():.0f} MWh")


# ------------------------------------------------------------- PV and wind
def coef():
    return pe.fit_loss_coeffs(EFF_POINTS)


def pv_scaled(f: float):
    """PV at MV with the module side scaled by f, same ten inverters."""
    r = year()
    inv = 50 * ym.ac_from_dc(r["pv_dc"] * f / 50, coef())
    clip = np.minimum(inv, 49.0)
    k = (1 - CFG.soiling) * (1 - CFG.shading) * CFG.lt_pv * (1 - CFG.degr_y1) * CFG.av_pv
    return clip * k, float((inv - clip).sum()), int((inv > 49.0).sum())


def dcac() -> None:
    rows = []
    prev = None
    for ratio in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5):
        p, cut, h = pv_scaled(ratio / 1.2)
        rows.append((ratio, f"{gwh(p):.2f}", f"{cut / 1e3:.2f}"))
        step = "" if prev is None else f", step {gwh(p) - prev:.2f}"
        prev = gwh(p)
        put(f"DC/AC {ratio:.1f}: PV at MV {gwh(p):.2f} GWh, clipped {cut:.0f} MWh in {h} h{step}")
    csv("ch15r-dcac.csv", "ratio,pv,cut", rows)
    c = coef()
    put(f"inverter coefficients {c[0]:.5f} {c[1]:.5f} {c[2]:.5f}")
    xs = np.r_[np.linspace(0.005, 0.1, 20), np.linspace(0.12, 1.05, 32)]
    y = ym.ac_from_dc(xs, c)
    csv("ch15r-inverter.csv", "x,eff", [(f"{100 * a:.1f}", f"{100 * b / a:.2f}")
                                       for a, b in zip(xs, y)])
    r = year()
    x = r["pv_dc"] / 50
    for lo, hi in ((0, 0.1), (0.1, 0.3), (0.3, 0.8), (0.8, 1.2)):
        m = (x > lo) & (x <= hi)
        put(f"  DC input {lo:.1f}-{hi:.1f}: {m.sum()} h, {gwh(r['pv_dc'][m]):.2f} GWh,"
            f" loss {100 * (1 - r['pv_inv'][m].sum() / r['pv_dc'][m].sum()):.2f} %")


def pv_day() -> None:
    r = year()
    s = slice(173 * 24, 174 * 24)
    rows = [(h, *(f"{r[k][173 * 24 + h]:.2f}" for k in ("pv_stc", "pv_dc", "pv_inv", "pv_av")))
            for h in range(4, 21)]
    csv("ch15r-pvday.csv", "h,stc,dc,inv,mv", rows)
    put(f"23 June: STC {r['pv_stc'][s].sum():.0f}, inverter {r['pv_inv'][s].sum():.0f},"
        f" clipped {(r['pv_inv'][s] - r['pv_clip'][s]).sum():.1f}, MV {r['pv_av'][s].sum():.0f} MWh")


def performance() -> None:
    from companion.ch10 import pvyear10
    r = year()
    poa = np.asarray(pvyear10.poa()["poa"])
    p25 = r["pv_av"]
    for k in (0, 6):
        m = r["month"] == k
        put(f"PR month {k + 1}: H {poa[m].sum() / 1e3:.1f}, E {p25[m].sum():.0f} MWh, reference"
            f" {60.06 * poa[m].sum() / 1e3:.0f} MWh, PR {p25[m].sum() / 60.06 / poa[m].sum() * 1e3:.3f}")


def hybrid() -> None:
    r = year()
    w_, p, m = r["w_av"], r["pv_av"], r["month"]
    a = np.array([w_[m == k].sum() for k in range(12)]) / 1e3
    b = np.array([p[m == k].sum() for k in range(12)]) / 1e3
    cv = lambda x: 100 * x.std() / x.mean()                             # noqa: E731
    put(f"months: wind {a.min():.2f}..{a.max():.2f}, PV {b.min():.2f}..{b.max():.2f}, sum"
        f" {(a + b).min():.2f}..{(a + b).max():.2f} GWh; spread {cv(a):.0f}, {cv(b):.0f},"
        f" {cv(a + b):.0f} %; r {np.corrcoef(a, b)[0, 1]:+.2f}")
    quiet = lambda x, cap: int((x < 0.1 * cap).sum())                   # noqa: E731
    put(f"hours below a tenth of rating: wind {quiet(w_, 60)}, PV {quiet(p, 50)}, both"
        f" {int(((w_ < 6) & (p < 5)).sum())}; both above half {int(((w_ > 30) & (p > 25)).sum())}")
    pw, pp = (w_ < 6).mean(), (p < 5).mean()
    put(f"  if independent: {8760 * pw * pp:.0f} h quiet; both above half"
        f" {8760 * (w_ > 30).mean() * (p > 25).mean():.0f} h")
    put(f"  hours wind above half {(w_ > 30).sum()}, PV above half {(p > 25).sum()}")
    one = [gwh(np.minimum(x, c)) for x, c in ((w_, 60), (p, 50))]
    put(f"  capacity factor of the 100 MW connection: wind alone"
        f" {100 * one[0] / 876:.1f} %, PV alone {100 * one[1] / 876:.1f} %, together"
        f" {100 * gwh(r['net']) / 876:.1f} %")


# ------------------------------------------------------------- losses
def interaction() -> None:
    r = year()
    dirt = ym.ac_from_dc(r["pv_dc"] * (1 - CFG.soiling) / 50, coef()) * 50
    before = np.minimum(dirt, 49.0).sum()
    after = r["pv_clip"].sum() * (1 - CFG.soiling)
    k = 173 * 24 + 12
    put(f"soiling before the inverter {before / 1e3:.2f}, after clipping {after / 1e3:.2f} GWh;"
        f" noon 23 June: {min(dirt[k], 49):.2f} against {r['pv_clip'][k] * (1 - CFG.soiling):.2f} MW"
        f" (inverter output with dirt {dirt[k]:.2f})")


def electrical() -> None:
    r = year()
    mv, l_ = r["mv"], r["el_loss"]
    put(f"electrical: {l_.sum():.0f} MWh = no-load {0.1 * 8760:.0f} + load {(l_ - 0.1).sum():.0f};"
        f" {100 * l_.sum() / mv.sum():.2f} %; mean MV {mv.mean():.2f} MW, rms"
        f" {math.sqrt((mv ** 2).mean()):.2f} MW; load loss from the mean output"
        f" {1.5e-4 * mv.mean() ** 2 * 8760:.0f} MWh")
    for p in (10, 34.4, 50, 100):
        put(f"  at {p} MW: loss {0.1 + 1.5e-4 * p * p:.3f} MW = {100 * (0.1 + 1.5e-4 * p * p) / p:.2f} %")
    best = math.sqrt(0.1 / 1.5e-4)
    put(f"  smallest share at {best:.1f} MW: {100 * (0.1 + 1.5e-4 * best ** 2) / best:.2f} %")
    csv("ch15r-electrical.csv", "p,noload,load,total",
        [(p, f"{10 / p:.3f}", f"{1.5e-2 * p:.3f}", f"{10 / p + 1.5e-2 * p:.3f}")
         for p in (3, 4, 5, 6, 8, 10, 13, 16, 20, 26, 32, 40, 50, 60, 70, 80, 90, 100)])
    tan = math.tan(math.acos(0.95))
    ratio = r["pv_av"].sum() / r["pv_clip"].sum()
    for name, share in (("PV alone", 1.0), ("shared by rating", 50 / 110)):
        q = share * tan * np.clip(r["delivered"], 0, None)
        pmax = np.minimum(49.0, np.sqrt(np.clip(55.0 ** 2 - q ** 2, 0, None)))
        extra = (np.clip(r["pv_inv"] - pmax, 0, None) - np.clip(r["pv_inv"] - 49, 0, None)).sum()
        put(f"reactive, pf 0.95, inverters 55 MVA, {name}: {extra * ratio:.0f} MWh; at 100 MW Q"
            f" {share * tan * 100:.1f} Mvar, room {math.sqrt(55 ** 2 - (share * tan * 100) ** 2):.1f} MW")


def outages() -> None:
    r = year()
    rng = np.random.default_rng(153)
    x = np.array([r["delivered"][rng.choice(8760, 12, replace=False)].sum() for _ in range(4000)])
    used = (r["delivered"] - r["net"]).sum()
    put(f"12 outage hours: drawn {used:.0f} MWh; mean year {x.mean():.0f}; share of years below the"
        f" drawn one {100 * (x < used).mean():.0f} %; 10-90 % {np.quantile(x, .1):.0f}-{np.quantile(x, .9):.0f}")
    hrs = 0.019 * 8760
    put(f"wind availability 98.1 % is {hrs:.0f} h a turbine a year; all twelve at once cut"
        f" more: see d_compare (227 against 313 MWh)")
    top = r["w_lt"] >= 0.95 * r["w_lt"].max()
    calm = r["w_lt"] < 3
    put(f"  a 40 h repair costs {40 * r['w_lt'][top].mean() / 12:.0f} MWh in strong wind,"
        f" {40 * r['w_lt'].mean() / 12:.0f} on average, {40 * r['w_lt'][calm].mean() / 12:.1f} in calm")


def limit() -> None:
    r = year()
    rows = []
    for lim in (60, 70, 80, 85, 90, 95, 100, 105):
        cut = np.clip(r["poc"] - lim, 0, None)
        rows.append((lim, f"{cut.sum() / 1e3:.3f}"))
        put(f"limit {lim} MW: cut {cut.sum():.0f} MWh in {(cut > 0).sum()} h"
            f" ({100 * cut.sum() / r['poc'].sum():.2f} %)")
    csv("ch15r-limit.csv", "lim,cut", rows)
    rows = []
    prev = None
    for size in range(50, 111, 10):
        poc = ym.plant_end(r["w_av"], r["pv_av"] * size / 50, CFG, NO_OUT)[0]
        d, c = np.minimum(poc, 100).sum() / 1e3, np.clip(poc - 100, 0, None).sum() / 1e3
        block = r["pv_av"].sum() / 5e3
        marg = "" if prev is None else f"{100 * (d - prev) / block:.0f}"
        prev = d
        rows.append((size, f"{100 * c / (c + d):.2f}", marg or "nan"))
        put(f"PV {size} MW: delivered {d:.2f}, cut {c:.2f} GWh, share {100 * c / (c + d):.2f} %,"
            f" of the last 10 MW {marg} % arrives")
    csv("ch15r-overbuild.csv", "pv,cut,arrives", rows)


def above_rating() -> None:
    """The long-term factor also lifts hours that were already at rating."""
    r = year()
    top = 60.0 * CFG.av_wind
    over = np.clip(r["w_av"] - top, 0, None)
    poc, net = ym.plant_end(np.minimum(r["w_av"], top), r["pv_av"], CFG, r["outage"])[:2]
    put(f"wind above {top:.2f} MW in {(over > 1e-9).sum()} h, highest {r['w_av'].max():.2f} MW,"
        f" {over.sum():.0f} MWh; with these hours held at rating: cut at the limit"
        f" {np.clip(poc - 100, 0, None).sum():.0f} MWh, net {gwh(net):.2f} GWh")


def sheet_variant() -> None:
    """Project sheet: truck trigger 8 % and an export limit of 95 MW."""
    r = year()
    pv = r["pv_av"] * (1 - 1.349 / gwh(r["pv_av"]))
    for name, p, lim in (("trigger 8 %", pv, 100.0), ("limit 95 MW", r["pv_av"], 95.0),
                         ("both", pv, 95.0)):
        poc = ym.plant_end(r["w_av"], p, CFG, r["outage"])[0]
        net = np.where(r["outage"], 0.0, np.minimum(poc, lim))
        put(f"sheet, {name}: net {gwh(net):.2f} GWh, cut"
            f" {np.clip(poc - lim, 0, None).sum():.0f} MWh")


def sensitivity() -> None:
    """Tornado of the first draft with one bar corrected: its export-limit
    case also changed the load losses, which model 15.1 writes per unit of
    the limit. Here the limit alone moves."""
    r = year()
    rows = [("wind long term", -5.58, 5.54), ("PV long term", -2.05, 2.05),
            ("cell temperature", -2.05, 2.05), ("wind availability", -2.08, 1.70),
            ("wake decay", -0.68, 1.04), ("PV availability", -1.04, 0.52),
            ("load losses", -0.76, 0.76), ("soiling", -0.59, 0.45)]
    base = gwh(r["net"])
    lim = [gwh(np.where(r["outage"], 0.0, np.minimum(r["poc"], x))) - base for x in (95, 105)]
    rows.append(("export limit", *lim))
    rows.sort(key=lambda x: x[1] - x[2])
    csv("ch15r-tornado.csv", "rank,lo,hi", [(i, f"{a:.2f}", f"{b:.2f}")
                                           for i, (_, a, b) in enumerate(rows)])
    for n, a_, b_ in rows:
        put(f"tornado, {n}: {a_:+.2f} {b_:+.2f} GWh")


def studio_question() -> None:
    """The open question of the Part II studio, through the full chain."""
    r = year()
    w0, w1 = studio.farm_pack(), studio.farm_pack(162.0, 106.0)
    dw = (w1 - w0) * CFG.lt_wind * CFG.av_wind
    base = gwh(ym.plant_end(r["w_av"], r["pv_av"], CFG, r["outage"])[1])
    one, four = pv_scaled(22 / 21)[0], pv_scaled(25 / 21)[0]
    sun1 = r["pv_av"] + 0.9 * (one - r["pv_av"])
    for name, wind, sun in (("nine rotors", r["w_av"] + 9 / 12 * dw, r["pv_av"]),
                            ("four boxes a block", r["w_av"], four),
                            ("seven rotors + nine boxes", r["w_av"] + 7 / 12 * dw, sun1)):
        e = gwh(ym.plant_end(wind, sun, CFG, r["outage"])[1])
        put(f"studio, {name}: +{e - base:.2f} GWh at the POC")


def lifetime() -> None:
    r = year()
    nets = []
    for y in range(1, 26):
        pv = r["pv_av"] * (1 - 0.005 * y) / 0.995
        nets.append(gwh(ym.plant_end(r["w_av"], pv, CFG, r["outage"])[1]))
    csv("ch15r-life.csv", "y,net", [(y + 1, f"{e:.2f}") for y, e in enumerate(nets)])
    put(f"life: year 1 {nets[0]:.2f}, year 25 {nets[-1]:.2f}, mean {np.mean(nets):.2f};"
        f" 25 x year 1 {25 * nets[0]:.0f}, sum {sum(nets):.0f} GWh")


def many_years() -> None:
    _, w_, p = eh.iav_years()
    h = w_ + p
    sw, sp, sh = (x.std(ddof=1) for x in (w_, p, h))
    rr = float(np.corrcoef(w_, p)[0, 1])
    put(f"20 years at MV: sd wind {sw:.2f} GWh ({100 * sw / w_.mean():.1f} %), PV {sp:.2f}"
        f" ({100 * sp / p.mean():.1f} %), hybrid {sh:.2f} ({100 * sh / h.mean():.1f} %), r {rr:+.2f}")
    put(f"  formula {math.sqrt(sw ** 2 + sp ** 2 + 2 * rr * sw * sp):.2f}; r=0"
        f" {math.hypot(sw, sp):.2f} ({100 * math.hypot(sw, sp) / h.mean():.1f} %); r=1 {sw + sp:.2f}"
        f" ({100 * (sw + sp) / h.mean():.1f} %); PV with 1.05 per % {1.05 * 100 * sp / p.mean():.1f} %")
    n = len(w_)
    put(f"  a correlation of {n} pairs is uncertain by about {1 / math.sqrt(n - 1):.2f}")


def battery_shift() -> None:
    """Spread of prices at which shifting pays: sell / buy > 1 / 0.86."""
    put(f"shifting: 35 u bought, needed selling price {35 / 0.86:.1f}; one MWh bought at 35 and"
        f" sold at 75 earns {0.86 * 75 - 35:.1f} u; S1 value +375 k u, energy -1646 MWh")


def ramp_edge() -> None:
    """A cloud edge takes 30 MW off the field in 84 s (chapter 12)."""
    fall = 30 * 60 / 84
    for lim in (5.0, 10.0):
        t1 = 84 / 60
        peak = 30 - lim * t1
        t2 = peak / lim
        e = 0.5 * peak * (t1 + t2) / 60
        put(f"cloud edge {fall:.1f} MW/min against {lim:.0f} MW/min: battery {peak:.1f} MW,"
            f" {e:.2f} MWh, busy {t1 + t2:.1f} min")


def cleaning() -> None:
    _, _, _, rain, heavy, rate = l10.station_year()
    e = lab_f.daily_pv()
    base = None
    k = CFG.lt_pv * (1 - CFG.degr_y1) * CFG.av_pv * (1 - CFG.shading)
    for name, meth, every in [("none", None, 0)] + [(f"trigger {t} %", "truck wet", -t / 100)
                                                    for t in (2, 3, 4, 5, 6, 7, 8, 9, 10, 12)]:
        loss, n = lab_f.simulate(meth, every, rate, rain, heavy)
        lost = float((loss * e).sum())
        base = lost if base is None else base
        cost = n * (l10.METHODS["truck wet"]["cost"] * l10.N_MODULES if meth else 0)
        water = n * l10.METHODS["truck wet"]["water"] * l10.N_MODULES / 1e3 if meth else 0
        net = (base - lost) * PRICE_FLAT - cost
        put(f"cleaning, {name}: loss {100 * lost / e.sum():.2f} % (mean day {100 * loss.mean():.2f}),"
            f" {n} washes, cost {cost / 1e3:.0f}, net {net / 1e3:.0f} k u, water {water:.0f} m3,"
            f" lost {lost:.0f} MWh")
    l4 = lab_f.simulate("truck wet", -0.04, rate, rain, heavy)[0]
    l8 = lab_f.simulate("truck wet", -0.08, rate, rain, heavy)[0]
    d = float(((l8 - l4) * e).sum()) * k
    put(f"  8 % instead of 4 %: {d:.0f} MWh less at MV; {d * PRICE_FLAT / 1e3:.0f} k u of energy")
    for sc in (0.5, 1.0, 1.5):
        best = []
        for t in range(2, 16):
            ls, n = lab_f.simulate("truck wet", -t / 100, rate * sc, rain, heavy)
            c = n * l10.METHODS["truck wet"]["cost"] * l10.N_MODULES
            best.append(((float((ls * e).sum()) * PRICE_FLAT + c) / 1e3, t, n))
        b = min(best)
        v4 = [x for x in best if x[1] == 4][0]
        put(f"  dust x{sc}: cheapest trigger {b[1]} % with {b[2]} washes, {b[0]:.0f} k u;"
            f" trigger 4 % {v4[0]:.0f} k u with {v4[2]}")
    csv("ch15r-soil.csv", "d,a,b", [(i, f"{100 * a:.2f}", f"{100 * b:.2f}")
                                    for i, (a, b) in enumerate(zip(l4, l8))])
    dry = rate > 0.002
    put(f"  dry season {dry.sum()} days: {100 * e[dry].sum() / e.sum():.0f} % of the energy;"
        f" mean loss (4 %) dry {100 * l4[dry].mean():.2f}, wet {100 * l4[~dry].mean():.2f} %")


# ------------------------------------------------------------- forecast
@lru_cache(maxsize=1)
def past_clear():
    """Clear envelope from the 14 days before the issue day only."""
    pv = year()["pv_av"].reshape(365, 24)
    c = np.zeros_like(pv)
    for d in range(365):
        c[d] = pv[max(0, d - 15):max(1, d - 1)].max(axis=0)
    return c.ravel()


def horizon() -> None:
    w_, pv, clear, *_ = fc.truth()
    h = w_ + pv
    test = np.arange(8760) >= fc.TEST0
    honest = past_clear()
    put(f"forecast test hours {test.sum()} (Sep-Dec)")
    for L in (1, 2, 3, 6, 12, 24, 36, 48):
        a = ym.scores(ym.persistence(h, L), h, test)["rmse"]
        b = ym.scores(ym.persistence(w_, L) + ym.smart_persistence(pv, clear, L), h, test)["rmse"]
        c = ym.scores(ym.persistence(w_, L) + np.minimum(ym.smart_persistence(pv, honest, L), 49),
                      h, test)["rmse"]
        n = ym.scores(sum(fc.nwp(L)), h, test)["rmse"]
        put(f"  lead {L:2d}: persistence {a:.2f}, smart {b:.2f} (past days only {c:.2f}),"
            f" weather {n:.2f} MW; skill {1 - n / min(a, b):+.2f}")


def same_hours() -> None:
    w_, pv, clear, *_ = fc.truth()
    wf, pf = fc.nwp(24)
    test = np.arange(8760) >= fc.TEST0
    day = test & (clear > 1.0)
    for name, m in (("all hours", test), ("daylight hours", day), ("night", test & ~(clear > 1.0))):
        a, b, c = (ym.scores(f, o, m) for f, o in ((wf, w_), (pf, pv), (wf + pf, w_ + pv)))
        put(f"day-ahead, {name}, n {a['n']}: RMSE wind {a['rmse']:.2f} ({100 * a['rmse'] / 60:.1f} %),"
            f" PV {b['rmse']:.2f} ({100 * b['rmse'] / 50:.1f} %), hybrid {c['rmse']:.2f} MW"
            f" ({100 * c['rmse'] / 110:.1f} %); MAE {a['mae']:.2f} {b['mae']:.2f} {c['mae']:.2f};"
            f" bias {a['bias']:+.2f} {b['bias']:+.2f} {c['bias']:+.2f};"
            f" root sum {math.hypot(a['rmse'], b['rmse']):.2f}")
        e = np.corrcoef((wf - w_)[m], (pf - pv)[m])[0, 1]
        put(f"  correlation of the two errors {e:+.2f}")


def intervals() -> None:
    w_, pv, *_ = fc.truth()
    h, f = w_ + pv, sum(fc.nwp(24))
    train = np.arange(8760) < fc.TEST0
    q = np.quantile((h - f)[train], [0.1, 1 / 3, 0.5, 0.9])
    put(f"offsets from the training months: P10 {q[0]:.2f}, P33 {q[1]:.2f}, P50 {q[2]:.2f},"
        f" P90 {q[3]:.2f} MW")
    k = np.arange(fc.TEST0 + 24 * 30, fc.TEST0 + 24 * 34)
    csv("ch15r-week.csv", "h,obs,f,lo,hi",
        [(i, f"{h[j]:.1f}", f"{f[j]:.1f}", f"{max(f[j] + q[0], 0):.1f}",
          f"{min(f[j] + q[3], 110):.1f}") for i, j in enumerate(k)])
    ins = [(h[j] >= max(f[j] + q[0], 0)) and (h[j] <= min(f[j] + q[3], 110)) for j in k]
    put(f"  in the plotted four days {sum(ins)} of {len(ins)} hours are inside the band")


def error_spells() -> None:
    """How long a shortfall lasts and how much energy it needs."""
    sch, h = lab_g.quantile_fc(0.5)
    test = np.arange(8760) >= fc.TEST0
    d = (sch - np.minimum(h, 100))[test]
    runs, e, peak, n = [], 0.0, 0.0, 0
    for x in np.r_[d, -1.0]:
        if x > 0:
            e, n, peak = e + x, n + 1, max(peak, x)
        elif n:
            runs.append((e, n, peak))
            e, n, peak = 0.0, 0, 0.0
    runs = np.array(runs)
    big = runs[runs[:, 0] > 5]
    put(f"P50 schedule: {len(runs)} shortfall spells, mean {runs[:, 1].mean():.1f} h, longest"
        f" {runs[:, 1].max():.0f} h; spells above 5 MWh {len(big)}: median {np.median(big[:, 0]):.0f} MWh;"
        f" above 29.7 MWh (a full battery) {(runs[:, 0] > 29.7).sum()}; above 20 MW"
        f" {(runs[:, 2] > 20).sum()}")
    share = runs[runs[:, 0] > 29.7, 0].sum() / runs[:, 0].sum()
    put(f"  these long spells hold {100 * share:.0f} % of the missing energy"
        f" ({runs[:, 0].sum():.0f} MWh)")
    s0 = lab_g.settle(sch[test], h[test], False)
    s1 = lab_g.settle(sch[test], h[test], True)
    put(f"  battery cuts the shortfall from {s0[0]:.0f} to {s1[0]:.0f} MWh, {100 * (1 - s1[0] / s0[0]):.0f} %")


def offers() -> None:
    test = np.arange(8760) >= fc.TEST0
    rows = []
    for tau in np.arange(0.05, 0.96, 0.05):
        s, h = lab_g.quantile_fc(float(tau))
        rows.append((f"{100 * tau:.0f}", f"{lab_g.settle(s[test], h[test], False)[3] / 1e3:.0f}"))
    csv("ch15r-offer.csv", "tau,rev", rows)
    s, h = lab_g.quantile_fc(1 / 3)
    sh, su, so, rev = lab_g.settle(s[test], h[test], False)
    e = np.minimum(h[test], 100).sum()
    put(f"offer P33: sold {so:.0f}, short {sh:.0f}, surplus {su:.0f} MWh, revenue {rev / 1e3:.0f} k u;"
        f" delivered {e:.0f} MWh, perfect {PRICE * e / 1e3:.0f} k u; short in"
        f" {100 * np.mean(np.minimum(h[test], 100) < s[test]):.0f} % of the hours")
    for name, (p, ps, pr) in {"50/100/25": (50, 100, 25), "50/60/40": (50, 60, 40),
                              "50/200/25": (50, 200, 25)}.items():
        put(f"  prices {name}: best level {(p - pr) / (ps - pr):.3f}")


def ensemble() -> None:
    mem, obs = f2.ensemble()
    test = np.arange(8760) >= fc.TEST0
    train = ~test
    mean, sp = mem.mean(axis=0), mem.std(axis=0)
    ratio = math.sqrt(np.mean((obs - mean)[train] ** 2) / np.mean(sp[train] ** 2))
    cal = mean + ratio * (mem - mean)
    a, b = f2.rank_hist(mem, obs, test), f2.rank_hist(cal, obs, test)
    csv("ch15r-rank.csv", "rank,raw,cal", [(k, f"{100 * x:.2f}", f"{100 * y:.2f}")
                                          for k, (x, y) in enumerate(zip(a, b))])
    put(f"ensemble: factor {ratio:.2f}; ends {100 * a[0]:.1f} {100 * a[-1]:.1f} ->"
        f" {100 * b[0]:.1f} {100 * b[-1]:.1f} %")
    x, y = np.array([10.0, 14.0, 18.0]), 20.0
    t1, t2 = np.abs(x - y).mean(), np.abs(x[:, None] - x[None]).mean()
    put(f"  CRPS by hand, members 10 14 18, observed 20: {t1:.2f} - {t2:.3f}/2 = {t1 - t2 / 2:.2f}")


def main() -> None:
    for part in (chain, may_day, shifted_hour, dcac, pv_day, performance, hybrid, interaction, electrical, outages, limit,
                 above_rating, sheet_variant, sensitivity,
                 studio_question, lifetime, many_years, battery_shift, ramp_edge, cleaning, horizon,
                 same_hours, intervals, error_spells, offers, ensemble):
        put(f"[{part.__name__}]")
        part()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
