"""Numbers and plot data of the rewritten chapter 16 (December 2026).

    python -m companion.ch16.lessons

Writes companion/ch16/expected/lessons.txt and diagrams/data/ch16r-*.csv.
The budget of the first draft (companion/ch16/sources.py) and its outputs in
expected/ stay as they are, because chapters 17 and 59 and Appendix X read
them. Every rounded result of decision D-020 is the same here: P50 295.1,
one-year sigma 15 GWh (5.1 %), P90 276, P99 260, ten-year P90 280 GWh.

Changed against the first draft:
* irradiance and module-power errors reach the PV energy with the ratio 0.83
  of chapter 12 (the inverters clip), a sunny or dull year with 1.05;
* the farm's sensitivity 1.82 against 1.6 in chapter 13 comes mostly from the
  thinner air of the site, only a little from the wakes;
* the yearly spread of the wind speed is 2.6 % everywhere (the twenty
  synthetic years), also in the reference-period row; 3.5 %, the setting of
  the generator, is only the named cautious case;
* own use and sky masking are errors of known sign: corrected, not budgeted;
  electrical losses and availability (about -1 GWh each) are first estimates;
* the ten-year mean is also given with the ageing of the modules;
* the loan examples use the book's price of 70 u/MWh.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch11 import lab_d as l11
from companion.ch13 import sources as s13
from companion.ch15 import forecast as fc, sources as s15
from companion.ch16 import ridge as rg, sources as src
from companion.ch16.common import DATA, EXPECTED
from plantp import wind as pw, yieldrisk as yr

OUT: list[str] = []
S_WIND, S_LEVEL, S_YEAR = 1.82, 0.83, 1.05
IAV_V, IAV_CAUTIOUS = 0.026, 0.035           # yearly spread of the wind speed
Z90, Z99 = 1.2816, 2.3263
PRICE, OPEX, RATE, YEARS = 70.0, 4000.0, 0.06, 15
COVER = {"P50": 1.30, "P90": 1.20, "P99": 1.05}
P50 = 295.14
AGE = (295.14 - 288.89) / 12                 # GWh a year at the POC (chapter 15)


def put(line: str = "") -> None:
    OUT.append(line)


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(str(x) for x in row) + "\n")


def rss(*u) -> float:
    return math.sqrt(sum(x * x for x in u))


def phi(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2))


@lru_cache(maxsize=1)
def spread_v() -> float:
    """Yearly spread of the speed in the twenty synthetic years."""
    v = s13.reference()["long"].mean(axis=1)
    return float(np.std(v, ddof=1) / np.mean(v))


# ------------------------------------------------------------- the budget
# relative standard uncertainty of the energy, in per cent
WIND = {"anemometer and mounting": S_WIND * rss(1.0, 1.0),
        "long-term correction and period": S_WIND * rss(2.0, 100 * IAV_V / math.sqrt(20)),
        "mast to turbines": S_WIND * 1.35,
        "wake model": 1.0, "air density": 0.3, "power curve": 2.0,
        "availability": 1.0, "icing and stops": 0.5}
PV = {"irradiance sensor and upkeep": S_LEVEL * rss(2.0, 1.0),
      "long-term correction and period": S_LEVEL * rss(1.5, 0.6),
      "transposition": S_LEVEL * 1.0, "module power": S_LEVEL * 1.0,
      "module and cell model": 1.5, "inverter efficiency": 0.3, "ageing in year 1": 0.3,
      "soiling": 0.5, "availability": 0.5}
PLANT = {"electrical losses": 0.3, "grid outages": 0.3}


@lru_cache(maxsize=1)
def base() -> dict:
    b = src.base()
    e_w, e_p = b["w"], b["pv"]
    iw, ip = b["iav_w"] * e_w, S_YEAR * b["iav_p"] * e_p
    s_w = rss(*WIND.values()) / 100 * e_w
    s_p = rss(*PV.values()) / 100 * e_p
    s_pl = rss(*PLANT.values()) / 100 * (e_w + e_p)
    r = b["r_iav"]
    return {"w": e_w, "pv": e_p, "mv": e_w + e_p, "ratio": b["net"] / (e_w + e_p),
            "s_w": s_w, "s_p": s_p, "s_pl": s_pl, "lt": rss(s_w, s_p, s_pl),
            "iw": iw, "ip": ip, "r": r, "iav": math.sqrt(iw ** 2 + ip ** 2 + 2 * r * iw * ip),
            "iav_w": b["iav_w"], "iav_p": S_YEAR * b["iav_p"]}


def sig(n: int = 1, lt: float | None = None, iav: float | None = None) -> float:
    """Sigma of the mean of n years at the POC, GWh."""
    b = base()
    a, y = b["lt"] if lt is None else lt, b["iav"] if iav is None else iav
    return math.sqrt(a * a + y * y / n) * b["ratio"]


def p90(s: float, p50: float = P50) -> float:
    return p50 - Z90 * s


def rows_gwh() -> list[tuple[str, float]]:
    b = base()
    out = [("wind: " + k, u / 100 * b["w"]) for k, u in WIND.items()]
    out += [("PV: " + k, u / 100 * b["pv"]) for k, u in PV.items()]
    out += [("plant: " + k, u / 100 * b["mv"]) for k, u in PLANT.items()]
    return out + [("year to year", b["iav"])]


# ------------------------------------------------------- A: what we do not know
def known_sign() -> None:
    b = base()
    own, sky = 1.14, S_LEVEL * 0.004 * b["pv"] * b["ratio"]
    new = P50 - own - sky
    put(f"known sign: own use -{own:.2f}, sky masking -{sky:.2f} GWh; P50 {P50:.2f} -> {new:.2f};"
        f" P90 {p90(sig()):.2f} -> {p90(sig(), new):.2f}")
    put(f"  with the first estimates, 1 GWh each: P50 {new - 2:.2f}, P90 {p90(sig(), new - 2):.2f}")
    put(f"  if the 1.14 were put under the root: sigma {sig():.2f} -> {rss(sig(), 1.14):.2f},"
        f" P90 {p90(rss(sig(), 1.14)):.2f}")


def ratio(f, x, d: float = 0.01) -> float:
    return (f(x * (1 + d)).sum() / f(x).sum() - 1) / d


def sensitivity() -> None:
    _, v, _, p, t, _ = s15.hourly_inputs()
    ve = pw.density_equivalent_speed(v, s13.hub_density(p, t))
    one = ratio(l11.pack_power, v)
    thin = ratio(l11.pack_power, ve)
    farm = ratio(fc.farm_curve, v)
    put(f"energy per speed: one turbine in standard air {one:.2f}; in the thin air of the site"
        f" {thin:.2f}; farm with wakes {farm:.2f}")
    put(f"  mean speed {v.mean():.2f}, density-equivalent {ve.mean():.2f} m/s")
    for d in (-0.05, -0.03, 0.03, 0.05):
        put(f"  farm {100 * d:+.0f} % speed: {100 * d * ratio(fc.farm_curve, v, d):+.2f} % energy")
    lw = src.base()["years_w"]
    put(f"  farm in the long-term wind (2.04 % faster): {ratio(fc.farm_curve, 1.0204 * v):.2f}")
    sv = spread_v()
    put(f"  twenty synthetic years: speed {100 * sv:.2f} %, energy {100 * base()['iav_w']:.2f} %,"
            f" ratio {base()['iav_w'] / sv:.2f}; years {len(lw)}")
    csv("ch16r-sens.csv", "s,farm,cube,line", [
        (f"{100 * d:.1f}", f"{100 * d * ratio(fc.farm_curve, v, d) if d else 0:.2f}",
         f"{100 * ((1 + d) ** 3 - 1):.2f}", f"{182 * d:.2f}")
        for d in np.round(np.arange(-0.10, 0.101, 0.01), 3)])


def tables() -> None:
    b = base()
    for name, part, e in (("wind", WIND, b["w"]), ("PV", PV, b["pv"]), ("plant", PLANT, b["mv"])):
        u = list(part.values())
        put(f"{name} budget, {e:.2f} GWh at MV: combined {rss(*u):.2f} % = {rss(*u) / 100 * e:.2f} GWh;"
            f" simple sum {sum(u):.1f} %; squares {sum(x * x for x in u):.2f}")
        for k, x in part.items():
            put(f"  {k:32s} {x:5.2f} %  square {x * x:6.2f}  {x / 100 * e:5.2f} GWh")
    w, p = WIND, PV
    put("  the 3 % of each turbine kept, 3/sqrt(12) = "
        f"{3 / math.sqrt(12):.2f} %: wind {rss(*w.values()):.2f} -> {rss(*w.values(), 3 / math.sqrt(12)):.2f} %")
    put(f"  model rows: wake {.01 * b['w']:.2f}, density {.003 * b['w']:.2f}, transposition"
        f" {S_LEVEL * .01 * b['pv']:.2f}, module model {.015 * b['pv']:.2f}, losses {.003 * b['mv']:.2f} GWh")
    put(f"  yearly parts at MV: wind {100 * b['iav_w']:.2f} % = {b['iw']:.2f}, PV {100 * b['iav_p']:.2f} % ="
        f" {b['ip']:.2f}, r {b['r']:.2f} -> {b['iav']:.2f} GWh")
    z, h = math.atanh(b["r"]), 1.96 / math.sqrt(17)
    put(f"  95 % interval of r from 20 years: {math.tanh(z - h):.2f} to {math.tanh(z + h):.2f}")
    s1 = math.sqrt(sig() ** 2 + (.01 * b['w'] * b['ratio']) ** 2)
    put(f"  yearly scatter of the availability (1.0 point) added: sigma {sig():.2f} -> {s1:.2f}, P90 {p90(s1):.2f}")
    cross = [(m, r, 100 * rss(0.10 * math.sqrt(1 - r * r) / math.sqrt(m), IAV_V / math.sqrt(20)))
             for m in (6, 12, 24, 36) for r in (0.7, 0.8, 0.9)]
    for m in (6, 12, 24, 36):
        put(f"mast {m:2d} months: " + "  ".join(f"r {r:.1f}: {u:.2f} %" for mm, r, u in cross if mm == m))
    csv("ch16r-mcp.csv", "m,r7,r8,r9", [
        (m, *(f"{100 * rss(0.10 * math.sqrt(1 - r * r) / math.sqrt(m), IAV_V / math.sqrt(20)):.3f}"
              for r in (0.7, 0.8, 0.9))) for m in range(3, 37)])


def slow_changes() -> None:
    b = base()
    for y in (1, 5, 10, 15, 20, 25):
        e = b["pv"] * (1 - .005 * y) / .995
        rate = .002 * y * b["pv"] / .995
        other = rss(*PV.values()) / 100 * e
        put(f"PV year {y:2d}: {e:.2f} GWh, sigma from the rate {rate:.2f}, other parts {other:.2f},"
            f" together {rss(rate, other):.2f}")
    csv("ch16r-ageing.csv", "y,rate,other", [
        (y, f"{.002 * y * b['pv'] / .995:.3f}",
         f"{rss(*PV.values()) / 100 * b['pv'] * (1 - .005 * y) / .995:.3f}") for y in range(1, 26)])
    dv = .5 * 17.5 / 10
    put(f"trend -0.5 % a decade over 17.5 years: speed -{dv:.3f} %, energy -{S_WIND * dv:.2f} %"
        f" = -{S_WIND * dv / 100 * b['w']:.2f} GWh at MV")


# --------------------------------------------------- B: putting parts together
def shares() -> None:
    it = sorted(rows_gwh(), key=lambda x: -x[1])
    tot = sig() / base()["ratio"]
    put(f"one year at MV: {tot:.2f} GWh; long-term {base()['lt']:.2f}; year to year {base()['iav']:.2f}")
    for k, x in it[:9]:
        put(f"  {k:40s} {x:5.2f} GWh  {100 * x * x / tot ** 2:5.1f} %")
    put(f"  all others {100 * sum(x * x for _, x in it[9:]) / tot ** 2:.1f} %")


def correlation() -> None:
    b = base()
    for r in (-0.5, 0, 0.25, 0.5, 1.0):
        s = math.sqrt(b["s_w"] ** 2 + b["s_p"] ** 2 + 2 * r * b["s_w"] * b["s_p"])
        lt = rss(s, b["s_pl"])
        put(f"long-term errors, r {r:+.2f}: wind and PV {s:.2f} GWh; plant one year at the POC"
            f" {sig(1, lt):.2f}, P90 {p90(sig(1, lt)):.1f}")
    for n in (1, 3, 12, 50):
        put(f"power curve, 2 % shared and 3 % each turbine: {n:2d} turbines {rss(2, 3 / math.sqrt(n)):.2f} %")


def hybrid() -> None:
    b = base()
    w1, p1 = rss(b["s_w"], b["iw"]), rss(b["s_p"], b["ip"])
    h = math.sqrt(w1 ** 2 + p1 ** 2 + 2 * b["r"] * b["iw"] * b["ip"])
    a, c = b["w"] - Z90 * w1, b["pv"] - Z90 * p1
    put(f"one year at MV: wind {b['w']:.2f} sigma {w1:.2f} P90 {a:.2f}; PV {b['pv']:.2f} sigma {p1:.2f}"
        f" P90 {c:.2f}; sum {a + c:.2f}")
    put(f"  hybrid sigma {h:.2f}, P90 {b['mv'] - Z90 * h:.2f}; gap {b['mv'] - Z90 * h - a - c:.2f} GWh")
    s = (w1 + p1)
    put(f"  the sum of the two P90s is passed with probability {100 * phi(Z90 * s / h):.1f} %")
    f = yr.annuity(RATE, YEARS) / COVER["P90"]
    per = [(PRICE * (1 - Z90 * q) - OPEX / P50) * f for q in (w1 / b["w"], h / b["mv"])]
    put(f"  loan per GWh in the P90 case, same cost per GWh: wind {per[0]:.0f}, hybrid {per[1]:.0f} k u"
        f" ({100 * (per[1] / per[0] - 1):+.1f} %)")
    put(f"  relative: wind {100 * w1 / b['w']:.2f} %, PV {100 * p1 / b['pv']:.2f} %, hybrid"
        f" {100 * h / b['mv']:.2f} %")


def plant_net(w, pv, limit: float, outage):
    """GWh a year at the POC; one plant, or many (rows) at once."""
    mv = w + pv
    out = 0.10 + 1.5e-4 * mv ** 2 + 0.003 * pv + 12 * 168.2 / 8760
    return np.where(outage, 0.0, np.minimum(mv - out, limit)).sum(axis=-1) / 1e3


@lru_cache(maxsize=1)
def draws(n: int = 40_000, block: int = 500) -> dict:
    """Every part of the budget as a normal factor, through the plant end."""
    b, r = base(), src.base()["r"]
    rng = np.random.default_rng(2016)
    f = {k: 1 + u / 100 * rng.standard_normal(n) for k, u in
         {**{"w " + k: x for k, x in WIND.items()}, **{"p " + k: x for k, x in PV.items()}}.items()}
    z1 = rng.standard_normal(n)
    z2 = b["r"] * z1 + math.sqrt(1 - b["r"] ** 2) * rng.standard_normal(n)
    f["w year"], f["p year"] = 1 + b["iav_w"] * z1, 1 + b["iav_p"] * z2
    fw = np.prod([x for k, x in f.items() if k[0] == "w"], axis=0)
    fp = np.prod([x for k, x in f.items() if k[0] == "p"], axis=0)
    fe = np.prod([1 + u / 100 * rng.standard_normal(n) for u in PLANT.values()], axis=0)
    w, p = r["w_av"].astype(np.float32), r["pv_av"].astype(np.float32)
    net = {lim: np.concatenate([
        plant_net(np.outer(fw[k:k + block], w), np.outer(fp[k:k + block], p), lim, r["outage"])
        for k in range(0, n, block)]) * fe for lim in (100.0, 60.0)}
    # the same draws added instead of multiplied, as the root formula does
    aw = 1 + np.sum([x - 1 for k, x in f.items() if k[0] == "w"], axis=0)
    ap = 1 + np.sum([x - 1 for k, x in f.items() if k[0] == "p"], axis=0)
    add = np.concatenate([plant_net(np.outer(aw[k:k + block], w), np.outer(ap[k:k + block], p), 100.0,
                                    r["outage"]) for k in range(0, n, block)]) + P50 * (fe - 1)
    return {"f": f, "net": net, "add": add, "fe": fe, "fp": fp}


def speed_run(n: int = 20_000, block: int = 200) -> np.ndarray:
    """Speed errors and speed years go through the farm curve in every hour."""
    b, r, d = base(), src.base()["r"], draws()
    f = {k: x[:n] - 1 for k, x in d["f"].items()}
    v = s15.hourly_inputs()[1].astype(np.float32)
    k_ = r["w_av"].sum() / fc.farm_curve(v).sum()
    sv = spread_v()
    fv = (1 + f["w anemometer and mounting"] / S_WIND) * (1 + f["w long-term correction and period"] / S_WIND) \
        * (1 + f["w mast to turbines"] / S_WIND) * (1 + f["w year"] / b["iav_w"] * sv)
    rest = np.prod([1 + f["w " + k] for k in ("wake model", "air density", "power curve", "availability",
                                              "icing and stops")], axis=0)
    p = r["pv_av"].astype(np.float32)
    out = []
    for i in range(0, n, block):
        w = np.minimum(k_ * fc.farm_curve(np.outer(fv[i:i + block], v)) * rest[i:i + block, None], 60 * .981)
        out.append(plant_net(w, np.outer(d["fp"][i:i + block], p), 100.0, r["outage"]))
    return np.concatenate(out) * d["fe"][:n]


def monte_carlo() -> None:
    d, r = draws(), src.base()["r"]
    x = d["net"][100.0]
    put(f"40,000 plants, limit 100 MW: mean {x.mean():.2f}, P50 {np.median(x):.2f}, sd {x.std():.2f},"
        f" P90 {yr.exceedance(x):.2f}, P99 {yr.exceedance(x, .99):.2f}; root {sig():.2f},"
        f" {p90(sig()):.2f}, {P50 - Z99 * sig():.2f}")
    sh = {k: float(np.corrcoef(f, x)[0, 1]) ** 2 for k, f in d["f"].items()}
    top = sorted(sh.items(), key=lambda q: -q[1])[:6]
    put("  shares from the draws: " + "; ".join(f"{k} {100 * s:.1f} %" for k, s in top)
        + f"; sum {100 * sum(sh.values()):.1f} %")
    def skew(q):
        return float(((q - q.mean()) ** 3).mean() / q.std() ** 3)
    for name, q in (("product of the parts", x), ("sum of the parts", d["add"]),
                    ("speed errors hour by hour through the farm curve", speed_run())):
        put(f"  {name} ({len(q):,}): P50 {np.median(q):.2f}, sd {q.std():.2f}, P90 {yr.exceedance(q):.2f},"
            f" P99 {yr.exceedance(q, .99):.2f}, skewness {skew(q):+.2f}")
    lo, hi = (plant_net(q * r["w_av"], q * r["pv_av"], 100.0, r["outage"]) for q in (.95, 1.05))
    put(f"  5 % less at MV: {lo - P50:+.2f} GWh; 5 % more: {hi - P50:+.2f}; straight line"
        f" {.05 * P50:.2f}")
    h, e = np.histogram(x, bins=np.arange(236, 356, 4))
    csv("ch16r-mc.csv", "e,f,g", [
        (f"{(a + c) / 2:.0f}", f"{100 * k / len(x):.3f}",
         f"{100 * (phi((c - P50) / sig()) - phi((a - P50) / sig())):.3f}") for a, c, k in zip(e[:-1], e[1:], h)])
    y = d["net"][60.0]
    e0 = plant_net(r["w_av"], r["pv_av"], 60.0, r["outage"])
    put(f"limit 60 MW: best estimate {e0:.2f}; draws mean {y.mean():.2f}, P50 {np.median(y):.2f},"
        f" sd {y.std():.2f}, P90 {yr.exceedance(y):.2f}, P10 {yr.exceedance(y, .1):.2f},"
        f" P99 {yr.exceedance(y, .99):.2f}; same relative sigma would give P90"
        f" {e0 * (1 - Z90 * sig() / P50):.2f}")
    down, up = np.median(y) - yr.exceedance(y, .99), yr.exceedance(y, .01) - np.median(y)
    put(f"  P50 to P99 {down:.1f} GWh, P50 to P1 {up:.1f} GWh")
    for n in (100, 1000, 10_000, 100_000):
        put(f"  noise of the P90 with {n} draws: {math.sqrt(.09 / n) / .17550 * sig():.2f} GWh")


def repeat() -> None:
    """The noise of the P90, found by repeating the whole experiment."""
    rng = np.random.default_rng(162)
    for n in (100, 1000, 10_000):
        est = [yr.exceedance(P50 + sig() * rng.standard_normal(n)) for _ in range(400)]
        put(f"  repeated 400 times with {n} draws: spread {np.std(est):.2f} GWh")


def shapes() -> None:
    a = math.sqrt(3)
    put(f"5 % spread: normal P90 {1 - .05 * Z90:.4f} P99 {1 - .05 * Z99:.4f}; uniform"
        f" {1 - .05 * a * .8:.4f} {1 - .05 * a * .98:.4f}")


def availability() -> None:
    """Twelve turbines, a small yearly loss and rare 60-day failures."""
    rng = np.random.default_rng(170)
    n = 100_000
    minor = .010 + .002 * rng.standard_normal(n)
    major = rng.binomial(12, .04, n)
    a = 1 - minor - major * 60 * rng.uniform(.5, 1.5, n) / (12 * 365)
    m, s = a.mean(), a.std()
    put(f"availability: mean {100 * m:.2f} %, median {100 * np.median(a):.2f} %, sd {100 * s:.2f} %;"
        f" P90 {100 * yr.exceedance(a):.2f}, P99 {100 * yr.exceedance(a, .99):.2f};"
        f" normal {100 * (m - Z90 * s):.2f}, {100 * (m - Z99 * s):.2f};"
        f" no major failure in {100 * (major == 0).mean():.0f} % (exact {100 * .96 ** 12:.1f} %)")
    h, e = np.histogram(100 * a, bins=np.arange(93, 99.76, .25))
    csv("ch16r-avail.csv", "a,f", [(f"{(x + y) / 2:.3f}", f"{100 * k / n:.3f}")
                                   for x, y, k in zip(e[:-1], e[1:], h)])


# --------------------------------------------------------- C: from sigma to P90
def p_values() -> None:
    for p in (.50, .75, .90, .95, .99):
        z = yr.z_exceed(p)
        put(f"P{100 * p:.0f}: z {z:.3f}; one year {P50 - z * sig():.2f}; ten {P50 - z * sig(10):.2f};"
            f" long term {P50 - z * sig(10 ** 9):.2f}")
    put(f"sigma at the POC: one year {sig():.2f} ({100 * sig() / P50:.2f} %), ten {sig(10):.2f}, long term"
        f" {base()['lt'] * base()['ratio']:.2f}, year to year {base()['iav'] * base()['ratio']:.2f}")
    csv("ch16r-bell.csv", "z,f", [(f"{x:.2f}", f"{math.exp(-x * x / 2) / math.sqrt(2 * math.pi):.4f}")
                                  for x in np.arange(-3, 3.01, .05)])
    csv("ch16r-exceed.csv", "e,one,ten", [
        (f"{e:.0f}", f"{100 * phi((P50 - e) / sig()):.2f}", f"{100 * phi((P50 - e) / sig(10)):.2f}")
        for e in np.arange(240, 351, 1.0)])
    put(f"chance of more than 285: {100 * phi((P50 - 285) / sig()):.1f} %; below 250:"
        f" {100 * phi((250 - P50) / sig()):.2f} %")


def horizon() -> None:
    rows = []
    for n in range(1, 26):
        m = P50 - AGE * (n - 1) / 2
        rows.append((n, f"{p90(sig(n)):.2f}", f"{p90(sig(n), m):.2f}", f"{m:.2f}"))
        if n in (1, 2, 5, 10, 15, 20, 25):
            put(f"mean of {n:2d} years: sigma {sig(n):.2f}, P90 {p90(sig(n)):.2f}; with ageing P50"
                f" {m:.2f}, P90 {p90(sig(n), m):.2f}")
    csv("ch16r-horizon.csv", "n,flat,aged,mid", rows)
    b = base()
    for r1 in (0.2, 0.4):
        ne = 10 * (1 - r1) / (1 + r1)
        put(f"runs of good and bad years, r1 {r1}: ten years count as {ne:.1f}; sigma"
            f" {math.sqrt(b['lt'] ** 2 + b['iav'] ** 2 / ne) * b['ratio']:.2f}")
    w = src.base()["years_w"]
    x = w - w.mean()
    put(f"r1 of the synthetic series {(x[1:] * x[:-1]).sum() / (x * x).sum():+.2f} +/- {1 / math.sqrt(20):.2f}")
    sv = spread_v()
    n_ = 19
    chi = [float(q) for q in np.quantile(np.random.default_rng(5).chisquare(n_, 2_000_000), (.975, .025))]
    put(f"spread of the speed in twenty years {100 * sv:.2f} % (itself known to {100 / math.sqrt(2 * n_):.0f} %);"
        f" 95 % interval {100 * sv * math.sqrt(n_ / chi[0]):.1f} to {100 * sv * math.sqrt(n_ / chi[1]):.1f} %")
    c = cautious()
    s1, s10 = c["one"], c["ten"]
    put(f"cautious case 3.5 %: energy {c['e']:.1f} %, long term {c['lt']:.2f}, year to year {c['iav']:.2f}, one"
        f" year {s1:.2f} ({100 * s1 / P50:.1f} %), P90 {p90(s1):.1f}, P99 {P50 - Z99 * s1:.1f}, ten-year P90"
        f" {p90(s10):.1f}; the base P90 is then passed with {100 * phi((P50 - p90(sig())) / s1):.0f} %")


def cautious() -> dict:
    """The generator's 3.5 % in the yearly part and in the reference period."""
    b = base()
    e = b["iav_w"] * IAV_CAUTIOUS / spread_v()
    row = S_WIND * rss(2.0, 100 * IAV_CAUTIOUS / math.sqrt(20))
    lt = rss(rss(*{**WIND, "long-term correction and period": row}.values()) / 100 * b["w"], b["s_p"], b["s_pl"])
    iw = e * b["w"]
    y = math.sqrt(iw ** 2 + b["ip"] ** 2 + 2 * b["r"] * iw * b["ip"])
    return {"e": 100 * e, "row": row, "lt": lt * b["ratio"], "iav": y * b["ratio"],
            "one": rss(lt, y) * b["ratio"], "ten": rss(lt, y / math.sqrt(10)) * b["ratio"]}


