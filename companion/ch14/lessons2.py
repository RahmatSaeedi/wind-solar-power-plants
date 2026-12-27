"""Second round of numbers for the rewritten chapter 14 (December 2026).

    python -m companion.ch14.lessons2

Writes companion/ch14/expected/lessons2.txt and diagrams/data/ch14r-*.csv.
Here every hour keeps its own wind speed, and its direction is spread over two
degrees in quarter-degree steps, so that a step in the layout is not hidden by
the step of the direction table.  The
published yearly energies (236.9, 193.1, 196.9 GWh) stay those of
lessons.py; the two models differ by less than 0.3 %.
"""
from __future__ import annotations

import heapq
import itertools
import math
from functools import lru_cache

import numpy as np

from companion.ch13 import sources as s13
from companion.ch14 import examples_a as ea, examples_b as eb, examples_c as ec
from companion.ch14 import examples_e as ee, examples_i as ei, lab_d
from companion.ch14 import lessons as ls, sources as src
from companion.ch14.common import EXPECTED, csv
from plantp import datapack, siting as st, wind as w

G, D, HUB, LT, CAMP, FARM_A = ls.G, ls.D, ls.HUB, ls.LT, ls.CAMP, ls.FARM_A
HOUSE_D = src.DWELLINGS["roadside house D"]
PRICE = 70.0                                # u per MWh, teaching
OUT: list[str] = []


def put(line: str = "") -> None:
    OUT.append(line)


@lru_cache(maxsize=1)
def _hours():
    h = datapack.load_hourly()
    v = h["ws_100m_ms"].to_numpy(float)
    wd = h["wd_100m_deg"].to_numpy(float)
    rho = s13.hub_density(h["p_hpa"].to_numpy(float), h["t_air_c"].to_numpy(float))
    veq = w.density_equivalent_speed(v, rho)
    vg, _, _, ctg = eb.l11.rotor.curve_arrays()
    return veq, wd, 1 - np.sqrt(1 - np.minimum(np.interp(veq, vg, ctg), 0.999))


STEP = 0.25                                 # direction step, degrees
SPREAD = np.arange(-0.875, 0.9, STEP)       # an hour's direction, spread over 2 degrees


def _factor(xy, step: float) -> np.ndarray:
    """Wake factor [direction, turbine] on a fine circle of directions."""
    th = np.radians((np.arange(round(360 / step)) + 0.5) * step)
    ux, uy = -np.sin(th), -np.cos(th)
    dx = xy[None, :, 0] - xy[:, None, 0]
    dy = xy[None, :, 1] - xy[:, None, 1]
    x = dx[None] * ux[:, None, None] + dy[None] * uy[:, None, None]
    y = np.abs(dx[None] * uy[:, None, None] - dy[None] * ux[:, None, None])
    hit = (x > 1e-6) & (y < D / 2 + 0.05 * x)
    g = np.where(hit, (D / (D + 0.1 * np.where(hit, x, 1.0))) ** 2, 0.0)
    return np.sqrt((g ** 2).sum(axis=1))


def fine(xy, speedup=None, step: float = STEP) -> tuple[float, float]:
    """Free and waked energy, GWh a year: Jensen wakes, hour by hour.  The
    record gives whole degrees; with the fine step each hour is spread over
    two degrees, with a coarse step it sits in the middle of its bin."""
    veq, wd, c = _hours()
    xy = np.asarray(xy, float)
    s = np.zeros(len(xy)) if speedup is None else np.asarray(speedup, float)
    g = _factor(xy, step)
    on = (np.round(veq / 0.5) * 0.5 >= 2.5)[:, None]
    shifts = SPREAD if step == STEP else (0.0,)
    ew = 0.0
    for d in shifts:
        k = np.floor(((wd + d) % 360) / step).astype(int) % len(g)
        ew += float((eb.l11.pack_power(veq[:, None] * (1 - c[:, None] * g[k]) * (1 + s)) * on).sum())
    ef = float((eb.l11.pack_power(veq[:, None] * (1 + s)) * on).sum())
    return ef * LT / 1e6, ew / len(shifts) * LT / 1e6


