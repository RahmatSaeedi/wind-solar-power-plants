"""Chapter 25 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet TR-001.

    python -m companion.ch25.lessons

Writes expected/lessons.txt and diagrams/data/ch25-r-*.csv. The first-draft
programs stay as they were (chapters 43 and 59 import them). Corrected inputs
stand here: failure rate, repair times and the 57 MW of one unit from chapter
18; fault levels 900, 1,000 and 1,500 MVA at the 132 kV bus; bid B's losses;
unit transformers of 5.5 MVA; sound from a half sphere. Teaching values A-326
to A-330, energy model 15.1, money at 70 u/MWh, 7 %, 25 years.
"""
from __future__ import annotations

import cmath
import math

import numpy as np

from companion.ch18 import lessons as l18
from companion.ch24 import lessons as l24
from companion.ch25 import examples_n as en, examples_s as es, examples_v as ev
from companion.ch25 import examples_w as ew, sources as src
from companion.ch25.common import DATA, EXPECTED
from plantp import datapack, transformer as tr

OUT: list[str] = []
M = src.MAIN
B, A = src.BIDS["bid B (low price)"], src.BIDS["bid A (low loss)"]
SN, HV, LV = 63.0, 132.0, 33.0
P0, PK = B["p0_kw"], B["pk_kw"]          # kW of one main unit, bid B (D-029)
PRICE, RATE, YEARS = 70.0, 0.07, 25
YEARLY = l18.YEARLY                      # 0.1058 of the capital a year
MU0 = 4e-7 * math.pi
I_HV = SN * 1e3 / (math.sqrt(3) * HV)
I_LV = SN * 1e3 / (math.sqrt(3) * LV)
PV_UNIT = dict(s=5.5, p0=4.5, pk=45.0, n=10)
WT_UNIT = dict(s=5.5, p0=7.0, pk=50.0, n=12)
HALVES = {"A": (2 / 3, 0.3), "B": (1 / 3, 0.7)}   # share of wind, of PV (ch 18)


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
    return l18.year()


# -------------------------------------------------- A flux, circuit, voltage
def flux() -> None:
    vt = tr.volts_per_turn(1.7, 0.45)
    n_hv, n_lv = HV * 1e3 / math.sqrt(3) / vt, LV * 1e3 / vt
    i_d = I_LV / math.sqrt(3)
    say("turns", vt=vt, n_hv=n_hv, n_lv=n_lv, i_hv=I_HV, i_lv=I_LV, i_delta=i_d,
        at_hv=n_hv * I_HV / 1e3, at_lv=n_lv * i_d / 1e3, mm2=i_d / 3,
        at_no_load=0.002 * n_hv * I_HV / 1e3, i0=0.002 * I_HV)
    for k in (1.00, 1.05, 1.10, 1.15, 1.20):
        say(f"overexcitation {k}", b=1.7 * k, loss=k * k, mag=math.exp(8 * 1.7 * (k - 1)))


def inrush() -> None:
    bn, bs, xa = 1.7, 2.03, 0.30
    for br in (0.0, 0.4, 0.8):
        f = (2 * bn + br * bn - bs) / bn
        stiff = math.sqrt(2) * I_HV / xa * f
        xs = SN / 900.0                    # weakest grid, on the unit's base
        real = math.sqrt(2) * I_HV / (xa + xs) * f
        ik = 900e3 / (math.sqrt(3) * HV)   # A
        say(f"inrush {br}", b_peak=2 * bn + br * bn, stiff=stiff, times=stiff / I_HV,
            weak=real, ik=ik, dip_peak=100 * real / (math.sqrt(2) * ik),
            dip_half=50 * real / (math.sqrt(2) * ik))
    flux_wave = [(d, 1.7 * -math.cos(math.radians(d)),
                  1.7 * (1.8 - math.cos(math.radians(d)))) for d in range(0, 721, 10)]
    table("ch25-r-inrush.csv", "deg,steady,start", flux_wave)


def circuit() -> dict:
    c = tr.from_tests(63_000, 132, P0, 0.20, PK, 12.0)
    say("circuit", **c, r_hv=c["r"] * HV ** 2 / SN, x_hv=c["x"] * HV ** 2 / SN)
    for k in (0.25, 0.5, 0.8, 1.0):
        say(f"efficiency {k}", eta=100 * tr.efficiency(k, 63_000, 0.95, P0, PK),
            loss=P0 + k * k * PK)
    say("best load", k=math.sqrt(P0 / PK), eta=100 * tr.efficiency(math.sqrt(P0 / PK), 63_000, .95, P0, PK))
    rows = []
    for i in range(2, 111, 2):
        k = i / 100
        rows.append((k, P0, k * k * PK, 100 * tr.efficiency(k, 63_000, 0.95, P0, PK)))
    table("ch25-r-efficiency.csv", "k,p0,pk,eta", rows)
    for pf in (1.0, 0.95, 0.90, 0.80):
        say(f"regulation {pf}", pct=tr.regulation_pct(c["r"], c["x"], 1.0, pf))
    return c


