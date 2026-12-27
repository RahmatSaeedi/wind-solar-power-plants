"""Chapter 23 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet EL-001.

    python -m companion.ch23.lessons

Writes expected/lessons.txt and nothing else. The first-draft programs stay
as they were (chapters 24 and 46 and the appendices use them). Corrected here:
- fault level at the regional 132 kV bus: 1,000 MVA first estimate, 1,500 MVA
  the highest, for breaking duty; the 7.06 km line is in the path;
- unit transformers 5.5 MVA, 6 %; cable sections 630/400/240/240 (chapter 18);
- the auxiliary loads are sized on what runs together, not on the mean duty;
- the diesel feeds the substation's 80 kW for 24 h and never the battery;
  0.2 pu reactance and 15 % dip limit as in chapter 8;
- the 15 kW of a cooling unit is shaft power: 16.5 kW electrical;
- 132 kV disconnectors above both transformers (round two of the reviews).
Teaching values A-316 to A-320. Nothing here is a recommended design.
"""
from __future__ import annotations

import dataclasses
import math
from collections import Counter

from companion.ch23 import sources as src
from companion.ch23.common import EXPECTED
from plantp import auxpower as ax, oneline as ol

OUT: list[str] = []
S3 = math.sqrt(3)
SB = 100.0                                  # MVA base
X_LINE = 2.824 / (132 ** 2 / SB)            # 7.06 km, chapter 17
R_LINE = 0.847 / (132 ** 2 / SB)
X_T = 0.12 * SB / 63
X_UNIT = 0.06 * SB / 5.5
PF_BUS = 100 / 109.2                        # chapter 7, 33 kV bus at 100 MW
PF_UNIT = 100 / math.hypot(100, 48.9)
OHM = {630: 0.064, 400: 0.0997, 240: 0.160}  # per km, conductor at 90 C (ch 18)
XC = 0.116                                  # ohm/km (chapter 7: 0.58 for 5 km)
IN_TRENCH = {630: 445.5, 400: 351.0, 240: 276.75}
WS = {"WS1": (1.88, 1.20, 0.60, 0.60), "WS2": (1.71, 0.60, 1.20, 0.60),
      "WS3": (1.97, 0.60, 0.60, 1.70)}      # km from the substation (ch 18)
PV_KM = 5.21


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float)) else f"{k}={v}"
                      for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def amp(mva: float, kv: float) -> float:
    return 1000 * mva / (S3 * kv)


# [start: plant]
def plant(battery: bool = False, detail: bool = False) -> ol.OneLine:
    """The one-line of the first draft with today's values and a 132 kV
    disconnector above each main transformer."""
    g = src.pv_block_detail(src.plant()) if detail else src.plant()
    size = {4: 630, 3: 400, 2: 240, 1: 240}
    n = {f: k for sec in src.SECTIONS.values() for f, k in sec.items()}
    for b in g.branches:
        if b.kind == "transformer" and b.rating.get("mva") == 5.6:
            b.rating.update(mva=5.5, z_pu=0.06)
        if b.tag in ("=A1-T1", "=A2-T1"):
            b.rating["kva"] = 400
        if b.kind == "cable":
            feeder, k = b.tag[1:].rsplit("-W", 1)
            b.rating["mm2"] = size[n[feeder] - int(k) + 1]
            if feeder in WS:
                b.rating["km"] = WS[feeder][int(k) - 1]
    for k in (1, 2):
        g.add_bus(ol.Bus(f"T{k}-HB", 132.0, zone="Z-HV"))
        q1 = next(b for b in g.branches if b.tag == f"=T{k}-Q1")
        q1.a, q1.isolation = f"T{k}-HB", False
        g.add(ol.Branch(f"=T{k}-Q9", "disconnector", "HV", f"T{k}-HB",
                        zone="Z-HV", isolation=True,
                        rating={"kv": 132}, status={"kv": "provisional"}))
    if not battery:
        g.branches = [b for b in g.branches if "BESS" not in b.tag]
        g.buses = {k: v for k, v in g.buses.items() if "BESS" not in k}
    return g
# [end: plant]


