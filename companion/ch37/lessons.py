"""Chapter 37 (rewrite of 2026-12): every number of the lessons.

    python -m companion.ch37.lessons

Writes expected/lessons.txt and diagrams/data/ch37-r-*.csv. The first-draft
programs stay as they were (chapter 51, Appendices G and I use them).

The practice year is synthetic. Its weather is the mean year of model 15.1,
so the expected energy is chapter 15's 295.14 GWh. The "plant" is NOT the
model times noise only: it has its own electrical losses (chapter 25, curve
measured at the tower base), its own auxiliary use (chapter 17), an outage
log drawn from chapter 11's failure table, and six planted events. The
random part of the model error is still ours (A-409), so nothing here says
how good model 15.1 is.
"""
from __future__ import annotations

import datetime as dt
import math
from functools import lru_cache

import numpy as np
from scipy import stats

from companion.ch15 import sources as s15
from companion.ch24 import lessons as l24
from companion.ch37.common import DATA, EXPECTED
from plantp import performance as pf

OUT: list[str] = []
PRICE = 70.0                               # u/MWh, contract price of the book
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
OWN_MW = (3.48e3 - 0.0) / 8760             # own use, full load list of chapter 17
RATED_DC = 60.06


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.5g}" if isinstance(v, (float, np.floating))
                              else str(v) for v in row) + "\n")


def date(day: int) -> str:
    """Day 0 is 1 January of the practice year."""
    return (dt.date(2023, 1, 1) + dt.timedelta(days=int(day))).strftime("%d %b")


def ar1(n: int, tau: float, sd: float, rng) -> np.ndarray:
    a = math.exp(-1 / tau)
    x = np.empty(n)
    x[0] = rng.normal()
    e = rng.normal(size=n) * math.sqrt(1 - a * a)
    for i in range(1, n):
        x[i] = a * x[i - 1] + e[i]
    return sd * x


# ------------------------------------------------------------- outage log
# chapter 11, table of one turbine: system, failures a year, hours a stop
SYSTEMS = [("control", .80, 12), ("pitch", .50, 24), ("converter", .40, 36),
           ("generator", .10, 240), ("blade", .05, 480), ("gearbox", .05, 1440),
           ("hydraulic", .30, 24), ("yaw", .20, 24)]
SERVICE_H = 48                             # planned service, hours a turbine a year


def draw_log(rng, turbines: int = 12) -> list[tuple]:
    """Forced outages of one year: (turbine, start, end, system, wait hours).
    Counts are Poisson, durations lognormal (sigma 0.7) about the mean."""
    rows = []
    for t in range(turbines):
        for s, (_, f, d) in enumerate(SYSTEMS):
            for _ in range(rng.poisson(f)):
                h = d * math.exp(rng.normal(-0.245, 0.7))
                a = rng.uniform(0, 8760)
                b = min(a + h, 8760.0)
                rows.append((t, a, b, s, (b - a) * rng.beta(7, 3)))
    return sorted(rows, key=lambda r: r[1])


LOG_SEED, YEAR_SEED = 3755, 3701


@lru_cache(maxsize=1)
def log() -> list[tuple]:
    return draw_log(np.random.default_rng(LOG_SEED))


@lru_cache(maxsize=1)
def service_log() -> list[tuple]:
    """Yearly service: 48 h each, one turbine after another from 1 June."""
    return [(t, 24.0 * (151 + 2 * t) + 7, 24.0 * (151 + 2 * t) + 7 + SERVICE_H) for t in range(12)]


def down_matrix(rows) -> np.ndarray:
    """Share of each hour that each turbine was down, 12 x 8760."""
    d = np.zeros((12, 8760))
    h = np.arange(8760)
    for t, a, b, *_ in rows:
        d[t] = np.maximum(d[t], np.clip(np.minimum(h + 1, b) - np.maximum(h, a), 0, 1))
    return d


# --------------------------------------------------------- practice year
APR, B07, AUG_CAP, OCT = (90, 120), (160, 169), 80.0, (285, 304)
T07_FROM = 181                              # 1 July
B04 = .034                                  # block 4 is weaker by this share all year


@lru_cache(maxsize=1)
def year() -> dict:
    r = s15.plant_year()
    cfg = s15.ModelConfig()
    rng = np.random.default_rng(YEAR_SEED)
    day = np.arange(8760) // 24
    month = r["month"]
    exp_w, exp_pv, exp_net = r["w_av"], r["pv_av"], r["net"]
    # --- plant, wind side: terminals at the tower base
    # The weather's energy is the model's (no bias in the wind itself): the random
    # hourly error is scaled so that the year adds up to w_lt with 5 MW as a ceiling.
    err = np.exp(ar1(8760, 30.0, 0.05, rng))
    lo, hi = 0.8, 1.3
    for _ in range(40):
        g = (lo + hi) / 2
        pot_true = np.minimum(r["w_lt"] / 12 * err * g, 5.0)
        lo, hi = (g, hi) if pot_true.sum() < r["w_lt"].sum() / 12 else (lo, g)
    down = np.maximum(down_matrix(log()), down_matrix(service_log()))
    per = pot_true[None, :] * (1 - down)
    slow = np.where((day >= T07_FROM) & (pot_true < 4.75), 0.95, 1.0)
    per = per.copy()
    per[6] = per[6] * slow
    w_term = per.sum(axis=0)
    w_unit_loss = sum(.007 + .050 * (per[t] / 5.5) ** 2 for t in range(12))
    w_cable = 0.570e3 * w_term ** 2 / (exp_w ** 2).sum()         # chapter 24: 570 MWh
    w_feed = w_term - w_unit_loss - w_cable
    # --- plant, solar side
    soil = np.full(365, cfg.soiling)
    n = APR[1] - APR[0]
    soil[APR[0]:APR[1]] = cfg.soiling + 0.0021 * np.arange(1, n + 1)
    clean = r["pv_deg"] / (1 - cfg.soiling)
    b07 = (day >= B07[0]) & (day < B07[1])
    pv_err = np.exp(np.repeat(ar1(365, 1.0, 0.012, rng), 24))
    pv_term = np.minimum(clean * (1 - soil[day]) * 0.995 * pv_err, 49.0) * np.where(b07, .9, 1.) * (1 - B04 / 10)
    pv_loss = 10 * .0045 + .045 * pv_term ** 2 / 10 / 5.5 ** 2 + 0.09e3 * pv_term ** 2 / (exp_pv ** 2).sum()
    pv_feed = pv_term - pv_loss
    # --- 33 kV bus to the connection point
    mv = w_feed + pv_feed
    a, b = w_feed * 2 / 3 + pv_feed * .3, w_feed / 3 + pv_feed * .7
    main = 2 * .042 + .290 * ((a / 63) ** 2 + (b / 63) ** 2)
    line = .847 * (np.clip(mv, 0, None) / 132) ** 2
    poc = mv - main - line - OWN_MW
    cap = np.full(8760, 100.0)
    aug = [d for d in range(212, 243)]
    top = sorted(aug, key=lambda d: -np.clip(poc[24 * d:24 * d + 24] - AUG_CAP, 0, None).sum())[:4]
    hours = np.array([24 * d + h for d in sorted(top) for h in range(8, 18)])
    cap[hours] = AUG_CAP
    net = np.minimum(poc, cap)
    net = np.where(r["outage"], np.minimum(net, 0.0), net)
    # --- irradiance on the plane of array and its two sensors
    poa = r["pv_stc"] / RATED_DC                                  # kW/m2
    s1 = poa * np.exp(np.repeat(rng.normal(0, .004, 365), 24))
    bad = (day >= OCT[0]) & (day < OCT[1])
    s1 = np.where(bad, s1 * 0.92, s1)
    s2 = poa * np.exp(np.repeat(rng.normal(0, .006, 365), 24))
    return dict(day=day, month=month, exp_w=exp_w, exp_pv=exp_pv, exp_net=exp_net, model=r,
                pot_true=pot_true, per=per, down=down, w_term=w_term, w_feed=w_feed,
                pv_term=pv_term, pv_feed=pv_feed, mv=mv, poc=poc, net=net, cap=cap, cap_hours=hours,
                poa=poa, s1=s1, s2=s2, soil=soil, b07=b07, bad=bad, clean=clean, pv_err=pv_err,
                unit_loss=w_unit_loss, w_cable=w_cable, pv_loss=pv_loss, main=main, line=line,
                outage=r["outage"])


