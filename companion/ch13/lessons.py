"""Numbers and plot data of the rewritten chapter 13 (December 2026).

    python -m companion.ch13.lessons

Writes companion/ch13/expected/lessons.txt and diagrams/data/ch13r-*.csv.
All data are synthetic (sources.py); so the truth behind each estimate is
known and is printed beside it. The first draft's outputs in expected/ stay
as they are (chapters 14 to 16 quote some of them). Corrected against the
first draft: see outline/plans/ch13-rewrite.md, "Accuracy findings".
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.stats import chi2

from companion.ch11 import rotor, studio
from companion.ch11.lab_d import pack_power as pack_curve
from companion.ch13 import examples_h, integrated, lab_d, lab_e, sources
from companion.ch13.common import EXPECTED, csv
from plantp import datapack, irradiance as ir, stats, windres as wr

OUT: list[str] = []
CV, CP = lab_d.curve()
S_FARM = 1.82          # farm with wakes in site air, chapter 16
SPREAD = 2.6           # % year to year, from the twenty synthetic years


def put(line: str) -> None:
    OUT.append(line)


def power(v):
    """Power curve of the data pack, kW."""
    return np.interp(v, CV, CP)


def hourly(x):
    return np.asarray(x).reshape(-1, 6).mean(axis=1)


def shear(v_low: float, v_high: float, z_low: float, z_high: float) -> float:
    return math.log(v_high / v_low) / math.log(z_high / z_low)


def valid() -> np.ndarray:
    m = sources.mast_year()
    return ~np.isnan(m["logged"]["v100"]) & ~m["iced"]


def farm(v100, factor=1.0) -> float:
    """Farm energy (GWh/yr) of ten-minute speeds with the hub density and
    the wake factor of chapter 11 (layout A)."""
    r = integrated.farm_long_term()
    f = np.repeat((r["rho"] / 1.225) ** (1 / 3), 6)
    return 12 * power(v100 * factor * f).sum() / 6 / 1e6 * r["wake"]


# ---------------------------------------------------------------- puzzle
def puzzle() -> dict:
    m = sources.mast_year()
    lg, t, ok = m["logged"], m["true"], valid()
    v = {z: float(lg[f"v{z}"][ok].mean()) for z in (60, 80, 100)}
    put("P  means " + ", ".join(f"{z} m {v[z]:.3f}" for z in v)
        + f"; 80 m true {t['v80'][ok].mean():.3f}")
    res = {}
    for a, b in ((60, 80), (60, 100), (80, 100)):
        al = shear(v[a], v[b], a, b)
        res[(a, b)] = (al, v[100] * 1.2 ** al, farm(t["v100"], 1.2 ** al))
        put(f"P  pair {a}/{b}: shear {al:.4f}; 120 m {res[(a, b)][1]:.3f} m/s;"
            f" farm {res[(a, b)][2]:.2f} GWh")
    return {"v": v, "pairs": res}


# ---------------------------------------------------------------- A
def sensitivity() -> None:
    t = sources.mast_year()["true"]
    v = t["v100"]
    e0 = power(v).sum()
    put(f"A1 energy for speed x1.01: {100 * (power(1.01 * v).sum() / e0 - 1):+.2f} %;"
        f" x0.95 {100 * (power(.95 * v).sum() / e0 - 1):+.2f} %")
    edges = np.array([0, 3, 6, 10, 15, 40])
    p = power(v)
    d = power(1.01 * v) - p
    for a, b in zip(edges[:-1], edges[1:]):
        s = (v >= a) & (v < b)
        put(f"A1 {a}-{b} m/s: time {100 * s.mean():.1f} %, energy"
            f" {100 * p[s].sum() / p.sum():.1f} %, gain of +1 %"
            f" {100 * (p[s] + d[s]).sum() / p[s].sum() - 100:.2f} %")
    rows = []
    for k in range(0, 25):
        s = (v >= k) & (v < k + 1)
        rows.append((k + .5, f"{100 * s.mean():.3f}", f"{100 * p[s].sum() / p.sum():.3f}"))
    csv("ch13r-share.csv", "v,time,energy", rows)


GROUPS = {"night": lambda h: (h >= 20) | (h < 6), "morning": lambda h: (h >= 6) & (h < 9),
          "day": lambda h: (h >= 9) & (h < 17), "evening": lambda h: (h >= 17) & (h < 20)}


def diurnal() -> None:
    t = sources.mast_year()["true"]
    ti = t["sd100"] / t["v100"]
    for name, f in GROUPS.items():
        s = f(t["hour"])
        a, b = t["v60"][s].mean(), t["v100"][s].mean()
        put(f"A2 {name:8s} v60 {a:.2f} v80 {t['v80'][s].mean():.2f} v100 {b:.2f}"
            f" shear {shear(a, b, 60, 100):.3f}; to 150 m {b * 1.5 ** shear(a, b, 60, 100):.2f};"
            f" TI {ti[s & (t['v100'] > 6) & (t['v100'] < 8)].mean():.3f} (6-8 m/s)")
    a, b = t["v60"].mean(), t["v100"].mean()
    put(f"A2 all v60 {a:.2f} v100 {b:.2f} shear {shear(a, b, 60, 100):.3f}")
    rows = []
    for h in range(24):
        s = t["hour"] == h
        a, b = t["v60"][s].mean(), t["v100"][s].mean()
        rows.append((h + .5, f"{a:.3f}", f"{b:.3f}", f"{shear(a, b, 60, 100):.4f}"))
    csv("ch13r-diurnal.csv", "hour,v60,v100,alpha", rows)


def richardson() -> None:
    """One layer, 10 to 92 m, for both temperature and wind; the wind from
    the power law through the 100 m mean of the period."""
    for name, t1, t2, al, vh in (("night", 6.0, 7.6, .322, 7.57), ("morning", 9.0, 8.3, .220, 7.13),
                                 ("noon", 18.0, 16.6, .122, 6.61), ("evening", 14.0, 13.3, .220, 6.80)):
        v1, v2 = vh * .10 ** al, vh * .92 ** al
        dth = (t2 - t1) + wr.GAMMA_DRY * 82
        ri = wr.G / (273.15 + (t1 + t2) / 2) * dth * 82 / (v2 - v1) ** 2
        put(f"A3 {name:8s} v10 {v1:.2f} v92 {v2:.2f} dtheta {dth:+.2f} K Ri {ri:+.3f}")


def direction() -> None:
    t = sources.mast_year()["true"]
    d = wr.angle_diff(t["wd100"], t["wd60"])
    n, dy = GROUPS["night"](t["hour"]), GROUPS["day"](t["hour"])
    put(f"A4 veer 60-100: night {d[n].mean():+.1f}, day {d[dy].mean():+.1f} deg")
    wd = t["wd100"].reshape(-1, 6)
    vm = np.array([wr.vector_mean_direction(a, b) for a, b in
                   zip(wd, t["v100"].reshape(-1, 6))])
    bad = np.abs(wr.angle_diff(wd.mean(axis=1), vm)) > 10
    put(f"A4 arithmetic mean wrong by > 10 deg in {bad.sum()} of 8760 hours")
    for s in ((350., 10., 30.), (350., 355., 2., 8., 12., 358.)):
        put(f"A4 {s}: arithmetic {np.mean(s):.1f}, vector {wr.vector_mean_direction(list(s)):.1f};"
            f" sum sin {np.sin(np.radians(s)).sum():.3f} cos {np.cos(np.radians(s)).sum():.3f}")


def rews() -> None:
    rows = []
    for al in np.arange(0, .4501, .025):
        x = wr.rotor_equivalent(lambda z: 8 * (np.asarray(z, float) / 100) ** al, 100, 75, 0.0)
        app = 1 + 3 * al * (3 * al - 1) / 8 * .75 ** 2
        rows.append((f"{al:.3f}", f"{100 * ((x / 8) ** 3 - 1):.3f}", f"{100 * (app - 1):.3f}"))
    csv("ch13r-rews.csv", "alpha,exact,approx", rows)
    for al in (.122, 1 / 6, .233, .322, 1 / 3):
        x = wr.rotor_equivalent(lambda z: 8 * (np.asarray(z, float) / 100) ** al, 100, 75, 0.0)
        put(f"A5 shear {al:.3f}: cube ratio {(x / 8) ** 3:.4f};"
            f" expansion {1 + 3 * al * (3 * al - 1) / 8 * .75 ** 2:.4f}")
    x = wr.rotor_equivalent(lambda z: 8 * (np.asarray(z, float) / 100) ** .322, 100, 75, 0.25)
    put(f"A5 night + veer 0.25 deg/m: {(x / 8) ** 3:.4f}")

    def jet(z):
        z = np.asarray(z, float)
        return np.where(z <= 130, 8 * (z / 100) ** .32, 8 * 1.3 ** .32 - .03 * (z - 130))
    put(f"A5 jet, nose at 130 m: {(wr.rotor_equivalent(jet, 100, 75, 0.0) / 8) ** 3:.4f};"
        f" at 175 m {float(jet(175.)):.2f} against {8 * 1.75 ** .32:.2f} m/s")


def turbulence() -> None:
    t = sources.mast_year()["true"]
    v, ti = t["v100"], t["sd100"] / t["v100"]
    rows = []
    for k in range(4, 20):
        s = (v >= k) & (v < k + 1)
        rows.append((k + .5, f"{ti[s].mean():.4f}", f"{v[s].mean() * ti[s].mean():.4f}"))
        if k in (4, 6, 8, 10, 14):
            put(f"A6 {k}-{k + 1} m/s: TI {ti[s].mean():.3f}, sd {t['sd100'][s].mean():.2f} m/s")
    csv("ch13r-ti.csv", "v,ti,sd", rows)
    rng = np.random.default_rng(7)
    x = 10 * (1 + .13 * sources.ar1(600, 15.0, rng))
    x = 10 + (x - x.mean()) * 1.3 / x.std()               # mean 10, sd 1.3 exactly
    g3 = np.convolve(x, np.ones(3) / 3, mode="valid")
    k = int(np.argmax(g3))
    put(f"A6 record: mean {x.mean():.2f} sd {x.std():.2f} max 3 s {g3.max():.2f} at {k + 1} s,"
        f" G {g3.max() / 10:.3f}, g {(g3.max() / 10 - 1) / .13:.2f}")
    csv("ch13r-gust.csv", "s,v", [(i, f"{a:.3f}") for i, a in enumerate(x)][::2])


def density() -> None:
    r = integrated.farm_long_term()
    t = sources.mast_year()["true"]
    rho2, rhoh = t["rho"].mean(), t["rho_hub"].mean()
    e2 = power(t["v100"] * (t["rho"] / 1.225) ** (1 / 3)).sum()
    eh = power(t["v100"] * (t["rho_hub"] / 1.225) ** (1 / 3)).sum()
    m = t["day"] * 12 // 365
    put(f"A7 density 2 m {rho2:.4f}, hub {rhoh:.4f} ({100 * (rhoh / rho2 - 1):+.2f} %);"
        f" energy {100 * (eh / e2 - 1):+.2f} %; Jan {t['rho'][m == 0].mean():.3f}"
        f" Jul {t['rho'][m == 6].mean():.3f}; mean p {t['p'].mean():.1f} hPa, t {t['t'].mean():.1f} C")
    p, tc = 890.0, 15.0
    th = tc - .0065 * 98
    ph = p * math.exp(-9.81 * 98 / (287.05 * (273.15 + (tc + th) / 2)))
    put(f"A7 hand: 890 hPa 15 C -> {ph:.2f} hPa, {th:.2f} C; rho"
        f" {100 * p / 287.05 / 288.15:.4f} -> {100 * ph / 287.05 / (273.15 + th):.4f}")
    del r


# ---------------------------------------------------------------- B
def cup() -> None:
    """Cup as a first-order sensor in distance: dvc/dt = (v / l)(v - vc)."""
    dt, ell = .01, 3.0
    s = np.arange(0, 60, dt)
    v = np.where((s // 4) % 2 == 0, 10.4, 5.6)             # 4 s high, 4 s low
    vc = np.empty_like(v)
    vc[0] = 8.0
    for k in range(1, len(s)):
        vc[k] = vc[k - 1] + dt * v[k - 1] / ell * (v[k - 1] - vc[k - 1])
    w = (s >= 40) & (s < 56)
    ti = v[w].std() / v[w].mean()
    put(f"B1 gust box 10.4/5.6: mean wind {v[w].mean():.3f}, cup {vc[w].mean():.3f}"
        f" ({100 * (vc[w].mean() / v[w].mean() - 1):+.2f} %), TI {ti:.3f},"
        f" upper bound TI^2 {100 * ti ** 2:.1f} %; end of high {vc[w][int(4 / dt) - 1]:.2f},"
        f" end of low {vc[w][int(8 / dt) - 1]:.2f}; tau {ell / 10.4:.2f} and {ell / 5.6:.2f} s")
    q = (s >= 40) & (s <= 56)
    csv("ch13r-cup.csv", "s,v,cup", [(f"{a - 40:.2f}", f"{b:.2f}", f"{c:.3f}")
                                     for a, b, c in zip(s[q][::5], v[q][::5], vc[q][::5])])
    t = sources.mast_year()["true"]
    x = t["v100"]
    tx = np.clip(t["sd100"] / x, 0, 2)
    over = 1 + .15 * tx ** 2
    e = power(x * over).sum() / power(x).sum() - 1
    put(f"B1 mast year, 0.15 TI^2: mean of readings {100 * ((x * over).mean() / x.mean() - 1):+.2f} %,"
        f" energy {100 * e:+.2f} %; tilt 5 deg {100 * (math.cos(math.radians(5)) - 1):+.2f} %")


def transfer() -> None:
    v = sources.mast_year()["true"]["v100"]
    vg = .0495 * (v - .207) / .04897 + .2
    for x in (4., 8., 14.):
        f = (x - .207) / .04897
        put(f"B2 {x:.0f} m/s: f {f:.1f} Hz, logger {.0495 * f + .2:.3f}"
            f" ({100 * ((.0495 * f + .2) / x - 1):+.2f} %)")
    put(f"B2 mean {100 * (vg.mean() / v.mean() - 1):+.2f} %, energy"
        f" {100 * (power(vg).sum() / power(v).sum() - 1):+.2f} %")


def shadow() -> None:
    m = sources.mast_year()
    lg = m["logged"]
    s0 = valid() & ~m["wear"] & (lg["v100"] > 4)
    r = lg["v80"] / lg["v100"]
    rows = []
    for a in range(0, 360, 10):
        s = s0 & (lg["wd100"] >= a) & (lg["wd100"] < a + 10)
        if s.sum() >= 30:
            rows.append((a + 5, f"{r[s].mean():.4f}", int(s.sum())))
    csv("ch13r-sector.csv", "dir,ratio,n", rows)
    sh = m["shadow"]
    put(f"B3 Jan-Jun 80/100: in 300-340 {r[s0 & sh].mean():.4f}, outside {r[s0 & ~sh].mean():.4f};"
        f" quotient {r[s0 & sh].mean() / r[s0 & ~sh].mean():.4f}; share of time"
        f" {100 * sh[valid()].mean():.1f} %")


def lidar() -> None:
    m, li = sources.mast_year(), sources.lidar()
    v = m["true"]["v100"]
    b = 28.0
    s, c = math.sin(math.radians(b)), math.cos(math.radians(b))
    put(f"B4 half angle 28: sin {s:.4f} cos {c:.4f}; circle at 100 m {200 * math.tan(math.radians(b)):.0f} m")
    put(f"B4 u 7.5 w 0.2: west beam {-7.5 * s + .2 * c:.3f}, east {7.5 * s + .2 * c:.3f}")
    for dw in (.1, .2, .3):
        put(f"B4 up- and downflow difference {dw}: error {100 * (-dw * c / (2 * s)) / 7.5:+.2f} %")
    ok = valid() & ~li["lost"] & (m["logged"]["v100"] > 4)
    x, y = m["logged"]["v100"][ok], li[100][ok]
    put(f"B4 lidar on cup: slope {np.dot(x, y) / np.dot(x, x):.4f}, r2 {stats.pearson(x, y) ** 2:.4f},"
        f" records {ok.sum()}, recovery {100 * (1 - li['lost'].mean()):.1f} %")
    al = shear(m["true"]["v60"].mean(), v.mean(), 60, 100)
    k = ~li["lost"]
    put(f"B4 150 m: lidar {li[150][k].mean():.3f}, one shear {(v[k] * 1.5 ** al).mean():.3f};"
        f" without its bias {li[150][k].mean() / 1.005:.3f}")


# ---------------------------------------------------------------- C
def recovery() -> None:
    m = sources.mast_year()
    lg, t = m["logged"], m["true"]
    miss = np.isnan(lg["v100"])
    cold = wr.icing_flags(lg["v100"], lg["sd100"], lg["t"]) & ~miss
    still = (lg["sd100"] < .05) & ~miss
    put(f"C2 outage {miss.sum()} records, mean wind then {t['v100'][miss].mean():.2f} m/s;"
        f" valid mean {lg['v100'][valid()].mean():.3f} against {t['v100'].mean():.3f}")
    put(f"C2 icing planted {m['iced'].sum()}; cold and still {cold.sum()}, still alone {still.sum()}"
        f" (false {np.sum(still & ~m['iced'])}); recovery 100 m {100 * wr.recovery(~miss & ~cold):.1f}"
        f" with the cold rule, {100 * wr.recovery(~miss & ~still):.1f} % with still alone")
    s80 = ~miss & ~m["shadow"] & ~m["wear"]
    put(f"C2 recovery 60 m {100 * wr.recovery(~miss):.1f}, 80 m {100 * wr.recovery(s80):.1f} %")
    month = t["day"] * 12 // 365
    csv("ch13r-recovery.csv", "month,r100,r80", [
        (k + 1, f"{100 * (~miss & ~still)[month == k].mean():.1f}", f"{100 * s80[month == k].mean():.1f}")
        for k in range(12)])
    first = np.flatnonzero(m["iced"])[0]
    rows = []
    for k in range(first - 18, first + 66):
        rows.append((f"{(k - first) / 6:.2f}", f"{lg['v100'][k]:.2f}", f"{lg['v60'][k]:.2f}",
                     f"{lg['sd100'][k]:.3f}", f"{lg['t'][k]:.1f}"))
    csv("ch13r-ice.csv", "h,v100,v60,sd,t", rows)
    rng = np.random.default_rng(145)                      # as f_conditional
    al = np.log(t["v100"] / t["v60"]) / math.log(100 / 60)
    v150 = t["v100"] * 1.5 ** al
    night = GROUPS["night"](t["hour"])
    kept = rng.random(len(v150)) > np.where(night, .25, .03)
    by_h = np.mean([v150[kept & (t["hour"] == h)].mean() for h in range(24)])
    put(f"C2 lidar 150 m: true {v150.mean():.3f}, night {v150[night].mean():.3f}, rest"
        f" {v150[~night].mean():.3f}; kept {100 * kept.mean():.1f} %, mean {v150[kept].mean():.3f}"
        f" ({100 * (v150[kept].mean() / v150.mean() - 1):+.2f} %), hour by hour {by_h:.3f}")


def redundancy() -> None:
    m = sources.mast_year()
    lg = m["logged"]
    ok = valid() & ~m["shadow"] & (lg["v100"] > 4)
    r = np.where(ok, lg["v80"] / lg["v100"], np.nan)
    week = np.arange(len(r)) // 1008
    wk = np.array([np.nanmean(r[week == k]) for k in range(52)])
    mu, sd = wk[:20].mean(), wk[:20].std(ddof=1)
    al = [k + 1 for k in range(1, 52) if wk[k] < mu - 2 * sd and wk[k - 1] < mu - 2 * sd]
    put(f"C3 weekly 80/100: mean {mu:.4f} sd {sd:.4f}, limit {mu - 2 * sd:.4f}; two low weeks"
        f" first complete in week {al[0]}; wear starts in week {int(np.flatnonzero(m['wear'])[0] // 1008) + 1};"
        f" last eight weeks {wk[-8:].mean():.4f}")
    mean80 = np.array([np.nanmean(lg["v80"][week == k]) for k in range(52)])
    csv("ch13r-weekly.csv", "week,ratio,v80", [(k + 1, f"{wk[k]:.4f}", f"{mean80[k]:.3f}")
                                              for k in range(52)])
    put(f"C3 mean 80 m by week: {mean80.min():.1f} .. {mean80.max():.1f} m/s, sd {mean80.std():.2f}")


def clock() -> None:
    m, li = sources.mast_year(), sources.lidar()
    v = m["true"]["v100"].copy()
    d0 = 200 * 144
    v[d0 + 3:] = v[d0:-3].copy()                          # stamps 30 min late
    sl = slice(d0 + 1440, d0 + 1440 + 4032)
    rows = []
    for lag in range(-3, 10):
        a = v[sl][max(lag, 0):4032 + min(lag, 0)]
        b = li[100][sl][max(-lag, 0):4032 - max(lag, 0)]
        k = ~np.isnan(b)
        rows.append((10 * lag, f"{stats.pearson(a[k], b[k]):.4f}"))
    csv("ch13r-clock.csv", "lag,r", rows)
    put("C3 clock: " + ", ".join(f"{a} min {b}" for a, b in rows if a in (0, 20, 30, 40)))


def stuck() -> None:
    m = sources.mast_year()["true"]
    wd = m["wd100"].copy()
    s0 = 40 * 144
    d0 = wr.angle_diff(wd, m["wd60"])[:s0].std()
    wd[s0:s0 + 432] = 287.0
    d1 = wr.angle_diff(wd, m["wd60"])[s0:s0 + 432].std()
    f = wr.stuck_runs(np.round(wd, 1), 6)
    put(f"C3 stuck vane: sd of the difference {d0:.1f} -> {d1:.1f} deg; flagged {f.sum()} of 432")


def vane() -> None:
    t = sources.mast_year()["true"]
    d = wr.angle_diff(t["wd100"], t["wd60"])
    noon, night = (t["hour"] >= 10) & (t["hour"] < 16), (t["hour"] >= 22) | (t["hour"] < 4)
    put(f"C4 veer noon {d[noon].mean():+.1f} night {d[night].mean():+.1f}; with +20:"
        f" {d[noon].mean() + 20:+.1f} {d[night].mean() + 20:+.1f}")
    csv("ch13r-vane.csv", "hour,ok,bad", [(h + .5, f"{d[t['hour'] == h].mean():.2f}",
                                          f"{d[t['hour'] == h].mean() + 20:.2f}") for h in range(24)])


# ---------------------------------------------------------------- D
def height() -> None:
    for z in (110, 120, 130, 150, 175):
        put(f"D1 100 -> {z}: ln {math.log(z / 100):.3f}; u(alpha) 0.03 -> speed"
            f" {3 * math.log(z / 100):.2f} %, energy {4.8 * math.log(z / 100):.2f} %")
    put(f"D1 60 -> 150: ln {math.log(2.5):.3f} -> {3 * math.log(2.5):.2f} %, energy {4.8 * math.log(2.5):.2f} %")
    put(f"D1 lidar 0.8 % pays above {100 * math.exp(.8 / 3):.0f} m")
    put(f"D1 1 % between two cups: 80/100 {.01 / math.log(1.25):.3f}, 60/100 {.01 / math.log(100 / 60):.3f},"
        f" 40/100 {.01 / math.log(2.5):.3f}")
    csv("ch13r-lever.csv", "z,u03,u05", [(z, f"{3 * abs(math.log(z / 100)):.3f}",
                                         f"{5 * abs(math.log(z / 100)):.3f}") for z in range(100, 181, 5)])
    t = sources.mast_year()["true"]
    a = np.log(t["v100"] / t["v60"]) / math.log(100 / 60)
    al = shear(t["v60"].mean(), t["v100"].mean(), 60, 100)
    for z in (120, 150):
        e1, e2 = power(t["v100"] * (z / 100) ** al).sum(), power(t["v100"] * (z / 100) ** a).sum()
        put(f"D1 {z} m: one shear {e1 / 6e3:,.0f} MWh, row by row {e2 / 6e3:,.0f} ({100 * (e2 / e1 - 1):+.2f} %)")
    m, lg = sources.mast_year(), sources.mast_year()["logged"]
    ok = valid() & (lg["v60"] > 3)
    ah = lab_e.shear_by_hour()
    clean, test = ok & ~m["shadow"] & ~m["wear"], ok & (m["shadow"] | m["wear"])
    b, c = np.polyfit(lg["v100"][clean], lg["v80"][clean], 1)
    for n, f in (("shear by hour", lg["v100"] * .8 ** ah[t["hour"]]), ("line on clean rows", b * lg["v100"] + c)):
        err = f[test] - t["v80"][test]
        put(f"D1 fill 80 m, {n}: bias {100 * err.mean() / t['v80'][test].mean():+.2f} %,"
            f" rms {np.sqrt((err ** 2).mean()):.3f} m/s, {test.sum()} rows")


def rose() -> None:
    t = sources.mast_year()["true"]
    e, wd = power(t["v100"]), t["wd100"] % 360
    rows = []
    for k in range(12):
        s = (wd >= 30 * k) & (wd < 30 * k + 30)
        rows.append((30 * k + 15, f"{100 * s.mean():.2f}", f"{100 * e[s].sum() / e.sum():.2f}",
                     f"{t['v100'][s].mean():.2f}"))
    csv("ch13r-rose.csv", "dir,time,energy,mean", rows)
    s = (wd >= 240) & (wd < 330)
    put(f"D2 240-330: time {100 * s.mean():.1f} %, energy {100 * e[s].sum() / e.sum():.1f} %,"
        f" mean {t['v100'][s].mean():.2f}; 90-120: time {rows[3][1]}, energy {rows[3][2]}, mean {rows[3][3]};"
        f" 300-330 time {rows[10][1]}, energy {rows[10][2]}, mean {rows[10][3]}")
    v = t["v100"]
    e_ts = e.sum() / 6e3
    g = np.linspace(0, 35, 3501)
    for n, f in (("moments", stats.weibull_fit_moments), ("likelihood", stats.weibull_fit_mle)):
        k, c = f(v)
        ew = np.trapezoid(np.asarray(stats.weibull_pdf(g, k, c)) * power(g), g) * 8.76
        put(f"D2 Weibull {n}: k {k:.2f} c {c:.2f}, energy {ew:,.0f} against {e_ts:,.0f} MWh"
            f" ({100 * (ew / e_ts - 1):+.2f} %)")


def hourly_pair():
    """Concurrent hours: reference x, site y, direction, and which hours."""
    m, ref = sources.mast_year(), sources.reference()
    v = np.where(valid(), m["logged"]["v100"], np.nan).reshape(-1, 6)
    good = np.sum(~np.isnan(v), axis=1) == 6
    return ref["hourly_2023"][good], v[good].mean(axis=1), ref["wd_2023"][good], good


def months() -> None:
    long_ = sources.reference()["long"]
    mon = datapack.load_hourly().index.month.to_numpy() - 1
    mm = np.array([[long_[y][mon == k].mean() for k in range(12)] for y in range(20)])
    w = np.array([np.sum(mon == k) for k in range(12)], float)
    put("D3 month means / year: " + " ".join(f"{a:.2f}" for a in mm.mean(axis=0) / long_.mean()))
    flat, wf = mm.ravel(), np.tile(w, 20)
    rows = []
    for n in (1, 2, 3, 4, 6, 9, 12, 18, 24, 36):
        x = np.array([np.average(flat[i:i + n], weights=wf[i:i + n]) / long_.mean() - 1
                      for i in range(240 - n + 1)]) * 100
        rows.append((n, f"{x.min():.2f}", f"{x.max():.2f}", f"{np.sqrt((x ** 2).mean()):.2f}"))
        put(f"D3 {n:2d} months alone: {x.min():+.1f} .. {x.max():+.1f} %, rms {rows[-1][3]} %")
    # the figure and table use 300 climates: see lessons_more.py


def true_long() -> tuple[np.ndarray, np.ndarray]:
    """The site's own 20 years (known because the data are synthetic): the
    same reshuffling of days as in sources.reference(), and its directions."""
    rng = np.random.default_rng(143)
    sources.ar1(8760, 4.0, rng)
    rng.standard_normal(sources.YEARS)
    ref, t = sources.reference(), sources.mast_year()["true"]
    v23, a = hourly(t["v100"]), ref["anom"]
    mon = datapack.load_hourly().index.month.to_numpy() - 1
    dd, hh = np.arange(8760) // 24, np.arange(8760) % 24
    vs, ds = [], []
    for y in range(sources.YEARS):
        order = np.arange(365)
        if y < sources.YEARS - 1:
            for k in range(12):
                md = np.unique(dd[mon == k])
                order[md] = rng.permutation(md)
        idx = order[dd] * 24 + hh
        assert np.allclose(ref["long"][y], ref["hourly_2023"][idx] * (1 + a[y]) / (1 + a[-1]))
        vs.append(v23[idx] * (1 + a[y]) / (1 + a[-1]))
        ds.append(ref["wd_2023"][idx])
    return np.concatenate(vs), np.concatenate(ds)


def mcp() -> None:
    ref = sources.reference()
    x, y, wd, _ = hourly_pair()
    lx = ref["long"].ravel()
    vt, wdl = true_long()
    r = stats.pearson(x, y)
    put(f"D3 n {len(x)}, r {r:.4f}; x mean {x.mean():.3f} sd {x.std():.3f}; y mean {y.mean():.3f}"
        f" sd {y.std():.3f}; long reference mean {lx.mean():.3f}, sd {lx.std():.3f}")
    lin, a1, b1 = wr.mcp_linear(x, y, lx)
    vr, a2, b2 = wr.mcp_variance_ratio(x, y, lx)
    put(f"D3 least squares y = {a1:.3f} + {b1:.4f} x; variance ratio {a2:.3f} + {b2:.4f} x")
    e0 = power(vt).sum() / 20e3
    put(f"D4 truth: mean {vt.mean():.3f} sd {vt.std():.3f}, {e0:,.0f} MWh a turbine")
    for n, p in (("least squares", lin), ("variance ratio", vr),
                 ("matrix", wr.mcp_matrix(x, y, wd, lx, wdl))):
        p = np.clip(p, 0, None)
        e = power(p).sum() / 20e3
        put(f"D4 {n:15s} mean {p.mean():.3f} sd {p.std():.3f} energy {e:,.0f} ({100 * (e / e0 - 1):+.1f} %);"
            f" hours 9-12: {100 * ((p >= 9) & (p < 12)).mean():.1f} %, above 12: {100 * (p >= 12).mean():.1f} %")
    put(f"D4 truth hours 9-12: {100 * ((vt >= 9) & (vt < 12)).mean():.1f} %, above 12:"
        f" {100 * (vt >= 12).mean():.1f} %")
    pick = np.random.default_rng(3).choice(len(x), 700, replace=False)
    csv("ch13r-mcp.csv", "ref,site", [(f"{x[k]:.2f}", f"{y[k]:.2f}") for k in pick])
    mon = datapack.load_hourly().index.month.to_numpy() - 1
    xa, ya = ref["hourly_2023"], hourly(sources.mast_year()["true"]["v100"])
    for n in (3, 6, 12):
        q = []
        for s in range(12):
            sel = np.isin(mon, [(s + i) % 12 for i in range(n)])
            q.append(100 * (wr.mcp_variance_ratio(xa[sel], ya[sel], lx)[0].mean() / vt.mean() - 1))
        put(f"D4 overlap {n:2d} months: long-term mean off by {min(q):+.1f} .. {max(q):+.1f} %")


def refstep() -> None:
    ref = sources.reference()
    rng = np.random.default_rng(146)
    ann = ref["long"].mean(axis=1)
    stepped = ann * np.where(ref["years"] >= 2014, 1.03, 1.0)
    neigh = ann * (1 + .01 * rng.standard_normal(20))
    q = stepped / neigh
    a, b = q[:10], q[10:]
    put(f"D4 step: ratio {a.mean():.3f} -> {b.mean():.3f}; factor clean {ann.mean() / ann[-1]:.4f},"
        f" with the step {stepped.mean() / stepped[-1]:.4f}; own series 2004-13 {stepped[:10].mean():.2f},"
        f" 2014-23 {stepped[10:].mean():.2f}; sd of years {100 * ann.std(ddof=1) / ann.mean():.2f} %")
    csv("ch13r-step.csv", "year,own,ratio", [(int(y), f"{s:.3f}", f"{c:.4f}")
                                            for y, s, c in zip(ref["years"], stepped, q)])


def chain() -> None:
    r = integrated.farm_long_term()
    h = datapack.load_hourly()
    t = sources.mast_year()["true"]
    f2, fh = (hourly(t["rho"]) / 1.225) ** (1 / 3), (r["rho"] / 1.225) ** (1 / 3)
    vp, vm = h["ws_100m_ms"].to_numpy(float), hourly(t["v100"])
    e = [12 * power(a).sum() / 1e6 * r["wake"] for a in (vp * f2, vp * fh, vm * fh)]
    vt, _ = true_long()
    et = 12 * power(vt * np.tile(fh, 20)).sum() / 20e6 * r["wake"]
    put(f"D5 chapter 11 {e[0]:.2f}; hub density {e[1]:.2f}; ten-minute means {e[2]:.2f};"
        f" long term {r['farm']:.2f} GWh; truth {et:.2f} ({100 * (r['farm'] / et - 1):+.2f} %)")
    put(f"D5 steps: {100 * (e[1] / e[0] - 1):+.2f}, {100 * (e[2] / e[1] - 1):+.2f},"
        f" {100 * (r['farm'] / e[2] - 1):+.2f} %; wake factor {r['wake']:.4f};"
        f" long-term mean {r['long'].mean():.3f}; pack mean {vp.mean():.3f}, mast {vm.mean():.3f}")
    k = ~np.isnan(sources.mast_year()["logged"]["v100"])
    x = np.where(k, sources.mast_year()["logged"]["v100"], np.nan).reshape(-1, 6)
    g = np.sum(~np.isnan(x), axis=1) == 6
    ref = sources.reference()
    lo = wr.mcp_variance_ratio(ref["hourly_2023"][g], x[g].mean(axis=1), ref["long"].ravel())[0]
    ei = 12 * power(np.clip(lo, 0, None) * np.tile(fh, 20)).sum() / 20e6 * r["wake"]
    put(f"D5 with the iced rows left in: {ei:.2f} GWh ({100 * (ei / r['farm'] - 1):+.2f} %)")


def sens(z: float) -> float:
    """Energy sensitivity of the farm with a hub at z metres.

    At 100 m it is 1.82: site air and the wakes of the chapter 14 layout
    (proof in chapter 16).  Its fall with height is taken from the farm model
    of chapter 11 (layout A), with the shear of every hour and the hub density.
    """
    return round(S_FARM * ratio_at(z)[3] / ratio_at(100)[3], 2)


@lru_cache(maxsize=8)
def ratio_at(z: float) -> tuple:
    """Energy per speed in 2023: one turbine in standard and in site air, the
    farm of layout A in both."""
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy(float)
    _, wd, xy = studio.wind_year()
    v = v * (z / 100) ** lab_e.shear_by_hour()[np.arange(8760) % 24]
    rho = integrated.farm_long_term()["rho"] * math.exp(-9.81 * (z - 100) / (287.05 * 283))
    vg, _, _, ct = rotor.curve_arrays()

    def energy(q, wakes):
        if wakes:
            q = studio.waked(xy, q, wd, np.interp(q, vg, ct), 150.0)
        return pack_curve(q).sum()
    out = []
    for wakes in (False, True):
        for q in (v, v * (rho / 1.225) ** (1 / 3)):
            out.append(100 * (energy(1.01 * q, wakes) / energy(q, wakes) - 1))
    return tuple(out)


def u_energy(z: float, *parts: float) -> float:
    """Energy uncertainty (fraction, rounded to 0.1 %) from speed parts in %."""
    return round(sens(z) * math.hypot(*parts), 1) / 100


BASE = (1.0, 1.0, 2.0, SPREAD / math.sqrt(20))          # cup, mount, MCP, period


def budget() -> None:
    p50 = integrated.farm_long_term()["farm"]
    for z in (100, 120, 150):
        one, site, farm_std, farm_site = ratio_at(z)
        put(f"D6 S at {z} m: one turbine {one:.2f}, in site air {site:.2f}; layout A {farm_std:.2f},"
            f" in site air {farm_site:.2f}; used for the farm {sens(z):.2f}")
    ann = sources.reference()["long"].mean(axis=1)
    sd = 100 * ann.std(ddof=1) / ann.mean()
    lo, hi = (sd * math.sqrt(19 / chi2.ppf(q, 19)) for q in (.975, .025))
    put(f"D6 spread of the twenty years {sd:.2f} %, 95 % interval {lo:.1f} .. {hi:.1f} %")
    for name, spread in (("base", SPREAD), ("cautious", 3.5)):
        parts = (*BASE[:3], spread / math.sqrt(20))
        ue, iav = u_energy(100, *parts), round(sens(100) * spread, 1) / 100
        put(f"D6 {name} {spread} %: period {parts[3]:.2f}; u(v) {math.hypot(*parts):.2f} %;"
            f" u(E) {100 * ue:.1f} %; one year alone {100 * iav:.1f} %;"
            f" P90 long term {ir.p_value(p50, ue):.1f} GWh")
        for n in (1, 5, 10, 20):
            u = math.sqrt(ue ** 2 + iav ** 2 / n)
            put(f"D6 {name} P90 {n:2d} yr: u {100 * u:.1f} %, {ir.p_value(p50, u):.1f} GWh")
    put(f"D6 squares {sum(q * q for q in BASE):.2f}, share of the relation {400 / sum(q * q for q in BASE):.0f} %;"
        f" the other three halved: {math.hypot(2, .5, .5, BASE[3] / 2):.2f} %; plain sum {sum(BASE):.1f} %;"
        f" relation 1.0: {math.hypot(1, 1, 1, BASE[3]):.2f} %")
    part = 2 / math.log(1.25) * math.log(1.2)
    put(f"D6 120 m hub: healthy pair {100 * u_energy(120, *BASE, 3 * math.log(1.2)):.1f} %,"
        f" suspect pair {100 * u_energy(120, *BASE, part):.1f} %")


def storms() -> None:
    peaks, ann = examples_h.storms()
    mu, be = stats.gumbel_fit_moments(ann)
    allp = np.sort(np.concatenate(peaks))
    n = len(allp)
    put(f"D7 storms {n} in 20 years above 25.3; mean excess {allp.mean() - 25.3:.3f}; POT v50"
        f" {examples_h.pot_level(peaks, 20, 25.3, 50):.2f}; hand {25.3 + (allp.mean() - 25.3) * math.log(n / 20 * 50):.2f}")
    put(f"D7 Gumbel mu {mu:.2f} beta {be:.2f} v50 {stats.return_level(mu, be, 50):.2f}; truth"
        f" {25.3 + math.log(4) - math.log(-math.log(.98)):.2f}")
    single = [p.max() if len(p) else None for p in peaks]
    second = sum(1 for p in peaks for v in np.sort(p)[:-1] if v > np.median(ann))
    put(f"D7 storms that are not their year's largest but beat the median annual maximum"
        f" ({np.median(ann):.1f}): {second}")
    rows = []
    for y, p in enumerate(peaks):
        for v in p:
            rows.append((y + 1, f"{v:.2f}", int(v == single[y])))
    csv("ch13r-storms.csv", "year,v,top", rows)
    csv("ch13r-stormtop.csv", "year,v", [(a, b) for a, b, c in rows if c])
    csv("ch13r-stormrest.csv", "year,v", [(a, b) for a, b, c in rows if not c])
    lx = sources.reference()["long"].max(axis=1)
    put(f"D7 yearly maxima of the reference: {lx.min():.1f} .. {lx.max():.1f}; divided by the year's"
        f" factor, spread {np.ptp(lx / (1 + sources.reference()['anom'])):.3f} m/s")


def rep_ti() -> None:
    t = sources.mast_year()["true"]
    ti = t["sd100"] / t["v100"]
    rows = []
    for b in range(5, 20, 2):
        s = np.abs(t["v100"] - b) <= .5
        rep = ti[s].mean() + 1.28 * ti[s].std()
        des = .09 + 1.5 / (b + 1)
        rows.append((b, f"{ti[s].mean():.4f}", f"{rep:.4f}", f"{des:.4f}"))
        put(f"D8 {b} m/s: n {s.sum()}, mean {ti[s].mean():.3f} sd {ti[s].std():.3f} rep {rep:.3f} design {des:.3f}")
    csv("ch13r-repti.csv", "v,mean,rep,design", rows)


# ---------------------------------------------------------------- E
def diagnosis() -> None:
    m = sources.mast_year()
    lg, t, ok = m["logged"], m["true"], valid()
    v100 = lg["v100"][ok].mean()
    only_sh = np.where(m["shadow"], .93 * t["v80"], t["v80"])
    only_we = np.where(m["shadow"], lg["v80"] / .93, lg["v80"])
    for n, v in (("true", t["v80"]), ("shadow only", only_sh), ("wear only", only_we), ("both", lg["v80"])):
        a = v[ok].mean()
        put(f"E1 80 m {n:12s} {a:.3f} m/s ({100 * (a / t['v80'][ok].mean() - 1):+.2f} %); 80/100 shear"
            f" {shear(a, v100, 80, 100):.3f}")
    c = ok & ~m["shadow"] & ~m["wear"]
    a, b, d = (lg[k][c].mean() for k in ("v60", "v80", "v100"))
    put(f"E1 clean rows ({100 * c.mean():.1f} %): {a:.3f} {b:.3f} {d:.3f}; pairs {shear(a, b, 60, 80):.3f}"
        f" {shear(a, d, 60, 100):.3f} {shear(b, d, 80, 100):.3f}")
    r80, r60 = lg["v80"] / lg["v100"], lg["v60"] / lg["v100"]
    month = t["day"] * 12 // 365
    k = ok & (lg["v100"] > 4)
    csv("ch13r-monthly.csv", "month,r80all,r80out,r60", [
        (q + 1, f"{r80[k & (month == q)].mean():.4f}", f"{r80[k & (month == q) & ~m['shadow']].mean():.4f}",
         f"{r60[k & (month == q)].mean():.4f}") for q in range(12)])
    w = k & m["wear"] & ~m["shadow"] & (month >= 9)
    lo, hi = w & (lg["v100"] < 5.5), w & (lg["v100"] > 8)
    s0 = k & ~m["wear"] & ~m["shadow"]
    put(f"E1 Oct-Dec outside the shadow: ratio below 5.5 m/s {r80[lo].mean():.3f}, above 8 {r80[hi].mean():.3f};"
        f" Jan-Jun {r80[s0 & (lg['v100'] < 5.5)].mean():.3f}, {r80[s0 & (lg['v100'] > 8)].mean():.3f}")
    put(f"E1 60/100 by month: {min(r60[k & (month == q)].mean() for q in range(12)):.3f} .."
        f" {max(r60[k & (month == q)].mean() for q in range(12)):.3f}")


def hubs() -> None:
    r = integrated.farm_long_term()
    al = lab_e.shear_by_hour()
    chk = lab_e.lidar_check(al)
    hour = np.tile(np.arange(8760) % 24, 20)
    rho = np.tile(r["rho"], 20)
    rows, base = [], None
    for z in (100, 110, 120, 130, 140, 150):
        c = 1 + (chk[150] - 1) * max(0, z - 100) / 50 if z not in (120, 150) else chk[z]
        v = np.clip(r["long"], 0, None) * (z / 100) ** al[hour] * c
        e = 12 * power(v * (rho * math.exp(-9.81 * (z - 100) / (287.05 * 283)) / 1.225) ** (1 / 3)).sum()
        e = e / 20e6 * r["wake"]
        um = u_energy(z, *BASE, 3 * math.log(z / 100))
        ul = u_energy(z, *BASE, .8 if z > 100 else 0)
        # up to 120 m the mast carries the number, above it the checked lidar
        p = ir.p_value(e, um if z <= 120 else ul)
        base = base or (e, p)
        rows.append((z, f"{e:.2f}", f"{p:.2f}"))
        put(f"E2 {z} m: mean {v.mean():.3f}, P50 {e:.2f}, S {sens(z):.2f}, u mast {100 * um:.1f} lidar {100 * ul:.1f} %,"
            f" P90 lidar {ir.p_value(e, ul):.1f}, mast only {ir.p_value(e, um):.1f}" + ("" if z == 100 else
            f"; +{p - base[1]:.2f} GWh, {(p - base[1]) * 70 * 11.654 / 12 / (z - 100):.0f} k u today per m and turbine"))
    csv("ch13r-hubs.csv", "hub,p50,p90", rows)
    put(f"E2 shear by hour: 0 h {al[0]:.3f}, 12 h {al[12]:.3f}, mean {al.mean():.3f};"
        f" lidar/mast 120 {chk[120]:.4f} 150 {chk[150]:.4f}")


ALL = (puzzle, sensitivity, diurnal, richardson, direction, rews, turbulence, density, cup, transfer,
       shadow, lidar, recovery, redundancy, clock, stuck, vane, height, rose, months, mcp, refstep,
       chain, budget, storms, rep_ti, diagnosis, hubs)


def main() -> None:
    for f in ALL:
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
