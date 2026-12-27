"""Chapter 12 (rewrite of December 2026) - every number printed in the
lessons that is not a pencil step on printed data.

Run from the project root:   python -m companion.ch12.lessons
Writes companion/ch12/expected/lessons.txt and diagrams/data/ch12r-*.csv.
Data pack 1.1.0 (S0), synthetic; provider A-240, long term A-241, faults A-246.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch10 import lab_d as soil10
from companion.ch10 import pvyear10
from companion.ch12 import lab_d, lab_e, sources
from companion.ch12.common import csv, emit
from plantp import irradiance as ir, pvcell as pc, solar

LAT = sources.LAT
K10 = 173 * 24 + 10                      # 23 June, 10:00 to 11:00


# ---------------------------------------------------------------- group A
def eot_short(n):
    """Three-term equation of time (min) that the lesson uses by hand."""
    b = np.radians(360.0 * (np.asarray(n, float) - 81) / 364)
    return 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b)


def hour_by_hand(n: int, clock: float) -> dict:
    """Clock time -> solar time -> hour angle -> elevation at Plant P."""
    e = float(eot_short(n))
    ts = clock + e / 60
    h = 15 * (ts - 12)
    d = 23.45 * math.sin(math.radians(360 * (284 + n) / 365))
    s = (math.sin(math.radians(LAT)) * math.sin(math.radians(d))
         + math.cos(math.radians(LAT)) * math.cos(math.radians(d))
         * math.cos(math.radians(h)))
    return {"eot": e, "ts": ts, "H": h, "decl": d, "cz": s,
            "alpha": math.degrees(math.asin(s))}


def h0_day(n: int) -> dict:
    """Daily extraterrestrial irradiation on the horizontal (kWh/m2)."""
    d = math.radians(23.45 * math.sin(math.radians(360 * (284 + n) / 365)))
    p = math.radians(LAT)
    ws = math.acos(-math.tan(p) * math.tan(d))
    g = 1361 * (1 + 0.033 * math.cos(math.radians(360 * n / 365)))
    h0 = 24 / math.pi * g * (math.cos(p) * math.cos(d) * math.sin(ws)
                             + ws * math.sin(p) * math.sin(d)) / 1e3
    return {"g0n": g, "ws": math.degrees(ws), "h0": h0}


def hour_of_day() -> dict:
    """The hour 10-11 of 23 June in the station year."""
    p = sources.pack()
    g, b, d, cz = (float(p[k][K10]) for k in ("ghi", "dni", "dhi", "cz"))
    kt = g / (float(p["g0n"][K10]) * cz)
    return {"ghi": g, "dni": b, "dhi": d, "cz": cz, "kt": kt,
            "kd": float(ir.erbs_diffuse_fraction(kt)),
            "clear": 1098 * cz * math.exp(-0.057 / cz)}


def planes() -> dict:
    """Yearly irradiation: shares for the fixed table and the tracker."""
    from companion.ch10 import examples_more as m10
    p = sources.pack()
    a = p["dni"] / p["g0n"]

    def parts(ci, cz, cosb):
        rb = np.divide(ci, cz, out=np.zeros_like(ci), where=cz > 0.087)
        return [float(x.sum() / 1e3) for x in (
            p["dni"] * ci, p["dhi"] * a * rb,
            p["dhi"] * (1 - a) * (1 + cosb) / 2,
            p["ghi"] * 0.2 * (1 - cosb) / 2)]
    ci, cz, _ = pvyear10.geometry(25.0, 180.0)
    fixed = parts(ci, cz, math.cos(math.radians(25)))
    tci, tcz, rot, _ = m10.tracker_geometry()
    return {"fixed": fixed, "tracker": parts(tci, tcz, np.cos(rot))}


def level_error(tilt_err: float = 1.0) -> dict:
    """Yearly GHI of a sensor that leans tilt_err degrees to the south."""
    p = sources.pack()
    ci, _, _ = pvyear10.geometry(tilt_err, 180.0)
    dec = p["month"] == 11
    beam = p["dni"] * p["cz"]
    lean = p["dni"] * ci
    return {"year": float((lean - beam).sum() / p["ghi"].sum()),
            "dec": float((lean - beam)[dec].sum() / p["ghi"][dec].sum())}


# ---------------------------------------------------------------- group B
def sampling() -> dict:
    x = sources.minute_days()["broken"]["true"].reshape(144, 10)
    m, one = x.mean(axis=1), x[:, 0]
    day = m > 5
    k = np.flatnonzero(day)
    csv("ch12r-sampling.csv", "h,mean,one",
        [(f"{i / 6:.3f}", f"{m[i]:.1f}", f"{one[i]:.1f}") for i in range(144)])
    return {"mean": float(m.sum() / 6e3), "one": float(one.sum() / 6e3),
            "worst": float(np.abs(one - m)[k].max()),
            "rms": float(np.sqrt(np.mean((one - m)[k] ** 2)))}


SYSTEMATIC = {"calibration": 1.2, "direction": 0.5, "level": 0.3,
              "temperature": 0.4, "linearity": 0.3,      # sign unknown
              "offset": 1.0, "dirt": 0.4}                # sign known, not corrected
RANDOM = {"logger noise": 0.5}


def sensor_u(n_days: float) -> float:
    """Relative standard uncertainty (%) of a sum over n_days days."""
    s = math.hypot(*SYSTEMATIC.values())
    r = math.hypot(*RANDOM.values())
    return math.hypot(s, r / math.sqrt(n_days))


def averaging() -> None:
    """A random error of 2 % and a one-signed error of 1 % (figure)."""
    n = np.unique(np.round(np.geomspace(1, 365, 40)).astype(int))
    csv("ch12r-average.csv", "n,rand,total",
        [(int(k), f"{2 / math.sqrt(k):.3f}", f"{math.hypot(2 / math.sqrt(k), 1):.3f}")
         for k in n])


# ---------------------------------------------------------------- group C
def limits() -> dict:
    """The day of 23 June with the two limits (figure and one hour)."""
    p = sources.pack()
    s = slice(173 * 24, 174 * 24)
    lim = ir.qc_limits(p["cz"][s], p["g0n"][s])
    csv("ch12r-limits.csv", "h,ghi,rare,phys",
        [(h + 0.5, f"{p['ghi'][s][h]:.0f}", f"{lim['ghi_rare'][h]:.0f}",
          f"{lim['ghi_phys'][h]:.0f}") for h in range(24)])
    return {"rare": float(lim["ghi_rare"][10]), "phys": float(lim["ghi_phys"][10]),
            "rare7": float(lim["ghi_rare"][7]), "phys7": float(lim["ghi_phys"][7]),
            "cz7": float(p["cz"][s][7]), "g7": float(p["ghi"][s][7])}


def lag_valid(measured, reference, max_lag: int) -> int:
    """As irradiance.best_lag, but a missing sample stays missing: only the
    pairs that both series have enter the normalised product."""
    m, r = np.asarray(measured, float), np.asarray(reference, float)
    best, best_c = 0, -np.inf
    for lag in range(-max_lag, max_lag + 1):
        a = m[max(lag, 0):len(m) + min(lag, 0)]
        b = r[max(-lag, 0):len(r) + min(-lag, 0)]
        ok = ~np.isnan(a) & ~np.isnan(b)
        a, b = a[ok], b[ok]
        c = float(a @ b) / math.sqrt(max(float(a @ a) * float(b @ b), 1e-30))
        if c > best_c:
            best, best_c = lag, c
    return best


def clock_test() -> dict:
    """Which fault moves the estimated lag of the one-minute day? The gap
    once as zeros (the mistake) and once as missing."""
    d = sources.minute_days()["clear"]
    t = np.arange(1440)
    base = np.roll(d["true"], 60)

    def cut(x, sel, f):
        x = x.copy()
        x[sel] = x[sel] * f
        return x

    def lag(x):
        return lag_valid(x, d["clear_sky"], 120)
    shadow = (t > 330) & (t < 375)
    gap = (t >= 900) & (t < 925)
    dust = cut(base, t >= 780, 0.97)
    return {"shift only": lag(base), "shadow": lag(cut(base, shadow, 0.25)),
            "dust": lag(dust), "gap as zero": lag(cut(base, gap, 0.0)),
            "gap as zero+dust": lag(cut(dust, gap, 0.0)),
            "gap missing": lag(cut(base, gap, np.nan)),
            "gap missing+dust": lag(cut(dust, gap, np.nan))}


def late_day_flags() -> dict:
    """Flags of the two limits on the day whose clock is one hour ahead."""
    d = sources.faulty_clear_day()
    x, cz = d["measured"], d["cz"]
    lim = ir.qc_limits(cz, ir.g0n(d["doy"]))
    phys = np.flatnonzero(np.nan_to_num(x) > lim["ghi_phys"])
    rare = np.nan_to_num(x) > lim["ghi_rare"]
    last = np.flatnonzero(cz > 0)[-1]
    return {"phys": len(phys), "from": phys[0] / 60, "to": phys[-1] / 60,
            "sunset": last / 60, "after sunset": int((phys > last).sum()),
            "all": int(rare.sum())}


def closure_of_low_dni() -> dict:
    """Share of testable hours in which a DNI that is too low trips the
    8 % closure limit: all of them, and clear ones only."""
    p = sources.pack()
    t = (p["cz"] > math.sin(math.radians(15))) & (p["ghi"] > 50)
    kc = p["ghi"] / np.maximum(ir.clear_sky_haurwitz(p["cz"]), 1)
    out = {}
    for f in (0.90, 0.85):
        r = p["ghi"] / np.maximum(p["dni"] * f * p["cz"] + p["dhi"], 1e-9)
        bad = np.abs(r - 1) > 0.08
        cl = t & (kc > 0.95)
        out[f] = (float(bad[t].mean()), float(bad[cl].mean()), float(np.median(r[cl])))
    return out


def lean_east() -> float:
    """Shift (min) of the middle of the two 400 W/m2 crossings of the clear
    day when the sensor leans 1 deg to the east (80 % beam)."""
    d = sources.minute_days()["clear"]
    t = np.arange(1440) / 60 + 0.5 / 60
    el, az = solar.sun_position(LAT, d["doy"], solar.solar_time(t, d["doy"]))
    ci = np.where(el > 0, np.clip(solar.incidence_cos(el, az, 1.0, 90.0), 0, None), 0)
    rb = np.divide(ci, d["cz"], out=np.zeros(1440), where=d["cz"] > 0.05)

    def mid(x):
        k = np.flatnonzero(x >= 400)
        return (k[0] + k[-1]) / 2
    return float(mid(d["true"] * (0.8 * rb + 0.2)) - mid(d["true"]))


def noon_by_halves() -> dict:
    """Clock check by hand: the mid-point of two equal values of the
    measured one-minute day (30 % of its top), against solar noon."""
    x = np.nan_to_num(sources.faulty_clear_day()["measured"])
    x = np.where(x > 1200, 0, x)
    lev = 400.0
    k = np.flatnonzero(x >= lev)
    up, down = k[0] / 60, k[-1] / 60
    noon = 12 - float(solar.equation_of_time(172)) / 60
    return {"up": float(up), "down": float(down), "mid": float((up + down) / 2),
            "noon": noon}


def gap_filling() -> dict:
    """Bias and RMS error of two-hour gaps filled in k_t or in GHI, by time
    of day; both methods on the same hours (those both can fill)."""
    p = sources.pack()
    kt = ir.clearness_index(p["ghi"], p["cz"], p["g0n"])
    up = np.flatnonzero(~np.isnan(kt))[5:-5]
    out = {}
    for name, hours in (("noon", (10, 11, 12)), ("edge", (6, 7, 16, 17))):
        rng = np.random.default_rng(1)
        c = [k for k in up if p["hour"][k] in hours]
        holes = rng.choice(c, min(300, len(c) // 3), replace=False)
        err = {}
        for ghi in (True, False):
            x = (p["ghi"] if ghi else kt).astype(float).copy()
            for k in holes:
                x[k:k + 2] = np.nan
            f = ir.fill_short_gaps(x, 3)
            sel = np.isnan(x) & ~np.isnan(kt) & ~np.isnan(f)
            e = f - p["ghi"] if ghi else (f - kt) * p["g0n"] * p["cz"]
            err[" GHI" if ghi else " k_t"] = np.where(sel, e, np.nan)
        ok = ~np.isnan(err[" GHI"]) & ~np.isnan(err[" k_t"])
        for key, e in err.items():
            out[name + key] = (float(e[ok].mean()),
                               float(np.sqrt((e[ok] ** 2).mean())), int(ok.sum()))
    return out


def gap_day() -> list:
    """23 June with hours 11 and 12 missing (worked example and figure)."""
    p = sources.pack()
    s = slice(173 * 24, 174 * 24)
    g, cz, g0 = p["ghi"][s], p["cz"][s], p["g0n"][s]
    kt = ir.clearness_index(g, cz, g0)
    rows = []
    for i, h in enumerate((11, 12), 1):
        lin = g[10] + (g[13] - g[10]) * i / 3
        k = kt[10] + (kt[13] - kt[10]) * i / 3
        rows.append((h, float(g[h]), float(lin), float(k),
                     float(k * g0[h] * cz[h]), float(g0[h] * cz[h])))
    return rows


def low_sun() -> dict:
    """Where the yearly difference of provider and station comes from."""
    p, q = sources.pack(), sources.provider()
    low = p["cz"] <= 0.087
    return {"all": float((q["ghi"] - p["ghi"]).sum() / 1e3),
            "low": float((q["ghi"] - p["ghi"])[low].sum() / 1e3),
            "high %": float(100 * (q["ghi"][~low].sum() / p["ghi"][~low].sum() - 1))}


def runs_of_equal(x, need: int):
    """True for every sample of a run of at least `need` equal values."""
    out = np.zeros(len(x), bool)
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[j + 1] == x[i]:
            j += 1
        if j - i + 1 >= need:
            out[i:j + 1] = True
        i = j + 1
    return out


def clean_year() -> list:
    """The faulty year of A-246 cleaned in the order of the lesson. The
    stuck test takes the whole run (a night is at most 15 hours long)."""
    p, pr = sources.pack(), sources.provider()
    g, _, soil = lab_d.faulty_year()
    cz, true = p["cz"], p["ghi"].sum() / 1e3
    cs = ir.clear_sky_haurwitz(cz)
    x, steps = g.copy(), []

    def add(name, n):
        steps.append((name, int(n), float(np.nansum(x) / 1e3),
                      float(100 * (np.nansum(x) / 1e3 / true - 1))))
    add("as logged", 0)
    spike = np.nan_to_num(x) > 1.25 * cs.max()
    x[spike] = np.nan
    add("spikes removed", spike.sum())
    run = runs_of_equal(np.nan_to_num(x, nan=-1), 20) & ~np.isnan(x)
    x[run] = np.nan
    add("stuck runs removed", run.sum())
    moved = 0
    for m in range(12):
        sel = np.flatnonzero(p["month"] == m)
        lag = lag_valid(x[sel], cs[sel], 2)
        if lag:
            x[sel] = np.roll(x[sel], -lag)
            moved += len(sel)
    add("clock shifted", moved)
    high = np.nan_to_num(x) > ir.qc_limits(cz, p["g0n"])["ghi_rare"]
    x[high] = np.nan
    add("limits with the sun", high.sum())
    kt = ir.fill_short_gaps(ir.clearness_index(x, cz, p["g0n"]), 3)
    short = np.isnan(x) & ~np.isnan(kt)
    x = np.where(short, kt * p["g0n"] * cz, x)
    add("short gaps filled", short.sum())
    ok = ~np.isnan(x) & (cz > 0.087)
    longg = np.isnan(x)
    x = np.where(longg, pr["ghi"] * x[ok].sum() / pr["ghi"][ok].sum(), x)
    add("long gaps filled", longg.sum())
    x = x / (1 - soil)
    add("dome dirt corrected", 8760)
    hr = cz > 0.087
    steps.append(("hourly rms", int(hr.sum()), ir.rmse(x[hr], p["ghi"][hr]), 0.0))
    return steps


def limits_before_clock() -> int:
    """Rows the 'extremely rare' limit would flag if it ran before the
    clock is right (spikes already removed)."""
    p = sources.pack()
    g, _, _ = lab_d.faulty_year()
    x = np.nan_to_num(g)
    x[x > 1.25 * ir.clear_sky_haurwitz(p["cz"]).max()] = 0
    return int((x > ir.qc_limits(p["cz"], p["g0n"])["ghi_rare"]).sum())


def march() -> dict:
    """Ratio station / source in March, sun above 5 deg: what moves it."""
    p, q = sources.pack(), sources.provider()["ghi"]
    g, f, soil = lab_d.faulty_year()
    m = (p["month"] == 2) & (p["cz"] > 0.087)
    late = np.where((f & 1) > 0, np.roll(p["ghi"], 1), p["ghi"])
    hi = p["cz"] > 0.087
    return {"year, clean": p["ghi"][hi].sum() / q[hi].sum(),
            "March, clean": p["ghi"][m].sum() / q[m].sum(),
            "with dirt": (p["ghi"] * (1 - soil))[m].sum() / q[m].sum(),
            "and clock": (late * (1 - soil))[m].sum() / q[m].sum(),
            "and spikes (as logged)": g[m].sum() / q[m].sum()}


def shares() -> dict:
    """Share of the year's irradiation behind each fault of A-246."""
    p = sources.pack()
    _, f, soil = lab_d.faulty_year()
    t = p["ghi"].sum()
    sp = (f & 8) > 0
    return {"gap": float(p["ghi"][(f & 2) > 0].sum() / t),
            "stuck": float(p["ghi"][(f & 4) > 0].sum() / t),
            "spikes": float((1450 - p["ghi"][sp]).sum() / t),
            "dirt": float((p["ghi"] * soil).sum() / t)}