def msum(x, y) -> np.ndarray:
    return np.bincount(y["month"], weights=x, minlength=12)


def indicators() -> None:
    y = year()
    say("year", expected=y["exp_net"].sum() / 1e3, measured=y["net"].sum() / 1e3,
        ratio=y["net"].sum() / y["exp_net"].sum(), gap=(y["exp_net"].sum() - y["net"].sum()) / 1e3)
    say("feeders", exp_w=y["exp_w"].sum() / 1e3, w=y["w_feed"].sum() / 1e3, exp_pv=y["exp_pv"].sum() / 1e3,
        pv=y["pv_feed"].sum() / 1e3, rw=y["w_feed"].sum() / y["exp_w"].sum(), rpv=y["pv_feed"].sum() / y["exp_pv"].sum())
    h = y["s1"].sum()
    seen_ = msum(y["exp_net"], y).sum() - (y["exp_pv"] * (1 - y["s1"] / np.where(y["poa"] > 0, y["poa"], 1)))[y["bad"]].sum() * .965
    say("october hides", exp=seen_ / 1e3, ratio=y["net"].sum() / seen_, hidden=(y["exp_net"].sum() - seen_) / 1e3)
    say("solar", h_sensor=h, h_true=y["poa"].sum(), yf=y["pv_feed"].sum() / RATED_DC, pr=y["pv_feed"].sum() / RATED_DC / h,
        cf_ac=y["pv_feed"].sum() / 50 / 8760, cf_dc=y["pv_feed"].sum() / RATED_DC / 8760, cf_wind=y["w_feed"].sum() / 60 / 8760)
    h2 = np.where(y["bad"], y["s2"], y["s1"]).sum()                # October from the second sensor
    say("solar, october repaired", h=h2, pr=y["pv_feed"].sum() / RATED_DC / h2)
    pr = msum(y["pv_feed"], y) / RATED_DC / msum(y["s1"], y)
    pr2 = msum(y["pv_feed"], y) / RATED_DC / msum(y["s2"], y)
    prm = msum(y["exp_pv"], y) / RATED_DC / msum(y["poa"], y)
    rw, rp = msum(y["w_feed"], y) / msum(y["exp_w"], y), msum(y["pv_feed"], y) / msum(y["exp_pv"], y)
    rn = msum(y["net"], y) / msum(y["exp_net"], y)
    h_, v, wd, p, t, month = s15.hourly_inputs()
    from companion.ch10 import pvyear10
    tc = np.asarray(pvyear10.strings()["t_cell"]) if "t_cell" in pvyear10.strings() else t + 27 * y["poa"]
    tw = msum(tc * y["poa"], y) / msum(y["poa"], y)
    for k in range(12):
        say(f"month {MONTHS[k]}", exp=msum(y["exp_net"], y)[k] / 1e3, net=msum(y["net"], y)[k] / 1e3, r=rn[k], rw=rw[k], rpv=rp[k],
            pr=pr[k], pr2=pr2[k], pr_model=prm[k], pr25=pr[k] / (1 - .0035 * (tw[k] - 25)), tcell=tw[k], H=msum(y["s1"], y)[k], Epv=msum(y["pv_feed"], y)[k])
    x = np.arange(12) / 12
    pr25_2 = pr2 / (1 - .0035 * (tw - 25))
    say("one-year line", slope_raw=100 * np.polyfit(x[:7], pr2[:7], 1)[0], slope_jan_jul=100 * np.polyfit(x[:7], pr25_2[:7], 1)[0],
        slope_year=100 * np.polyfit(x, pr25_2, 1)[0], slope_jul_dec=100 * np.polyfit(x[6:], pr25_2[6:], 1)[0])
    table("ch37-r-months.csv", "m,r,rw,rpv,pr,prm,prb", zip(range(1, 13), rn, rw, rp, pr, prm, pr2))


def close() -> None:
    """The year's gap, item by item (at the connection point, by re-running
    the plant with one cause removed at a time)."""
    y, m = year(), year()["model"]
    e = lambda x: float(np.sum(x)) / 1e3
    d_soil = e(y["clean"] * (y["soil"][y["day"]] - .0143) * .995 * y["pv_err"])
    d_b07 = e(np.where(y["b07"], y["pv_term"] / .9 * .1, 0))
    d_b04 = e(y["pv_term"]) / (1 - B04 / 10) * B04 / 10
    pot07 = y["pot_true"]
    d_t07 = e(np.where((y["day"] >= T07_FROM) & (pot07 < 4.75), .05 * pot07 * (1 - y["down"][6]), 0))
    d_cap = e(np.where(y["cap"] < 100, np.clip(y["poc"] - y["cap"], 0, None), 0) * ~y["outage"])
    d_cap100 = e(np.where(y["cap"] == 100, np.clip(y["poc"] - 100, 0, None), 0) * ~y["outage"])
    lost = (y["down"] * y["pot_true"]).sum() / 1e3
    allow = e(y["model"]["w_lt"]) * (1 - .981)
    elec = e(y["unit_loss"] + y["w_cable"] + y["pv_loss"] + y["main"] + y["line"])
    say("close", soil=d_soil, b04=d_b04, b07=d_b07, t07=d_t07, cap80=d_cap, cap100=d_cap100, model_cap=e(m["curtailed"]),
        wind_out=lost, wind_allow=allow, elec=elec, elec_model=e(m["el_loss"]), own=OWN_MW * 8.76, own_model=e(m["aux"]),
        cable=e(y["w_cable"]), unit_w=e(y["unit_loss"]), pv_part=e(y["pv_loss"]), main=e(y["main"]), line=e(y["line"]),
        grid=e(np.where(y["outage"], y["poc"].clip(0, 100), 0)), pv_noise=e(y["clean"] * (y["pv_err"] - 1)), pv_back=e(y["clean"]) * .005)
    items = dict(soil=d_soil, b04=d_b04, t07=d_t07, cap=d_cap + d_cap100 - e(m["curtailed"]), stops=lost + d_b07 - allow - e(y["clean"]) * .005,
                 loss=elec - e(m["el_loss"]), own=OWN_MW * 8.76 - e(m["aux"]), noise=-e(y["clean"] * (y["pv_err"] - 1)))
    gap = e(y["exp_net"]) - e(y["net"])
    say("bridge", **items, sum=sum(items.values()), gap=gap, rest=gap - sum(items.values()), model_part=(items["loss"] + items["own"]) / gap,
        corrected=e(y["exp_net"]) - items["loss"] - items["own"], ratio=e(y["net"]) / (e(y["exp_net"]) - items["loss"] - items["own"]))