def drawing() -> None:
    for name, kw in (("base", {}), ("with battery", {"battery": True})):
        g = plant(**kw)
        kinds = Counter(b.kind for b in g.branches)
        st = Counter(s for b in g.branches for s in b.status.values())
        say(f"drawing {name}", buses=len(g.buses), branches=len(g.branches),
            **kinds, isolation=sum(b.isolation for b in g.branches),
            zones=len({x.zone for x in [*g.buses.values(), *g.branches] if x.zone}),
            **{f"status_{k}": v for k, v in st.items()}, faults=len(g.checks()))
    g = plant()
    between = [b.tag for b in g.branches if b.kind == "breaker"
               and g.buses[b.a].zone != g.buses[b.b].zone]
    say("breakers between zones", n=len(between),
        inside=" ".join(b.tag for b in g.branches
                        if b.kind == "breaker" and b.tag not in between))
    d = plant(detail=True)
    path = d.path("PVF1-1-S01", "GRID")
    note = Counter()
    for x in d.crossings("PVF1-1-S01", "GRID"):
        t = x.split(": ", 1)[1]
        note["meter" if t.endswith("meter") else t.split()[0]] += 1
    say("trace PVF1-1", steps=len(path), **note, tags=" ".join(b.tag for b in path))
    d = plant()
    say("trace WS3-4", steps=len(d.path("WS3-4-LV", "GRID")),
        crossings=len(d.crossings("WS3-4-LV", "GRID")))
    shut = [b for b in d.branches if b.status.get("position") != "open"
            and b.tag != "=MV-Q0"]
    say("loop rule", closed=len(shut), buses=len(d.buses))
    say("no status", fields=sum(len(b.rating) for b in d.branches),
        without=sum(k not in b.status for b in d.branches for k in b.rating))


def levels() -> None:
    for kv in (0.6, 0.69, 33, 132):
        i = amp(5, kv)
        say(f"5 MW at {kv} kV", a=i, loss_ratio=(33 / kv) ** 2)
    say("5 MW 1 km 240 mm2", loss33=3 * 0.16 * amp(5, 33) ** 2 / 1000,
        loss06=3 * 0.16 * amp(5, 0.6) ** 2 / 1e6)
    say("export", a132=amp(100, 132), a33=amp(100, 33))


def fault(s_grid: float, closed: bool, x_t: float = X_T, line: bool = True) -> tuple:
    x = SB / s_grid + (X_LINE if line else 0) + (x_t / 2 if closed else x_t)
    return x, SB / x, SB / x / (S3 * 33)


def faults() -> None:
    say("parts pu", grid1000=0.1, grid1500=SB / 1500, line=X_LINE, t=X_T, unit=X_UNIT)
    for s in (900, 1000, 1500):
        for closed in (False, True):
            for line in (True, False):
                x, mva, ka = fault(s, closed, line=line)
                say(f"33 kV fault grid {s} {'closed' if closed else 'open'}"
                    f"{'' if line else ' no line'}", x=x, mva=mva, ka=ka)
    x, mva, ka = fault(1000, False, 0.10 * SB / 63)
    say("33 kV fault T 10 %", x=x, mva=mva, ka=ka)
    # along the path, first estimate, tie open
    x = 0.1
    say("path regional bus", x=x, mva=SB / x, ka=SB / x / (S3 * 132))
    x += X_LINE
    say("path plant 132 kV", x=x, mva=SB / x, ka=SB / x / (S3 * 132))
    x += X_T
    say("path 33 kV half", x=x, mva=SB / x, ka=SB / x / (S3 * 33))
    # string 1 to its last turbine: r and x of the cable
    zb = 33 ** 2 / SB
    r = sum(OHM[mm] * km for mm, km in zip((630, 400, 240, 240), WS["WS1"])) / zb
    xc = sum(WS["WS1"]) * XC / zb
    z = math.hypot(r + R_LINE, x + xc)
    say("path last turbine 33 kV", r=r, x=xc, z=z, mva=SB / z, ka=SB / z / (S3 * 33))
    z = math.hypot(r + R_LINE, x + xc + X_UNIT)
    say("path last turbine 0.69 kV", z=z, mva=SB / z, ka=SB / z / (S3 * 0.69))
    for s, closed in ((1000, False), (1500, True)):
        x0 = fault(s, closed)[0]
        for kv in (0.69, 0.6):
            m = SB / (x0 + X_UNIT)
            say(f"unit bus {kv} kV grid {s} {'closed' if closed else 'open'}, near end",
                mva=m, ka=m / (S3 * kv), own=1.1 * amp(5.5, kv) / 1000)
    # converters: 1.1 times rated current each, added as plain numbers (upper bound)
    half = (11 * 5.5 + 10) * 1.1
    say("converters", half_mva=half, half_ka=amp(half, 33) / 1000,
        both_ka=2 * amp(half, 33) / 1000, no_batt_ka=2 * amp(11 * 5.5 * 1.1, 33) / 1000)
    for closed in (False, True):
        k = fault(1500, closed)[2]
        c = (2 if closed else 1) * amp(half, 33) / 1000
        nb = (2 if closed else 1) * amp(11 * 5.5 * 1.1, 33) / 1000
        say(f"duty {'closed' if closed else 'open'}", grid=k, all=k + c,
            of25=100 * (k + c) / 25, no_battery=k + nb, factor11=1.1 * k + c)
    own = 1.1 * amp(5.5, 0.69) / 1000
    near = SB / (fault(1500, True)[0] + X_UNIT) / (S3 * 0.69)
    say("tower worst", grid=near, own=own, all=near + own, times=near / own * 1.1)


