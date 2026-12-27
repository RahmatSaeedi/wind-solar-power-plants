"""Chapter 26 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet PR-001.

    python -m companion.ch26.lessons

Writes expected/lessons.txt and diagrams/data/ch26-r-*.csv. The first-draft
programs and outputs stay as they were (chapters 46, 50, 59 and the
appendices use them). Corrected here:
- one story of fault levels, always at the regional 132 kV bus: 900, 1,000
  and 1,500 MVA, with the 7.06 km line and the two bus arrangements;
- 22 units of 5.5 MVA (the first draft had 5.26), 400 mm2 where a cable
  carries three turbines, section lengths of chapter 18;
- the feeder pickup follows the larger unit: 500 A, not 480 A;
- a line-to-line fault on the delta side shows the full three-phase value in
  one phase of the 132 kV side, so that relay needs a longer time;
- converter current divides between fault and grid, it is not all added;
- the earth grid carries only the current that returns to distant sources, and
  the 7.06 km line stands in that circuit too (zero sequence: 3 x X1, teaching);
- a hot down conductor has a rising resistance (300 K, not 199 K).
Teaching values A-331 to A-335. Nothing here is a recommended setting.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch24 import sources as s24
from companion.ch26.common import DATA, EXPECTED
from plantp import protection as pr

OUT: list[str] = []
S3 = math.sqrt(3)
W = 2 * math.pi * 50
E33 = 33e3 / S3
ZB33 = 33 ** 2 / 100                    # ohm on 100 MVA
IB33 = 100e6 / (S3 * 33e3)              # A
GRID = {900: 6.0, 1000: 10.0, 1500: 8.0}  # MVA: X/R at the regional bus
X_LINE, R_LINE = 2.824, 0.847           # ohm, 7.06 km
X0_LINE = 3 * X_LINE                    # teaching value; no maker's figure yet
XT = 0.12 * 100 / 63
XU = 0.06 * 100 / 5.5
# km and mm2 of each section from the bus outwards (chapters 18 and 24)
WS = {"WS1": (1.88, 1.20, 0.60, 0.60), "WS2": (1.71, 0.60, 1.20, 0.60),
      "WS3": (1.97, 0.60, 0.60, 1.70)}
MM4 = (630, 400, 240, 240)
PV = {"PVF1": ((0.952, 630), (0.17, 400), (0.17, 240), (0.17, 240)),
      "PVF2": ((0.854, 400), (0.73, 240), (0.17, 240)),
      "PVF3": ((1.657, 400), (0.17, 240), (0.17, 240))}
HALF = {"A": ("WS1", "WS2", "PVF3"), "B": ("WS3", "PVF1", "PVF2")}
S_UNIT = 5.5
K_CONV = 1.1                            # fault current / rated current
FEEDER = dict(pickup=500.0, tms=0.10)
INCOMER = dict(pickup=1600.0, tms=0.12)
HV = dict(pickup=400.0, tms=0.20)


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


def sections(name: str) -> list:
    return [*zip(WS[name], MM4)] if name in WS else list(PV[name])


def r90(mm: int) -> float:
    return s24.MV_CABLES[mm]["r20"] * (1 + 0.00403 * 70)


def z_cable(name: str, n: int | None = None) -> complex:
    """Impedance (ohm) of the first n sections of a feeder, hot conductor."""
    return sum((complex(r90(mm), s24.MV_CABLES[mm]["x"]) * km
                for km, mm in sections(name)[:n]), 0j)


def c_feeder(name: str) -> float:
    return sum(s24.MV_CABLES[mm]["c"] * km for km, mm in sections(name))


def x_bus(grid: float, closed: bool = False) -> float:
    """Reactance (pu, 100 MVA) from the source to the 33 kV bus."""
    return 100 / grid + X_LINE / 174.24 + XT / (2 if closed else 1)


def ik_bus(grid: float, closed: bool = False) -> float:
    return IB33 / x_bus(grid, closed)


def ik_far(name: str, grid: float, closed: bool = False, n: int | None = None) -> float:
    return E33 / abs(complex(0, x_bus(grid, closed) * ZB33) + z_cable(name, n))


def amp(mva: float, pu: float = 1.0) -> float:
    return mva * 1e6 / (S3 * 33e3 * pu)


def i_conv(units: int) -> float:
    return units * K_CONV * amp(S_UNIT)


def units_of(name: str) -> int:
    return len(sections(name))


T = {"feeder": FEEDER, "incomer": INCOMER, "hv": HV}


def t(relay: str, i: float) -> float:
    d = T[relay]
    return pr.trip_time(i, d["pickup"], d["tms"])


# --- group A -------------------------------------------------------------
def levels() -> None:
    for g in GRID:
        for closed in (False, True):
            ib = ik_bus(g, closed)
            far = ik_far("WS1", g, closed)
            say(f"fault {g} {'closed' if closed else 'open'}", bus=ib, bus_ll=ib * S3 / 2,
                far3=far, far_ll=far * S3 / 2, regional=g * 1e6 / (S3 * 132e3))
    for f in (*WS, *PV):
        say(f"far end {f}", z=abs(z_cable(f)), r=z_cable(f).real, x=z_cable(f).imag,
            min_ll=ik_far(f, 900) * S3 / 2)
        say(f"feeder {f}", head=ik_bus(1500, True) + i_conv(22 - units_of(f)),
            head_open=ik_bus(1500) + i_conv(11 - units_of(f)), far_weak=ik_far(f, 900),
            load=amp(S_UNIT * units_of(f), .95))
    zg = 100 / 1000 / math.sqrt(1 + 100)
    say("resistance check", x=x_bus(1000), z=abs(complex(zg + R_LINE / 174.24 + 0.0046 * 100 / 63, x_bus(1000))))


def converters() -> None:
    one = amp(S_UNIT)
    say("one unit", rated=one, fault=K_CONV * one, times_grid=ik_bus(1000) / (K_CONV * one))
    half = i_conv(11)
    say("converters", half=half, both=i_conv(22), half_batt=half + 2 * K_CONV * amp(5),
        both_batt=i_conv(22) + 4 * K_CONV * amp(5), pct_open=100 * half / ik_bus(1000),
        hv=i_conv(22) / 4, hv_batt=(i_conv(22) + 4 * K_CONV * amp(5)) / 4)
    for f in ("WS1", "PVF3"):
        n = units_of(f)
        others = i_conv(11 - n)
        say(f"relay sees head {f}", others=others, grid=ik_bus(1000), total=ik_bus(1000) + others,
            own=i_conv(n))
    # plant without the grid
    say("no grid", seen=i_conv(7), t=t("feeder", i_conv(7)), of_load=i_conv(7) / amp(7 * S_UNIT),
        seen_night=i_conv(2), ws2=i_conv(4), seen_all=i_conv(18), t_all=t("feeder", i_conv(18)))


def sequence() -> None:
    a = pr.A
    i0, i1, i2 = pr.sequence(300 + 0j, 0j, 0j)
    say("sequence of one phase", i0=abs(i0), i1=abs(i1), i2=abs(i2))
    i0, i1, i2 = pr.sequence(0j, 300 + 0j, -300 + 0j)
    say("sequence line-line", i0=abs(i0), i1=abs(i1), i2=abs(i2))
    z1 = complex(0, x_bus(1000) * ZB33)
    z0 = 2j
    solid = pr.fault_currents(E33, z1, z1, z0)
    ner = pr.fault_currents(E33, z1, z1, z0, 47.6)
    say("slg", z1=abs(z1), three=solid["3ph"], ll=solid["LL"], solid=solid["SLG"], ner=ner["SLG"],
        three_r=3 * 47.6)
    for r in (0, 10, 50, 100, 430):
        say(f"slg fault resistance {r}", a=pr.fault_currents(E33, z1, z1, z0, 47.6 + r)["SLG"])
    # star and delta: a line-to-line fault on the delta side
    ll = S3 / 2
    ic = [0, ll, -ll]
    y = [(ic[0] - ic[1]) / S3, (ic[1] - ic[2]) / S3, (ic[2] - ic[0]) / S3]
    say("LL through Yd", a=y[0], b=y[1], c=y[2], _=abs(a))


def neutral() -> None:
    for f in (*WS, *PV):
        c = c_feeder(f)
        say(f"capacitive {f}", c=c, a=3 * W * c * 1e-6 * E33)
    tot = {}
    for h, fs in HALF.items():
        tot[h] = sum(3 * W * c_feeder(f) * 1e-6 * E33 for f in fs)
        say(f"capacitive half {h}", a=tot[h], times=400 / tot[h])
    i_c = tot["A"]
    say("earth fault total", a=math.hypot(400, i_c), healthy=S3)
    say("solid screen", solid=pr.fault_currents(E33, 1j * x_bus(1000) * ZB33, 1j * x_bus(1000) * ZB33, 2j)["SLG"])


# --- eyes and ears -------------------------------------------------------
def cts() -> None:
    for name, n, rct, rb, vk in (("feeder", 600, 3.0, 1.5, 200), ("feeder small", 600, 3.0, 1.5, 100),
                                 ("incomer", 1600, 5.0, 1.5, 200)):
        i = 12_500 / n
        say(f"ct {name}", isec=i, steady=i * (rct + rb), need=2 * i * (rct + rb), knee=vk)
    r = 0.0184 * 400 / 4
    say("burden leads", r=r, va1=r, va5=25 * r, total1=r + .5, total5=25 * r + .5)
    for xr in (5, 14, 20, 40):
        say(f"offset X/R {xr}", tau=xr / W * 1e3, kappa=1.02 + .98 * math.exp(-3 / xr), size=1 + xr)
    # flux needed against time for X/R 14
    tau = 14 / W
    def core(ms):
        """Flux of the core, starting from zero; 1 = peak of the AC part alone."""
        return W * tau * (1 - math.exp(-ms / 1e3 / tau)) - math.sin(W * ms / 1e3)
    for ms in (3, 5, 8.5, 10, 20, 60, 70):
        say(f"core flux {ms} ms", k=core(ms))
    say("core of factor two", ms=next(m / 100 for m in range(1, 5000) if core(m / 100) >= 2))
    rows = []
    for ms in np.linspace(0, 100, 401):
        x = ms / 1e3
        ac = math.sin(W * x - math.pi / 2)
        dc = math.exp(-x / tau)
        flux = core(ms)
        rows.append((ms, ac + dc, dc, flux))
    table("ch26-r-offset.csv", "ms,total,dc,flux", rows)


def reliability() -> None:
    p = 0.01 * 0.02
    say("two relays", p=p, per=1 / p)
    for b in (0.05, 0.10, 0.20):
        c = b * 0.01 + (1 - b) * 0.01 * (0.02)
        say(f"common cause {b}", p=c, times=c / p)
    say("performance", dep=39 / 40, sec=39 / 41)
    for years in (1, 2, 4, 6, 8):
        say(f"hidden {years}", bare=2 * years / 2, watched=0.2 * 2 * years / 2)


def trip_circuit() -> None:
    say("dc fault", a=110 / 0.035, v=110)
    say("coil", w=110 * 5)


# --- grading -------------------------------------------------------------
def cases() -> list:
    """(name, feeder sees, incomer sees, HV sees); arithmetic sums, on the safe side."""
    out = []
    for g in (900, 1000, 1500):
        for closed in (False, True):
            b = ik_bus(g, closed)
            per = b / (2 if closed else 1)
            others = i_conv(18 if closed else 7)
            tag = f"{g} {'closed' if closed else 'open'}"
            out.append((f"head 3ph {tag}", b + others, per, per / 4))
            out.append((f"head LL {tag}", (b + others) * S3 / 2, per * S3 / 2, per / 4))
            f = ik_far("WS1", g, closed)
            per = f / (2 if closed else 1)
            out.append((f"far 3ph {tag}", f, per, per / 4))
            out.append((f"far LL {tag}", f * S3 / 2, per * S3 / 2, per / 4))
    return out


def windows() -> None:
    for tag, pu in (("rated", 1.0), ("0.95", .95), ("0.90", .90)):
        say(f"feeder load {tag}", a=amp(22, pu), need=1.2 * amp(22, pu))
    say("feeder load by plant share", a=368.326, need=1.2 * 368.326 / .95)
    for name, load, fmin, pick in (
            ("feeder", amp(22, .95), min(ik_far(f, 900) for f in WS) * S3 / 2, 500),
            ("incomer", amp(63, .95), ik_bus(900) * S3 / 2, 1600),
            ("hv", amp(63, .95) / 4, ik_bus(900) / 4, 400)):
        lo, hi, ok = pr.pickup_window(load, fmin)
        say(f"window {name}", load=load, fmin=fmin, lo=lo, hi=hi, pick=pick, inside=lo <= pick <= hi)
    say("incomer load", rated=amp(63), over=1.1 * amp(63), low=amp(63, .95), over_low=1.1 * amp(63, .95),
        ratio=1600 / amp(63, .95))
    say("reset", at95=0.95 * 500, at480=.95 * 480)


def multipliers() -> None:
    cs = cases()
    need_i = max((t("feeder", f) + .3) / pr.trip_time(i, 1600, 1) for _, f, i, _ in cs if i > 1600 * 1.05)
    need_h = max((t("incomer", i) + .3) / pr.trip_time(h, 400, 1) for _, _, i, h in cs if h > 420 and i > 1600 * 1.05)
    fc = min(ik_far(f, 900, True) for f in WS) * S3 / 2 / 2
    say("backup far closed", ll=fc, top=fc / 1.5, hv=fc * 2 / S3 / 4, hv_top=fc * 2 / S3 / 6)
    say("tms need", incomer=need_i, hv=need_h, hv_3ph=max(
        (t("incomer", i) + .3) / pr.trip_time(h, 400, 1) for n, _, i, h in cs if "3ph" in n and i > 1680))
    for n, f, i, h in cs:
        tf, ti, th = t("feeder", f), t("incomer", i), t("hv", h)
        say(f"grade {n}", f_ka=f / 1e3, tf=tf, i_ka=i / 1e3, ti=ti, h=h, th=th, m1=ti - tf, m2=th - ti)
    ok = min(t("incomer", i) - t("feeder", f) for _, f, i, _ in cs)
    ok2 = min(t("hv", h) - t("incomer", i) for _, _, i, h in cs)
    say("least margins", feeder_incomer=ok, incomer_hv=ok2)
    for name, f, tm in (("old 480", 480, .1), ("new 500", 500, .1)):
        i = cs[0][1]
        say(f"feeder {name}", t=pr.trip_time(ik_bus(1500) + i_conv(7), f, tm))
    rows = []
    for i in np.geomspace(520, 16000, 70):
        def cell(x):
            return x if x < 12 else float("nan")
        rows.append((i / 1e3, cell(t("feeder", i)), cell(t("incomer", i)), cell(t("hv", i / 4)),
                     (94 * 240 / i) ** 2 if (94 * 240 / i) ** 2 < 12 else float("nan")))
    table("ch26-r-grading.csv", "ka,feeder,incomer,hv,cable", rows)
    say("hv 3 kA to ratio", ex_t=pr.trip_time(3000, 500, .1), m=6)
    for m in (2, 5, 10, 20):
        say(f"curve at {m}", si=pr.trip_time(m, 1, .1), vi=pr.trip_time(m, 1, .1, "very inverse"),
            ei=pr.trip_time(m, 1, .1, "extremely inverse"))


def worst_margins() -> None:
    """Least margins under other assumptions: no converters, voltage factor 1.1."""
    for c in (1.0, 1.1):
        for conv in (True, False):
            m1, m2 = [], []
            for g in GRID:
                for closed in (False, True):
                    n = 2 if closed else 1
                    b = c * ik_bus(g, closed)
                    oth = i_conv(18 if closed else 7) if conv else 0
                    f = c * ik_far("WS1", g, closed)
                    for feed, per, hv in ((b + oth, b / n, b / n / 4), ((b + oth) * S3 / 2, b / n * S3 / 2, b / n / 4),
                                          (f, f / n, f / n / 4), (f * S3 / 2, f / n * S3 / 2, f / n / 4)):
                        m1.append((t("incomer", per) - t("feeder", feed), g, closed))
                        m2.append((t("hv", hv) - t("incomer", per), g, closed))
            say(f"margins c={c} converters={conv}", feeder_incomer=min(m1)[0], at=f"{min(m1)[1]} {min(m1)[2]}",
                incomer_hv=min(m2)[0])
    b = ik_bus(1500)
    say("quiet night", feeder=t("feeder", b), incomer=t("incomer", b), margin=t("incomer", b) - t("feeder", b))
    i = ik_bus(1500) * S3 / 2
    say("hv step 3", inc=i, ti=t("incomer", i), hv=ik_bus(1500) / 4, one=pr.trip_time(ik_bus(1500) / 4, 400, 1),
        tms=(t("incomer", i) + .3) / pr.trip_time(ik_bus(1500) / 4, 400, 1))


def screens() -> None:
    """Earth fault on two phases of one feeder: current through a copper screen."""
    batt = K_CONV * amp(5.0)
    for c in (1.0, 1.1):
        for tag, closed, half, units, n_b, seen_u in (("open", False, False, 11, 2, 7), ("one transformer", False, True, 22, 4, 18),
                                                      ("both", True, True, 22, 4, 18)):
            grid = c * ik_bus(1500, closed)
            i = (grid + i_conv(units) + n_b * batt) * S3 / 2
            tf = t("feeder", (grid + i_conv(seen_u)) * S3 / 2)
            inc = grid * S3 / 2 / (2 if closed else 1)
            ti = t("incomer", inc)
            say(f"screen {tag} c={c}", ka=i / 1e3, h35=(143 * 35 / i) ** 2, h50=(143 * 50 / i) ** 2, main=tf + .06,
                bf=tf + .15 + .06, inc_ka=inc / 1e3, inc_relay=ti, incomer=ti + .06,
                mm_main=i * math.sqrt(tf + .06) / 143, mm_bf=i * math.sqrt(tf + .21) / 143,
                mm_inc=i * math.sqrt(ti + .06) / 143)
    i = (ik_bus(1500, True) + i_conv(22)) * S3 / 2
    say("screen both no battery", ka=i / 1e3, h35=(143 * 35 / i) ** 2)
    say("one feeder, sum of the phases", one=E33 / 2 / 47.6, two=E33 / 47.6, sensor=(ik_bus(1500) * S3 / 2 / 100))


def earth() -> None:
    a, sb = 40.0, 80.0
    say("earth grading", sens=400 / a, rf=E33 / a - 47.6, margin=1.5 - .5 - .09, joule=400 ** 2 * 47.6 * 1.5 / 1e6,
        full=400 ** 2 * 47.6 * 10 / 1e6)
    say("standby coupler closed", fault=800, each=400, seen_feeder=800)
    say("cbct", res600=40 / 600, res100=.4, sb=sb)
    for k in (1.1, 1.3, 1.5):
        i = 4 * k * amp(S_UNIT)
        say(f"sympathetic {k}", a=i, t=pr.trip_time(i, 500, .1))
    # screens: 35 mm2 copper
    for name, i, tt in (("400 A", 400, 1.75), ("800 A", 800, 1.75),
                        ("double open", ik_bus(1500) * S3 / 2, 0), ("double closed", ik_bus(1500, True) * S3 / 2, 0)):
        say(f"screen {name}", ka=i / 1e3, holds=(143 * 35 / i) ** 2)
    for g, closed in ((900, False), (1000, False), (1500, False), (900, True), (1000, True), (1500, True)):
        i = ik_bus(g, closed) * S3 / 2
        seen = i + i_conv(18 if closed else 7) * S3 / 2
        tf = t("feeder", seen)
        say(f"double {g} {closed}", ka=i / 1e3, all=seen / 1e3, t=tf, clear=tf + .06, holds=(143 * 35 / seen) ** 2,
            need=seen * math.sqrt(tf + .06) / 143)


def cable_limits() -> None:
    for mm, i, tag in ((630, ik_bus(1500, True) + i_conv(18), "head closed"), (400, ik_bus(1500, True), "400 closed"),
                       (240, ik_far("WS1", 1500, True, 2), "240 closed")):
        tf = t("feeder", i)
        # backup: the incomers, each with half of the grid share
        ti = t("incomer", i / 2 if mm != 630 else ik_bus(1500, True) / 2)
        say(f"withstand {tag}", ka=i / 1e3, holds=(94 * mm / i) ** 2, tf=tf + .06, tb=ti + .06,
            need_f=i * math.sqrt(tf + .06) / 94, need_b=i * math.sqrt(ti + .06) / 94)
    tau = 45.0                 # min, teaching
    iz = 351.0
    for i in (386, 420, 500, 600):
        m = (i / iz) ** 2
        pre = (292 / iz) ** 2
        say(f"replica {i}", cold=tau * math.log(m / (m - 1)), warm=tau * math.log((m - pre) / (m - 1)))
    say("replica pre", pct=100 * (292 / iz) ** 2)


def unit_stage() -> None:
    zc_near = z_cable("WS1", 1) / ZB33
    zc_far = z_cable("WS1") / ZB33
    res = {}
    for tag, g, closed, zc, others in (
            ("weak far", 900, False, zc_far, 0), ("first far", 1000, False, zc_far, 0),
            ("strong near", 1500, False, zc_near, 7), ("strong near closed", 1500, True, zc_near, 18)):
        xb = x_bus(g, closed)
        ztot = 1j * xb + zc + 1j * XU
        ig = IB33 / abs(ztot)
        share = xb / abs(ztot)
        ic = others * K_CONV * amp(S_UNIT) * share
        tot = ig + ic
        res[tag] = tot
        say(f"lv fault {tag}", grid=ig, conv=ic, share=100 * share, total=tot, feeder=t("feeder", tot),
            slg=tot / S3, lv_ka=tot * 33 / .69 / 1e3)
    i = res["strong near"]
    tf = t("feeder", i)
    say("unit window 0.30", lo=.05 + .3, hi=tf - .3)
    say("unit window 0.25", lo=.05 + .25, hi=tf - .25)
    say("unit window closed", lo=.30, hi=t("feeder", res["strong near closed"]) - .25,
        margin=t("feeder", res["strong near closed"]) - .35)
    # every feeder: fault on 690 V behind the first unit, 1,500 MVA
    for f in (*WS, *PV):
        for closed in (False, True):
            m = {}
            for c in (1.0, 1.1):
                for conv in (True, False):
                    xb = x_bus(1500, closed)
                    ztot = 1j * xb + z_cable(f, 1) / ZB33 + 1j * XU
                    n = (22 if closed else 11) - units_of(f)
                    i = c * IB33 / abs(ztot) + (i_conv(n) * xb / abs(ztot) if conv else 0)
                    m[c, conv] = i
            i, i11 = m[1.0, True], m[1.1, True]
            say(f"unit and {f} {'closed' if closed else 'open'}", ka=i / 1e3, t500=t("feeder", i), margin=t("feeder", i) - .35,
                margin_11=t("feeder", i11) - .35, no_conv=t("feeder", m[1.0, False]) - .35,
                t400=pr.trip_time(i, 400, .1), margin400=pr.trip_time(i, 400, .1) - .35)
    rated = amp(S_UNIT)
    inr = 12 * rated
    fmin = min(ik_far(f, 900) for f in WS) * S3 / 2
    # its own string's three neighbours stand behind the unit relay too
    ztot = 1j * x_bus(1500, True) + z_cable("WS1", 1) / ZB33 + 1j * XU
    own = res["strong near closed"] + i_conv(3) * (x_bus(1500, True) + abs(z_cable("WS1", 1)) / ZB33) / abs(ztot)
    say("unit relay sees", ka=own / 1e3, ratio=2200 / own, top=fmin / 1.5)
    lo = .27648 * inr                   # 50 Hz share of a 120 degree pulse, inrush()
    say("unit inrush", peak=inr, fundamental=lo, at_035=lo * math.exp(-.35), below_125=math.log(lo / 125),
        at_035_slow=lo * math.exp(-.35 / 2), below_slow=2 * math.log(lo / 125), inst=2200 / lo,
        low_load=1.2 * rated / .95, load=rated / .95)
    say("unit relay", rated=rated, pick=1.3 * rated, inrush=inr, inst=1.3 * max(inr, own),
        fmin=fmin, top=fmin / 1.5)
    # four steps
    g15 = ik_bus(1500) + i_conv(7)
    for n, i, lv, un, inc in (
            ("LV fault", res["strong near"], .05, .35, 0),
            ("HV fault at the unit, weak", fmin, 0, .03, fmin),
            ("HV fault at the unit, strong", ik_far("WS1", 1500, False, 1) + i_conv(7), 0, .03, ik_far("WS1", 1500, False, 1)),
            ("cable far end, weak", fmin, 0, 0, fmin),
            ("bus side of feeder, strong", g15, 0, 0, ik_bus(1500))):
        say(f"four {n}", ka=i / 1e3, lv=lv, unit=un, feeder=t("feeder", i), incomer=t("incomer", inc) if inc else 0,
            m_uf=t("feeder", i) - un if un else 0, m_fi=(t("incomer", inc) - t("feeder", i)) if inc else 0)
    for s in (1.0, 2.5, 5.5):
        r = amp(s)
        say(f"fuse unit {s}", rated=r, inrush=12 * r, fuse=12 * r / 8)


def fast_bus() -> None:
    i = ik_bus(1500)
    say("bus fault", ka=i / 1e3, slow=t("incomer", i), slow_all=t("incomer", i) + .06, fast=.16,
        ratio=.16 / (t("incomer", i) + .06))
    n = 2000
    v = 25000 / n * (5 + 2 * 2)
    say("high impedance", v=v, set=1.2 * v, knee=2.4 * v)


def inrush() -> None:
    """Magnetising pulses: peak 12 x the rated current; what a relay reads of them."""
    th = np.radians(np.linspace(-180, 180, 72001))
    y = np.where(np.cos(th) > .5, (np.cos(th) - .5) / .5, 0)      # 120 degrees wide
    fund = np.trapezoid(y * np.cos(th), th) / math.pi / math.sqrt(2)
    rms = math.sqrt(np.trapezoid(y * y, th) / 2 / math.pi)
    peak = 4 * 12 * amp(S_UNIT) * .6
    say("inrush share", fundamental=fund, rms=rms, peak=peak, relay=fund * peak, rms_a=rms * peak)
    for name, pick, tms, i0 in (("feeder", 500, .1, fund * peak), ("feeder rms", 500, .1, rms * peak),
                                ("feeder all in phase", 500, .1, fund * peak / .6), ("hv", 400, .2, fund * 1690)):
        for tau in (.2, .5, 1.0, 2.0):
            dt, x, tt, trip = 1e-4, 0.0, 0.0, 0.0
            while tt < 5 * tau + 2:
                i = i0 * math.exp(-tt / tau)
                if i > pick:
                    x += dt / pr.trip_time(i, pick, tms)
                if x >= 1:
                    trip = tt
                    break
                tt += dt
            say(f"inrush {name} {tau}", i0=i0, way=100 * x, trip=trip)
        say(f"steady {name}", t=pr.trip_time(i0, pick, tms))


# --- zones and line ------------------------------------------------------
def differential() -> None:
    tf = ik_bus(1500) / amp(63)
    say("through fault", pu=tf)
    for m in (1, 2, 4, tf):
        hvs, lvs = m, m * .9 * .97     # tap changer at its end, 3 % CT error
        say(f"spill {m:.2f}", spill=hvs - lvs, bias=.2 + .3 * (hvs + lvs) / 2)
    say("flat trips from", pu=.2 / (1 - .9 * .97))
    for x in (.1, .2, .4, .5, .75, .8, 1.0):
        say(f"ref {x}", fault=400 * x, line=400 * x * x / S3 / amp(63) * 100, ref=100 * x * 400 / amp(63))
    say("ref reach", ref=.05 * amp(63) / 400, diff=math.sqrt(.2 * amp(63) * S3 / 400))
    for width in (90, 120, 180, 240):
        th = np.radians(np.linspace(0, 360, 72001))
        c0 = math.cos(math.radians(width / 2))
        y = np.where(np.cos(th) > c0, np.cos(th) - c0, 0)
        h1, h2 = (np.trapezoid(y * np.cos(k * th), th) for k in (1, 2))
        say(f"second harmonic {width}", pct=100 * abs(h2 / h1))
    th = np.linspace(0, 360, 361)
    c0 = math.cos(math.radians(60))
    table("ch26-r-inrush.csv", "deg,inrush,fault", [(float(d), max(math.cos(math.radians(d - 90)) - c0, 0) / (1 - c0),
                                                    math.sin(math.radians(d))) for d in np.linspace(0, 720, 361)])
    tau = 14 / W
    for k in (0, 1):
        x = np.linspace(k * .02, (k + 1) * .02, 20001)
        y = np.sin(W * x - math.pi / 2) + np.exp(-x / tau)
        h = [abs(np.trapezoid(y * np.exp(-1j * m * W * x), x)) for m in (1, 2)]
        say(f"second harmonic of an offset fault, cycle {k + 1}", pct=100 * h[1] / h[0])
    # polarity on load: 20 MW
    i = 20 / 63
    say("polarity", right=0, wrong=2 * i, bias=.2 + .3 * i, trips_from=.2 / (2 - .3), mva=63 * .2 / 1.7)


def line() -> None:
    z = complex(R_LINE, X_LINE)
    say("line z", z=abs(z), z1=.8 * abs(z), z2=abs(z) + .5 * 20 * abs(z) / 7.06, z3=abs(z) + 1.2 * 20 * abs(z) / 7.06)
    say("arc shift", arc_r=2.0, x=.8 * X_LINE)
    each = ik_bus(1500, True) / 2
    for tag, back in (("directional", each + i_conv(22)), ("directional with battery", each + i_conv(22) + 1.1 * 4 * amp(5.0))):
        say(tag, t1=back, t2=each, tt1=t("incomer", back), tt2=t("incomer", each),
            margin=t("incomer", each) - t("incomer", back))
    c = i_conv(22) / 4
    say("line fault currents", from_grid=1500e6 / (S3 * 132e3) / 1e3, from_plant=c, rated=121e6 / (S3 * 132e3),
        full=437.4, ratio=c / 437.4)
    for ms in (.5, 1, 2, 4):
        deg = 360 * 50 * ms / 1e3 / 2
        say(f"asymmetry {ms}", deg=deg, a=2 * 437.4 * math.sin(math.radians(deg) / 2))
    say("asymmetry limit", ms=2 * math.degrees(2 * math.asin(200 / 2 / 437.4)) / 360 / 50 * 1e3)
    say("charging line", a=1.5, cable=33.8063, cable20=33.8063 * 20 / 7.06)
    say("transfer trip", ms=20 + 15 + 10 + 60, one=1e-3 * 8760, two=1e-6 * 8760 * 3600)


def breaker_failure() -> None:
    say("bf", normal=30 + 60, backup=30 + 150 + 60)
    for o in (31, 42, 60):
        say(f"bf open {o}", need=o + 20 + 60)
    say("bf arc at 60", need=60 + 20 + 60)


def bands() -> None:
    def env(x):
        return 0.0 if x < .15 else min(.85, .85 * (x - .15) / 1.35)
    for v, d in ((.8, .2), (.8, 2.0), (.3, .1), (.2, .3), (.3, 1.0)):
        say(f"uv {v} {d}", env=env(d), ok=v <= env(d))
    table("ch26-r-frt.csv", "s,pu", [(x, env(x)) for x in (0, .15, .1501, 1.5, 3)])
    for h, dp in ((2.0, .10), (2.0, .02), (2.0, .01), (4.0, .30)):
        say(f"rocof {h} {dp}", hz=dp * 50 / (2 * h))
    for df, tt in ((.1, .5), (.5, .5), (1.0, .5), (.5, 1.0)):
        say(f"reclose {df} {tt}", deg=360 * df * tt)
    say("advance angle", deg=360 * .1 * .08)


def locator() -> None:
    for km in (1.0, 2.5, 3.5, 4.28):
        x, left = 0.0, km
        for k, mm in sections("WS1"):
            d = min(k, left)
            x += d * s24.MV_CABLES[mm]["x"]
            left -= d
        say(f"locator {km}", x=x, one_x=x / .101, err=1000 * (x / .101 - km))
    zf = E33 / 5000
    say("locator infeed", ratio=1 + i_conv(1) / 5000, zf=zf, pct=100 * i_conv(3) / 5000)


# --- low voltage and DC --------------------------------------------------
def lowvoltage() -> None:
    zt = (.06 + .4 / 365.8) * .4 ** 2 / .4      # strongest network behind it, as ch 23
    rb, xb = zt * .25, zt * math.sqrt(1 - .25 ** 2)
    ib = 400 / S3 / zt
    say("board", z=zt * 1e3, ka=ib / 1e3)
    r4 = .0181 / 4 * (1 + .00393 * 50)
    for m in (0, 10, 30, 50, 60, 70):
        z = complex(rb + 2 * r4 * m, xb)
        say(f"lv run {m}", a=230 / abs(z), trips=230 / abs(z) > 320)
    def longest(zs, i=320, mm=4):
        r = .0181 / mm * (1 + .00393 * 50)
        need = 230 / i
        if need <= abs(zs):
            return 0
        return (math.sqrt(need ** 2 - zs.imag ** 2) - zs.real) / (2 * r)
    say("zs limit", ohm=230 / 320)
    for name, zs in (("transformer", complex(rb, xb)), ("diesel first", 230.94 / 1503.5 * 1j), ("diesel transient", 230.94 / 902.1 * 1j),
                     ("diesel boosted", 230.94 / 541.3 * 1j), ("diesel steady", 230.94 / 90.2 * 1j)):
        say(f"longest {name}", a=230.94 / abs(zs), c32=longest(zs), b32=longest(zs, 160), c10=longest(zs, 100, 2.5),
            c32_6=longest(zs, 320, 6))
    r = .0181 / 4 * (1 + .00393 * 50)
    xs = 230 / 540
    rl = math.sqrt((230 / 320) ** 2 - xs ** 2)
    say("diesel loop by hand", per_m=2 * r, xs=xs, limit=230 / 320, rl=rl, m=rl / (2 * r),
        resistive_c32=(230 / 320 - xs) / (2 * r), resistive_c10=(2.3 - xs) / (2 * .0181 / 2.5 * (1 + .00393 * 50)),
        resistive_c32_6=(230 / 320 - xs) / (2 * r) * 1.5, resistive_b32=(230 / 160 - xs) / (2 * r))
    say("main breaker", inst=4000, sel=ib > 4000)
    say("diesel main", rated=180.4, boost=541.3, instant10=1804)
    say("string fuse", low=1.5 * 13.98, back=19 * 13.98, two=13.98, three=2 * 13.98, share=13.98 / 13.11)
    say("box fault", feeder=20 * 20 * 13.98, own=20 * 13.98)
    for mo in (40, 20, 2):
        say(f"insulation {mo}", k=mo * 1e3 / 420, ma=1300 / (mo * 1e6 / 420) * 1e3)


# --- earth and lightning -------------------------------------------------
def grounding() -> None:
    for a, r in ((1, 31.8), (2, 14.3), (4, 5.1), (8, 2.4), (16, 1.55), (32, .82)):
        say(f"wenner {a}", rho=2 * math.pi * a * r)
    rho, area, ln = 150, 7000, 2400
    rg = pr.grid_resistance(rho, area, ln)
    say("grid", r=math.sqrt(area / math.pi), rg=rg, part1=rho / 4 / math.sqrt(area / math.pi), part2=rho / ln,
        double=pr.grid_resistance(rho, area, 2 * ln), area4=pr.grid_resistance(rho, 4 * area, ln))
    e = 132e3 / S3
    zt = .9 * .12 * 132 ** 2 / 63
    say("earth circuit", z1_grid=132 ** 2 / 1500, z1=132 ** 2 / 1500 + X_LINE, z0_grid=1.4 * 132 ** 2 / 1500,
        z0_line=X0_LINE, z0=1.4 * 132 ** 2 / 1500 + X0_LINE, zt=zt)
    worst, total = 0, 0
    for g in GRID:
        for tag, x0l in (("", X0_LINE), (" bound", 0)):
            z1, z0 = 132 ** 2 / g + X_LINE, 1.4 * 132 ** 2 / g + x0l
            for n in (0, 1, 2):
                zz = z0 if n == 0 else 1 / (1 / z0 + n / zt)
                i_f = 3 * e / (2 * z1 + zz)
                far = i_f * zz / z0
                say(f"earth fault {g} n{n}{tag}", total=i_f, far=far, local=i_f - far, soil=.4 * far, gpr=.4 * far * rg, zz=zz)
                if not tag:
                    worst, total = max(worst, .4 * far * rg), max(total, i_f)
    # fault to earth on the line: what our star points give, one transformer
    for part in (0, .5, 1):
        z1 = 132 ** 2 / 1500 + (1 - part) * X_LINE
        a0, b0 = 1.4 * 132 ** 2 / 1500 + (1 - part) * X0_LINE, zt + part * X0_LINE
        zz = a0 * b0 / (a0 + b0)
        say(f"line earth fault {part}", from_plant=3 * e / (2 * z1 + zz) * zz / b0)
    say("conductor", total=total, mm_1500=total / 143, mm_315=31500 / 143, mm_315_3=31500 * math.sqrt(3) / 143)
    rod = rho / (2 * math.pi * 3) * (math.log(4 * 3 / .016) - 1)
    say("rod", r=rod, ten=rod / 10)
    all_ = 1 / (1 / rg + 12 / 5)
    say("joined", rg=rg, turbines=5 / 12, all=all_)
    rh = 150 / (2 * math.pi * .5)
    say("hemisphere", r=rh, half_at=1.0, step=100 * (1 - .5 / 1.5), step10=100 * (.5 / 10 - .5 / 11), one_kA=rh)
    for name, rs in (("soil", 150), ("wet gravel", 1000), ("rock", 3000)):
        f = pr.foot_resistance(rs)
        say(f"body {name}", foot=f, touch=1e3 * pr.body_current(500, 1000, f), step=1e3 * pr.body_current(500, 1000, f, "step"))
    for name, rs in (("soil", 150), ("wet gravel", 1000), ("rock", 3000)):
        lim = .116 / math.sqrt(.5) * (1000 + 1.5 * rs)          # 50 kg, 0.5 s
        say(f"tolerable touch {name}", ma=1e3 * .116 / math.sqrt(.5), v=lim, pct=100 * lim / worst,
            pct_one=100 * lim / 1010, pct_bound=100 * lim / 1735)
    for p in (.2, .4, .5, .618, .7, .8, .9):
        d, a = 100.0, 1.0
        v = 100 / (2 * math.pi) * (1 / a - 1 / (p * d) - 1 / d + 1 / (d - p * d))
        say(f"fall {p}", ohm=v, true=100 / 2 / math.pi, pct=100 * (v / (100 / 2 / math.pi) - 1))
    table("ch26-r-fall.csv", "pct,ohm", [(100 * p, 100 / (2 * math.pi) * (1 - 1 / (p * 100) - .01 + 1 / (100 - p * 100)))
                                      for p in np.linspace(.04, .96, 93)])
    table("ch26-r-hemi.csv", "m,pct", [(x, 100 * .5 / x) for x in np.geomspace(.5, 20, 60)])
    say("golden", x=(math.sqrt(5) - 1) / 2)


def lightning() -> None:
    a = pr.collection_area(175)
    n = pr.strikes_per_year(2, a)
    say("turbine strikes", km2=a / 1e6, n=n, all=12 * n, life=300 * n, b1=3 * n, b2=6 * n, b5=15 * n, radius=3 * 175)
    b = pr.collection_area(8, 20, 12)
    say("building", m2=b, n=2 * b / 1e6, years=1 / (2 * b / 1e6))
    m = pr.collection_area(30)
    say("mast 30 m", n=2 * m / 1e6)
    for r in (20, 30, 45, 60):
        g = pr.rolling_sphere_r(20, r)
        say(f"sphere {r}", ground=g, at8=g - pr.rolling_sphere_r(8, r))
    for s in (16, 25, 35, 50, 70):
        rho0, al, gc = 1.72e-8, .00393, 3.45e6
        lin = 1e7 * rho0 / (s * 1e-6) ** 2 / gc
        say(f"down {s}", linear=lin, real=(math.exp(al * lin) - 1) / al)
    for p in (1, .2, .05, .01):
        say(f"risk {p}", r=2 * b / 1e6 * p * 1e-3)
    for n_s in (1, 2, 3, 4):
        say(f"share {n_s}", ka=50 / n_s, wire=50 / n_s / 4)
    for ll in (.3, .5, 1.0, 2.0):
        say(f"lead {ll}", induced=1.5 + ll, direct=1.5 + 10 * ll)
    for s in (5, 15, 30, 32, 40):
        u = pr.at_equipment(330, s, 1000)
        say(f"arrester {s}", kv=u, margin=650 / u)
    say("arrester limit", m=(650 / 1.2 - 330) * 300 / 2000)
    say("tov", phase=36 / S3, res=2.8 * 36 / S3, full=2.8 * 36, m1=170 / (2.8 * 36 / S3), m2=170 / 100.8)
    for name, area in (("edges", 118.6), ("half", 29.6), ("tray", 3.0)):
        say(f"loop {name}", kv=pr.loop_voltage(area, 100, 2e10) / 1e3)


# --- people and evidence -------------------------------------------------
def evidence() -> None:
    for tt in (1.0, .61, .5, .2, .16, .08):
        say(f"arc {tt}", cal=8 * tt, m=.455 * math.sqrt(8 * tt / 1.2))
    i = t("incomer", ik_bus(1500)) + .06
    say("arc bus", slow=i, cal=8 * i, m=.455 * math.sqrt(8 * i / 1.2), m_fast=.455 * math.sqrt(8 * .16 / 1.2))
    for m in (2, 5, 10, 20):
        e = pr.trip_time(m, 1, .1)
        w = max(.05 * e, .03) + .01 * e
        say(f"injection {m}", expect=e, lo=e - w, hi=e + w)
    for r in (.5e-3, 1e-3, 2e-3):
        say(f"wires {r}", n=1800 * r, none=100 * math.exp(-1800 * r))
    zf = complex(0, x_bus(1000) * ZB33) + z_cable("WS1", 3)
    i3 = E33 / abs(zf)
    i3w = E33 / abs(complex(0, x_bus(900) * ZB33) + z_cable("WS1", 3))
    ll = i3w * S3 / 2
    say("trace", z=abs(z_cable("WS1", 3)), r=z_cable("WS1", 3).real, x=z_cable("WS1", 3).imag, three=i3, three_weak=i3w,
        ll=ll, tf=t("feeder", ll), ti=t("incomer", ll), th=t("hv", ll * 2 / S3 / 4),
        earth=pr.fault_currents(E33, zf, zf, 2j + 3 * z_cable("WS1", 3), 47.6)["SLG"], km=1.88 + 1.2 + .6)
    say("events", op51n=.503, trip=.505, bf=.655, open=.716, dur=.716, since=.655 - .503 - .001)


def main() -> None:
    OUT.clear()
    for f in (levels, converters, sequence, neutral, cts, reliability, trip_circuit, windows, multipliers, worst_margins, earth, screens,
              cable_limits, unit_stage, fast_bus, inrush, differential, line, breaker_failure, bands, locator,
              lowvoltage, grounding, lightning, evidence):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
