"""Chapter 19 (rewrite of 2026-12): the numbers of the lessons, worked
examples and project sheet, and the data of the new figures.

    python -m companion.ch19.lessons

Writes expected/lessons.txt and diagrams/data/ch19-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch19 import lab_d, lab_h
from companion.ch19 import sources as src
from companion.ch19.common import csv, emit
from companion.ch19.examples_f import power_limits
from companion.ch19.examples_p import R_RACK, lcos
from plantp import datapack, storage as st
from plantp.wind import rainflow

C, T, F = src.LFP, src.THERMAL, src.FADE
N = 39936                                      # cells
N_RACK, RACKS, BOXES = 416, 12, 8
N_BOX = N_RACK * RACKS
ETA = math.sqrt(0.86)
R = C.r0 + C.r1                                # 0.40 mohm, steady
# Power at the cell terminals (MW) for 20 MW at the grid: converter and MV
# path only. sqrt(0.86) also holds the cell's own loss and the auxiliaries;
# with it here the cell loss would be counted twice.
PATH = src.PCS_ETA * src.MV_ETA
P_DIS, P_CHG = 20.0 / PATH, 20.0 * PATH
RATE = 0.07                                    # the book's teaching rate
GROWTH = {"new": 1.0, "mid": 1.3, "old": 1.8}  # resistance against new


# ------------------------------------------------------------ cell
def current(p_mw: float, soc: float, growth: float = 1.0,
            discharge: bool = True, cells: int = N) -> float:
    """Cell current (A) for a DC power of the whole battery: the smaller
    root of p = (v -/+ i R) i."""
    p, v, r = p_mw * 1e6 / cells, float(st.ocv(soc)), R * growth
    if discharge:
        return (v - math.sqrt(v * v - 4 * r * p)) / (2 * r)
    return (-v + math.sqrt(v * v + 4 * r * p)) / (2 * r)


def box_heat(i: float, growth: float, cells: int = N_BOX) -> float:
    """Joule heat of one container, kW."""
    return cells * i * i * R * growth / 1000.0


# ------------------------------------------------------------ round trip
def ledger(growth: float = 1.0, pcs: float = src.PCS_ETA) -> dict:
    """AC round trip at 0.5 C from the losses of each stage."""
    cell = st.Cell(C.q_ah, C.r0 * growth, C.r1 * growth, C.c1 / growth)
    dc = st.round_trip(cell, 0.5)
    return {"cell": dc, "pcs": pcs ** 2, "mv": src.MV_ETA ** 2,
            "ac": dc * pcs ** 2 * src.MV_ETA ** 2}


# ------------------------------------------------------------ thermal year
@lru_cache(None)
def duty() -> dict:
    return lab_d.year()


@lru_cache(None)
def weather():
    t = datapack.load_hourly()["t_air_c"].to_numpy(float)
    hour = np.arange(8760) % 24
    sun = np.clip(np.sin(np.pi * (hour - 6) / 12), 0, None) * T["solar_kw_peak"]
    return t, hour, sun


@lru_cache(None)
def heat_year(growth: float, racks: int = RACKS) -> np.ndarray:
    """Hourly Joule heat of a container under the real duty of the year.
    An hour with less than 20 MWh is taken as full power for part of the
    hour: averaging its power would hide a sixth of the heat."""
    y = duty()
    soc = y["soc"] / 40.0
    mid = (np.r_[0.1, soc[:-1]] + soc) / 2
    cells = racks * N_RACK * BOXES
    q = np.zeros(8760)
    for k in np.flatnonzero(y["ch"] + y["dis"] > 0):
        up = y["ch"][k] > 0
        part = (y["ch"][k] + y["dis"][k]) / 20.0
        i = current(P_CHG if up else P_DIS, mid[k], growth, not up, cells)
        q[k] = part * box_heat(i, growth, racks * N_RACK)
    return q


def cooling(growth: float, hvac: float, racks: int = RACKS):
    t, _, sun = weather()
    return st.container_heat(t, heat_year(growth, racks), T["ua_kw_k"],
                             T["c_kwh_k"], hvac, T["setpoint"], sun,
                             T["aux_kw"])


def heating(keep: float = 10.0) -> np.ndarray:
    t, _, _ = weather()
    return np.clip(T["ua_kw_k"] * (keep - t), 0, None)


def aux(growth: float = 1.3, cop: float = 3.0) -> dict:
    """Auxiliary electricity of the eight containers, year and peaks."""
    _, rem = cooling(growth, 120.0)
    warm = heating()
    return {"cool_mwh": BOXES * rem.sum() / cop / 1000,
            "heat_mwh": BOXES * warm.sum() / 1000,
            "bms_mwh": BOXES * 0.5 * 8.76,
            "cool_kw": BOXES * rem.max() / cop,
            "cool_mean_kw": BOXES * rem.mean() / cop,
            "heat_kw": BOXES * warm.max(),
            "hours_cold": int((warm > 0).sum()),
            "rem": rem, "warm": warm}


def idle() -> np.ndarray:
    """Hourly electricity (kW) of the eight containers when the battery does
    no work: control, cooling of walls, sun and devices, winter heating."""
    t, _, sun = weather()
    _, rem = st.container_heat(t, np.zeros(8760), T["ua_kw_k"], T["c_kwh_k"],
                               120.0, T["setpoint"], sun, T["aux_kw"])
    return BOXES * (0.5 + rem / 3.0 + heating())


def cycle(growth: float = 1.0, dt: float = 2.0) -> dict:
    """One cycle 10-90-10 % at 20 MW at the grid, by small steps: energy
    out of and into the grid, and each loss on its own (MWh)."""
    r = {"heat_out": 0.0, "heat_in": 0.0}
    for up in (False, True):
        s, e, q = (.1, 0.0, 0.0) if up else (.9, 0.0, 0.0)
        while (s < .9) if up else (s > .1):
            i = current(P_CHG if up else P_DIS, s, growth, not up)
            q += N * i * i * R * growth * dt / 3.6e9
            e += 20.0 * dt / 3600
            s += (1 if up else -1) * i * dt / 3600 / C.q_ah
        r["in" if up else "out"], r["heat_in" if up else "heat_out"] = e, q
    r["path"] = r["in"] * (1 - PATH) + r["out"] * (1 / PATH - 1)
    return r


def hottest(growth: float = 1.8) -> dict:
    """Heat of a container (kW) in the hottest hour of the midday charge and
    of the evening discharge."""
    t, hour, sun = weather()
    out = {}
    for name, lo, hi, p, dis in (("noon", 10, 15, P_CHG, False),
                                 ("evening", 18, 22, P_DIS, True)):
        k = np.flatnonzero((hour >= lo) & (hour < hi))
        k = k[np.argmax(t[k])]
        i = current(p, .5, growth, dis)
        out[name] = {"t": t[k], "i": i, "cell": box_heat(i, growth), "sun": sun[k],
                     "wall": 1.5 * (t[k] - 25),
                     "sum": box_heat(i, growth) + 3 + sun[k] + 1.5 * (t[k] - 25)}
    return out


def value_of_year(lo: float = .1, hi: float = .9) -> dict:
    """Delivery and revenue with the battery. Charge that comes from output
    above the export limit was never delivered, so it is not subtracted."""
    old = lab_d.LO, lab_d.HI
    try:
        lab_d.LO, lab_d.HI = 40 * lo, 40 * hi
        y = lab_d.year()
    finally:
        lab_d.LO, lab_d.HI = old
    r = y["r"]
    cut = np.where(r["outage"], 0, np.clip(np.asarray(r["poc"], float) - 100, 0, None))
    free = np.minimum(cut, y["ch"])
    net = np.asarray(r["net"], float)
    out = net - (y["ch"] - free) + y["dis"]
    p = np.asarray(src.prices(), float)
    return {"net": net.sum() / 1e3, "with": out.sum() / 1e3, "free": free.sum(),
            "cut": cut.sum(), "ch": y["ch"].sum(), "dis": y["dis"].sum(),
            "rev0": (p * net).sum() / 1e3, "rev1": (p * out).sum() / 1e3,
            "gain": (p * (out - net)).sum() / 1e3}


def end_with_depth(e_nom: float, years: int = 15, need: float = 25.0) -> float:
    """Energy at the POC after some years when the real depth of the nightly
    cycle sets the cycle fade (a larger battery cycles less deeply)."""
    soh = 1.0
    cyc = 0.0
    for y in range(1, years + 1):
        d = need / ETA / (e_nom * soh)
        cyc += 365 * F["loss_at_life"] * d ** F["k"] / F["n100"]
        soh = 1 - float(st.calendar_fade(y, 25.0, .36, F["k25"], F["ea_ev"])) - cyc
    return usable(e_nom, soh)


def series_voltage(n: int, growth: float = 1.8) -> float:
    """Rack voltage at the floor, full power, n cells in series and the same
    number of racks: fewer cells must each give more."""
    c = n * RACKS * BOXES
    return n * P_DIS * 1e6 / c / current(P_DIS, .1, growth, True, c)


def leak_gap(day: float, soc: float) -> float:
    """Open-circuit voltage gap (mV) of the leaking cell when the rest of the
    string stands at soc; the balancer takes part of the gap back."""
    behind = (49e-3 * 24 - .2) / C.q_ah * day
    return 1000 * float(st.ocv(soc) - st.ocv(max(soc - behind, 0.0)))


def rack_share(seed: int = 1991) -> np.ndarray:
    """Currents (A) of twelve parallel racks whose resistances spread 5 %."""
    r = R_RACK * np.random.default_rng(seed).normal(1.0, 0.05, RACKS)
    return (1 / r) / (1 / r).sum() * RACKS * current(P_DIS, .5)


def rise_time(q_net: float, dt: float = 10.0) -> float:
    """Minutes for a container to warm by dt with a net heat q_net (kW)
    at the start; the walls lose more as it warms."""
    tau = T["c_kwh_k"] / T["ua_kw_k"]
    return -60 * tau * math.log(1 - dt * T["ua_kw_k"] / q_net)


# ------------------------------------------------------------ SOC
def month_of_counting(offset: float, reset: bool, seed: int = 1994):
    """Error of the SOC estimate (%-points) over 30 days, 5-minute steps:
    one cycle a day, offset of the sensor, reset at rest near empty."""
    i_day = np.concatenate([np.full(19, .5 * C.q_ah), np.zeros(12),
                            np.full(19, -.5 * C.q_ah), np.zeros(238)])
    cur = np.tile(i_day, 30)
    true = st.coulomb_count(cur, 300.0, C.q_ah, 0.9)
    rng, s, est = np.random.default_rng(seed), 0.9, np.empty(len(cur))
    for k, i in enumerate(cur):
        s -= (i + offset) * 300.0 / 3600 / C.q_ah
        if reset and k % 288 == 25:
            s = float(st.soc_from_ocv(float(st.ocv(true[k])) + rng.normal(0, .002)))
        est[k] = s
    return 100 * (est - true)


# ------------------------------------------------------------ life
def yearly_cycle_fade() -> float:
    cyc = rainflow(lab_d.turning(duty()["soc"] / 40.0))
    return st.cycle_fade(cyc, F["n100"], F["k"], F["loss_at_life"])


def health(year, temp: float = 25.0):
    soc = duty()["soc"].mean() / 40.0
    return 1 - st.calendar_fade(year, temp, soc, F["k25"], F["ea_ev"]) \
        - yearly_cycle_fade() * np.asarray(year, float)


def health_band(years, n: int = 4000, seed: int = 1919):
    """P90, P50, P10 of health with uncertain constants (first draft's
    spreads: 30 %, 30 %, 10 % lognormal)."""
    rng = np.random.default_rng(seed)
    a = rng.lognormal(0, .3, n)
    n100 = F["n100"] * rng.lognormal(0, .3, n)
    kk = F["k"] * rng.lognormal(0, .1, n)
    soc = duty()["soc"] / 40.0
    d = 0.8
    cyc = 365 * F["loss_at_life"] * d ** kk / n100
    cal = float(st.calendar_fade(1, 25.0, soc.mean(), F["k25"], F["ea_ev"]))
    out = {}
    for y in years:
        h = 1 - a * cal * math.sqrt(y) - cyc * y
        out[y] = (*np.percentile(h, [10, 50, 90]), float((h < .8).mean()))
    return out


# ------------------------------------------------------------ sizing
def usable(e_nom: float, soh: float, window: float = 0.8) -> float:
    return e_nom * window * ETA * soh


def short_year(e_nom: float, need: float, fade: float) -> float:
    return (1 - need / usable(e_nom, 1.0)) / fade


def with_blocks(year: int, adds, e_nom=40.0, step=4.0, fade=0.02) -> float:
    e = e_nom * (1 - fade * year) + sum(step * (1 - fade * (year - y))
                                        for y in adds if y <= year)
    return usable(e, 1.0)


# ------------------------------------------------------------ propagation
def chain(p: float, side: int = 26) -> float:
    return 1 + 2 * sum(p ** k for k in range(1, side + 1))


# ------------------------------------------------------------ outputs
def main() -> None:
    o = []
    add = o.append
    add("-- cell and energy")
    add(f"cell {C.q_ah * 3.2 / 1000:.4f} kWh; system {N * C.q_ah * 3.2 / 1e6:.2f} MWh")
    for s in (.1, .2, .5, .8, .9):
        add(f"OCV {s:.1f}: {float(st.ocv(s)):.3f} V, slope {10 * float(st.ocv_slope(s)):.2f} mV/%"
            f"; NMC {float(st.ocv(s, 'NMC')):.3f} V, {10 * float(st.ocv_slope(s, 'NMC')):.2f}")
    for c in (.25, .5, 1, 2):
        d = st.discharge(C, c)
        add(f"{c} C: {d['wh']:.0f} Wh, {d['v_mean']:.3f} V")
    add("-- cell current at full power")
    for name, g in GROWTH.items():
        for s in (.5, .1):
            i = current(P_DIS, s, g)
            add(f"discharge {name} SOC {s}: {i:.1f} A, {P_DIS * 1e6 / N / i:.3f} V,"
                f" rack {N_RACK * P_DIS * 1e6 / N / i:.0f} V, box {box_heat(i, g):.1f} kW")
        i = current(P_CHG, .5, g, False)
        add(f"charge {name} SOC 0.5: {i:.1f} A, box {box_heat(i, g):.1f} kW")
    add("-- round trip at 0.5 C")
    for name, g in GROWTH.items():
        l = ledger(g)
        add(f"{name}: cell {100 * l['cell']:.2f} pcs {100 * l['pcs']:.2f} mv"
            f" {100 * l['mv']:.2f} ac {100 * l['ac']:.2f} %")
    add("part load, converter curve of chapter 9 scaled to 98 % at full power, with"
        " the MV path, new cell: " + ", ".join(f"{p} MW {100 * x:.1f} %" for p, x in (
            (p, st.round_trip(C, 0.5 * p / 20) * src.MV_ETA ** 2
             / (1 + (1 / e - 1) * (1 / .98 - 1) / (1 / .9830 - 1)) ** 2)
            for p, e in ((2, .9694), (5, .9834), (10, .9860), (20, .9830)))))
    add("-- container temperature, real duty of the year")
    for g in (1.0, 1.3, 1.8):
        for hv in (60.0, 100.0, 120.0):
            t_in, rem = cooling(g, hv)
            add(f"growth {g} hvac {hv:.0f}: max {t_in.max():.1f} C, hours > 30:"
                f" {int((t_in > 30.0).sum())}, peak removed {rem.max():.0f} kW")
    for g in (1.0, 1.3, 1.8):
        a = aux(g)
        add(f"aux growth {g}: cooling {a['cool_mwh']:.0f}, heating {a['heat_mwh']:.0f}, bms"
            f" {a['bms_mwh']:.0f} MWh; cooling peak {a['cool_kw']:.0f} mean"
            f" {a['cool_mean_kw']:.0f} kW; heating peak {a['heat_kw']:.0f} kW,"
            f" cold hours {a['hours_cold']}")
    a = aux()
    dis, ch = duty()["dis"].sum(), duty()["ch"].sum()
    for name, x in (("cooling+bms", a["cool_mwh"] + a["bms_mwh"]),
                    ("all", a["cool_mwh"] + a["bms_mwh"] + a["heat_mwh"])):
        l = ledger(1.3)["ac"]
        add(f"aux {name}: {x:.0f} MWh = {100 * x / dis:.1f} % of {dis:.0f}; round trip mid-life"
            f" {100 * l:.1f} -> {100 * l * (1 - x / dis):.1f} %")
    t, hour, _ = weather()
    eve = t[(hour >= 18) & (hour < 22)].max()
    i = current(P_DIS, .5, 1.8)
    q = box_heat(i, 1.8)
    steady = q + 3 + 1.5 * (eve - 25)
    add(f"hottest evening {eve:.1f} C, hottest hour {t.max():.1f}, coldest {t.min():.1f}")
    add(f"steady heat, old, hottest evening: {q:.0f} + 3 + {1.5 * (eve - 25):.0f} = {steady:.0f} kW")
    add(f"one of two 60 kW units left: {rise_time(steady - 60):.0f} min for +10 K")
    for k, x in hottest().items():
        add(f"{k}: {x['t']:.1f} C, {x['i']:.0f} A, cells {x['cell']:.0f} + 3 + sun"
            f" {x['sun']:.0f} + walls {x['wall']:.0f} = {x['sum']:.0f} kW")
    add(f"new battery, same evening: cells {box_heat(current(P_DIS, .5), 1):.0f}, sum"
        f" {box_heat(current(P_DIS, .5), 1) + 3 + 1.5 * (eve - 25):.0f} kW")
    add("-- one cycle at 20 MW, small steps: charge less delivery is the sum of the losses")
    for name, g in GROWTH.items():
        x = cycle(g)
        add(f"{name}: out {x['out']:.2f}, in {x['in']:.2f}, ratio {100 * x['out'] / x['in']:.1f} %;"
            f" cells {x['heat_out'] + x['heat_in']:.2f} + path {x['path']:.2f} ="
            f" {x['heat_out'] + x['heat_in'] + x['path']:.2f}; in - out {x['in'] - x['out']:.2f} MWh")
    add("-- idle battery, eight containers")
    z, td = idle(), t.reshape(365, 24).mean(1)
    zd = z.reshape(365, 24).mean(1)
    mild = (td > 15) & (td < 20)
    zw = np.array([z[24 * d:24 * d + 168].mean() for d in range(359)])
    tw = np.array([td[d:d + 7].mean() for d in range(359)])
    add(f"mean of the year {z.mean():.0f} kW, {z.sum() / 1000:.0f} MWh; days of 15-20 C:"
        f" {zd[mild].mean():.1f} kW; hottest week {tw.max():.0f} C {zw[tw.argmax()]:.0f} kW;"
        f" coldest week {tw.min():.0f} C {zw[tw.argmin()]:.0f} kW")
    add("   a week in MWh: " + ", ".join(f"{168 * x / 1000:.1f}" for x in (
        zd[mild].mean(), zw[tw.argmax()], zw[tw.argmin()])) + f"; self-discharge"
        f" {7 * 11e-3 * 24 / C.q_ah * 40.13:.2f}")
    add("-- racks in parallel")
    s12 = rack_share()
    add(f"{s12.min():.0f} to {s12.max():.0f} A, mean {s12.mean():.0f}; rack {R_RACK:.3f} ohm;"
        f" 10 against 15 %: {N_RACK * float(st.ocv(.15) - st.ocv(.1)):.1f} V,"
        f" {N_RACK * float(st.ocv(.15) - st.ocv(.1)) / 2 / R_RACK:.0f} A")
    add("series count at the floor, same racks: " + ", ".join(
        f"{n}: {series_voltage(n):.0f} V" for n in (360, 377, 378, 416)))
    add("-- life")
    add(f"cycle fade a year {100 * yearly_cycle_fade():.2f} %")
    for y in (1, 5, 10, 15, 20):
        add(f"health year {y}: {100 * float(health(y)):.1f} %")
    hb = health_band(range(1, 21))
    for y in (5, 10, 15):
        add(f"band year {y}: P90 {100 * hb[y][0]:.1f} P50 {100 * hb[y][1]:.1f} P10"
            f" {100 * hb[y][2]:.1f}; below 80 %: {100 * hb[y][3]:.0f} %")
    add("the year each band line falls below 84 %: " + ", ".join(
        str(next(y for y in range(1, 21) if hb[y][k] < 25 / usable(40.13, 1))) for k in range(3)))
    for tt in (35.0, 40.0):
        add(f"stored full ten years at {tt:.0f} C:"
            f" {100 * float(st.calendar_fade(10, tt, 1.0, F['k25'], F['ea_ev'])):.1f} %")
    add("-- the year with the battery")
    for w in ((.2, .8), (.1, .9), (.05, .95)):
        x = value_of_year(*w)
        add(f"window {w}: net {x['net']:.2f} -> {x['with']:.2f} GWh; charge {x['ch']:.0f}, of it"
            f" {x['free']:.0f} from {x['cut']:.0f} MWh above the limit; revenue {x['rev0']:.0f} ->"
            f" {x['rev1']:.0f}, +{x['gain']:.0f} k u")
    add("-- sizing")
    add(f"new at POC {usable(40, 1):.2f}; short after {short_year(40, 25, .02):.2f} y;"
        f" oversize {25 / (.8 * ETA * .7):.1f} MWh")
    g8, g13 = (.96 / (1 + RATE)) ** 8, (.96 / (1 + RATE)) ** 13
    big = 250 * 25 / (.8 * ETA * .7)
    add(f"augment {10000 + 1000 * (g8 + g13):.0f}, oversize {big:.0f} k u,"
        f" gap {big - 10000 - 1000 * (g8 + g13):.0f} = {100 * (1 - (10000 + 1000 * (g8 + g13)) / big):.1f} %")
    for e in (44.0, 45.0):
        add(f"{e:.0f} MWh with its real depth: {end_with_depth(e):.1f} MWh in year 15;"
            f" augment cheaper by {100 * (1 - (10000 + 1000 * (g8 + g13)) / (250 * e)):.1f} %")
    ann = RATE / (1 - (1 + RATE) ** -15)
    cost = 40.13 * 250 + 20 * 150
    gain = value_of_year()["gain"]
    add(f"yearly cost {cost:.0f} x ({ann:.4f} + 0.02) = {cost * (ann + .02):.0f} k u; shares"
        f" {100 * gain / cost / (ann + .02):.0f} and {100 * 455 / cost / (ann + .02):.0f} %")
    add(f"sums over 15 years: v^y {sum((1 + RATE) ** -y for y in range(1, 16)):.3f},"
        f" y v^y {sum(y * (1 + RATE) ** -y for y in range(1, 16)):.2f}")
    for k, off in (("X", (12500., .025, .85, .025)), ("Y", (14000., .020, .88, .018))):
        c, en = lcos(*off, rate=RATE)
        add(f"offer {k}: cost {c * en / 1000:.0f} k u, energy {en:.0f} MWh, {c:.1f} u/MWh,"
            f" with charging at 35: {c + 35 / off[2]:.1f}")
    for y in (7, 8, 12, 13, 15):
        add(f"year {y}: no blocks {with_blocks(y, []):.2f}, with 8/13 {with_blocks(y, (8, 13)):.2f}")
    add("-- offer of sheet BAT-001: 13 racks, 2.5 %/yr, HVAC 100 kW")
    e = 13 * 8 * N_RACK * C.q_ah * 3.2 / 1e6
    add(f"nominal {e:.2f} MWh; new at POC {usable(e, 1):.2f}; short after"
        f" {short_year(e, 25, .025):.2f} y; year 10 {usable(e, .75):.2f} MWh")
    i13 = current(P_DIS, .5, 1.8, True, 13 * 8 * N_RACK)
    q13 = box_heat(i13, 1.8, 13 * N_RACK)
    add(f"old: {i13:.1f} A, {q13:.0f} kW + 3 + {1.5 * (eve - 25):.0f} = {q13 + 3 + 1.5 * (eve - 25):.0f};"
        f" year with 100 kW: max {cooling(1.8, 100.0, 13)[0].max():.1f} C;"
        f" with 120: {cooling(1.8, 120.0, 13)[0].max():.1f} C")
    add(f"bus fault {13 * 1352 / .108 / 1000:.0f} kA")
    adds, _ = st.augmentation(e, 25 / ETA, .8, lambda y: .025 * max(y, 0), 15, 4.0)
    add(f"blocks of 4 MWh needed in years {adds}")
    adds, _ = st.augmentation(e, 25 / ETA, .8, lambda y: .02 * max(y, 0), 15, 4.0)
    add(f"  with 2 %/yr {adds}")
    add("-- wear")
    e_life = float(F["n100"] * .8 ** -F["k"]) * .8 * ETA
    add(f"energy to 80 % health per MWh nominal {e_life:.0f} MWh; 250 k u -> {250e3 / e_life:.0f} u/MWh")
    pr = lab_h.daily_prices()
    spread = pr[:, 18:22].mean(axis=1) - pr[:, 10:15].mean(axis=1) / .86
    add("daily margin after losses: " + ", ".join(
        f">{w}: {int((spread > w).sum())} d" for w in (0, 10, 20, 30)))
    add("-- leak and balancing")
    gap = 49e-3 * 24 / C.q_ah
    add(f"extra leak 49 mA: {100 * gap:.3f} %/day = {49e-3 * 24:.2f} Ah; teaching bleed 0.1 A x 2 h ="
        f" 0.2 Ah = {100 * .2 / C.q_ah:.3f} %/day; net {100 * (gap - .2 / C.q_ah):.2f} %/day")
    for d in (5, 9, 20, 35):
        add(f"day {d}: behind {100 * (gap - .2 / C.q_ah) * d:.1f} points; gap at 90 %"
            f" {leak_gap(d, .9):.0f} mV, at 10 % {leak_gap(d, .1):.0f} mV")
    add(f"empty at the floor on day {.1 / (gap - .2 / C.q_ah):.0f}")
    add("-- propagation")
    for p in (.3, .5, .7, .9):
        add(f"p {p}: {chain(p):.1f} cells; infinite row {1 + 2 * p / (1 - p):.1f}")
    emit("lessons", o)

    # ---- figure data
    s = np.linspace(0, 1, 101)
    csv("ch19-r-ocv.csv", "s,lfp,nmc", [(int(round(100 * q)), f"{float(st.ocv(q)):.4f}",
                                         f"{float(st.ocv(q, 'NMC')):.4f}") for q in s])
    rows = {c: st.discharge(C, c) for c in (.25, 1, 2)}
    for c, d in rows.items():
        k = np.linspace(0, len(d["v"]) - 1, 80).astype(int)
        csv(f"ch19-r-rate{str(c).replace('.', '')}.csv", "ah,v",
            [(f"{314 * (1 - d['soc'][j]):.1f}", f"{d['v'][j]:.4f}") for j in k])
    csv("ch19-r-power.csv", "t,d,c", [
        (int(k), *(f"{min(v * N / 1e6, 20):.2f}" for v in power_limits(.5, k)))
        for k in (-10.0, 0.0, 10.0, 25.0, 45.0, 55.0)])
    e0, e1 = month_of_counting(.05, False), month_of_counting(.05, True)
    csv("ch19-r-soc.csv", "d,no,reset", [(f"{k / 288:.3f}", f"{-e0[k]:.3f}", f"{-e1[k]:.3f}")
                                          for k in range(0, len(e0), 24)])
    y = np.linspace(0, 20, 41)
    csv("ch19-r-cal.csv", "y,a,b,c", [(q, *(f"{100 * float(st.calendar_fade(q, tt, .5)):.2f}"
                                             for tt in (15, 25, 35))) for q in y])
    rows = [(0, 100, 100, 100, 100)] + [
        (k, *(f"{100 * v:.2f}" for v in hb[k][:3]), 100 - 2 * k) for k in range(1, 21)]
    csv("ch19-r-health.csv", "y,lo,mid,hi,pack", rows)
    t_all, _, _ = weather()
    c60, _ = cooling(1.8, 60.0)
    c120, _ = cooling(1.8, 120.0)
    k0 = int(np.argmax(np.convolve(t_all, np.ones(96), "valid"))) // 24 * 24
    csv("ch19-r-temp.csv", "h,out,a,b", [(k, f"{t_all[k0 + k]:.2f}", f"{c60[k0 + k]:.2f}",
                                           f"{c120[k0 + k]:.2f}") for k in range(96)])
    mon = np.minimum(np.arange(8760) // 730, 11)
    csv("ch19-r-aux.csv", "m,cool,warm", [
        (m + 1, f"{BOXES * a['rem'][mon == m].sum() / 3000:.1f}",
         f"{BOXES * a['warm'][mon == m].sum() / 1000:.1f}") for m in range(12)])
    grid = []
    for q in range(16):
        grid.append((q, f"{with_blocks(q, []):.2f}", f"{with_blocks(q, (8, 13)):.2f}"))
    csv("ch19-r-size.csv", "y,none,add", grid)
    d0 = 24 * 180
    yr = duty()
    csv("ch19-r-day.csv", "h,net,ch,dis,soc", [
        (k, *(f"{x[d0 + min(k, 23)]:.2f}" for x in (yr["r"]["net"], yr["ch"], yr["dis"], yr["soc"])))
        for k in range(25)])
    srt = np.sort(spread)[::-1]
    csv("ch19-r-spread.csv", "d,s", [(k + 1, f"{srt[k]:.2f}") for k in range(0, 365, 4)])
    csv("ch19-r-defect.csv", "day,top,floor", [
        (f"{d / 2:.1f}", f"{leak_gap(d / 2, .9):.2f}", f"{leak_gap(d / 2, .1):.2f}")
        for d in range(0, 101)])
    csv("ch19-r-pulse.csv", "t,v", [(-20, "3.2500"), (0, "3.2500")] + [
        (k / 2, f"{float(st.ocv(.5)) - 157 * (C.r0 + C.r1 * (1 - math.exp(-k / 2 / 30))):.4f}")
        for k in range(0, 241, 4)] + [
        (120 + k / 2, f"{float(st.ocv(.5)) - 157 * C.r1 * (1 - math.exp(-4)) * math.exp(-k / 2 / 30):.4f}")
        for k in range(0, 201, 4)])
    csv("ch19-r-chain.csv", "p,n", [(f"{p:.2f}", f"{chain(p):.2f}") for p in np.linspace(0, .95, 96)])


if __name__ == "__main__":
    main()