def resampled_years(n: int = 2000, seed: int = 1) -> dict:
    """Energy against irradiation when whole days of the station year are
    drawn again within each month (more or fewer cloudy days), through the
    chapter's own plant chain; against a level error of all hours."""
    p = sources.pack()
    day = np.arange(8760) // 24
    e = np.array([lab_d.pv_energy_mwh(*(np.where(day == d, p[k], 0.0)
                                        for k in ("ghi", "dni", "dhi")))
                  for d in range(365)])
    g, month = p["ghi"].reshape(365, 24).sum(axis=1), p["month"][::24]
    rng = np.random.default_rng(seed)
    x, y = np.zeros(n), np.zeros(n)
    days = [np.flatnonzero(month == m) for m in range(12)]
    for i in range(n):
        k = np.concatenate([rng.choice(d, len(d)) for d in days])
        x[i], y[i] = g[k].sum() / g.sum(), e[k].sum() / e.sum()
    a, b = np.polyfit(x, y, 1)
    f = bank()["factor"]
    return {"slope": float(a), "sd": float(x.std()),
            "mwh": float((a * f + b) * e.sum()),
            "level": lab_d.pv_energy_mwh(*(f * p[k] for k in ("ghi", "dni", "dhi")))}


def bank() -> dict:
    """Long-term factor, budget and the three yearly values."""
    p, lt = sources.pack(), sources.long_term()
    fac = float(lt["annual"].mean() / lt["annual"][-1])
    site = float(p["ghi"].sum() / 1e3)
    iav = float(np.std(lt["annual"], ddof=1) / lt["annual"].mean())
    u = math.sqrt(0.02 ** 2 + 0.01 ** 2 + 0.015 ** 2 + iav ** 2 / 20)
    return {"factor": fac, "site": site, "p50": site * fac, "iav": iav, "u": u,
            "u1": math.hypot(u, iav),
            "p90": ir.p_value(site * fac, u),
            "p90_1": ir.p_value(site * fac, math.hypot(u, iav)),
            "low": float(lt["annual"].min()), "high": float(lt["annual"].max()),
            "low3": float(np.sort(lt["annual"])[1])}