def years_below() -> None:
    b = base()
    lt, iav = b["lt"] * b["ratio"], b["iav"] * b["ratio"]
    lim = p90(rss(lt, iav))
    rng = np.random.default_rng(172)
    n = 400_000
    k1 = rng.binomial(15, .1, n)
    k2 = (P50 + lt * rng.standard_normal((n, 1)) + iav * rng.standard_normal((n, 15)) < lim).sum(axis=1)
    f1 = [100 * float((k1 == k).mean()) for k in range(6)] + [100 * float((k1 >= 6).mean())]
    f2 = [100 * float((k2 == k).mean()) for k in range(6)] + [100 * float((k2 >= 6).mean())]
    put(f"years under the one-year P90 in 15: independent {' '.join(f'{x:.1f}' for x in f1)};"
        f" shared {' '.join(f'{x:.1f}' for x in f2)}; means {k1.mean():.2f} {k2.mean():.2f}")
    csv("ch16r-years.csv", "k,ind,sh", [(k, f"{a:.1f}", f"{c:.1f}") for k, (a, c) in enumerate(zip(f1, f2))])
    for m in (-12, 0, 12):
        q = phi((lim - P50 - m) / iav)
        put(f"  true mean {P50 + m:.0f}: chance of a year under {lim:.0f} is {100 * q:.1f} %, so"
            f" {15 * q:.1f} years of 15")


    # the same fifteen years of weather for both plants, spread exactly iav
    e = np.random.default_rng(29).standard_normal(15)
    e = (e - e.mean()) / e.std(ddof=1)
    lo, hi = P50 - 12 + iav * e, P50 + 12 + iav * e
    csv("ch16r-projects.csv", "y,low,high", [(k + 1, f"{a:.1f}", f"{c:.1f}")
                                             for k, (a, c) in enumerate(zip(lo, hi))])
    put(f"  the two drawn projects: {int((lo < 276).sum())} and {int((hi < 276).sum())} years under 276;"
        f" lowest {lo.min():.0f} and {hi.min():.0f};"
        f" means {lo.mean():.1f} {hi.mean():.1f}, spread {lo.std(ddof=1):.1f} {hi.std(ddof=1):.1f}")


