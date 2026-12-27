"""Chapter 18 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet AR-001.

    python -m companion.ch18.lessons

Writes expected/lessons.txt and diagrams/data/ch18-r-*.csv. The first-draft
programs stay as they were (other chapters import them). Corrected inputs
stand here: money at 70 u/MWh, 7 %, 25 years; one main transformer carries
57 MW at the connection point (chapter 7); PV block centres outside the
public strip at x = 7.6 km (chapter 14); two transformers in the breakdown.
Teaching values A-286 to A-289, energy model 15.1.
Round two (2026-12-24): 400 mm2 cable in every three-unit section; the limit of
a busbar half follows from power factor 0.95 at the connection point.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from scipy.stats import poisson

from companion.ch10 import lab_d as l10
from companion.ch14 import lab_d as l14, sources as s14
from companion.ch15 import sources as s15
from companion.ch18 import examples_a as ea, examples_g as eg, examples_h as eh
from companion.ch18 import examples_i as ei, lab_d, sources as src
from companion.ch18.common import DATA, EXPECTED
from plantp import architecture as ar, siting as st, yieldmodel as ym
from plantp.yieldrisk import annuity

OUT: list[str] = []
C, R, E = src.COST, src.REL, src.EFF
PRICE, RATE, YEARS, OPEX = 70.0, 0.07, 25, 0.02
ANN = annuity(RATE, YEARS)
YEARLY = 1.0 / ANN + OPEX          # yearly cost of one unit of capital
PF = 0.95
Q_UNITS = 48.9                     # Mvar the units give at 100 MW (chapter 7)
PF_UNIT = 100 / math.hypot(100, Q_UNITS)       # about 0.90 at the units
PF_BUS = 100 / 109.2               # 33 kV bus at 100 MW (chapter 7): 0.916
ONE_OUT = 57.14                    # MW at the POC with one 63 MVA unit (ch 7)
FACTOR = 0.675                     # cable rating in the trench (chapter 24)
KM = 7.06                          # 132 kV line
NO_OUT = np.zeros(8760, bool)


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


def year() -> dict:
    return s15.plant_year()


def export() -> np.ndarray:
    """Power at the connection point after the 100 MW limit, MW."""
    return np.minimum(year()["poc"], 100.0).clip(0, None)


def value(mwh: float) -> float:
    """Thousand units of money a year."""
    return mwh * PRICE / 1000.0


# ------------------------------------------------------------- A modes
def island_source(run_kw: float, pf: float = 0.9, motor_kw: float = 30.0,
                  start: float = 6.0, eff_pf: float = 0.85,
                  start_pf: float = 0.35) -> dict:
    """kVA of a source that carries run_kw and starts one motor."""
    run = run_kw / pf
    kick = motor_kw / eff_pf * start
    q = run_kw * math.tan(math.acos(pf)) + kick * math.sin(math.acos(start_pf))
    p = run_kw + kick * start_pf
    return {"run": run, "start": kick, "sum": run + kick,
            "exact": math.hypot(p, q)}


def dip(start_kva: float, source_kva: float, x: float = 0.20) -> float:
    """Voltage dip, per cent, of a small generator when a motor starts
    (transient reactance x on the generator's own rating)."""
    return 100 * start_kva / (source_kva / x + start_kva)


def modes() -> None:
    for name, kw in (("substation", 80.0), ("battery only", 220.0), ("all in one", 300.0)):
        say(f"island {name}", run=kw / 0.9, with_margin=1.25 * kw / 0.9)
    for kva in (100.0, 125.0, 150.0):                # start of the cooling compressor
        say(f"island dip on {kva:.0f} kVA", direct=dip(120.0, kva), soft=dip(77.4, kva))
    # one 5 MVA battery block, 10 MWh nominal, half full, floor 10 %, discharge 0.93;
    # coldest 24 h of the battery's own load 3.44 MWh (chapter 20)
    e = (0.5 - 0.1) * 10 * 0.93
    say("island block", mwh=e, own=e / 0.143, with_substation=e / 0.223,
        diesel_day=80 * 24, mean125=100 * 80 / (125 * 0.8))
    # auxiliary transformers: kVA with pf 0.9 and 25 % (chapters 17, 19, 23)
    for name, kw in (("panel", 138.0), ("base plant", 215.0), ("with battery", 535.0),
                     ("battery, one of two", 320.0 / 2)):
        say(f"auxiliary {name}", kw=kw, kva=1.25 * kw / 0.9)


# ---------------------------------------------------------- A coupling
def pv_only_days() -> dict:
    """How often PV alone, or PV and wind, could fill the 32 MWh window
    between 9 and 16 h with at most 20 MW."""
    r, h = year(), np.arange(8760) % 24
    one = math.sqrt(E["cell_round_trip"])
    noon = (h >= 9) & (h < 16)
    dc = r["pv_inv"] / E["pv_inverter"]
    need_dc = 32.0 / (E["dcdc"] * one)
    need_ac = 32.0 / (E["bess_inverter"] * one)
    pv = np.minimum(np.where(noon, dc, 0), 20.0).reshape(365, 24).sum(1)
    both = np.minimum(np.where(noon, r["mv"], 0), 20.0).reshape(365, 24).sum(1)
    room = np.clip(49.0 - r["pv_clip"], 0, 20.0)
    eve = np.where((h >= 18) & (h < 22), room, 0).reshape(365, 24).sum(1)
    return {"need_dc": need_dc, "need_ac": need_ac,
            "days_pv": int((pv >= need_dc).sum()),
            "days_both": int((both >= need_ac).sum()),
            "evening_room_min": float(eve.min()),
            "dc_share": float(np.minimum(pv, need_dc).sum() / (365 * need_dc)),
            "ac_share": float(np.minimum(both, need_ac).sum() / (365 * need_ac))}


def coupling() -> dict:
    ac = ar.ac_coupled(E["pv_inverter"], E["bess_inverter"], E["cell_round_trip"])
    dc = ar.dc_coupled(E["pv_inverter"], E["dcdc"], E["cell_round_trip"])
    a, d = ea.year("AC"), ea.year("DC")
    capex_ac = 20 * C["bess_inv_per_mw"] + C["bess_ac_mv"]
    capex_dc = 20 * C["dcdc_per_mw"]
    r = year()
    clip = float((r["pv_inv"] - r["pv_clip"]).sum())
    say("chains", ac=100 * ac["pv_to_grid_via_battery"],
        dc=100 * dc["pv_to_grid_via_battery"],
        ac_rt=100 * ac["battery_round_trip"], direct=100 * E["pv_inverter"])
    say("lost energy", clip=clip, curtailed=float(r["curtailed"].sum()),
        ac_stored=a["stored"], ac_back=a["back"], dc_stored=d["stored"],
        dc_back=d["back"])
    gain = d["back"] - a["back"]
    save = (capex_ac - capex_dc) * YEARLY
    say("coupling money", gain=gain, value=value(gain), capex_ac=capex_ac,
        capex_dc=capex_dc, saved=save, net=value(gain) + save)
    say("coupling days", **pv_only_days())
    shift = 365 * pv_only_days()["need_dc"] * (dc["pv_to_grid_via_battery"]
                                               - ac["pv_to_grid_via_battery"])
    y15 = 1 / annuity(RATE, 15) + OPEX
    say("coupling more", shift=shift, shift_value=value(shift),
        break_even=(value(gain) + save) / YEARLY, saved15=(capex_ac - capex_dc) * y15,
        chance30=0.3 * (value(gain) + save), chain_steps=3)
    return {"mwh": gain, "capex": capex_dc - capex_ac}


# -------------------------------------------------------- A boundaries
def flows() -> None:
    r = year()
    g = {k: float(np.sum(r[k])) / 1e3 for k in
         ("w_av", "pv_av", "mv", "el_loss", "aux", "poc", "curtailed", "net")}
    say("flows", **g, outage=g["poc"] - g["curtailed"] - g["net"],
        chain=100 * g["net"] / g["mv"])
    p = export()
    say("export", mean=p.mean(), top=p.max(), above57=int((p > ONE_OUT).sum()),
        mv_max=r["mv"].max(), wind_max=r["w_av"].max(), pv_max=r["pv_av"].max())
    line = ar.loss_mw(np.clip(r["net"], 0, None), 132.0, 0.12 * KM)
    say("line loss", mwh=float(line.sum()), full=float(ar.loss_mw(100, 132.0, 0.12 * KM)))


# ------------------------------------------------------- A bus sections
SECTIONS = {  # share of wind and of PV on each half of the 33 kV bus
    "by kind": ((1.0, 0.0), (0.0, 1.0)),
    "mixed": ((2 / 3, 0.3), (1 / 3, 0.7)),
}
ONE_BUS = 63.0 * PF_BUS             # MW through one transformer, 33 kV side
WIND_TOP = 58.9                     # MW, physical ceiling of the farm (ch 15)


def sections() -> None:
    r = year()
    room = np.clip(100.0 - r["poc"], 0, 20.0)          # battery under the plant limit
    wind_ok = np.minimum(r["w_av"], WIND_TOP)
    for name, halves in SECTIONS.items():
        kw = {}
        for tag, (w, s) in zip("AB", halves):
            p = w * r["w_av"] + s * r["pv_av"]
            q = w * wind_ok + s * r["pv_av"]
            kw |= {f"{tag}_max": p.max(), f"{tag}_rated": 60 * w + 50 * s,
                   f"{tag}_mva": (60 * w + 50 * s) / PF_BUS,
                   f"{tag}_hours": int((p > ONE_BUS).sum()),
                   f"{tag}_hours_ceiling": int((q > ONE_BUS).sum()),
                   f"{tag}_over_pct": 100 * (q.max() / ONE_BUS - 1),
                   f"{tag}_max_shared": (p + room / 2).max(),
                   f"{tag}_hours_shared": int((p + room / 2 > ONE_BUS).sum()),
                   f"{tag}_hours_all20": int((p + room > ONE_BUS).sum())}
        say(f"bus {name}", limit=ONE_BUS, **kw)
    x_grid, x_t = 100 / 1000, 100 * 0.12 / 63
    for name, x in (("split", x_grid + x_t), ("closed", x_grid + x_t / 2)):
        s = 100 / x
        say(f"fault {name}", mva=s, ka=s / (math.sqrt(3) * 33))


# ------------------------------------------------- B sizes and margins
def screen(n: int, pv: float, limit: float = 100.0) -> dict:
    """Delivered and lost energy and yearly cost per MWh of a plant of n
    turbines and pv MW AC (shapes of model 15.1, scaled)."""
    r = year()
    cfg = replace(s15.ModelConfig(), export_mw=limit,
                  aux_wind_mw=n * 168.2 / 8760)
    poc, _ = ym.plant_end(r["w_av"] * n / 12, r["pv_av"] * pv / 50, cfg, NO_OUT)
    got = float(np.minimum(poc, limit).clip(0, None).sum())
    lost = float(np.clip(poc - limit, 0, None).sum())
    capex = (C["wind_per_mw"] * 5 * n + C["pv_per_mw_ac"] * pv + C["connection"]
             + C["connection_per_mw"] * max(limit - 100, 0))
    return {"gwh": got / 1e3, "lost": lost / 1e3, "capex": capex,
            "cost": 1000 * capex * YEARLY / got}


def mix() -> None:
    rows = []
    for n in (8, 10, 12, 14, 16):
        for pv in (25.0, 50.0, 75.0, 100.0):
            s = screen(n, pv)
            rows.append((n, int(pv), s["gwh"], s["cost"]))
            say(f"mix {n} x 5, {pv:.0f}", **s,
                lost_pct=100 * s["lost"] / (s["gwh"] + s["lost"]))
    table("ch18-r-mix.csv", "n,pv,gwh,cost", rows)
    base = screen(12, 50.0)
    for name, n, pv in (("+25 MW PV", 12, 75.0), ("+5 turbines", 17, 50.0)):
        s = screen(n, pv)
        say(f"step {name}", gwh=s["gwh"] - base["gwh"], capex=s["capex"] - base["capex"],
            cost=1000 * (s["capex"] - base["capex"]) * YEARLY
            / (1000 * (s["gwh"] - base["gwh"])))
    # yield of each source alone, full-load hours
    r = year()
    say("full-load hours", wind=float(r["w_av"].sum()) / 60, pv=float(r["pv_av"].sum()) / 50)


def limits() -> None:
    rows, prev = [], None
    for lim in (70.0, 80.0, 90.0, 100.0, 110.0, 120.0):
        s = screen(12, 50.0, lim)
        rows.append((int(lim), s["gwh"], s["lost"]))
        say(f"limit {lim:.0f}", **s, step=0 if prev is None else s["gwh"] - prev)
        prev = s["gwh"]
    table("ch18-r-limit.csv", "lim,gwh,lost", rows)
    # with the plant's outages, as chapter 17 counts it
    p = year()["poc"]
    for lim in (90.0, 100.0):
        say(f"lost above {lim:.0f}", mwh=float(np.clip(p - lim, 0, None).sum()))


def reserve() -> None:
    p, base = year()["poc"], export()
    for up in (2.0, 5.0, 10.0):
        held = np.minimum(np.clip(p - up, 0, None), 100.0)
        lost = float((base - held).sum())
        say(f"reserve {up:.0f}", mwh=lost, pct=100 * lost / base.sum(),
            value=value(lost), per_mw_h=1000 * value(lost) / (up * 8760),
            free=int((p >= 100 + up).sum()))


def expansion() -> None:
    a = screen(12, 50.0)
    for lim in (100.0, 114.0, 120.0):
        b = screen(12, 75.0, lim)
        say(f"extension at {lim:.0f}", gwh=b["gwh"] - a["gwh"], lost=b["lost"],
            capex=b["capex"] - a["capex"], cost=b["cost"], today=a["cost"],
            marginal=(b["capex"] - a["capex"]) * YEARLY / (b["gwh"] - a["gwh"]))
    x = year()
    for name, da, db in (("all on A", 25, 0), ("all on B", 0, 25), ("split", 12.5, 12.5)):
        halves = [w * x["w_av"] + (s * 50 + d) / 50 * x["pv_av"]
                  for (w, s), d in zip(SECTIONS["mixed"], (da, db))]
        over = sum(np.clip(h - ONE_BUS, 0, None) for h in halves)
        cap = np.clip(sum(halves) - 100 / 0.98, 0, None)      # cut by the plant limit
        say(f"25 MW more, {name}", over=float(over.sum()),
            beyond_cap=float(np.clip(over - cap, 0, None).sum()))
    mean = export().mean()
    out = 72 * mean
    later = 1500 + value(out)
    say("option", outage=out, lost=value(out), later=later, even=400 / later,
        today5=later / (1 + RATE) ** 5, even5=400 / (later / (1 + RATE) ** 5))


# ------------------------------------------------------- B reliability
def unserved(power, limit, rate, hours):
    """MWh a year lost above `limit` MW: rate per year, hours to restore."""
    above = [max(p - limit, 0.0) for p in power]
    return rate * hours * sum(above) / len(above)


def transformers() -> dict:
    p, lam, tr, ts = export(), R["trafo_fail"], R["trafo_repair_h"], R["trafo_spare_h"]
    above = float(np.clip(p - ONE_OUT, 0, None).mean())
    mean = float(p.mean())
    say("transformer", mean=mean, above=above, one_event=tr * mean,
        one_year=lam * tr * mean, spare_event=ts * mean, spare_year=lam * ts * mean,
        two_event=tr * above, two_year=2 * lam * tr * above)
    curve = np.sort(p)[::-1]
    table("ch18-r-duration.csv", "h,p", [(h, float(curve[min(h, 8759)]))
                                         for h in [*range(0, 1851, 50), *range(2000, 8761, 100), 8760]])
    gain = 2 * lam * tr * above - lam * tr * mean     # MWh of A2 over A1
    dk = C["trafo_125"] - 2 * C["trafo_63"]
    say("transformer money", mwh=gain, value=value(gain), capex=dk,
        saved=-dk * YEARLY, net=value(gain) - dk * YEARLY,
        event_value=value(tr * mean), chance1=1 - (1 - lam) ** 25,
        chance2=1 - (1 - lam) ** 50)
    for name, t in (("repair", tr), ("shared spare", ts), ("new order", 8760.0)):
        less = lam * t * (mean - 2 * above)           # MWh a year kept by two units
        say(f"transformer {name}", hours=t, one_event=t * mean, two_event=t * above,
            one_year=lam * t * mean, two_year=2 * lam * t * above,
            two_better=value(less) + dk * YEARLY,
            break_even=-dk * YEARLY / value(less / lam))
    return {"mwh": gain, "capex": dk}


def inverters() -> None:
    pv = float(year()["pv_av"].mean())
    for name, n, lam, tr in (("central", 10, R["central_fail"], R["central_mttr_h"]),
                             ("string", 200, R["string_fail"], R["string_mttr_h"])):
        say(f"inverter {name}", mean=pv, failures=n * lam, per_failure=tr * pv / n,
            mwh=lam * tr * pv, value=value(lam * tr * pv))
    say("inverter same repair", string72=R["string_fail"] * 72 * pv,
        central24=R["central_fail"] * 24 * pv)


BUS_RATE = 0.01                     # failures a year of each busbar half (A-288)


def tower_events() -> float:
    """MWh a year of a fallen tower: a tenth as frequent as the other line
    failures, one week, the same for one circuit and for two."""
    return 0.10 * 0.006 * KM * 168 * float(export().mean())


def availability() -> None:
    p = export()
    rows = {"PV inverters": R["central_fail"] * R["central_mttr_h"] * year()["pv_av"].mean(),
            "collector cables": cable_faults()["radial"],
            "main transformers": 2 * R["trafo_fail"] * R["trafo_repair_h"]
            * np.clip(p - ONE_OUT, 0, None).mean(),
            "line": 0.006 * KM * 12 * p.mean() + tower_events(),
            "busbar halves": 2 * BUS_RATE * 48 * 0.5 * p.mean()}
    tot = sum(rows.values())
    say("availability", **{k.replace(" ", "_"): v for k, v in rows.items()},
        total=tot, pct=100 * tot / 295140)


def reactive() -> None:
    """Chapter 7's balance, step by step at rated voltage."""
    q_poc = 100 * math.tan(math.acos(PF))
    s = math.hypot(100, q_poc)
    main = 0.12 / 126 * s ** 2
    bus = q_poc + main
    s_bus = math.hypot(100, bus)
    unit = 0.06 / (22 * 5.6) * math.hypot(100, bus - 0.77) ** 2
    each = 100 / 22
    can = 22 * math.sqrt(5.5 ** 2 - each ** 2)
    low = 22 * math.sqrt((0.9 * 5.5) ** 2 - each ** 2)
    i = math.hypot(100, q_poc) / (math.sqrt(3) * 132)              # kA
    line = 3 * i ** 2 * 0.40 * KM - 0.348
    say("reactive more", low=low, short=48.9 - low, line=line, need=48.9 + line,
        margin=can - 48.9 - line, pf_unit=PF_UNIT, pf_bus=PF_BUS)
    say("reactive", q_poc=q_poc, main=main, bus=bus, s_bus=s_bus, unit_tx=unit,
        units=48.9, can=can, margin=can - 48.9,
        share=100 * (48.9 - q_poc) / 48.9)


# --------------------------------------------------------- C breakdown
def breakdown() -> None:
    plant = src.breakdown()
    for node, _, _ in plant.walk():
        if node.name == "main transformer":
            node.count = 2                            # first draft: 1
    count: dict = {}
    for node, n, _ in plant.walk():
        count[node.level] = count.get(node.level, 0) + n
    say("breakdown", **{k.replace(" ", "_"): v for k, v in count.items()})
    names = {n.name: k for n, k, _ in plant.walk()}
    say("breakdown counts", **{k.replace(" ", "_"): names[k] for k in
        ("blade", "power stage", "string fuse", "module", "combiner box", "rack",
         "main transformer")})


def interfaces() -> None:
    n = len(eg.SYSTEMS)
    say("n2", systems=n, pairs=n * (n - 1) // 2, linked=len(eg.LINKS),
        marks=sum(len(k) for k in eg.LINKS.values()),
        without_battery=sum(2 not in p for p in eg.LINKS))
    for s, name in enumerate(eg.SYSTEMS):
        say(f"n2 {name}", links=sum(s in p for p in eg.LINKS))
    for name, lot in eh.LOTS.items():
        say(f"lots {name}", lots=len(set(lot.values())),
            crossing=sum(lot[eg.SYSTEMS[i]] != lot[eg.SYSTEMS[j]] for i, j in eg.LINKS))
    say("mismatches", ids=" ".join(i.iid for i in src.interfaces() if i.mismatch()))


def environment() -> None:
    from plantp import datapack
    t = datapack.load_hourly()["t_air_c"].to_numpy(float)
    pv = year()["pv_av"]
    for add in (0.0, 5.0, 10.0):
        x = t + add
        cap = 49.0 * (1 - np.clip((x - 40) * 0.02, 0, None))
        say(f"warm room +{add:.0f}", hours=int((x > 40).sum()),
            mwh=float(np.clip(pv - cap, 0, None).sum()), hottest=x.max())


def site_values() -> None:
    from plantp import datapack
    h = datapack.load_hourly()
    say("site", columns=" ".join(h.columns))
    say("site range", **{c: f"{float(h[c].min()):.4g}..{float(h[c].max()):.4g}"
                         for c in h.columns if h[c].dtype.kind == "f"})


def network() -> None:
    pts = rate = 0
    for n, k, dt in ei.POINTS.values():
        pts, rate = pts + n * k, rate + n * k / dt
    say("network", points=pts, per_second=rate, per_day=rate * 86400,
        gb_day=rate * 86400 * 16 / 1e9, tb_year=rate * 86400 * 16 * 365 / 1e12,
        tb_all_ten=pts * 10 * 86400 * 16 * 365 / 1e12,
        mbit=rate * 16 * 8 / 1e6)


SPARES = {  # installed, failures per unit and year, lead time weeks (A-288)
    "module": (109_200, 0.0005, 12), "string fuse": (8_400, 0.002, 4),
    "power stage": (40, 0.125, 8), "blade": (36, 0.003, 26),
    "gearbox": (12, 0.02, 26), "main transformer": (2, 0.01, 52)}


def spares() -> None:
    for k, (n, lam, wk) in SPARES.items():
        m = n * lam * wk / 52
        say(f"spare {k}", per_year=n * lam, mean=m, stock=int(poisson.ppf(0.95, m)),
            none=100 * math.exp(-m), covered=100 * poisson.cdf(poisson.ppf(0.95, m), m))
    m = 40 * 0.125 * 8 / 52
    say("power stage cover", **{f"s{k}": 100 * poisson.cdf(k, m) for k in range(5)})


# ------------------------------------------------------------- D water
def cleanings(trigger: float) -> np.ndarray:
    """Cleanings per month with the truck at a loss trigger (chapter 10)."""
    _, _, _, rain, heavy, rate = l10.station_year()
    x, days = 0.0, []
    for k in range(len(rate)):
        x = 0.0 if heavy[k] else (x + rate[k]) * (0.5 if rain[k] else 1.0)
        if x > trigger:
            x *= 1 - l10.METHODS["truck wet"]["removal"]
            days.append(k)
    end = np.cumsum(lab_d.DAYS)
    return np.array([sum(end[m] - lab_d.DAYS[m] <= d < end[m] for d in days)
                     for m in range(12)])


SPRING = np.clip(lab_d.SPRING_SPARE_LS, 0, None) * 86.4 * lab_d.DAYS
DRY = (np.arange(12) >= 5) & (np.arange(12) <= 8)
HELD = src.WATER["fire_reserve_m3"]


def water_use(n: np.ndarray) -> dict:
    w = src.WATER
    return {"cleaning": n * w["per_cleaning_m3"],
            "people": w["staff"] * w["l_per_person_day"] / 1e3 * lab_d.DAYS,
            "battery": np.full(12, w["bess_makeup"])}


def tank(use: dict, start: float | None = None) -> int:
    """Smallest usable tank (steps of 50 m3) with no unmet month when the
    spring alone feeds it."""
    for size in range(0, 6001, 50):
        _, short = ar.water_balance(SPRING, use, size + HELD, HELD, start)
        if short.sum() < 1e-9:
            return size
    raise ValueError


def water() -> None:
    use4 = water_use(cleanings(0.04))
    rows = np.sum(list(use4.values()), axis=0)
    table("ch18-r-water.csv", "m,cleaning,people,battery,spring",
          [(m + 1, use4["cleaning"][m], use4["people"][m], use4["battery"][m],
            min(SPRING[m], 700.0)) for m in range(12)])
    say("water by month", total=" ".join(f"{x:.0f}" for x in rows),
        cleanings=" ".join(str(x) for x in cleanings(0.04)),
        at8=" ".join(str(x) for x in cleanings(0.08)))
    for name, n in (("truck 4 %", cleanings(0.04)), ("truck 8 %", cleanings(0.08)),
                    ("robots", np.zeros(12))):
        use = water_use(n)
        tot = np.sum(list(use.values()), axis=0)
        say(f"water {name}", n=int(n.sum()), cleaning=use["cleaning"].sum(),
            people=use["people"].sum(), battery=use["battery"].sum(), year=tot.sum(),
            peak=tot.max(), dry=tot[DRY].sum(), tank=tank(use), from_empty=tank(use, 0.0))
    for name, sup in (("spring", SPRING), ("well", np.full(12, 1500.0)),
                      ("half well", np.full(12, 750.0))):
        stock, short = ar.water_balance(sup, use4, 2500.0, HELD)
        say(f"supply {name}", short=short.sum(), lowest=stock.min(),
            months=" ".join(str(m + 1) for m in range(12) if short[m] > 0))
    say("well lost", days=1600 / (rows.max() / 30.4), days_mean=1600 / (rows.sum() / 365))
    clean, other = use4["cleaning"].sum(), use4["people"].sum() + use4["battery"].sum()
    say("treatment", feed=clean / 0.7, brine=clean / 0.7 - clean,
        well=clean / 0.7 + other, before=clean + other)
    raw = np.array(cleanings(0.04)) * 109.2 / 0.7 + use4["people"] + use4["battery"]
    say("raw water", tank=raw[DRY].sum(), peak=raw.max(), days=2000 / (raw.max() / 30.4))
    say("construction", days=10800 / 40, per_month=40 * 30, ratio=12204 / (clean + other),
        ch29=87460 / (clean + other))


# --------------------------------------------------- F collector, line
def strings() -> tuple:
    xy = l14.layouts()["W2b plain, adjusted"]
    s, m = st.radial_strings(xy, s14.SITE_SUB, 4)
    return xy, s, m / 1000


def string_loss(km, p_unit, kv, ohm) -> float:
    """MWh a year; ohm holds the resistance per km of each section."""
    n = len(km)
    return sum(float(ar.loss_mw(p_unit * (n - k), kv, ohm[k] * km[k], PF).sum())
               for k in range(n))


CABLE = {240: src.CABLES["33 kV 240 mm2"], 630: src.CABLES["33 kV 630 mm2"],
         # chapter 24: 0.0778 ohm/km at 20 C taken to 90 C, 520 A, 125 k u/km
         400: (33.0, 0.0778 * (1 + 0.00403 * 70), 0.35, 0.52, 125.0)}
BASE = (630, 400, 240, 240)         # 4, 3, 2 and 1 turbines
PLACE = {mm: 1000 * c[3] * FACTOR for mm, c in CABLE.items()}      # A in the trench


def collector() -> dict:
    xy, chains, km = strings()
    p_t = year()["w_av"] / 12
    wind = float(year()["w_av"].sum())
    secs = [eh._sections(xy, s14.SITE_SUB, c) for c in chains]
    say("strings", km=km, sections=" | ".join(" ".join(f"{x:.2f}" for x in s) for s in secs))
    for n in (1, 2, 3, 4, 5, 8):
        say(f"current of {n} units", a=1000 * float(ar.current_ka(5.0 * n, 33, PF)))
        say(f"current of {n} units, plant's own pf",
            a=1000 * float(ar.current_ka(5.0 * n, 33, PF_UNIT)))
    say("ratings", **{f"in_place{mm}": a for mm, a in PLACE.items()}, ohm400=CABLE[400][1])
    out = {}
    kinds = {"all 240": (240,) * 4, "first 630": (630, 240, 240, 240),
             "base": BASE, "all 630": (630,) * 4}
    for name, mm in kinds.items():
        loss = sum(string_loss(s, p_t, 33.0, [CABLE[m][1] for m in mm]) for s in secs)
        cost = sum(CABLE[m][4] * x for s in secs for m, x in zip(mm, s))
        out[name] = (loss, cost)
        say(f"collector {name}", mwh=loss, pct=100 * loss / wind, value=value(loss),
            cost=cost, yearly=cost * YEARLY, both=value(loss) + cost * YEARLY)
    bound = sum(float(ar.loss_mw(p_t * 4, 33.0, 0.160 * sum(s), PF).sum()) for s in secs)
    say("collector bound", all240=bound, exact=out["all 240"][0],
        kv66=out["all 240"][0] / 4, cost66=150 * km, yearly66=150 * km * YEARLY)
    one = sum(((4 - k) / 4) ** 2 * x for k, x in enumerate(secs[0])) / sum(secs[0])
    peak = float(ar.loss_mw(20.0, 33.0, 0.160 * sum(secs[0]), PF))
    say("string 1", km=sum(secs[0]), equal=1 / 4 * (1 + 9 / 16 + 1 / 4 + 1 / 16),
        real=one, peak_bound=1000 * peak, peak=1000 * peak * one)
    say("collector 240 against 630", mwh=out["all 240"][0] - out["all 630"][0],
        capex=out["all 630"][1] - out["all 240"][1])
    return {"mwh": out["base"][0] - out["all 630"][0],
            "capex": out["all 630"][1] - out["base"][1]}


def ring_room(p, moved: int, big: bool = False):
    """MW the healthy string can take from `moved` turbines of the other one
    while its own four give p MW each, limited section by section."""
    cap = [PLACE[630 if big else mm] * math.sqrt(3) * 33 * PF / 1000 for mm in BASE]
    room = np.minimum.reduce([c - (4 - k) * p for k, c in enumerate(cap)])
    return np.clip(np.minimum(room, PLACE[240] * math.sqrt(3) * 33 * PF / 1000), 0, moved * p)


def cable_faults() -> dict:
    """Expected loss of cable faults: radial strings; an open ring whose cable
    could carry everything; the open ring with the cables we chose."""
    xy, chains, _ = strings()
    p = year()["w_av"] / 12
    lam, rep, sw = R["cable_fail_per_km"], R["cable_repair_h"], 4.0
    radial = ideal = real = 0.0
    for c in chains:
        for k, x in enumerate(eh._sections(xy, s14.SITE_SUB, c)):
            n = len(c) - k
            left = n * p - ring_room(p, n)
            radial += lam * x * rep * n * p.mean()
            ideal += lam * x * sw * n * p.mean()
            real += lam * x * (sw * n * p.mean() + (rep - sw) * left.mean())
    return {"radial": radial, "ideal": ideal, "ring": real}


def ring() -> None:
    xy, chains, km = strings()
    f = cable_faults()
    ends = [xy[c[-1]] for c in chains]
    tie = sum(float(np.hypot(*(ends[i] - ends[i + 1]))) / 1000 for i in range(2))
    mean = year()["w_av"].mean() / 12
    say("ring", **f, saved=f["radial"] - f["ring"], value=value(f["radial"] - f["ring"]),
        saved_ideal=f["radial"] - f["ideal"], tie=tie, cost=95 * tie,
        yearly=95 * tie * YEARLY, faults=0.01 * km)
    for n, mm in zip((8, 7, 6, 5), BASE):
        a = 1000 * float(ar.current_ka(5.0 * n, 33.0, PF))
        say(f"ring section with {n}", full=a, half=a / 2, limit=PLACE[mm],
            equal_share=min(1.0, PLACE[mm] / a), mw=min(1.0, PLACE[mm] / a) * 40)
    for load in (5.0, 4.0, 3.0, 2.5, 2.0):
        say(f"ring at {load} MW a turbine", moved=float(ring_room(load, 4)), wanted=4 * load)
    x = float(eh._sections(xy, s14.SITE_SUB, chains[0])[0])
    say("one section by hand", km=x, rate=0.01 * x, mean_turbine=mean,
        event=120 * 4 * mean, year=0.01 * x * 120 * 4 * mean)
    # the same fault rate, 30 days of repair
    lost = lambda t: f["radial"] * t / 120
    slow = f["ideal"] + (f["ring"] - f["ideal"]) * (720 - 4) / (120 - 4)
    say("ring slow", radial=lost(720), ring=slow, saved=lost(720) - slow,
        value=value(lost(720) - slow))


def pv_feeders() -> None:
    """Ten block stations, five in each part of the PV land (chapter 14);
    the public strip runs from x = 7.57 to 7.63 km."""
    sub = np.asarray(s14.SITE_SUB, float) / 1000
    west = [np.array([7.235, 3.065 - 0.17 * k]) for k in range(5)]
    east = [np.array([7.965, 3.065 - 0.17 * k]) for k in range(5)]
    b = west + east
    p_b = year()["pv_av"] / 10
    plans = {"two of five": [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]],
             "three": [[1, 2, 3, 4], [0, 5, 6], [7, 8, 9]]}
    for name, feeders in plans.items():
        km = cross = 0
        loss = cost = 0.0
        for f in feeders:
            pos, secs = sub, []
            for k in f:
                secs.append(float(np.hypot(*(b[k] - pos))))
                cross += (pos[0] < 7.6) != (b[k][0] < 7.6)
                pos = b[k]
            km += sum(secs)
            mm = [630 if (len(f) - k) > 3 else 400 if (len(f) - k) == 3 else 240
                  for k in range(len(f))]
            loss += string_loss(secs, p_b, 33.0, [CABLE[m][1] for m in mm])
            cost += sum(CABLE[m][4] * x for m, x in zip(mm, secs))
        top = 1000 * float(ar.current_ka(5.0 * max(map(len, feeders)), 33, PF))
        say(f"PV feeders {name}", amp=top, limit=660 * FACTOR, km=km, mwh=loss,
            cost=cost, crossings=cross, lost_by_fault=max(map(len, feeders)))


