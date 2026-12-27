"""Chapter 13 (rewrite, second round): the added lessons and corrections.

Same rules as lessons.py: every printed number of the added texts comes from
here or from exercises.py. All data synthetic (A-250 to A-258); the months
study draws its own independent years from the wind formula of the data pack.
Run: python -X utf8 -m companion.ch13.lessons_more
"""
from __future__ import annotations

import math

import numpy as np
from scipy.signal import lfilter

from companion.ch11 import studio
from companion.ch13 import examples_h, integrated, lab_e, lessons, sources
from companion.ch13.common import EXPECTED, csv
from companion.ch13.lessons import BASE, GROUPS, farm, hourly, hourly_pair, power, shear, u_energy, valid
from plantp import datapack, irradiance as ir, stats, windres as wr

OUT: list[str] = []
CLIMATES, YEARS = 300, 20
ANNUITY = (1 - 1.07 ** -25) / 0.07


def put(s: str) -> None:
    OUT.append(s)


def months() -> None:
    """Independent years: pack formula (season +-12 %, Weibull k 2.1, one-hour
    persistence 0.96) times a yearly factor with 3.5 % spread."""
    rng = np.random.default_rng(1313)
    n = np.arange(8760) // 24 + 1
    h = np.arange(8760) % 24
    scale = (7.7 * (1 + .12 * np.cos(2 * np.pi * (n - 30) / 365))
             * (1 + .10 * np.cos(2 * np.pi * (h + .5 - 2) / 24)))
    mon = datapack.load_hourly().index.month.to_numpy() - 1
    edges = np.flatnonzero(np.diff(mon, prepend=-1))
    w = np.diff(np.append(edges, 8760)).astype(float)
    from scipy.special import ndtr
    mm = np.empty((CLIMATES, YEARS, 12))
    for c in range(CLIMATES):
        z = lfilter([math.sqrt(1 - .96 ** 2)], [1, -.96], rng.standard_normal(YEARS * 8760 + 500))[500:]
        u = np.clip(ndtr(z), 1e-9, 1 - 1e-9).reshape(YEARS, 8760)
        v = scale * (-np.log(1 - u)) ** (1 / 2.1)
        v *= 1 + .035 * rng.standard_normal((YEARS, 1))
        mm[c] = np.add.reduceat(v, edges, axis=1) / w
    share = w / w.sum()
    long_ = (mm @ share).mean(axis=1)
    put(f"M months: {CLIMATES} climates of {YEARS} independent years; spread of single years"
        f" {100 * ((mm @ share) / long_[:, None]).std():.2f} %")
    flat = mm.reshape(CLIMATES, -1)
    wf = np.tile(w, YEARS)
    cw = np.concatenate([[0], np.cumsum(wf)])
    cs = np.concatenate([np.zeros((CLIMATES, 1)), np.cumsum(flat * wf, axis=1)], axis=1)
    rows, cal = [], np.tile(np.arange(12), YEARS)
    for k in (1, 2, 3, 4, 6, 9, 12, 15, 18, 21, 24, 36):
        x = 100 * ((cs[:, k:] - cs[:, :-k]) / (cw[k:] - cw[:-k]) / long_[:, None] - 1)
        lo, hi = np.quantile(x, [.05, .95])
        txt = ""
        if k >= 12:                                   # mean of each calendar month first
            e = []
            for i in range(240 - k + 1):
                m = np.stack([flat[:, i:i + k][:, cal[i:i + k] == q].mean(axis=1) for q in range(12)], 1)
                e.append(100 * (m @ share / long_ - 1))
            txt = f"; month by month rms {np.sqrt(np.mean(np.square(e))):.2f}"
        rows.append((k, f"{lo:.2f}", f"{hi:.2f}", f"{np.sqrt((x ** 2).mean()):.2f}"))
        put(f"M {k:2d} months: 90 % of campaigns {lo:+.1f} .. {hi:+.1f} %, rms {rows[-1][3]} %{txt}")
    csv("ch13r-months.csv", "n,lo,hi,rms", rows)
    v23 = datapack.load_hourly()["ws_100m_ms"].to_numpy(float)
    m23 = np.add.reduceat(v23, edges) / w
    typ = mm.mean(axis=(0, 1))
    own = mm / (mm @ share)[:, :, None]                     # each year by its own mean
    band = np.quantile(own.reshape(-1, 12), [.05, .95], axis=0)
    csv("ch13r-season.csv", "month,y2023,typical,lo,hi", [(q + 1, f"{m23[q] / v23.mean():.3f}",
        f"{typ[q] / (typ @ share):.3f}", f"{band[0][q]:.3f}", f"{band[1][q]:.3f}") for q in range(12)])
    put("M 2023 by month: " + " ".join(f"{a:.2f}" for a in m23) + f"; mean {v23.mean():.3f}")
    put("M typical:       " + " ".join(f"{a:.2f}" for a in typ) + f"; mean {typ @ share:.3f}")