def digits() -> None:
    put(f"sigma 20 % smaller or larger: P90 {p90(.8 * sig()):.1f} and {p90(1.2 * sig()):.1f}")


def two_estimates() -> None:
    a, sa, c, sc = 295.0, 12.0, 288.0, 15.0
    for r in (0.0, .5, .8):
        v = np.array([[sa * sa, r * sa * sc], [r * sa * sc, sc * sc]])
        w = np.linalg.solve(v, np.ones(2))
        w /= w.sum()
        put(f"two estimates, r {r}: weights {w[0]:.2f} {w[1]:.2f}; {w @ [a, c]:.1f} +/-"
            f" {math.sqrt(w @ v @ w):.1f}")
    put(f"  gap 7 GWh = {7 / rss(sa, sc):.2f} sigma of the gap")
    b = base()
    parts = [.01 * b["w"], .003 * b["w"], S_LEVEL * .01 * b["pv"], .015 * b["pv"], .003 * b["mv"]]
    put(f"  model parts of the budget {rss(*parts):.2f} GWh; reviewer 5.91 away = {5.91 / rss(*parts):.1f}"
        f" sigma, {5.91 / rss(*parts) / math.sqrt(2):.1f} sigma of the gap of two models")


def months() -> None:
    from companion.ch12 import sources as s12
    ref, r = s13.reference(), src.base()["r"]
    m_ = r["month"]
    wy = np.array([[fc.farm_curve(np.clip(.012 + 1.0862 * ref["long"][y][m_ == m], 0, None)).sum()
                    for m in range(12)] for y in range(20)]) / 1e3
    wy *= r["w_av"].sum() / 1e3 / wy.sum(axis=1).mean()
    ms = np.asarray(s12.long_term()["monthly"])
    pm = np.array([r["pv_av"][m_ == m].sum() for m in range(12)]) / 1e3
    h = (wy + ms / ms.mean(axis=0) * pm) * base()["ratio"]
    mean, sd = h.mean(axis=0), h.std(axis=0, ddof=1)
    put("months at the POC, mean: " + " ".join(f"{x:.1f}" for x in mean))
    put("  sd in per cent: " + " ".join(f"{100 * s / m:.1f}" for s, m in zip(sd, mean)))
    ann = h.sum(axis=1)
    put(f"  year {ann.mean():.1f}, sd {ann.std(ddof=1):.2f}; sum of twelve P90s"
        f" {(mean - Z90 * sd).sum():.1f}, P90 of the year {ann.mean() - Z90 * ann.std(ddof=1):.1f}")
    csv("ch16r-months.csv", "m,mean,p90", [(k + 1, f"{a:.2f}", f"{a - Z90 * s:.2f}")
                                           for k, (a, s) in enumerate(zip(mean, sd))])
    debt, _, serv = loan(sig())
    cash = h * PRICE - OPEX / 12
    gap = np.clip(serv / 12 - cash, 0, None)
    put(f"  service {serv / 12:.0f} k u a month; cash of the mean month {cash.mean(axis=0).min():.0f}"
        f" to {cash.mean(axis=0).max():.0f}; months short {int((gap > 0).sum())} of 240;"
        f" largest yearly sum of gaps {gap.sum(axis=1).max():.0f} k u; six months {serv / 2:.0f}")
    csv("ch16r-cash.csv", "m,cash", [(k + 1, f"{c:.0f}") for k, c in enumerate(cash.mean(axis=0))])


