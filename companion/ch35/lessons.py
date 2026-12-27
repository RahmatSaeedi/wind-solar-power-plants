"""Chapter 35 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet CM-001.

    python -m companion.ch35.lessons

Writes expected/lessons.txt and diagrams/data/ch35-r-*.csv. The first-draft
programs stay as they were (chapter 59 and appendix X use their results).
Corrected here:
- the optical budget belongs to a span between two switches. The first draft
  put a whole ring of switches on one passive loop (10.8 dB against 10 dB);
- ring lengths follow the trenches of chapters 18 and 24, straight and by road;
- ten PV inverters; the battery is counted apart (alternative plan only);
- a byte on the serial line takes 11 bits, not 8;
- a shared stretch of trench and the unit's own switch are added to the
  availability of a ring (neither has a second path);
- the solar ring needs a new trench under the village road;
- a buffer holds the slow points as well as the fast ones;
- raw values are stored in the two classes of chapter 34;
- after a lost link the rule of chapter 20 holds (one hour, cap never rises).
Teaching values A-393 to A-400. All data are synthetic; nothing here opens a
network connection.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch35 import sources as src
from companion.ch35.common import DATA, EXPECTED
from plantp import datapack, scada as sc

OUT: list[str] = []
ROAD = 21.0 / 13.3                     # cable along the roads / straight (ch 24)
T = {i + 1: tuple(p) for i, p in enumerate(src.TURBINES)}
S = src.SUBSTATION
RING_A = [S, T[7], T[3], T[2], T[1], T[4], T[5], T[9], T[8], S]
RING_B = [S, T[10], T[11], T[12], T[6], T[5], T[9], T[8], S]   # last 4: spare fibre
BLOCKS = [(7235., 3065. - 170 * k) for k in range(5)]
BLOCKS += [(7965., 3065. - 170 * k) for k in range(4, -1, -1)]
RING_PV = [S, *BLOCKS, S]
PV_BEND = (8120., 3250.)               # corner of feeder PVF3 (ch 18): way back to S
FIBRE, SPLICE, CONN, MARGIN, OPTIC = 0.35, 0.1, 0.5, 3.0, 10.0       # dB
DRUM = 2.0                             # km of fibre on one drum
TAGS = [("turbines", 12, 600), ("inverters", 10, 250), ("met", 2, 40),
        ("substation", 30, 150)]
BATTERY = ("battery", 8, 1200)
GWH = 295.14


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(
        f"{k}={v:.6g}" if isinstance(v, (int, float, np.floating, np.integer)) else f"{k}={v}"
        for k, v in kw.items()))


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(f"{x:.6g}" for x in r) + "\n")


def spans(ring) -> list[float]:
    return [math.dist(a, b) / 1000 for a, b in zip(ring, ring[1:])]


def pv_spans() -> list[float]:
    """The last span follows the trench of PVF3, not that of PVF2."""
    last = (math.dist(BLOCKS[-1], PV_BEND) + math.dist(PV_BEND, S)) / 1000
    return spans(RING_PV)[:-1] + [last]


def bypass(turbine: int) -> tuple[float, int, float]:
    """(km by road, splices, dB) when an optical switch joins the two spans
    beside a dead turbine: 2 more connectors and 1.5 dB."""
    sides = {}
    for r in (RING_A, RING_B[:5]):
        d = spans(r)
        for i, p in enumerate(r[1:-1] if r is RING_A else r[1:], 1):
            t = next(k for k, v in T.items() if v == p)
            back, passed = (d[i], 0) if i < len(d) else (sum(spans(RING_B)[4:]), 3)
            sides[t] = (d[i - 1] + back, passed)
    km, passed = sides[turbine][0] * ROAD, sides[turbine][1]
    n, db = optical(km, passed, 6)
    return km, n, db + 1.5


def splices(km: float, passed: int) -> int:
    """One joint for every further drum, two at every turbine passed."""
    return math.ceil(km / DRUM) - 1 + 2 * passed


def optical(km: float, passed: int = 0, conn: int = 4) -> tuple[int, float]:
    n = splices(km, passed)
    return n, km * FIBRE + n * SPLICE + conn * CONN + MARGIN


# ---- A -------------------------------------------------------------------
def fibre() -> None:
    a, b, pv = spans(RING_A), spans(RING_B), pv_spans()
    tail = sum(b[4:])                                    # T06 to the substation
    say("decibel", half=10 * math.log10(2), ten=10., db35=10 ** -.35)
    for name, r in (("ring A", a), ("ring B", b), ("ring PV", pv)):
        say(name, straight=sum(r), road=sum(r) * ROAD, longest=max(r))
    say("ring B parts", string3=sum(b[:4]), close=b[4], spare=sum(b[5:]), tail=tail)
    new = [a[4], b[4], pv[5]]
    say("new trench", a=new[0], b=new[1], pv=new[2], all=sum(new), road=sum(new) * ROAD, pv_road=new[2] * ROAD)
    say("short links in the solar field", km=2 * .17 + math.dist(BLOCKS[-1], PV_BEND) / 1000)
    say("trench shared by both turbine rings", km=sum(b[5:]))
    for name, km, passed in (("last span of string 3", b[0], 0), ("T06 to substation", tail, 3)):
        for tag, f in (("straight", 1), ("road", ROAD)):
            n, db = optical(km * f, passed)
            say(f"span {name} {tag}", km=km * f, splices=n, fibre=km * f * FIBRE, db=db)
    for tag, f in (("straight", 1), ("road", ROAD)):
        n, db = optical(sum(a) * f, 8)
        say(f"ring A as one passive loop {tag}", km=sum(a) * f, splices=n, db=db)
    for k in range(1, 13):
        km, n, db = bypass(k)
        say(f"bypass of T{k:02d}", km=km, splices=n, db=db)
    say("return, glass twice as lossy", db=optical(tail * ROAD, 3)[1] + tail * ROAD * FIBRE)
    say("farthest turbine by its string", km=sum(spans([S, T[10], T[11], T[12], T[6]])),
        road=sum(spans([S, T[10], T[11], T[12], T[6]])) * ROAD)


OWN_SWITCH = src.AVAIL["switch_mttr_h"] / (src.AVAIL["switch_mtbf_h"] + src.AVAIL["switch_mttr_h"])
YEAR = 8760 * 3600


def side(k: int) -> float:
    """Unavailability of k spans and the k - 1 switches between them."""
    return 1 - (1 - 24 / 150_024) ** k * (1 - OWN_SWITCH) ** (k - 1)


def ring() -> None:
    u = 24 / 150_024
    a1 = 1 - u
    say("one link", a=a1, hours=8760 * u)
    for k in range(1, 5):
        say(f"chain place {k}", hours=8760 * (1 - a1 ** k))
    worst = 0.
    for k in range(1, 9):
        w = (1 - a1 ** k) * (1 - a1 ** (9 - k)) * 8760 * 3600
        worst = max(worst, w)
    say("ring of eight, worst", seconds=worst, by_hand=(4 * u) * (5 * u) * 8760 * 3600)
    us = OWN_SWITCH
    exact = max(1 - (1 - us) * (1 - side(k) * side(9 - k)) for k in range(1, 9))
    say("own switch", u=us, seconds=us * YEAR, exact=exact * YEAR)
    shared = .01 * .1 * 24 * 3600
    say("shared 100 m", seconds=shared, total=worst + shared, factor=(worst + shared) / worst)
    say("two carriers", one=8760 * .005, two=8760 * .005 ** 2,
        shared=.1 * 8760 * .005 + 8760 * .005 ** 2)


def traffic() -> None:
    n = 0
    for name, dev, tags in TAGS:
        n += dev * tags
        say(f"tags {name}", n=dev * tags, mbit=dev * tags * 160 / 1e6)
    b = BATTERY[1] * BATTERY[2]
    say("tags", base=n, mbit=n * 160 / 1e6, battery=b, with_battery=n + b,
        mbit_battery=(n + b) * 160 / 1e6)
    say("share", edge=n * 160 / 1e8, gigabit=n * 160 / 1e9)
    for k in (1, 5, 20, 50):
        say(f"frame with {k}", bytes=66 + 20 * k, per=(66 + 20 * k) / k, eff=20 * k / (66 + 20 * k),
            mbit=n * 8 * (66 + 20 * k) / k / 1e6)
    say("burst", kb=n * 20 / 1e3, edge_ms=n * 160 / 1e8 * 1e3, wan_s=n * 160 / 2e6)
    say("grid list", kbit=60 * 25 * 8 / 4 / 1e3, share=60 * 25 * 8 / 4 / 64e3,
        interrogation=300 * 25 * 8 / 64e3)
    say("vibration files", seconds_all=12 * 50 * 8 / 100, one=50 * 8 / 100)


serial_cycle = sc.polling_cycle_serial_s


def serial() -> None:
    for rate in (9600, 19200):
        say(f"poll {rate}", one_ms=53 * 11 / rate * 1e3, each_ms=53 * 11 / rate * 1e3 + 15,
            cycle=serial_cycle(30, 8, 45, rate, 15), mean=serial_cycle(30, 8, 45, rate, 15) / 2,
            wait_share=15 / (53 * 11 / rate * 1e3 + 15), eight_bits=serial_cycle(30, 8, 45, rate, 15, 8))
    say("two lines", cycle=serial_cycle(15, 8, 45, 9600, 15))
    say("by exception", per_s=30 * 10 * 6 / 3600, polled=30 / serial_cycle(30, 8, 45, 9600, 15))


def latency() -> None:
    km = sum(spans(RING_A)) * ROAD
    hop = 1500 * 8 / 1e9 * 1e3
    say("ring message", km=km, hops=9, serial=9 * hop, light=km * 5 / 1e3, switch=9 * .01,
        net=9 * hop + km * 5 / 1e3 + 9 * .01, frame100=.12)
    say("to the grid centre", total=9 * hop + km * 5 / 1e3 + .09 + 5 + 40)
    rng = np.random.default_rng(355)
    base = 40. + rng.gamma(2., 10., 10_000)
    rt = np.where(rng.random(10_000) < .02, base + rng.uniform(100, 400, 10_000), base)
    say("round trips", mean=rt.mean(), p95=np.percentile(rt, 95), p99=np.percentile(rt, 99),
        under200=np.mean(rt < 200), slow=np.sum(rt >= 200))
    h, e = np.histogram(rt, bins=np.arange(40, 520, 20))
    csv("ch35-r-latency.csv", "ms,n", [(a + 10, x) for a, x in zip(e, h)])
    say("priority", behind=1000 * .12, first=.12)
    for r in (.023, .3, .5, .7, .9, .99):
        say(f"queue {r}", ms=r / (1 - r) * .12, frames=r / (1 - r), fixed=r / (1 - r) / 2)
    csv("ch35-r-queue.csv", "load,frames", [(100 * r, r / (1 - r)) for r in np.linspace(0, .95, 60)])


def addresses() -> None:
    zones = {"substation": 30, "turbines": 24, "inverters": 20, "control": 12, "battery": 24}
    for z, n in zones.items():
        need = math.ceil(1.5 * n)
        p = next(p for p in range(30, 0, -1) if 2 ** (32 - p) - 2 >= need)
        say(f"subnet {z}", devices=n, need=need, prefix=p, usable=2 ** (32 - p) - 2)
    base = sum(v for k, v in zones.items() if k != "battery")
    say("broadcast", devices=base, flat=(base - 1) * .5, largest=(30 - 1) * .5)


def clock() -> None:
    for k in (6, 9, 12):
        say(f"time chain {k} switches", us=.1 + .05 + k * .05 + 1.)
    for name, ppb in (("crystal", 1000.), ("oven", 10.), ("rubidium", .1)):
        say(f"holdover {name}", hours=1e-3 / (ppb * 1e-9) / 3600)
    for s in (16, 64, 1024, 3600):
        say(f"poll every {s}", ms=20e-6 * s * 1e3)
    say("millisecond at 20 ppm", s=1e-3 / 20e-6)


def radio() -> None:
    d, f = 5., 5800.
    loss = 20 * math.log10(d) + 20 * math.log10(f) + 32.44
    rx = 20 + 46 - loss - 2
    say("radio", loss=loss, rx=rx, margin=rx + 80, fresnel=17.32 * math.sqrt(2.5 * 2.5 / (5.8 * d)))


# ---- B -------------------------------------------------------------------
def meaning() -> None:
    say("register", right=1321 * .1, wrong=1321., raw=132.1 / .1)
    hi, lo = divmod(295_140, 65536)
    say("words", high=hi, low=lo, swapped=lo * 65536 + hi)
    say("int16", f_fine=32767 * .001, f_ok=32767 * .01, wrapped=(50_000 - 65_536) * .001,
        half_step_mw=.005 / (.04 * 50) * 110)
    day = GWH * 1000 / 365
    say("counter", day=day, wrap=32767 / day, years32=2147483647 / (day * 365),
        shown_day41=(41 * day - 65536) / 1000)
    say("counter in kWh", signed_years=(2 ** 31 - 1) / (GWH * 1e6), unsigned_years=(2 ** 32 - 1) / (GWH * 1e6),
        bits64_years=(2 ** 63 - 1) / (GWH * 1e6), mwh_signed_years=(2 ** 31 - 1) / (GWH * 1e3))
    x = GWH * 1e6 * 25
    ulp = 2. ** (math.floor(math.log2(x)) - 23)
    acc, step = np.float32(x), 100_000 / 60
    start = float(acc)
    for _ in range(600):
        acc = np.float32(acc + np.float32(step))
    say("float", total=x, step=ulp, minute=step, counted=float(acc) - start,
        lost=1 - (float(acc) - start) / 1e6)
    say("float first year", step=2. ** (math.floor(math.log2(GWH * 1e6)) - 23))
    csv("ch35-r-counter.csv", "day,true,shown",
        [(d, day * d / 1000, ((day * d + 32768) % 65536 - 32768) / 1000) for d in np.arange(0, 90.1, .25)])


POWER = [1.20, 1.15, 1.22, 1.18, 1.25, 1.17, 1.21, 1.19, 1.23, 1.16, 1.24, 1.20]   # MW, true
STALE = 3.02                             # what the screen shows for T07


def total() -> None:
    p = np.array(POWER)
    shown = p.copy()
    shown[0], shown[6] = p[0] * 1000, STALE
    good = np.delete(p, 6)
    say("total", true=p.sum(), screen=shown.sum(), scale_fixed=shown.sum() - 999 * p[0],
        eleven=good.sum(), replaced=good.sum() + good.mean(), low=1 - good.sum() / p.sum(),
        mean=good.mean())


def order() -> None:
    def wrong(gap, sigma):
        return .5 * math.erfc(gap / (sigma * 2))
    for g in (.5, 1, 2, 5):
        say(f"order gap {g} ms", ms1=wrong(g, 1), ms02=wrong(g, .2), us1=wrong(g, .001))
    rng = np.random.default_rng(351)
    gap = rng.uniform(0, 100, 50_000)
    a, b = rng.uniform(5, 200, 50_000), rng.uniform(5, 200, 50_000)
    say("stamped on arrival", wrong=np.mean(gap + b < a), by_hand=stamp_by_hand())


def stamp_by_hand() -> float:
    """P(a - b > gap): a, b uniform over a width w = 195, gap uniform to 100."""
    w = 195.
    g = np.linspace(0, 100, 20001)
    return float(np.mean((w - g) ** 2 / (2 * w * w)))


def trace() -> None:
    hops = [100., 20., .1, 50., 1000., 1000.]
    say("trace", worst=sum(hops), age=sum(hops) - 100, pushed=sum(hops) + 1000, typical=sum(hops[:4]) + 1000, road=sum(hops[:4]))
    say("interoperability", pairs=6 * 5 // 2 * 12, profile=72, ten=10 * 9 // 2 * 12, ten_profile=120)


def deadband() -> None:
    rng = np.random.default_rng(354)
    t = np.arange(3600)
    temp = 70 + 5 * np.sin(2 * np.pi * t / 3600) + rng.normal(0, .15, t.size)
    for db in (.14, .7, 1.4):
        sent, last, err, keep = 0, None, 0., []
        for k, v in enumerate(temp):
            if last is None or abs(v - last) > db:
                sent, last = sent + 1, v
                keep.append((k, v))
            err = max(err, abs(v - last))
        say(f"dead band {db} K", sent=sent, err=err)
        if db == 1.4:
            step = []
            for (k, v), (k2, _) in zip(keep, keep[1:] + [(3599, 0)]):
                step += [(k / 60, v), (k2 / 60, v)]
            csv("ch35-r-deadband.csv", "min,sent", step)
    csv("ch35-r-temp.csv", "min,true", [(k / 60, temp[k]) for k in range(0, 3600, 12)])
    say("alias", seen=abs(.08 - .1), period=1 / .02, true_period=1 / .08)


# ---- C -------------------------------------------------------------------
def alarms() -> None:
    rng = np.random.default_rng(352)
    t = np.arange(3600)
    temp = 79. + 1.5 * np.sin(2 * np.pi * t / 1800) + rng.normal(0, .6, t.size)
    for name, band, delay in (("raw", 0, 1), ("band", 1., 1), ("delay", 0, 10), ("both", 1., 10)):
        st = sc.alarm_states(temp, 80., band, delay)
        say(f"alarms {name}", n=sc.transitions(st))
        if name in ("raw", "both"):
            csv(f"ch35-r-chatter-{name}.csv", "min,on", [(k / 60, int(st[k])) for k in range(300, 721)])
    csv("ch35-r-chatter.csv", "min,temp", [(k / 60, temp[k]) for k in range(300, 721, 2)])
    boxes, units, trafo, feeder = 4 * 21, 4 * 10, 4 * 2, 3
    n = boxes + units + trafo + feeder
    say("flood", boxes=boxes, inverters=units, transformers=trafo, feeder=feeder, all=n, left=feeder + 1,
        minutes=n * .5, minutes_left=(feeder + 1) * .5)
    say("priorities", before=800 / 2000, after=120 / 1600)


def report() -> None:
    rng = np.random.default_rng(356)
    m = np.arange(1440)
    p = np.clip(np.sin(np.pi * (m - 360) / 780), 0, None) * 47.5      # solar part, MW
    for s in rng.integers(420, 1080, 14):
        p[s:s + int(rng.integers(5, 21))] *= .4
    p[695:712] *= .4
    true = p.sum() / 60
    gap = p.copy()
    gap[690:720] = np.nan
    ok = ~np.isnan(gap)
    line = np.interp(m, m[ok], gap[ok])
    say("report", true=true, skipped=np.nansum(gap) / 60, line=line.sum() / 60,
        over=line.sum() / 60 - true, cover=1 - 30 / 1440, day_cover=1 - 30 / 780)
    say("completeness", fleet=(22 * .9996 + 0 * .2) / 22, one_dead=21 / 22)
    csv("ch35-r-gap.csv", "h,true,line", [(k / 60, p[k], line[k]) for k in range(660, 751)])
    say("frozen T07", extra=(STALE - 1.2) * 8, shown=STALE * 8, true=1.2 * 8)
    say("rows", raw=500 * 31 * 86400, ten=500 * 31 * 144, ratio=600)
    say("trend", per=86400 // 800, seen=5 / 108)


def store() -> None:
    n = sum(d * k for _, d, k in TAGS) + 222
    fast = 2222
    raw = sc.retention_gb(fast, 1, 1) + sc.retention_gb(n - fast, 10, 1)
    say("raw year", points=n, fast=sc.retention_gb(fast, 1, 1), slow=sc.retention_gb(n - fast, 10, 1),
        gb=raw, all_seconds=sc.retention_gb(n, 1, 1))
    two = .1 * raw * 2
    m1 = sc.retention_gb(3 * n, 60, 25)
    ev = 2000 * 200 * 365 * 25 / 1e9
    say("disk", raw2=two, minute=m1, events=ev, total=two + m1 + ev, share=m1 / (two + m1 + ev),
        ten=m1 / 10, raw25=.1 * raw * 25)
    plan = two + m1 / 5 + m1 / 10 + ev
    say("disk of the plan", minute5=m1 / 5, total=plan, bought=plan * 2 / .7, without_minute=plan - m1 / 5)
    quick, slow = 2000 * 86400 * 20 / 1e9, 12_280 * 8640 * 20 / 1e9
    day = quick + slow
    say("back-fill", fast=quick, slow=slow, gb=day, three=3 * day, full=day * 8e9 / 1e8 / 60, tenth=day * 8e9 / 1e7 / 60)
    say("restore", daily=.5 * 12, hourly=.5 * .5)


def heal() -> None:
    for s in (.02, .2, 2., 30.):
        say(f"heal {s} s", beats=s, fallback=s >= 3, stale_cycles=s / .1)
    say("old server", refused=3 + 2)


def link_lost() -> None:
    """Cap falls from 100 to 60 at 10 MW/min; the link dies after 1 min."""
    say("link lost", last_step=100 - 10, wanted=60, steps=90 - 60, target=0, schedule=95 - 60, zero=-60)
    say("trip", comms=.4 + .05 + .2 + .8, start=.4 + .05 + .2 + .5, ramp=20 / 10 * 60,
        total=.4 + .05 + .2 + .5 + 120 + .8)


def acceptance() -> None:
    n = 14_502
    for p in (.01, .005, .001):
        say(f"sample {p}", n=math.ceil(math.log(.05) / math.log(1 - p)))
    say("miss", ten=.99 ** 10, hundred=.99 ** 100, n299=.99 ** 299)
    full = 222 + 500
    k = full + 299
    say("site test", points=n, all_days=n * 4 / 60 / 2 / 8, plan=k, plan_days=k * 4 / 60 / 2 / 8,
        repair=.08 * k * 14 / 60 / 2 / 8)


# ---- D -------------------------------------------------------------------
LIMITS = {"PLP-SUB-01.PocVoltage": ("kV", 0., 150.), "PLP-WTG-01.ActivePower": ("MW", -.5, 5.5),
          "PLP-WTG-07.ActivePower": ("MW", -.5, 5.5), "PLP-TRF-01.OilTemp": ("C", -20., 120.),
          "PLP-MET-01.WindSpeed": ("m/s", 0., 60.)}
QUALITY = {"good", "bad", "uncertain", "substituted"}


# [start: check]
def reasons(rec, last):
    """Why a record is refused; an empty list means accepted."""
    if set(rec) != {"tag", "value", "unit", "quality", "t"}:
        return ["fields"]
    if rec["tag"] not in LIMITS:
        return ["tag"]
    out = []
    if rec["unit"] != LIMITS[rec["tag"]][0]:
        out.append("unit")
    if not isinstance(rec["value"], (int, float)):
        out.append("value")
    if rec["quality"] not in QUALITY:
        out.append("quality")
    if rec["t"] <= last.get(rec["tag"], -1):
        out.append("time")
    return out
# [end: check]


# [start: suspect]
def suspect(rec, now):
    """Signs that an accepted number is not to be trusted."""
    low, high = LIMITS[rec["tag"]][1:]
    out = []
    if not low <= rec["value"] <= high:
        out.append("range")
    if now - rec["t"] > 10:
        out.append("age")
    return out
# [end: suspect]


CURVE = datapack.load_power_curve()


def power(v: float) -> float:
    """MW of one turbine at the wind speed v (curve of the data pack)."""
    return float(np.interp(v, CURVE.iloc[:, 0], CURVE.iloc[:, 1])) / 1000


def wind(k: float) -> float:
    """True wind of the ten synthetic minutes: steady, then falling."""
    return 8.52 if k <= 420 else 8.52 - (8.52 - 6.32) * (k - 420) / 179


def flow() -> tuple[list, list]:
    """Ten synthetic minutes with planted faults: (accepted, refused)."""
    rng = np.random.default_rng(35)
    recs = []
    for k in range(600):
        v = {"PLP-SUB-01.PocVoltage": 132 + rng.normal(0, .2),
             "PLP-WTG-01.ActivePower": power(wind(k)) + rng.normal(0, .03),
             "PLP-WTG-07.ActivePower": power(wind(k)) + rng.normal(0, .03),
             "PLP-TRF-01.OilTemp": 70 + k / 30 + rng.normal(0, .3),
             "PLP-MET-01.WindSpeed": wind(k) + rng.normal(0, .1)}
        if k >= 300:
            v["PLP-WTG-01.ActivePower"] *= 1000            # kW with the label MW
        if k == 420:
            v["PLP-WTG-07.ActivePower"] = STALE
        for tag, x in v.items():
            if tag == "PLP-WTG-07.ActivePower" and k > 420:
                continue                                   # no message any more
            q = "bad" if tag == "PLP-MET-01.WindSpeed" and 200 <= k < 230 else "good"
            recs.append(dict(tag=tag, value=float(x), unit=LIMITS[tag][0], quality=q, t=k))
    recs.insert(1000, dict(tag="plp-sub-01.pocvoltage", value=132., unit="kV", quality="good", t=200))
    recs.insert(2000, dict(tag="PLP-SUB-01.PocVoltage", value=132., unit="kV", quality="good", t=100))
    recs.insert(2500, dict(tag="PLP-TRF-01.OilTemp", value="hot", unit="C", quality="good", t=1000))
    ok, no, last = [], [], {}
    for r in recs:
        why = reasons(r, last)
        if why:
            no.append((r["tag"], why))
        else:
            last[r["tag"]] = r["t"]
            ok.append(r)
    return ok, no


def lab() -> None:
    ok, no = flow()
    say("lab flow", made=len(ok) + len(no), kept=len(ok), refused=len(no),
        why=" ".join(w for _, ws in no for w in ws))
    for tag, (_, lo, hi) in LIMITS.items():
        rs = [r for r in ok if r["tag"] == tag]
        say(f"lab {tag}", last=rs[-1]["value"], age=599 - rs[-1]["t"], old=sc.stale([r["t"] for r in rs], 599, 10),
            signs="+".join(suspect(rs[-1], 599)) or "none", scale=sc.scaling_suspect(rs[-1]["value"], lo, hi), bad=sum(r["quality"] != "good" for r in rs))
    say("lab curve", at420=power(wind(420)), at599=power(wind(599)), wind420=wind(420), wind599=wind(599),
        first=power(wind(0)))
    temps = [r["value"] for r in ok if r["tag"] == "PLP-TRF-01.OilTemp"]
    st = sc.alarm_states(temps, 85., 1., 5)
    say("lab alarm", at=st.index(True), first_above=next(k for k, x in enumerate(temps) if x > 85),
        n=sc.transitions(st), n_raw=sc.transitions(sc.alarm_states(temps, 85., 0, 1)))
    for i, tag in enumerate(("PLP-WTG-01.ActivePower", "PLP-WTG-07.ActivePower"), 1):
        csv(f"ch35-r-lab{i}.csv", "s,mw", [(r["t"], r["value"]) for r in ok if r["tag"] == tag][::3])
    csv("ch35-r-lab3.csv", "s,mw", [(k, power(wind(k))) for k in range(420, 600, 3)])


# ---- E, F, K -------------------------------------------------------------
def fire() -> None:
    year = 365 * 86400
    for per, k in ((10, 1), (10, 2), (10, 3), (2, 3)):
        say(f"beat {per} s, {k} missed", found=per * k, false=year / per * .001 ** k)
    say("fire clock", minutes=30 * 12 / 60)


def assets() -> None:
    say("requests", raw=sc.transitions(sc.alarm_states(
        79. + 1.5 * np.sin(2 * np.pi * np.arange(3600) / 1800)
        + np.random.default_rng(352).normal(0, .6, 3600), 80., 0., 1)))
    say("queue", messages=40 * 72, repeated=78, share=78 / (40 * 72))
    say("gearbox", place=42_000, before=20_000, here=42_000 - 27_000, own=20_000 + 42_000 - 27_000)
    say("long day", hours=25, share=1 / 24)


def factory() -> None:
    dev = {"ring switch": 14, "PV switch": 10, "substation": 6, "firewall": 2, "RTU": 1, "server": 2,
           "historian": 1, "time": 2}
    n, sp = sum(dev.values()), len(spans(RING_A)) + 5 + len(spans(RING_PV))
    say("devices", n=n, spans=sp, hours=n * 1. + sp * .25 + 2)
    for name, k, h in (("switch", 24, 300_000), ("server", 2, 50_000), ("RTU", 1, 150_000), ("optic", 70, 500_000)):
        lam = k * 1008 / h
        s = 0
        while sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(s + 1)) < .95:
            s += 1
        say(f"spare {name}", expected=lam, stock=s, none_short=1 - math.exp(-lam))


def main() -> None:
    for f in (fibre, ring, traffic, serial, latency, addresses, clock, radio, meaning, total, order, trace,
              deadband, alarms, report, store, heal, link_lost, acceptance, lab, fire, assets, factory):
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