def lines() -> dict:
    p = np.clip(year()["net"], 0, None)
    out = {}
    for name, d in src.EXPORT.items():
        n = d["circuits"]
        loss = float(ar.loss_mw(p, 132.0, d["r"] * KM / n).sum())
        rate = d["fail_per_km"] * KM * n
        fault = ar.unserved_mwh(p, d["fail_per_km"] * KM, d["repair_h"], n, 100.0)
        cost = d["cost_per_km"] * KM
        out[name] = (loss + fault, cost)
        say(name, loss=loss, q=ar.charging_mvar(132.0, d["c_uf"], KM) * n, rate=rate,
            years=1 / rate, fault=fault, cost=cost, yearly=cost * YEARLY,
            total=value(loss + fault + (tower_events() if "overhead" in name else 0.0))
            + cost * YEARLY)
    two = out["overhead line, double circuit"]
    say("line events", week=168 * p.mean(), day=24 * p.mean(), towers=tower_events(),
        tower_rate=0.1 * 0.006 * KM, tower_years=1 / (0.1 * 0.006 * KM),
        loss95=float(ar.loss_mw(p, 132.0, 0.12 * KM, PF).sum()),
        value_week=value(168 * p.mean()))
    for kv in (132.0, 66.0):
        say(f"line {kv:.0f} kV", mwh=float(ar.loss_mw(p, kv, 0.12 * KM).sum()),
            pct=100 * float(ar.loss_mw(p, kv, 0.12 * KM).sum()) / p.sum(),
            rise=100 * 0.12 * KM * 100 / kv ** 2, amp=1000 * 100 / (math.sqrt(3) * kv * PF))
    say("staged tower", single=450 * KM, double=680 * KM, staged=0.85 * 680 * KM,
        string_later=0.15 * 680 * KM, chance=(0.85 * 680 - 450) / (450 - 0.15 * 680))
    a = out["overhead line, single circuit"]
    return {"mwh": a[0] - two[0], "capex": two[1] - a[1]}


