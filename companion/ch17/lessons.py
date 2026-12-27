"""Chapter 17 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet GR-001.

    python -m companion.ch17.lessons

Writes expected/lessons.txt and diagrams/data/ch17-r-*.csv. The
first-draft programs stay as they were (other chapters import sources.py).
Synthetic loads A-284, network teaching values A-285, energy model 15.1.
"""
from __future__ import annotations

import cmath
import math
from collections import Counter

import numpy as np

from companion.ch15 import sources as s15
from companion.ch16 import sources as s16
from companion.ch17 import examples_e, examples_f, examples_g, sources as src
from companion.ch17.common import DATA, EXPECTED
from plantp import demand as dm

OUT: list[str] = []
N = src.NETWORK
R = N["r_ohm_km"] * N["line_km"]
X = N["x_ohm_km"] * N["line_km"]
S_SC, XR = N["s_sc_first"], 10.0  # grid at the 132 kV bus, as in chapter 7
EFF, E_BAT = 0.93, 40.0          # battery to load, energy in MWh
PRICE = 70.0                     # teaching price, units per MWh


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.4g}" if isinstance(v, (float, np.floating))
                              else str(v) for v in row) + "\n")


def load() -> np.ndarray:
    return src.regional()["total"]


def plant() -> np.ndarray:
    """Plant P at the connection point, MW, hours of import set to zero."""
    return np.clip(s15.plant_year()["net"], 0, None)


# ------------------------------------------------------------ formulas
def years_to(limit: float, now: float, growth: float) -> float:
    return math.log(limit / now) / math.log(1 + growth)


def curtailed(limit) -> tuple[int, float]:
    """Hours and GWh lost when the export may not exceed `limit` (MW,
    one number or one per hour)."""
    cut = np.clip(plant() - limit, 0, None)
    return int((cut > 0).sum()), float(cut.sum() / 1e3)


def quarter_load() -> np.ndarray:
    return src.regional_15min()


def curtailed_q(limit) -> tuple[float, float, np.ndarray]:
    """Hours, GWh lost and MW delivered on quarter-hours. The plant's
    hourly mean is taken as constant within the hour (assumption)."""
    gen = np.repeat(plant(), 4)
    out = np.minimum(gen, limit)
    cut = gen - out
    return float((cut > 0).sum()) / 4, float(cut.sum() / 4e3), out


def line_loss(mw: np.ndarray, hours: float) -> float:
    """MWh a year in the export line at power factor 1."""
    return float((R * (mw / N["v_kv"]) ** 2).sum() * hours)


def grid_z(s_sc: float = S_SC) -> complex:
    """Grid impedance, per unit on 100 MVA."""
    r = 100 / s_sc / math.hypot(1, XR)
    return complex(r, XR * r)


Z_LINE = complex(R, X) / (N["v_kv"] ** 2 / 100)


def ends(p: float, q: float, s_sc: float = S_SC) -> tuple[float, float]:
    """Exact voltages (per unit) at the regional substation and at the
    plant, in one circuit: a 1.0 pu source, the grid impedance, the line,
    and the plant sending p and q (MW, Mvar) at its own end."""
    zg, s, v = grid_z(s_sc), complex(p, q) / 100, 1 + 0j
    for _ in range(200):
        v = 1 + (zg + Z_LINE) * (s / v).conjugate()
    return abs(1 + zg * (s / v).conjugate()), abs(v)


def soc_needed(kw: float, hours: float) -> float:
    """Charge (per cent) that must be kept for a load, floor 10 %."""
    return 10 + 100 * kw * hours / 1000 / EFF / E_BAT


