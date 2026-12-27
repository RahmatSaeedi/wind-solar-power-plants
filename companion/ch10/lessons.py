"""Chapter 10 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet that the first-draft programs do not print, and
the data of the new figures.

    python -m companion.ch10.lessons

Writes expected/lessons.txt and diagrams/data/ch10-r-*.csv. The first-draft
programs (examples_*.py, lab_*.py, worked.py, solutions.py) stay as they were.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import replace
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq

from companion.ch10 import examples_b as eb
from companion.ch10 import examples_more as em
from companion.ch10 import lab_d, pvyear10
from companion.ch10.common import csv, emit
from companion.ch10.examples_c import EFF_POINTS, shaded_fraction
from plantp import datapack, pe, pvcell as pc, solar

warnings.simplefilter("ignore", RuntimeWarning)
DS = pc.PVM_550_DS
KB, QE = pc.K_B, pc.Q_E
VT = KB * 298.15 / QE                       # thermal voltage at 25 C
REF = pvyear10.ref_sdm()
A_MOD = 2.278 * 1.134                       # m2
FLOOR = 933.0
# cables of box 2, chapter 6 (50 C): 70 m of 4 mm2 Cu, 140 m of 240 mm2 Al
R_STR = 2 * 1.923e-8 * 70 / 4e-6
R_FEED = 2 * 3.161e-8 * 140 / 240e-6
R_PER_STRING = R_STR + 20 * R_FEED          # ohm seen by one string current


def at(g, t):
    return pc.at_conditions(REF, g, t, DS.alpha_isc)


# ------------------------------------------------------------------- light
def cell_current() -> dict:
    area_cells = 144 * 18.2 * 9.1           # cm2
    j = 2 * (DS.isc / 2) / (2 * 18.2 * 9.1) * 1e3
    return {"cell_area_m2": area_cells / 1e4, "share": area_cells / 1e4 / A_MOD,
            "j_ma_cm2": j}


def balance_mpp() -> dict:
    """Where the power I_L x V_junction goes at the maximum power point."""
    v, i, p = REF.mpp()
    vj = v + i * REF.r_s
    i_sh = vj / REF.r_sh
    i_d = REF.i_l - i - i_sh
    return {"vj": vj, "p_l": REF.i_l * vj, "p": p, "rs": i * i * REF.r_s,
            "sh": i_sh * vj, "diode": i_d * vj, "i_sh": i_sh, "i_d": i_d}


def gamma(rs_slope: float = 0.0) -> float:
    """P_max coefficient (%/K, 25 to 65 C) with R_s rising linearly."""
    hot = at(1000, 65)
    hot = replace(hot, r_s=REF.r_s * (1 + rs_slope * 40))
    return 100 * (hot.mpp()[2] / REF.mpp()[2] - 1) / 40


# --------------------------------------------------------------- one hour
K_HOUR = 24 * 173 + 13                      # 23 June, 13:00


def one_hour() -> dict:
    h = datapack.load_hourly()
    p, s = pvyear10.poa(), pvyear10.strings()
    ci, cz, _ = pvyear10.geometry()
    k = K_HOUR
    ws = float(h["ws_100m_ms"].iloc[k])
    m = at(p["eff"][k], s["t_cell"][k])
    v, i, w = m.mpp()
    return {"ghi": h["ghi_wm2"].iloc[k], "dni": h["dni_wm2"].iloc[k],
            "dhi": h["dhi_wm2"].iloc[k], "ta": h["t_air_c"].iloc[k],
            "ws100": ws, "ws2": float(pc.wind_at_height(ws, 100, 2)),
            "ci": ci[k], "cz": cz[k], "beam": p["beam"][k], "sky": p["sky"][k],
            "ground": p["ground"][k], "poa": p["poa"][k], "eff": p["eff"][k],
            "tc": s["t_cell"][k], "v": v, "i": i, "p": w}


# ----------------------------------------------------- the inverter window
@lru_cache(maxsize=4)
def hourly_mpp():
    s = pvyear10.strings()
    v, i = np.zeros(8760), np.zeros(8760)
    for k in np.flatnonzero(s["eff"] >= 10):
        v[k], i[k], _ = at(s["eff"][k], s["t_cell"][k]).mpp()
    return v, i, s


def below_floor(n_mod: int = 26, cable: bool = True, age: float = 1.0,
                floor: float = FLOOR) -> dict:
    """Hours in which the string, at its maximum power point, reaches the
    inverter with less than the floor voltage, and the DC energy lost while
    the inverter holds the floor."""
    v, i, s = hourly_mpp()
    r = R_PER_STRING if cable else 0.0
    v_inv = n_mod * age * v - i * r
    hours = np.flatnonzero((v > 0) & (v_inv < floor))
    lost = 0.0
    for k in hours:
        m = at(s["eff"][k], s["t_cell"][k])
        best = v_inv[k] * i[k]

        def gap(x):
            return n_mod * age * float(m.v(x)) - x * r - floor
        x = brentq(gap, 0.0, m.isc * 0.9999)
        lost += best - floor * x
    total = (n_mod * age * v * i - i * i * r).sum()
    strong = int((pvyear10.poa()["poa"][hours] > 500).sum())
    return {"hours": len(hours), "strong": strong, "v_min": float(v_inv[v > 0].min()),
            "lost_pct": 100 * lost / total, "energy": total}


def current_factor() -> dict:
    """Weighted mean of the relative current: horizontal plane (chapter 6)
    and the effective light on the tilted plane."""
    p = pvyear10.poa()
    x, y = p["ghi"] / 1000, p["eff"] / 1000
    _, i, _ = hourly_mpp()
    z = i / DS.imp
    return {"ghi": (x * x).sum() / x.sum(), "eff": (y * y).sum() / y.sum(),
            "i_mp": (z * z).sum() / z.sum()}


# ----------------------------------------------------------------- strings
def voc_line(n: int, t: float) -> float:
    return n * DS.voc * (1 - 0.0027 * (t - 25))


def t_limit(n: int, v_sys: float = 1500.0) -> float:
    return 25 - (v_sys / (n * DS.voc) - 1) / 0.0027


# ------------------------------------------------------------------- rows
def rows(gcr: float = 0.40, tilt: float = 25.0) -> dict:
    length = 2 * 2.278 + 0.0
    b = math.radians(tilt)
    d = length / gcr
    # f = 0 when d sin(a) = L sin(a + b)  ->  tan a = sin b / (1/gcr - cos b)
    a0 = math.degrees(math.atan(math.sin(b) / (1 / gcr - math.cos(b))))
    return {"L": length, "d": d, "rise": length * math.sin(b),
            "gap": d - length * math.cos(b), "a0": a0}


def shade(profile_deg: float, gcr: float = 0.40, tilt: float = 25.0) -> float:
    a, b = math.radians(profile_deg), math.radians(tilt)
    return max(0.0, 1 - math.sin(a) / (gcr * math.sin(a + b)))


def row_losses(gcr: float) -> dict:
    """Yearly beam loss from row shade (% of plane-of-array light): linear,
    full-cell portrait (steps of 1/2 table), half-cut portrait (1/4)."""
    p = pvyear10.poa()
    idx = np.arange(8760)
    n, hour = idx // 24 + 1, idx % 24
    st = solar.solar_time(hour + 0.5, n)
    el, az = solar.sun_position(34.0, n, st)
    f = shaded_fraction(el, az, 25.0, gcr)
    tot = p["poa"].sum()
    out = {"linear": (f * p["beam"]).sum() / tot}
    for name, k in (("full", 2), ("half", 4)):
        g = np.where(f > 0.02, np.ceil(f * k) / k, 0.0)
        out[name] = (g * p["beam"]).sum() / tot
    return {k: 100 * v for k, v in out.items()}


# --------------------------------------------------------------- mismatch
def curvature() -> float:
    """kappa in P(I)/P_max = 1 - kappa x^2 / 2, x = I/I_mp - 1 (small x)."""
    v, i, p = REF.mpp()
    h = 0.005
    f = [float(REF.v(i * (1 + s))) * i * (1 + s) / p for s in (-h, 0, h)]
    return -(f[0] - 2 * f[1] + f[2]) / h ** 2


def two_modules(delta: float = 0.05) -> dict:
    """Two modules in series, one with a photocurrent lower by delta."""
    weak = replace(REF, i_l=REF.i_l * (1 - delta))
    i = np.linspace(8, weak.isc * 0.9999, 20001)
    p = (np.asarray(REF.v(i)) + np.asarray(weak.v(i))) * i
    s = REF.mpp()[2] + weak.mpp()[2]
    return {"sum": s, "pair": float(p.max()), "loss_pct": 100 * (1 - p.max() / s),
            "i": float(i[p.argmax()])}


def string_mismatch(sigma: float, seed: int = 11, n: int = 26, trials: int = 200):
    """Mean loss (%) of a string of modules with equal P_max whose current is
    scaled by k and voltage by 1/k, k normal with spread sigma (single-diode
    curves, so the closed form and the simulation share the same curve)."""
    rng = np.random.default_rng(seed)
    grid = np.linspace(0.75 * DS.imp, 1.05 * DS.imp, 1500)
    p1 = REF.mpp()[2]
    out = []
    for _ in range(trials):
        k = 1 + rng.normal(0, sigma, n)
        x = np.minimum(grid[None, :] / k[:, None], REF.isc * 0.99999)
        v = (np.asarray(REF.v(x)) / k[:, None]).sum(axis=0)
        ok = grid <= k.min() * REF.isc * 0.9999
        out.append(1 - (v * grid)[ok].max() / (n * p1))
    return 100 * float(np.mean(out))


def cable_share() -> dict:
    """Cable loss of box 2 as a share of energy: at STC and over the year."""
    v, i, _ = hourly_mpp()
    e = (26 * v * i).sum()
    return {"stc": 100 * DS.imp * R_PER_STRING / (26 * DS.vmp),
            "year": 100 * (i * i).sum() * R_PER_STRING / e}


def yearly_steps() -> dict:
    """From nominal energy to the module terminals, one cause at a time."""
    p, s = pvyear10.poa(), pvyear10.strings()
    a = p["poa"].sum() / 1e3
    b = p["eff"].sum() / 1e3
    c = sum(at(p["eff"][k], 25).mpp()[2] for k in np.flatnonzero(p["eff"] >= 10))
    d = s["p_string"].sum() / 26
    w = p["poa"]
    return {"poa": a, "eff": b, "low": c / 550.07, "temp": d / 550.07,
            "below200": 100 * w[w < 200].sum() / w.sum()}


# ------------------------------------------------------ cracks in a string
def cracked_in_string(frac: float) -> dict:
    """One module with a cracked cell among 26 in series. Bypass diode in the
    module's own substring (0.6 V). Cell shunt 10 ohm, breakdown -15 V."""
    full = eb.cell_sdm(1.0)
    weak = eb.cell_sdm(1 - frac)
    cur = np.linspace(6.0, full.i_l * 0.995, 1200)
    vf = np.array([eb.cell_voltage(full, i) for i in cur])
    vw = np.array([eb.cell_voltage(weak, i) for i in cur])
    sub = np.maximum(23 * vf + vw, -eb.V_BYP)
    mod_f, mod_w = 72 * vf, 48 * vf + sub
    k = int(np.argmax((25 * mod_f + mod_w) * cur))
    alone = int(np.argmax(mod_w * cur))
    p0 = (mod_f * cur).max()
    on = 23 * vf[k] + vw[k] < -eb.V_BYP
    heat = -vw[k] * cur[k] if (vw[k] < 0 and not on) else 0.0
    if on:                                     # cell held near 23 cells' voltage
        def gap(i):
            return (23 * eb.cell_voltage(full, i) + eb.cell_voltage(weak, i)
                    + eb.V_BYP)
        x = brentq(gap, weak.i_l * 1.0001, cur[k])
        heat = -eb.cell_voltage(weak, x) * x
    return {"i": cur[k], "vw": vw[k], "p_mod": mod_w[k] * cur[k], "on": bool(on),
            "heat": heat, "loss": 100 * (1 - mod_w[k] * cur[k] / p0),
            "i_alone": cur[alone], "vw_alone": vw[alone],
            "loss_alone": 100 * (1 - (mod_w * cur).max() / p0)}