def substation() -> None:
    p = export()
    mean, above = p.mean(), np.clip(p - ONE_OUT, 0, None).mean()
    tr = R["trafo_repair_h"]
    say("substation events", one_transformer=tr * mean, two=tr * above,
        single_bus=48 * mean, split_bus=24 * mean,
        bus_year_single=BUS_RATE * 48 * mean, bus_year_split=2 * BUS_RATE * 24 * mean)


# --------------------------------------------------------- E comparison
CRITERIA = {  # weight, A1, A2 (1 poor to 5 good; teaching judgements)
    "yearly money": (25, 4, 3), "longest outage": (20, 4, 2),
    "battery later": (15, 5, 2), "maintenance and spares": (10, 4, 3),
    "interfaces": (10, 4, 2), "maturity": (10, 5, 4), "extension": (10, 4, 3)}


def compare(parts: dict) -> None:
    tot = {"mwh": 0.0, "capex": 0.0}
    rows = []
    for k, (name, x) in enumerate(parts.items()):
        v, c = value(x["mwh"]), x["capex"] * YEARLY
        rows.append((k, v - c))
        say(f"A2-A1 {name}", mwh=x["mwh"], value=v, capex=x["capex"], yearly=c, net=v - c)
        tot = {"mwh": tot["mwh"] + x["mwh"], "capex": tot["capex"] + x["capex"]}
    v, c = value(tot["mwh"]), tot["capex"] * YEARLY
    say("A2-A1 total", **tot, value=v, yearly=c, net=v - c,
        pct=100 * tot["mwh"] / 295140)
    table("ch18-r-choices.csv", "k,net", rows + [(len(rows), v - c)])
    up = sum(x["mwh"] for x in parts.values() if x["mwh"] > 0)
    say("A2-A1 hidden", more=up, less=tot["mwh"] - up)
    dc = parts["coupling"]
    say("no failure year", more=up - 0.006 * KM * 12 * export().mean(),
        burnt=147_891 - (up - 0.006 * KM * 12 * export().mean()))
    say("A2-A1 without battery", mwh=tot["mwh"] - dc["mwh"],
        net=v - c - value(dc["mwh"]) + dc["capex"] * YEARLY,
        capex=tot["capex"] - dc["capex"])
    say("A1 with DC coupling", net=value(dc["mwh"]) - dc["capex"] * YEARLY)
    say("matrix", A1=sum(w * a for w, a, _ in CRITERIA.values()),
        A2=sum(w * b for w, _, b in CRITERIA.values()))


def battery() -> None:
    for lim in (80.0, 100.0):
        for mw in (5, 10, 20, 40):
            back = eh.recapture(float(mw), lim)
            say(f"recapture {lim:.0f} MW, {mw}", mwh=back, value=value(back),
                capex=150 * mw + 500 * mw)
    ann15 = annuity(RATE, 15)
    say("battery cost", capex=13_000, yearly=13_000 * (1 / ann15 + OPEX))


def main() -> None:
    say("money", annuity=ANN, yearly=YEARLY, per_1000=1000 * YEARLY)
    modes()
    couple = coupling()
    flows()
    sections()
    mix()
    limits()
    reserve()
    expansion()
    trafo = transformers()
    inverters()
    availability()
    reactive()
    breakdown()
    interfaces()
    environment()
    site_values()
    network()
    spares()
    water()
    cable = collector()
    ring()
    pv_feeders()
    line = lines()
    substation()
    compare({"collector": cable, "line": line, "transformer": trafo, "coupling": couple})
    battery()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