# ------------------------------------------------------------ register
REGISTER = [   # id, status, priority, kind, method, phase of the final proof
    ("REQ-001", "assumed", "must", "limit", "test", "commissioning"),
    ("REQ-002", "assumed", "must", "performance", "analysis", "operation"),
    ("REQ-003", "open", "must", "performance", "test", "commissioning"),
    ("REQ-004", "open", "must", "performance", "analysis", "commissioning"),
    ("REQ-005", "open", "must", "function", "test", "commissioning"),
    ("REQ-006", "assumed", "should", "function", "demonstration",
     "commissioning"),
    ("REQ-007", "assumed", "must", "function", "test", "commissioning"),
    ("REQ-008", "assumed", "must", "interface", "inspection",
     "commissioning"),
    ("REQ-009", "open", "should", "function", "analysis", "operation"),
    ("REQ-010", "open", "could", "quality", "analysis", "operation"),
    ("REQ-011", "open", "must", "limit", "inspection", "operation"),
    ("REQ-012", "open", "must", "limit", "test", "commissioning"),
]
FIRST_PROOF = {   # phase in which a first proof is possible
    "design": ("REQ-004", "REQ-012"),
    "procurement": ("REQ-001", "REQ-003", "REQ-005", "REQ-007"),
    "construction": ("REQ-008",),
    "commissioning": ("REQ-006",),
    "operation": ("REQ-002", "REQ-009", "REQ-010", "REQ-011"),
}

# the plant's own loads (A-284); the battery row follows chapter 19
OWN = [(n, c, kw, h) for n, c, kw, h in src.PLANT_LOADS if "battery" not in n]
BAT_PEAK, BAT_MWH = 320.0, 216.0 + 169.0 + 35.0    # tbl-ch19-aux
# idle battery, kW: mild day, coldest week (tbl-ch19-idle), coldest hour
BAT_MILD, BAT_WEEK, BAT_COLD = 7.0, 115.0, 223.0