def bus_voltage(v_hv: float, p: float, q: float, tap: float, z: float = 0.12) -> tuple:
    """33 kV bus voltage (pu) and the reactive power (Mvar) entering the two
    units, when p MW and q Mvar leave them at the 132 kV side. tap is the
    HV tap: +0.05 means 5 % more HV turns."""
    r = PK / 63e3
    zz = complex(r, math.sqrt(z * z - r * r)) * 100 / 126      # both units, 100 MVA
    i = complex(p, -q) / 100 / v_hv
    # the impedance is kept constant in per unit of the tapped winding
    v_src, i_lv = v_hv / (1 + tap), i * (1 + tap)
    v = v_src + i_lv * zz
    s = v * i_lv.conjugate() * 100
    return abs(v), s.imag


TAPS = [k * 1.25 / 100 for k in range(-8, 9)]


def taps() -> None:
    cases = [("low, idle", 0.90, 0, 0), ("low, full, giving Q", 0.90, 100, 32.9),
             ("rated, full, giving Q", 1.00, 100, 32.9), ("high, idle", 1.10, 0, 0),
             ("high, full, no Q", 1.10, 100, 0), ("high, full, giving Q", 1.10, 100, 32.9),
             ("high, full, absorbing Q", 1.10, 100, -32.9)]
    for name, v, p, q in cases:
        free = bus_voltage(v, p, q, 0.0)[0]
        best = min(TAPS, key=lambda t: abs(bus_voltage(v, p, q, t)[0] - 1.0))
        got, qin = bus_voltage(v, p, q, best)
        lo, hi = -0.5, 0.5
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if bus_voltage(v, p, q, mid)[0] > 1.0 else (lo, mid)
        say(f"tap {name}", v33_tap0=free, ideal=100 * lo, step=100 * best, v33=got, q33=qin)
    for v in (1.0, 0.95, 0.90):            # what the 22 units can give, MW 4.55 each
        s = 5.5 * min(v, 1.0)
        say(f"unit reactive at {v}", mvar=22 * math.sqrt(s * s - (100 / 22) ** 2))
    need = math.hypot(100, 32.9) / 0.9     # current at the grid, as MVA at rated voltage
    say("call at 0.9", need=need, limit=22 * 5.5, margin=100 * (1 - need / 121), one_out=21 * 5.5,
        tapped=need * 0.9375, margin_tap=100 * (1 - need * 0.9375 / 121))
    q33 = 22 * 5.5 * .33                   # a maker's limit: Q at most 33 % of the rating
    say("maker limit", units=q33)
    got = bus_voltage(1.0, 100, 32.9, -0.0625)
    say("grid returns", v33=got[0], q33=got[1])
    say("tap travel", positions=17, steps=16, hv_low=HV * 0.9, hv_high=HV * 1.1, ops=5191, years=100_000 / 5191)


def impedance() -> None:
    r = PK / 63e3
    say("closed and battery", all=12.5363, no_battery=12.1514, factor11=13.5185)   # chapter 23, duties
    for uk in (8, 12, 16):
        z = uk / 100
        x = math.sqrt(z * z - r * r)
        res = {}
        for tag, grid, n in (("split_1000", 1000, 1), ("closed_1500", 1500, 2)):
            way = 100 * 2.824 / HV ** 2 if n == 2 else 0.0     # the 7 km line
            s = 100 / (100 / grid + way + 100 * z / (63 * n))
            res[tag] = s / (math.sqrt(3) * LV)
        q = 105.3 ** 2 * z / 126           # without the magnetising part (chapter 7)
        say(f"impedance {uk}", **res, closed_conv=res["closed_1500"] + l24.BOTH_KA - l24.GRID_KA,
            regulation=tr.regulation_pct(r, x, 1.0, 0.95), q100=q, force=(12 / uk) ** 2)
    say("infinite bus", x=100 / 12, ka=I_LV / 0.12 / 1e3, force=(100 / 12) ** 2)
    say("impedance 13.4", dq=105.3 ** 2 * 0.014 / 126,
        fault=100 / (100 / 1000 + 100 * 0.134 / 63) / (math.sqrt(3) * LV),
        reg=tr.regulation_pct(250 / 63e3, 0.134, 1, .95), reg12=tr.regulation_pct(250 / 63e3, 0.12, 1, .95),
        share=109.2 * (1 / .12) / (1 / .12 + 1 / .134), share2=109.2 * (1 / .134) / (1 / .12 + 1 / .134))


def neutral() -> None:
    e = HV * 1e3 / math.sqrt(3)
    z1 = HV ** 2 / 1000
    z0, zt = 1.4 * z1, 0.9 * 0.12 * HV ** 2 / SN
    say("neutral z", z1=z1, z0=z0, zt=zt)
    for n in (0, 1, 2):
        zz = z0 if n == 0 else 1 / (1 / z0 + n / zt)
        say(f"neutral {n}", ka=3 * e / (2 * z1 + zz) / 1e3, plant=0 if n == 0 else 100 * (1 - zz / z0))


def parallel() -> None:
    a, b = tr.share(126e3, (63e3, 63e3), (0.12, 0.15))
    say("parallel 12 and 15", a=a / 1e3, b=b / 1e3, first_full=63 + 63 * .12 / .15)
    for steps in (1, 2, 4):
        du = 0.0125 * steps
        ic = du / 0.24
        say(f"circulating {steps}", pct=100 * ic, kw=2 * PK * ic * ic, amp=ic * I_LV)
    say("wrong group", du=2 * math.sin(math.radians(15)), i=2 * math.sin(math.radians(15)) / .24)