def halves() -> None:
    say("half", limit=63 * PF_BUS, rated=55, rated_mva=55 / PF_BUS,
        with_batt=65, with_batt_mva=65 / PF_BUS, pf=PF_BUS)
    say("incomer", rated=amp(63, 33), over10=1.1 * amp(63, 33), one33=amp(63, 33) / 1250,
        aux400=amp(0.4, 33))
    for n in (4, 3, 2, 1):
        mm = {4: 630, 3: 400}.get(n, 240)
        i, j = amp(5 * n / 0.95, 33), amp(5 * n / PF_UNIT, 33)
        say(f"{n} units", mm2=mm, a95=i, a_unit=j, rating=IN_TRENCH[mm],
            pct=100 * j / IN_TRENCH[mm], pct240=100 * j / IN_TRENCH[240])
    for f, km in WS.items():
        for name, tan in (("pf 1", 0.0), ("unit pf", 48.9 / 100)):
            rise, at = 0.0, []
            for n, mm, L in zip((4, 3, 2, 1), (630, 400, 240, 240), km):
                rise += (OHM[mm] * L * 5 * n + XC * L * 5 * n * tan) / 33 ** 2
                at.append(f"{100 * rise:.2f}")
            say(f"rise {f} {name}", pct=" ".join(at))


def quantities() -> None:
    wind = sum(map(sum, WS.values()))
    tot = wind + PV_KM
    joints = sum(math.ceil(x / 0.5 - 1e-9) - 1 for s in WS.values() for x in s)
    pv = PV_KM / 10
    joints_pv = 10 * (math.ceil(pv / 0.5) - 1)
    say("cable", wind=wind, pv=PV_KM, total=tot, low=0.85 * tot, high=1.15 * tot,
        joints_wind=joints, joints_pv=joints_pv, terminations=2 * 22,
        first630=sum(s[0] for s in WS.values()), sec400=sum(s[1] for s in WS.values()),
        sec240=sum(s[2] + s[3] for s in WS.values()))


# One cooling unit: 15 kW on the shaft, efficiency 0.91, so 16.5 kW at the
# terminals. The register of the first draft (30 kW for two) stays in sources.
UNIT_KW = 16.5
AUX = [dataclasses.replace(x, kw=2 * UNIT_KW) if x.tag == "control room HVAC" else x
       for x in src.AUX]


# [start: loads]
TOGETHER = {   # which loads can run in the same hour (A-317)
    "day": ("DC", "UPS", "control", "switchgear", "on-load", "transformer",
            "drainage", "water", "workshop", "staff"),
    "emergency": ("DC", "UPS", "control", "switchgear", "substation", "drainage"),
    "maintenance": ("DC", "UPS", "control", "switchgear", "substation", "drainage",
                    "workshop", "maintenance", "staff"),
}


def together(state: str) -> tuple:
    """kW, kvar and kVA of the loads that can run at the same moment."""
    ls = [x for x in AUX if x.tag.split()[0].strip(":") in TOGETHER[state]]
    p = sum(x.kw for x in ls)
    q = sum(x.kw * math.tan(math.acos(x.pf)) for x in ls)
    return p, q, math.hypot(p, q)
# [end: loads]


# The control room has two cooling units, one of them standby: with the grid
# gone only one may run. Its start is 120 kVA (6.2 times rated current).
# The 30 kW compressor of chapter 8 belongs to the battery cooling, which the
# diesel does not feed (decision for REQ-006, chapter 20).
START = 15 / 0.91 / 0.85 * 6.2           # 120.2 kVA
METHODS = {"direct": START, "soft starter 4x": START * 4 / 6.2, "star-delta": START / 3,
           "drive": START * 1.2 / 6.2}
XD = 0.2                              # transient reactance, chapter 8
LIMIT = 0.15                          # largest dip, chapter 8
L_PER_KWH = 0.27
FAIL = 0.02                           # start refused, per call


def one_unit() -> tuple:
    """Emergency loads all at once, with one control-room unit blocked."""
    p, q, _ = together("emergency")
    p, q = p - UNIT_KW, q - UNIT_KW * math.tan(math.acos(0.85))
    return p, q, math.hypot(p, q)


