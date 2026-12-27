"""Chapter 45 (rewrite of 2026-12): the numbers of the lessons, worked
examples, project sheet and exercises, and the data of the new figures.

    python -m companion.ch45.lessons

Writes expected/lessons.txt and diagrams/data/ch45-r-*.csv. All data are
synthetic teaching values; the cell is that of chapter 19. The first-draft
programs of this folder stay, without their values of cell manufacture.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from companion.ch19 import sources as src19
from companion.ch45.common import EXPECTED, csv
from plantp import cellmfg as cf
from plantp import storage as st

C = src19.LFP
Q = C.q_ah                       # Ah
OK_MA, BAD_MA = 11.0, 35.0       # healthy cell (ch 19); cell L4507-0412
EXTRA = BAD_MA - OK_MA
SIG = 0.12                       # mV, noise of one drop (two readings; ch 19)
LIMIT, DAYS = 1.5, 7             # mV in seven days (ch 19)
SHORT = 3                        # days really waited in lots L4507 to L4509
REST_SOC = 0.30
BLEED_A, BLEED_H = 0.100, 2.0    # passive balancer (ch 19)
BLEED = BLEED_A * BLEED_H        # Ah a day
N_RACK, RACKS, BOXES = 416, 12, 8
N_BOX = N_RACK * RACKS
N = N_BOX * BOXES
LOT = 2000
LOTS = [f"L{k}" for k in range(4497, 4517)]
WAIT = 60                        # days from factory test to first charge
E_CELL = Q * 3.2 / 1000          # kWh
OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def drop(leak_ma: float, days: float, soc: float = REST_SOC) -> float:
    return st.ocv_drift_mv(leak_ma, Q, days, soc)


def points(leak_ma: float, days: float) -> float:
    """Charge lost by a leak, in points of state of charge."""
    return leak_ma / 1000 * 24 * days / Q * 100


def gap_mv(behind: float, soc: float) -> float:
    """Voltage gap (mV) of a cell that is `behind` points below soc (0..1)."""
    return 1000 * float(st.ocv(soc) - st.ocv(max(soc - behind / 100, 0.0)))


def net(extra_ma: float) -> float:
    """Points a day by which a leaking cell still falls behind when the
    balancer lowers all the others."""
    return max(extra_ma * 24 / 1000 - BLEED, 0.0) / Q * 100


def rack_of(k: int) -> str:
    """Rack that holds the k-th cell (from 0) when lots are used in order."""
    box, rest = divmod(k, N_BOX)
    return f"C{box + 1}-R{rest // N_RACK + 1:02d}"


def racks_of_lots(lots) -> list[str]:
    out = []
    for name in lots:
        i = LOTS.index(name)
        for k in range(i * LOT, min((i + 1) * LOT, N)):
            r = rack_of(k)
            if not out or out[-1] != r:
                out.append(r)
    return list(dict.fromkeys(out))


# ------------------------------------------------------------ A: the cell
def address() -> None:
    say("product", module_v=52 * 3.2, module_kwh=52 * E_CELL, rack_kwh=N_RACK * E_CELL,
        box_mwh=N_BOX * E_CELL / 1000, all_mwh=N * E_CELL / 1000, cells=N, racks=RACKS * BOXES,
        modules=N // 52)
    say("window", lo=N_RACK * 2.5, hi=N_RACK * 3.6, hi_sheet=N_RACK * 3.65, nom=N_RACK * 3.2)
    say("density", cell=1000 * E_CELL / 5.5, box=1000 * N_BOX * E_CELL / 38000,
        cells_t=N_BOX * 5.5 / 1000, share=100 * N_BOX * 5.5 / 38000, module_cells_kg=52 * 5.5)
    say("lots", needed=N / LOT, per_box=N_BOX / LOT, per_rack=LOT / N_RACK)


def meeting() -> None:
    """The mean is right, a spot is wrong: seats and guests in ten halls."""
    seats = np.array([104, 105, 103, 104, 106, 101, 104, 105, 104, 104])
    guests = np.array([100, 99, 101, 100, 98, 103, 100, 99, 100, 100])
    say("halls", seats=float(seats.mean()), guests=float(guests.mean()),
        worst=int((seats - guests).min()), hall=int((seats - guests).argmin()) + 1)
    rng = np.random.default_rng(4545)
    x = np.linspace(0, 1, 101)
    def wave(s):
        w = np.convolve(rng.normal(0, 1, 121), np.ones(21) / 21, "valid")
        return s * w / np.abs(w).max()
    a, b = wave(1.0), wave(1.0)
    neg, pos = 1.35 + 0.8 * a, 0.0 + 0.8 * b
    csv("ch45-r-margin.csv", "x,neg,pos", [(f"{u:.3f}", f"{p:.3f}", f"{q:.3f}") for u, p, q in zip(x, neg, pos)])
    say("margin figure", smallest=float((neg - pos).min()), at=float(x[(neg - pos).argmin()]))


# ------------------------------------------------------------ B: rest test
def rest() -> None:
    slope = float(st.ocv_slope(REST_SOC)) * 10
    say("slope 30 %", mv_per_point=slope)
    for ma in (OK_MA, BAD_MA, 60.0):
        for d in (DAYS, SHORT):
            v = drop(ma, d)
            say(f"rest {ma:g} mA {d} d", ah=ma * 24 * d / 1000, points=points(ma, d), mv=v, k=v / d)
    for d in (DAYS, SHORT):
        g, b, lim = drop(OK_MA, d), drop(BAD_MA, d), LIMIT * d / DAYS
        phi = stats.norm.cdf
        say(f"apart {d} d", sigmas=(b - g) / SIG, limit=lim,
            miss_old=float(phi((LIMIT - b) / SIG)), miss=float(phi((lim - b) / SIG)),
            false=float(LOT * (1 - phi((lim - g) / SIG))), z=(b - g) / SIG,
            miss_z=float(phi((3.5 * SIG - (b - g)) / SIG)), false_z=float(LOT * (1 - phi(3.5))))
    say("limit rate", mv_day=LIMIT / DAYS, leak=LIMIT / drop(1.0, DAYS), leak3=LIMIT / drop(1.0, SHORT))
    # one room two kelvin warmer or colder: all drops move by 0.2 mV
    lim, phi = LIMIT * SHORT / DAYS, stats.norm.cdf
    say("temperature", mv_per_k=0.1, two_k=0.2, share=0.2 / drop(OK_MA, SHORT),
        rejected=float(LOT * (1 - phi((lim - drop(OK_MA, SHORT) - .2) / SIG))),
        percent=float(100 * (1 - phi((lim - drop(OK_MA, SHORT) - .2) / SIG))),
        missed=float(100 * phi((lim - drop(BAD_MA, SHORT) + .2) / SIG)))
    # the search by distance in a three-day file
    say("search limit", mean_ma=OK_MA + 3.5 * SIG / drop(1.0, SHORT), counted_ma=LIMIT / drop(1.0, DAYS),
        **{f"miss{m}": float(100 * phi((3.5 * SIG - drop(m, SHORT) + drop(OK_MA, SHORT)) / SIG)) for m in (25, 35)})


def lot() -> dict:
    """Drops (mV) of lot L4507 over three days: 2000 cells, cell 0412 leaking."""
    rng = np.random.default_rng(4507)
    x = rng.normal(drop(OK_MA, SHORT), SIG, LOT)
    x[412] = 0.91                                   # as recorded
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med)))
    z = (x - med) / (1.4826 * mad)
    return dict(x=x, med=med, mad=mad, z=z)


def lot_lines() -> None:
    r = lot()
    x, z = r["x"], r["z"]
    say("lot", median=r["med"], mad=r["mad"], sd=1.4826 * r["mad"], top=float(x.max()),
        over_limit=int((x > LIMIT).sum()), over_scaled=int((x > LIMIT * 3 / 7).sum()),
        over_z=int((z > 3.5).sum()), z412=float(z[412]), second=float(np.sort(z)[-2]),
        z_limit_mv=r["med"] + 3.5 * 1.4826 * r["mad"])
    rng = np.random.default_rng(1)
    pick = np.sort(np.r_[rng.choice(np.delete(np.arange(LOT), 412), 399, replace=False), 412])
    csv("ch45-r-lot.csv", "n,mv", [(int(i), f"{x[i]:.3f}") for i in pick if i != 412])
    say("lot figure", shown=len(pick), hidden_above=int((np.delete(x, pick) > x[pick][x[pick] < .9].max()).sum()))
    # seven hand numbers of the lesson
    s = np.array([0.25, 0.31, 0.18, 0.27, 0.91, 0.22, 0.29])
    m = np.median(s)
    d = np.median(np.abs(s - m))
    say("seven", median=float(m), mad=float(d), z=float((.91 - m) / (1.4826 * d)))
    say("estimate factory", ma=0.91 / drop(1.0, SHORT), sd=SIG / drop(1.0, SHORT),
        extra=(0.91 - r["med"]) / drop(1.0, SHORT))


def receiving() -> None:
    say("receiving one", n=50, p=50 / LOT, miss=1 - 50 / LOT, hours=50 * 1.0)
    for m in (1, 5):
        say(f"receiving {m} bad", seen=1 - math.comb(LOT - m, 50) / math.comb(LOT, 50))
    n = next(n for n in range(1, LOT) if 1 - math.comb(LOT - 5, n) / math.comb(LOT, n) >= .9)
    say("receiving 90 %", cells=n)
    # our meter against the maker's file: 50 pairs, scatter 0.8 Ah of the difference
    se = 0.8 / math.sqrt(50)
    say("pairs", sd=0.8, se=se, band=2 * se, offset=1.1, ratio=1.1 / se)


# ------------------------------------------------------------ C: assembly
def matching() -> None:
    e52 = float(stats.norm.expect(lambda t: t * 52 * stats.norm.cdf(t) ** 51, lb=-8, ub=8))
    e416 = float(stats.norm.expect(lambda t: t * 416 * stats.norm.cdf(t) ** 415, lb=-8, ub=9))
    say("weakest", of52=e52, of416=e416, rack=314 - 2.0 * e416, module=314 - 2.0 * e52)
    rng = np.random.default_rng(4519)
    a, s = [], []
    for _ in range(200):
        caps = rng.normal(314.0, 2.0, 4 * N_RACK)
        a.append(np.mean([min(g) for g in cf.match(caps, N_RACK, "random")]))
        s.append(np.mean([min(g) for g in cf.match(caps, N_RACK, "sorted")]))
    say("racks of 416", arrival=float(np.mean(a)), sorted=float(np.mean(s)), gain=float(np.mean(s) - np.mean(a)),
        percent=100 * float(np.mean(s) - np.mean(a)) / float(np.mean(a)))
    say("hand", arrival=sum((310, 311)) / 2, sorted=sum((310, 316)) / 2)
    say("mixing", racks_mixed=96, cells_each=LOT / 96, racks_kept=LOT / N_RACK)


def welds() -> None:
    i = 161.0
    say("weld heat", good=i * i * 20e-6, bad=i * i * 61e-6, worst_ratio=61 / 20)
    say("weld neighbours", pairs=101, chance=101 / math.comb(102, 2), all=math.comb(102, 2))
    say("weld sample", miss10=math.comb(100, 10) / math.comb(102, 10))
    pbar = 0.004
    n = 2040
    sd = math.sqrt(pbar * (1 - pbar) / n)
    say("weld chart", day=n, mean=n * pbar, ucl=n * (pbar + 3 * sd), sd=n * sd)
    a, b = [20, 21, 20, 22, 21], [25, 26, 24, 26, 25]
    say("weld gauge", a=sum(a) / 5, b=sum(b) / 5, between=sum(b) / 5 - sum(a) / 5)


# the integrator's map: cells of the row of 52 that carry a sensor (assumed; busbars and
# boards decide the places, so the steps are not equal)
SENSOR_AT = {8: (3, 9, 16, 24, 31, 37, 44, 50), 4: (6, 20, 33, 46)}


def row(n: int) -> tuple[int, int]:
    """Farthest cell from any sensor on the map, and the same with ideal equal steps."""
    even = [(k + .5) * 52 / n + .5 for k in range(n)]
    return (max(min(abs(c - a) for a in SENSOR_AT[n]) for c in range(1, 53)),
            max(round(min(abs(c - a) for a in even)) for c in range(1, 53)))


def sensors() -> None:
    sensor, react, per_cell = 2.0, 1.0, 0.4
    for name, far in (("8 sensors", 4), ("4 sensors", 7)):
        unseen = far * per_cell
        say(name, unseen=unseen, margin=sensor + react + unseen, hottest=50 + sensor + react + unseen,
            highest=55 - sensor - react - unseen)
    say("sensor assumption", zero_at=(55 - 50 - sensor - react) / 4, with_half=50 + 3 + 4 * .5)
    for n in (8, 4):
        far, even = row(n)
        say(f"row {n}", far=far, even=even)
    say("wrong setting", hottest=58 + sensor + react + 1.6, over=58 + 4.6 - 55)
    say("broken wire", module=52 * 3.30, pair=0.05 + 6.55, average=(50 * 3.30 + .05 + 6.55) / 52)


def settings() -> None:
    say("read ten racks", miss=math.comb(94, 10) / math.comb(96, 10))
    say("ageing 58", factor=math.exp(0.5 / 8.617e-5 * (1 / 323.15 - 1 / 331.15)))
    q = 1.5 * 20 / 1.0
    say("winter", kw=q, kwh=q * 10, mwh=8 * q * 10 / 1000)
    names = ["unpack", "insulation", "bms", "protection", "hvac", "comms", "cycle", "report"]
    hours = [3, 3, 5, 5, 6, 4, 8, 4]
    say("fat hours", total=sum(hours), names=len(names), week=2 * 80 / sum(hours), weeks8=8 * sum(hours) / 160)
    say("fat leak", hours=38, points=points(EXTRA, 38 / 24), mv=gap_mv(points(EXTRA, 38 / 24), .5))


# ------------------------------------------------------------ D: waiting
def age() -> None:
    k25 = 100 * float(st.calendar_fade(1, 25, REST_SOC))
    for m in (3, 6, 12):
        say(f"store {m} months 25 C", loss=100 * float(st.calendar_fade(m / 12, 25, REST_SOC)))
    for t, s in ((25, .5), (35, .5), (35, .3), (15, .3)):
        say(f"store 12 months {t} C {100 * s:.0f} %", loss=100 * float(st.calendar_fade(1, t, s)))
    say("root", three=math.sqrt(3 / 12), k=k25)
    made = np.repeat(np.arange(20), LOT)[:N]         # week of the lot
    ages = []
    for b in range(BOXES):
        w = 40 + b - made[b * N_BOX:(b + 1) * N_BOX]
        ages.append(w)
        if b in (0, 4, 7):
            say(f"age C{b + 1}", oldest=float(w.max()), newest=float(w.min()), months=float(w.mean() * 7 / 30.4),
                loss=100 * float(st.calendar_fade(w.mean() * 7 / 365, 25, REST_SOC)))
    say("wip", cells_day=2000, week=2000 * 7, mwh=2000 * 7 * E_CELL / 1000, three=2000 * 3)


def waiting() -> None:
    ah = 0.25 * Q
    bms = 50.0
    for name, ma in (("healthy", OK_MA), ("healthy + bms", OK_MA + bms), ("leaker", BAD_MA),
                     ("leaker + bms", BAD_MA + bms)):
        say(f"drain {name}", ma=ma, ah=ah, days=1000 * ah / ma / 24)
    say("drain check", left30=30 - points(OK_MA, WAIT), left30_bad=30 - points(BAD_MA, WAIT),
        left30_bms=30 - points(OK_MA + bms, WAIT))
    say("ship", mwh=.30 * N_BOX * E_CELL / 1000)
    rows = [(d, *(f"{max(30 - points(m, d), 0):.2f}" for m in (11, 61, 35, 85))) for d in range(0, 121, 2)]
    csv("ch45-r-wait.csv", "day,ok,okbms,bad,badbms", rows)


def site() -> None:
    good, bad = .30 - points(OK_MA, WAIT) / 100, .30 - points(BAD_MA, WAIT) / 100
    say("after wait", ok=100 * good, bad=100 * bad, behind=100 * (good - bad),
        mv=1000 * float(st.ocv(good) - st.ocv(bad)))
    slope = float(st.ocv_slope(REST_SOC)) * 10
    need = 6.0                                       # mV: three times 2 mV
    for ma in (35.0, 60.0, 150.0, 300.0):
        rate = (ma - OK_MA) * 24 / 1000 / Q * 100 * slope
        say(f"site {ma:g} mA", rate=rate, three=3 * rate, days=need / rate)
    csv("ch45-r-site.csv", "ma,days", [(m, f"{need / ((m - OK_MA) * 24 / 1000 / Q * 100 * slope):.2f}")
                                       for m in range(20, 401, 5)])
    behind = 100 * (good - bad) / 100 * Q
    say("first balancing", ah=behind, hours=behind / BLEED_A, days_simple=behind / BLEED_A / 24,
        days=behind / (BLEED_A - EXTRA / 1000) / 24, others=2.0 * .01 * Q / 2 / BLEED_A / 24)
    top = .9 - (good - bad)
    say("top of first charge", soc=100 * top, v90=float(st.ocv(.9)), v_bad=float(st.ocv(top)),
        mv=1000 * float(st.ocv(.9) - st.ocv(top)), v25=float(st.ocv(good)), v14=float(st.ocv(bad)))
    def left(h):                                      # gap (mV) after h hours of balancing at the top
        o = .9 - (BLEED_A + OK_MA / 1000) * h / Q
        return 1000 * float(st.ocv(o) - st.ocv(top - BAD_MA / 1000 * h / Q))
    say("alarm clears", hours=next(h / 10 for h in range(400) if left(h / 10) < 30), one_h=left(1.0), day=left(24.0))
    for d in (10, 20):                                # days of the sixty without outside supply
        a, b = good - points(50.0, d) / 100, bad - points(50.0, d) / 100
        say(f"unsupplied {d}", ok=100 * a, bad=100 * b, mv=1000 * float(st.ocv(a) - st.ocv(b)), per_day=points(50.0, 1))
    say("first charge", mwh=.6 * N * E_CELL / 1000, hours=.6 * N * E_CELL / 1000 / 10)


# ------------------------------------------------------------ E: weak cell
def weak() -> None:
    d = 22
    g = net(EXTRA) * d
    say("day 22", net=net(EXTRA), behind=g, mv=gap_mv(g, .1), mv_top=gap_mv(g, .9),
        kwh=g / 100 * N_RACK * E_CELL, percent=100 * g / 80)
    day = next(k for k in range(1, 400) if gap_mv(net(EXTRA) * k, .1) >= 30)
    top = next(k for k in range(1, 400) if gap_mv(net(EXTRA) * k, .9) >= 30)
    say("alarm", floor_day=day, before=gap_mv(net(EXTRA) * (day - 1), .1), top_day=top, empty_day=10 / net(EXTRA))
    # low capacity: two per cent less, level at the top of the window
    small = 100 * (.9 - .8 / .98)
    say("low capacity", floor=small, behind=10 - small, mv=gap_mv(10 - small, .1))
    say("high resistance", mv=161 * C.r0 * .3 * 1000, r_extra=.3)
    rows = []
    for s in range(10, 91, 2):
        x = s / 100
        rows.append((s, f"{gap_mv(g, x):.2f}", f"{gap_mv((90 - s) * (1 / .98 - 1), x):.2f}", "8.00"))
    csv("ch45-r-shape.csv", "soc,leak,cap,wire", rows)
    csv("ch45-r-gapday.csv", "day,floor,top",
        [(k, f"{gap_mv(net(EXTRA) * k, .1):.2f}", f"{gap_mv(net(EXTRA) * k, .9):.2f}") for k in range(0, 41)])


def rack_log(leaks, days: int = 120) -> np.ndarray:
    """Hours of bleeding a day of every cell, day by day: at the top each cell
    is lowered towards the lowest one, at most BLEED_H hours."""
    leaks = np.asarray(leaks, float)
    ah, h = np.zeros(len(leaks)), np.zeros(len(leaks))
    for _ in range(days):
        ah -= leaks * 24 / 1000
        h = np.minimum(BLEED_H, (ah - ah.min()) / BLEED_A)
        ah -= h * BLEED_A
    return h


def flagged(median_h: float, all_medians, idle: bool) -> bool:
    """Rule of the exercise: the rack balances more than 1.5 times as long as
    the median rack, and one of its cells is never bled."""
    return idle and median_h > 1.5 * float(np.median(all_medians))


def logs() -> None:
    base = np.full(N_RACK, OK_MA)
    for a, b in ((35, 11), (35, 30), (35, 25), (60, 35)):
        x = base.copy()
        x[11], x[200] = a, b
        h = rack_log(x)
        say(f"rack {a} and {b} mA", first=float(h[11]), second=float(h[200]), others=float(h[0]))
    for sd in (0.2, 1.0):
        rng = np.random.default_rng(4545)
        med = [float(np.median(rack_log(rng.normal(OK_MA, sd, N_RACK)))) for _ in range(96)]
        bad = []
        for ma in (16.0, 35.0):
            x = rng.normal(OK_MA, sd, N_RACK)
            x[11] = ma
            bad.append(float(np.median(rack_log(x))))
        say(f"scatter {sd:g} mA", hours=float(np.median(med)), minutes=60 * float(np.median(med)),
            highest=max(med), false=sum(flagged(m, med, True) for m in med),
            with16=bad[0], with35=bad[1], found=sum(flagged(m, med, True) for m in bad))
    # one day of the balancer: charge 9 to 14 h, bleeding 14 to 16 h, discharge 19 to 21 h
    rows, gap = [], 0.0
    for k in range(0, 24 * 4 + 1):
        t = k / 4
        soc = np.interp(t, [0, 9, 14, 19, 21, 24], [10, 10, 90, 90, 10, 10])
        rows.append((f"{t:.2f}", f"{soc:.1f}", f"{gap:.4f}"))
        gap += EXTRA / 1000 / 4 - (BLEED_A / 4 if 14 <= t < 16 else 0)
    csv("ch45-r-day.csv", "h,soc,gap", rows)
    say("one day", up=EXTRA * .024, down=BLEED, before=EXTRA * .014, after=EXTRA * .016 - BLEED, end=float(rows[-1][2]))


def hide() -> None:
    say("hidden", extra=1000 * BLEED / 24, leak=OK_MA + 1000 * BLEED / 24)
    for ma in (16.0, 35.0, 60.0):
        e = ma - OK_MA
        say(f"log {ma:g} mA", need_ah=e * 24 / 1000, need_h=e * 24 / 1000 / BLEED_A,
            seen_h=min(e * 24 / 1000 / BLEED_A, BLEED_H), net=net(e), month=30 * net(e))
    csv("ch45-r-hide.csv", "ma,hours,net", [(m / 2, f"{min((m / 2 - 11) * 24 / 1000 / BLEED_A, 2):.3f}",
                                             f"{net(m / 2 - 11) * 30:.3f}") for m in range(22, 81)])
    rng = np.random.default_rng(4503)
    h = np.clip(rng.normal(2.0, .05, 26), 1.85, 2.0)
    h[11] = 0.0
    csv("ch45-r-scene.csv", "n,h", [(k + 1, f"{v:.2f}") for k, v in enumerate(h)])


def soc_from_gap(mv: float, soc: float = .1) -> float:
    lo, hi = 0.0, 100 * soc
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if gap_mv(mid, soc) < mv else (lo, mid)
    return (lo + hi) / 2


def trend() -> None:
    """The leak from two readings of the gap at the floor, and its error."""
    v8, v22 = 9.0, 31.0                              # mV, as logged
    g8, g22 = soc_from_gap(v8), soc_from_gap(v22)
    def leak(a, b, bleed=BLEED):
        return OK_MA + 1000 * ((soc_from_gap(b) - soc_from_gap(a)) / 100 * Q / 14 + bleed) / 24
    base = leak(v8, v22)
    e = [abs(leak(v8 + 2, v22) - leak(v8 - 2, v22)) / 2, abs(leak(v8, v22 + 2) - leak(v8, v22 - 2)) / 2,
         abs(leak(v8, v22, .22) - leak(v8, v22, .18)) / 2, 1.0]
    u = math.sqrt(sum(x * x for x in e))
    say("trend", g8=g8, g22=g22, rate=(g22 - g8) / 14, ah=(g22 - g8) / 1400 * Q, leak=base)
    say("trend error", first=e[0], last=e[1], bleed=e[2], healthy=e[3], u=u,
        two_mv_points=2 / (float(st.ocv_slope(.1 - g8 / 200)) * 10))
    f, uf = 0.91 / drop(1.0, SHORT), SIG / drop(1.0, SHORT)
    say("two routes", factory=f, uf=uf, log=base, ul=u, diff=f - base, udiff=math.hypot(u, uf),
        ratio=abs(f - base) / math.hypot(u, uf))
    say("true gaps", v8=gap_mv(net(EXTRA) * 8, .1), v22=gap_mv(net(EXTRA) * 22, .1))


def soc_error() -> None:
    for s in (10, 20, 30, 50, 70, 80, 90):
        m = float(st.ocv_slope(s / 100)) * 10
        say(f"soc error {s} %", slope=m, two_mv=2 / m, five_mv=5 / m)
    rate = 0.05 * 24 / Q * 100
    at10 = 2 / (float(st.ocv_slope(.1)) * 10)
    say("late", d14=at10 + 14 * rate, d30=at10 + 30 * rate)
    say("days", rate=rate, start=at10, days=(3 - at10) / rate, plan=at10 + 7 * rate)
    say("floor", three=.03 * N * E_CELL / 1000, floor=9.4 + .03 * N * E_CELL / 1000)
    e = .4 * N * E_CELL / 1000
    eta = math.sqrt(.86)
    say("visit", cell_mwh=e, out=e * eta, back=e / eta, loss=e / eta - e * eta,
        cost=(e / eta - e * eta) * 70 / 1000, year=52 * (e / eta - e * eta) * 70 / 1000)
    csv("ch45-r-socerr.csv", "soc,two,five", [(s, f"{min(2 / (float(st.ocv_slope(s / 100)) * 10), 12):.3f}",
        f"{min(5 / (float(st.ocv_slope(s / 100)) * 10), 12):.3f}") for s in range(3, 99)])


# ------------------------------------------------------------ F: the others
def trace() -> None:
    lots = {"rest": ["L4507", "L4508", "L4509"], "lot": ["L4507"], "winder": ["L4503", "L4507"]}
    all_racks: set[str] = set()
    for k, v in lots.items():
        r = racks_of_lots(v)
        all_racks |= set(r)
        say(f"racks {k}", n=len(r), first=r[0], last=r[-1], cells=LOT * len(v))
    rest_only = set(racks_of_lots(lots["rest"]))
    say("union", n=len(all_racks), of=96, percent=100 * len(all_racks) / 96,
        released=len(all_racks - rest_only), kept=len(rest_only),
        boxes="+".join(sorted({r[:2] for r in rest_only})), kept_mwh=len(rest_only) * N_RACK * E_CELL / 1000)
    say("mixed", cells_each=6000 / 96, racks=96)
    say("0412", k=LOTS.index("L4507") * LOT + 412)


def others() -> None:
    full, rejects = 17 * LOT, 51
    rate = rejects / full
    mean = rate * 3 * LOT
    say("others", rate=1000 * rate, expected=mean, caught=2, left=mean - 2, still=mean - 3)
    lo, hi = (int(stats.poisson.ppf(p, mean)) for p in (.05, .95))
    say("others range", lo=lo, hi=hi, left_lo=lo - 3, left_hi=hi - 3,
        three_or_less=float(stats.poisson.cdf(3, mean)))
    say("search", found=4, total=2 + 1 + 4, p_le7=float(stats.poisson.cdf(7, mean)))
    stages = [("rest test at the maker", .05), ("receiving", .15), ("module", 1.0), ("factory test", 4.0),
              ("site", 12.0), ("operation", 25.0), ("after an incident", 400.0)]
    for a, b in stages:
        say(f"cost {a}", ku=b, times=b / .05)
    in_service = 1 + 4                               # night 22 and the search; the other two were rejected
    say("cost of the escapes", cells=in_service, ku=in_service * 25.0, still=mean - 2 - in_service, still_ku=2 * 25.0)
    b = racks_of_lots(LOTS[14:])
    say("second factory racks", n=len(b), first=b[0], last=b[-1])


def replace() -> None:
    g = 20.0
    say("new module", ah=g / 100 * Q, days=g / 100 * Q / BLEED, nonstop=g / 100 * Q / BLEED_A / 24)
    say("module energy", kwh=52 * E_CELL, v=52 * 3.2, at30=.3 * 52 * E_CELL)
    aged = Q * .90
    say("aged rack", old=aged, new=Q, wasted=Q - aged, percent=100 * (Q - aged) / Q)
    m = 768 * .0048
    say("spares", year=m, lead=m * 16 / 52, two=float(stats.poisson.cdf(2, m * 16 / 52)),
        one=float(stats.poisson.cdf(1, m * 16 / 52)), stock=3)


def paper() -> None:
    say("five samples", bound=1 - .05 ** (1 / 5))
    e = E_CELL * 3600
    say("runaway", kj=e, hundred=5.5 * 1.0 * 100, half=.5 * e / 550)


def years() -> None:
    e = 40.13 * .8 * 365 * 20
    say("counter", mwh=e, one=.01 * e, months=.01 * 20 * 12)
    say("end mass", cells_t=N * 5.5 / 1000, box_cells=N_BOX * 5.5 / 1000, box_other=38 - N_BOX * 5.5 / 1000)
    say("left energy", mwh=.1 * N * E_CELL / 1000, box=.1 * N_BOX * E_CELL)
    raw = N * 2 * 1 + 768 * 8 * 2
    say("data", raw_kb_s=raw / 1000, raw_tb_year=raw * 31.536e6 / 1e12, summary_mb_day=N * 5 * 4 / 1e6,
        summary_gb_year=N * 5 * 4 * 365 / 1e9)


# ------------------------------------------------------------ extra lessons
class LossyCount(cf.SocSim):
    """Version 1.1 with a planted fault: the cut part of a charge step is
    counted as taken."""

    def step(self, i_a: float, dt_s: float) -> float:
        before = self.refused_ah
        got = super().step(i_a, dt_s)
        if i_a > 0:
            self.ah_in += self.refused_ah - before
        return got


def random_runs(kind, runs: int = 200, steps: int = 50, seed: int = 45) -> dict:
    rng = np.random.default_rng(seed)
    bad = {"window": 0, "balance": 0}
    for _ in range(runs):
        s0 = float(rng.uniform(.1, .9))
        sim = kind(q_ah=Q, soc=s0)
        for _ in range(steps):
            sim.step(float(rng.uniform(-200, 200)), 900.0)
        bad["window"] += not (sim.lo - 1e-9 <= sim.soc <= sim.hi + 1e-9)
        bad["balance"] += abs(sim.balance_error(s0)) > 1e-6
    return bad


def simulator() -> None:
    a = cf.SocSim(q_ah=100.0, soc=.88, eta_c=1.0)
    got = a.step(20.0, 1800.0)
    say("sim hand", asked=10.0, took=got * .5, refused=a.refused_ah, soc=a.soc)
    b = LossyCount(q_ah=100.0, soc=.88, eta_c=1.0)
    b.step(20.0, 1800.0)
    say("sim fault", soc=b.soc, error=b.balance_error(.88))
    for name, kind in (("good", cf.SocSim), ("faulty", LossyCount)):
        r = random_runs(kind)
        say(f"sim random {name}", runs=200, window=r["window"], balance=r["balance"])


def small_print() -> None:
    say("pulse", at21=.250 * (1 + .015 * 4), at29=.250 * (1 - .015 * 4), limit=.265, back=.265 / (1 + .015 * 4))
    say("swell", free=52 * 72 * .03)
    say("spread", hot=100 * float(st.calendar_fade(10, 31, .5)), cool=100 * float(st.calendar_fade(10, 25, .5)))
    for ce in (.9999, .99995):
        say(f"coulombic {ce}", cycles=.2 / (1 - ce))
    t = np.array([1, 2, 3, 4, 5, 6]) / 12
    y = 4.5 * np.sqrt(t)
    lin = float(y[-1] / t[-1])                       # straight line through the last reading
    say("six months", now=float(y[-1]), line=20 * lin, root=4.5 * math.sqrt(20), per_year=lin)
    say("wet", dry=40 / 8, one=1 / (7 / 40 + 1 / .6), half=40 / 4, half_wet=1 / (3 / 40 + 1 / .6))
    say("contactor", ops=2 * 365 * 20)
    # trays in the dry hall: hours of entry and exit are invented and say nothing of a real process
    trays = {"T1": (8, 11), "T2": (9, 13), "T3": (11, 15), "T4": (12, 16), "T5": (13, 18), "T6": (15, 19),
             "T7": (16, 20), "T8": (18, 22)}
    inside = [k for k, (a, b) in trays.items() if a < 17 and b > 14]
    naive = [k for k, (a, b) in trays.items() if 14 <= a < 17]
    say("excursion", inside="+".join(inside), entered="+".join(naive), cells=250 * len(inside), missed=250 * (len(inside) - len(naive)))


# ------------------------------------------------------------ worked, project, exercises
def worked() -> None:
    """One container of the later order, then a repeater station with 16 cells of
    100 Ah in series (not Plant P)."""
    eta = math.sqrt(.86)
    box = N_BOX * E_CELL / 1000
    say("one box", nominal=box, window=.8 * box, out=.8 * box * eta, back=.8 * box / eta, crate=2.5 / box,
        hours=.8 * box * eta / 2.5, year5=.9 * .8 * box * eta)
    q, extra = 100.0, 10.0
    say("station", ah_day=extra * 24 / 1000, bleed=.05 * 4, net=(extra * 24 / 1000 - .05 * 4),
        month=(extra * .024 - .2) * 30, limit_ma=1000 * .05 * 4 / 24)
    say("station step", ah=8 * .024 * 30, points=8 * .024 * 30 / q * 100, usable=80 - 8 * .024 * 30 / q * 100)


def project() -> None:
    read, ma, days = 1.05, 26.0, 5        # mV as recorded; rounded leak for the wait
    lim = LIMIT * days / DAYS
    say("BM rest", healthy=drop(OK_MA, days), k=read / days, limit=lim, z=(read - drop(OK_MA, days)) / SIG,
        leak=read / drop(1.0, days), u=SIG / drop(1.0, days), miss=float(stats.norm.cdf((lim - drop(27, days)) / SIG)))
    e = read / drop(1.0, days) - OK_MA
    say("BM lot", limit=LIMIT / DAYS, k_healthy=drop(OK_MA, days) / days)

    def alarm(ma):
        return next(k for k in range(1, 900) if gap_mv(net(ma - OK_MA) * k, .1) >= 30)
    say("BM balance", extra=e, need_h=e * .024 / BLEED_A, net=net(e), alarm=alarm(e + OK_MA),
        early=alarm(29.0), late=alarm(23.0), points30=soc_from_gap(30.0))
    say("BM wait", days=45, ok=30 - points(OK_MA, 45), bad=30 - points(ma, 45), mv=1000 * float(
        st.ocv(.30 - points(OK_MA, 45) / 100) - st.ocv(.30 - points(ma, 45) / 100)),
        bms=30 - points(OK_MA + 50, 45), bad_bms=30 - points(ma + 50, 45))
    say("BM setting", highest=55 - 3 - 7 * .4, trip50=50 + 3 + 7 * .4)
    r = list(dict.fromkeys(k // N_RACK + 1 for k in range(LOT)))      # first lot of the later order
    say("BM racks", n=len(r), first=f"C9-R{r[0]:02d}", last=f"C9-R{r[-1]:02d}", all=RACKS)


def exercises() -> None:
    say("x leak", ah=20 * .024 * 10, points=points(20, 10), mv=drop(20, 10))
    say("x points", ma=.02 * 280 * 1000 / (24 * 30))
    say("x days", sep=(drop(25, 5) - drop(11, 5)) / SIG, k=drop(25, 5) / 5)
    say("x weld", w=161 ** 2 * 45e-6, year=161 ** 2 * 45e-6 / 1000 * 1000)
    say("x rack", v=384 * 3.2, hi=384 * 3.6, kwh=384 * E_CELL)
    say("x sensor", high=60 - 2 - 1 - 5 * .4)
    say("x drain", days=.2 * 280 * 1000 / 24 / (15 + 40))
    say("x age", four=100 * float(st.calendar_fade(4 / 12, 25, .3)), sixteen=100 * float(st.calendar_fade(16 / 12, 25, .3)))
    say("x hide", hours=6 * .024 / .15, limit=1000 * .15 * 3 / 24)
    say("x gap", rate=(30 * .024 - .2) / Q * 100, days=10 / ((30 * .024 - .2) / Q * 100))
    say("x soc", mid=3 / 1.0, floor=3 / (float(st.ocv_slope(.1)) * 10), days=(4 - 3 / (float(st.ocv_slope(.1)) * 10)) / (.03 * 24 / Q * 100))
    say("x others", mean=2 / 1000 * 4000, none=math.exp(-8), left=8 - 3)
    say("x zero", n=math.log(.05) / math.log(.98), ten=1 - .05 ** .1)
    say("x spare", p1=float(stats.poisson.cdf(1, .8)), p2=float(stats.poisson.cdf(2, .8)))
    say("x replace", days=.12 * Q / .2)
    say("x energy", usable=.8 * 5.02 * .927, two=2 * .8 * 5.02 * .927, crate=2.5 / 5.02)
    say("x seat", worst=(1.0))
    s = np.array([.42, .47, .44, .45, .71, .43, .46, .40, .45])
    m = float(np.median(s))
    d = float(np.median(np.abs(s - m)))
    say("x robust", median=m, mad=d, z=(.71 - m) / (1.4826 * d), sd=float(s.std(ddof=1)), plain=(.71 - float(s.mean())) / float(s.std(ddof=1)))
    say("x capacity", floor=100 * (.9 - .8 / .96), mv=gap_mv(10 - 100 * (.9 - .8 / .96), .1))


def main() -> None:
    OUT.clear()
    for fn in (address, meeting, rest, lot_lines, receiving, matching, welds, sensors, settings, age, waiting, site,
               weak, logs, hide, trend, soc_error, trace, others, replace, paper, years, simulator, small_print,
               worked, project, exercises):
        OUT.append(f"# {fn.__name__}")
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