def harmonics() -> None:
    """Extra winding loss: eddy share times (sum of (Ih/I1)^2 h^2, less 1)."""
    for name, sp in (("good", {5: .03, 7: .02, 11: .012, 13: .008}),
                     ("poor", {5: .08, 7: .05, 11: .03, 13: .02})):
        parts = {h: (v * h) ** 2 for h, v in sp.items()}
        f = sum(parts.values())
        say(f"harmonics {name}", **{f"h{h}": v for h, v in parts.items()}, extra=f,
            loss_pct=9 * f, kw=.09 * f * PK)


# --------------------------------------------------------- A2 heat and money
def hourly_loads() -> dict:
    """Load (pu of 63 MVA) of each main unit, hour by hour: active power of its
    bus half with power factor 0.916 at the 33 kV bus (0.95 at the POC)."""
    y = year()
    out = {}
    for tag, (w, s) in HALVES.items():
        out[tag] = (w * y["w_av"] + s * y["pv_av"]) / l18.PF_BUS / SN
    out["one left"] = np.minimum(y["w_av"] + y["pv_av"], l18.ONE_BUS) / l18.PF_BUS / SN
    return out


def heat() -> None:
    air = datapack.load_hourly()["t_air_c"].to_numpy(float)
    say("rated 30 C", hs=tr.hot_spot(1.0, 30.0), rate=tr.ageing_rate(tr.hot_spot(1.0, 30)))
    for t in (20, 30, 40, 45):
        say(f"hot spot k=1 at {t}", hs=tr.hot_spot(1.0, t), rate=tr.ageing_rate(tr.hot_spot(1.0, t)))
    for k in (0.5, 0.8, 0.95, 1.0, 1.1, 1.2):
        say(f"hot spot at 30 C k={k}", hs=tr.hot_spot(k, 30), rate=tr.ageing_rate(tr.hot_spot(k, 30)))
    for tag, k in hourly_loads().items():
        hs = np.array([tr.hot_spot(x, t) for x, t in zip(k, air)])
        v = 2 ** ((hs - 98) / 6)
        top = np.sort(v)[::-1]
        say(f"year {tag}", kmax=k.max(), kmean=k.mean(), hs_max=hs.max(), hs_mean=hs.mean(),
            days=v.sum() / 24, above_onan=int((k > 50 / 63).sum()),
            top100=100 * top[:100].sum() / v.sum(), llf=(k ** 2).mean())
    say("three kelvin", rate=2 ** 0.5, winding_only=2 ** (3 * 1.3 / 6), h14=2 ** ((26 * (1.4 - 1.1) / 1.3) / 6))
    table("ch25-r-ageing.csv", "t,v", [(t, tr.ageing_rate(t)) for t in range(80, 141, 2)])


def day(load, air_mean: float = 35.0, tau_o: float = 180.0, step: float = 5.0) -> list:
    """Two daily cycles, the second recorded: hour, load, air, top oil, hot spot."""
    d_o, d_h, rows = 30.0, 5.0, []
    for j in range(int(48 * 60 / step)):
        t = (j * step / 60) % 24
        k = load(t)
        air = air_mean + 10 * math.sin(math.pi * (t - 9) / 12)
        d_o += (52 * ((1 + 6 * k * k) / 7) ** 0.8 - d_o) * step / tau_o
        d_h += (26 * k ** 1.6 - d_h) * min(step / 7.0, 1.0)
        if j >= 24 * 60 / step:
            rows.append((t, k, air, air + d_o, air + d_o + d_h))
    return rows


def solar(low: float, high: float):
    def f(t: float) -> float:
        s = math.sin(math.pi * (t - 6) / 12) if 6 <= t <= 18 else 0.0
        return low + (high - low) * max(s, 0.0)
    return f


def hot_days() -> None:
    for name, hi in (("both in service", 0.954), ("one left", 1.0), ("fifteen over", 1.15)):
        rows = day(solar(0.35, hi))
        top = max(rows, key=lambda r: r[4])
        life = sum(tr.ageing_rate(r[4]) for r in rows) * 5 / 60 / 24
        steady = max(tr.hot_spot(r[1], r[2]) for r in rows)
        say(f"hot day {name}", hs=top[4], at=top[0], steady=steady, life=life,
            life_wet=5 * life)
        if name == "one left":
            table("ch25-r-hotday.csv", "h,load,air,oil,hs",
                  [(r[0], 100 * r[1], r[2], r[3], r[4]) for r in rows[::3]])
    for k in (1.1, 1.2, 1.3, 1.5):         # overload from 0.7 at 35 C
        d_o, d_h, lim = 52 * ((1 + 6 * .49) / 7) ** .8, 26 * .7 ** 1.6, None
        for minute in range(1, 1440):
            d_o += (52 * ((1 + 6 * k * k) / 7) ** .8 - d_o) / 180
            d_h += (26 * k ** 1.6 - d_h) / 7
            if lim is None and 35 + d_o + d_h >= 140:
                lim = minute
        say(f"overload {k}", minutes=lim or 0, final=35 + d_o + d_h)
    batt = day(lambda t: 0.95 if (11 <= t < 13 or 19 <= t < 21) else 0.03)
    say("battery day", hs=max(r[4] for r in batt), steady=tr.hot_spot(.95, 45),
        life=sum(tr.ageing_rate(r[4]) for r in batt) * 5 / 60 / 24)