# ------------------------------------------------------------- D: the budget
def drivers() -> None:
    it = rows_gwh()
    now = p90(sig())
    r = base()["ratio"]

    def total(ch: dict) -> float:
        return rss(*(ch.get(k, x) for k, x in it)) * r
    for k, x in sorted(it, key=lambda q: -q[1])[:7]:
        put(f"halve {k:40s} P90 {p90(total({k: x / 2})) - now:+.2f} GWh")
    b = base()
    second = {"wind: long-term correction and period": S_WIND * rss(1.5, 100 * IAV_V / math.sqrt(20)) / 100 * b["w"]}
    lidar = {"wind: mast to turbines": S_WIND * .8 / 100 * b["w"]}
    clean = {"PV: irradiance sensor and upkeep": S_LEVEL * rss(2.0, .5) / 100 * b["pv"]}
    d0 = loan(sig())[0]
    for name, ch in (("second mast year", second), ("lidar at the turbines", lidar),
                     ("clean station", clean), ("all three", {**second, **lidar, **clean})):
        s = total(ch)
        d, case, _ = loan(s)
        put(f"{name:22s}: sigma {s:.2f}, P90 {p90(s) - now:+.2f} GWh; debt {d - d0:+,.0f} k u ({case})")


def own_weather() -> None:
    """The error left when the model gets the weather of the year itself."""
    b = base()
    w = rss(S_WIND * rss(1, 1), S_WIND * 1.35, 1.0, .3, 2.0) / 100 * b["w"]
    p = rss(S_LEVEL * rss(2, 1), S_LEVEL, S_LEVEL, 1.5, .3) / 100 * b["pv"]
    e = .003 * b["mv"]
    u = rss(w, p, e) / b["mv"]
    put(f"  z of a healthy plant {.03 / u:.2f}, of a plant 5 % short {.02 / u:.2f}")
    put(f"model with the year's own weather: wind {w:.2f}, PV {p:.2f}, electrical {e:.2f} GWh ="
        f" {100 * u:.2f} %; a healthy plant falls under 97 % with probability {100 * phi(-.03 / u):.1f} %")
    sick = .05
    put(f"  a plant 5 % short is caught by 97 % with probability {100 * phi((sick - .03) / u):.0f} %")