def outage_mean() -> tuple:
    """Mean critical load with one cooling unit running all the time; the fans
    and the tap changers of the main transformers have no supply."""
    rows = {"DC": 1, "UPS": 1, "control": 0.5, "switchgear": 0.6, "substation": 0.5,
            "drainage": 0.3}
    ls = [(x, rows[x.tag.split()[0].strip(":")]) for x in AUX
          if x.tag.split()[0].strip(":") in rows]
    p = sum(x.kw * d for x, d in ls)
    q = sum(x.kw * d * math.tan(math.acos(x.pf)) for x, d in ls)
    return p, q, math.hypot(p, q)


def auxiliary() -> None:
    say("connected", kw=sum(x.kw for x in AUX))
    for st in ax.STATES:
        p, q, s = ax.demand(AUX, st)
        say(f"mean {st}", kw=p, kvar=q, kva=s, with09=0.9 * p, kva09=0.9 * s)
    for st in TOGETHER:
        p, q, s = together(st)
        say(f"together {st}", kw=p, kvar=q, kva=s, margin=1.25 * s,
            pick=ax.next_size(s, 0.25), load400=100 * s / 400)
    p, q, s = outage_mean()
    say("outage mean", kw=p, kvar=q, kva=s, reserve=80 - p, both=p + UNIT_KW * .4)
    cont = [x for x in AUX if x.kind == "continuous"]
    say("continuous", kw=sum(x.kw * x.duty["normal"] for x in cont))
    d = [x for x in AUX if x.tag.split()[0].strip(":") in TOGETHER["emergency"]]
    p, q = sum(x.kw for x in d), sum(x.kw * math.tan(math.acos(x.pf)) for x in d)
    say("critical feeder", kw=p, a=math.hypot(p, q) / S3 / 0.4,
        need=1.25 * math.hypot(p, q) / S3 / 0.4, ratio=630 / 250)
    say("robots feeder", a=60 / .95 / S3 / .4, need=75 / .95 / S3 / .4, ratio=630 / 125)
    p, q, s = together("day")
    say("margins of 315", usable=0.945 * 315, with25=1.25 * s,
        margin=100 * (0.945 * 315 / s - 1))
    for kva in (250, 400):
        say(f"SST {kva}", load=100 * s / kva, i_n=amp(kva / 1000, 0.4),
            fault_ka=ax.sc_current_ka(kva, 0.4, 0.06, fault(1500, False)[1]),
            dip=100 * ax.start_dip(START, kva, 0.06), k236=0.945 * kva)
    say("ch17", kva400=215 * 1.25 / 0.9, kva800=535 * 1.25 / 0.9)
    say("battery aux", all=320 * 1.25 / 0.9, half=160 * 1.25 / 0.9)
    pm, qm, sm = together("maintenance")
    s2 = math.hypot(pm + 60, qm + 60 * math.tan(math.acos(0.85)))
    say("oil plant", before=sm, kva=s2, pct400=100 * s2 / 400, pct378=100 * s2 / 378)
    # one auxiliary transformer or two (rate and repair: teaching values)
    say("one SST", hours=0.01 * 720, event_days=30, years25=100 * (1 - 0.99 ** 25))
    say("K-factor", k=2.36, usable400=400 * 236 / 250)


def generator() -> None:
    say("starts", **{k.replace(" ", "_"): v for k, v in METHODS.items()})
    for kva in (100, 125, 150, 160, 200):
        say(f"dip {kva}", **{m.replace(" ", "_"): 100 * ax.start_dip(s, kva, XD)
                             for m, s in METHODS.items()})
    say("smallest", **{m.replace(" ", "_"): XD * s * (1 - LIMIT) / LIMIT
                       for m, s in METHODS.items()})
    _, _, sm = ax.demand(AUX, "emergency")
    p, q, s = one_unit()
    p2, _, s2 = together("emergency")
    say("diesel", mean_kw=80, mean_kva=sm, need=1.25 * sm, peak_kw=p, peak_kva=s,
        kw_of_125=125 * 0.8, pct_kw=100 * p / 100, pct_kva=100 * s / 125,
        mean_pct=80.0, both_kw=p2, both_kva=s2, peak_need=1.25 * s, derate=100 - p)
    say("diesel 24 h average 70 %", kw=80 / .7, kva=80 / .7 / .8)
    for name, kw in (("80", 80), ("75", outage_mean()[0])):
        say(f"fuel {name} kW 24 h", mwh=0.024 * kw, litre=24 * kw * L_PER_KWH,
            tank=1.2 * 24 * kw * L_PER_KWH)
    for weeks in (2, 4, 13, 26):
        say(f"test every {weeks} weeks", hidden_pct=100 * 0.5 * weeks / 52 / 2,
            exact=100 * (1 - (1 - math.exp(-0.5 * weeks / 52)) / (0.5 * weeks / 52)))
    say("with battery load", need=1.25 * 303 / 0.9, kw_left=100 - 80,
        kva_all=(80 + 223) / 0.8)
    say("battery block", floor=4 + 3.4 / 0.93, worst24=3.4, all_year=4 + 0.3 * 24 / 0.93,
        kva_block=5000, load_pct=100 * 0.223 / 5)