def three_cups() -> None:
    v = {60: 6.268, 80: 6.483, 100: 7.065}
    a100, a60, a80 = shear(v[60], v[80], 60, 80), shear(v[80], v[100], 80, 100), shear(v[60], v[100], 60, 100)
    put(f"T 80 wrong: true {v[100] * .8 ** a80:.3f}, reads {100 * (v[80] / (v[100] * .8 ** a80) - 1):+.1f} %, shear {a80:.3f}")
    put(f"T 100 wrong: true {v[80] * 1.25 ** a100:.3f}, reads {100 * (v[100] / (v[80] * 1.25 ** a100) - 1):+.1f} %, shear {a100:.3f}")
    put(f"T 60 wrong: true {v[80] * .75 ** a60:.3f}, reads {100 * (v[60] / (v[80] * .75 ** a60) - 1):+.1f} %, shear {a60:.3f}")
    m = sources.mast_year()
    lg, ok = m["logged"], valid()
    k = ok & (lg["v100"] > 4)
    r60 = lg["v60"] / lg["v100"]
    q = [r60[k & (lg["wd100"] >= a) & (lg["wd100"] < a + 30)].mean() for a in range(0, 360, 30)
         if (k & (lg["wd100"] >= a) & (lg["wd100"] < a + 30)).sum() > 300]
    put(f"T 60/100 by direction {min(q):.3f} .. {max(q):.3f}; in the shadow {r60[k & m['shadow']].mean():.3f},"
        f" outside {r60[k & ~m['shadow']].mean():.3f}")
    wd = lg["wd100"][ok]
    s = [np.mean((wd - a) % 360 < 40) for a in range(0, 360, 5)]
    put(f"T shadow sector {100 * m['shadow'].mean():.1f} % of all, {100 * m['shadow'][ok].mean():.1f} % of valid;"
        f" worst window from {5 * int(np.argmax(s))}: {100 * max(s):.1f} %")


def studio_again() -> None:
    alphas = (0.20, 0.226, 0.23, 0.2345)
    w0, b0 = studio.farm_pack(), studio.farm_blade()
    m, mb = studio.gains(w0, w0)[1], studio.gains(b0, b0)[1]
    for a in alphas:
        wa, wb = studio.farm_pack(162.0, 106.0, a), studio.farm_blade(81.0, 106.0, a)
        put(f"S shear {a:.4f}: nine rotors {studio.gains(w0, wa)[0]:.2f} (maker's curve),"
            f" {studio.gains(b0, wb)[0]:.2f} (blade model); seven and nine boxes"
            f" {studio.nine_blocks(w0, wa):.2f}, {studio.nine_blocks(b0, wb):.2f}; forty boxes {m:.2f}, {mb:.2f}")