def update() -> None:
    b = base()
    lt, y = b["lt"] * b["ratio"], b["iav"] * b["ratio"]
    csv("ch16r-update.csv", "n,long,one", [
        (n, f"{(1 / lt ** 2 + n / y ** 2) ** -.5:.3f}", f"{rss((1 / lt ** 2 + n / y ** 2) ** -.5, y):.3f}")
        for n in range(11)])
    for n in (0, 1, 2, 3, 5, 10):
        s = (1 / lt ** 2 + n / y ** 2) ** -.5
        put(f"after {n:2d} operating years: long term {s:.2f}, one-year sigma {rss(s, y):.2f},"
            f" P90 {p90(rss(s, y)):.1f}")
    m = (295.1 / lt ** 2 + 3 * 288 / y ** 2) / (1 / lt ** 2 + 3 / y ** 2)
    s3 = (1 / lt ** 2 + 3 / y ** 2) ** -.5
    put(f"  three years with mean 288: new P50 {m:.1f}, P90 {m - Z90 * rss(s3, y):.1f}")


# ---------------------------------------------------------------- E: the bank
def cash(e: float, price: float = PRICE, opex: float = OPEX) -> float:
    return e * price - opex


def loan(s: float, p50: float = P50, price: float = PRICE, cover: dict | None = None, opex: float = OPEX):
    """Debt, the case that sets it, and the yearly service (k u)."""
    c = cover or COVER
    e = {"P50": p50, "P90": p50 - Z90 * s, "P99": p50 - Z99 * s}
    d, case = yr.debt_size({k: cash(x, price, opex) for k, x in e.items()}, c, RATE, YEARS)
    return d, case, d / yr.annuity(RATE, YEARS)


