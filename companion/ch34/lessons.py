"""Chapter 34 (rewrite of 2026-12): the numbers of the lessons and the data
of the new figures.

    python -m companion.ch34.lessons

Writes expected/lessons.txt and diagrams/data/ch34-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were. All inputs are
teaching values (A-385 to A-392) or results of chapters 20, 23, 27 and 28.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import optimize, stats

from companion.ch34.common import csv, emit
from plantp import auxpower as ax
from plantp import instrumentation as ic

OUT: list[str] = []
KP, KI, TAU = 1.5, 0.8, 2.0        # loop of chapter 20
OTHER = 0.265                      # s: its delay budget (0.315) without the PPC half cycle
U, LO, HI = 132.0, 0.0, 150.0      # kV at the connection point, transducer range


def say(name: str, **kw) -> None:
    line = f"{name}:"
    for k, v in kw.items():
        item = f" {k}={v:.5g}" if isinstance(v, float) else f" {k}={v}"
        if len(line) + len(item) > 76:
            OUT.append(line)
            line = "   "
        line += item
    OUT.append(line)


# ------------------------------------------------------------ A: the chain
def chain() -> None:
    OUT.append("[chain]")
    say("scaling", ma132=ic.eng_to_ma(U, LO, HI), dead=ic.ma_to_eng(0, LO, HI),
        ma_12pu=ic.eng_to_ma(1.2 * U, LO, HI), kv_205=ic.ma_to_eng(20.5, LO, HI),
        kv_36=ic.ma_to_eng(3.6, LO, HI))
    r = (24 - 12) / 0.022 - 250
    say("loop", r_total=12 / 0.022, r_cable=r,
        **{f"m_{str(a).replace('.', 'p')}": ic.loop_max_length(24, 12, 250, a)
           for a in (0.5, 0.75, 1.5)},
        r_600=0.0175 * 2 * 600 / 0.75, v_600=24 - 0.022 * (250 + 28))
    step = ic.adc_step(21.0, 16)
    say("resolution", ua=step * 1000, volts=step / 16 * 150 * 1000,
        pct=step / 16 * 150 / U * 100, bits12_kv=ic.adc_step(21, 12) / 16 * 150)
    parts = lambda vt: (vt, 0.2 * 150 / U, 0.1 * 21 / 16 * 150 / U)
    for vt in (0.5, 0.2):
        u = [p / math.sqrt(3) for p in parts(vt)]
        k2 = 2 * ic.combine(*u)
        say(f"uncertainty vt {vt}", vt=u[0], tx=u[1], ai=u[2], c=k2 / 2, k2=k2,
            kv=k2 / 100 * U, mvar=k2 / 4 * 33)
    say("span 0..150 C, 0.5 %", k=0.75, at30=0.75 / 30 * 100, at110=0.75 / 110 * 100)
    csv("ch34-r-span.csv", "x,span,read", [(x, round(75 / x, 3), 0.5) for x in range(8, 151, 2)])


def transformers() -> None:
    OUT.append("[instrument transformers]")
    for name, mva in (("night", math.hypot(0.3, 2.0)), ("5 MW", 5.0), ("20 MW", 20.0),
                      ("60 MW", 60.0), ("100 MW", 100.0)):
        i = mva * 1e3 / (math.sqrt(3) * U)
        say(f"ct {name}", a=i, pct=i / 6, sec_ma=i / 0.6)
    r = 0.0175 * 300 / 2.5
    say("burden", r=r, va1=r + 1, va5=25 * r + 1)
    d = math.radians(20 / 60)
    for pf in (0.8, 0.9, 0.95, 0.99, 0.999):
        phi = math.acos(pf)
        say(f"phase error 20 min, pf {pf}", rad=d, tan=math.tan(phi),
            p=100 * d * math.tan(phi), q=100 * d / math.tan(phi),
            mvar=d * 100.0)
    csv("ch34-r-phase.csv", "pf,q", [(round(p, 3), round(100 * d / math.tan(math.acos(p)), 3))
                                     for p in np.arange(0.8, 0.9985, 0.003)])


def rtd() -> None:
    OUT.append("[thermometer]")
    r95, lead = ic.pt100_r(95.0), 0.0175 * 50 / 0.75
    say("pt100", r0=100.0, r95=r95, r110=ic.pt100_r(110.0), lead=lead,
        two=2 * lead, slope=ic.pt100_r(96) - r95,
        reads=ic.pt100_t(r95 + 2 * lead), err=ic.pt100_t(r95 + 2 * lead) - 95,
        three=ic.pt100_t(r95 + 0.02 * lead) - 95)
    say("self heating", mw1=1e-6 * r95 * 1e3, k1=0.5 * 1e-3 * r95, k5=0.5 * 25e-3 * r95,
        oil5=0.05 * 25e-3 * r95)
    say("pocket", lag_k=120 / 60, t95=3 * 120)


def noise() -> None:
    OUT.append("[noise, filter, time]")
    for db in (60, 90, 120):
        e = 50 / 10 ** (db / 20)
        say(f"common mode {db} dB", mv=e * 1e3, pct=e / 4 * 100)
    t = np.arange(0, 0.4, 1e-5)
    v = np.sqrt(2) * np.sin(2 * np.pi * 50 * t)
    for w in (0.0125, 0.02, 0.025, 0.03, 0.2):
        n = round(w / 1e-5)
        rms = [math.sqrt(np.mean(v[k:k + n] ** 2)) for k in range(0, 2000, 10)]
        say(f"rms window {w * 1e3:g} ms", lo=min(rms), hi=max(rms))
    v49 = np.sqrt(2) * np.sin(2 * np.pi * 49 * t)
    rms = [math.sqrt(np.mean(v49[k:k + 2000] ** 2)) for k in range(0, 2041, 10)]
    say("rms 20 ms at 49 Hz", lo=min(rms), hi=max(rms))
    rng = np.random.default_rng(3401)
    x = 132 + rng.normal(0, 0.4, 200_000)                # kV, one value each 20 ms
    rows = []
    t2 = np.arange(-0.5, 6.0, 0.02)
    n2 = np.random.default_rng(3402).normal(0, 0.4, t2.size)
    step = 132 - 2.64 * (t2 >= 0) + n2
    for tf in (0.1, 0.5, 2.0):
        y = ic.first_order_filter(x, 0.02, tf)
        a = 0.02 / (tf + 0.02)
        say(f"filter {tf} s", sd=float(np.std(y[2000:])), theory=0.4 * math.sqrt(a / (2 - a)),
            budget_ms=315 - 100 + tf * 1000, over=overshoot_filter(tf))
        rows.append(ic.first_order_filter(step, 0.02, tf))
    csv("ch34-r-filter.csv", "t,raw,f1,f5,f20",
        [(round(a, 2), *(round(float(z), 3) for z in q))
         for a, *q in zip(t2, step, *rows)][::2])
    for w in (0.1, 0.2, 0.5):
        say(f"rocof window {w}", sd=5e-3 * math.sqrt(2) / w, delay=w / 2)


def overshoot_filter(tf: float, d: float = 0.215, dt: float = 0.005) -> float:
    """Overshoot (%) of the chapter 20 loop when its 100 ms filter is replaced
    by one of tf seconds; the other delays (215 ms) stay a dead time."""
    n, k0 = int(60 / dt), round(d / dt)
    y = f = integ = 0.0
    hist, out = [0.0] * (n + 1), []
    for k in range(n):
        e = 1 - f
        integ += KI * e * dt
        hist[k] = KP * e + integ
        u = hist[k - k0] if k >= k0 else 0.0
        y += dt * (u - y) / TAU
        f += dt * (y - f) / tf
        out.append(y)
    return max(0.0, (max(out) - 1) * 100)


def drift() -> None:
    for name, tol, rate, left in (("voltage transducer", .20, .05, .05),
                                  ("pyranometer", 2.0, .5, .3), ("anemometer", 1.0, .2, .2),
                                  ("pt100 transmitter", .5, .1, .1)):
        say(f"interval {name}", yr=(tol - left) / rate)
    rng = np.random.default_rng(343)
    d = rng.normal(0.06, 0.03, 40)
    mu, sd = float(d.mean()), float(d.std(ddof=1))
    share = {f"y{y}": 100 * float(stats.norm.cdf((0.4 / y - mu) / sd)) for y in (2, 3, 4, 5, 6)}
    say("as found, 40 records", mu=mu, sd=sd, mean_only=0.4 / mu, z3=(0.4 / 3 - mu) / sd, **share)
    say("offer of sheet IC-001", own_tol=(.10 - .04) / .04, plant_tol=(.20 - .04) / .04)
    say("clock", day_s=20e-6 * 86400, hour_ms=20e-6 * 3600e3, week_s=20e-6 * 86400 * 7,
        ms1_s=1e-3 / 20e-6)
    n = 400_000
    rng = np.random.default_rng(345)
    gap, ta, clk = rng.uniform(0, 10, n), rng.uniform(0, 1000, n), rng.normal(0, 0.5, n)
    for res in (1.0, 10.0):
        a, b = np.floor(ta / res), np.floor((ta + gap + clk) / res)
        say(f"two events 0..10 ms apart, {res:g} ms", same=100 * float((a == b).mean()),
            wrong=100 * float((b < a).mean()), right=100 * float((b > a).mean()))


def median() -> None:
    n, s = 3600, 0.2
    rng = np.random.default_rng(341)
    true = 60 + 2 * np.sin(np.linspace(0, 2 * np.pi, n))
    x = true + rng.normal(0, s, (3, n))
    x[2, 1800:] += np.minimum(np.arange(n - 1800) / 600, 1) * 5
    avg, med = x.mean(0), np.median(x, 0)
    say("median", avg=float((avg - true)[2400:].mean()), med=float((med - true)[2400:].mean()),
        limit=3 * math.sqrt(2) * s, false_h=2 * (1 - stats.norm.cdf(3)) * 3600)
    csv("ch34-r-median.csv", "m,c,avg,med",
        [(round(k / 60, 2), *(round(float(z[k:k + 30].mean() - true[k:k + 30].mean()), 3)
                              for z in (x[2], avg, med))) for k in range(1200, 3600, 30)])


# ------------------------------------------------------------ B: the controller
def loop_phase() -> tuple[float, float]:
    wc = optimize.brentq(lambda w: abs((KP + KI / (1j * w)) / (1 + 1j * w * TAU)) - 1, .01, 50)
    ph = -90 + math.degrees(math.atan(KP * wc / KI) - math.atan(TAU * wc))
    return wc, 180 + ph


# [start: cycle]
def cycle_step(cycle: float, late: bool, t_end: float = 40.0, dt: float = 0.005):
    """Step response with a controller that acts once a cycle. The rest of
    the path is a dead time of 265 ms; late=True releases each output one
    cycle after the measurement it was computed from."""
    m, k0 = round(cycle / dt), round((OTHER + (cycle if late else 0.0)) / dt)
    n = int(t_end / dt)
    y = u = integ = 0.0
    hist, out = [0.0] * n, []
    for k in range(n):
        if k % m == 0:
            e = 1 - y
            integ += KI * cycle * e
            u = KP * e + integ
        hist[k] = u
        y += dt * ((hist[k - k0] if k >= k0 else 0.0) - y) / TAU
        out.append(y)
    return np.array(out)
# [end: cycle]


def cycle_boundary(late: bool) -> float:
    """Shortest cycle whose oscillation no longer dies out (simulation)."""
    def grows(c: float) -> bool:
        y = np.abs(cycle_step(c, late, 200) - 1)
        return bool(y[-8000:].max() > y[8000:16000].max())
    lo, hi = 0.5, 6.0
    while hi - lo > 0.02:
        mid = round((lo + hi) / 2 / 0.005) * 0.005
        lo, hi = (lo, mid) if grows(mid) else (mid, hi)
    return hi


# [start: droop]
def droop_loop(ssc: float, share: float, period: float, dip: float = 0.01,
               lag: float = 0.1, delay: float = 0.265, t_end: float = 20.0,
               dt: float = 0.005):
    """Voltage deviation (pu) after a grid dip when the plant answers through
    its droop (4 %, 33 Mvar). A new reading comes once a period; the request
    then moves by `share` of the way to the droop value. The request reaches
    the converters after `delay` and they follow with the time constant lag.
    Each Mvar lifts the voltage by 1/ssc."""
    m, k0, n = round(period / dt), round(delay / dt), int(t_end / dt)
    q = ref = 0.0
    hist, out = [0.0] * n, []
    for k in range(n):
        dv = q / ssc - dip
        if k % m == 0:
            target = max(-33.0, min(33.0, -dv / 0.04 * 33.0))
            ref += share * (target - ref)
        hist[k] = ref
        q += dt * ((hist[k - k0] if k >= k0 else 0.0) - q) / lag
        out.append(dv)
    return np.array(out)
# [end: droop]


def slow_meter() -> None:
    """Droop loop with a meter that gives a new voltage once a second."""
    rows = []
    for ssc in (900.0, 300.0):
        g = 33 / 0.04 / ssc
        final = -0.01 / (1 + g)
        for share, period, lag in ((1.0, 1.0, .1), (0.3, 1.0, .1), (0.3, 1.0, .5),
                                   (1.0, 0.1, .1), (0.1, 0.1, .1)):
            y = droop_loop(ssc, share, period, lag=lag, t_end=60.0)
            e = np.abs(y - final) / abs(final - -0.01)     # 1 = the first deviation
            each = [float(e[round((k + 0.99) / 0.005)]) for k in range(0, 9)]
            bad = np.where(e > 0.05)[0]
            settle = (bad[-1] + 1) * 0.005
            say(f"droop {ssc:g} MVA share={share} period={period} lag={lag}", gain=g,
                factor=1 - share * (1 + g), after1=each[0], after2=each[1], after8=each[7],
                settle=settle if settle < 50 else "never", top=float(e[-2000:].max()))
            if lag == .1 and period == 1.0:
                rows.append(y[:4001:10] * 100)
    csv("ch34-r-slow.csv", "t,a1,a3,b1,b3",
        [(round(k * 0.05, 2), *(round(float(z), 4) for z in w))
         for k, w in enumerate(zip(*rows))])


def controller() -> None:
    OUT.append("[controller]")
    say("scan", worst=20 + 2 * 50 + 10 + 30, best=20 + 50 + 10 + 30)
    wc, pm = loop_phase()
    say("loop", wc=wc, margin=pm, t45=(pm - 45) / math.degrees(wc))
    for late, f in ((False, .5), (True, 1.5)):
        say(f"cycle limit, late={late}", for_half_s=(0.5 - OTHER) / f,
            for_45deg=((pm - 45) / math.degrees(wc) - OTHER) / f)
        say(f"  boundary, late={late}", by_angle=(pm / math.degrees(wc) - OTHER) / f,
            by_simulation=cycle_boundary(late))
        for c in (0.1, 0.2, 0.5, 1.0, 2.0):
            d = OTHER + f * c
            y = cycle_step(c, late, 80)
            tail, early = np.abs(y[-4000:] - 1).max(), np.abs(y[4000:8000] - 1).max()
            say(f"  cycle {c} late={late}", delay=d, margin=pm - math.degrees(wc) * d,
                over=max(0.0, (y.max() - 1) * 100) if tail < 1 else "grows",
                stable=bool(tail < 0.02 or tail < early))
    rows = zip(*(cycle_step(c, True, 25)[::20] for c in (0.1, 1.0, 2.0)))
    csv("ch34-r-cycle.csv", "t,c01,c10,c20",
        [(round(k * 0.1, 1), *(round(float(z), 4) for z in q)) for k, q in enumerate(rows)])
    say("pulse 20 ms at 50 ms scan", missed=60.0, p30=100 * (1 - 30 / 50), rate=10.0)
    say("leakage", r_in=110 / 3, **{f"k{r}": 110 / (r + 110 / 3) for r in (50, 20, 10)},
        ac_ma=2 * math.pi * 50 * 50e-9 * 230 * 1e3)
    for p in (0.01, 0.005, 0.001):
        say(f"watchdog p={p}", three=p ** 3 * 365 * 86400, two=p ** 2 * 365 * 86400)
    one = 24 / 50024 * 8760
    say("pair", one=one, both=one * 24 / 50024, switch=0.02 * one, common=0.05 * one,
        total=one * 24 / 50024 + 0.07 * one, spare4=4 / 50004 * 8760, w57=57.5 / 50057.5 * 8760,
        w75=75.5 / 50075.5 * 8760)
    say("transfer", none=1.5 * 20, track=40 + 1.5 * 20)
    say("sequence", nominal=69, worst=200)


# ------------------------------------------------------------ C: design
EQUIPMENT = [  # name, count, AI, DI, DO each; base plan
    ("132 kV line bay", 1, 3, 8, 2), ("main transformers", 2, 4, 9, 2),
    ("132 kV bus", 1, 2, 6, 2), ("33 kV incomers", 2, 3, 7, 2), ("33 kV bus tie", 1, 0, 5, 2),
    ("33 kV feeders, wind and PV", 6, 2, 6, 2), ("auxiliary transformers", 2, 1, 4, 1),
    ("400 V board, transfer switches", 1, 2, 8, 3), ("110 V DC system", 1, 3, 6, 0),
    ("UPS", 1, 2, 4, 0), ("diesel", 1, 2, 8, 2), ("met stations", 2, 6, 2, 0),
    ("fire panel", 1, 0, 8, 2)]
BATTERY = [("battery containers", 8, 2, 6, 1), ("battery feeders", 2, 2, 6, 2),
           ("battery fire signals", 1, 0, 4, 1)]


def totals(rows) -> tuple[int, int, int]:
    return tuple(sum(r[1] * r[k] for r in rows) for k in (2, 3, 4))


def modules(t) -> int:
    return sum(ic.modules_needed(n, 0.2, c) for n, c in zip(t, (8, 16, 16)))


def cables(rows) -> tuple[int, int]:
    a = sum(n * math.ceil(ai * 1.2 / 12) for _, n, ai, _, _ in rows if ai)
    d = sum(n * math.ceil(2 * (di + do) * 1.2 / 24) for _, n, _, di, do in rows)
    return a, d


def design() -> None:
    OUT.append("[design]")
    b, full = totals(EQUIPMENT), totals(EQUIPMENT + BATTERY)
    for name, t, rows in (("base", b, EQUIPMENT), ("with battery", full, EQUIPMENT + BATTERY)):
        need = [t[0] * 1.2, t[1] * 1.2, t[2] * 1.2]
        term = math.ceil((t[0] * 3 + t[1] * 2 + t[2] * 2) * 1.2)
        say(f"io {name}", ai=t[0], di=t[1], do=t[2], all=sum(t), mod=modules(t),
            parts=[ic.modules_needed(n, .2, c) for n, c in zip(t, (8, 16, 16))],
            spare=[round(x, 1) for x in need], terminals=term, rails=math.ceil(term / 96),
            cables=cables(rows))
        w = 50 + 44 + 3 * modules(t) + 30 + 30 + 30
        rise = ic.panel_rise_k(w, 5.6)
        say(f"panel {name}", watts=w, rise=rise, at25=25 + rise, at47=47 + rise,
            fan=ic.fan_flow_m3h(w, 5.0))
    f = lambda t0, t1: math.exp(0.7 / 8.617e-5 * (1 / (t0 + 273.15) - 1 / (t1 + 273.15)))
    cap = lambda t: 5000 * 2 ** ((105 - t - 20) / 10) / 8760
    say("life", f49=f(33, 48), f55=f(33, 55), cap33=cap(33), cap48=cap(48), cap55=cap(55))
    say("branch", limit=20 * 1.5, fuse4=4 * 5, fuse10=10 * 5)
    new = np.array([14, 10, 8, 5, 4, 3, 2, 1])
    day = np.arange(1, 9)
    (n0, bb), _ = optimize.curve_fit(lambda x, n, q: n * (1 - np.exp(-q * x)), day, new.cumsum(),
                                     p0=(50, .3))
    say("defects", found=int(new.sum()), N=float(n0), b=float(bb), left=float(n0 - new.sum()),
        day12=float(n0 * math.exp(-bb * 12)))
    csv("ch34-r-defects.csv", "d,cum,fit",
        [(d, int(c), round(float(n0 * (1 - math.exp(-bb * d))), 2))
         for d, c in zip(day, new.cumsum())])
    say("effort", h=(b[0] * 3 + b[1] + b[2] * 2) / 60 + 40, points_h=(b[0] * 3 + b[1] + b[2] * 2) / 60,
        days=sum(b) / 40)


# ------------------------------------------------------------ D: lab
def lab() -> None:
    OUT.append("[lab]")
    kv = 0.98 * U
    say("trace, 2 % dip", kv=kv, vt=kv * 110 / U, ma=ic.eng_to_ma(kv, LO, HI),
        q=0.02 / 0.04 * 33, dv_kv=0.02 * U, hmi_ma=16 * 0.002 * U / 150)
    say("loose wire at 0.99 pu", kv=0.99 * U, ma=ic.eng_to_ma(.99 * U, LO, HI),
        q=.01 / .04 * 33, naive=33, jump=33 - 8.25, dv_pct=(33 - 8.25) / 900 * 100)
    d2 = 2 * ic.combine(0.2 * 150 / U / math.sqrt(3), 0.1 * 21 / 16 * 150 / U / math.sqrt(3))
    say("transducer against meter", pct=d2, mvar=d2 / 4 * 33)
    i3 = 12 / (3 * 250 + 28) * 1e3
    say("sick chain: three cards in one loop", kv=.99 * U, vt=.99 * 110,
        should=ic.eng_to_ma(.99 * U, LO, HI), ma=i3, shows=ic.ma_to_eng(i3, LO, HI),
        off_pct=100 * (1 - ic.ma_to_eng(i3, LO, HI) / (.99 * U)))
    say("exercise chain", ma=17.8, kv=ic.ma_to_eng(17.8, LO, HI), span=120 / (13.8 / 16))
    slow_meter()
    pts = (222, 2000, 12280)      # slow points: chapter 35
    gb = [n * 365 * 86400 / p * 12 / 1e9 for n, p in zip(pts, (1, 1, 10))]
    say("historian", hard=gb[0], fast=gb[1], slow=gb[2], all=sum(gb), kept=sum(gb) / 10)


# ------------------------------------------------------------ E: supply
def supply() -> None:
    OUT.append("[supply]")
    from companion.ch23 import sources as s23
    w = 120 + 150 + 90 + 20 + 25 + 60
    extra = w / 0.9 / 110
    raw0, ah0 = ax.battery_ah(s23.DC_DUTY)
    duty = [(150.0, 1), (40.0 + extra, 238), (100.0, 1)]
    raw1, ah1 = ax.battery_ah(duty)
    say("24 V loads", w=w, a24=w / 24, a110=extra)
    say("battery", raw0=raw0, ah0=ah0, raw1=raw1, ah1=ah1,
        charger0=ax.charger_a(40, 250, 10), charger1=ax.charger_a(40 + extra, 250, 10),
        charger300=ax.charger_a(40 + extra, 300, 10))
    k = 1.11 * 1.25 * 1.10
    hours = lambda ah, i: ((ah / k * 60 - 250) / i + 2) / 60
    say("autonomy, ch 23 method", h40=hours(250, 40.0), h447=hours(250, 40 + extra),
        h300=hours(300, 40 + extra), min447=60 * hours(250, 40 + extra))
    keep = lambda a: ax.battery_ah([(150.0, 1), (40 + extra, 59), (a, 179), (100.0, 1)])[1]
    say("after one hour", without_racks=keep(40 + extra * 315 / 465), without_all_24v=keep(40.0))
    say("on the UPS instead", kw=w / 0.9 / 1000, pct=w / 0.9 / 250)
    for a in (2.5, 10.0):
        dv = 15 * 2 * 60 * 0.0175 / a
        say(f"feeder {a} mm2, 60 m, 15 A", drop=dv, end=96.25 - dv, float=122.65 - dv)
    say("alarms", low=1.90 * 55, vlow=1.80 * 55, end=1.75 * 55)
    left = 25 * 40 / 17
    say("ups shed", total=20 + left)
    e = 0.5 * 940e-6 * (325 ** 2 - 200 ** 2)
    say("hold up", j=e, w_in=480 / .9, ms=e / (480 / .9) * 1000, half=e / (240 / .9) * 1000)
    say("restart", s=2600, min=2600 / 60, people=(800 - 200) / 60)
    c = lambda m, r: r / (m + r) * 8760
    a = c(200_000, 4) * 2 + c(50_000, 24)
    say("fire path", wired_h=c(500_000, 4), net_h=a, plc=c(50_000, 24))
    say("fire battery", raw=1.2 * 24 + 4 * .5, sized=30.8 * 1.25)


# ------------------------------------------------------------ G: grid
def grid() -> None:
    OUT.append("[grid]")
    say("telemetry", ms=100 + 200 + 100 + 400, at_ramp_mw=21.4 / 60 * 0.8)
    acc = 2 * math.sqrt(3) * 0.2 / math.sqrt(3)
    say("tolerance", meas=acc, both=2 * math.sqrt((acc / 2) ** 2 + 0.5 ** 2 / 3),
        worst=acc + 0.5)
    for avail in (92, 83):
        say(f"cap 80, available {avail}, reserve 5", under_cap=min(avail, 80) - 5,
            if_call_lifts=min(avail - 5, 80))
    for row in ic.judge_limits(CAPS, 0.0, 100.0, 30.0, 900.0, 100.0):
        say(f"cap at {row[0]:g} s", received=row[1], stands=row[2], why=row[3].replace(" ", "_"))
    say("frequency 10 mHz", mw=0.01 / (0.04 * 50) * 110)
    r, x = 0.847, 2.824
    q_c = 0.3478
    for p in (0, 50, 60, 100):
        i = p * 1e3 / math.sqrt(3) / U
        say(f"line {p} MW", a=i, mw=3 * i * i * r / 1e6, mvar_x=3 * i * i * x / 1e6,
            net=3 * i * i * x / 1e6 - q_c)
    say("step of the cap in one minute", at10=10.0, cloud=21.4)
    csv("ch34-r-line.csv", "p,mw,mvar",
        [(p, round(3 * (p * 1e3 / math.sqrt(3) / U) ** 2 * r / 1e6, 4),
          round(3 * (p * 1e3 / math.sqrt(3) / U) ** 2 * x / 1e6 - q_c, 4)) for p in range(0, 101, 5)])


CAPS = [  # time, value, quality good, sender allowed, time stamp of the message
    (0, 100, True, True, 0), (60, 80, True, True, 60), (120, 140, True, True, 120),
    (180, 40, True, True, 180), (240, 95, True, True, 240), (300, 60, True, True, 300),
    (360, 80, True, True, 360), (420, 0, True, True, 60)]


def make() -> None:
    OUT.append("[manufacture]")
    f = lambda h: 1 - math.exp(-h / 100)
    weak = 300 * 0.02
    for h in (0, 72, 168):
        say(f"burn-in {h} h", weak_found=weak * f(h), weak_left=weak * (1 - f(h)))
    say("random a year", good=294 * 8760 / 200_000)
    lo, hi = stats.beta.ppf(.05, 1, 125), stats.beta.ppf(.95, 2, 124)
    say("wiring sample", rate=100 / 125, lo=100 * lo, hi=100 * hi, panel=2400 / 125)
    say("calibration chain", all=math.sqrt(.002 ** 2 + .005 ** 2 + .01 ** 2 + .025 ** 2),
        ratio=.2 / math.sqrt(.002 ** 2 + .005 ** 2 + .01 ** 2 + .025 ** 2))


def main() -> None:
    for f in (chain, transformers, rtd, noise, drift, median, controller, design, lab, supply,
              grid, make):
        f()
    emit("lessons", OUT)


if __name__ == "__main__":
    main()