def direct_current() -> None:
    raw, ah = ax.battery_ah(src.DC_DUTY)
    say("dc", raw=raw, sized=ah, charger=ax.charger_a(40, 250, 10),
        low=55 * 1.75, float=55 * 2.23, high=55 * 2.33,
        low_pct=100 * 55 * 1.75 / 110, high_pct=100 * 55 * 2.33 / 110)
    kva, kwh = ax.ups(src.UPS_KW, 0.95, src.UPS_MIN)
    say("ups", kva=kva, kwh=kwh)
    keep = 12 + 25 + UNIT_KW
    say("shed at 60 kW", keep=keep, with_vent=keep + 20, with_light=keep + 15,
        with_drain=keep + 8, shed=one_unit()[0] - keep)
    raw24 = 150 / 60 + 40 * 23.97 + 100 / 60
    say("dc 24 h", raw=raw24, sized=raw24 * 1.11 * 1.25 * 1.1)
    r = 33000 / S3 / 400
    say("ner", v=33000 / S3, r=r, mj=400 ** 2 * r * 10 / 1e6,
        kg=400 ** 2 * r * 10 / (500 * 720), et_mva=33 / S3 * 400 / 1000)
    # uF per phase; the solar cables as in chapter 26
    c_half = {"A": 0.48565, "B": 0.3995 + 0.4025}
    for f, half in (("WS1", "A"), ("WS2", "A"), ("WS3", "B")):
        c_half[half] += sum(c * km for c, km in zip((.30, .25, .21, .21), WS[f]))
    for half, c in c_half.items():
        i = 3 * 2 * math.pi * 50 * c * 1e-6 * 33000 / S3
        say(f"capacitive earth fault half {half}", uf=c, a=i, resistor=400 / i)
    say("bridge", kwh_ups=25 * 1 / 60, kwh15=25 * 0.25 / 60)
    lost = 8760
    say("hours", own=4.5, feeder=8, both=4.5 * 8 / lost, diesel=4.5 * 0.02)


def border() -> None:
    e = 0.2 * S3
    say("meter", pct=e, mwh=e / 100 * 295140, money=e / 100 * 295140 * 0.07,
        two_pct=e * math.sqrt(2), line_pct=100 * 754 / 295140)
    r = 0.847
    a, b = (100 / 132) ** 2 * r, (40 / 132) ** 2 * r
    both = (140 / 132) ** 2 * r
    say("shared", alone=a, third=b, both=both, pro=both * 100 / 140,
        pro3=both * 40 / 140, last3=both - a, last=both - b, cross=both - a - b)
    say("night CT", own_a=amp(0.2416, 132), all_a=amp(0.6, 132),
        pct=100 * amp(0.6, 132) / 600)
    say("line 140 MW", a=amp(140, 132), of=amp(140, 132) / amp(140, 132))
    z = SB / 1000
    x = z / math.hypot(1, 0.1)
    rr = 0.1 * x
    for q in (32.9, 0, -9.95, -20, -32.9):
        say(f"grid 1000, Q {q}", dv=100 * (rr * 1.0 + x * q / 100))
    # exact: fixed source, plant at the far end of the line (chapter 17)
    zg, v = complex(rr, x), 1 + 0j
    for _ in range(100):
        v = 1 + (zg + complex(R_LINE, X_LINE)) * (1 / v).conjugate()
    qr = -X_LINE * abs(1 / v) ** 2
    vb = abs(1 + zg * (1 / v).conjugate())
    say("exact Q 0", dv=100 * (vb - 1), simple=100 * rr, line_mvar=-100 * qr,
        line_term=100 * x * qr, square_term=-50 * x ** 2)
    say("export voltage", r=rr, x=x, q0=-100 * rr / x)
    say("alternatives", capital=450 * 7.06, loss=754 * 0.07, upkeep=0.01 * 3177)


if __name__ == "__main__":
    for f in (drawing, levels, faults, halves, quantities, auxiliary, generator,
              direct_current, border):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8",
                                          newline="\n")
    print("\n".join(OUT))