def bank() -> None:
    s = sig()
    f = yr.annuity(RATE, YEARS)
    for k, z in (("P50", 0), ("P90", Z90), ("P99", Z99)):
        e = P50 - z * s
        put(f"{k}: {e:.2f} GWh, cash {cash(e):,.0f}, /{COVER[k]:.2f} = {cash(e) / COVER[k]:,.0f},"
            f" debt {cash(e) / COVER[k] * f:,.0f} k u")
    d, case, serv = loan(s)
    put(f"annuity {f:.4f}; debt {d:,.0f} k u ({case}); service {serv:,.0f}; cover of the P50"
        f" {cash(P50) / serv:.3f}")
    for p in (293.65, 291.65):
        put(f"  corrected P50 {p}: {loan(s, p)[0]:,.0f} k u ({loan(s, p)[0] - d:+,.0f})")
    e15 = P50 - 14 * AGE
    put(f"  year 15: P50 {e15:.2f}, cover {cash(e15) / serv:.2f}; P90 {p90(s, e15):.2f}, cover"
        f" {cash(p90(s, e15)) / serv:.2f}")
    e20 = (cash(P50) / 1.30 * 1.20 + OPEX) / PRICE
    s1 = (P50 - e20) / Z90
    s2 = (cash(P50) / 1.20 - cash(P50) / 1.05) / (Z90 * PRICE / 1.20 - Z99 * PRICE / 1.05)
    put(f"P90 takes over at sigma {s1:.2f} GWh ({100 * s1 / P50:.2f} %), P99 at {s2:.2f}"
        f" ({100 * s2 / P50:.1f} %)")
    csv("ch16r-debt.csv", "u,p50,p90,p99", [
        (f"{u:.2f}", *(f"{cash(P50 - z * u / 100 * P50) / COVER[k] * f / 1e3:.2f}"
                       for k, z in (("P50", 0), ("P90", Z90), ("P99", Z99)))) for u in np.arange(2, 10.01, .25)])
    put(f"one GWh of P90 is {PRICE / 1.20 * f:,.0f} k u of debt; most that a smaller sigma can add"
        f" {loan(0.0)[0] - d:,.0f} k u; one point of sigma beyond the switch costs"
        f" {Z90 * .01 * P50 * PRICE / 1.20 * f:,.0f} k u")
    for price in (60, 65, 70, 75):
        put(f"  price {price}: " + "  ".join(
            f"{r:.2f}: {loan(s, price=price, cover={**COVER, 'P90': r})[0] / 1e3:.1f} ({loan(s, price=price, cover={**COVER, 'P90': r})[1]})"
            for r in (1.15, 1.20, 1.30)))