# ---------------------------------------------------------------- cleaning
def daily_energy() -> np.ndarray:
    """AC energy of each day (MWh) at the inverters, clean array."""
    x = pvyear10.dc_power() / 50e6
    c0, c1, c2 = pe.fit_loss_coeffs(EFF_POINTS)
    y = np.where(x > c0, (-(1 + c1) + np.sqrt((1 + c1) ** 2 - 4 * c2 * (c0 - x)))
                 / (2 * c2), 0.0)
    ac = np.minimum(y * 50e6, 50e6 * float(pe.derating(30, 1200)))
    return ac.reshape(365, 24).sum(axis=1) / 1e6


def t_star(cost_u: float, e_day: float, r: float = 0.003, eta: float = 1.0,
           price: float = 50.0) -> float:
    """Best interval; every wash leaves the share 1 - eta, so in the steady
    cycle the mean loss is r T (1/eta - 1/2)."""
    return math.sqrt(2 * cost_u / (r * (2 / eta - 1) * price * e_day))


def policy(method: str | None, trigger: float | None = None,
           every: int | None = None, price: float = lab_d.PRICE,
           seed: int = 41) -> dict:
    """The soiling year of lab_d under one cleaning rule (same day loop)."""
    _, _, _, rain, heavy, rate = lab_d.station_year(seed)
    m = lab_d.METHODS.get(method, {"cost": 0, "water": 0, "removal": 0})
    x, lost, n = 0.0, 0.0, 0
    for k in range(lab_d.DAYS):
        x += rate[k]
        if heavy[k]:
            x = 0.0
        elif rain[k]:
            x *= 0.5
        if (trigger and x > trigger) or (every and k % every == every - 1):
            x *= 1 - m["removal"]
            n += 1
        lost += x
    e_lost = lost * lab_d.E_DAY * price
    clean = n * m["cost"] * lab_d.N_MODULES
    return {"n": n, "loss_pct": 100 * lost / lab_d.DAYS, "lost_u": e_lost,
            "clean_u": clean, "total": e_lost + clean,
            "water": n * m["water"] * lab_d.N_MODULES / 1e3}