# ------------------------------------------------------------- spacing
def spacing() -> None:
    data, e = [], {}
    for k in np.arange(3, 12.01, 0.5):
        f, en = fine(ls.plain(0, k * D))
        e[k] = en
        data.append((f"{k:.2f}", f"{100 * (1 - en / f):.2f}", f"{en:.2f}"))
        if k in (3, 4, 5, 6, 8, 10, 12):
            put(f"B1 facing rows {k:.0f} D: loss {100 * (1 - en / f):.2f} %, {en:.2f} GWh,"
                f" deficit factor {(1 / (1 + 0.1 * k)) ** 2:.3f}")
    csv("ch14r-spacing.csv", "k,loss,e", data)
    b = {dx: fine(_west(dx))[1] for dx in (0, 300, 600, 900)}
    put("B1 W2b, west row moved west: " + ", ".join(f"{k} m {v:.2f}" for k, v in b.items()))
    for nm, gain, km in (("facing 8 to 10 D", e[10.0] - e[8.0], .3), ("W2b 8 to 10 D", b[300] - b[0], .3),
                         ("W2b 900 m", b[900] - b[0], .9)):
        cost = km * (3 * 150 + 250)
        put(f"B1 {nm}: {gain:+.2f} GWh = {PRICE * gain:.0f} k u a year; cost {cost:.0f} k u;"
            f" payback {cost / PRICE / gain:.1f} years; as wind {gain / b[0] * 200 / 1.82:.1f} % of six turbines")
    lee = {dx: eb.speedups(_west(dx)) for dx in (0, 900)}
    put(f"B1 west row in the simple terrain filter: {100 * lee[0][:6].mean():+.1f} % of wind today,"
        f" {100 * lee[900][:6].mean():+.1f} % after 900 m; energy with it"
        f" {fine(_west(900), lee[900])[1] - fine(_west(0), lee[0])[1]:+.1f} GWh")
    for step in (10, 5, 2, STEP):
        r = [fine(ls.plain(0, k * D), step=step)[1] for k in (6, 7, 8, 9, 10)]
        put(f"B1 direction step {step} deg, 6..10 D: " + " ".join(f"{v:.2f}" for v in r))
    f0 = fine(ls.plain(0))[1]
    put("B2 shift, hour by hour: " + ", ".join(f"{s} m {fine(ls.plain(s))[1] - f0:+.2f}" for s in range(0, 1801, 300)))
    veq, wd, c = _hours()
    west = (wd >= 265) & (wd <= 275)
    for s_ in (0, 300, 600, 1200, 1800):
        f, en = fine(ls.plain(s_))
        full = eb.l11.pack_power(veq[:, None]) * np.ones((1, 12)) * (np.round(veq / .5) * .5 >= 2.5)[:, None]
        g = _factor(ls.plain(s_), STEP)
        lost = 0.0
        for d in SPREAD:
            k = np.floor(((wd + d) % 360) / STEP).astype(int) % len(g)
            pw = eb.l11.pack_power(veq[:, None] * (1 - c[:, None] * g[k])) * (np.round(veq / .5) * .5 >= 2.5)[:, None]
            lost += float((full - pw)[west].sum()) / len(SPREAD)
        put(f"B2 shift {s_}: loss {f - en:.2f} GWh, in wind from 265-275 deg {lost * LT / 1e6:.2f}; energy {en:.2f}")
    best = max(range(900, 1476, 5), key=lambda s: fine(ls.plain(s))[1])
    put(f"B2 best shift up to 1475 m: {best} m, {fine(ls.plain(best))[1] - fine(ls.plain(1200))[1]:+.2f} GWh over 1200 m")
    csv("ch14r-shift.csv", "shift,e,loss,noise",
        [(s, f"{(q := fine(ls.plain(s)))[1]:.2f}", f"{100 * (1 - q[1] / q[0]):.2f}",
          f"{ls.noise(ls.plain(s), CAMP):.1f}") for s in range(0, 1801, 50)])
    for nm, xy in ls.lay().items():
        f, en = fine(xy, eb.speedups(xy))
        put(f"B2 {nm} hour by hour {en:.2f} against {ls.farm(xy, eb.speedups(xy))[1]:.2f} GWh")


P90_W2B: dict = {}                          # filled by transfer(), used by mixed()
U_MAST = 2.52                               # % of speed, long term, chapter 13