def pv_unit() -> None:
    """The 5.5 MVA inverter behind a 5.5 MVA transformer: catalogue against site."""
    say("PV unit need", at_100=math.hypot(100 / 22, 48.9 / 22), at_5mw=5.0 / 5.5,
        q_at_5=math.sqrt(5.5 ** 2 - 25), old=5 / 0.9)
    limit = tr.hot_spot(1.0, 40.0)         # what the catalogue allows
    sun = 52 * (((49.5 + 0.8 * 12) / 49.5) ** 0.8 - 1)
    sun_white = 52 * (((49.5 + 0.25 * 12) / 49.5) ** 0.8 - 1)
    found: dict = {}
    alt = 0.2 * 5                          # K, teaching: 1 K per 200 m above 1,000 m
    for name, extra in (("45 C", 5.0), ("45 C and altitude", 5.0 + alt),
                        ("45 C, altitude, dark tank", 5.0 + alt + sun),
                        ("45 C, altitude, white tank", 5.0 + alt + sun_white)):
        lo, hi = 0.5, 1.2
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if tr.hot_spot(mid, 40 + extra) < limit else (lo, mid)
        k = lo
        q = math.sqrt(max((5.5 * k) ** 2 - 25, 0))
        k45 = found.setdefault("45 C", k)
        say(f"PV unit {name}", k=k, mva=5.5 * k, mva56=5.6 * k, plate45=5.6 * k / k45, q=q, buy=5.5 / k)
    for name, amb in (("45 C", 45.0), ("45 C and altitude", 45.0 + alt)):
        lo, hi = 0.5, 1.2                  # the main unit with a 40 C, 1,000 m plate
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if tr.hot_spot(mid, amb) < limit else (lo, mid)
        say(f"main unit {name}", k=lo, mva=SN * lo)
    say("PV unit sun", dark=sun, white=sun_white, k_eq=math.sqrt((7 * ((49.5 + 9.6) / 49.5) - 1) / 6))
    for q in (1.0, 2.0):
        say(f"night Q {q}", kw=45 * (q / 5.5) ** 2)
    corners = [("full, giving", .909, .417, 1.006), ("full, absorbing", .909, -.417, 1.006),
               ("night, giving", 0, .44, 1.0), ("night, absorbing", 0, -.44, 1.0)]
    for tap in (-.025, 0.0, .025, .05):
        vs = [ev.lv_voltage(v, tap, p, q) for _, p, q, v in corners]
        wide = [ev.lv_voltage(v * f, tap, p, q) for _, p, q, v in corners for f in (.9875, 1.0125)]
        say(f"unit tap {100 * tap:+.1f}", **{n: v for (n, *_), v in zip(corners, vs)},
            low=min(wide), high=max(wide))


def loss_money() -> dict:
    y = year()
    loads = hourly_loads()
    f0 = {}
    for tag, (w, s) in HALVES.items():
        f0[tag] = float(((w * y["w_av"] + s * y["pv_av"]) ** 2).mean()) / SN ** 2
    llf_low = sum(f0.values()) / 2
    llf = float(np.mean([(loads[t] ** 2).mean() for t in "AB"]))
    for name, rate in (("7", 0.07), ("7.5", 0.075)):
        a, b = tr.ab_factors(PRICE, YEARS, rate, llf)
        a2, b2 = tr.ab_factors(PRICE, YEARS, rate, 0.128)
        say(f"factors {name}", a=a, b=b, llf=llf, llf_low=llf_low, b_0128=b2,
            A=A["price"] + a * A["p0_kw"] + b * A["pk_kw"], B=B["price"] + a * B["p0_kw"] + b * B["pk_kw"])
    say("bids contract", A=1950 + tr.loss_cost(28, 215, 6.84, .88), B=1700 + tr.loss_cost(42, 290, 6.84, .88))
    a, b = tr.ab_factors(PRICE, YEARS, RATE, llf_low)
    say("bids pf1", llf=llf_low, b=b, A=A["price"] + a * A["p0_kw"] + b * A["pk_kw"],
        B=B["price"] + a * B["p0_kw"] + b * B["pk_kw"], saves=14 * 8.76 + 75 * 8.76 * llf_low)
    f_wt = float(((y["w_av"] / 12 / 5.5) ** 2).mean())
    say("factor turbine unit", llf=f_wt, b=tr.ab_factors(PRICE, YEARS, RATE, f_wt)[1])
    kwh = 14 * 8.76 + 75 * 8.76 * llf      # MWh a year that bid A saves in one unit
    af = (1 - 1.07 ** -25) / 0.07
    say("bids", saves=kwh, value=kwh * PRICE / 1e3, extra=250 * YEARLY, pv=kwh * PRICE / 1e3 * af,
        break_price=250 / (kwh * af / 1e3), break_contract=70 * 250 / (14 * 6.84 + 75 * .88))
    return dict(llf=llf)