def normal_curve() -> None:
    b = bank()
    x = np.linspace(1660, 2180, 105)
    def pdf(u):
        s = u * b["p50"]
        return np.exp(-0.5 * ((x - b["p50"]) / s) ** 2) / (s * math.sqrt(2 * math.pi)) * 1e3
    csv("ch12r-p90.csv", "x,long,one",
        [(f"{a:.0f}", f"{c:.3f}", f"{d:.3f}") for a, c, d in zip(x, pdf(b["u"]), pdf(b["u1"]))])


def cloud(speed: float = 10.0, area_ha: float = 70.6) -> dict:
    """A cloud edge crosses the field at right angles: the time it needs."""
    side = math.sqrt(area_ha * 1e4)
    return {"side": side, "seconds": side / speed}


def years_below() -> dict:
    """Years below the one-year P90 if only the weather varies (normal)."""
    b = bank()
    z = (b["p90_1"] / b["p50"] - 1) / b["iav"]
    q = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    return {"z": z, "share": q, "two of 20": 1 - (1 - q) ** 20 - 20 * q * (1 - q) ** 19}


# ---------------------------------------------------------------- group E
def washing_days() -> list[int]:
    """Day on which a weekly-cleaned reference shows 8 %, for each of the
    seven possible washing days."""
    _, module, _, rain, heavy, rate = soil10.station_year()
    a, b = reference_cell()["spell"]
    out = []
    for phase in range(7):
        x, ref = 0.0, np.zeros(365)
        for k in range(365):
            x = 0.0 if heavy[k] else (x + rate[k]) * (0.5 if rain[k] else 1)
            if k % 7 == phase:
                x = 0.0
            ref[k] = x
        seen = 1 - (1 - module) / (1 - ref)
        out.append(int(np.argmax(seen[a:b + 1] >= 0.08)) + 1)
    return sorted(out)