def density_months() -> None:
    t = sources.mast_year()["true"]
    mon = np.repeat(datapack.load_hourly().index.month.to_numpy(), 6)
    for q, n in ((1, "Jan"), (7, "Jul")):
        s = mon == q
        put(f"R {n}: 2 m {t['rho'][s].mean():.4f}, hub {t['rho_hub'][s].mean():.4f}")
    r = integrated.farm_long_term()
    f10 = (t["rho_hub"] / 1.225) ** (1 / 3)
    e10 = 12 * power(t["v100"] * f10).sum() / 6e6 * r["wake"]
    eh = 12 * power(hourly(t["v100"]) * hourly(t["rho_hub"] / 1.225) ** (1 / 3)).sum() / 1e6 * r["wake"]
    put(f"R hourly means {eh:.2f}, ten-minute records {e10:.2f} GWh ({100 * (e10 / eh - 1):+.2f} %)")
    for z in (100, 120, 150):
        al = shear(t["v60"].mean(), t["v100"].mean(), 60, 100)
        v = t["v100"] * (z / 100) ** al
        p = power(v)
        put(f"R {z} m: at rated {100 * np.mean(p >= 4999):.1f} % of time, S"
            f" {100 * (power(1.01 * v).sum() / p.sum() - 1):.2f}")
    v, p = t["v100"], power(t["v100"])
    for a, b in ((5, 7), (8, 12), (9, 11)):
        s = (v >= a) & (v < b)
        put(f"R {a}-{b} m/s: time {100 * s.mean():.1f} %, energy {100 * p[s].sum() / p.sum():.1f} %")
    lt = p[v < 9.5].sum() / p.sum()
    put(f"R energy below 9.5 m/s: {100 * lt:.0f} %")
    s = (t["wd100"] >= 90) & (t["wd100"] < 120)
    s2 = (t["wd100"] >= 300) & (t["wd100"] < 330)
    put(f"R mean power: all {p.mean():.0f} kW, 90-120 {p[s].mean():.0f}, 300-330 {p[s2].mean():.0f}")
    sd = t["sd100"][~sources.mast_year()["iced"]]
    put(f"R least sd of a sound record {sd.min():.3f} m/s")


def log_law() -> None:
    t = sources.mast_year()["true"]
    for n in ("night", "day"):
        s = GROUPS[n](t["hour"])
        a, b = t["v60"][s].mean(), t["v100"][s].mean()
        ln0 = (b * math.log(60) - a * math.log(100)) / (b - a)
        put(f"L {n}: {a:.3f} {b:.3f}, z0 {math.exp(ln0):.3f} m, u* {.4 * (b - a) / math.log(100 / 60):.3f} m/s")
    z, v = np.log([60, 80, 100]), np.array([6.21, 6.43, 6.61])
    k, c = np.polyfit(z, v, 1)
    put(f"L day fit through 6.21 6.43 6.61: slope {k:.3f}, u* {.4 * k:.3f}, z0 {math.exp(-c / k):.4f} m,"
        f" 120 m {k * math.log(120) + c:.2f}; power law {6.61 * 1.2 ** shear(6.21, 6.61, 60, 100):.2f}")