def loss_year() -> None:
    y = year()
    w, pv = y["w_av"], y["pv_av"]
    parts = {}
    for tag, pf_bus, pf_unit in (("q0", 1.0, 1.0), ("pf95", l18.PF_BUS, l18.PF_UNIT)):
        main = sum(PK * float((((a * w + b * pv) / pf_bus / SN) ** 2).sum()) for a, b in HALVES.values()) / 1e3
        wt = 12 * 50 * float(((w / 12 / pf_unit / 5.5) ** 2).sum()) / 1e3
        pu = 10 * 45 * float(((pv / 10 / pf_unit / 5.5) ** 2).sum()) / 1e3
        parts[tag] = (main, wt, pu)
        say(f"loss year load {tag}", main=main, wind=wt, pv=pu, all=main + wt + pu,
            llf_wind=wt * 1e3 / (600 * 8760), llf_pv=pu * 1e3 / (450 * 8760), llf_main=main * 1e3 / (2 * PK * 8760))
    idle = (2 * P0 * 8.76, 12 * 7 * 8.76, 10 * 4.5 * 8.76)
    d = l24.budget()
    tot = sum(idle) + sum(parts["q0"])
    say("loss year idle", main=idle[0], wind=idle[1], pv=idle[2], all=sum(idle), kw=sum(idle) / 8.76)
    say("loss year", transformers=tot, cables=d["cables"], line=d["line"], total=tot + d["cables"] + d["line"],
        ch24=sum(d.values()), model=float(y["el_loss"].sum()), model_idle=876.0,
        units_over_main=(tot - idle[0] - parts["q0"][0]) / (idle[0] + parts["q0"][0]),
        money=tot * PRICE / 1e3)
    table("ch25-r-lossyear.csv", "k,noload,load",
          [(k, idle[k], parts["q0"][k]) for k in range(3)])
    bess = 4 * 4.5 * 8.76
    say("battery units", idle=bess, load=4 * 45 * .15 * 8.76)
    poc = y["poc"]
    low = int((poc < 10).sum())
    dark = int((pv <= 0.001).sum())
    say("night", hours_low=low, saved=P0 * low / 1e3, value=P0 * low * PRICE / 1e6,
        dark=dark, pv_idle=45 * dark / 1e3, pv_value=45 * dark * PRICE / 1e6,
        amorphous=10 * 3.1 * 8.76, amorphous_value=10 * 3.1 * tr.ab_factors(70, 25, .07, 1)[0])
    om = 2 * math.pi * 50
    q = lambda c, km: (33e3) ** 2 * om * c * 1e-6 * km / 1e6
    wind = q(.30, sum(s[0] for s in l24.WS.values())) + q(.21, sum(sum(s[1:]) for s in l24.WS.values()))
    pvq = q(.25, 5.21)
    line, m, pvu, wtu = 0.35, -2 * 63 * .002, -55 * .008, -66 * .012
    net = wind + pvq + line + m + pvu + wtu
    say("night Q", wind=wind, pv_cables=pvq, line=line, main=m, pv_units=pvu, wind_units=wtu, net=net,
        pv_off=net - pvu)


def one_or_two() -> None:
    p = l18.export()
    above = float(np.clip(p - l18.ONE_OUT, 0, None).mean())
    mean = float(p.mean())
    e6, e1 = 4380 * above, 8760 * above
    say("one out", mw=l18.ONE_OUT, above=above, hours=int((p > l18.ONE_OUT).sum()), six=e6, year=e1, month=730 * above,
        month_k=730 * above * .07, spare=720 * above, k6=e6 * .07, k12=e1 * .07, ks=720 * above * .07)
    ways = {"repair": (900, e6 * .07), "new": (1700, e1 * .07), "pool": (1050, 720 * above * .07)}
    for k, (c, lost) in ways.items():
        say(f"way {k}", cost=c, lost=lost, all=c + lost)
    fee = 2 * .01 * (sum(ways["repair"]) - sum(ways["pool"]))
    dear = 2 * .01 * (sum(ways["new"]) - sum(ways["pool"]))
    say("pool range", all_repair=fee, all_lost=dear, half=(fee + dear) / 2, fifty_years=100 * (1 - .99 ** 50))
    say("pool", without=.02 * sum(ways["repair"]), with_=.02 * sum(ways["pool"]), fee=fee)
    saved = .02 * (4380 - 720) * above
    say("own spare", mwh=saved, value=saved * .07, yearly=1700 * YEARLY)
    say("one 125", event=4380 * mean, yearly=43.8 * mean, two=.02 * e6)
    m = year()["month"]
    lost = np.clip(p - l18.ONE_OUT, 0, None)
    by = [float(lost[m == i].sum()) for i in range(12)]
    say("late by month", best=min(by), best_m=int(np.argmin(by)) + 1, worst=max(by), worst_m=int(np.argmax(by)) + 1,
        months=" ".join(f"{b:.0f}" for b in by))
    table("ch25-r-late.csv", "m,mwh", [(i + 1, b) for i, b in enumerate(by)])


def three_winding() -> None:
    zh, z1, z2 = ev.star(.06, .06, .11)
    ib = 5.5e6 / (math.sqrt(3) * 600)
    say("three winding", zh=zh, z1=z1, z2=z2, fault=1 / (zh + z1), ka=ib / (zh + z1) / 1e3, left=z1 / (zh + z1), ib=ib)
    for name, b, d in (("equal", 1, 0), ("half", .5, 0), ("20 deg", 1, 20)):
        say(f"cancel {name}", pct=abs(2 - 2 * b * cmath.exp(1j * math.radians(d))))


# ------------------------------------------------------------- B the product
def ux(gap: float, h: float, turns: float = 194.0) -> float:
    vt = 33e3 / turns
    return 100 * 2 * math.pi * 50 * MU0 * math.pi * 1.10 * turns * 636.4 / (h * vt) * (gap + .15 / 3)