def reference_cell() -> dict:
    """Soiling station whose 'clean' cell is cleaned daily or weekly:
    level and slope of the dry season (days 120-299)."""
    d, module, _, rain, heavy, rate = soil10.station_year()
    ref = lab_e.sensor_loss(rate, rain, heavy, 7)
    seen = 1 - (1 - module) / (1 - ref)
    dry = [k for k, _ in soil10.estimate_rates(d, module, rain) if 120 <= k < 300]
    slope = {}
    for name, x in (("true", module), ("late", seen)):
        slope[name] = [100 * r for k, r in soil10.estimate_rates(d, x, rain) if k in dry]
    sel = (d >= 120) & (d < 300)
    # longest rain-free spell of the dry season
    best, run = (0, 0), 0
    for k in range(120, 300):
        run = 0 if rain[k] else run + 1
        if run > best[0]:
            best = (run, k)
    a, b = best[1] - best[0] + 1, best[1]
    csv("ch12r-refcell.csv", "day,true,seen",
        [(k - a + 1, f"{100 * module[k]:.3f}", f"{100 * seen[k]:.3f}") for k in range(a, b + 1)])

    def first(x, lev):
        k = a + int(np.argmax(x[a:b + 1] >= lev))
        return k - a + 1
    return {"slope": slope, "mean ref dry": float(100 * ref[sel].mean()),
            "year true": float(100 * module.mean()), "year seen": float(100 * seen.mean()),
            "spell": (a, b), "start": float(100 * module[a]),
            "true 8 %": first(module, 0.08), "seen 8 %": first(seen, 0.08)}