def group_a() -> None:
    p, q = load(), src.regional_15min()
    hour, dow, month, t = src.calendar()
    m = dm.metrics(p)
    k = m["peak_at"]
    say("metrics", energy=m["energy"], mean=m["mean"], peak=m["peak"],
        low=m["min"], lf=m["load_factor"], day=k // 24 + 1, hour=hour[k],
        month=month[k] + 1, dow=dow[k], use_h=m["energy"] / m["peak"],
        lowday=int(p.argmin()) // 24 + 1, lowhour=hour[p.argmin()])
    j = int(q.argmax())
    say("quarter", peak=q.max(), at_day=j // 96 + 1, at=(j % 96) / 4,
        ratio=100 * (q.max() / p.max() - 1),
        hour_of_it=q[j // 4 * 4:j // 4 * 4 + 4].mean(),
        quarters=" ".join(f"{v:.1f}" for v in q[4 * k:4 * k + 4]))
    dc = dm.duration_curve(p)
    say("duration", h10=dc[9], h100=dc[99], h1000=dc[999], h4380=dc[4379],
        above40=int((p > 40).sum()), above45=int((p > 45).sum()))
    table("ch17-r-ldc.csv", "h,p", [(i, float(dc[min(i, 8759)]))
                                    for i in [0, 3, 10, 20, 40, 70, *range(100, 8761, 60)]])
    day0 = k // 24 * 24
    table("ch17-r-interval.csv", "h,q,m",
          [(i / 4, float(q[4 * day0 + min(i, 95)]), float(p[day0 + min(i, 95) // 4]))
           for i in range(4 * 11, 4 * 18 + 1)])
    c = src.regional()
    jul, jan = month == 6, month == 0
    g = plant()
    wd = dow < 5
    table("ch17-r-daily.csv", "h,jan,jul,gjul,gjan,wejul",
          [(h, *(float(s[(hour == h) & w].mean()) for s, w in
                 ((p, jan), (p, jul & wd), (g, jul), (g, jan), (p, jul & ~wd))))
           for h in range(24)])
    say("week", work=p[wd].mean(), weekend=p[~wd].mean(), peak_weekend=p[~wd].max(),
        jul17_work=p[jul & wd & (hour == 17)].mean(),
        jul17_weekend=p[jul & ~wd & (hour == 17)].mean(),
        more=" ".join(str(h) for h in range(24)
                      if g[(hour == h) & jul].mean() > p[(hour == h) & jul].mean()))
    say("night in July", load=p[jul & (hour < 5)].mean(), plant=g[jul & (hour < 5)].mean())
    say("daily", jul_max=max(p[(hour == h) & jul].mean() for h in range(24)),
        jul_at=max(range(24), key=lambda h: p[(hour == h) & jul].mean()),
        jan_max=max(p[(hour == h) & jan].mean() for h in range(24)),
        jan_at=max(range(24), key=lambda h: p[(hour == h) & jan].mean()),
        gjul12=g[(hour == 12) & jul].mean(), gjul20=g[(hour == 20) & jul].mean())
    say("months", gwh=" ".join(f"{p[month == i].sum() / 1e3:.1f}" for i in range(12)),
        peak=" ".join(f"{p[month == i].max():.1f}" for i in range(12)))
    parts = {n: c[n] for n in ("town", "pump", "industry")}
    cf, df = dm.diversity(parts.values())
    say("parts", **{n: v.max() for n, v in parts.items()},
        total=sum(v.max() for v in parts.values()), cf=cf, df=df,
        **{n + "_at_peak": v[k] for n, v in parts.items()},
        **{n + "_hour": hour[v.argmax()] for n, v in parts.items()},
        **{n + "_gwh": v.sum() / 1e3 for n, v in parts.items()})
    table("ch17-r-parts.csv", "h,town,pump,industry,total",
          [(h, *(float(v[day0 + h]) for v in (*parts.values(), p))) for h in range(24)])
    mva = m["peak"] / 0.92
    say("mva", s=mva, q=mva * math.sin(math.acos(.92)), two=100 * mva / 126,
        one=100 * mva / 63, s98=m["peak"] / .98, q98=m["peak"] * math.tan(math.acos(.98)))
    for gr in (.02, .035, .05):
        say(f"growth {gr}", peak10=m["peak"] * (1 + gr) ** 10,
            years_mw=years_to(63, m["peak"], gr), years_mva=years_to(63, mva, gr),
            years_pf98=years_to(63, m["peak"] / .98, gr), double=years_to(2, 1, gr))
    say("growth limit", rate=100 * ((63 / mva) ** .1 - 1))
    say("capacitor", mvar=m["peak"] * (math.tan(math.acos(.92)) - math.tan(math.acos(.98))))
    p10, q10 = p * 1.02 ** 10, q * 1.02 ** 10
    say("plant after ten years", low_h=p10.min(), low_q=q10.min(), cap=90 + q10.min(),
        up=(g - p10).max(), up_gwh=np.clip(g - p10, 0, None).sum() / 1e3)


def group_qc_model() -> None:
    bad, clean = examples_f.faulty_series(), load()
    a, b = examples_f.load_checks(clean), examples_f.load_checks(bad["series"])
    say("qc clean", **a)
    say("qc faulty", **b)
    say("qc meaning",
        total_clean=np.nansum(clean) / 1e3, total_bad=np.nansum(bad["series"]) / 1e3,
        week=clean[4000:4168].sum() / 1e3, week_extra=3 * clean[4000:4168].sum() / 1e3,
        spike_extra=9 * clean[2000], gap=clean[1000:1006].sum())
    raw = bad["series"]
    for name, i, n in (("gap", 980, 48), ("spike", 1978, 48), ("stuck", 2975, 72),
                       ("times", 3953, 96)):
        table(f"ch17-r-qc-{name}.csv", "h,p", [(j, float(raw[i + j])) for j in range(n)])
    hour, dow, month, t = src.calendar()
    x = examples_g.features(hour, dow, t)
    tr = month <= 7
    p = load()
    co = np.linalg.lstsq(x[tr], p[tr], rcond=None)[0]
    err = (x @ co - p)[~tr]
    say("model", base=co[0], cool=co[1], heat=co[2], work=co[3],
        rmse=float(np.sqrt((err ** 2).mean())), bias=err.mean(),
        rel=100 * float(np.sqrt((err ** 2).mean())) / p[~tr].mean())
    nop = p - src.regional()["pump"]
    say("model without pumps", cool=np.linalg.lstsq(x[tr], nop[tr], rcond=None)[0][1])
    summer = (hour >= 12) & (hour < 17)
    table("ch17-r-loadtemp.csv", "t,p,s",
          [(float(t[i]), float(p[i]), int(3 <= month[i] <= 8))
           for i in np.flatnonzero(summer)[::4]])


def hot_year(dt: float = 1.5) -> None:
    """The fitted model and the generator itself in a year dt hotter."""
    hour, dow, month, t = src.calendar()
    p, c = load(), src.regional()
    x, tr = examples_g.features(hour, dow, t), month <= 7
    co = np.linalg.lstsq(x[tr], p[tr], rcond=None)[0]
    hot = x.copy()
    hot[:, 1] = np.clip(t + dt - 24, 0, None)
    hot[:, 2] = np.clip(12 - t - dt, 0, None)
    say("hot year, model", peak=(x @ co).max(), peak_hot=(hot @ co).max(),
        gwh=(x @ co).sum() / 1e3, gwh_hot=(hot @ co).sum() / 1e3)
    base = 14 + 5 * src._bump(hour, 8, 1.5) + 9 * src._bump(hour, 20, 2.0)

    def town(temp):
        return base + .9 * np.clip(temp - 24, 0, None) + .5 * np.clip(12 - temp, 0, None)
    noise = c["town"] / town(t)
    q = town(t + dt) * noise + c["pump"] + c["industry"]
    say("hot year, generator", peak=p.max(), peak_hot=q.max(), gwh=p.sum() / 1e3,
        gwh_hot=q.sum() / 1e3)
    parts = [c[k] / noise for k in ("town", "pump", "industry")]
    say("without noise", peaks=sum(v.max() for v in parts), peak=sum(parts).max(),
        cf=sum(parts).max() / sum(v.max() for v in parts))


def own_hourly() -> np.ndarray:
    """The plant's own loads without battery, MW by hour."""
    return sum(src.plant_loads_hourly().values()) - .120


def worst_day() -> float:
    """Energy (MWh) an idle battery needs in the worst 24 hours in a row,
    from the hourly model of chapter 19."""
    from companion.ch19.lessons import idle
    s = idle()
    return np.convolve(np.r_[s, s[:23]], np.ones(24), "valid").max() / 1000


def group_own() -> None:
    tot = own_hourly()
    mwh = {n: kw * h * 365 / 1000 for n, _, kw, h in OWN}
    aux, cfg = s15.plant_year()["aux"].sum(), s15.ModelConfig()
    turb = mwh["turbine auxiliaries (12 WTGs, mean)"]
    say("own rows", **{n.split(" (")[0].replace(" ", "_"): v for n, v in mwh.items()})
    say("own total", without=tot.sum(), battery=BAT_MWH, with_battery=tot.sum() + BAT_MWH,
        peak=1000 * tot.max(), peak_battery=1000 * tot.max() + BAT_PEAK,
        night=45 + 20 + 15 + 230 + 60 + 25)
    say("own compare", model=aux, turbines_model=cfg.aux_wind_mw * 8760,
        rest_model=aux - cfg.aux_wind_mw * 8760, turbines=turb, rest=tot.sum() - turb,
        gap=tot.sum() - aux, gap_pct=(tot.sum() - aux) / 2951.4)
    # with the battery the gap is the same: the 86 % round trip of chapter 19
    # already holds the 420 MWh of its own use
    g = s15.plant_year()["mv"]               # units' output, before own use
    say("own import", covered=np.minimum(tot, g).sum(), imported=np.clip(tot - g, 0, None).sum(),
        hours=int((tot > g).sum()), peak=1000 * np.clip(tot - g, 0, None).max())
    y = s15.plant_year()
    say("model import", mwh=-y["net"][y["net"] < 0].sum(), hours=int((y["net"] < 0).sum()))
    sub = 1000 * tot.max() - 230
    for kw in (sub, sub + BAT_PEAK):
        say("aux transformer", kw=kw, kva=kw * 1.25 / .9)
    crit = 45 + 20 + 15
    say("critical", none=crit, mild=crit + BAT_MILD, week=crit + BAT_WEEK, cold=crit + BAT_COLD)
    for kw in (87, 195, 300):
        say(f"critical {kw} kW", **{f"h{s}": dm.critical_hours(kw / 1000, E_BAT, 20, s / 100)
                                    for s in (90, 50, 20)}, soc24=soc_needed(kw, 24))

    w = worst_day()
    say("worst 24 h", battery=w, station=crit * 24 / 1000, total=w + crit * 24 / 1000,
        hour_times_24=.3 * 24, floor=.1 * E_BAT + w / EFF)


def group_b() -> None:
    p, g = load(), plant()
    f = g - p
    up = np.clip(f, 0, None)
    say("net", up_h=int((f > 0).sum()), up=up.sum() / 1e3, local=np.minimum(g, p).sum() / 1e3,
        gen=g.sum() / 1e3, down=np.clip(-f, 0, None).sum() / 1e3, load=p.sum() / 1e3,
        largest=f.max(), at_load=p[f.argmax()], at_gen=g[f.argmax()], lowest=f.min(),
        share_plant=100 * np.minimum(g, p).sum() / g.sum(),
        share_load=100 * np.minimum(g, p).sum() / p.sum(), balance=(g.sum() - p.sum()) / 1e3)
    gap, best = 0, 0
    for v in g < p:
        gap = gap + 1 if v else 0
        best = max(best, gap)
    say("not covered", longest=best, calm=int((g < 5).sum()),
        at_peak=g[p.argmax()], top100=np.minimum(g, p)[np.argsort(p)[-100:]].mean(),
        top100_min=g[np.argsort(p)[-100:]].min())
    fd = np.sort(f)[::-1]
    table("ch17-r-netflow.csv", "h,f", [(i, float(fd[min(i, 8759)])) for i in range(0, 8761, 40)])
    q = quarter_load()
    say("quarter-hour minimum", low=q.min(), hour_low=p.min(), day=q.argmin() // 96 + 1,
        up=(np.repeat(g, 4) - q).max(), bound90=90 + q.min(), bound90_h=90 + p.min())
    for lim in (50, 60, 90):
        h, e, _ = curtailed_q(lim + q)
        hs, es, _ = curtailed_q(lim + q.min())
        say(f"upstream {lim}", hours=h, gwh=e, static=lim + q.min(), static_h=hs, static_gwh=es,
            saved=es - e, value=(es - e) * 1000 * PRICE)
    late = np.minimum(np.repeat(g, 4), 60 + np.repeat(p, 4)) - q
    say("moving cap from hourly means", quarters_over_60=int((late > 60 + 1e-9).sum()))
    d0 = min(range(0, 358), key=lambda d: -np.clip(g[24 * d:24 * d + 96] - 50 - p[24 * d:24 * d + 96],
                                                   0, None).sum())
    days = [(float(g[k]), float(50 + p[k])) for k in range(24 * d0, 24 * d0 + 96)]
    fixed = 50 + q.min()
    table("ch17-r-dynamic.csv", "h,g,dyn,u",
          [(i, a, b, max(float(fixed), min(a, b))) for i, (a, b) in enumerate(days)])
    say("dynamic days", first=d0 + 1)


def group_b2() -> None:
    q = 100 * math.tan(math.acos(.95))
    say("line", R=R, X=X, s95=100 / .95, i95=100e3 / .95 / math.sqrt(3) / 132,
        load95=100 / .95 / 1.4, x_pu=X / 174.24, i132=100e3 / math.sqrt(3) / 132,
        i33=100e3 / math.sqrt(3) / 33)
    for s_sc in (N["s_sc_first"], N["s_sc_min"], N["s_sc_max"]):
        for qq in (0, q, -q):
            a, b = ends(100, qq, s_sc)
            say(f"voltage S_sc {s_sc:.0f} Q {qq:.1f}", line=100 * (b - a), bus=100 * (a - 1),
                plant=100 * (b - 1), line_formula=float(dm.voltage_rise(100, qq, R, X, 132)))
        z = abs(grid_z(s_sc) + Z_LINE)
        say(f"fault level {s_sc:.0f}", scr=s_sc / 100, scr110=s_sc / 110, plant_end=100 / z,
            scr_plant=1 / z, dv_formula=100 * q / s_sc)
    p, g = load(), plant() / 100
    big = [(s, float((g * s - p).max())) for s in np.arange(60, 160, .1)]
    host = max(s for s, v in big if v <= 90)
    say("hosting", upstream=host, bound=90 + p.min(), thermal=140 * .95, thermal1=140,
        voltage=1.1 / 100 * 132 ** 2 / R,
        **{f"voltage95_at_{k}": k / 100 * 132 ** 2 / (R + X * math.tan(math.acos(.95)))
           for k in (1.0, 1.1, 2.0)})
    table("ch17-r-hosting.csv", "s,f,b", [(s, v, float(s - p.min())) for s, v in big[::50]])


def group_boundary() -> None:
    p = plant()
    loss = R * (p / 132) ** 2
    say("line loss", full=R * (100 / 132) ** 2, full95=R * (100 / .95 / 132) ** 2,
        half=R * (50 / 132) ** 2, year=loss.sum(), pct=100 * loss.sum() / p.sum(),
        value=loss.sum() * PRICE, mean=loss.mean(), at_mean=R * (p.mean() / 132) ** 2,
        year95=loss.sum() / .95 ** 2, mean_p=p.mean())
    cells = Counter(c for r in examples_e.MATRIX.values() for c in r.split())
    say("matrix", assets=len(examples_e.MATRIX), **{str(k): v for k, v in cells.items()})
    line, bay, sub, up = 3.18, 1.80, 9.50, 14.0 * 100 / 160
    say("cost", own=line + sub, shallow=line + sub + bay, share=up, deep=line + sub + bay + up,
        **{k: 1000 * v / 110 for k, v in (("own_mw", line + sub), ("shallow_mw", line + sub + bay),
                                          ("deep_mw", line + sub + bay + up))})


def group_c() -> None:
    say("first proof", **{k: len(v) for k, v in FIRST_PROOF.items()})
    for i, n in ((1, "status"), (2, "priority"), (3, "kind"), (4, "method"), (5, "final")):
        say(f"register {n}", **Counter(r[i] for r in REGISTER))
    requirement_002()
    y = s15.plant_year()
    now = np.clip(y["poc"] - 100, 0, None) * ~y["outage"]
    say("cap 100 today", hours=int((now > 0).sum()), mwh=now.sum(), mean_cut=now[now > 0].mean())
    for lim in (85, 90):
        cut = np.clip(y["poc"] - lim, 0, None) * ~y["outage"]
        say(f"limit {lim}", hours=int((cut > 0).sum()), total=cut.sum(), extra=cut.sum() - now.sum(),
            value=(cut.sum() - now.sum()) * PRICE,
            share=100 * (cut.sum() - now.sum()) / 295140)
    f, g = src.factory(), plant()
    used = np.minimum(f, g)
    hour = np.arange(8760) % 24
    say("factory", gwh=f.sum() / 1e3, peak=f.max(), lf=f.mean() / f.max(), covered=used.sum() / 1e3,
        share=100 * used.sum() / f.sum(), imports=(f - used).sum() / 1e3,
        surplus=(g - used).sum() / 1e3, full_h=int((g >= f).sum()),
        ratio=g.sum() / f.sum(), import_peak=(f - used).max())
    table("ch17-r-factory.csv", "h,f,g,u", [(h, *(float(v[hour == h].mean()) for v in (f, g, used)))
                                           for h in range(24)])


def phi(z: float) -> float:
    """Normal distribution function."""
    return .5 * math.erfc(-z / math.sqrt(2))


def model_error() -> float:
    """Relative standard uncertainty of the model once the year's own
    weather is used: the parts of chapter 16's budget that remain
    (instruments, extrapolation, wakes, power curve, PV model, losses)."""
    b, k = s16.base(), s16.SENS
    wind = math.sqrt((k * .010) ** 2 * 2 + (k * .0135) ** 2 + .010 ** 2 + .003 ** 2 + .020 ** 2)
    pv = math.sqrt(.020 ** 2 + 3 * .010 ** 2 + .015 ** 2 + .003 ** 2)
    mv = b["w"] + b["pv"]
    return math.sqrt((wind * b["w"]) ** 2 + (pv * b["pv"]) ** 2 + (.003 * mv) ** 2) / mv


def requirement_002() -> None:
    u = model_error()
    say("REQ-002", model_error=100 * u, **{f"healthy_fails_at_{k}": 100 * phi(-(100 - k) / 100 / u)
                                           for k in (97, 96, 95)})
    b = s16.base()
    aging = .005 * b["pv"] / (b["w"] + b["pv"])
    say("years below the P50", without_ageing=10,
        with_ageing=sum(phi(aging * k / math.hypot(.040, .032)) for k in range(20)))


def group_project() -> None:
    """Sheet GR-001: a rehearsal reply of the grid operator."""
    q = quarter_load()
    for name, lim in (("fixed", 60 + q.min()), ("moving", 60 + q)):
        h, e, out = curtailed_q(lim)
        loss = line_loss(out, .25)
        say(f"GR-001 {name}", cap=60 + q.min(), hours=h, gwh=e, value=e * 1000 * PRICE, line=loss,
            at_bay=295.14 - e - loss / 1e3)


def main() -> None:
    for step in (group_a, group_qc_model, hot_year, group_own, group_b, group_b2, group_boundary,
                 group_c, group_project):
        step()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
