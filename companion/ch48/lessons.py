"""Chapter 48 (rewrite of 2026-12): the numbers of the lessons, worked
examples, project sheet and exercises, and the data of the new figures.

    python -m companion.ch48.lessons

Writes expected/lessons.txt and diagrams/data/ch48-r-*.csv. All data are
synthetic teaching values; ranges, counts and budgets come from chapters 34
to 37. The programs only compare lists that somebody hands over; nothing
here reads a network.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import math

import numpy as np

from companion.ch48.common import EXPECTED, csv
from plantp import datapack, hwmfg

LO, HI = -10.0, 120.0            # MW at 4 and 20 mA (chapter 34)
SPAN = HI - LO
YEAR = 295.14                    # GWh a year at the connection point (ch 15)
PRICE = 70.0                     # u/MWh, teaching price
COS120 = math.cos(math.radians(120))
OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def rss(*terms: float) -> float:
    return math.sqrt(sum(t * t for t in terms))


def loop_ma(value: float, lo: float = LO, hi: float = HI) -> float:
    return 4 + 16 * (value - lo) / (hi - lo)


def shown(ma: float, lo: float, hi: float) -> float:
    """What a card set to lo..hi makes of a loop current."""
    return lo + (ma - 4) / 16 * (hi - lo)


# the technician typed 0, saw 101.5, then lowered the top until 100.0 appeared
WRONG_HI = 100.0 / ((loop_ma(100.0) - 4) / 16)
WRONG = (0.0, WRONG_HI)


# ------------------------------------------------------------ A one number
def scene() -> None:
    i = loop_ma(100.0)
    say("scene", ma=i, first=shown(i, 0, 120), hi=WRONG_HI, now=shown(i, *WRONG))
    n = loop_ma(-0.5)
    say("night", ma=n, shown=shown(n, *WRONG))
    slope, zero = WRONG_HI / SPAN, shown(loop_ma(0.0), *WRONG)
    say("line", slope=slope, zero=zero)
    year = slope * YEAR + zero * 8.76
    say("year", mean=YEAR / 8.76, mean_shown=slope * YEAR / 8.76 + zero, gwh=year, over=100 * (year / YEAR - 1))


def stations() -> None:
    p = 100.0
    say("fault ct", shown=p / 3)
    say("fault transducer", shown=p + .005 * SPAN)
    v_need, r_loop, v_sup = 12.0, 250 + 600.0, 24.0
    top = (v_sup - v_need) / r_loop * 1000
    say("fault cable", ma=top, shown=shown(top, LO, HI))
    say("fault card", shown=shown(loop_ma(p), *WRONG))
    say("fault unit", shown=p * 1000)
    say("fault tag", shown=p - .49)


def scale() -> None:
    for ma in (4.0, 12.0, 20.0):
        say(f"card {ma:.0f} mA", right=shown(ma, LO, HI), scene=shown(ma, *WRONG), studio=shown(ma, -10, 110))
    say("card limit", mw=.001 * 21 / 16 * SPAN)
    csv("ch48-r-lines.csv", "ma,right,scene,studio",
        [(m, round(shown(m, LO, HI), 3), round(shown(m, *WRONG), 3), round(shown(m, -10, 110), 3))
         for m in np.arange(4, 20.01, .5)])


TURBINES, PV = 12, 10            # units; points inside each are assumptions
IN_WTG, IN_PV, PANEL, ANALOG = 48, 36, 222, 54


def points() -> None:
    wtg, pv = TURBINES * IN_WTG, PV * IN_PV
    seen = {"turbines": (wtg, wtg), "inverters": (pv, pv - 20), "panels": (PANEL, PANEL - 9)}
    n, d = sum(a for a, _ in seen.values()), sum(b for _, b in seen.values())
    say("points", turbines=wtg, inverters=pv, panels=PANEL, all=n, seen=d, left=n - d, share=100 * d / n,
        inv=100 * (pv - 20) / pv, pan=100 * (PANEL - 9) / PANEL)
    say("three points", injections=3 * ANALOG, hours=5 * ANALOG / 60, base_with_battery=74 + 197 + 48)


# ------------------------------------------------------------ B certificate
def budgets() -> None:
    say("coins", mean_square=float(np.mean([(a + b) ** 2 for a, b in itertools.product((-1, 1), repeat=2)])))
    b = hwmfg.error_budget(dict(acc_rdg=1.5, tc_rdg=.04, t_ref=20, drift_rdg_yr=.5, nl_fs=.2), 45, 2, 1000, 2000)
    say("pyranometer", **{k: float(v) for k, v in b["terms"].items()}, rss=b["rss"], worst=b["worst"])
    card = .001 * 21 / 16 * SPAN
    lim = (.2, .2, .2, card)
    say("power chain", card=card, rss=rss(*lim), worst=sum(lim), expanded=2 * rss(*lim) / math.sqrt(3),
        no_card=2 * rss(.2, .2, .2) / math.sqrt(3))
    say("same sign", four=4 * 10.0, rss=rss(10, 10, 10, 10))


HIST = [(1, .06), (2, .10), (3, .14)]   # found errors of PT-0718, % of span, never adjusted
LIM, U_CAL = .20, .05


def interval() -> None:
    slope = (HIST[-1][1] - HIST[0][1]) / 2
    e0 = HIST[0][1] - slope
    say("family", worst=.05 + 2 * .02, years=(LIM - U_CAL - .02) / .09)
    say("own", slope=slope, e0=e0, years=(LIM - U_CAL - e0) / slope)
    say("bare", years=(LIM - e0) / slope)
    csv("ch48-r-drift.csv", "year,own,family", [(y, round(e0 + slope * y, 4), round(.02 + .09 * y, 4))
                                               for y in np.arange(0, 4.51, .25)])


def asfound() -> None:
    e, lim, t0, t1 = 2.8, 1.5, dt.date(2025, 6, 1), dt.date(2027, 6, 1)
    n = (t1 - t0).days
    day = lim / e * n
    say("as found", days=n, out=day, left=n - day, date=t0 + dt.timedelta(math.ceil(day)), mean=(e + lim) / 2)
    say("step", days=n)
    say("pr", end=.820 / 1.028, mean=.820 / 1.0215, need=.80 * 1.028)
    u = rss(.10, .25, .45)
    say("lab chain", u=u, expanded=2 * u, ratio=lim / (2 * u))
    rng = np.random.default_rng(48)
    d = np.arange(0, n + 1, 30)
    lin = e * d / n + rng.normal(0, .12, len(d))
    stp = np.where(d >= 480, e, 0) + rng.normal(0, .12, len(d))
    csv("ch48-r-asfound.csv", "day,linear,step", [(a, round(b, 3), round(c, 3)) for a, b, c in zip(d, lin, stp)])


# ------------------------------------------------------------ C meters
LOW_LOAD = [(5, .46, .4), (20, .18, .2), (100, .12, .2)]   # load %, found error %, limit % (teaching)


def metering() -> None:
    r, w = hwmfg.chain_error(.2, .2, .2)
    say("chain", rss=r, worst=w, gwh=YEAR * r / 100, ku=YEAR * r / 100 * PRICE, worst_ku=YEAR * w / 100 * PRICE)
    say("one better", meter=hwmfg.chain_error(.2, .2, .1)[0], all=hwmfg.chain_error(.1, .1, .1)[0])
    for load, err, limit in LOW_LOAD:
        say(f"meter at {load} %", err=err, limit=limit, ok=abs(err) <= limit)


NOISE, DRIFT, START = .05, .0112, 30    # % a day pair difference


def false_alarms(years: int = 4000, seed: int = 5) -> float:
    """Share of years in which two healthy meters cross three deviations at least once, up or down."""
    x = np.random.default_rng(seed).normal(0, NOISE, (years, 365))
    base = x[:, :START].mean(axis=1, keepdims=True)
    c = np.cumsum(np.hstack([np.zeros((years, 1)), x[:, START:]]), axis=1)
    week = (c[:, 7:] - c[:, :-7]) / 7 - base
    return float((abs(week) > 3 * rss(NOISE / math.sqrt(START), NOISE / math.sqrt(7))).any(axis=1).mean())


def checkmeter() -> None:
    for name, n in (("shared", 2), ("separate", 6), ("shared voltage", 4)):
        say(f"pair {name}", usual=.2 * math.sqrt(n), proof=.2 * n, limit_day=START + .2 * n / DRIFT)
    sd = rss(NOISE / math.sqrt(START), NOISE / math.sqrt(7))
    say("week", mean7=NOISE / math.sqrt(7), base=NOISE / math.sqrt(START), three=3 * sd,
        day=START + 3 + 3 * sd / DRIFT)
    say("false alarm", share_of_years=false_alarms())
    rng = np.random.default_rng(2)
    d = np.arange(1, 76)
    x = rng.normal(0, NOISE, len(d)) + DRIFT * np.clip(d - START, 0, None)
    base = x[:START].mean()
    week = np.array([x[max(0, k - 6):k + 1].mean() for k in range(len(d))])
    hit = next(int(d[k]) for k in range(START, len(d)) if week[k] - base > 3 * sd)
    say("simulated", hit=hit, base_mean=float(base))
    csv("ch48-r-meters.csv", "day,diff,week", [(int(a), round(b, 4), round(c, 4)) for a, b, c in zip(d, x, week)])


def ct() -> None:
    phi = math.acos(.95)
    cos = math.cos
    say("reversed", ratio=(1 + 1 - 1) / 3)
    say("swapped", ratio=(cos(phi) + cos(phi + math.radians(120)) + cos(phi - math.radians(120))) / 3 / cos(phi))
    say("cyclic", ratio=cos(phi + math.radians(120)) / cos(phi), other=cos(phi - math.radians(120)) / cos(phi))
    day = YEAR * 1000 / 365
    say("day", mwh=day, shown=day / 3, lost=2 * day / 3, ku=2 * day / 3 * PRICE / 1000)


def profile() -> None:
    reg, prof, n, miss = 24064.9, 23999.0, 2976, 6
    say("profile", gap=reg - prof, share=100 * (reg - prof) / reg, each=(reg - prof) / miss,
        mw=(reg - prof) / miss * 4, full=100 * (n - miss) / n, mean=prof / (n - miss))
    say("top", quarter=100 / 4)


# ------------------------------------------------------------ D panel
def power() -> None:
    i = 465 / 24
    say("supply", amps=i)
    for n, a in ((2, 10), (3, 10), (2, 20)):
        say(f"units {n}x{a}", all=n * a, one_lost=(n - 1) * a, ok=(n - 1) * a >= i)
    lam = .05
    seen, blind = 2 * lam * lam * 3 / 365, 2 * lam * lam * .5
    say("silent", alarmed=seen, inspected=blind, ratio=blind / seen)


def cabinet() -> None:
    own = 120 / (5.5 * 2.7)
    h = datapack.load_hourly()
    air, sun = h["t_air_c"].to_numpy(float), h["ghi_wm2"].to_numpy(float) / 1000
    say("cabinet", own=own, day=38 + own + 12)
    rows = []
    for name, k in (("bare", 12.0), ("shade", 3.0)):
        t = air + own + k * sun
        say(f"hours {name}", peak=float(t.max()), over50=int((t > 50).sum()), over55=int((t > 55).sum()))
        rows.append([int((t > x).sum()) for x in range(40, 63)])
    csv("ch48-r-hours.csv", "t,bare,shade", [(x, a, b) for x, a, b in zip(range(40, 63), *rows)])


def bonding() -> None:
    di = 100 / 1e-6
    say("bond slow", bolt=100 * .02, limit=100 * .1, high=100 * .21)
    say("bond fast", wire=1e-6 * 1.0 * di, braid=1e-6 * .1 * di)


# ------------------------------------------------------------ E network
def ports() -> None:
    plan = {"P1": "SW-W1", "P2": "SW-W7", "P3": "SW-W8", "P4": "SW-W14", "P5": "GW-PV", "P6": "RTU", "P7": "CLK-1",
            "P8": None}
    seen = dict(plan, P2="SW-W8", P3="SW-W7", P8="LAPTOP")
    seen.pop("P7")
    seen["P9"] = "CLK-1"
    d = hwmfg.diff_ports({("SW", k): dict(far=v) for k, v in plan.items() if v},
                         {("SW", k): dict(far=v) for k, v in seen.items() if v})
    say("ports", missing=len(d["missing"]), extra=len(d["extra"]), changed=len(d["changed"]),
        names=" ".join(k[1] for k in d["missing"] + d["extra"]))
    wired, drawn = {"SRV-1", "HMI-2", "HMI-3"}, {"SRV-1", "HMI-2", "HIST-2"}
    say("views", only_wired=" ".join(wired - drawn), only_drawn=" ".join(drawn - wired))
    copper = {"C1": (62, 3.1), "C2": (96, 1.2), "C3": (41, 4.0), "C4": (70, -.4), "C5": (55, 2.2)}
    say("copper", fail=" ".join(k for k, (m, nxt) in copper.items() if m > 90 or nxt < 0), all=len(copper))


def loss(km: float, conn: int, splices: int, per_km: float = .35) -> float:
    return per_km * km + .5 * conn + .1 * splices


def fibre() -> None:
    a, b = loss(.71, 2, 2), loss(.71, 2, 2, .22)
    say("link", e1310=a, e1550=b, over1310=1.62 - a, over1550=2.86 - b,
        v1310=hwmfg.link_check(a, 7, 1.62), v1550=hwmfg.link_check(b, 7, 2.86))
    say("light", left=100 * 10 ** (-.15), db3=100 * 10 ** (-.3), db10=100 * 10 ** -1.0)
    say("other link", e=loss(.88, 2, 4), m=1.78)


POE = {"CAM1": 12.9, "CAM2": 12.9, "PTZ": 25.5, "AP": 12.9, "CAM4": 12.9}


def refused(order, budget: float = 60.0) -> list[str]:
    used, out = 0.0, []
    for k in order:
        if used + POE[k] <= budget:
            used += POE[k]
        else:
            out.append(k)
    return out


def start() -> None:
    port = {k: 30.0 if k == "PTZ" else 15.4 for k in POE}
    say("poe", total=sum(POE.values()), port=sum(port.values()), four_cameras=4 * 15.4)
    n = [len(refused(p)) for p in itertools.permutations(POE)]
    say("poe order", ptz_last=" ".join(refused(["AP", "CAM1", "CAM2", "CAM4", "PTZ"])),
        ptz_first=" ".join(refused(["CAM1", "CAM2", "PTZ", "AP", "CAM4"])), one=n.count(1), two=n.count(2), all=len(n))
    own = {"core": 3, "clock": 15, "server": 4, "ring": 4, "gateway": 2, "historian": 2}
    need = {"core": [], "clock": [], "server": ["core"], "ring": ["core"], "gateway": ["ring"],
            "historian": ["server", "clock"]}

    def ready(k, skip=()):
        return own[k] + max([ready(j, skip) for j in need[k] if j not in skip], default=0)
    say("start", **{k: ready(k) for k in own}, early=ready("historian", ("clock",)))
    say("wrong stamps", minutes=own["clock"] - ready("historian", ("clock",)))


def clocks() -> None:
    say("order", relay=0.0, stop=10.0, stamp_late=10 + 14.8, stamp_early=10 - 14.8)
    say("utc", sun=15 * 1.0)


# ------------------------------------------------------------ F settings
UNITS = {"power": {"MW"}, "reactive": {"Mvar"}, "speed": {"m/s"}, "temp": {"degC"}, "irradiance": {"W/m2"}}


def tag_rows() -> list[dict]:
    def t(tag, kind, unit, lo, hi, al, ah, db):
        return dict(tag=tag, kind=kind, unit=unit, lo=lo, hi=hi, alarm_lo=al, alarm_hi=ah, deadband=db)
    return [t("POC.P", "power", "MW", 0, round(WRONG_HI, 2), 1, 105, .2),
            t("POC.Q", "reactive", "MW", -60, 60, -40, 40, .2),
            t("T05.WS", "speed", "km/h", 0, 50, 2, 25, .2),
            t("MET1.POA", "irradiance", "W/m2", 0, 1600, 1400, 50, 5),
            t("TX1.OIL", "temp", "degC", -40, 150, 0, 95, .5),
            t("TX1.OIL", "temp", "degC", -40, 150, 0, 95, .5)]


def tags() -> None:
    found = hwmfg.check_tags(tag_rows(), UNITS)
    say("tags", rows=len(tag_rows()), found=len(found), names=" ".join(a for a, _ in found),
        scene_passes=not any(a == "POC.P" for a, _ in found))


def registers() -> None:
    say("known value", raw=1324, kv=132.4, wrong=13.24)
    say("wind", kmh=8 * 3.6, shown_low=8 / 3.6, selftest=3.3 * 3.6)
    say("data flow", s=sum((5.0, 1.0, 2.0, 1.0, 0.0)))
    say("deadband", share=100 * .9 / 5)
    say("int16", top=32767 / 1000)


def pairs() -> None:
    say("pairs", firmware=3, driver=2, all=3 * 2, tested=4)
    say("three parts", all=3 * 2 * 2)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def digests() -> None:
    good = "POC.P lo=-10 hi=120\nTX1.OIL lo=-40 hi=150\n"
    swap = "TX1.OIL lo=-40 hi=150\nPOC.P lo=-10 hi=120\n"
    bad = "POC.P lo=0 hi=118.18\nTX1.OIL lo=-40 hi=150\n"
    canon = lambda s: "".join(sorted(s.splitlines(True)))
    say("digest", approved=digest(canon(good)), swapped=digest(swap), swapped_sorted=digest(canon(swap)),
        changed=digest(canon(bad)))


def backups() -> None:
    c, b, r = dt.date(2027, 5, 20), dt.date(2027, 2, 14), dt.date(2027, 6, 1)
    say("backup", behind=(c - b).days, today=(r - c).days)


# ------------------------------------------------------------ G release
FAULTS = ["ct", "transducer", "cable", "card", "register", "tag", "clock", "month"]
SEES = {"certificates": {"transducer"}, "three points at the panel": {"card", "register", "tag"},
        "three points from the field": {"cable", "card", "register", "tag"}, "one point at the panel": {"register", "tag"}, "known value in the register": {"register", "tag"},
        "comparison with the inverters' meters": {"ct", "cable", "register"}, "clock comparison": {"clock"},
        "count of intervals in the historian": {"month"}}


def cover() -> None:
    all_ = set(FAULTS)
    for k in range(1, len(SEES) + 1):
        good = [c for c in itertools.combinations(SEES, k) if set().union(*(SEES[t] for t in c)) == all_]
        if good:
            say("cover", tests=k, ways=len(good), first=" + ".join(good[0]))
            break
    five = set().union(*(SEES[t] for t in SEES if not t.startswith("three")))
    say("FAT", simulated=PANEL + 936, real=35 + 4, share=100 * (PANEL + 936) / (PANEL + 936 + 39))
    say("without three points", missed=" ".join(sorted(all_ - five)))


# ------------------------------------------------------------ extra lessons
def dewpoint(t: float, rh: float) -> float:
    g = math.log(rh / 100) + 17.625 * t / (243.04 + t)
    return 243.04 * g / (17.625 - g)


def extra() -> None:
    rho = .0178
    for name, m, a in (("L-102", 1800, .75), ("L-104", 2400, .5)):
        r = 2 * rho * m / a
        left = 24 - .022 * (r + 250)
        say(f"loop {name}", cable=r, before=left, after=left - 4)
    v = 24 - 12 - 4
    say("loop top", ma=v / (2 * rho * 2400 / .5 + 250) * 1000)
    td = dewpoint(30, 50)
    say("dew", point=td, wall=(14 + 2.0 + 14) / 2, inside_needed=2 * td - 14, wall_at_dew_inside=(td + 14) / 2)
    tur, pv, poc, lost, own = 193.9, 109.1, 293.4, 5.51, 2.34     # GWh, invented year; losses of ch 28
    gap = tur + pv - lost - own - poc
    u = rss(.01 * tur, .005 * pv, .0035 * poc, .1 * lost)
    say("balance", expected=tur + pv - lost - own, gap=gap, u=u)
    say("gust", chance1=.05, chance2=.1 ** 2 * 1 / 3, stops1=.2, stops2=.4)
    share = 8 / 52 / 3
    say("rotation", share=share, away=8 * share, spares=math.ceil(8 * share) + 1, yearly=8 * 8 / 52)
    say("tilt", one=math.cos(math.radians(39)) / math.cos(math.radians(40)) - 1)
    say("antenna", plain=30 - .55 * 35, low=30 - .25 * 35)


# ------------------------------------------------------------ worked, project
def worked() -> None:
    say("w level", i6=loop_ma(6, 0, 10), wrong=shown(loop_ma(6, 0, 10), 0, 8), at4=shown(4, 0, 8), at12=shown(12, 0, 8),
        at20=shown(20, 0, 8))
    say("w second", right=3.0 + 0, i=loop_ma(3, 0, 6), shown=shown(loop_ma(3, 0, 6), 1, 5), low=shown(4, 1, 5),
        high=shown(20, 1, 5))


def project() -> None:
    for g in (0, 800, 1600):
        say(f"HW inject {g}", ma=loop_ma(g, 0, 1600), shown=shown(loop_ma(g, 0, 1600), 0, 1500))
    say("HW noon", ma=loop_ma(1000, 0, 1600), shown=shown(loop_ma(1000, 0, 1600), 0, 1500), share=100 * (1500 / 1600 - 1))
    say("HW pr", shown=.79 / (1500 / 1600))
    say("HW cert", sum=.4 + 1.2, room=2.0 - 1.2, years=(2.0 - 1.2 - .4) / .3)
    say("HW supply", amps=150 / 24, sum=10, one=5)
    own = 90 / (5.5 * 1.8)
    say("HW heat", own=own, bare=40 + own + 10, shade=40 + own + 2, design=45 + own + 2)
    a, b = loss(1.3, 4, 2), loss(1.3, 4, 2, .22)
    say("HW fibre", e1310=a, e1550=b, o1310=2.8 - a, o1550=3.1 - b)
    say("HW backup", behind=(dt.date(2027, 5, 20) - dt.date(2027, 5, 12)).days)


def exercises() -> None:
    say("x cross", x=15 / 20, mw=-10 + 130 * .75)
    say("x zero", at100=shown(loop_ma(100), 0, 120), at0=shown(loop_ma(0), 0, 120))
    say("x rss", two=rss(.3, .4), three=rss(.3, .4, .1))
    say("x interval", y=(.5 - .1 - .05) / .1)
    say("x found", day=600 * 2 / 3, left=200)
    say("x chain", rss=rss(.5, .5, .5), worst=1.5, mwh=40000 * rss(.5, .5, .5) / 100)
    say("x heat", t=42 + 80 / 11 + 9, area=80 / (5.5 * (55 - 42 - 9)), shade=42 + 80 / 11 + 2)
    say("x class", now=rss(.5, .5, .2), meter=rss(.5, .5, .1), both=rss(.2, .2, .2))
    say("x strap", wire=.5e-6 * 200 / 1e-6, braid=.05e-6 * 200 / 1e-6)
    say("x fibre", e=loss(2, 4, 3), over=4.1 - loss(2, 4, 3))
    say("x low", need=.012 * 250 + 12 + .012 * 0)
    say("x pt", at4=-50, i=loop_ma(25, -50, 150))
    say("x pair", four=2 ** 4)
    say("x meter", day=20 * 24 * 2 / 3)


def main() -> None:
    OUT.clear()
    for fn in (scene, stations, scale, points, budgets, interval, asfound, metering, checkmeter, ct, profile, power,
               cabinet, bonding, ports, fibre, start, clocks, tags, registers, pairs, digests, backups, cover, extra,
               worked, project, exercises):
        OUT.append(f"# {fn.__name__}")
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