def sens(xy, speedup, d: float = 0.02) -> float:
    """% of farm energy per 1 % of wind speed, on the wind table behind the
    published energies: all speeds times (1 + d) and (1 - d), thrust and wakes
    computed again.  Same method as companion.ch16.ridge."""
    t, v, _ = ls._wind()
    g = ls.wake_factor(np.asarray(xy, float))
    s = np.asarray(speedup, float)
    vg, _, _, ctg = eb.l11.rotor.curve_arrays()

    def energy(x: float) -> float:
        u = v * (1 + x)
        c = 1 - np.sqrt(np.maximum(1 - np.interp(u, vg, ctg), 0))
        vs = u[None, :, None] * (1 - c[None, :, None] * g[:, None, :]) * (1 + s)
        return float((t[:, :, None] * eb.l11.pack_power(vs)).sum())

    return round((energy(d) - energy(-d)) / (2 * d * energy(0.0)), 2)


def _west(dx: float) -> np.ndarray:
    xy = ls.lay()["W2b"].copy()
    xy[:6, 0] -= dx
    return xy


# ------------------------------------------------------------- what the ridge depends on
def transfer() -> None:
    z = src.terrain()
    zm = float(G.sample(z, [ei.MAST[0]], [ei.MAST[1]])[0])
    e, lin, quad, s = {}, {}, {}, {}
    for nm in ("W1", "W2b"):
        xy = ls.lay()[nm]
        dd = np.hypot(xy[:, 0] - ei.MAST[0], xy[:, 1] - ei.MAST[1]) / 1e3
        dz = np.abs(G.sample(z, xy[:, 0], xy[:, 1]) - zm)
        lin[nm] = float((0.5 + 0.5 * dd + 0.1 * dz).mean())
        quad[nm] = float(np.sqrt(0.5 ** 2 + (0.5 * dd) ** 2 + (0.1 * dz) ** 2).mean())
        e[nm] = ls.farm(xy, eb.speedups(xy))[1]
        s[nm] = sens(xy, eb.speedups(xy))
        put(f"A5 {nm}: +1 % of wind gives +{s[nm]:.2f} % of energy; common error {s[nm] * U_MAST:.1f} %")
        put(f"A5 {nm}: mean distance {dd.mean():.2f} km, height {dz.mean():.1f} m; added {lin[nm]:.2f} %,"
            f" root of squares {quad[nm]:.2f} %; energy {s[nm] * lin[nm]:.1f} / {s[nm] * quad[nm]:.1f} %")
    e17 = ls.farm(ls.lay()["W1"], np.full(12, 0.17))[1]
    H, Lh = 70.0, 420 * math.sqrt(math.log(2))
    hub = 2 * H / Lh * math.exp(-3 * HUB / Lh)
    e17b = ls.farm(ls.lay()["W1"], np.full(12, hub))[1]
    put(f"A5 rule {100 * hub:.1f} %: {e17b:.1f} GWh (17 %: {e17:.1f})")
    s17 = sens(ls.lay()["W1"], np.full(12, hub))
    put(f"A5 W1 with 17 %: +1 % of wind gives +{s17:.2f} % of energy; transfer error {s17 * lin['W1']:.1f} %")
    for base, ew, s1 in (("9 %", e["W1"], s["W1"]), ("17 %", e17b, s17)):
        for how, u in (("added", lin), ("squares", quad)):
            for com in (0.0, U_MAST):
                a = ew * (1 - 1.2816 * s1 * math.hypot(u["W1"], com) / 100)
                b = e["W2b"] * (1 - 1.2816 * s["W2b"] * math.hypot(u["W2b"], com) / 100)
                P90_W2B[how, com] = b
                put(f"A5 speed-up {base}, {how}, common {com} % of speed: P90 {a:.1f} - {b:.1f} = {a - b:.1f} GWh")
    r = ei.rix(z, G.cell)
    x = G.sample(r, ls.lay()["W1"][:, 0], ls.lay()["W1"][:, 1])
    r3 = ei.rix(3 * (z - z.min()) + z.min(), G.cell)
    x3 = G.sample(r3, ls.lay()["W1"][:, 0], ls.lay()["W1"][:, 1])
    m3 = float(G.sample(r3, [ei.MAST[0]], [ei.MAST[1]])[0])
    put(f"A5 ruggedness index at W1 {100 * x.mean():.1f} %, terrain x3 {100 * x3.mean():.1f} %, at the mast x3 {100 * m3:.1f} %")
    wd, v = _hours()[1], _hours()[0]
    for h in (15, 20, 30):
        ns = (np.abs((wd + 90) % 180 - 90) <= h)
        put(f"A5 wind within {h} deg of the north-south line {100 * ns.mean():.1f} % of hours, above 10 m/s"
            f" {100 * (ns & (v > 10)).mean():.1f} %")
    zt = G.interp(z, ls.lay()["W1"][:, 0], ls.lay()["W1"][:, 1])
    zs = G.sample(z, ls.lay()["W1"][:, 0], ls.lay()["W1"][:, 1])
    put(f"C6 highest W1 ground {zt.max():.1f} (cell {zs.max():.1f}) m, tip {max(zt.max(), zs.max()) + 175:.0f} m")


