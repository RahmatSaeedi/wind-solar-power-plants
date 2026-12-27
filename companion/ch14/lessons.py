"""Numbers and plot data of the rewritten chapter 14 (December 2026).

    python -m companion.ch14.lessons

Writes companion/ch14/expected/lessons.txt and diagrams/data/ch14r-*.csv.
The site, the setbacks and the layouts are the synthetic ones of sources.py
and lab_d.py (A-259 .. A-266); the first draft's outputs in expected/ stay
as they are (chapter 59 and appendix K include some of them).

Corrected against the first draft:
* noise uses chapter 11's relation with 2 dB/km of air absorption (the first
  draft used 5 dB/km and put layout W2b 3.7 dB lower);
* the gain of the shifted row is counted by direction: it comes from the
  turbines that no longer stand behind another one, not from "staggering";
* the village track and the 20 kV line cross the PV block;
* flicker hours are also counted inside the camp's season;
* three PV feeders in the substation search, as in the plant's design.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch14 import examples_a as ea, examples_b as eb, examples_c as ec
from companion.ch14 import examples_e as ee, examples_g as eg, examples_i as ei
from companion.ch14 import examples_j as ej, lab_d, sources as src
from companion.ch14.common import EXPECTED, csv
from plantp import siting as st, solar, wind as w

G = src.GRID
D, HUB, TIP = eb.D, src.HUB, src.TIP
LT = eb.LT
CELL_HA = G.cell ** 2 / 1e4
CAMP = src.DWELLINGS["herders' camp B (seasonal)"]
FARM_A = src.DWELLINGS["farmhouse A"]
ALPHA = 0.002                       # dB/m, chapter 11 (cautious)
ALPHA_OLD = 0.005                   # dB/m, dry warm air: the other end
SENS = {"W1": 1.53, "W2b": 1.83}    # % of energy per % of speed, each layout (lessons2.sens)
PRICE = 70.0                        # u per MWh, teaching
OUT: list[str] = []


def put(line: str = "") -> None:
    OUT.append(line)


def lay() -> dict[str, np.ndarray]:
    a = list(lab_d.layouts().values())
    return {"W1": a[0], "W2": a[1], "W2b": a[2]}


# ------------------------------------------------------------- wind energy
@lru_cache(maxsize=1)
def _wind():
    t = np.zeros((180, 80))
    for (a, b), n in eb.wind_table().items():
        t[a, b] += n
    v = 0.5 * np.arange(80)
    vg, _, _, ctg = eb.l11.rotor.curve_arrays()
    ct = np.interp(v, vg, ctg)
    t[:, v < 2.5] = 0
    return t, v, 1 - np.sqrt(np.maximum(1 - ct, 0))


def wake_factor(xy, k: float = 0.05) -> np.ndarray:
    """g[direction, turbine]: root sum of squares of (R / r_wake)^2 of every
    turbine upwind; the speed deficit is g times (1 - sqrt(1 - Ct))."""
    xy = np.asarray(xy, float)
    th = np.radians(2.0 * np.arange(180) + 1.0)
    ux, uy = -np.sin(th), -np.cos(th)
    dx = xy[None, :, 0] - xy[:, None, 0]            # [i, j]: from i to j
    dy = xy[None, :, 1] - xy[:, None, 1]
    x = dx[None] * ux[:, None, None] + dy[None] * uy[:, None, None]
    y = np.abs(dx[None] * uy[:, None, None] - dy[None] * ux[:, None, None])
    hit = (x > 0) & (y < D / 2 + k * x)
    g = np.where(hit, (D / (D + 2 * k * np.where(hit, x, 1.0))) ** 2, 0.0)
    return np.sqrt((g ** 2).sum(axis=1))


def farm(xy, speedup=None, by_direction: bool = False):
    """Long-term energy in GWh a year: free, waked (same model as
    examples_b.farm_energy, vectorised)."""
    t, v, c = _wind()
    xy = np.asarray(xy, float)
    s = np.zeros(len(xy)) if speedup is None else np.asarray(speedup, float)
    g = wake_factor(xy)
    vs = v[None, :, None] * (1 - c[None, :, None] * g[:, None, :])
    pw = eb.l11.pack_power(vs * (1 + s))
    pf = eb.l11.pack_power(v[None, :, None] * (1 + s))
    ew = (t[:, :, None] * pw).sum(axis=2) * LT / 1e6
    ef = (t[:, :, None] * pf).sum(axis=2) * LT / 1e6
    if by_direction:
        return ef.sum(axis=1), ew.sum(axis=1)
    return float(ef.sum()), float(ew.sum())


# ------------------------------------------------------------- A: evidence
def dist_all(a: float, b: float) -> dict[str, float]:
    """Distance of one point to every constraint of the setback list."""
    p, q = np.array([a]), np.array([b])
    seg = lambda poly: float(st.distance_to_segments(p, q, poly)[0])  # noqa: E731
    return {"dwelling": min(math.dist((a, b), h) for _, h in src.all_dwellings()),
            "road": min(seg(src.ROAD), seg(src.TRACK)), "20 kV line": seg(src.LINE_20KV),
            "raptor nest": math.dist((a, b), src.NEST),
            "wetland": math.dist((a, b), src.WETLAND),
            "cemetery": math.dist((a, b), src.CEMETERY),
            "spring": math.dist((a, b), src.SPRING), "channel": seg(src.CHANNEL),
            "wadi": seg(src.WADI)}


def broken(a: float, b: float) -> list[str]:
    d = dist_all(a, b)
    out = [f"{k} {d[k]:.0f}<{r:.0f}" for k, r in ea.WT_SETBACK.items() if d[k] < r]
    slope = float(G.interp(st.slope_percent(src.terrain(), G.cell), [a], [b])[0])
    return out + ([f"slope {slope:.1f}"] if slope > ea.WT_SLOPE else [])


def evidence() -> None:
    put("A layers: window 13 x 7 km = 9100 ha; project land 9 x 7 km = 6300 ha")
    x, y = G.mesh()
    site = ea.site_mask()
    # exclusions one after another
    d = ea.distances()
    slope = st.slope_percent(src.terrain(), G.cell)
    for kind, sb, smax in (("wt", ea.WT_SETBACK, ea.WT_SLOPE), ("pv", ea.PV_SETBACK, ea.PV_SLOPE)):
        ok, lost = ea.buildable(kind)
        put(f"A {kind}: buildable {ok.sum() * CELL_HA:.0f} ha; sum of single exclusions"
            f" {sum(lost.values()):.0f} ha; union {(site.sum() - ok.sum()) * CELL_HA:.0f} ha")
        put("   " + "; ".join(f"{k} {v:.0f}" for k, v in sorted(lost.items(), key=lambda t: -t[1])))
    ok, _ = ea.buildable("wt")
    csv("ch14r-buildable.csv", "x,y,c", [(f"{(i + 1) * .05:.2f}", f"{(j + 1) * .05:.2f}", int(ok[j, i]))
                                         for j in range(0, G.ny, 2) for i in range(0, 180, 2)])
    farms = np.zeros(x.shape, bool)
    for nm, poly in src.TENURE.items():
        if nm.startswith("private") or nm == "village lands":
            farms |= st.in_polygon(x, y, poly)
    put(f"A wt also without private farms and village lands: {(ok & ~farms).sum() * CELL_HA:.0f} ha")
    small = ok & ~farms
    from scipy import ndimage
    lab, n = ndimage.label(small)
    sizes = sorted((lab == k).sum() * CELL_HA for k in range(1, n + 1))[::-1]
    put(f"A wt patches: {n}; largest {sizes[:4]}")
    for nm, xy in lay().items():
        bad = {k + 1: broken(*p) for k, p in enumerate(xy) if broken(*p)}
        put(f"A setbacks broken by {nm}: {bad}")
    # terrain
    z = src.terrain()
    put(f"A slope between two cells 4 m apart in height, 50 m: 8 %; crest height"
        f" {float(G.interp(z, [1800], [4000])[0]):.0f}, plain x 3600 {float(G.interp(z, [3600], [4000])[0]):.0f}")
    prof = G.interp(z, np.arange(500, 3500, 25.0), np.full(120, 4000.0))
    csv("ch14r-ridge.csv", "x,z", [(f"{500 + 25 * k}", f"{v:.1f}") for k, v in enumerate(prof)])
    zz4 = z[4::8, 4::8]
    row = int(4000 // 400)
    csv("ch14r-ridge400.csv", "x,z", [(400 * i + 225, f"{zz4[row, i]:.1f}") for i in range(1, 9)])
    for cell in (50, 100, 200, 400):
        k = cell // 50
        zz = z[k // 2::k, k // 2::k]
        ss = st.slope_percent(zz, float(cell))
        xs = (np.arange(zz.shape[1]) * k + k // 2 + .5) * 50 < 9000
        put(f"A cell {cell} m: steepest {ss[:, xs].max():.1f} %, over 10 %: {100 * (ss[:, xs] > 10).mean():.1f} %")
    # exact slope of the smooth ridge flank
    put(f"A ridge: steepest flank of the smooth shape {100 * 70 / 420 * math.sqrt(2 / math.e):.1f} %;"
        f" half width at half height {420 * math.sqrt(math.log(2)):.0f} m")
    # degrees and metres
    lat = math.radians(34.0)
    m_deg = 6371000 * math.pi / 180
    put(f"A one degree: north-south {m_deg / 1e3:.1f} km, east-west at 34 deg {m_deg * math.cos(lat) / 1e3:.1f} km;"
        f" cos {math.cos(lat):.3f}; 0.01 deg cell {m_deg ** 2 * math.cos(lat) * 1e-4 / 1e4:.1f} ha, as a square"
        f" {m_deg ** 2 * 1e-4 / 1e4:.1f} ha")
    g = 6371000.0
    put(f"A 600 m in longitude {600 / (m_deg * math.cos(lat)):.5f} deg, in latitude {600 / m_deg:.5f} deg;"
        f" radius read in one degree scale: {600 * math.cos(lat):.0f} m east-west; check R {g:.0f}")


def speedup() -> None:
    xy = lay()["W1"]
    s = eb.speedups(xy)
    H, Lh = 70.0, 420 * math.sqrt(math.log(2))
    near = 2 * H / Lh
    hub = near * math.exp(-3 * HUB / Lh)
    put(f"A5 ridge H 70, L {Lh:.0f}: 2H/L {100 * near:.0f} % at the ground; at 100 m x exp(-3z/L) ="
        f" {math.exp(-3 * HUB / Lh):.3f} -> {100 * hub:.1f} %; program (800 m window) {100 * s.mean():.1f} %"
        f" ({100 * s.min():.1f} .. {100 * s.max():.1f})")
    f0, e0 = farm(xy)
    for name, val in (("none", 0.0), ("program", s), ("rule at the hub", hub)):
        f, e = farm(xy, np.full(12, val) if np.isscalar(val) else val)
        put(f"A5 W1 with speed-up {name}: free {f:.1f}, waked {e:.1f} GWh ({100 * (e / e0 - 1):+.1f} %)")
    for nm, xy in lay().items():
        sp = eb.speedups(xy)
        f, e = farm(xy, sp)
        put(f"A5 {nm}: speed-up {100 * sp.mean():+.2f} %, free {f:.2f}, waked {e:.2f}, loss {100 * (1 - e / f):.2f} %;"
            f" per turbine {e / 12:.2f}")
    # cross prediction, adding and in quadrature
    z = src.terrain()
    zm = float(G.sample(z, [ei.MAST[0]], [ei.MAST[1]])[0])
    for nm in ("W1", "W2b"):
        xy = lay()[nm]
        dd = np.hypot(xy[:, 0] - ei.MAST[0], xy[:, 1] - ei.MAST[1]) / 1e3
        dz = np.abs(G.sample(z, xy[:, 0], xy[:, 1]) - zm)
        lin = 0.5 + 0.5 * dd + 0.1 * dz
        quad = np.sqrt(0.5 ** 2 + (0.5 * dd) ** 2 + (0.1 * dz) ** 2)
        _, e = farm(xy, eb.speedups(xy))
        put(f"A5 cross {nm}: km {dd.mean():.2f}, dz {dz.mean():.1f}; u added {lin.mean():.2f} %, in quadrature"
            f" {quad.mean():.2f} %; energy u {SENS[nm] * lin.mean():.1f} %; P90 of this part"
            f" {e * (1 - 1.2816 * SENS[nm] * lin.mean() / 100):.1f} GWh")


def water() -> None:
    flow = np.array([4.0, 4.5, 5.5, 6.0, 5.0, 3.5, 2.5, 2.0, 2.0, 2.5, 3.0, 3.5])
    use = 1.5 + np.array([0, 0, 0, 0, 2.5, 2.5, 2.5, 2.5, 2.5, 0, 0, 0])
    put(f"A6 mean flow {flow.mean():.2f}, mean use {use.mean():.2f}, mean spare {np.mean(flow - use):+.2f} L/s;"
        f" months short {[k + 1 for k in range(12) if flow[k] < use[k]]}")
    conc = 12 * 893 * 0.18
    put(f"A6 concrete water 12 x 893 m3 x 0.18 = {conc:.0f} m3; dust 40 m3/day = {40e3 / 86400:.2f} L/s;"
        f" chapter 29 total 87460 m3 = {87460 / 12204:.1f} x the first estimate (12,204)")
    days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    deficit = np.maximum(use - flow, 0) * days * 86.4
    put(f"A6 summer deficit {deficit.sum():.0f} m3; yearly spare {np.sum((flow - use) * days * 86.4):.0f} m3")
    csv("ch14r-water.csv", "m,flow,uses", [(k + 1, flow[k], use[k]) for k in range(12)])


# ------------------------------------------------------------- B: layout
def plain(shift: float, dx: float = 1200.0) -> np.ndarray:
    return np.array([[4800.0 - dx, 2700.0 - shift + 600.0 * k] for k in range(6)]
                    + [[4800.0, 2700.0 + 600.0 * k] for k in range(6)])


def spacing() -> None:
    """The spacing table itself is in lessons2.py (fine directions)."""
    # where can the rows go on this site: share of the six places that keep every rule
    ys = 2700.0 + 600 * np.arange(6)
    for x0 in (2400, 2600, 2700, 2800, 3000, 3600):
        put(f"B1 west row at x {x0}: broken {[broken(x0, yy) for yy in ys - 1200 if broken(x0, yy)]};"
            f" slope {[round(float(G.interp(st.slope_percent(src.terrain(), 50.0), [x0], [yy])[0]), 1) for yy in ys - 1200]}")
    x, y = G.mesh()
    for x0 in (4800, 5000, 5400, 5700):
        fm = [bool(st.in_polygon(np.array([x0]), np.array([yy]), src.TENURE["private farm 1"])[0]) for yy in ys]
        put(f"B1 east row at x {x0}: broken {[(yy, broken(x0, yy)) for yy in ys if broken(x0, yy)]}, on farm 1 {sum(fm)}")


def wider() -> None:
    """W2b with the west row moved west, or the east row east."""
    base = lay()["W2b"]
    for dx in (0, 150, 300, 600, 900):
        xy = base.copy()
        xy[:6, 0] -= dx
        _, e = farm(xy)
        put(f"B1 W2b, west row {dx} m further west: {e:.2f} GWh, camp {noise(xy, CAMP):.1f} dB(A),"
            f" nearest {np.hypot(xy[:, 0] - CAMP[0], xy[:, 1] - CAMP[1]).min():.0f} m, nest"
            f" {np.hypot(xy[:, 0] - src.NEST[0], xy[:, 1] - src.NEST[1]).min():.0f} m")
    put(f"B1 rule for the camp: T06 at least 600 m away needs a shift of"
        f" {5700 - (5200 - math.sqrt(600 ** 2 - 400 ** 2)):.0f} m")


def shifting() -> None:
    f0, e0 = farm(plain(0))
    for sh in range(0, 1801, 50):
        f, e = farm(plain(sh))
        if sh % 300 == 0:
            put(f"B2 shift {sh}: flat {e:.2f} GWh, gain {e - e0:+.2f}, loss {100 * (1 - e / f):.2f} %,"
                f" camp {noise(plain(sh), CAMP):.1f} dB(A), T1 y {2700 - sh}, broken"
                f" {[broken(*p) for p in plain(sh) if broken(*p)]}")
    best = max(range(0, 1476, 5), key=lambda s: farm(plain(s))[1])
    put(f"B2 best shift up to the wadi buffer (1475 m): {best} m, {farm(plain(best))[1]:.2f} GWh")
    for sh in (0, 300, 600, 1200):
        ff, ew = farm(plain(sh), by_direction=True)
        loss = ff - ew
        west = loss[(np.arange(180) * 2 + 1 >= 240) & (np.arange(180) * 2 + 1 < 330)].sum()
        put(f"B2 shift {sh}: loss {loss.sum():.2f} GWh, of it from 240-330 deg {west:.2f};"
            f" from 265-275 {loss[132:138].sum():.2f}")
        csv(f"ch14r-dirloss{sh}.csv", "wd,loss",
            [(2 * a + 1, f"{v / 2 * 10:.3f}") for a, v in enumerate(loss)])
    for deg in (-20, -10, 0, 10, 20):
        xy = _turn(lay()["W2b"], deg)
        f, e = farm(xy)
        put(f"B2 W2b turned {deg:+d}: {e:.2f} GWh, broken {sum(bool(broken(*p)) for p in xy)},"
            f" camp {noise(xy, CAMP):.1f}")
    put(f"B2 at 285 deg the turbine 1200 m behind sits {1200 * math.sin(math.radians(15)):.0f} m aside;"
        f" half width of the wake there {75 + 0.05 * 1200 * math.cos(math.radians(15)):.0f} m;"
        f" the wake is hit within +/- {math.degrees(math.atan2(135, 1200)):.1f} deg of the line")


def _turn(xy, deg):
    c = xy.mean(axis=0)
    a = math.radians(deg)
    return (xy - c) @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]).T + c


def turbulence() -> None:
    for x in (3, 4, 5, 6, 8, 10):
        add = 1 / (1.5 + 0.8 * x / math.sqrt(0.36))
        put(f"B3 {x} D at 15 m/s: added {add:.3f}, together {math.hypot(0.132, add):.3f}")
    lim = math.sqrt(0.184 ** 2 - 0.132 ** 2)
    put(f"B3 allowed added {lim:.3f} -> x/D = {(1 / lim - 1.5) * 0.6 / 0.8:.2f}")
    csv("ch14r-turb.csv", "x,eff", [(f"{x:.2f}", f"{math.hypot(0.132, 1 / (1.5 + 0.8 * x / 0.6)):.4f}")
                                    for x in np.arange(2, 12.01, 0.25)])


def cables() -> None:
    for nm, xy in lay().items():
        pts = np.vstack([np.array(src.SITE_SUB), xy])
        edges, mst = st.minimum_spanning_tree(pts)
        strings, tot = st.radial_strings(xy, src.SITE_SUB, 4)
        put(f"B4 {nm}: tree {mst / 1e3:.2f}, strings {tot / 1e3:.2f} km {strings}")
        if nm == "W2b":
            csv("ch14r-tree.csv", "x,y", [r for a, b in edges for r in
                ((pts[a][0] / 1e3, pts[a][1] / 1e3), (pts[b][0] / 1e3, pts[b][1] / 1e3), ("nan", "nan"))])
            seg = []
            for s_ in strings:
                seg += [(6.5, 3.5)] + [(xy[k][0] / 1e3, xy[k][1] / 1e3) for k in s_] + [("nan", "nan")]
            csv("ch14r-strings.csv", "x,y", seg)
            degree = np.bincount(np.array(edges).ravel(), minlength=13)
            put(f"B4 W2b tree edges at the substation: {degree[0]}")
    put(f"B4 current of four turbines at 33 kV, pf 1: {20e3 / (math.sqrt(3) * 33):.0f} A; three"
        f" {15e3 / (math.sqrt(3) * 33):.0f} A; twelve {60e3 / (math.sqrt(3) * 33):.0f} A")


def pv() -> None:
    glass = 109200 * 2.278 * 1.134 / 1e4
    put(f"B5 glass {glass:.1f} ha, rows {glass / .4:.1f} ha, with roads x1.25 {glass / .4 * 1.25:.1f} ha")
    put(f"B5 block 1400 x 850 = 119 ha; strip 60 x 850 = 5.1 ha; left 670 x 850 = {670 * 850 / 1e4:.2f} ha,"
        f" right {670 * 850 / 1e4:.2f} ha; together {2 * 670 * 850 / 1e4:.1f} ha")
    cb = ej.combiners()
    put(f"B5 combiners of the first draft inside the 60 m strip: {int((np.abs(cb[:, 0] - 7600) < 30).sum())} of 210")
    # stations: middle of the edge, sub-blocks
    b, tl, d0 = math.radians(25), 4.556, 4.556 / 0.40
    a0 = math.atan(math.sin(b) / (1 / 0.40 - math.cos(b)))
    put(f"B6 limiting angle {math.degrees(a0):.2f} deg, flat pitch {d0:.2f} m")
    data = []
    for s in np.arange(-0.10, 0.1001, 0.01):
        d = tl * (math.sin(b) + math.cos(b) * math.tan(a0)) / (math.tan(a0) - s)
        data.append((f"{100 * s:.0f}", f"{d:.2f}"))
        if round(100 * s) in (-8, -5, -3, 0, 3, 5, 8):
            put(f"B6 slope {100 * s:+.0f} % (falls north): pitch {d:.2f} m, GCR {tl / d:.3f}, land {100 * (d / d0 - 1):+.1f} %")
    csv("ch14r-pvslope.csv", "s,d", data)
    put(f"B6 numerator {tl * (math.sin(b) + math.cos(b) * math.tan(a0)):.3f} m, tan a0 {math.tan(a0):.4f}")
    for el in (4.8, 10, 20, 32.56):
        put(f"B7 tip shadow at {el} deg: {175 / math.tan(math.radians(el)):.0f} m")
    xy = lay()["W2b"]
    dmin = min(math.dist(p, (6900.0, min(max(p[1], 2300), 3150))) for p in xy)
    put(f"B7 nearest turbine to the block {dmin:.0f} m: sun below {math.degrees(math.atan(175 / dmin)):.1f} deg")
    # hours the sun is low
    el, az, days, step = ec.sun_year(5.0)
    low = (el < math.degrees(math.atan(175 / dmin)))
    put(f"B7 hours a year with the sun up and below that: {low.sum() * step / 60:.0f} (all directions)")


# ------------------------------------------------------------- C: building and neighbours
def noise(xy, home, alpha: float = ALPHA, lw=106.0) -> float:
    r = np.hypot(np.hypot(xy[:, 0] - home[0], xy[:, 1] - home[1]), HUB)
    lv = np.broadcast_to(lw, r.shape) - 10 * np.log10(2 * math.pi * r ** 2) - alpha * r
    return float(10 * np.log10(np.sum(10 ** (lv / 10))))


def build() -> None:
    for nm, xy in lay().items():
        length, extra, steep, cross, worst = ec.road_network(xy)
        s = G.interp(st.slope_percent(src.terrain(), 50.0) / 100, xy[:, 0], xy[:, 1])
        put(f"C1 {nm}: roads {length / 1e3:.2f} + {extra / 1e3:.2f} km, steepest {100 * worst:.1f} %, wadi {cross};"
            f" pad slopes max {100 * s.max():.1f} %, cut {30 * s.sum() * 45 ** 2 / 8:.0f} m3")
    # climb to the crest
    put("C1 climb 65 m at 10 %: 650 m; 900 m straight at a mean 7.2 %")
    # bend the first road around farm 1
    a, b, c = np.array(src.SITE_ENTRANCE), np.array([4800.0, 2700.0]), np.array([4890.0, 1690.0])
    direct, bent = math.dist(a, b), math.dist(a, c) + math.dist(c, b)
    fp = lab_d.footprint(lay()["W2b"])
    put(f"C1 first road {direct:.0f} m straight through farm 1 ({fp['private farm 1']:.2f} ha),"
        f" {bent:.0f} m around its corner (+{bent - direct:.0f} m)")
    put(f"C1 footprint W2b {fp['total']:.1f} ha, grazing {fp['customary grazing (Apr-Oct)']:.1f} ha;"
        f" sweep area: temporary 12 x 0.30 + 2 + 1 + 1.5 = 8.1 ha")
    put(f"C2 pad on 7 %: {30 * .07 * 45 ** 2 / 8:.0f} m3; on 1 %: {30 * .01 * 45 ** 2 / 8:.0f};"
        f" short side downhill 7 %: {45 * .07 * 30 ** 2 / 8:.0f}; edge height 45 x 0.07 / 2 = {45 * .07 / 2:.2f} m")


def neighbours() -> None:
    homes = {"camp": CAMP, "farm A": FARM_A, "farm C": src.DWELLINGS["farmhouse C"],
             "road D": src.DWELLINGS["roadside house D"], "village": (7600.0, 6250.0)}
    for nm, xy in lay().items():
        for h, p in homes.items():
            r = np.hypot(xy[:, 0] - p[0], xy[:, 1] - p[1])
            put(f"C3 {nm} {h}: nearest {r.min():.0f} m, {noise(xy, p):.1f} dB(A) (5 dB/km: {noise(xy, p, ALPHA_OLD):.1f});"
                f" nearest alone {noise(xy[[int(r.argmin())]], p):.1f}")
    xy = lay()["W2b"]
    vill = max(noise(xy, p) for p in map(tuple, src.village()))
    put(f"C3 W2b loudest village house {vill:.1f} dB(A)")
    for nm in ("W2", "W2b"):
        xy = lay()[nm]
        order = np.argsort(np.hypot(xy[:, 0] - CAMP[0], xy[:, 1] - CAMP[1]))
        for n in range(0, 13):
            lw = np.full(12, 106.0)
            lw[order[:n]] -= 2.0
            put(f"C3 {nm} {n} turbines in night mode: camp {noise(xy, CAMP, lw=lw):.2f}, farm A {noise(xy, FARM_A, lw=lw):.2f}")
    # greedy choice for both homes
    xy = lay()["W2b"]
    lw = np.full(12, 106.0)
    used = []
    while max(noise(xy, CAMP, lw=lw), noise(xy, FARM_A, lw=lw)) > 40.0:
        best = min((k for k in range(12) if k not in used),
                   key=lambda k: _try(xy, lw, k))
        lw[best] -= 2.0
        used.append(best)
    put(f"C3 W2b fewest turbines for both homes at 40: {len(used)} {sorted(k + 1 for k in used)}"
        f" camp {noise(xy, CAMP, lw=lw):.2f} farm A {noise(xy, FARM_A, lw=lw):.2f};"
        f" energy {1.81 * len(used) / 12:.2f} % all year, {1.81 * len(used) / 12 * 7 / 12:.2f} % in Apr-Oct nights"
        f" = {196.88 * 1.81 * len(used) / 12 * 7 / 12 / 100:.2f} GWh")
    rowsx = []
    for yy in np.arange(100.0, 7001, 100):
        for xx in np.arange(1000.0, 9001, 100):
            rowsx.append((f"{xx / 1e3:.1f}", f"{yy / 1e3:.1f}", f"{noise(xy, (xx, yy)):.2f}"))
    csv("ch14r-noisemap.csv", "x,y,l", rowsx)
    # 40 dB(A) contour as a polyline: radial search from the centre
    cen = xy.mean(axis=0)
    line = []
    for a in np.radians(np.arange(0, 361, 5)):
        lo, hi = 500.0, 6000.0
        for _ in range(40):
            m = (lo + hi) / 2
            if noise(xy, (cen[0] + m * math.sin(a), cen[1] + m * math.cos(a))) > 40:
                lo = m
            else:
                hi = m
        line.append((f"{(cen[0] + lo * math.sin(a)) / 1e3:.3f}", f"{(cen[1] + lo * math.cos(a)) / 1e3:.3f}"))
    csv("ch14r-noise40.csv", "x,y", line)
    put(f"C3 40 dB(A) line west of the west row at y 3.0 km: x {_edge(xy):.0f} m, that is {3600 - _edge(xy):.0f} m out;"
        f" one turbine alone {_single():.0f} m")
    area = st.polygon_area([(float(a) * 1e3, float(b) * 1e3) for a, b in line]) / 1e4
    put(f"C3 land inside the 40 dB(A) line {area:.0f} ha")


def _try(xy, lw, k):
    t = lw.copy()
    t[k] -= 2.0
    return max(noise(xy, CAMP, lw=t) - 40, 0) + max(noise(xy, FARM_A, lw=t) - 40, 0)


def _edge(xy):
    lo, hi = 0.0, 3400.0
    for _ in range(40):
        m = (lo + hi) / 2
        if noise(xy, (m, 3000.0)) > 40:
            hi = m
        else:
            lo = m
    return lo


def _single():
    one = np.array([[0.0, 0.0]])
    lo, hi = 100.0, 3000.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if noise(one, (m, 0.0)) > 40 else (lo, m)
    return lo


def flicker() -> None:
    el, az, days, step = ec.sun_year(2.0)
    zc = float(ec.z_at([CAMP])[0])
    season = (days >= 91) & (days <= 304)           # 1 April .. 31 October
    for nm, xy in lay().items():
        m = st.flicker_minutes(CAMP, [tuple(p) for p in xy], HUB, src.RADIUS, el, az, step,
                               z_house=zc, z_turb=ec.z_at(xy), max_dist=1500.0)
        perday = np.bincount(days, weights=m, minlength=366)[1:]
        put(f"C4 {nm} at the camp: {m.sum() / 60:.1f} h a year, in season {m[season].sum() / 60:.1f} h,"
            f" days {int((perday > 0).sum())}, worst day {perday.max():.0f} min;"
            f" day numbers {np.flatnonzero(perday)[[0, -1]] + 1 if perday.any() else '-'}")
        if nm != "W2b":
            csv(f"ch14r-flicker{nm}.csv", "day,min", [(k + 1, f"{v:.0f}") for k, v in enumerate(perday)])
        for k, p in enumerate(xy):
            r = math.dist(p, CAMP)
            if r < 1500:
                one = st.flicker_minutes(CAMP, [tuple(p)], HUB, src.RADIUS, el, az, step, z_house=zc,
                                         z_turb=ec.z_at(np.array([p])), max_dist=1500.0)
                b = math.degrees(math.atan2(p[0] - CAMP[0], p[1] - CAMP[1])) % 360
                put(f"C4   {nm} T{k + 1:02d}: {r:.0f} m, bearing {b:.0f} deg, hub seen"
                    f" {math.degrees(math.atan(100 / r)):.1f} deg up, {one.sum() / 60:.1f} h")
    # lowest sun at 150 deg azimuth over the year; sun path for the figure
    sel = np.abs(az - 150.3) < 1.0
    put(f"C4 sun over bearing 150 deg: from {el[sel].min():.1f} to {el[sel].max():.1f} deg over the year")
    for day, nm in ((355, "winter"), (80, "equinox"), (172, "summer")):
        t = np.arange(0, 24, 1 / 12)
        e2, a2 = solar.sun_position(34.0, np.full(t.shape, day), t)
        k = e2 > 0
        csv(f"ch14r-sun-{nm}.csv", "az,el", [(f"{a:.1f}", f"{e:.1f}") for a, e in zip(a2[k], e2[k])][::2])
    pts = []
    for lab, p in (("W2 T05", (3600.0, 5100.0)), ("W2 T04", (3600.0, 4500.0)), ("W2b T06", (3600.0, 4500.0))):
        r = math.dist(p, CAMP)
        b = math.degrees(math.atan2(p[0] - CAMP[0], p[1] - CAMP[1])) % 360
        pts.append((lab, round(b), round(math.degrees(math.atan(100 / r)), 1), round(math.degrees(math.asin(75 / math.hypot(r, 100))), 1)))
    put(f"C4 rotors in the camp's sky (bearing, hub elevation, radius): {pts}")


def others() -> None:
    for nm, xy in lay().items():
        dn = np.hypot(xy[:, 0] - src.NEST[0], xy[:, 1] - src.NEST[1])
        put(f"C5 {nm}: nest {dn.min():.0f} m, within 1 km {int((dn < 1000).sum())}, within 2 km {int((dn < 2000).sum())};"
            f" west of the ridge sees {ei.visible_count(xy, (500.0, 4000.0), src.terrain())} tips")
    w7 = np.array([p for p in lay()["W1"] if math.dist(p, src.NEST) >= 1000])
    f, e = farm(w7, eb.speedups(w7))
    put(f"C5 W1 without the turbines inside 1 km: {len(w7)} turbines, {e:.1f} GWh")
    put(f"C6 tip angle at 3 km {math.degrees(math.atan(175 / 3000)):.1f} deg; at 10 km {math.degrees(math.atan(175 / 10000)):.1f};"
        f" thumb 2 deg at arm's length -> {175 / math.tan(math.radians(2)) / 1e3:.1f} km")
    xy = lay()["W2b"]
    put(f"C6 ice radius 375 m: nearest home {min(math.dist(p, h) for p in xy for _, h in src.all_dwellings()):.0f} m,"
        f" track {min(abs(p[0] - 7600) for p in xy):.0f} m; camp-spring route nearest turbine"
        f" {st.distance_to_segments(xy[:, 0], xy[:, 1], [CAMP, src.SPRING]).min():.0f} m; camp-pasture"
        f" {st.distance_to_segments(xy[:, 0], xy[:, 1], [CAMP, (4200.0, 2200.0)]).min():.0f} m")


# ------------------------------------------------------------- D: decision
def decide() -> None:
    m = {k: lab_d.metrics(n) for k, n in zip(("W1", "W2", "W2b"), lab_d.layouts())}
    for k, v in m.items():
        put(f"D {k}: {v['energy']:.1f} GWh, strings {v['strings']:.2f}, road {v['road']:.2f}, grade"
            f" {100 * v['grade']:.1f} %, nest {v['nest_n']}, grazing {v['grazing']:.1f} ha, private {v['private']:.1f},"
            f" fp {v['fp']:.1f}, noise {noise(lay()[k], CAMP):.1f}")
    put(f"D W1 - W2b {m['W1']['energy'] - m['W2b']['energy']:.1f} GWh ="
        f" {PRICE * (m['W1']['energy'] - m['W2b']['energy']):.0f} k u a year;"
        f" {100 * (m['W1']['energy'] / m['W2b']['energy'] - 1):.0f} %")
    # anchored scale: 0 = just acceptable, 10 = as good as hoped (written down beforehand)
    anchor = {"energy": (180.0, 240.0), "strings": (20.0, 10.0), "road": (12.0, 8.0), "noise": (45.0, 35.0),
              "flicker": (30.0, 0.0), "grazing": (5.0, 0.0)}
    wt = {"energy": .30, "strings": .10, "road": .10, "noise": .15, "flicker": .15, "grazing": .20}
    fl = {"W1": 36.6, "W2": 111.9, "W2b": 0.0}     # hours a year, flicker()

    def score(k):
        val = {"energy": m[k]["energy"], "strings": m[k]["strings"], "road": m[k]["road"],
               "noise": noise(lay()[k], CAMP), "flicker": fl[k], "grazing": m[k]["grazing"]}
        return {c: min(max(10 * (val[c] - a) / (b - a), 0), 10) for c, (a, b) in anchor.items()}
    sc = {k: score(k) for k in m}
    for k in sc:
        put(f"D matrix {k}: " + ", ".join(f"{c} {v:.1f}" for c, v in sc[k].items())
            + f"; total {sum(wt[c] * v for c, v in sc[k].items()):.2f}")
    # energy weight at which W1 (if cleared) equals W2b, others scaled
    a, b = sc["W1"], sc["W2b"]
    rest = {c: wt[c] / 0.7 for c in wt if c != "energy"}
    r1, r2 = (sum(rest[c] * s[c] for c in rest) for s in (a, b))
    x = (r2 - r1) / ((a["energy"] - r1) - (b["energy"] - r2))
    put(f"D energy weight where W1 and W2b tie: {x:.3f}; others' part {r1:.2f} and {r2:.2f}")


# ------------------------------------------------------------- E: corridor
def corridor() -> None:
    c = ee.cost_raster()
    a, b = G.index(*src.SITE_SUB), G.index(*src.GRID_SUB)
    p, cst = st.least_cost_path(c, a, b, G.cell)
    s = ee.route_stats(p)
    xy = np.array([(G.x0 + (i + .5) * 50, G.y0 + (j + .5) * 50) for j, i in p])
    put(f"E1 least cost {s['km']:.2f} km, ruin {s['ruin']:.0f} m, homes near {s['near']}, cost {cst:.0f};"
        f" crosses the track {int(np.sum(np.diff(np.sign(xy[:, 0] - 7600)) != 0))} time; max y {xy[:, 1].max():.0f}")
    csv("ch14r-route.csv", "x,y", [(f"{q[0] / 1e3:.3f}", f"{q[1] / 1e3:.3f}") for q in xy[::3]] + [(12.7, 3.0)])
    st_ = ee.straight_path()
    put(f"E1 straight: farmland {ee.route_stats(st_)['farm_km']:.2f} km, ruin {ee.route_stats(st_)['ruin']:.0f} m")
    for fw in (1.0, 1.05, 1.1, 1.2, 1.3, 1.5, 2.0, 4.0):
        q, _ = st.least_cost_path(ee.cost_raster(farm_w=fw), a, b, G.cell)
        t = ee.route_stats(q)
        put(f"E1 farmland weight {fw}: {t['km']:.2f} km, {t['farm_km']:.2f} km on farmland")
    tot = st.cost_distance(c, a, 50.0) + st.cost_distance(c, b, 50.0)
    band = tot <= tot[np.isfinite(tot)].min() * 1.05
    x, y = G.mesh()
    farm_ = st.in_polygon(x, y, src.TENURE["corridor farmland"])
    put(f"E2 5 % band {band.sum() * CELL_HA:.0f} ha, of it farmland {100 * (band & farm_).sum() / band.sum():.0f} %;"
        f" nearest to the ruin {st.distance_to(x[band], y[band], [src.RUIN]).min():.0f} m; 5 % of the best = {cst * .05:.0f} m")
    # hand example: 3 rows x 4 columns
    small = np.array([[1, 1, 1, 1], [1, 4, 4, 1], [1, 9, 1, 1]], float)
    q, v = st.least_cost_path(small, (1, 0), (1, 3), 1.0)
    d2 = math.sqrt(2)
    put(f"E1 small raster: path {q}, cost {v:.3f}; straight through {0.5 * 5 + 4 + 0.5 * 5:.1f};"
        f" over the top {d2 + 1 + d2:.3f}")
    # substation
    xyw, pvc = lay()["W2b"], np.array([7600.0, 2725.0])
    for feeders in (2, 3):
        def cost(px, py):
            _, r = st.radial_strings(xyw, (px, py), 4)
            pvk = feeders * math.dist(pvc, (px, py))
            ex = 1.13 * math.dist(src.GRID_SUB, (px, py))
            return (r + pvk + 1.6 * ex) / 1e3, r / 1e3, pvk / 1e3, ex / 1e3
        okp, _ = ea.buildable("pv")
        cand = [(cost(px, py), px, py) for px in np.arange(4000, 9001, 250.) for py in np.arange(1500, 6001, 250.)
                if okp[G.index(px, py)]]
        best = min(cand)
        near = [(round(px), round(py)) for q_, px, py in cand if q_[0] < best[0][0] * 1.05]
        put(f"E3 {feeders} PV feeders: chosen {[round(v, 2) for v in cost(*src.SITE_SUB)]}, best"
            f" {[round(v, 2) for v in best[0]]} at {best[1:]}; {len(near)} places within 5 %")
        outside = min(c_ for c_ in cand if not (6900 <= c_[1] <= 8300 and 2300 <= c_[2] <= 3150))
        put(f"E3   best outside the PV block: {[round(v, 2) for v in outside[0]]} at {outside[1:]}")


def people() -> None:
    fp = lab_d.footprint(lay()["W2b"])
    put(f"F1 grazing {fp['customary grazing (Apr-Oct)']:.2f} ha of 780 = {100 * fp['customary grazing (Apr-Oct)'] / 780:.2f} %;"
        f" farm 1 {fp['private farm 1']:.2f} of 168")
    xy = lay()["W2b"]
    put(f"F2 camp to spring {math.dist(CAMP, src.SPRING) / 1e3:.2f} km; turbines on customary grazing"
        f" {int(st.in_polygon(xy[:, 0], xy[:, 1], src.TENURE['customary grazing (Apr-Oct)']).sum())} (W2:"
        f" {int(st.in_polygon(lay()['W2'][:, 0], lay()['W2'][:, 1], src.TENURE['customary grazing (Apr-Oct)']).sum())})")
    x, y = G.mesh()
    gr = st.in_polygon(x, y, src.TENURE["customary grazing (Apr-Oct)"])
    near = np.zeros(x.shape, bool)
    for p in xy:
        near |= np.hypot(x - p[0], y - p[1]) < 375
    put(f"F2 grazing land within the 375 m ice radius: {100 * (gr & near).sum() / gr.sum():.0f} % ({(gr & near).sum() * CELL_HA:.0f} ha)")
    lvl = np.array([noise(xy, (a, b)) for a, b in zip(x[gr][::7], y[gr][::7])])
    put(f"F2 grazing land above 40 dB(A): {100 * (lvl > 40).mean():.0f} %")
    # co-location
    put("E4 between the rows: 504 ha, outside the ice radius 288, outside grazing too 154 (first draft, unchanged)")


# ------------------------------------------------------------- project sheet GEN-014
ALT_CAMP = (3200.0, 4900.0)
CANDS = {"P1": (3600.0, 900.0), "P2": (4800.0, 2100.0), "P3": (4800.0, 6300.0)}


def project() -> None:
    base = lay()["W2b"].copy()
    _, e0 = farm(base)
    put(f"P camp 300 m south: T06 at {math.dist(ALT_CAMP, base[5]):.0f} m, noise all {noise(base, ALT_CAMP):.1f},"
        f" T06 alone {noise(base[[5]], ALT_CAMP):.1f}; second T05 {math.dist(ALT_CAMP, base[4]):.0f} m")
    rest = np.delete(base, 5, axis=0)
    _, e11 = farm(rest)
    put(f"P without T06: {e11:.1f} GWh ({e11 - e0:+.1f}), camp {noise(rest, ALT_CAMP):.1f}, farm A {noise(rest, FARM_A):.1f}")
    for nm, p in CANDS.items():
        xy = np.vstack([rest, p])
        _, e = farm(xy)
        d = dist_all(*p)
        nn = np.sort(np.hypot(rest[:, 0] - p[0], rest[:, 1] - p[1]))[:2]
        ten = [k for k, poly in src.TENURE.items() if st.in_polygon(np.array([p[0]]), np.array([p[1]]), poly)[0]]
        s = float(G.interp(st.slope_percent(src.terrain(), 50.0), [p[0]], [p[1]])[0])
        put(f"P {nm} {p}: broken {broken(*p)}; " + ", ".join(f"{k} {v:.0f}" for k, v in d.items())
            + f"; next turbines {nn.round()}; land {ten or 'state'}; slope {s:.1f} %; farm {e:.1f} GWh ({e - e0:+.1f});"
            f" alt camp {noise(xy, ALT_CAMP):.1f} ({math.dist(p, ALT_CAMP):.0f} m), farm A {noise(xy, FARM_A):.1f}"
            f" ({math.dist(p, FARM_A):.0f} m), alone at A {noise(np.array([p]), FARM_A):.1f},"
            f" old camp {noise(xy, CAMP):.1f}")
    # sums of the other turbines, given on the sheet
    put(f"P eleven turbines at farm A {noise(rest, FARM_A):.2f}, at the moved camp {noise(rest, ALT_CAMP):.2f}")


def main() -> None:
    evidence(); speedup(); water(); spacing(); wider(); shifting(); turbulence(); cables(); pv()    # noqa: E702
    build(); neighbours(); flicker(); others(); decide(); corridor(); people(); project()  # noqa: E702
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