def report() -> list[str]:
    p = sources.pack()
    a = hour_by_hand(174, 10.5)
    h = hour_of_day()
    z = h0_day(174)
    pl = planes()
    lv = level_error()
    sm = sampling()
    li = limits()
    nb = noon_by_halves()
    fl = late_day_flags()
    hi = p["cz"] > 0.087
    rs = resampled_years()
    yb = years_below()
    b = bank()
    ls = low_sun()
    rc = reference_cell()
    cl = cloud()
    sh = shares()
    pr = sources.provider()
    j = slice(173 * 24, 174 * 24)
    n = np.arange(1, 366)
    err = np.abs(eot_short(n) - solar.equation_of_time(n)).max()
    out = [
        "group A",
        f"three-term equation of time: 23 June {a['eot']:.2f} min,"
        f" 11 February {eot_short(42):.1f},"
        f" 3 November {eot_short(307):.1f}; largest error {err:.1f} min",
        f"23 June 10:30: solar time {a['ts']:.3f} h, hour angle {a['H']:.2f} deg,"
        f" declination {a['decl']:.2f}, cos zenith {a['cz']:.4f}, elevation {a['alpha']:.1f} deg",
        f"  mean cos zenith of the hour (six steps) {h['cz']:.4f}",
        f"G0n day 174 {z['g0n']:.1f}, sunset angle {z['ws']:.2f} deg, H0 {z['h0']:.2f} kWh/m2",
        f"  day: GHI {p['ghi'][j].sum() / 1e3:.2f}, DNI {p['dni'][j].sum() / 1e3:.2f},"
        f" DHI {p['dhi'][j].sum() / 1e3:.2f}, provider {pr['ghi'][j].sum() / 1e3:.2f}",
        f"hour 10: GHI {h['ghi']:.1f} DNI {h['dni']:.1f} DHI {h['dhi']:.1f} k_t {h['kt']:.3f}"
        f" k_d {h['kd']:.3f} clear {h['clear']:.0f}",
        "fixed table, kWh/m2 (beam, round the sun, rest of the sky, ground): "
        + ", ".join(f"{x:.0f}" for x in pl["fixed"]) + f"; sum {sum(pl['fixed']):.0f}",
        "tracker: " + ", ".join(f"{x:.0f}" for x in pl["tracker"])
        + f"; sum {sum(pl['tracker']):.0f}",
        "group B",
        f"sensor leaning 1 deg south: year {100 * lv['year']:+.2f} %, December"
        f" {100 * lv['dec']:+.2f} %",
        f"broken day: mean of all minutes {sm['mean']:.2f} kWh/m2, one minute of ten"
        f" {sm['one']:.2f}; worst ten minutes {sm['worst']:.0f} W/m2, rms {sm['rms']:.0f}",
        f"sensor leaning 1 deg east: middle of the clear day moves {lean_east():+.1f} min",
        *(f"DNI x {f}: closure limit tripped in {100 * a1:.0f} % of testable hours,"
          f" {100 * a2:.0f} % of clear ones; median ratio {a3:.3f}"
          for f, (a1, a2, a3) in closure_of_low_dni().items()),
        f"sensor uncertainty: one day {sensor_u(1):.2f} %, one year {sensor_u(182):.2f} %",
        "group C",
        f"limits hour 10: rare {li['rare']:.0f}, impossible {li['phys']:.0f};"
        f" hour 7: cos z {li['cz7']:.3f}, GHI {li['g7']:.0f}, rare {li['rare7']:.0f},"
        f" impossible {li['phys7']:.0f}",
        "lag found (true 60 min): " + ", ".join(f"{k} {v}" for k, v in clock_test().items()),
        f"clear day, clock one hour ahead: {fl['phys']} values over the physical limit,"
        f" {fl['from']:.2f} to {fl['to']:.2f} h,",
        f"  {fl['after sunset']} of them after sunset ({fl['sunset']:.2f} h);"
        f" over either limit {fl['all']}",
        f"clock by equal values of 400 W/m2: up {nb['up']:.2f} h, down {nb['down']:.2f} h,"
        f" middle {nb['mid']:.2f} h, solar noon {nb['noon']:.2f} h",
    ]
    for k, (m, r, c) in gap_filling().items():
        out.append(f"two-hour gaps, {k}: bias {m:+.1f}, rms {r:.0f} W/m2, {c} hours")
    for r in gap_day():
        out.append("gap on 23 June, hour {}: true {:.0f}, line in GHI {:.0f},"
                   " k_t {:.4f} -> {:.0f} (top of air {:.0f})".format(*r))
    out += [f"provider - station: {ls['all']:.1f} kWh/m2, of it sun below 5 deg"
            f" {ls['low']:.1f}; above 5 deg {ls['high %']:+.2f} %",
            f"  sun above 5 deg: {hi.sum()} hours, mean GHI {p['ghi'][hi].mean():.0f} W/m2,"
            f" bias {ir.mbe(pr['ghi'][hi], p['ghi'][hi]):+.1f},"
            f" rms {ir.rmse(pr['ghi'][hi], p['ghi'][hi]):.0f}",
            f"factor {b['factor']:.4f}, P50 {b['p50']:.1f}, one-year sd {100 * b['iav']:.2f} %,"
            f" u {100 * b['u']:.2f} %, u of one year {100 * b['u1']:.2f} %",
            f"  P90 {b['p90']:.1f}, one-year P90 {b['p90_1']:.1f}; lowest years {b['low']:.0f},"
            f" {b['low3']:.0f}; highest {b['high']:.0f}",
            f"  years below it from weather alone: z {yb['z']:.2f}, {100 * yb['share']:.1f} %;"
            f" two or more in 20 years: {100 * yb['two of 20']:.0f} %",
            f"field 70.6 ha: side {cl['side']:.0f} m,"
            f" a cloud at 10 m/s needs {cl['seconds']:.0f} s",
            "group D",
            f"energy per 1 % of irradiation: whole days drawn again {rs['slope']:.2f}"
            f" (sd of the years {100 * rs['sd']:.1f} %)",
            f"  mean year: {rs['level']:.0f} MWh by level, {rs['mwh']:.0f} MWh by cloudier days",
            "March, station / source: " + ", ".join(
                f"{k} {v:.3f}" for k, v in march().items()),
            f"rare limit before the clock is right would flag {limits_before_clock()} rows",
            "shares of the year: " + ", ".join(f"{k} {100 * v:.2f} %" for k, v in sh.items())]
    for name, k, s, e in clean_year():
        out.append(f"  {name:22s} {k:5d} h {s:8.1f} {e:+6.2f} %")
    out += ["group E",
            "dry-season slopes, %/day, daily-cleaned reference: "
            + ", ".join(f"{x:.3f}" for x in rc["slope"]["true"])
            + "; weekly: " + ", ".join(f"{x:.3f}" for x in rc["slope"]["late"]),
            f"mean loss of the weekly reference in the dry season {rc['mean ref dry']:.2f} %;"
            f" year: {rc['year true']:.2f} % true, {rc['year seen']:.2f} % seen",
            f"longest dry spell days {rc['spell']}, starts at {rc['start']:.1f} %; 8 % reached on"
            f" day {rc['true 8 %']} (true) and {rc['seen 8 %']} (seen)",
            f"  seen, by washing day: {washing_days()}"]
    return out


def figure_data() -> None:
    p = sources.pack()
    n = np.arange(1, 366)
    csv("ch12r-eot.csv", "n,e", [(int(k), f"{float(solar.equation_of_time(k)):.2f}")
                                 for k in n[::3]])
    s = slice(173 * 24, 174 * 24)
    cs = ir.clear_sky_haurwitz(p["cz"][s])
    csv("ch12r-day.csv", "h,ghi,dni,dhi,clear",
        [(h + 0.5, f"{p['ghi'][s][h]:.0f}", f"{p['dni'][s][h]:.0f}",
          f"{p['dhi'][s][h]:.0f}", f"{cs[h]:.0f}") for h in range(24)])
    averaging()
    normal_curve()
    csv("ch12r-cleanyear.csv", "k,err", [(k, f"{x[3]:.2f}") for k, x in
                                         enumerate(clean_year()[:-1])])


if __name__ == "__main__":
    figure_data()
    emit("lessons", report())