# ------------------------------------------------------------- Kaveh's mixed layout
def evaluate(nm: str, xy) -> None:
    el, az, days, step = ec.sun_year(2.0)
    sp = eb.speedups(xy)
    e = ls.farm(xy, sp)[1]
    ef = fine(xy, sp)[1]
    bad = {k + 1: ls.broken(*p) for k, p in enumerate(xy) if ls.broken(*p)}
    nest = np.hypot(xy[:, 0] - src.NEST[0], xy[:, 1] - src.NEST[1])
    dd = np.hypot(xy[:, None, 0] - xy[None, :, 0], xy[:, None, 1] - xy[None, :, 1])
    dmin = dd[dd > 0].min()
    strings, tot = st.radial_strings(xy, src.SITE_SUB, 4)
    ln, extra, _, cross, worst = ec.road_network(xy)
    fl = []
    for h in (CAMP, FARM_A):
        m = st.flicker_minutes(h, [tuple(p) for p in xy], HUB, 75.0, el, az, step,
                               z_house=float(ec.z_at([h])[0]), z_turb=ec.z_at(xy), max_dist=1500.0)
        fl.append(m.sum() / 60)
    fp = lab_d.footprint(xy)
    put(f"D {nm}: {e:.1f} GWh ({ef:.1f} hour by hour); camp {ls.noise(xy, CAMP):.1f}, A {ls.noise(xy, FARM_A):.1f};"
        f" broken {bad}; nest {nest.min():.0f} m, inside 2 km {int((nest < 2000).sum())}; closest {dmin / D:.2f} D,"
        f" turbulence {_ti(dmin / D):.3f}; strings {tot / 1e3:.1f} km {strings}; road {(ln + extra) / 1e3:.1f} km,"
        f" steepest {100 * worst:.1f} %; flicker camp {fl[0]:.0f}, A {fl[1]:.0f} h;"
        f" grazing {fp['customary grazing (Apr-Oct)']:.1f} ha")


def _ti(x: float) -> float:
    return math.hypot(0.132, 1 / (1.5 + 0.8 * x / 0.6))


def mixed() -> None:
    w1 = ls.lay()["W1"]
    seven = np.array([p for p in w1 if math.dist(p, src.NEST) >= 1000])
    put(f"D ridge places kept, y: {[int(p[1]) for p in seven]}")
    for y0 in (2700, 3300):
        evaluate(f"mixed, east row from {y0}",
                 np.vstack([seven, [[4800.0, y0 + 600.0 * k] for k in range(5)]]))
    evaluate("seven ridge places alone", seven)
    for nm in ("W1", "W2", "W2b"):
        evaluate(nm, ls.lay()[nm])
    # P90 of the mixed layout, same rule as transfer()
    z = src.terrain()
    zm = float(G.sample(z, [ei.MAST[0]], [ei.MAST[1]])[0])
    for y0 in (2700, 3300):
        xy = np.vstack([seven, [[4800.0, y0 + 600.0 * k] for k in range(5)]])
        dd = np.hypot(xy[:, 0] - ei.MAST[0], xy[:, 1] - ei.MAST[1]) / 1e3
        dz = np.abs(G.sample(z, xy[:, 0], xy[:, 1]) - zm)
        li, qu = (0.5 + .5 * dd + .1 * dz).mean(), np.sqrt(.25 + (.5 * dd) ** 2 + (.1 * dz) ** 2).mean()
        e = ls.farm(xy, eb.speedups(xy))[1]
        sm = sens(xy, eb.speedups(xy))
        put(f"D mixed {y0}: transfer {li:.2f} / {qu:.2f} %, +1 % of wind gives +{sm:.2f} % of energy;"
            f" P90 lead over W2b: " + ", ".join(
                f"{how} common {com} {e * (1 - 1.2816 * sm * math.hypot(u, com) / 100) - P90_W2B[how, com]:.1f}"
                for how, u in (("added", li), ("squares", qu)) for com in (0.0, U_MAST)) + " GWh")