def mcp_more() -> None:
    x, y, wd, good = hourly_pair()
    ref = sources.reference()
    put(f"C reference full 2023 {ref['hourly_2023'].mean():.3f}, common {x.mean():.3f}, 20 years {ref['long'].mean():.3f}")
    for lab, a, b in (("least squares", .356, 1.0332), ("variance ratio", .012, 1.0862)):
        put(f"C one hour of 12.0: {lab} {a + b * 12:.2f}; of 3.0: {a + b * 3:.2f}")
    put(f"C cubes {((.012 + 1.0862 * 12) / (.356 + 1.0332 * 12)) ** 3:.3f}")
    west = (wd >= 240) & (wd < 330)
    for n, d in (("240-330", west), ("rest", ~west)):
        line = []
        for a, b in ((0, 5), (5, 9), (9, 40)):
            s = d & (x >= a) & (x < b)
            line.append(f"{y[s].sum() / x[s].sum():.3f} ({s.sum()})")
        put(f"C ratio {n}: " + ", ".join(line))
    mon = datapack.load_hourly().index.month.to_numpy()[good]
    err = []
    for q in range(1, 13):
        o = mon != q
        p, _, _ = wr.mcp_variance_ratio(x[o], y[o], x[~o])
        err.append(100 * (p.mean() / y[~o].mean() - 1))
    put("C leave one month out: " + " ".join(f"{e:+.1f}" for e in err)
        + f"; rms {np.sqrt(np.mean(np.square(err))):.2f} %")
    day = np.flatnonzero(good) // 24
    dx, dy = (np.bincount(day, q) / np.maximum(np.bincount(day), 1) for q in (x, y))
    k = np.bincount(day) == 24
    put(f"C r hourly {stats.pearson(x, y):.3f}, daily {stats.pearson(dx[k], dy[k]):.3f} on {k.sum()} days")
    sec = [(30 * i, float(y[(wd // 30) == i].mean() / x[(wd // 30) == i].mean()), int(((wd // 30) == i).sum()))
           for i in range(12)]
    put("C ratio by sector: " + ", ".join(f"{a}: {b:.3f} ({c})" for a, b, c in sec))


def extremes() -> None:
    peaks, ann = examples_h.storms()
    put(f"X annual maxima mean {ann.mean():.2f}, sd {ann.std(ddof=1):.2f}; beta {.7797 * ann.std(ddof=1):.2f},"
        f" mu {ann.mean() - .5772 * .7797 * ann.std(ddof=1):.2f}")
    rng = np.random.default_rng(148)
    periods = np.array([2, 5, 10, 20, 50, 100])
    g, p = [], []
    for _ in range(1000):
        k = rng.integers(0, 20, 20)
        m, b = stats.gumbel_fit_moments(ann[k])
        g.append([stats.return_level(m, b, q) for q in periods])
        p.append([examples_h.pot_level([peaks[i] for i in k], 20, 25.3, q) for q in periods])
    m, b = stats.gumbel_fit_moments(ann)
    rows = []
    for i, q in enumerate(periods):
        lo, hi = np.quantile(np.array(g)[:, i], [.05, .95])
        l2, h2 = np.quantile(np.array(p)[:, i], [.05, .95])
        rows.append((q, f"{stats.return_level(m, b, q):.2f}", f"{lo:.2f}", f"{hi:.2f}",
                     f"{examples_h.pot_level(peaks, 20, 25.3, q):.2f}", f"{l2:.2f}", f"{h2:.2f}"))
    csv("ch13r-return.csv", "T,gum,glo,ghi,pot,plo,phi", rows)
    put(f"X 50 years: annual {rows[4][1:4]}, storms {rows[4][4:]}")
    a, c = [], []
    for s in range(3000):
        q, an = examples_h.storms(seed=10_000 + s)
        mm, bb = stats.gumbel_fit_moments(an)
        a.append(stats.return_level(mm, bb, 50))
        c.append(examples_h.pot_level(q, 20, 25.3, 50))
    put(f"X 3000 climates: annual {np.mean(a):.2f} sd {np.std(a):.2f}, storms {np.mean(c):.2f} sd {np.std(c):.2f}")
    put(f"X 25 years {1 - .98 ** 25:.3f}; gust {30.9 * 1.25:.1f} m/s, pressure x {1.25 ** 2:.2f}")


def sensors() -> None:
    """Recovery of each cup by month, and the filters in order."""
    m = sources.mast_year()
    lg = m["logged"]
    mon = np.repeat(datapack.load_hourly().index.month.to_numpy(), 6)
    miss = np.isnan(lg["v100"])
    ice = (lg["sd100"] < .05) & ~miss
    s60, s100, s80 = ~miss, ~miss & ~ice, ~miss & ~m["shadow"] & ~m["wear"]
    for q in range(1, 13):
        k = mon == q
        put(f"F month {q:2d}: 60 m {100 * s60[k].mean():5.1f}, 80 m {100 * s80[k].mean():5.1f},"
            f" 100 m {100 * s100[k].mean():5.1f} %; iced {int(ice[k].sum())}, outage {int(miss[k].sum())}")
    left = ~miss
    put(f"F order for 80 m: {len(miss)} possible; outage {miss.sum()}; shadow {(left & m['shadow']).sum()};"
        f" then wear {(left & ~m['shadow'] & m['wear']).sum()}; left {s80.sum()}"
        f" ({100 * s80.mean():.1f} %); wear first {(left & m['wear']).sum()}, then shadow"
        f" {(left & ~m['wear'] & m['shadow']).sum()}")
    aug, k = mon == 8, lg["v100"] > 4
    r = lg["v80"] / lg["v100"]
    wk = np.arange(len(r)) // 1008
    ok = ~miss & ~m["shadow"] & k
    put("F August ratio by week: " + " ".join(f"{w + 1}:{r[ok & (wk == w)].mean():.4f}" for w in range(30, 35)))
    d = wr.angle_diff(lg["wd100"], lg["wd60"])
    t = m["true"]["hour"]
    noon = aug & (t >= 10) & (t < 16)
    put(f"F August: noon vane difference {d[noon].mean():+.1f}, shadow records {(aug & m['shadow']).sum()},"
        f" mean 100 m {lg['v100'][aug].mean():.2f}, records {aug.sum()}")


def lidar_profile() -> None:
    li, m = sources.lidar(), sources.mast_year()
    for z in (100, 120, 150):
        put(f"I lidar {z} m mean {np.nanmean(li[z]):.3f}")
    k = ~li["lost"]
    put(f"I mast on the same records {m['true']['v100'][k].mean():.3f}")
    rows = []
    for z in range(20, 181, 5):
        a = 8 * (z / 100) ** .32
        b = a if z <= 130 else 8 * 1.3 ** .32 - .03 * (z - 130)
        rows.append((z, f"{a:.3f}", f"{b:.3f}"))
    csv("ch13r-jet.csv", "z,law,jet", rows)
    put(f"I jet: 130 m {8 * 1.3 ** .32:.2f}, 150 m {8 * 1.3 ** .32 - .6:.2f} against {8 * 1.5 ** .32:.2f},"
        f" 175 m {8 * 1.3 ** .32 - 1.35:.2f} against {8 * 1.75 ** .32:.2f}")
    phi = math.radians(.25 * 37.5)
    put(f"I veer: rms angle {.25 * 37.5:.2f} deg, square {phi ** 2:.4f}, loss {150 * phi ** 2:.1f} %")


def money() -> None:
    put(f"V annuity {ANNUITY:.3f}")
    r = integrated.farm_long_term()
    al = lab_e.shear_by_hour()
    hour, rho = np.tile(np.arange(8760) % 24, 20), np.tile(r["rho"], 20)

    def energy(z, da=0.0):
        v = np.clip(r["long"], 0, None) * (z / 100) ** (al[hour] + da)
        f = (rho * math.exp(-9.81 * (z - 100) / (287.05 * 283)) / 1.225) ** (1 / 3)
        return 12 * power(v * f).sum() / 20e6 * r["wake"]
    base = energy(100)
    pb = round(ir.p_value(base, u_energy(100, *BASE)), 1)
    for z, part, offer in ((120, 3 * math.log(1.2), 700.0), (150, .8, 2300.0)):
        e = energy(z)
        p90 = round(ir.p_value(e, u_energy(z, *BASE, part)), 1)
        d = (p90 - pb) * 1000 * 70 / 1000
        put(f"V {z} m: P50 {e:.2f} (+{e - base:.2f}), P90 +{p90 - pb:.1f} GWh = {d:.0f} k u a year; per m and"
            f" turbine {d * 25 / 12 / (z - 100):.1f} plain, {d * ANNUITY / 12 / (z - 100):.1f} today; per turbine"
            f" {d * ANNUITY / 12:.0f} against {offer:.0f}: {d * ANNUITY / 12 - offer:+.0f}; at 90 % energy"
            f" {.9 * d * ANNUITY / 12 - offer:+.0f}")
        put(f"V {z} m shear +-0.03: {100 * (energy(z, .03) / e - 1):+.2f} {100 * (energy(z, -.03) / e - 1):+.2f} %")
    p50 = r["farm"]
    for n, parts in (("base", BASE), ("second year", (1, 1, 1.5, BASE[3])),
                     ("second year and mast", (1, .7, 1.5, BASE[3])), ("better cup", (.5, 1, 2, BASE[3]))):
        uv = math.sqrt(sum(a * a for a in parts))
        ue = u_energy(100, *parts)
        p = ir.p_value(p50, ue)
        put(f"V {n}: u(v) {uv:.2f}, u(E) {100 * ue:.1f}, P90 {p:.1f} (+{p - pb:.1f} GWh, {(p - pb) * 70:.0f} k u)")
    for z in (60, 80, 100, 120, 150):
        x = 3 * abs(math.log(120 / z)) if z < 120 else 0
        uv, ue = math.hypot(*BASE, x), u_energy(120, *BASE, x)
        put(f"V mast {z} m for a 120 m hub: extrapolation {x:.2f}, u(v) {uv:.2f}, u(E) {100 * ue:.1f} %,"
            f" P90 {ir.p_value(energy(120), ue):.1f} GWh")


ALL = (months, three_cups, studio_again, density_months, log_law, mcp_more, extremes, sensors, lidar_profile, money)


def main() -> None:
    for f in ALL:
        f()
    (EXPECTED / "lessons_more.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