def build() -> None:
    say("ux", base=ux(.13, 1.5), gap=ux(.153, 1.5), short=ux(.13, 1.35), turns=ux(.13, 1.5, 194 * 1.1),
        b_turns=1.7 / 1.1, turns_ratio=ux(.13, 1.5, 194 * 1.1) / ux(.13, 1.5))
    for wkg, bf in ((.90, 1.15), (1.05, 1.15)):
        say(f"core {wkg}", t=42e3 / (wkg * bf) / 1e3)
    for j in (2.5, 3.0, 3.5):
        per = 2.1e-8 * (j * 1e6) ** 2
        say(f"copper {j}", w_kg=per / 8900, t=290e3 / 1.10 / per * 8.9)
    for t in (2.5, 1.8, 1.2):
        s = .10 * (t / 2.5) ** 2
        pk = 290 / 1.10 * (1 + s)
        say(f"strand {t}", share=100 * s, kw=pk, value=(290 - pk) * .88)
    for uk in (12, 10, 8):
        ip = 1.9 * math.sqrt(2) * 636.4 * 100 / uk
        b = MU0 * 194 * ip / 1.5
        p = b * b / (2 * MU0) / 1e6
        say(f"force {uk}", ka=ip / 1e3, b=b, p=p, r=.55 + .13 / 2 + .075 / 2, hoop=p * (.55 + .065 + .0375) / (.06 * .6))
    x_all = 100 / 12 / (1 + (63 / 1500) / .12)
    say("force grid", pu=x_all, ratio=(x_all / (100 / 12)) ** 2)
    for a in (10.0, 5.0, 2.5):
        first = 650 * (1 - math.sinh(a * 79 / 80) / math.sinh(a))
        say(f"impulse {a}", kv=first, times=first / (650 / 80))
    table("ch25-r-impulse.csv", "x,even,plain,inter",
          [(x / 40, 100 * (1 - x / 40), 100 * math.sinh(10 * (1 - x / 40)) / math.sinh(10),
            100 * math.sinh(2.5 * (1 - x / 40)) / math.sinh(2.5)) for x in range(41)])
    say("oil", swing=7.5e-4 * 22 * 110, tank=1.3 * 7.5e-4 * 22 * 110)
    for mode, s, h in (("ONAN", 50, 6), ("ONAF", 63, 12)):
        p = P0 + PK * (s / 63) ** 2
        say(f"radiator {mode}", kw=p, m2=p * 1e3 / (h * 40))
    for dt in (10, 15, 20):
        say(f"tower {dt}", m3s=57e3 / (1.2 * 1005 * dt), site=57e3 / (1.2 * .863 * 1005 * dt))
    say("tower with cable", kw=57 + 45.7, site=(57 + 45.7) * 1e3 / (1.2 * .863 * 1005 * 15))
    i = 5e6 / (math.sqrt(3) * 690)
    lv = 3 * i * i * .095 * .11 / 12
    i2 = 5e6 / (math.sqrt(3) * 33e3)
    mv = 3 * i2 * i2 * .32 * .11
    y = year()
    llf = float(((y["w_av"] / 60) ** 2).mean())
    say("nacelle", amp=i, lv_kw=lv / 1e3, lv_pct=100 * lv / 5e6, mv_kw=mv / 1e3, llf=llf,
        mwh=(lv - mv) * llf * 8760 / 1e6, twelve=12 * (lv - mv) * llf * 8760 / 1e9,
        share=(lv - mv) * llf * 8760 / 1e6 / (y["w_av"].sum() / 12) * 100)
    say("drying", kg=8e3 * .075, kn=101.3 * 24, per=101.3 * 4)
    say("ester", main=22 * 2 * 1.2, unit=2.6 * 2 * 1.2)


# ----------------------------------------------- C, D tests, journey, dossier
def tests() -> None:
    for name, pf in (("no-load", .15), ("load", .03)):
        t = math.tan(math.acos(pf))
        say(f"phase error {name}", tan=t, pct=100 * t * 5e-4)
    k = (235 + 75) / (235 + 22)
    say("reference loss", k=k, right=155 * k + 72 / k, wrong=227 * k)
    times = [0.5, 1, 2, 3, 4, 5, 6, 7, 8]
    rises = [9.8, 18.7, 32.6, 42.0, 48.3, 52.5, 55.3, 57.0, 58.2]
    rf, tau = es.fit_rise(times, rises)
    d1, d2 = 48.3 - 32.6, 55.3 - 48.3       # equal steps of two hours
    d0 = 55.3 - 42.0
    say("heat run", final=rf, tau=tau, three_point=(42 * 42 - 18.7 * 52.5) / (2 * 42 - 18.7 - 52.5), d1=d1, d2=d2, d0=d0,
        aitken=(48.3 ** 2 - 32.6 * 55.3) / (2 * 48.3 - 32.6 - 55.3), step3=(42.0 ** 2) / (2 * 42.0 - 55.3))
    table("ch25-r-heatrun.csv", "h,meas,fit", [(t, r, rf * (1 - math.exp(-t / tau))) for t, r in zip(times, rises)])
    table("ch25-r-heatfit.csv", "h,fit", [(t / 4, rf * (1 - math.exp(-t / 4 / tau))) for t in range(0, 49)])
    for t, meas in ((10, .16), (10, .12), (-5, .11)):
        exp = 1.263 * (t + 273.15) / 303.15 - 1.013
        say(f"gas {t} {meas}", expected=exp, lost=100 * (1 - (1.013 + meas) / (1.013 + exp)))
    say("transport", mass=95 - 19.4 - 3.0 - .6, axle=72 / 8)
    f = [10 ** (2 + 3.3 * j / 299) for j in range(300)]
    ref = en.trace(f, 0.0)
    for s in (.005, .02, .06):
        say(f"fra {s}", cc=en.correlation(ref, en.trace(f, s)))
    table("ch25-r-fra.csv", "f,ref,after", list(zip(f, ref, en.trace(f, .06)))[::3])
    for name, a, b in (("C", 448, 470), ("tan", .0034, .0049)):
        say(f"bushing {name}", pct=100 * (b / a - 1))
    for name, pays in (("progress", [(20, .1), (17, .1), (12, .3), (6, .3), (4, .1), (1, .1)]),
                       ("delivery", [(20, .1), (4, .8), (1, .1)])):
        say(f"milestones {name}", k=sum(1700 * s * (1.07 ** (m / 12) - 1) for m, s in pays))