# ------------------------------------------------------------- setbacks: land each rule frees
def freed() -> None:
    x, y = G.mesh()
    site = ea.site_mask()
    d = ea.distances()
    slope = st.slope_percent(src.terrain(), G.cell)
    no = {k: site & (d[k] < r) for k, r in ea.WT_SETBACK.items()}
    no["slope"] = site & (slope > ea.WT_SLOPE)
    allno = np.zeros(x.shape, bool)
    for v in no.values():
        allno |= v
    for k, v in no.items():
        rest = np.zeros(x.shape, bool)
        for q, u in no.items():
            if q != k:
                rest |= u
        put(f"A3 {k}: closes {v.sum() * ls.CELL_HA:.0f} ha, alone {(v & ~rest).sum() * ls.CELL_HA:.0f} ha")


# ------------------------------------------------------------- noise
def quiet() -> None:
    xy = ls.lay()["W2b"]
    ok = []
    for n in (2, 3, 4, 5):
        good = []
        for c in itertools.combinations(range(12), n):
            lw = np.full(12, 106.0)
            lw[list(c)] -= 2
            a, b = ls.noise(xy, CAMP, lw=lw), ls.noise(xy, FARM_A, lw=lw)
            if max(a, b) <= 40.0:
                good.append((tuple(k + 1 for k in c), round(a, 3), round(b, 3)))
        put(f"C3 sets of {n}: {len(good)} of {math.comb(12, n)} work; {good[:6]}")
        ok += good
    order = np.argsort(np.hypot(xy[:, 0] - CAMP[0], xy[:, 1] - CAMP[1]))
    put(f"C3 order by distance from the camp: {[int(k) + 1 for k in order]}")
    for k in range(12):
        lw = np.full(12, 106.0)
        lw[k] -= 2
        b = ls.noise(xy, FARM_A, lw=lw)
        if b <= 40:
            put(f"C3 winter: T{k + 1:02d} alone quiet, farm A {b:.2f}")
    per = 196.88 * 1.81 / 12 / 100
    veq, _, _ = _hours()
    pw, hour = eb.l11.pack_power(veq), np.arange(len(veq))
    night = (hour % 24 >= 22) | (hour % 24 < 6)
    season = (hour // 24 + 1 >= 91) & (hour // 24 + 1 <= 304)
    sh = float(pw[night & season].sum() / pw[night].sum())
    put(f"C3 share of the night energy that falls in Apr-Oct {100 * sh:.0f} %")
    put(f"C3 one turbine quiet every night of the year {per:.3f} GWh; four in Apr-Oct {4 * per * sh:.2f};"
        f" one in Nov-Mar {per * (1 - sh):.2f}; together {4 * per * sh + per * (1 - sh):.2f} GWh"
        f" = {PRICE * (4 * per * sh + per * (1 - sh)):.0f} k u; W2b then {196.88 - 4 * per * sh - per * (1 - sh):.1f}")
    for nm in ("W2", "W2b"):
        q = ls.lay()[nm]
        put(f"C3 {nm} all twelve quiet: camp {ls.noise(q, CAMP, lw=104.0):.1f}, A {ls.noise(q, FARM_A, lw=104.0):.1f}")
    x, y = G.mesh()
    gr = st.in_polygon(x, y, src.TENURE["customary grazing (Apr-Oct)"])
    lw = np.full(12, 106.0)
    lw[[4, 5, 9, 10]] -= 2
    for nm, l_ in (("normal", 106.0), ("four quiet", lw), ("all quiet", 104.0)):
        v = np.array([ls.noise(xy, p, lw=l_) for p in zip(x[gr], y[gr])])
        put(f"F2 grazing land above 40 dB(A), {nm}: {100 * (v > 40).mean():.1f} %")
    octave()


def octave() -> None:
    """Assumed spectrum of a 106 dB(A) turbine, octaves 63 Hz .. 8 kHz, with
    ISO-type air absorption tables (dB/km) for three states of the air."""
    rel = np.array([-20.0, -12.5, -7.5, -5.0, -5.0, -8.0, -13.0, -22.0])
    rel -= 10 * np.log10(np.sum(10 ** (rel / 10)))
    air = {"10 C, 70 %": (0.1, 0.4, 1.0, 1.9, 3.7, 9.7, 32.8, 117.0),
           "20 C, 70 %": (0.1, 0.3, 1.1, 2.8, 5.0, 9.0, 22.9, 76.6),
           "15 C, 20 %": (0.3, 0.6, 1.2, 2.7, 8.2, 28.2, 88.8, 202.0)}
    xy = ls.lay()["W2b"]
    r = np.hypot(np.hypot(xy[:, 0] - CAMP[0], xy[:, 1] - CAMP[1]), HUB)
    for nm, a in air.items():
        lv = 106 + rel[None, :] - 10 * np.log10(2 * math.pi * r[:, None] ** 2) - np.array(a)[None, :] * r[:, None] / 1e3
        tot = 10 * math.log10(np.sum(10 ** (lv / 10)))
        put(f"C3 assumed spectrum, air {nm}: camp {tot:.1f} dB(A)")
    put(f"C3 with 5 dB/km: camp {ls.noise(xy, CAMP, alpha=0.005):.1f}")


# ------------------------------------------------------------- project sheet, second camp and house D
def sheet() -> None:
    base = ls.lay()["W2b"]
    rest = np.delete(base, 5, axis=0)
    homes = {"moved camp": ls.ALT_CAMP, "usual camp": CAMP, "A": FARM_A, "D": HOUSE_D}
    for nm, p in ls.CANDS.items():
        xy = np.vstack([rest, p])
        one = np.array([p])
        put(f"P {nm}: " + "; ".join(f"{h} {math.dist(p, q):.0f} m, alone {ls.noise(one, q):.1f}, eleven"
            f" {ls.noise(rest, q):.1f}, all {ls.noise(xy, q):.1f}, all quiet {ls.noise(xy, q, lw=104.0):.1f}"
            for h, q in homes.items()))


# ------------------------------------------------------------- roads
def roads() -> None:
    xy = ls.lay()["W2b"]
    pts = np.vstack([np.array(src.SITE_ENTRANCE), xy])
    edges, ln = st.minimum_spanning_tree(pts)
    put(f"C1 W2b road tree {ln / 1e3:.2f} km, edges {[(int(a), int(b)) for a, b in edges]}")
    bend = (4890.0, 1690.0)
    seg = []
    for a, b in edges:
        q = [pts[a], pts[b]]
        if abs(math.dist(pts[a], pts[b]) - math.dist(src.SITE_ENTRANCE, (4800., 2700.))) < 1:
            q = [pts[a], np.array(bend), pts[b]]
        seg += [(f"{p[0] / 1e3:.3f}", f"{p[1] / 1e3:.3f}") for p in q] + [("nan", "nan")]
    csv("ch14r-roads.csv", "x,y", seg)
    # slope read cell by cell against bilinear reading
    z = src.terrain()
    for nm in ("W1", "W2b"):
        q = np.vstack([np.array(src.SITE_ENTRANCE), ls.lay()[nm]])
        eds, _ = st.minimum_spanning_tree(q)
        g1 = g2 = 0.0
        for a, b in eds:
            n = max(int(math.dist(q[a], q[b]) // 10), 2)
            xs, ys = np.linspace(q[a][0], q[b][0], n), np.linspace(q[a][1], q[b][1], n)
            h = math.dist(q[a], q[b]) / (n - 1)
            g1 = max(g1, np.abs(np.diff(G.sample(z, xs, ys))).max() / h)
            g2 = max(g2, np.abs(np.diff(G.interp(z, xs, ys))).max() / h)
        put(f"C1 {nm} steepest road slope: cell steps {100 * g1:.0f} %, bilinear {100 * g2:.1f} %")


# ------------------------------------------------------------- corridor
def _dirs16(cost, a, b, cell):
    """Least-cost path with 16 directions (knight moves), for its length."""
    mv = [(i, j) for i in range(-2, 3) for j in range(-2, 3)
          if (i, j) != (0, 0) and math.gcd(i, j) == 1]
    ny, nx = cost.shape
    dist = np.full(cost.shape, np.inf)
    prev = {}
    dist[a] = 0
    pq = [(0.0, a)]
    while pq:
        d0, u = heapq.heappop(pq)
        if d0 > dist[u]:
            continue
        if u == b:
            break
        for i, j in mv:
            v = (u[0] + i, u[1] + j)
            if not (0 <= v[0] < ny and 0 <= v[1] < nx) or not np.isfinite(cost[v]):
                continue
            mid = [(u[0] + i * t / 4, u[1] + j * t / 4) for t in (1, 2, 3)]
            cs = [cost[int(round(p[0])), int(round(p[1]))] for p in mid]
            if not all(np.isfinite(cs)):
                continue
            c = (cost[u] / 2 + sum(cs) + cost[v] / 2) / 4 * math.hypot(i, j) * cell
            if d0 + c < dist[v] - 1e-9:
                dist[v] = d0 + c
                prev[v] = u
                heapq.heappush(pq, (d0 + c, v))
    p = [b]
    while p[-1] != a:
        p.append(prev[p[-1]])
    return p[::-1], dist[b]


def corridor() -> None:
    x, y = G.mesh()
    base = ee.cost_raster()
    block = st.in_polygon(x, y, src.PV_BLOCK)
    a, b = G.index(*src.SITE_SUB), G.index(*src.GRID_SUB)
    farm = st.in_polygon(x, y, src.TENURE["corridor farmland"])
    n = 400
    lx, ly = np.linspace(6500, 12700, n), np.linspace(3500, 3000, n)
    L = math.dist((6500, 3500), (12700, 3000))
    on = st.in_polygon(lx, ly, src.TENURE["corridor farmland"])
    put(f"E1 true straight line {L:.0f} m, on farmland {on.mean() * L:.0f} m,"
        f" nearest to the ruin {np.hypot(lx - src.RUIN[0], ly - src.RUIN[1]).min():.0f} m")
    p16, c16 = _dirs16(base, a, b, 50.0)
    len16 = sum(math.dist(p, q) for p, q in zip(p16, p16[1:])) * 50
    put(f"E1 sixteen directions: {len16:.0f} m, cost {c16:.0f}")
    for nm, close in (("open", False), ("PV block closed", True)):
        c = base.copy()
        if close:
            c[block] = np.inf
        path, best = st.least_cost_path(c, a, b, 50.0)
        t = ee.route_stats(path)
        tot = st.cost_distance(c, a, 50.0) + st.cost_distance(c, b, 50.0)
        mn = tot[np.isfinite(tot)].min()
        for pc in (1, 3, 5, 10):
            band = tot <= mn * (1 + pc / 100)
            put(f"E2 {nm} {pc} %: {band.sum() * ls.CELL_HA:.0f} ha, farmland {100 * (band & farm).sum() / band.sum():.0f} %,"
                f" inside the block {(band & block).sum() * ls.CELL_HA:.0f} ha, x 9-12.4 south of y 2.3"
                f" {(band & (x > 9000) & (x < 12400) & (y < 2300)).sum() * ls.CELL_HA:.0f} ha,"
                f" north of 3.9 {(band & (x > 9000) & (x < 12400) & (y > 3900)).sum() * ls.CELL_HA:.0f} ha")
        for pc in (1, 3, 5, 10):
            col = tot[:, int(10500 // 50)] <= mn * (1 + pc / 100)
            put(f"E2 {nm} {pc} %: width at x = 10.5 km {col.sum() * 50} m")
        south = tot[(x > 10000) & (x < 11000) & (y < 2300)]
        put(f"E2 {nm}: best {best:.0f} m, length {t['km']:.2f} km; best way south {100 * (south.min() / mn - 1):.1f} % more")
        if close:
            band = tot <= mn * 1.05
            csv("ch14r-corridor.csv", "x,y", [(f"{(i + .5) * .05:.3f}", f"{(j + .5) * .05:.3f}")
                for j in range(0, G.ny, 2) for i in range(0, G.nx, 2) if band[j, i]])
            put(f"E2 closed: nearest to the ruin {np.hypot(x[band] - src.RUIN[0], y[band] - src.RUIN[1]).min():.0f} m")
    from scipy import ndimage
    away = ndimage.distance_transform_edt(~farm) * 50 - 25      # to the edge of the farmland cell
    for buf in (50.0, 100.0):
        c = base.copy()
        c[(away < buf) & ~farm] = np.inf
        q, _ = st.least_cost_path(c, a, b, 50.0)
        d = min(away[p] for p in q)
        put(f"E2 buffer {buf:.0f} m: length {ee.route_stats(q)['km']:.2f} km, nearest {d:.0f} m from the edge")


def land_types() -> None:
    """Length of the least-cost line over each kind of ground (example)."""
    c = ee.cost_raster()
    p, best = st.least_cost_path(c, G.index(*src.SITE_SUB), G.index(*src.GRID_SUB), 50.0)
    seg = {}
    for a, b in zip(p, p[1:]):
        h = math.dist(a, b) * 50
        for q in (a, b):
            seg[float(c[q])] = seg.get(float(c[q]), 0) + h / 2
    put(f"E1 least-cost route by weight: { {k: round(v) for k, v in seg.items()} }, cost {best:.0f}")
    turn = [0] + [k for k in range(1, len(p) - 1)
                  if (p[k][0] - p[k - 1][0], p[k][1] - p[k - 1][1]) != (p[k + 1][0] - p[k][0], p[k + 1][1] - p[k][1])]
    put(f"E1 bends in cells: {len(turn) - 1}")
    s = ee.straight_path()
    seg = {}
    for a, b in zip(s, s[1:]):
        h = math.dist(a, b) * 50
        for u in (a, b):
            seg[float(c[u])] = seg.get(float(c[u]), 0) + h / 2
    put(f"E1 straight cells by weight: { {k: round(v) for k, v in seg.items()} }")
    # southern route by the road (as in examples_e.routes), here also kept out of the PV block
    gx, gy = G.mesh()
    c = c.copy()
    c[st.in_polygon(gx, gy, src.PV_BLOCK)] = np.inf
    p1, _ = st.least_cost_path(c, G.index(*src.SITE_SUB), G.index(9000.0, 900.0), 50.0)
    p2, _ = st.least_cost_path(c, G.index(9000.0, 900.0), G.index(*src.GRID_SUB), 50.0)
    s = p1 + p2[1:]
    seg = {}
    for a, b in zip(s, s[1:]):
        h = math.dist(a, b) * 50
        for u in (a, b):
            seg[float(c[u])] = seg.get(float(c[u]), 0) + h / 2
    put(f"E1 southern route by weight: { {k: round(v) for k, v in seg.items()} }")
    csv("ch14r-south.csv", "x,y", [(f"{(q[1] + .5) * .05:.3f}", f"{(q[0] + .5) * .05:.3f}") for q in s])


def shares() -> None:
    a, b, c = 28.54, 26.16, 25.35
    put(f"E3 chosen over best outside the block {100 * (a / b - 1):.1f} %, over best of all {100 * (a / c - 1):.1f} %")


def stations_split() -> None:
    """Straight cable from 210 combiner boxes to 10 stations when the block is
    two pieces of 670 m: 105 boxes and five stations in each piece."""
    tot, n = [], 0
    for x0 in (6900.0, 7630.0):
        xs = x0 + (np.arange(15) + .5) * 670 / 15
        ys = 2300.0 + 95 + (np.arange(7) + .5) * 660 / 7
        cb = np.array([(a, b) for a in xs for b in ys])         # west to east, 21 boxes a station
        for k in range(5):
            grp = cb[21 * k:21 * k + 21]
            c = grp.mean(axis=0)
            tot += list(np.hypot(*(grp - c).T))
            n += 1
    put(f"B5 split block, {n} stations: mean {np.mean(tot):.0f} m, longest {max(tot):.0f} m")


def window() -> None:
    lo = 5700 - (5200 - math.sqrt(600 ** 2 - 400 ** 2))
    put(f"B2 T06 leaves the 600 m circle at a shift of {lo:.0f} m; wadi strip reached at:"
        f" {next(s for s in range(0, 2000) if 'wadi' in ' '.join(ls.broken(3600.0, 2700.0 - s)))} m")
    put(f"B2 wadi y at 3600: {float(ec.wadi_y(3600)):.0f} m")


def main() -> None:
    for f in (spacing, transfer, mixed, freed, quiet, sheet, roads, corridor, land_types, shares, stations_split, window):
        f()
    (EXPECTED / "lessons2.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