ANNUITY = (1 - 1.07 ** -15) / 0.07


def robot_total(capital: float, upkeep: float = 0.03) -> float:
    fixed = 2100 * capital * (1 / ANNUITY + upkeep)
    return policy("robot dry", trigger=0.04)["total"] + fixed


def matrix(capital: float, w_water: float = 0.20) -> dict:
    """Scores of lab_d.matrix with each method at its own best trigger."""
    cost = {"none": policy(None)["total"],
            "truck 30 d": policy("truck wet", every=30)["total"],
            "truck 8 %": policy("truck wet", trigger=0.08)["total"],
            "robot 4 %": robot_total(capital)}
    other = {"none": (5, 5, 5, 1), "truck 30 d": (2, 4, 2, 4),
             "truck 8 %": (2, 4, 3, 4), "robot 4 %": (5, 3, 4, 2)}
    w = (0.35, w_water) + ((1 - 0.35 - w_water) / 3,) * 3
    lo, hi = min(cost.values()), max(cost.values())
    out = {}
    for k, c in cost.items():
        row = (1 + 4 * (hi - c) / (hi - lo),) + other[k]
        out[k] = (c, row[0], sum(a * b for a, b in zip(w, row)))
    return out


# ------------------------------------------------------------- feeder fault
def feeder_fault(n_box: int = 21, n_str: int = 20) -> dict:
    i_f = (n_box - 1) * n_str * DS.isc
    return {"i": i_f, "own": n_str * DS.isc, "t": (94 * 240 / i_f) ** 2}


