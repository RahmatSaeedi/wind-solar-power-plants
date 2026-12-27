"""Numbers added to the rewritten chapter 15 after its three reviews.

    python -m companion.ch15.lessons_more

Writes companion/ch15/expected/lessons_more.txt and diagrams/data/ch15r-*.csv.
Model 15.1 itself is unchanged; these are checks beside it.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch10 import lab_d as l10
from companion.ch11 import lab_d as l11
from companion.ch13 import sources as s13
from companion.ch14 import examples_b as eb, lab_d as l14
from companion.ch15 import forecast as fc, lab_f, lab_g, sources as src
from companion.ch15.common import EXPECTED, csv
from plantp import wind as w, yieldmodel as ym

OUT: list[str] = []
CFG = src.ModelConfig()
TOP = 60.0


def put(line: str = "") -> None:
    OUT.append(line)


def end(wind, pv) -> tuple[float, float, int]:
    """Net GWh, MWh cut at the limit and hours cut, model settings."""
    r = src.plant_year()
    poc, net = ym.plant_end(wind, pv, CFG, r["outage"])
    cut = np.clip(poc - CFG.export_mw, 0, None)
    return float(net.sum()) / 1e3, float(cut.sum()), int((cut > 0).sum())


# ------------------------------------------------- limits of the model
def wind_after_wakes(scale: float) -> np.ndarray:
    """The wind chain of model 15.1 up to the wakes, all speeds x scale."""
    _, v, wd, p, t, _ = src.hourly_inputs()
    veq = w.density_equivalent_speed(v * scale, s13.hub_density(p, t))
    wake = src.wind_tables()[2]
    xy = l14.layouts()["W2b plain, adjusted"]
    s = eb.speedups(xy)
    vg, _, _, ctg = l11.rotor.curve_arrays()

    @lru_cache(maxsize=None)
    def cell(a: int, b: int) -> float:
        if (a, b) in wake:
            return wake[(a, b)]
        x = 0.5 * b                    # a bin the data year never met
        vs = w.farm_speeds(xy, x, 2.0 * a + 1.0, float(np.interp(x, vg, ctg)), eb.D)
        return float(l11.pack_power(vs * (1 + s)).sum()) / 1e3
    return np.array([cell(int(a), int(b)) for a, b in
                     zip(np.floor(wd / 2) % 180, np.round(veq / 0.5))])


def held_at_rating() -> tuple[np.ndarray, float]:
    """No hour above 60 MW before the stops, and the yearly sum kept."""
    x = src.plant_year()["w_wake"]
    want = x.sum() * CFG.lt_wind
    lo, hi = 1.0, 1.2
    for _ in range(60):
        k = 0.5 * (lo + hi)
        lo, hi = (k, hi) if np.minimum(x * k, TOP).sum() < want else (lo, k)
    return np.minimum(x * k, TOP) * CFG.av_wind, k


def limits() -> None:
    r = src.plant_year()
    wf, pv = r["w_av"], r["pv_av"]
    one, more = wind_after_wakes(1.0), wind_after_wakes(1.0204)
    put(f"all speeds x 1.0204: wind energy x {more.sum() / one.sum():.4f}; the model uses"
        f" {CFG.lt_wind:.4f}; net {end(more * CFG.av_wind, pv)[0]:.2f} GWh")
    put(f"wind above 60 MW: {(wf > 60).sum()} h, {np.clip(wf - 60, 0, None).sum():.0f} MWh,"
        f" highest {wf.max():.2f}")
    held, k = held_at_rating()
    keep = (1 - CFG.soiling) * (1 - CFG.shading) * CFG.lt_pv * (1 - CFG.degr_y1)
    early = np.minimum(r["pv_inv"] * keep, 49.0) * CFG.av_pv
    put(f"  factor of the hours below rating {k:.4f}")
    for name, a, b in (("model 15.1", wf, pv), ("wind held at rating, sum kept", held, pv),
                       ("solar losses before the inverter limit", wf, early),
                       ("both", held, early)):
        put("  {}: net {:.2f} GWh, cut {:.0f} MWh in {} h".format(name, *end(a, b)))


def sanity() -> None:
    """The tests a model must pass before anyone believes its yearly sum."""
    r = src.plant_year()
    cut = np.clip(r["poc"] - 100, 0, None).sum()
    out = (np.minimum(r["poc"], 100) - r["net"]).sum()
    left = (r["w_av"] + r["pv_av"] - r["el_loss"] - r["aux"]).sum() - cut - out - r["net"].sum()
    put(f"energy left over after all rows: {left:.6f} MWh")
    put(f"highest hour: wind {r['w_av'].max():.2f} of 60 MW, PV {r['pv_av'].max():.2f} of 49 MW,"
        f" POC {r['net'].max():.2f} of 100 MW; PV at night {r['pv_av'][r['pv_dc'] <= 0].max():.3f}")
    v = src.hourly_inputs()[1]
    put(f"hub speed above 25 m/s: {(v > 25).sum()} h, above 20: {(v > 20).sum()} h, max {v.max():.1f}")


def knee() -> None:
    """A sharp, instantaneous curve and its ten-minute mean at 15 % turbulence."""
    def sharp(v):
        return np.clip(5 * (v ** 3 - 27) / (11.5 ** 3 - 27), 0, 5)
    z = np.linspace(-4, 4, 401)
    g = np.exp(-z ** 2 / 2)
    g /= g.sum()
    rows = [(f"{v:.2f}", f"{sharp(v):.3f}", f"{float((sharp(np.clip(v * (1 + .15 * z), 0, None)) * g).sum()):.3f}")
            for v in np.arange(3, 17.01, 0.25)]
    csv("ch15r-knee.csv", "v,sharp,mean", rows)
    put("knee: " + " ".join(str(rows[i]) for i in (20, 34, 48)))


# ------------------------------------------------- reactive power, shares
def reactive() -> None:
    r = src.plant_year()
    tan = math.tan(math.acos(0.95))
    ratio = r["pv_av"].sum() / r["pv_clip"].sum()
    got = np.clip(r["delivered"], 0, None)
    for name, share in (("PV alone", 1.0), ("shared 50 of 110", 50 / 110)):
        q = share * tan * got
        room = np.minimum(49.0, np.sqrt(np.clip(55.0 ** 2 - q ** 2, 0, None)))
        pv = np.minimum(r["pv_inv"], room) * ratio
        lost = float((r["pv_clip"] * ratio - pv).sum())
        n = int((np.minimum(r["pv_inv"], 49.0) > room + 1e-9).sum())
        put(f"reactive at the POC, {name}: {lost:.0f} MWh less at MV in {n} h; net"
            f" {1e3 * (end(r['w_av'], pv)[0] - end(r['w_av'], r['pv_clip'] * ratio)[0]):.0f} MWh")
    load = (r["el_loss"] - CFG.noload_mw).sum()
    f = 1 / 0.95 ** 2
    put(f"  load loss x {f:.3f}: {load:.0f} -> {load * f:.0f} MWh, {load * (f - 1):.0f} more")


def shares() -> None:
    r = src.plant_year()
    zero = np.zeros(8760)
    a, b, c = end(r["w_av"], zero)[0], end(zero, r["pv_av"])[0], end(r["w_av"], r["pv_av"])[0]
    put(f"POC, share of 876 GWh: wind alone {100 * a / 876:.1f}, PV alone {100 * b / 876:.1f},"
        f" sum {100 * (a + b) / 876:.1f}, together {100 * c / 876:.1f} %")
    put(f"hourly correlation of wind and PV {np.corrcoef(r['w_av'], r['pv_av'])[0, 1]:+.3f}")


# ------------------------------------------------- washing at two prices
def cleaning() -> None:
    _, _, _, rain, heavy, rate = l10.station_year()
    e = lab_f.daily_pv()
    truck = l10.METHODS["truck wet"]["cost"] * l10.N_MODULES
    dirty = float((lab_f.simulate(None, 0, rate, rain, heavy)[0] * e).sum())

    def cost(trig: float, price: float, scale: float = 1.0, removal=None):
        ls, n = lab_f.simulate("truck wet", -trig / 100, rate * scale, rain, heavy, removal)
        lost = float((ls * e).sum())
        return lost * price / 1e3, n * truck / 1e3, n, lost

    rows = []
    for t in (2, 3, 4, 5, 6, 7, 8, 9, 10, 12):
        a, c, n, lost = cost(t, 70)
        rows.append((t, f"{a:.1f}", f"{c:.1f}", f"{a + c:.1f}"))
        put(f"trigger {t} %: {n} washes, lost {lost:.0f} MWh = {a:.0f} k u at 70, wash {c:.0f},"
            f" sum {a + c:.1f}; at 50: {a * 5 / 7 + c:.1f}")
    csv("ch15r-cleaning.csv", "trig,lost,cost,sum", rows)
    fine = np.arange(2, 14.01, 0.25)
    for price in (50, 70, 100):
        x = [sum(cost(t, price)[:2]) for t in fine]
        k = int(np.argmin(x))
        near = [t for t, v in zip(fine, x) if v < x[k] + 10]
        put(f"  price {price}: best trigger {fine[k]:.2f} %, {x[k]:.1f} k u; within 10 k u of it"
            f" {min(near):.2f}..{max(near):.2f} %")
    for sc in (0.5, 1.0, 1.5):
        x = [(sum(cost(t, 70, sc)[:2]), t, cost(t, 70, sc)[2]) for t in range(2, 16)]
        b, four = min(x), x[2]
        put(f"  dust x{sc}, price 70: best whole step {b[1]} %, {b[2]} washes, {b[0]:.0f} k u;"
            f" 4 %: {four[2]} washes, {four[0]:.0f} k u")
    for t in (4, 6, 8):
        put(f"  trigger {t} %, gain over no washing at 70:" + "".join(
            f" removal {100 * rem:.0f} % {dirty * .07 - sum(cost(t, 70, 1.0, rem)[:2]):.0f} k u"
            f" ({cost(t, 70, 1.0, rem)[2]} washes);" for rem in (0.95, 0.80)))
    for name, meth, every in lab_f.POLICIES[1:]:
        ls, n = lab_f.simulate(meth, every, rate, rain, heavy)
        c = n * l10.METHODS[meth]["cost"] * l10.N_MODULES / 1e3
        m3 = n * l10.METHODS[meth]["water"] * l10.N_MODULES / 1e3
        put(f"  policy {name}: gain at 70 {(dirty - (ls * e).sum()) * .07 - c:.0f} k u, water {m3:.0f} m3,"
            f" {n} times")
    none = float((lab_f.simulate(None, 0, rate * .5, rain, heavy)[0] * e).sum())
    for name, meth, every in lab_f.POLICIES[1:]:
        ls, n = lab_f.simulate(meth, every, rate * .5, rain, heavy)
        c = n * l10.METHODS[meth]["cost"] * l10.N_MODULES / 1e3
        put(f"  half the dust, {name}: gain at 70 {(none - (ls * e).sum()) * .07 - c:.0f} k u")


# ------------------------------------------------- forecast
def one_forecast_hour() -> None:
    """The day-ahead forecast of one hour, step by step, at 33 kV."""
    w_, pv, clear, v, curve = fc.truth()
    wf, pf = fc.nwp(24)
    k = np.where(clear > 0.5, pf / np.maximum(clear, 1e-6), 0)
    vf = np.interp(wf, *map(np.array, zip(*[(c, 0.5 * i) for i, c in enumerate(curve)
                                           if 0 < c < curve.max()])))
    f = wf + pf
    ok = np.where((np.arange(8760) >= fc.TEST0) & (np.abs(f - 55) < 0.15) & (pf > 8)
                  & (wf > 15) & (k < 0.97))[0]
    for i in ok[:12]:
        put(f"  hour {i} (day {i // 24 + 1}, {i % 24:02d} h): forecast speed {vf[i]:.2f} m/s ->"
            f" {wf[i]:.2f} MW; clear sky {clear[i]:.2f} x {k[i]:.3f} = {pf[i]:.2f}; sum {f[i]:.2f};"
            f" real {v[i]:.2f} m/s {w_[i]:.2f} + {pv[i]:.2f} = {w_[i] + pv[i]:.2f}")
    put("farm curve (m/s: MW): " + " ".join(f"{0.5 * i:.1f}:{c:.1f}" for i, c in enumerate(curve)
                                           if 6 <= i <= 30))
    csv("ch15r-farmcurve.csv", "v,p", [(0.5 * i, f"{c:.2f}") for i, c in enumerate(curve) if i <= 40])


def horizon_mw() -> None:
    w_, pv, clear, *_ = fc.truth()
    h, test = w_ + pv, np.arange(8760) >= fc.TEST0
    rows = []
    for L in (1, 2, 3, 6, 12, 24, 36, 48):
        s = ym.persistence(w_, L) + ym.smart_persistence(pv, clear, L)
        rows.append((L, *(f"{ym.scores(x, h, test)['rmse']:.2f}"
                          for x in (ym.persistence(h, L), s, sum(fc.nwp(L))))))
    csv("ch15r-horizon.csv", "lead,pers,smart,nwp", rows)


def levels() -> None:
    """Band offsets that depend on the forecast level."""
    w_, pv, *_ = fc.truth()
    h, f = w_ + pv, sum(fc.nwp(24))
    train = np.arange(8760) < fc.TEST0
    for a, b in ((0, 20), (20, 50), (50, 80), (80, 200)):
        m = train & (f >= a) & (f < b)
        q = np.quantile((h - f)[m], [.1, .9])
        put(f"  forecast {a}-{b} MW: {m.sum()} training hours, offsets {q[0]:.1f} {q[1]:+.1f} MW")


def rolling() -> None:
    """Bias of the corrected forecast by test month: fixed and rolling fit."""
    w_, pv, *_ = fc.truth()
    h, f = w_ + pv, sum(fc.nwp(24))
    month = src.plant_year()["month"]
    t = np.arange(8760)
    for name, back in (("fixed Jan-Aug", None), ("last 60 days", 60 * 24)):
        out = []
        for m in range(8, 12):
            i0 = int(t[month == m][0])
            tr = (t < fc.TEST0) if back is None else (t < i0) & (t >= i0 - back)
            c = np.polyfit(f[tr], h[tr], 1)
            e = np.polyval(c, f[month == m]) - h[month == m]
            out.append((e.mean(), math.sqrt((e ** 2).mean())))
        put(f"correction {name}: bias " + " ".join(f"{a:+.2f}" for a, _ in out)
            + "; RMSE " + " ".join(f"{b:.2f}" for _, b in out))


def ramps_tolerance() -> None:
    w_, pv, *_ = fc.truth()
    h = w_ + pv
    test = np.arange(8760) >= fc.TEST0
    o, g = ym.ramps(h, 15.0), ym.ramps(sum(fc.nwp(24)), 15.0)
    for tol in (0, 1):
        near = lambda x, s: np.any([np.roll(x, d) == s for d in range(-tol, tol + 1)], axis=0)  # noqa: E731
        hit = sum(int((test & (o == s) & near(g, s)).sum()) for s in (1, -1))
        good = sum(int((test & (g == s) & near(o, s)).sum()) for s in (1, -1))
        put(f"ramps, tolerance {tol} h: observed {int((test & (o != 0)).sum())}, hit {hit},"
            f" alarms {int((test & (g != 0)).sum())}, right {good}")


def reserve() -> None:
    sch, h = lab_g.quantile_fc(0.5)
    test = np.arange(8760) >= fc.TEST0
    s, a = sch[test], np.minimum(h[test], 100.0)
    d = s - a
    short = d[d > 0]
    put(f"P50 offer: shortfall in {len(short)} h of {test.sum()}, {short.sum():.0f} MWh; above 20 MW in"
        f" {(short > 20).sum()} h with {short[short > 20].sum():.0f} MWh in all,"
        f" {np.clip(short - 20, 0, None).sum():.0f} MWh of it above 20 MW")

    def left(pmax: float, emax: float) -> float:
        soc, eta, out = 0.5 * emax, math.sqrt(0.86), 0.0
        for x in d:
            if x > 0:
                dis = min(x, pmax, soc * eta)
                soc -= dis / eta
                out += x - dis
            else:
                soc += min(-x, pmax, (emax - soc) / eta) * eta
        return out
    for name, p, e in (("20 MW, 32 MWh", 20, 32), ("20 MW, unlimited energy", 20, 1e7),
                       ("unlimited power, 32 MWh", 1e6, 32)):
        put(f"  battery {name}: removes {100 * (1 - left(p, e) / short.sum()):.0f} %")
    q10 = lab_g.quantile_fc(0.1)[0][test]
    gap = s - q10
    put(f"  distance median to level 10: mean {gap.mean():.1f}, largest {gap.max():.1f} MW")


def main() -> None:
    for part in (limits, sanity, knee, reactive, shares, cleaning, one_forecast_hour, horizon_mw, levels,
                 rolling, ramps_tolerance, reserve):
        put(f"[{part.__name__}]")
        part()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons_more.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