def accept(name: str, declared: float, measured: float, rule: tuple) -> bool:
    kind, tol = rule
    if kind == "max":
        return measured <= declared * (1 + tol)
    if kind == "band":
        return abs(measured - declared) <= tol * declared
    if kind == "abs":
        return abs(measured - declared) <= tol
    return measured <= declared


PV_DOSSIER = [("no-load loss kW", 4.5, 5.4, ("max", .15)), ("load loss kW", 45.0, 46.8, ("max", .15)),
              ("impedance %", 6.0, 6.2, ("band", .10)), ("top-oil rise K", 60.0, 61.5, ("limit", 0)),
              ("winding rise K", 65.0, 64.0, ("limit", 0)), ("sound dB", 72.0, 73.5, ("limit", 0))]


def dossiers() -> None:
    for title, rows in (("main", src.DOSSIER), ("PV", PV_DOSSIER)):
        for name, d, m, rule in rows:
            say(f"dossier {title} {name}", ok=accept(name, d, m, rule), over=100 * (m / d - 1) if d else m)
    say("penalty", noload=1.1 * 6.84, load=12 * .88, all=1.1 * 6.84 + 12 * .88,
        pv_p0=.9 * 6.84, pv_pk=1.8 * .88, pv_one=.9 * 6.84 + 1.8 * .88)
    p0 = [4.42, 4.51, 4.47, 4.60, 4.38, 4.55, 4.49, 4.63, 4.44, 4.58]
    pk = [44.1, 45.6, 44.9, 46.2, 43.8, 45.1, 44.7, 46.8, 44.0, 45.9]
    a, b = max(np.mean(p0) - 4.5, 0), max(np.mean(pk) - 45, 0)
    say("series", p0=np.mean(p0), pk=np.mean(pk), p0max=max(p0), pkmax=max(pk), m0=10 * a * 6.84, mk=10 * b * .88, money=10 * (a * 6.84 + b * .88))


def condition() -> None:
    for f in (.05, .3, 1, 3, 6):
        say(f"furan {f}", dp=ev.dp_from_furan(f))
    w = dict(DGA=.30, oil=.15, furans=.20, bushings=.15, OLTC=.10, history=.10)
    u = dict(T1=(1, 1, 1, 2, 1, 1), T2=(3, 2, 2, 1, 2, 2))
    for n, s in u.items():
        say(f"health {n}", index=100 * (4 - sum(a * b for a, b in zip(w.values(), s))) / 3)
    for air in (35.0, 20.0):
        ok = day(solar(.35, .954), air)
        bad, d_o = [], ok[0][3] - ok[0][2]
        for t, k, a, *_ in ok:
            kk = k * (63 / 50 if t >= 11 else 1)
            d_o += (52 * ((1 + 6 * kk * kk) / 7) ** .8 - d_o) * 5 / 180
            bad.append((t, a + d_o))
        model = next(t for (t, v), r in zip(bad, ok) if v - r[3] > 5)
        fixed = next((t for t, v in bad if v > 95), float("nan"))
        say(f"fans fail air {air:.0f}", model=model, fixed=fixed, top=max(v for _, v in bad),
            top_ok=max(r[3] for r in ok))
        if air == 20.0:
            table("ch25-r-residual.csv", "h,model,meas",
                  [(r[0], r[3], v) for r, (_, v) in list(zip(ok, bad))[::3]])
    af = (1 - 1.07 ** -25) / .07
    a7, _ = tr.ab_factors(PRICE, YEARS, .07, .128)
    items = dict(price=1700.0, losses=a7 * 42 + a7 * BLLF * 290, care=8 * af,
                 tap=40 / 1.07 ** 10 + 40 / 1.07 ** 20, monitor=60.0, end=-15 / 1.07 ** 25)
    tot = sum(items.values())
    say("life cost", **items, all=tot, share_price=100 * 1700 / tot, share_loss=100 * items["losses"] / tot,
        share_care=100 * (items["care"] + items["tap"] + 60) / tot)