def downside() -> None:
    s = sig()
    _, _, serv = loan(s)
    for name, c in (("P50", cash(P50)), ("P90", cash(p90(s))),
                    ("P50, price -10 %", cash(P50, 63)), ("P50, opex +15 %", cash(P50, opex=4600)),
                    ("P50, whole plant -2 %", cash(P50 * .98)),
                    ("P50, 5 GWh of curtailment unpaid", cash(P50 - 5)),
                    ("P90, price -10 %, opex +15 %", cash(p90(s), 63, 4600))):
        put(f"downside {name:30s} cash {c:,.0f}, cover {c / serv:.2f}")
    e_1 = (serv + OPEX) / PRICE
    put(f"  cover 1.00 needs {e_1:.1f} GWh = {(P50 - e_1) / s:.2f} sigma under the P50,"
        f" probability {100 * phi((e_1 - P50) / s):.2f} %")
    d = loan(s)[0]
    for name, inst in (("floating interest 6 -> 7 %", d / yr.annuity(.07, YEARS)), ("currency of the income -10 %", serv / .9)):
        put(f"  {name}: instalment {inst:,.0f}, cover of the P50 {cash(P50) / inst:.2f}")
    g = p90(s)
    m = s * (math.exp(-Z90 ** 2 / 2) / math.sqrt(2 * math.pi) - Z90 * .1)
    put(f"guarantee at {g:.1f} GWh: mean shortfall over all years {m:.3f} GWh, in the short years"
        f" {m / .1:.2f}; at 100 u/MWh {100 * m:.0f} k u a year; P99 year {100 * (Z99 - Z90) * s:,.0f} k u")
    r = src.base()["r"]

    def run(a: float, c: float) -> float:
        return float(plant_net(a * r["w_av"], c * r["pv_av"], 100.0, r["outage"])) - P50
    put(f"scenarios, hour by hour: wind availability 95 instead of 98.1 %: {run(95 / 98.1, 1):.2f} GWh;"
        f" soiling three times {run(1, (1 - 3 * .0143) / (1 - .0143)):.2f};"
        f" washing at 8 instead of 4 % {run(1, 1 - 1.349 / 108.36):.2f}")


def layouts() -> None:
    b, r = base(), src.base()["r"]
    k = 236.9 / 196.9
    v = s15.hourly_inputs()[1]
    lo, hi = 1.0, 1.4                           # faster wind that gives the ridge energy
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fc.farm_curve(v * mid).sum() < k * fc.farm_curve(v).sum() else (lo, mid)
    w1 = r["w_av"] * fc.farm_curve(v * lo) / np.maximum(fc.farm_curve(v), 1e-9)
    w1 = np.minimum(w1, 60 * .981)
    w1 *= k * r["w_av"].sum() / w1.sum()
    ridge = plant_net(w1, r["pv_av"], 100.0, r["outage"])
    flat = P50 + (k - 1) * b["w"] * b["ratio"]
    put(f"ridge W1: linear {flat:.1f}, hourly with the limit {ridge:.1f} GWh")
    s_r = rg.sensitivity("W1")
    put(f"sensitivity with the chapter 14 wake model: W2b {rg.sensitivity('W2b'):.2f}, W1 {s_r:.2f}"
        f" (faster wind on the ridge, more hours at rated power)")
    for name, scale, x, sv in (("W2b", 1.0, 1.35, S_WIND), ("W1", k, 7.64, s_r),
                               ("W1 with its own mast", k, 1.35, s_r), ("W1 with 1.82 all the same", k, 7.64, S_WIND)):
        parts = {**WIND, "mast to turbines": sv * x}
        for row in ("anemometer and mounting", "long-term correction and period"):
            parts[row] = WIND[row] * sv / S_WIND
        w = b["w"] * scale
        s_w, iw = rss(*parts.values()) / 100 * w, b["iav_w"] * sv / S_WIND * w
        s = math.sqrt(s_w ** 2 + b["s_p"] ** 2 + b["s_pl"] ** 2 + iw ** 2 + b["ip"] ** 2
                      + 2 * b["r"] * iw * b["ip"]) * b["ratio"]
        mid = P50 if scale == 1 else ridge
        d, case, _ = loan(s, mid)
        put(f"  {name:22s} P50 {mid:.1f} sigma {s:.1f} P90 {mid - Z90 * s:.1f} P99 {mid - Z99 * s:.1f};"
            f" debt {d:,.0f} ({case})")