def by_hand() -> None:
    """The lines as a reader of the data would find them (not from the
    planted sizes): neighbours, residuals, the log and other chapters."""
    y, m = year(), year()["model"]
    e = lambda x: float(np.sum(x)) / 1e3
    p = y["pot_true"]
    # T12: the log's hours times what the other turbines gave meanwhile
    t, a, b, *_ = max(log(), key=lambda r: r[2] - r[1])
    d = down_matrix([(t, a, b)])[t]
    oth = np.median(y["per"][[i for i in range(12) if i not in (t, 6)]], axis=0)
    for name, m0 in (("October", 9), ("November", 10)):
        k = (y["month"] == m0) & (d > 0)
        say(f"T12 {name}", hours=d[k].sum(), mean=(d * oth)[k].sum() / d[k].sum(), mwh=(d * oth)[k].sum(), share=(d * p)[k].sum() / y["exp_w"][y["month"] == m0].sum())
    t12 = e(d * oth)
    dn = down_matrix(log())
    say("T12 line", mwh=1e3 * t12, model=1e3 * e(d * p), others=1e3 * e(dn * p) - 1e3 * e(d * p))
    for m0 in range(12):
        k = y["month"] == m0
        say(f"stops {MONTHS[m0]}", hours=dn[:, k].sum(), forced=e((dn * p)[:, k]), service=e((y["down"] * p)[:, k]) - e((dn * p)[:, k]), share=(y["down"] * p)[:, k].sum() / (12 * p[k].sum()),
            drawn=12 * p[k].sum() / m["w_lt"][k].sum() - 1)
    t4 = max((q for q in log() if q[0] == 3), key=lambda q: q[2] - q[1])
    say("T04 long stop", start=date(t4[1] // 24), hours=t4[2] - t4[1], system=SYSTEMS[t4[3]][0])
    # April: the running residual times the energy expected with the sensor
    r, ref = residual()
    day = lambda x: x.reshape(365, 24).sum(axis=1)
    exp_s = day(y["exp_pv"]) * day(y["s1"]) / day(y["poa"])
    A = slice(*APR)
    est = -float((r[A] * exp_s[A]).sum()) * ref / 1e3
    say("April line", exp=exp_s[A].sum(), ref=ref, healthy=ref * exp_s[A].sum(), got=day(y["pv_feed"])[A].sum(), lost=1e3 * est,
        mean=float(r[A][seen()[A]].mean()), weighted=-1e3 * est / (ref * exp_s[A].sum()))
    # B07: nine blocks for nine days
    k = y["b07"]
    b7 = e(y["pv_feed"][k]) / 9
    v = blocks()
    b4 = float(np.median(v) - v[3]) * RATED_DC / 10 / 1e3
    say("B07 line", nine=1e3 * e(y["pv_feed"][k]), one=1e3 * b7)
    c = np.where(y["cap"] < 100, np.clip(np.minimum(y["poc"], 100) - y["cap"], 0, None), 0) * ~y["outage"]
    c100 = e(np.clip(y["poc"] - 100, 0, None) * ~y["outage"])
    cap = e(c) + c100 - e(m["curtailed"])
    say("cap line", order=1e3 * e(c), contract=1e3 * c100, model=1e3 * e(m["curtailed"]), line=1e3 * cap)
    stops = e(y["down"] * p) + b7
    allow = e(m["w_lt"]) * .019 + e(y["clean"]) * .005
    # chapters 24 and 25, for the energy of a year without block 4's weakness
    k4 = 1 - B04 / 10
    pv_h = 10 * .0045 + (y["pv_loss"] - 10 * .0045) / k4 ** 2
    extra = y["pv_term"] / k4 - pv_h - y["pv_feed"]
    a_, b_, mv_ = y["w_feed"] * 2 / 3 + (y["pv_feed"] + extra) * .3, y["w_feed"] / 3 + (y["pv_feed"] + extra) * .7, y["mv"] + extra
    loss = e(y["unit_loss"] + y["w_cable"] + pv_h + 2 * .042 + .290 * ((a_ / 63) ** 2 + (b_ / 63) ** 2) + .847 * (np.clip(mv_, 0, None) / 132) ** 2) - e(m["el_loss"])
    own = OWN_MW * 8.76 - e(m["aux"])
    t07 = t07_lost()
    gap = e(y["exp_net"]) - e(y["net"])
    items = dict(loss=loss, own=own, soil=est, b04=b4, t07=t07, cap=cap, stops=stops - allow)
    for name, x in items.items():
        say(f"line {name}", gwh=x, ku=70 * x)
    say("balance by hand", stops=stops, forced=e(dn * p), service=e(y["down"] * p) - e(dn * p), b07=b7, allow=allow, allow_w=e(m["w_lt"]) * .019, allow_pv=e(y["clean"]) * .005,
        sum=sum(items.values()), gap=gap, rest=gap - sum(items.values()), known=loss + own, share=(loss + own) / gap)
    for name, x in (("33 kV", .45), ("tower foot", loss), ("converter", 3.5)):
        say(f"curve measured at {name}", omitted=x + own, corrected=e(y["exp_net"]) - x - own, ratio=e(y["net"]) / (e(y["exp_net"]) - x - own))


def noise() -> None:
    """Scatter of the ratio of a year and of a month when nothing is wrong:
    the practice year's hourly and daily errors, drawn 400 times and, unlike
    the practice year, not scaled back to the model's yearly wind energy."""
    y, m = year(), year()["model"]
    rng = np.random.default_rng(377)
    base = np.minimum(m["w_lt"] / 12, 5.0)
    day = m["pv_av"].reshape(365, 24).sum(axis=1)
    mon = y["month"][::24]
    w, pv, wm, pm = [], [], [], []
    for _ in range(400):
        x = np.minimum(m["w_lt"] / 12 * np.exp(ar1(8760, 30.0, .05, rng)), 5.0)
        q = day * np.exp(ar1(365, 1.0, .012, rng))
        w.append(x.sum() / base.sum())
        pv.append(q.sum() / day.sum())
        wm.append(np.bincount(y["month"], weights=x) / np.bincount(y["month"], weights=base))
        pm.append(np.bincount(mon, weights=q) / np.bincount(mon, weights=day))
    sw, sp = np.std(w), np.std(pv)
    gw, gp = sw * y["exp_w"].sum() / 1e3, sp * y["exp_pv"].sum() / 1e3
    say("noise of a year", wind=sw, pv=sp, wind_gwh=gw, pv_gwh=gp, gwh=math.hypot(gw, gp), ratio=math.hypot(gw, gp) / y["exp_net"].sum() * 1e3,
        sensor=.018 * y["exp_pv"].sum() / 1e3)
    say("noise of a month", wind=float(np.mean(np.std(wm, axis=0))), wind_max=float(np.std(wm, axis=0).max()), pv=float(np.mean(np.std(pm, axis=0))))


def curtailed() -> None:
    """August: 40 hours in which the grid operator allowed 80 MW."""
    y = year()
    k = y["cap_hours"]
    poss, got, mod = y["poc"][k], y["net"][k], y["model"]["poc"][k] if "poc" in y["model"] else y["exp_net"][k]
    aug = y["month"] == 7
    say("cap", hours=len(k), binding=int((poss > AUG_CAP).sum()), possible=poss.sum(), delivered=got.sum(), lost=(poss - got).sum(), u=(poss - got).sum() * PRICE,
        model=mod.sum(), lost_model=np.clip(mod - AUG_CAP, 0, None).sum(), days=" ".join(sorted({date(q // 24).replace(" ", "") for q in k})),
        aug=y["net"][aug].sum(), aug_exp=y["exp_net"][aug].sum(),
        r_plain=y["net"][aug].sum() / y["exp_net"][aug].sum(), r_back=(y["net"][aug].sum() + (poss - got).sum()) / y["exp_net"][aug].sum())
    say("cap split", above100=np.clip(poss - 100, 0, None).sum(), hours100=int((poss > 100).sum()), order=(np.minimum(poss, 100) - got).sum())
    i = k[np.argmax(poss)]
    d = int(i // 24)
    table("ch37-r-cap.csv", "h,p,n", [(q, y["poc"][24 * d + q], y["net"][24 * d + q]) for q in range(24)])
    say("cap hour", possible=y["poc"][i], hour=i % 24, date=date(i // 24))


def gaps() -> None:
    """Five days in May whose energy records never reached the archive."""
    y = year()
    may = y["month"] == 4
    miss = (y["day"] >= 129) & (y["day"] < 134)                 # 10 to 14 May
    e, h = y["pv_feed"], y["s1"]
    m, ok = may, may & ~miss
    say("gap", complete=ok.sum() / m.sum(), true=e[m].sum() / RATED_DC / h[m].sum(), energy_gone=e[ok].sum() / RATED_DC / h[m].sum(),
        same_hours=e[ok].sum() / RATED_DC / h[ok].sum(), sun_gone=e[m].sum() / RATED_DC / h[ok].sum(), e_m=e[m].sum(), e_ok=e[ok].sum(), h_m=h[m].sum(), h_ok=h[ok].sum())
    off = 4.0e-3
    night = y["poa"] == 0
    say("offset", night_hours=int(night.sum()), kwh=off * night.sum(), share=off * 8760 / h.sum(), night_share=off * night.sum() / h.sum())


# --------------------------------------------------- group B: detection
def pv_ratio(sensor: str = "s1") -> np.ndarray:
    """Daily solar energy at the feeder over the model's, the model being fed
    with the chosen sensor (energy taken as proportional to irradiation)."""
    y = year()
    day = lambda x: x.reshape(365, 24).sum(axis=1)
    return day(y["pv_feed"]) / (day(y["exp_pv"]) * day(y[sensor]) / day(y["poa"]))


def residual(sensor: str = "s1") -> tuple[np.ndarray, float]:
    r = pv_ratio(sensor)
    ref = float(np.median(r[:59][seen()[:59]]))   # January and February, checked by hand
    return np.where(seen(), r / ref - 1, 0.0), ref


DARK = 100.0                                   # MWh expected; darker days are not judged


def seen() -> np.ndarray:
    return year()["exp_pv"].reshape(365, 24).sum(axis=1) >= DARK


def cusum_path(r, k: float, h: float) -> tuple[np.ndarray, int]:
    s, out, first = 0.0, [], -1
    for i, x in enumerate(r):
        s = max(0.0, s - x - k)
        out.append(s)
        if first < 0 and s > h:
            first = i
    return np.array(out), first


KAPPA, H_LIM = 0.01, 0.05


def detect() -> None:
    r, ref = residual()
    ok = seen()
    sd = float(np.std(r[:59][ok[:59]], ddof=1))
    raw = pv_ratio()
    say("dark days", n=int((~ok).sum()), worst=float((raw / ref - 1)[~ok].min()), worst_day=date(int(np.argmin(np.where(ok, 9, raw)))),
        energy=float(year()["exp_pv"].reshape(365, 24).sum(axis=1)[~ok].sum() / year()["exp_pv"].sum()))
    path, first = cusum_path(r, KAPPA, H_LIM)
    single = [d for d in range(365) if r[d] < -0.04]
    say("residual", ref=ref, sd=sd, first=first, date=date(first), april_last=r[119], april_mean=r[90:120][ok[90:120]].mean())
    say("single day below -4 %", days=len(single), list=" ".join(date(d).replace(" ", "") for d in single[:14]))
    say("hand", **{f"d{d}": 100 * r[d] for d in range(first - 6, first + 1)}, **{f"s{d}": 100 * path[d] for d in range(first - 7, first + 1)})
    path2, f2 = cusum_path(r[120:], KAPPA, H_LIM)
    say("after April", restart_first=120 + f2, date=date(120 + f2))
    ok_o = seen()[285:304]                         # dark days are not judged, and not counted as zero
    say("october, dark days as zero", mean=r[285:304].mean(), dark=int((~ok_o).sum()))
    over = r[285:304][ok_o]
    say("october", mean=over.mean(), pr_jump=1 / .92 - 1)
    s2, _ = residual("s2")
    say("october on the second sensor", mean=s2[285:304][ok_o].mean())
    ratio = (year()["s1"].reshape(365, 24).sum(axis=1) / year()["s2"].reshape(365, 24).sum(axis=1))
    say("two sensors", before=ratio[:285].mean(), during=ratio[285:304].mean(), after=ratio[304:].mean(), sd=ratio[:285].std())
    table("ch37-r-cusum.csv", "d,r,s", [(d + 1, 100 * r[d], 100 * path[d]) for d in range(60, 130) if seen()[d]])
    table("ch37-r-year.csv", "d,r", [(d + 1, 100 * r[d]) for d in range(365) if seen()[d]])


def runs(shift: float, n: int, days: int, sd: float, seed: int, tau: float = 1.0) -> np.ndarray:
    """n synthetic residual records: AR(1) noise like the year's, minus a shift."""
    rng = np.random.default_rng(seed)
    a = math.exp(-1 / tau)
    e = rng.normal(size=(n, days)) * math.sqrt(1 - a * a)
    x = np.empty((n, days))
    x[:, 0] = rng.normal(size=n)
    for i in range(1, days):
        x[:, i] = a * x[:, i - 1] + e[:, i]
    return sd * x - shift


def first_time(x: np.ndarray, rule) -> np.ndarray:
    """First alarm day (1-based) in each record; the record length if none."""
    kind, a, b = rule
    n, d = x.shape
    out, s = np.full(n, d), np.zeros(n)
    live = np.ones(n, bool)
    z = np.zeros(n)
    for i in range(d):
        if kind == "single":
            hit = x[:, i] < -a
        elif kind == "ewma":
            z = a * x[:, i] + (1 - a) * z
            hit = z < -b
        else:
            s = np.maximum(0, s - x[:, i] - a)
            hit = s > b
        new = live & hit
        out[new] = i + 1
        live &= ~hit
    return out


SD = 0.013


def rules() -> None:
    """False alarms (mean days between them) and mean delay for a lasting drop."""
    for name, rule in (("single 3 %", ("single", .03, 0)), ("single 4 %", ("single", .04, 0)),
                       ("cusum", ("cusum", KAPPA, H_LIM)),
                       ("cusum high", ("cusum", KAPPA, .08)), ("ewma", ("ewma", .2, .0175))):
        quiet = first_time(runs(0, 1500, 6000, SD, 1), rule)
        kw = {f"d{int(100 * sh)}": first_time(runs(sh, 4000, 400, SD, 2), rule).mean() for sh in (.02, .03, .05, .10)}
        q = {f"q90_{int(100 * sh)}": np.quantile(first_time(runs(sh, 4000, 400, SD, 2), rule), .9) for sh in (.02, .05)}
        say(f"rule {name}", between=quiet.mean(), censored=float((quiet == 6000).mean()), per_year=365 / quiet.mean(), **kw, **q)


def memory_rules() -> None:
    """The same rules when a day's error lasts longer or not at all."""
    for rho in (0.0, .7):
        tau = 1e-3 if rho == 0 else -1 / math.log(rho)
        q = runs(0, 1000, 6000, SD, 3, tau)
        say(f"false alarms, correlation {rho}", single=365 / first_time(q, ("single", .04, 0)).mean(), cusum8=365 / first_time(q, ("cusum", KAPPA, .08)).mean(),
            cusum5=365 / first_time(q, ("cusum", KAPPA, H_LIM)).mean(), ewma=365 / first_time(q, ("ewma", .2, .0175)).mean())


CHECK, FAULTS, DROP = 500.0, 6, 0.03         # u a check, drops a year, size (assumed)


def thresholds() -> None:
    loss_day = DROP * year()["exp_pv"].sum() / 365 * PRICE
    say("drop", mwh_day=DROP * year()["exp_pv"].sum() / 365, u_day=loss_day)
    rows = []
    for c in np.arange(0.01, 0.0601, 0.0025):
        p0 = stats.norm.cdf(-c / SD)
        p1 = stats.norm.cdf(-(c - DROP) / SD)
        delay = 1 / p1
        false = 365 * p0
        rows.append((100 * c, false, delay, false * CHECK / 1e3, FAULTS * delay * loss_day / 1e3))
    for w in rows:
        say(f"threshold {w[0]:.2f} %", false=w[1], delay=w[2], checks=w[3], missed=w[4], total=w[3] + w[4])
    table("ch37-r-threshold.csv", "c,chk,miss,tot", [(w[0], w[3], w[4], w[3] + w[4]) for w in rows if w[0] <= 5.01])


BOXES, BOX_SD = 210, 0.03


def many_tags() -> None:
    """210 combiner boxes, each day compared with the median of the others."""
    p = stats.norm.cdf
    say("one test", p2=p(-2), p3=p(-3), a_day2=BOXES * p(-2), a_day3=BOXES * p(-3), year3=BOXES * 365 * p(-3),
        any3=1 - (1 - p(-3)) ** BOXES, bonf=stats.norm.ppf(.01 / BOXES))
    rng = np.random.default_rng(5)
    for name, rule in (("z<-3 one day", "one"), ("z<-2 three days", "three"), ("cusum", "cusum")):
        false, delay = [], []
        for _ in range(60):
            x = rng.normal(0, BOX_SD, (BOXES, 365))
            f = rng.normal(-.05, BOX_SD, (200, 365))
            false.append(count(x, rule))
            delay.append(first_box(f, rule))
        d = np.concatenate(delay)
        say(f"boxes {name}", false_year=np.mean(false), delay=d.mean(), d90=np.quantile(d, .9), never=(d == 365).mean())


def count(x, rule: str) -> int:
    if rule == "one":
        return int((x < -3 * BOX_SD).sum())
    if rule == "three":
        b = x < -2 * BOX_SD
        return int((b[:, 2:] & b[:, 1:-1] & b[:, :-2]).sum())
    s, n = np.zeros(len(x)), 0
    for i in range(x.shape[1]):
        s = np.maximum(0, s - x[:, i] - .025)
        hit = s > .20
        n += int(hit.sum())
        s[hit] = 0
    return n


def first_box(x, rule: str) -> np.ndarray:
    if rule == "one":
        b = x < -3 * BOX_SD
    elif rule == "three":
        c = x < -2 * BOX_SD
        b = np.zeros_like(c)
        b[:, 2:] = c[:, 2:] & c[:, 1:-1] & c[:, :-2]
    else:
        return first_time(x, ("cusum", .025, .20))
    any_ = b.any(axis=1)
    return np.where(any_, b.argmax(axis=1) + 1, x.shape[1])


def blocks() -> np.ndarray:
    """Yearly yield of the ten solar blocks, kWh/kWp at the feeder."""
    y = year()
    rng = np.random.default_rng(11)
    share = 1 + rng.normal(0, .004, 10)
    share[3] = 1 - B04                                         # B04: planted
    base = y["pv_feed"].sum() / RATED_DC
    lost = np.where(y["b07"], y["pv_feed"] / 9, 0).sum() / RATED_DC * 10
    v = (base + lost / 10) * share / share.mean()
    v[6] -= lost
    return v


def peers() -> None:
    v = blocks()
    med = float(np.median(v))
    mad = float(np.median(np.abs(v - med)))
    z = (v - med) / (1.4826 * mad)
    say("blocks", **{f"B{i + 1:02d}": round(x) for i, x in enumerate(v)}, med=med, mad=mad)
    say("block z", **{f"B{i + 1:02d}": x for i, x in enumerate(z)})
    say("block classic", mean=v.mean(), sd=v.std(ddof=1), z4=(v[3] - v.mean()) / v.std(ddof=1), z7=(v[6] - v.mean()) / v.std(ddof=1))
    say("B04 loss", pct=100 * (1 - v[3] / med), mwh=(med - v[3]) * RATED_DC / 10, u=(med - v[3]) * RATED_DC / 10 * PRICE)
    table("ch37-r-blocks.csv", "b,v", [(i + 1, x) for i, x in enumerate(v)])


@lru_cache(maxsize=1)
def t07_lost() -> float:
    """GWh lost by T07 in the second half year, from its neighbours."""
    return power_curve(quiet=True)


def power_curve(quiet: bool = False) -> float:
    y = year()
    rng = np.random.default_rng(12)
    h = np.arange(8760)
    half = h // 24 >= T07_FROM
    v = s15.hourly_inputs()[1]
    noisy = y["per"] * np.exp(rng.normal(0, .03, y["per"].shape))
    up = y["down"] == 0
    oth = np.array([np.median(noisy[[t for t in range(12) if t != 6], i]) for i in h])
    rows = []
    for a, b in ((3, 5), (5, 6), (6, 7), (7, 8), (8, 9), (9, 10), (10, 11), (11, 25)):
        m = half & up[6] & (v >= a) & (v < b) & (oth > 0.02)
        rows.append((a, b, int(m.sum()), noisy[6, m].sum() / oth[m].sum(), oth[m].sum(), oth[m].sum() - noisy[6, m].sum()))
        if not quiet:
            say(f"T07 bin {a}-{b}", n=rows[-1][2], ratio=rows[-1][3], mwh=rows[-1][4], lost=rows[-1][5])
    if quiet:
        return sum(q[5] for q in rows) / 1e3
    m = half & up[6]
    say("T07 half year", ratio=noisy[6, m].sum() / oth[m].sum(), peers=oth[m].sum(), lost=sum(w[5] for w in rows),
        plant_share=sum(w[5] for w in rows) / year()["w_term"][half].sum())
    table("ch37-r-curve.csv", "v,r", [((a + min(b, 14)) / 2, w) for a, b, _, w, *_ in rows])
    return sum(q[5] for q in rows) / 1e3


def queue() -> None:
    for thr, flags, true in (("loose", 40, 3.2), ("middle", 12, 3.0), ("tight", 4, 2.4), ("very tight", 1, .9)):
        say(f"queue {thr}", flags=flags, true=true, ppv=true / flags, hours=flags / 4, min_per_true=15 * flags / true)
    say("monitoring", caught=4 * .6 * .8, value=4 * .6 * .8 * 175, visits=6 * 3, net=4 * .6 * .8 * 175 - 18)


# ------------------------------------------- group C: the instrument errs
def pr_uncertainty() -> None:
    parts = (1.8, 0.2, 1.0)
    u = math.sqrt(sum(p * p for p in parts))
    y = year()
    pr = y["pv_feed"].sum() / RATED_DC / np.where(y["bad"], y["s2"], y["s1"]).sum()
    say("PR uncertainty", u=u, pr=pr, k1=pr * u / 100, k2=2 * pr * u / 100, sensor_share=1.8 ** 2 / u ** 2)
    for lim in (.80, .82):
        say(f"PR limit {lim}", z=(pr - lim) / (pr * u / 100), p_below=stats.norm.cdf((lim - pr) / (pr * u / 100)))
    # two months on one sensor: only the part that changes between them counts
    say("two months", u=math.sqrt(2) * .5)


def soil_step() -> None:
    y = year()
    r, _ = residual()
    before, after = r[115:120], r[120:125]
    say("soil step", before=before.mean(), after=after.mean(), step=(1 + after.mean()) / (1 + before.mean()) - 1,
        true=(1 - y["soil"][120]) / (1 - y["soil"][115:120].mean()) - 1, se=SD * math.sqrt(2 / 5) * 1.3)
    x = np.arange(30)
    slope = np.polyfit(x, r[90:120], 1)[0]
    say("soil slope", fit=100 * slope, true=.21, lost=slope)


def trend_years() -> None:
    """Half-width of the 90 % interval of a yearly loss rate from monthly PR
    corrected for temperature and compared with the same month (sd 1.2 %)."""
    rng = np.random.default_rng(21)
    rows = []
    for n in (2, 3, 4, 5, 6, 8, 10):
        t = np.arange(12 * n) / 12
        est = [np.polyfit(t, -.5 * t + rng.normal(0, 1.2, len(t)) + np.repeat(rng.normal(0, .4, n), 12), 1)[0] for _ in range(6000)]
        white = 1.645 * 1.2 / math.sqrt(12 * n * n * n / 12 * 1.0)
        rows.append((n, 1.645 * np.std(est), white, float(np.mean(np.array(est) > 0))))
        say(f"trend {n} y", half=rows[-1][1], formula=white, wrong_sign=rows[-1][3], up_to=np.quantile(est, .95), low=np.quantile(est, .05))
    table("ch37-r-trend.csv", "n,half,white", [w[:3] for w in rows])


def baseline_trap() -> None:
    y = year()
    r = msum(y["pv_feed"], y) / msum(y["exp_pv"], y)
    apr, may = r[3], r[4]
    say("baseline trap", apr=apr, may=may, may_after=may / apr, soil_hidden=1 - apr / may)


# --------------------------------------------------- group E: the event log
def clean_log():
    """The same year written badly: four rows typed twice, one stop recorded
    under two systems, three stops whose end was never entered."""
    rng = np.random.default_rng(8)
    truth = [(t, a, b, s) for t, a, b, s, _ in log()]
    small = [i for i, r in enumerate(truth) if r[2] - r[1] < 60]
    pick = rng.choice(small, 8, replace=False)
    raw = [list(r) for r in truth]
    for i in pick[:4]:
        raw.append(list(truth[i]))
    t, a, b, s = truth[pick[4]]
    raw.append([t, a + 1, b, (s + 1) % 8])
    for i in pick[5:]:
        raw[i][2] = None
    return truth, raw


def hours_of(rows) -> float:
    d = 0.0
    for t in range(12):
        d += pf.event_hours([(r[1], r[2]) for r in rows if r[0] == t], 0, 8760)
    return d


def log_lab() -> None:
    truth, raw = clean_log()
    tot = 12 * 8760
    n = len(truth)
    h_true = sum(r[2] - r[1] for r in truth)
    open_end = sum(1 for r in raw if r[2] is None)
    h_raw = sum((r[2] - r[1]) for r in raw if r[2] is not None)
    merged = hours_of(raw)
    n_clean = sum(len(pf.merge_events([(r[1], r[2]) for r in raw if r[0] == t], 0, 8760)) for t in range(12))
    lost = [r[2] - r[1] for r in truth if not any(q[2] is not None and q[0] == r[0] and abs(q[1] - r[1]) < 1e-9 for q in raw)]
    say("log", n=n, hours=h_true, av=1 - h_true / tot, mean=h_true / n, turbines=len({r[0] for r in truth}), longest=max(r[2] - r[1] for r in truth))
    say("raw", rows=len(raw), hours=h_raw, av=1 - h_raw / tot, open=open_end)
    say("clean", events=n_clean, hours=merged, av=1 - merged / tot, lost_hours=sum(lost), mean=merged / n_clean)
    by = {}
    for t, a, b, s, w in log():
        c = by.setdefault(s, [0, 0.0, 0.0])
        c[0] += 1; c[1] += b - a; c[2] += w
    for s, (c, h, w) in sorted(by.items(), key=lambda q: -q[1][1]):
        say(f"system {SYSTEMS[s][0]}", n=c, hours=h, share_n=c / n, share_h=h / h_true, wait=w)
    wait = sum(r[4] for r in log())
    say("waiting", wait=wait, repair=h_true - wait, share=wait / h_true, half_wait=1 - (h_true - wait / 2) / tot,
        half_repair=1 - (h_true - (h_true - wait) / 2) / tot, half_count=1 - h_true / 2 / tot)
    svc = 12 * SERVICE_H
    say("definitions", all=1 - (h_true + svc) / tot, no_service=1 - h_true / (tot - svc),
        no_service_wait=1 - (h_true - wait) / (tot - svc - wait), hours_all=h_true + svc)
    big = max(log(), key=lambda r: r[2] - r[1])
    say("big one", turbine=big[0] + 1, start=date(big[1] // 24), hours=big[2] - big[1], system=SYSTEMS[big[3]][0],
        av_t=1 - (big[2] - big[1]) / 8760, without=1 - (h_true - big[2] + big[1]) / tot)
    y = year()
    p = y["pot_true"]
    d = down_matrix(log())
    e = float((d * p).sum())
    ds = down_matrix(service_log())
    say("energy", lost=e, possible=12 * p.sum(), av_e=1 - e / 12 / p.sum(), mean_out=e / d.sum(), mean_year=p.mean(),
        service=float((ds * p).sum()), service_mw=float((ds * p).sum() / ds.sum()))
    big_e = float((down_matrix([big])* p).sum())
    say("big one energy", mwh=big_e, u=big_e * PRICE)
    say("window", h50_month=1 - 50 / 744, h50_year=1 - 50 / 8760, farm_month=1 - 50 / 744 / 12)
    sub = 10.0
    say("shared", rows=n + 4, hours=h_true + 4 * sub, av=1 - (h_true + 40) / tot, mttr=(h_true + 40) / (n + 4))
    say("concurrent", all=1 - 10 / 744, grid_first=1 - 7 / 741, fault_only_three=1 - 7 / 744)
    v = p[1416:1416 + 744]
    s48 = np.convolve(v, np.ones(48), "valid")
    lo, hi = float(s48.min()), float(s48.max())
    say("48 h in March", total=v.sum(), low=lo, high=hi, e_low=1 - lo / v.sum(), e_high=1 - hi / v.sum(), t=1 - 48 / 744)


def rates() -> None:
    a, b = (6, 8 * 17520 * .92), (1, 4 * 17520 * .60)
    for n, (f, h) in zip("AB", (a, b)):
        lo, hi = pf.rate_interval(f, h)
        say(f"fan {n}", f=f, h=h, rate=f / h * 1e5, lo=lo * 1e5, hi=hi * 1e5)
    say("fan ratio", calendar=(6 / 8) / (1 / 4), operating=a[0] / a[1] / (b[0] / b[1]))
    q = a[1] / (a[1] + b[1])
    say("fan chance", share=q, p=1 - stats.binom.cdf(5, 7, q))
    failed, run = [3200, 7900, 12400, 15100], [17520] * 8
    m = pf.mtbf_censored(failed, run)
    lo, hi = pf.rate_interval(4, sum(failed) + sum(run))
    say("censored", naive=np.mean(failed), total=sum(failed) + sum(run), mtbf=m, factor=m / np.mean(failed), lo=1 / hi, hi=1 / lo,
        next_year=8760 * 12 / m, survive=math.exp(-17520 / m), exp_naive=12 * (1 - math.exp(-17520 / np.mean(failed))))
    for k in (0, 1, 4, 10, 26):
        lo, hi = pf.rate_interval(k, 1.0) if k else (0, -math.log(.1))
        say(f"count {k}", lo=lo, hi=hi)
    lots = (("L1", 200, 3), ("L2", 200, 11), ("L3", 150, 2))
    hours = 8760 * .95
    tot = sum(f for *_, f in lots)
    for n, u, f in lots:
        lo, hi = pf.rate_interval(f, u * hours)
        say(f"lot {n}", f=f, rate=f / u / hours * 1e6, lo=lo * 1e6, hi=hi * 1e6)
    rng = np.random.default_rng(6)
    x = rng.multinomial(tot, [200 / 550, 200 / 550, 150 / 550], 200_000)
    say("lots chance", p_l2=1 - stats.binom.cdf(10, tot, 200 / 550), any_lot=float(((x[:, 0] >= 11) | (x[:, 1] >= 11) | (x[:, 2] >= 9)).mean()))


def wear() -> None:
    rng = np.random.default_rng(375)
    life = 60_000 * rng.weibull(2.5, 40)
    end = 50_000.0
    failed, cens = life[life < end], np.full(int((life >= end).sum()), end)
    k, c = pf.weibull_mle(failed, cens)
    m = pf.mtbf_censored(failed, cens)

    def ll(kk):
        x = np.r_[failed, cens]
        cc = (np.sum(x ** kk) / len(failed)) ** (1 / kk)
        return len(failed) * math.log(kk / cc) + (kk - 1) * np.sum(np.log(failed / cc)) - np.sum((x / cc) ** kk)
    ks = np.linspace(.8, 6, 2601)
    v = np.array([ll(q) for q in ks])
    ok = ks[v > v.max() - 1.3528]                  # 90 % profile interval
    say("weibull", failed=len(failed), k=k, c=c, k_lo=ok[0], k_hi=ok[-1], mtbf=m, first=failed.min())
    fr = lambda t: 1 - math.exp(-(t / c) ** k)
    fe = lambda t: 1 - math.exp(-t / m)
    for t in (10_000, 20_000, 30_000, 50_000, 60_000, 80_000):
        say(f"share {t}", weibull=fr(t), constant=fe(t), true=1 - math.exp(-(t / 6e4) ** 2.5))
    for t in (10_000, 30_000, 50_000):
        rw = k / c * (t / c) ** (k - 1)
        say(f"rate {t}", weibull=rw * 1e6, constant=1e6 / m, next_year=1 - (1 - fr(t + 8760)) / (1 - fr(t)), next_const=1 - math.exp(-8760 / m))
    table("ch37-r-wear.csv", "t,w,e", [(t / 1e3, 100 * fr(t), 100 * fe(t)) for t in range(0, 82_000, 2_000)])
    order = np.sort(failed)
    table("ch37-r-wearpts.csv", "t,f", [(t / 1e3, 100 * (i + .7) / 40.4) for i, t in enumerate(order)])
    times = np.array([30, 80, 150, 260, 420, 700, 1100, 1800, 2900, 4400, 6500.0])
    say("growth", beta=pf.crow_amsaa_beta(times, 8760.0), half1=int((times < 4380).sum()), half2=int((times >= 4380).sum()),
        lo=pf.crow_amsaa_beta(times, 8760.0) * stats.chi2.ppf(.05, 22) / 22, hi=pf.crow_amsaa_beta(times, 8760.0) * stats.chi2.ppf(.95, 22) / 22)


def fleet_years(n: int, seed: int, factor: float = 1.0, common: float = 0.0) -> np.ndarray:
    """Availability of n successive years of twelve turbines. A repair that
    is not finished at New Year goes on in the next year. common: relative
    spread of a failure rate shared by five successive years."""
    rng = np.random.default_rng(seed)
    down = np.zeros(n)
    scale = np.ones(n // 5)
    if common:
        g = math.sqrt(math.log(1 + common ** 2))
        scale = np.exp(rng.normal(-g * g / 2, g, n // 5))
    for _, f, d in SYSTEMS:
        count = rng.poisson(12 * f * factor * np.repeat(scale, 5))
        yr = np.repeat(np.arange(n), count)
        t = rng.uniform(0, 8760, len(yr))                     # hour of the year
        h = d * np.exp(rng.normal(-0.245, 0.7, len(yr)))
        while len(yr):
            now = np.minimum(h, 8760 - t)
            np.add.at(down, yr, now)
            go = (h > now) & (yr + 1 < n)
            yr, h, t = yr[go] + 1, (h - now)[go], np.zeros(int(go.sum()))
    return 1 - down / 12 / 8760


def guarantee() -> None:
    a = fleet_years(200_000, 31)
    say("fleet years", hours_turbine=sum(f * d for _, f, d in SYSTEMS), mean=a.mean(), median=np.median(a), sd=a.std(), p10=np.quantile(a, .1), p90=np.quantile(a, .9), ours=float((a < .9822).mean()))
    five = lambda x: x.reshape(-1, 5).mean(axis=1)
    c = fleet_years(200_000, 33, common=.3)
    for g in (.985, .98, .975, .97, .965):
        say(f"guarantee {100 * g:.1f}", missed=float((a < g).mean()), five=float((five(a) < g).mean()), common=float((c < g).mean()), common5=float((five(c) < g).mean()))
    b = fleet_years(200_000, 32, factor=2.0)             # a fleet that stops twice as often
    say("double", mean=b.mean(), pass_97=float((b >= .97).mean()), pass_975=float((b >= .975).mean()))
    h, e = np.histogram(100 * a, bins=np.arange(92, 100.01, .25))
    table("ch37-r-fleet.csv", "a,p", [((e[i] + e[i + 1]) / 2, 100 * h[i] / len(a)) for i in range(len(h))])


# ------------------------------------------------- group G: the forecast
def forecasts() -> None:
    from companion.ch15 import forecast as fc
    from plantp import yieldmodel as ym
    w, pv, clear, _, _ = fc.truth()
    h = w + pv
    wf, pf_ = fc.nwp(24)
    f = wf + pf_
    test = np.arange(8760) >= fc.TEST0
    sp = ym.persistence(w, 24) + ym.smart_persistence(pv, clear, 24)
    s, b = ym.scores(f, h, test), ym.scores(sp, h, test)
    say("forecast", rmse=s["rmse"], bias=s["bias"], mae=s["mae"], base=b["rmse"], skill=1 - s["rmse"] / b["rmse"], n=s["n"])
    sm = {MONTHS[k]: ym.scores(f, h, test & (year()["month"] == k))["rmse"] for k in range(8, 12)}
    say("forecast by month", **sm)
    # ---- hours that never arrived
    rng = np.random.default_rng(41)
    big = np.abs(np.diff(h, prepend=h[0]))
    late = np.zeros(8760, bool)
    days = [d for d in range(243, 365)]
    windy = sorted(days, key=lambda d: -np.abs((f - h)[24 * d:24 * d + 24]).mean())
    for d in windy[:6]:
        late[24 * d:24 * d + 24] = True
    got = test & ~late
    used = np.where(late, sp, f)
    say("missing", hours=int(late.sum()), share=late.sum() / test.sum(), got=ym.scores(f, h, got)["rmse"], all=ym.scores(used, h, test)["rmse"],
        those=ym.scores(sp, h, late)["rmse"], full=s["rmse"],
        base_got=ym.scores(sp, h, got)["rmse"], skill_got=1 - ym.scores(f, h, got)["rmse"] / ym.scores(sp, h, got)["rmse"])
    # ---- two turbines stopped, nobody told the forecaster
    day0 = 273                                                 # 1 October
    m = np.arange(8760) >= 24 * day0
    h2 = np.where(m, w * 10 / 12, w) + pv
    e = (f - h2).reshape(365, 24).mean(axis=1)
    mon_of = year()["month"].reshape(365, 24)[:, 0]
    quiet = (f - h).reshape(365, 24).mean(axis=1)
    mb = np.array([quiet[mon_of == a].mean() for a in range(12)])
    sd = mb.std(ddof=1)
    say("drift", sd_month=sd, max_quiet=np.abs(mb).max(), before=e[243:273].mean(), after=e[273:304].mean(), nov=e[304:334].mean(), dec=e[334:].mean(),
        lost_mean=float((w[m] / 6).mean()), dec_wind=float(w[334 * 24:].mean()),
        rmse_before=ym.scores(f, h2, test & ~m)["rmse"], rmse_after=ym.scores(f, h2, m)["rmse"],
        rmse_fixed=ym.scores(wf * np.where(m, 10 / 12, 1) + pf_, h2, m)["rmse"])
    say("same months", rmse_healthy=ym.scores(f, h, m)["rmse"], cov=ym.coverage((f + np.quantile((h - f)[~test], .1))[m], (f + np.quantile((h - f)[~test], .9))[m], h[m]),
        low=float((h < f + np.quantile((h - f)[~test], .1))[m].mean()), high=float((h > f + np.quantile((h - f)[~test], .9))[m].mean()))
    hm = np.arange(8760) // 24
    wind_m = [float(w[(mon_of[hm] == a)].mean()) for a in (9, 10, 11)]
    say("bias over wind", oct=e[273:304].mean() / wind_m[0], nov=e[304:334].mean() / wind_m[1], dec=e[334:].mean() / wind_m[2], w10=wind_m[0], w11=wind_m[1], w12=wind_m[2])
    dec = year()["month"] == 11                     # one monthly table by horizon
    near = lambda x, q: np.any([np.roll(x, j) == q for j in (-1, 0, 1)], axis=0)
    for lead in (1, 6, 24):
        fl = sum(fc.nwp(lead))
        bl = ym.persistence(w, lead) + ym.smart_persistence(pv, clear, lead)
        o, g = ym.ramps(h, 15.0), ym.ramps(fl, 15.0)
        hit = sum(int((dec & (o == q) & near(g, q)).sum()) for q in (1, -1))
        good = sum(int((dec & (g == q) & near(o, q)).sum()) for q in (1, -1))
        A, B = ym.scores(fl, h, dec)["rmse"], ym.scores(bl, h, dec)["rmse"]
        say(f"December, lead {lead}", rmse=A, base=B, skill=1 - A / B, ramps=int((dec & (o != 0)).sum()), hit=hit, alarms=int((dec & (g != 0)).sum()), right=good)
    say("quiet months", **{MONTHS[a]: mb[a] for a in range(12)})
    q10, q90 = np.quantile((h - f)[~test], [.1, .9])
    say("coverage", before=ym.coverage((f + q10)[test], (f + q90)[test], h[test]), after=ym.coverage((f + q10)[m], (f + q90)[m], h2[m]),
        low_before=float(((h < f + q10) & test).sum() / test.sum()), low_after=float((h2 < f + q10)[m].mean()), high_after=float((h2 > f + q90)[m].mean()))
    table("ch37-r-drift.csv", "m,e,q", [(a + 1, e[mon_of == a].mean(), mb[a]) for a in range(12)])
    # ---- a correction with 288 numbers
    week = np.arange(8760) // 168
    train = week % 2 == 0
    corr = np.zeros((12, 24))
    mon, hod = year()["month"], np.arange(8760) % 24
    for a in range(12):
        for q in range(24):
            z = train & (mon == a) & (hod == q)
            corr[a, q] = (h - f)[z].mean()
    f2 = f + corr[mon, hod]
    say("trap", raw_fit=ym.scores(f, h, train)["rmse"], raw_new=ym.scores(f, h, ~train)["rmse"], cor_fit=ym.scores(f2, h, train)["rmse"],
        cor_new=ym.scores(f2, h, ~train)["rmse"], per_number=train.sum() / 288)
    # ---- two suppliers
    rng = np.random.default_rng(42)
    ea = ar1(8760, 6, 1.0, rng)
    eb = ar1(8760, 6, 1.0, rng)
    fa = np.clip(h + 8.0 * ea + 3.0, 0, 110)
    fb = np.clip(h + 10.0 * eb - 3.5, 0, 110)
    p, ps, pl = 50.0, 100.0, 25.0

    def cost(x, z):
        return float(np.where(x > h, (ps - p) * (x - h), (p - pl) * (h - x))[z].sum()) / 1e3
    tr_, te = ~test, test
    for n, x in (("A", fa), ("B", fb)):
        q = float(np.mean((x - h)[tr_]))
        opt = float(np.quantile((h - x)[tr_], 1 / 3))
        sc = ym.scores(x, h, te)
        say(f"supplier {n}", rmse=sc["rmse"], bias=sc["bias"], cost=cost(x, te), corrected=cost(np.clip(x - q, 0, 110), te), rmse_c=ym.scores(x - q, h, te)["rmse"],
            best=cost(np.clip(x + opt, 0, 110), te), shift=opt, learned=q)


# ------------------------------------------ group H: a service, by the clock
def service() -> None:
    """A call for 5 MW during one hour, as the battery of the alternative plan
    would answer it: a delay of 0.4 s, then a first-order rise."""
    t = np.arange(-30, 90, .1)
    tau, dead = 1.6, .4
    order = np.where(t >= 0, 5.0, 0.0)
    resp = np.where(t >= dead, 5 * (1 - np.exp(-(t - dead) / tau)), 0.0)
    pos = t >= 0
    t90 = dead + tau * math.log(10)
    say("settle", t98=dead + tau * math.log(50), err_first10=float(np.mean((order - resp)[(t >= 0) & (t < 10)])), rms_first10=math.sqrt(float(np.mean((order - resp)[(t >= 0) & (t < 10)] ** 2))))
    say("call", t90=t90, t95=dead + tau * math.log(20), rms=math.sqrt(np.mean((order - resp)[pos] ** 2)))
    for off in (0, 2, 4, 6, 8):
        seen = np.interp(t - off, t, resp)                       # our clock is late by off
        e = order - seen
        w = (t >= 0) & (t < 60)
        say(f"clock {off} s", t90=t90 + off, rms=math.sqrt(np.mean(e[w] ** 2)), energy=100 * seen[w].sum() / order[w].sum())
    table("ch37-r-clock.csv", "t,o,r,s", [(x, o, a, b) for x, o, a, b in zip(t[::2], order[::2], resp[::2], np.interp(t - 6, t, resp)[::2]) if -3 <= x <= 20])
    # the hour itself: the battery stops when it reaches its lower limit
    for soc in (9.4, 7.0, 5.0):
        room = (soc - 4.0) * .927
        say(f"energy {soc}", can=room, share=min(room / 5, 1), minutes=min(60, 60 * room / 5))
    say("recovery", grid=(5 / .927) / .927, at20=(5 / .927) / .927 / 20 * 60, at5=(5 / .927) / .927 / 5 * 60)
    duty = 30 * 4
    for gap in (2.0, 5.0):
        bad = 1.6
        ok = duty - gap - bad
        say(f"month gap {gap}", duty=duty, ok=ok, counted_out=ok / (duty - gap), counted_bad=ok / duty, counted_good=(ok + gap) / duty)


def main() -> None:
    indicators(); close(); by_hand(); noise(); curtailed(); gaps(); detect(); rules(); memory_rules(); thresholds(); many_tags(); peers(); power_curve(); queue()
    pr_uncertainty(); soil_step(); trend_years(); baseline_trap(); log_lab(); rates(); wear(); guarantee(); forecasts(); service()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