# ------------------------------------------------- E, F care, fire, sound
def care() -> None:
    air = 22 * 7.5e-4 * 25
    for rh, wv in ((50, 11.5), (80, 18.4)):
        kg = air * wv * .365
        say(f"breather {rh}", m3=air, kg=kg, months=.75 / kg * 12)
    say("earthing", mva=33e3 / math.sqrt(3) * 400 / 1e6)
    say("spares held", k=25 + 8 + 60 + 5 + 4 + 6 + 3)
    say("bund", oil=1.1 * 22, rain=.05 * 60, all=1.1 * 22 + 3)
    q = 50 * .039 * 46e6
    for r in (8, 12, 16, 24):
        say(f"flux {r}", kw=.3 * q / (4 * math.pi * r * r) / 1e3, total=q / 1e6)
    say("drain", ls=22 / .6, v200=22 / 600 / (math.pi * .1 ** 2))
    for name, ms, ka in (("fuse", 5, 3.0), ("fast", 80, 6.0), ("graded", 400, 6.0)):
        say(f"arc {name}", kj=2 * ka * ms)
    lw = 72 + 20 * math.log10(2) + 8         # half sphere, from 72 dB at 2 m
    two = lw + 10 * math.log10(2)
    say("sound", lw=lw, two=two, **{f"at{r}": half(two, r) for r in (50, 120, 200, 400, 800)})
    parts = {}
    for name, lp, n, r in (("main", 72, 2, 120), ("pv_tr", 62, 10, 300), ("inv", 70, 10, 300), ("hvac", 75, 8, 250)):
        parts[name] = half(lp + 14.02 + 10 * math.log10(n), r)
    say("at home", **parts, day0=add([parts["main"], parts["pv_tr"], parts["inv"]]),
        night0=add([parts["main"], parts["pv_tr"]]), day1=add(parts.values()),
        night1=add([parts["main"], parts["pv_tr"], parts["hvac"]]))
    for k in (.35, .6, .95, 1.15):
        say(f"load noise {k}", db=add([72, 68 + 40 * math.log10(k)]))
    # masses of the design lesson: core 40.6 t, copper 12.4 t; the rest of 95 t is steelwork
    core, cu, oil, ins = 40.6, 12.4, 19.4, 8.2
    steel = 95 - core - cu - oil - ins
    mats = core * 2.5 + cu * 4 + steel * 2 + oil + ins * 1.5
    y = year()
    main = sum(PK * float((((a * y["w_av"] + b * y["pv_av"]) / SN) ** 2).sum()) for a, b in HALVES.values()) / 2e3
    life = 25 * .5 * (P0 * 8.76 + main)
    say("carbon", core=core, copper=cu, steel=steel, oil=oil, insulation=ins, materials=mats, losses=life, times=life / mats, one_year=P0 * 8.76 + main)


def half(lw: float, r: float) -> float:
    """Book convention (chapter 14): half sphere and 2 dB per km."""
    return lw - 20 * math.log10(r) - 8 - 2 * r / 1000


def add(levels) -> float:
    return 10 * math.log10(sum(10 ** (x / 10) for x in levels))


# ------------------------------------------------------------- G substation
def yard() -> None:
    mean = float(l18.export().mean())
    br, bb = src.BUS["breaker"], src.BUS["busbar section"]
    line, bus = br[0] * br[1], bb[0] * bb[1]   # a transformer breaker is cut off by its own Q9
    h = line + bus
    say("bus gain", line=line, bus=bus, hours=h, mean=mean, mwh=h * mean, k=h * mean * .07,
        capital=h * mean * .07 / YEARLY, capital140=h * mean * .14 / YEARLY)
    # per bay: breaker, earth switch, 3 CTs, 3 arresters; disconnectors 1 (single bus) or 3
    say("yard items", single=3 * (1 + 1 + 3 + 3) + 3 + 6, double=4 + 5 + 12 + 9 + 11 + 9)
    say("yard", single=3 * 11 * 45, double=4 * 11 * 54)
    net = np.clip(year()["net"], 0, None)
    mw = lambda pct: pct * 600 * math.sqrt(3) * .132 * .95
    for pct in (.01, .05, .20):
        say(f"meter below {pct}", mw=mw(pct), amp=600 * pct, energy=100 * net[net < mw(pct)].sum() / net.sum(),
            hours=int(((net < mw(pct)) & (net > 0)).sum()), mwh=net[net < mw(pct)].sum())
    say("meter error", pct05=.005 * net.sum(), k=.005 * net.sum() * .07)
    d = math.exp(-1200 / 8150)
    say("altitude", d=d, up=1 / d, kv=650 / d,
        from_1000=math.exp(200 / 8150), kv_1000=650 * math.exp(200 / 8150))
    say("seismic", weight=95 * 9.81, f03=.3 * 95 * 9.81, tip=.3 * 95 * 9.81 * 2, hold=95 * 9.81 * 2.25)
    area = math.pi / 4 * (.1 ** 2 - .088 ** 2)
    inertia = math.pi / 64 * (.1 ** 4 - .088 ** 4)
    wt = area * 2700 * 9.81
    for s in (8, 10, 12):
        say(f"tube {s}", w=wt, sag=5e3 * wt * s ** 4 / (384 * 70e9 * inertia), limit=s * 5)
    # the 132 kV bus of the plant: 1,500 MVA grid through 7 km of line, peak factor 1.7
    say("tube force", rated=.866 * 2e-7 * (2.5 * 31.5e3) ** 2 / 2)


BLLF = 0.0


def main() -> None:
    global BLLF
    flux(); inrush(); circuit(); taps(); impedance(); neutral(); parallel(); harmonics()
    heat(); hot_days(); pv_unit()
    BLLF = loss_money()["llf"]
    loss_year(); one_or_two(); three_winding()
    build(); tests(); dossiers(); condition(); care(); yard()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