def shift_and_pair() -> None:
    s = sig()
    ch = 1.646 / (1 - .86) * 1.0
    u = ch * .02
    put(f"battery S1: energy into it {ch:.2f} GWh, loss 1.65 +/- {u:.2f}; with 15 GWh {rss(s, u):.3f}"
        f" against {s:.3f}")
    b = base()
    lt, y = b["lt"] * b["ratio"], b["iav"] * b["ratio"]
    for r in (0, .5, .9):
        t = math.sqrt(2 * lt ** 2 + 2 * y ** 2 * (1 + r))
        put(f"two plants, years r {r}: sigma {100 * t / 2 / P50:.2f} %, P90 {2 * P50 - Z90 * t:.1f}"
            f" against twice {2 * p90(s):.1f}")
    for r in (0, .5, .9):
        t = math.sqrt(4 * lt ** 2 + 2 * y ** 2 * (1 + r))
        put(f"  shared long-term errors, years r {r}: {100 * t / 2 / P50:.2f} %")
    put(f"  same errors and same years in both: {100 * s / P50:.2f} %")


# --------------------------------------------------------- the Part III studio
def studio() -> None:
    al = math.log(6.71 / 6.30) / math.log(80 / 60)
    v110, bad = 6.71 * (110 / 80) ** al, 6.71 * (110 / 80) ** (1 / 7)
    v, v_rep = v110 * 6.67 / 6.90, bad * 6.90 / 6.67
    put(f"studio wind: shear {al:.3f}; 110 m {v110:.3f} (report {bad:.3f}); long term {v:.3f}"
        f" (report {v_rep:.3f})")
    s = 1.8

    def one(x):
        return 17.0 * (1 + s * (x / 7.0 - 1))
    put(f"  a turbine: {one(v_rep):.2f} in the report, {one(v):.2f} corrected")
    rep_w = 8 * one(v_rep) * (1 - .09)
    cor_gross = 7 * one(v)
    cor_w = cor_gross * (1 - .086) * .97 * .98
    ghi = 1988 * 1960 / 2000
    rep_p = 30 * 1988 * 1.12 * .82 / 1000
    cor_p = rep_p * (1 - S_YEAR * (1 - 1960 / 2000))
    put(f"  wind {rep_w:.1f} -> {cor_gross:.1f} -> {cor_w:.1f} GWh; sun {ghi:.0f} kWh/m2,"
        f" {rep_p:.1f} -> {cor_p:.1f} GWh")
    own = 0.01 * (cor_w + cor_p)
    p_rep, p_cor = rep_w + rep_p, cor_w + cor_p - own
    put(f"  P50 {p_rep:.1f} -> {p_cor:.1f} GWh (own use {own:.2f})")
    lt_w, y_w = rss(1.8 * 4.0, 3.0), 1.8 * 3.5
    lt_p, y_p = 3.1, 2.8
    a, c = lt_w / 100 * cor_w, lt_p / 100 * cor_p
    d, e = y_w / 100 * cor_w, y_p / 100 * cor_p
    s1, s0 = rss(a, c, d, e), rss(a, c)
    put(f"  long-term {lt_w:.2f} % and {lt_p} %: {a:.2f}, {c:.2f}; years {y_w:.1f} %: {d:.2f}, {e:.2f};"
        f" together {s0:.2f}, one year {s1:.2f} ({100 * s1 / p_cor:.1f} %)")
    rep90, cor90 = p_rep * (1 - 1.28 * .04), p_cor - 1.28 * s1
    f = yr.annuity(RATE, YEARS)
    put(f"  P90 report {rep90:.1f}, corrected one year {cor90:.1f}, long term {p_cor - 1.28 * s0:.1f};"
        f" report's P90 is reached with probability {100 * phi((p_cor - rep90) / s1):.1f} %")
    d_rep, d_cor = ((x * 70 - 2600) / 1.2 * f for x in (rep90, cor90))
    put(f"  debt {d_rep:,.0f} -> {d_cor:,.0f} k u; service {d_rep / f:,.0f}; cover of the true P50"
        f" {(p_cor * 70 - 2600) / (d_rep / f):.2f}, of the true P90 {(cor90 * 70 - 2600) / (d_rep / f):.2f}")
    # steps, one correction at a time, in the order of the table
    x = [("report", rep_w, rep_p)]
    w = 8 * 17.0 * (1 + s * (bad * 6.67 / 6.90 / 7 - 1)) * .91
    x.append(("year direction", w, rep_p))
    w = 8 * one(v) * .91
    x.append(("measured shear", w, rep_p))
    w = 7 * one(v) * .91
    x.append(("seven turbines", w, rep_p))
    x.append(("losses", cor_w, rep_p))
    x.append(("sun of the mean year", cor_w, cor_p))
    x.append(("own use", cor_w - own, cor_p))
    last = None
    for name, a_, b_ in x:
        put(f"  step {name:22s} {a_ + b_:.1f}" + (f" ({a_ + b_ - last:+.1f})" if last else ""))
        last = a_ + b_


STEPS = (known_sign, sensitivity, tables, slow_changes, shares, correlation, hybrid, monte_carlo, repeat,
         shapes, availability, p_values, horizon, years_below, digits, two_estimates, months, drivers,
         own_weather, update, bank, downside, layouts, shift_and_pair, studio)


def main() -> None:
    for step in STEPS:
        put(f"[{step.__name__}]")
        step()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