# ----------------------------------------------------------- reader's sheet
def reader_case() -> dict:
    """Site B: coldest cell -22 C, hot cell 68 C, latitude 38 deg, inverter
    4.4 MW with an MPPT window from 900 V, 1500 V system."""
    out = {"voc_mod": voc_line(1, -22.0)}
    out["n_max"] = int(1500 // out["voc_mod"])
    hot = at(1000, 68).mpp()
    out["vmp_mod"] = hot[0]
    out["n_min"] = math.ceil((900 + DS.imp * R_PER_STRING) / hot[0])
    n = out["n_max"]
    out["voc"], out["vmp"] = n * out["voc_mod"], n * hot[0]
    out["v_inv"] = out["vmp"] - hot[1] * R_PER_STRING
    out["p_str"] = n * 550
    out["strings"] = 1.2 * 4.4e6 / out["p_str"]
    out["boxes"] = out["strings"] / 20
    for b in (18, 19):
        out[f"ratio{b}"] = b * 20 * out["p_str"] / 4.4e6
    out["noon"] = 90 - 38 - 23.45
    b = math.radians(30)
    length = 2 * 2.278
    # smallest pitch with no shade at a profile angle of 20 deg
    a = math.radians(20)
    out["d20"] = length * (math.cos(b) + math.sin(b) / math.tan(a))
    out["gcr20"] = length / out["d20"]
    return out



# ------------------------------------------------- second round, 2026-12-24
def light_budget() -> dict:
    """Of 100 mW/cm2 of standard light: lost before the cell can use it, lost
    in voltage and curve shape of the ideal cell, lost by our module; and the
    share of each of the four factors in the (log) distance to the ceiling."""
    ideal = 43.3 * 1.12
    eff = 550 / A_MOD / 10
    gap = {"fill": math.log(0.89 / 0.789), "volt": math.log(0.76 / 0.693),
           "cover": math.log(1 / 0.923), "current": math.log(43.3 / 42.2)}
    tot = sum(gap.values())
    return {"photons": 100 - ideal, "ideal_cell": ideal - 29.4,
            "module": 29.4 - eff, "module_eff": eff,
            **{f"gap_{k}": 100 * v / tot for k, v in gap.items()}}


def heat_by_hand(t: float = 65.0) -> dict:
    """V_oc at t from the log formula, with a and I_0 at that temperature."""
    m = at(1000, t)
    return {"a": REF.a * (273 + t) / 298, "i0": m.i_0, "il": m.i_l,
            "voc": m.a * math.log(m.i_l / m.i_0), "wrong_a": REF.a * math.log(
                m.i_l / m.i_0)}


def temperature_maxima() -> dict:
    """The hottest cell of the year by the Faiman model and by the rule of
    the nominal operating temperature: two different hours."""
    h = datapack.load_hourly()
    ta = h["t_air_c"].to_numpy(dtype=float)
    ws2 = pc.wind_at_height(h["ws_100m_ms"].to_numpy(dtype=float), 100, 2)
    g = pvyear10.poa()["poa"]
    tf = pvyear10.strings()["t_cell"]
    tn = ta + g * 25 / 800
    return {name: {"hour": k, "g": g[k], "ta": ta[k], "wind": ws2[k],
                   "faiman": tf[k], "rule": tn[k]}
            for name, k in (("faiman max", int(tf.argmax())),
                            ("rule max", int(tn.argmax())))}


def coldest_window_hour() -> dict:
    """The hour of the lowest string voltage without cable drop."""
    v, i, s = hourly_mpp()
    k = int(np.where(v > 0, v, 99).argmin())
    return {"v": 26 * v[k], "g": s["eff"][k], "tc": s["t_cell"][k]}


def crack_by_leakage(r_sh: float = 10.0, frac: float = 0.10,
                     half: bool = False) -> dict:
    """Loss of a module in a string of 26 and alone. One full cell, or one
    half cell of a half-cut module (two strings of 24 half cells in parallel
    under one bypass diode), loses the share frac. Breakdown -15 V."""
    s = 0.5 if half else 1.0
    f = eb.cell_sdm(1.0, r_sh)
    ok = pc.SDM(f.i_l * s, f.i_0 * s, f.a, f.r_s / s, f.r_sh / s)
    bad = replace(ok, i_l=ok.i_l * (1 - frac))
    cur = np.linspace(6.0, f.i_l * 0.995, 900)
    vf = np.array([eb.cell_voltage(ok, i * s) for i in cur])
    if half:
        x = np.linspace(0.5, ok.i_l * 0.9999, 3000)
        va = np.array([24 * eb.cell_voltage(ok, i) for i in x])
        vb = np.array([23 * eb.cell_voltage(ok, i) + eb.cell_voltage(bad, i)
                       for i in x])
        grid = np.linspace(18, -eb.V_BYP, 4000)
        tot = np.interp(-grid, -va, x) + np.interp(-grid, -vb, x)
        sub = np.interp(cur, tot, grid)
    else:
        sub = 23 * vf + np.array([eb.cell_voltage(bad, i) for i in cur])
    sub = np.maximum(sub, -eb.V_BYP)
    mod_f, mod_w = 72 * vf, 48 * vf + sub
    k = int(np.argmax((25 * mod_f + mod_w) * cur))
    p0 = (mod_f * cur).max()
    return {"string": 100 * (1 - mod_w[k] * cur[k] / (mod_f[k] * cur[k])),
            "alone": 100 * (1 - (mod_w * cur).max() / p0)}


def diffuse_row_loss(gcr: float, tilt: float = 25.0, n: int = 400) -> float:
    """Yearly share (%) of plane light lost because the row ahead hides part
    of the uniform sky from the table, averaged up the slope."""
    b = math.radians(tilt)
    d = 1 / gcr
    s = (np.arange(n) + 0.5) / n
    # elevation of the top edge of the row ahead seen from a point of the row
    hide = np.arctan2((1 - s) * math.sin(b), d - (1 - s) * math.cos(b))
    # view factor from the plane to the sky above that elevation
    full = (1 + math.cos(b)) / 2
    seen = (1 + np.cos(b + hide)) / 2
    share = 1 - seen.mean() / full
    p = pvyear10.poa()
    h = datapack.load_hourly()
    ci, cz, day = pvyear10.geometry()
    g0n = 1361.0 * (1 + 0.033 * np.cos(2 * np.pi * day / 365))
    a_i = h["dni_wm2"].to_numpy(dtype=float) / g0n
    iso = h["dhi_wm2"].to_numpy(dtype=float) * (1 - a_i) * full
    return 100 * share * iso.sum() / p["poa"].sum()


def robot_spread(years: int = 300, seed0: int = 1000) -> dict:
    """Break-even price of a robot over many synthetic soiling years."""
    save = np.array([policy("truck wet", .08, seed=seed0 + k)["total"]
                     - policy("robot dry", .04, seed=seed0 + k)["total"]
                     for k in range(years)])
    p0 = save * ANNUITY / 2100
    p3 = save / 2100 / (1 / ANNUITY + 0.03)
    return {"save": save.mean(), "mean": p0.mean(), "lo": np.percentile(p0, 10),
            "hi": np.percentile(p0, 90), "mean3": p3.mean(),
            "lo3": np.percentile(p3, 10), "hi3": np.percentile(p3, 90)}


def interval_by_search(cost: float, e_day: float, r: float = 0.003,
                       eta: float = 1.0, price: float = 50.0) -> float:
    """Best whole-cycle interval from a long simulated dry season."""
    best = (1e99, 0.0)
    for t in np.arange(4.0, 60.0, 0.1):
        x = 0.0
        for _ in range(60):
            peak = x + r * t
            low, x = x, peak * (1 - eta)
        day = cost / t + price * e_day * (low + peak) / 2
        best = min(best, (day, t))
    return best[1]


SITE_B = {"h": 1750.0, "chain": (0.970, 0.994, 0.978, 0.985), "t_w": 34.0,
          "wire": 0.970, "mod": 9360, "e_day": 26.0, "rate": 0.002}


def site_b_year() -> dict:
    """Yearly energy and washing trigger of one block of site B."""
    b = SITE_B
    heat = 1 - 0.0035 * (b["t_w"] - 25)
    pr = math.prod(b["chain"]) * b["wire"] * heat
    kw = b["mod"] * 0.55
    cost = 0.15 * b["mod"]
    t = t_star(cost, b["e_day"], r=b["rate"], eta=0.95)
    return {"heat": heat, "pr": pr, "y": b["h"] * pr, "kw": kw,
            "mwh": b["h"] * pr * kw / 1e3, "cost": cost, "t": t,
            "trigger": 100 * b["rate"] * t / 0.95}


# ------------------------------------------------------------------ output
def report() -> list[str]:
    ln: list[str] = []
    c = cell_current()
    ln += [f"cells: area {c['cell_area_m2']:.3f} m2 = {100 * c['share']:.1f} % of "
           f"{A_MOD:.3f} m2; J = {c['j_ma_cm2']:.1f} mA/cm2",
           f"efficiency {550 / A_MOD / 10:.1f} %; V_oc per cell {DS.voc / 72:.4f} V; "
           f"V_t {VT * 1e3:.2f} mV"]
    ln.append(f"SDM: I_L {REF.i_l:.4f} I_0 {REF.i_0:.3e} a {REF.a:.4f} R_s "
              f"{REF.r_s:.4f} R_sh {REF.r_sh:.1f}; a ln(I_L/I_0) = "
              f"{REF.a * math.log(REF.i_l / REF.i_0):.2f} V")
    b = balance_mpp()
    ln.append("balance at MPP: " + ", ".join(f"{k} {v:.3f}" for k, v in b.items()))
    ln.append("dV_oc for light: a ln 2 = %.2f V, a ln 10 = %.2f V; I_0 ratio 35/25 C "
              "%.2f, 65/25 C %.0f" % (REF.a * math.log(2), REF.a * math.log(10),
              at(1000, 35).i_0 / REF.i_0, at(1000, 65).i_0 / REF.i_0))
    ln.append(f"gamma: R_s constant {gamma():.3f}, R_s +0.4 %/K {gamma(0.004):.3f} "
              f"%/K")
    for g, t in ((1000, 25), (1000, 45), (1000, 65), (600, 25), (200, 25),
                 (1000, -10), (1000, -15), (1000, 72), (1000, 70)):
        m = at(g, t)
        v, i, p = m.mpp()
        ln.append(f"  G {g} T {t}: Isc {m.isc:.2f} Voc {m.voc:.2f} Vmp {v:.2f} Imp "
                  f"{i:.2f} P {p:.1f}")
    o = one_hour()
    ln.append("hour: " + ", ".join(f"{k} {float(v):.3f}" for k, v in o.items()))
    ln.append(f"  string 26 x V = {26 * o['v']:.0f} V, at the inverter "
              f"{26 * o['v'] - o['i'] * R_PER_STRING:.0f} V; R per string "
              f"{R_PER_STRING:.3f} ohm; STC drop {DS.imp * R_PER_STRING:.1f} V")
    for n, cab, age in ((26, False, 1), (26, True, 1), (25, True, 1),
                        (27, True, 1), (26, True, 0.97), (26, False, 0.97)):
        r = below_floor(n, cab, age)
        ln.append(f"below 933 V: {n} modules, cable {cab}, V x {age}: "
                  f"{r['hours']} h ({r['strong']} above 500 on module), min "
                  f"{r['v_min']:.0f} V, lost {r['lost_pct']:.4f} %")
    f = current_factor()
    ln.append(f"sum x2/sum x: GHI {f['ghi']:.3f}, effective POA {f['eff']:.3f}, "
              f"I_mp {f['i_mp']:.3f}")
    e26, e27 = below_floor(26), below_floor(27)
    ln.append(f"  27 against 26, energy per module: "
              f"{100 * (e27['energy'] / 27 / (e26['energy'] / 26) - 1):+.3f} % "
              "before the floor loss")
    for n in (24, 25, 26, 27, 28):
        ln.append(f"string {n}: Voc -10 {voc_line(n, -10):.0f} -15 "
                  f"{voc_line(n, -15):.0f} -25 {voc_line(n, -25):.0f}; model -15 "
                  f"{n * at(1000, -15).voc:.0f}; Vmp 72 {n * at(1000, 72).mpp()[0]:.0f};"
                  f" T limit {t_limit(n):.1f} C")
    r = rows()
    ln.append("rows: " + ", ".join(f"{k} {v:.3f}" for k, v in r.items())
              + f"; f(12) {shade(12):.3f}, f(10) {shade(10):.3f}")
    for g in (0.3, 0.4, 0.5, 0.6):
        q = row_losses(g)
        ln.append(f"  GCR {g}: " + ", ".join(f"{k} {v:.3f}" for k, v in q.items()))
    ln.append(f"mismatch: curvature c {curvature():.2f}")
    for s in (0.007, 0.02, 0.03, 0.05):
        ln.append(f"  sigma {s}: formula {100 * curvature() * s * s / 2:.3f} %, "
                  f"string of 26 {string_mismatch(s):.3f} %, box (old curve) "
                  f"{100 * em.mismatch_spread(s):.2f} %")
    for d in (0.02, 0.05, 0.10):
        t = two_modules(d)
        ln.append(f"  two modules, one {d:.2f} weaker: {t['pair']:.1f} of "
                  f"{t['sum']:.1f} W, loss {t['loss_pct']:.2f} %, at {t['i']:.2f} A")
    q = cable_share()
    ln.append(f"cables of box 2: {q['stc']:.2f} % at STC, {q['year']:.2f} % of the "
              "year's energy")
    q = yearly_steps()
    ln.append("kWh per kW and year: " + ", ".join(f"{k} {v:.1f}" for k, v in q.items()))
    for x in (0.0, 0.05, 0.10, 0.20, 0.30, 0.50):
        q = cracked_in_string(x)
        ln.append(f"crack {x:.2f}: string I {q['i']:.2f} A, cell {q['vw']:+.2f} V, "
                  f"heat {q['heat']:.0f} W, diode {'on' if q['on'] else 'off'}, "
                  f"module loss {q['loss']:.1f} % (alone {q['loss_alone']:.1f} %, "
                  f"cell {q['vw_alone']:+.2f} V)")
    e = daily_energy()
    dry = e[120:300].mean()
    ln.append(f"energy a day: year {e.mean():.1f}, days 121-300 {dry:.1f} MWh; sum "
              f"{e.sum():.0f}")
    for name, m in lab_d.METHODS.items():
        cost = m["cost"] * 109200
        ln.append(f"  T* {name}: cost {cost:.0f} u, year mean "
                  f"{t_star(cost, 309.3, eta=m['removal']):.1f} d, dry season "
                  f"{t_star(cost, dry, eta=m['removal']):.1f} d")
    for args in ((None, None, None), ("truck wet", None, 30), ("truck wet", None, 14),
                 ("truck wet", .04, None), ("truck wet", .06, None),
                 ("truck wet", .08, None), ("truck wet", .10, None),
                 ("manual dry", None, 10), ("robot dry", None, 2),
                 ("robot dry", None, 12), ("robot dry", .04, None)):
        q = policy(*args)
        ln.append(f"  policy {args}: {q['n']} cleanings, loss {q['loss_pct']:.2f} %, "
                  f"lost {q['lost_u']:,.0f} + cleaning {q['clean_u']:,.0f} = "
                  f"{q['total']:,.0f} u, water {q['water']:,.0f} m3")
    save = policy("truck wet", .08)["total"] - policy("robot dry", .04)["total"]
    ln.append(f"robot saves {save:,.0f} u a year; annuity {ANNUITY:.3f}; break-even "
              f"{save * ANNUITY / 2100:.0f} u a robot without upkeep, "
              f"{save / 2100 / (1 / ANNUITY + 0.03):.0f} u with 3 % upkeep")
    ln.append("best truck trigger at 70 u/MWh: " + ", ".join(
        f"{t} {policy('truck wet', t, price=70)['total']:,.0f}"
        for t in (.04, .06, .07, .08, .10)))
    for cap, w in ((300, .2), (400, .2), (700, .2), (400, .05)):
        ln.append(f"  matrix, robot {cap} u, water weight {w}: " + "; ".join(
            f"{k} {c:,.0f} {a:.1f} {b:.2f}" for k, (c, a, b) in matrix(cap, w).items()))
    q = feeder_fault()
    ln.append(f"feeder fault: {q['i']:.0f} A from 20 boxes, own {q['own']:.1f} A, "
              f"240 mm2 Al holds {q['t']:.1f} s")
    days = pvyear10.dc_power().reshape(365, 24).sum(axis=1)
    snow = [4, 5, 19, 20, 34, 35, 49, 50, 339, 340]
    ln.append(f"snow days: mean {days[snow].mean() / 1e6:.0f} MWh against year mean "
              f"{days.mean() / 1e6:.0f}; lost {0.9 * days[snow].sum() / 1e6:.0f} MWh = "
              f"{90 * days[snow].sum() / days.sum():.2f} %")
    ln.append(f"reader: {', '.join(f'{a} {float(v):.3f}' for a, v in reader_case().items())}")

    def flat(d):
        return ", ".join(f"{a} {float(v):.4g}" for a, v in d.items())
    ln.append("site B: " + flat(site_b_year()))
    ln.append("light budget: " + flat(light_budget()))
    ln.append("heat by hand, 65 C: " + flat(heat_by_hand()))
    for name, q in temperature_maxima().items():
        ln.append(f"{name}: " + flat(q))
    ln.append("lowest voltage hour: " + flat(coldest_window_hour()))
    for r_sh in (10, 30, 100, 300):
        ln.append(f"crack 10 %, full cell {r_sh} ohm: " + flat(crack_by_leakage(r_sh)))
    ln.append("crack 10 %, half cell: " + flat(crack_by_leakage(10, half=True)))
    for g in (0.4, 0.6):
        ln.append(f"sky hidden by the row ahead, GCR {g}: {diffuse_row_loss(g):.3f} %")
    ln.append("feeder fault at 200 W/m2: %.0f A, %.1f times own, %.0f s" % (
        5592 * .2, 5592 * .2 / 279.6, (94 * 240 / (5592 * .2)) ** 2))
    ln.append("robot, 300 synthetic years: " + flat(robot_spread()))
    ln.append("search for the best interval, eta 0.95: %.1f d (truck), eta 0.90: "
              "%.1f d (robot)" % (interval_by_search(16380, dry, eta=.95),
                                  interval_by_search(3276, dry, eta=.90)))
    ln.append("truck trigger scan: " + ", ".join(
        f"{t} {policy('truck wet', t)['total']:,.0f}"
        for t in (.05, .06, .065, .07, .075, .08, .085, .09, .10, .11)))
    return ln


def figure_data() -> None:
    v = np.linspace(0, REF.voc, 160)
    hot, low = at(1000, 65), at(400, 25)
    csv("ch10-r-iv.csv", "v,i,p", [(f"{x:.3f}", f"{float(REF.i(x)):.4f}",
        f"{x * float(REF.i(x)):.2f}") for x in v])
    rows_ = []
    for m, name in ((hot, "hot"), (low, "low"), (REF, "stc")):
        rows_.append((name, [(x, float(m.i(x))) for x in np.linspace(0, m.voc, 120)]))
    for name, pts in rows_:
        csv(f"ch10-r-iv-{name}.csv", "v,i", [(f"{a:.3f}", f"{max(b, 0):.4f}")
                                              for a, b in pts])
    csv("ch10-r-mismatch.csv", "x,p",
        [(f"{100 * s:.2f}", f"{100 * float(REF.v(DS.imp * (1 + s))) * (1 + s) * DS.imp / 550.07:.3f}")
         for s in np.linspace(-0.10, 0.062, 60)])
    v_, i_, _s = hourly_mpp()
    vi = 26 * v_ - i_ * R_PER_STRING
    vi = vi[v_ > 0]
    edges = np.arange(880, 1241, 20)
    cnt, _e = np.histogram(vi, edges)
    csv("ch10-r-window.csv", "v,h", [(int(a + 10), int(b))
                                      for a, b in zip(edges[:-1], cnt)])
    rr = [(g, row_losses(g)) for g in np.arange(0.30, 0.651, 0.05)]
    csv("ch10-r-rows.csv", "gcr,linear,half,full",
        [(f"{g:.2f}", f"{q['linear']:.3f}", f"{q['half']:.3f}", f"{q['full']:.3f}")
         for g, q in rr])
    h = datapack.load_hourly()
    ci, _, rot, n = em.tracker_geometry()
    dni, dhi, ghi = (h[c].to_numpy(dtype=float) for c in ("dni_wm2", "dhi_wm2", "ghi_wm2"))
    _, cz, _ = pvyear10.geometry()
    a_i = dni / (1361.0 * (1 + 0.033 * np.cos(2 * np.pi * n / 365)))
    rb = np.divide(ci, cz, out=np.zeros_like(ci), where=cz > 0.087)
    tr = (dni * ci + dhi * (a_i * rb + (1 - a_i) * (1 + np.cos(rot)) / 2)
          + 0.2 * ghi * (1 - np.cos(rot)) / 2)
    fx = pvyear10.poa()["poa"]
    day = slice(24 * 173, 24 * 174)
    csv("ch10-r-tracker.csv", "h,fixed,track",
        [(k + 0.5, f"{a:.0f}", f"{b:.0f}") for k, (a, b) in
         enumerate(zip(fx[day], tr[day]))])
    cr = [(x, cracked_in_string(x)) for x in (0, .02, .04, .05, .06, .08, .1, .13, .16,
                                              .2, .25, .3, .35, .4, .45, .5)]
    csv("ch10-r-crack.csv", "x,alone,string",
        [(f"{100 * x:.0f}", f"{q['loss_alone']:.2f}", f"{q['loss']:.2f}")
         for x, q in cr])
    d = [(t, 1 / t * 16380, 0.003 * (1 / 0.95 - 0.5) * 50 * 309.3 * t)
         for t in range(5, 61)]
    csv("ch10-r-cleaning.csv", "t,clean,lost,sum",
        [(t, f"{a:.0f}", f"{b:.0f}", f"{a + b:.0f}") for t, a, b in d])


if __name__ == "__main__":
    figure_data()
    emit("lessons", report())
