"""Chapter 49 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

Durations, crews, rates, prices and all site records are teaching values
(A-506 to A-513) with planted faults. Design numbers come from chapters 14,
22, 24, 29 to 33, 39 and 40. The older scripts of this folder print the first
draft and are kept only because other parts of the book include their output.

Run from the project root:   python -m companion.ch49.lessons
Writes companion/ch49/expected/lessons.txt and diagrams/data/ch49-r-*.csv.
"""
from __future__ import annotations

import math
from functools import lru_cache
from statistics import fmean, stdev

import numpy as np

from companion.ch32 import lessons as l32
from companion.ch40 import lessons as l40
from companion.ch49.common import EXPECTED, csv
from plantp import construction as cn
from plantp import datapack

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def hyper0(n: int, bad: int, k: int) -> float:
    """Chance that k drawn pieces of n contain none of the bad ones."""
    return math.comb(n - bad, k) / math.comb(n, k)


# ------------------------------------------------------------ the block =PVF1-3
MODULES, TABLES, POSTS = 21 * 20 * 26, 21 * 20 * 26 // 52, 21 * 20 * 26 // 52 * 12
CREW_RATE = 4.6 * 5 * 10                     # modules a day: plan rate, five people, ten hours

# [start: block]
# package: (days, before it, crew, hold days after it)
BLOCK = {
    "WP01": (1, [], "survey", 0), "WP02": (5, ["WP01"], "earthworks", 1),
    "WP03": (6, ["WP02"], "piling", 2), "WP04": (8, ["WP03"], "tables", 1),
    "WP05": (4, ["WP02"], "earthworks", 1), "WP06": (3, ["WP05"], "electrical", 1),
    "WP07": (2, ["WP06"], "earthworks", 0), "WP08": (3, ["WP02"], "concrete", 7),
    "WP09": (1, ["WP08"], "crane", 1), "WP10": (12, ["WP04"], "modules", 0),
    "WP11": (3, ["WP04"], "electrical", 0), "WP12": (6, ["WP10", "WP11"], "electrical", 1),
    "WP13": (3, ["WP12", "WP07", "WP09"], "electrical", 1),
    "WP14": (2, ["WP09", "WP07"], "jointer", 1),
    "WP15": (1, ["WP13", "WP14"], "electrical", 0), "WP16": (2, ["WP15"], "walkdown", 0),
}
# [end: block]
CREWS = sorted({v[2] for v in BLOCK.values()})
PEOPLE = {"survey": 2, "earthworks": 6, "piling": 8, "tables": 15, "electrical": 8,
          "concrete": 8, "crane": 5, "modules": 20, "jointer": 3, "walkdown": 3}
LOGIC = cn.logic_dates(BLOCK)


def one_crew(**more) -> dict[str, list[float]]:
    return {c: more.get(c, [0.0]) for c in CREWS}


def length(plan: dict) -> float:
    return max(v[2] for v in plan.values())


def changed(**days) -> dict:
    return {k: (days.get(k, v[0]), *v[1:]) for k, v in BLOCK.items()}


def split() -> dict:
    """Modules and strings in two halves; the second half of the strings needs both."""
    b = dict(BLOCK)
    del b["WP10"], b["WP12"]
    b["WP10a"], b["WP10b"] = (6, ["WP04"], "modules", 0), (6, ["WP10a"], "modules", 0)
    b["WP12a"] = (3, ["WP10a", "WP11"], "electrical", 0)
    b["WP12b"] = (3, ["WP10b", "WP12a"], "electrical", 1)
    b["WP13"] = (3, ["WP12b", "WP07", "WP09"], "electrical", 1)
    return b


def network() -> None:
    say("block", modules=MODULES, tables=TABLES, posts=POSTS, module_days=MODULES / (4 * CREW_RATE),
        rig_days=POSTS / 220 / 2, table_days=TABLES / 27, crew_rate=CREW_RATE)
    say("sum", work=sum(v[0] for v in BLOCK.values()), holds=sum(v[3] for v in BLOCK.values()),
        both=sum(v[0] + v[3] for v in BLOCK.values()))
    for k, (e, la, f) in LOGIC.items():
        say(f"float {k}", early=e, late=la, float=f)
    crit = [k for k, v in LOGIC.items() if v[2] == 0]
    say("critical", path=" ".join(crit), work=sum(BLOCK[k][0] for k in crit),
        holds=sum(BLOCK[k][3] for k in crit), n_holds=sum(1 for v in BLOCK.values() if v[3]))
    ones = {c: 1 for c in CREWS}
    for rule in ("earliest", "priority"):
        s = cn.serial_schedule(BLOCK, ones, rule)
        say(f"rule {rule}", days=length(s), cables=s["WP06"][0], strings=s["WP12"][0], terms=s["WP13"][0])
    say("crew days", **cn.crew_days(BLOCK))
    base = length(cn.crew_schedule(BLOCK, one_crew()))
    say("third rig", days=length(cn.crew_schedule(changed(WP03=4), one_crew())), exact=POSTS / 660)
    say("second module team", days=length(cn.crew_schedule(changed(WP10=6), one_crew())))
    say("second electrical", days=length(cn.crew_schedule(BLOCK, one_crew(electrical=[0., 0.]))), base=base)
    say("split", days=length(cn.crew_schedule(split(), one_crew())))
    s = cn.crew_schedule(BLOCK, one_crew())
    for d in range(0, 50):
        on = [k for k, v in s.items() if v[0] <= d < v[1]]
        if len(on) >= 3:
            say(f"together day {d}", packages=" ".join(on))
    # the trench waits until the last pile and the last table are in place (day 23)
    after = {**BLOCK, "gate": (23, [], "gate", 0), "WP05": (4, ["WP02", "gate"], "earthworks", 1)}
    s = cn.crew_schedule(after, one_crew() | {"gate": [0.]})
    say("trench after tables", days=length(s), trench=s["WP05"][0], cable=s["WP06"][0],
        float_left=LOGIC["WP05"][1] - s["WP05"][0])
    csv("ch49-r-float.csv", "k,early,days,float", [(i, v[0], BLOCK[k][0], v[2])
                                                   for i, (k, v) in enumerate(LOGIC.items(), 1)])


# ------------------------------------------------------------ ten blocks
WEEKS = {31: (3800, 900, 3), 32: (4300, 920, 3), 33: (4700, 950, 3), 34: (3100, 960, 3),
         35: (5200, 1220, 4), 36: (5400, 1260, 4), 37: (4100, 1280, 4), 38: (5600, 1250, 4),
         39: (5300, 1230, 4), 40: (5000, 1240, 4)}
WINDY = (34, 37)                             # weeks with two windy days each
TODAY = 84                                   # end of construction week 40; day 0 opens week 27
PLAN_WEEK = 4 * CREW_RATE * 6


def ten(module_days=None, block_first: bool = True, n: int = 10, gates=None, **more) -> dict:
    module_days = module_days or [12] * n
    tasks, order = {}, {}
    for b in range(1, n + 1):
        for k, (d, before, crew, hold) in BLOCK.items():
            t = f"{b}-{k}"
            tasks[t] = (module_days[b - 1] if k == "WP10" else d, [f"{b}-{q}" for q in before], crew, hold)
            order[t] = 1000 * b + LOGIC[k][1]
    crews = one_crew(**more)
    for t, day in (gates or {}).items():                          # a lock that opens on a known day
        tasks[f"lock {t}"], order[f"lock {t}"] = (day, [], f"lock {t}", 0), -1
        crews[f"lock {t}"] = [0.0]
        d, before, crew, hold = tasks[t]
        tasks[t] = (d, [*before, f"lock {t}"], crew, hold)
    plan = cn.crew_schedule(tasks, crews, order if block_first else None)
    return {k: v for k, v in plan.items() if not k.startswith("lock")}


def ends(plan: dict, n: int = 10) -> list[float]:
    return [max(v[2] for k, v in plan.items() if k.startswith(f"{b}-")) for b in range(1, n + 1)]


def real_module_days() -> list[float]:
    """Days the modules of each block really took (blocks 1 to 3), then the last pace."""
    t, done, marks = 0.0, 0.0, []
    for q, *_ in WEEKS.values():
        while len(marks) < 3 and done + q >= MODULES * (len(marks) + 1):
            marks.append(6 * (t + (MODULES * (len(marks) + 1) - done) / q))
        t, done = t + 1, done + q
    first = [marks[0], marks[1] - marks[0], marks[2] - marks[1]]
    pace = fmean(q for w, (q, *_) in WEEKS.items() if w >= 35)
    return [round(d) for d in first] + [round(6 * MODULES / pace)] * 7


REAL = real_module_days()


def week_of(day: float) -> float:
    """Construction weeks finished: 40.0 is the end of week 40; the field opens at 26.0."""
    return 26 + day / 6


def field() -> None:
    say("lower bounds", **{k: 10 * v for k, v in cn.crew_days(BLOCK).items()})
    for name, kw in (("one electrical, block first", {}), ("one electrical, least float", dict(block_first=False)),
                     ("two electrical", dict(electrical=[0., 0.])),
                     ("two module teams", dict(modules=[0., 0.])),
                     ("two of both", dict(electrical=[0., 0.], modules=[0., 0.])),
                     ("two rigs teams", dict(piling=[0., 0.])),
                     ("two electrical, modules, earthworks", dict(electrical=[0., 0.], modules=[0., 0.],
                                                                  earthworks=[0., 0.]))):
        e = ends(ten(**kw))
        say(f"ten {name}", last=max(e), week=week_of(max(e)), blocks=" ".join(f"{x:.0f}" for x in e))
    a, b, c = ends(ten()), ends(ten(electrical=[0., 0.])), ends(ten(block_first=False))
    csv("ch49-r-ten.csv", "k,one,two,all", list(zip(range(1, 11), a, b, c)))
    # skids: chapter 40's weeks against the days the bases ask for
    p = ten(electrical=[0., 0.])                                 # the contractor's plan
    setd = [p[f"{k}-WP09"][0] for k in range(1, 11)]
    need = [min(p[f"{k}-WP13"][0], p[f"{k}-WP15"][0] - 3) - 2 for k in range(1, 11)]
    say("skids set", days=" ".join(f"{d:.0f}" for d in setd), latest=" ".join(f"{d:.0f}" for d in need))
    out = {}
    for name, wk in (("promise", l40.LEAD), ("plan", l40.PLAN)):
        start = l40.ORDER + wk + l40.RECEIVE
        two = l40.flow(l40.learn, measure=l40.FOLLOW["two people"])[0]
        out[name] = [6 * (start + x / 40 - 78) for x in two]       # design week 79 opens day 0
        got = [max(s, a) for s, a in zip(setd, out[name])]
        say(f"skids {name}", first=out[name][0], tenth=out[name][-1], first_week=start + two[0] / 40,
            tenth_week=start + two[-1] / 40, spare_first=need[0] - out[name][0], spare_tenth=need[-1] - out[name][-1],
            longest=max(g - a for g, a in zip(got, out[name])),
            peak=max(sum(a <= t for a in out[name]) - sum(g <= t for g in got) for t in range(0, 200)),
            skid_weeks=sum(g - a for g, a in zip(got, out[name])) / 6)
    csv("ch49-r-skids.csv", "k,arrive,set,latest", [(k + 1, f"{out['plan'][k]:.1f}", setd[k], need[k])
                                                   for k in range(10)])
    lead = l40.LEAD * np.exp(l40.LEAD_SPREAD * np.random.default_rng(39).standard_normal(200000))
    first90 = float(np.quantile(l40.ORDER + lead + l40.RECEIVE, .9)) + two[0] / 40
    say("first skid at 90 %", week=first90, day=6 * (first90 - 78),
        week_first_base=78 + setd[0] / 6, week_first_latest=78 + need[0] / 6,
        week_tenth_base=78 + setd[-1] / 6, week_tenth_latest=78 + need[-1] / 6)
    water = 15 * 10                                              # g a day, chapter 40's example package
    say("desiccant", days=800 / water)
    say("first skid, room at 90 %", weeks=78 + need[0] / 6 - first90, days=6 * (78 + need[0] / 6 - first90))


# ------------------------------------------------------------ ready or not
def ready() -> None:
    say("six locks", p90=.9 ** 6, p98=.98 ** 6, need=.9 ** (1 / 6), four_of_six=4 / 6)
    k = .9 ** 6
    say("ten packages", ready=10 * k)
    p = ten(REAL)
    base = ends(p)
    for name, clear in LOOK:
        b, last, start = int(name.split("-")[0]), max(clear), p[name][0]
        q = ends(ten(REAL, gates={name: last}))
        say(f"look {name}", start=start, clears=last, late=max(0., last - start),
            block_moves=q[b - 1] - base[b - 1], field_moves=q[-1] - base[-1])
    say("road crossing", start=90, clears=(45 - 27) * 6)
    late = ten(REAL, gates={"6-WP10": 97})
    say("swap", before=" ".join(f"{x:.0f}" for x in base), after=" ".join(f"{x:.0f}" for x in ends(late)))
    for name, plan in (("before", p), ("after", late)):
        jobs = sorted((v[0], v[1], k) for k, v in plan.items() if BLOCK[k.split("-")[1]][2] == "electrical")
        say(f"electricians {name}", jobs=" ".join(f"{k}:{a:.0f}-{b:.0f}" for a, b, k in jobs if 94 <= a < 147))
    kept = [(9, 5), (8, 5), (10, 6), (9, 4), (8, 5), (10, 7)]
    p, d = sum(a for a, _ in kept), sum(b for _, b in kept)
    say("promises kept", promised=p, done=d, share=d / p, next8=8 * d / p)


LOOK = [  # package, the day each lock is expected to open; the start days come from the running plan
    ("10-WP02", [80, 86]), ("9-WP05", [85, 90]), ("5-WP12", [80, 90]), ("6-WP10", [82, 97]),
    ("9-WP04", [88, 99]), ("5-WP14", [70, 78, 104]),
]


def permits() -> None:
    for name, need, prep, typical, long in PERMITS:
        say(f"permit {name}", ask_typical=need - prep - typical, ask_careful=need - prep - long)
    say("road crossing asked week 36", typical=36 + 8, careful=36 + 11, late=36 + 8 + 1 - 42, worst=36 + 11 + 1 - 42)


PERMITS = [("road crossing", 42, 1, 8, 11), ("ruin buffer works", 44, 2, 6, 10), ("wadi works", 9, 1, 6, 9)]


def yard() -> None:
    pallets = math.ceil(MODULES / 36)
    a = 2.4 * 1.2 * 1.45                      # pallet, with its share of the aisle (teaching value)
    say("pallets", block=pallets, day=pallets / 12, three_days=3 * pallets / 12, area=a,
        area_block=a * pallets, area_three=a * 3 * pallets / 12, field=math.ceil(109200 / 36) * a)


# ------------------------------------------------------------ hidden work
def hidden() -> None:
    kp, gam, d, e = 3., 18., .15, 1.2

    def push(z: float) -> float:              # eq. of chapter 30, kN
        return kp * gam * d * z ** 3 / (2 * (e + z))

    need = 11.0
    say("post", full=push(2.1), short=push(1.71), share=push(1.71) / need, depth_share=1.71 / 2.1)
    say("post project", h=push(1.92), share=push(1.92) / need)
    lo, hi = 1.5, 2.2
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if push(mid) < need else (lo, mid)
    say("post least depth", z=lo)
    wind = 5.5                                # kN, chapter 30: the need of 11 is twice this
    say("post factor", full=push(2.1) / wind, short=push(1.71) / wind,
        exponent=math.log(push(2.1) / push(1.71)) / math.log(2.1 / 1.71))
    # ring of bonds: n equal links, one of them open
    n, r = 10, .02
    say("ring", healthy=r * (n - 1) * r / (n * r), broken=(n - 1) * r, radial=r)
    say("ring half bad", joint=.5, reads=.5 * (n - 1) * r / (.5 + (n - 1) * r))
    say("ring of 24", broken=23 * r)
    # cable
    say("cable CB09", design=395, laid=452, more=452 / 395 - 1, off=452 - 395)
    say("fault at 300 m", from_other_end=452 - 300, map_from_other_end=395 - 300)
    turn = [(0, 0), (180, 0), (180, 120), (275, 120)]
    say("route", straight=math.dist(turn[0], turn[-1]), route=sum(math.dist(a, b) for a, b in zip(turn, turn[1:])))
    depth = [.97, .95, .99, .92, .96, .71, .74, .98, .94, .97]
    say("depth", mean=fmean(depth), low=min(depth), below=sum(x < .8 for x in depth))


def sampling() -> None:
    for k in (10, 32, 50):
        say(f"sample {k} of 120, six bad", see=1 - hyper0(120, 6, k), miss=hyper0(120, 6, k))
    csv("ch49-r-sample.csv", "k,see", [(k, f"{100 * (1 - hyper0(120, 6, k)):.2f}") for k in range(0, 73, 2)])
    say("strings", connectors=2 * MODULES, per_string=27, sample=200,
        miss=hyper0(MODULES, 11, 200), bad=11, share=11 / MODULES)
    say("found one in 12", found=5, share=5 / 12, expected=120 * 5 / 12)
    say("torque band", low=25 * .9, high=25 * 1.1)
    # clamps made by the wrench after its last good check
    say("wrench", tables_a_day=9, days=7, tables=63, clamps=63 * 104)


# ------------------------------------------------------------ how much is done
CREDIT = {"received": .05, "mounted": .55, "clamped": .15, "serial": .05, "inspected": .20}


def progress() -> None:
    done = {"received": 1., "mounted": 1., "clamped": .9, "serial": .84, "inspected": .4}
    say("credit block 3", share=cn.rules_of_credit(CREDIT, done))
    greedy = {"received": .05, "mounted": .80, "clamped": .05, "serial": .05, "inspected": .05}
    say("credit greedy", share=cn.rules_of_credit(greedy, done))
    three = [w for w in WEEKS if WEEKS[w][2] == 3]
    four = [w for w in WEEKS if WEEKS[w][2] == 4]
    for w, (q, h, c) in WEEKS.items():
        say(f"week {w}", modules=q, hours=h, crews=c, rate=q / h)
    for name, sel in (("three crews", three), ("four crews", four)):
        calm = [w for w in sel if w not in WINDY]
        say(name, all=sum(WEEKS[w][0] for w in sel) / sum(WEEKS[w][1] for w in sel),
            calm=sum(WEEKS[w][0] for w in calm) / sum(WEEKS[w][1] for w in calm),
            week=fmean(WEEKS[w][0] for w in calm))
    w3 = fmean(WEEKS[w][0] for w in three if w not in WINDY)
    w4 = fmean(WEEKS[w][0] for w in four if w not in WINDY)
    say("fourth crew", adds=w4 - w3, average=w3 / 3, share=(w4 - w3) / (w3 / 3))
    total = sum(v[0] for v in WEEKS.values())
    plan = PLAN_WEEK * len(WEEKS)
    last = [WEEKS[w][0] for w in four]
    pace, left = fmean(last), 109200 - total
    n = left / pace
    spread = stdev(last) * math.sqrt(n * (1 + n / len(last)))
    say("curve", done=total, plan=plan, gap=plan - total, spi=total / plan, weeks_behind=(plan - total) / PLAN_WEEK,
        blocks=total / MODULES, share=total / 109200)
    say("forecast", pace=pace, left=left, weeks=n, end=40 + n, plan_end=30 + 109200 / PLAN_WEEK,
        sd_week=stdev(last), early=40 + n - 1.5 * spread / pace, late=40 + n + 1.5 * spread / pace,
        half=1.5 * spread / pace)
    say("real module days", days=" ".join(map(str, REAL)))
    cum = 0
    rows = [(30, 0, 0)]
    for i, (w, (q, *_)) in enumerate(WEEKS.items(), 1):
        cum += q
        rows.append((w, cum / 1000, PLAN_WEEK * i / 1000))
    csv("ch49-r-modules.csv", "w,done,plan", rows)
    csv("ch49-r-rate.csv", "w,rate,crews", [(w, f"{q / h:.3f}", c) for w, (q, h, c) in WEEKS.items()])


@lru_cache(maxsize=8)
def hours_curve(two: bool) -> tuple[float, ...]:
    """Share of all person-days of the field finished by the end of each day."""
    p = ten(electrical=[0., 0.]) if two else ten(REAL)
    total = sum(PEOPLE[v[2]] * v[0] for v in BLOCK.values()) * 10
    # the slower modules use more days for the same credit
    out = []
    for d in range(0, 211):
        x = 0.0
        for t, (a, b, _) in p.items():
            k = t.split("-")[1]
            x += PEOPLE[BLOCK[k][2]] * BLOCK[k][0] * min(1., max(0., d - a) / (b - a))
        out.append(x / total)
    return tuple(out)


ELEC_WEEK, ELEC_START = 12.0, 15.0           # k u a crew-week and to bring a crew (A-510)
MOD_WEEK, MOD_START = 6.0, 6.0
ARRIVE = TODAY + 12.0                        # both trades: two weeks after the decision (A-510)
LOSS_WEEK = 146.0                            # k u, chapter 39: income of the solar part in a week


def with_two_crews(mods: list) -> list:
    """Blocks 6 to 10 with two more crews, each 0.73 of an average one. They arrive two
    days into block 6: 2 + 11 x 4/5.46 = 10 days."""
    return mods[:5] + [round(2 + (d - 2) * 4 / 5.46) for d in mods[5:]]


def ten_with(days: float, mods: list, **more) -> float:
    """End of the field when a block asks this many days of electrical work instead of 16."""
    global BLOCK
    keep = BLOCK
    try:
        BLOCK = {k: ((v[0] * days / 16, *v[1:]) if v[2] == "electrical" else v) for k, v in keep.items()}
        return length(ten(mods, **more))
    finally:
        BLOCK = keep


def turnover(days: float) -> tuple[float, float]:
    """Days bought by a second electrical crew, and by two more module crews."""
    now = ten_with(days, REAL)
    return (now - ten_with(days, REAL, electrical=[0., ARRIVE]), now - ten_with(days, with_two_crews(REAL)))


def overtime(until: float) -> float:
    """End of the field if the only electrical crew works 12 instead of 10 hours a day from today."""
    plan, tasks, order = ten(REAL), {}, {}
    for b in range(1, 11):
        for k, (d, before, crew, hold) in BLOCK.items():
            t = f"{b}-{k}"
            d = REAL[b - 1] if k == "WP10" else d
            if crew == "electrical" and TODAY <= plan[t][0] < until:
                d = d / 1.2
            tasks[t] = (d, [f"{b}-{q}" for q in before], crew, hold)
            order[t] = 1000 * b + LOGIC[k][1]
    return length(cn.crew_schedule(tasks, one_crew(), order))


def recovery() -> None:
    two, one = hours_curve(True), hours_curve(False)
    for d in (36, 84, 100, 130, 150, 158, 189, 190):
        say(f"curve day {d}", plan=two[d], now=one[d], gap=two[d] - one[d])
    csv("ch49-r-scurve.csv", "w,plan,now", [(f"{week_of(d):.2f}", f"{100 * two[d]:.2f}", f"{100 * one[d]:.2f}")
                                            for d in range(0, 205, 3)])
    planned = length(ten(electrical=[0., 0.]))
    base = length(ten(REAL))
    say("plan", days=planned, week=week_of(planned))
    faster = with_two_crews(REAL)
    cases = {"as now": (dict(), REAL, 0.), "two more module crews": (dict(), faster, 2.),
             "second electrical crew": (dict(electrical=[0., ARRIVE]), REAL, 0.),
             "electrical and module": (dict(electrical=[0., ARRIVE]), faster, 2.)}
    for name, (more, mods, extra) in cases.items():
        p = ten(mods, **more)
        end = length(p)
        elec = max(v[1] for k, v in p.items() if BLOCK[k.split("-")[1]][2] == "electrical")
        mod_end = max(v[1] for k, v in p.items() if k.endswith("WP10"))
        cost = ELEC_START + ELEC_WEEK * (elec - ARRIVE) / 6 if more else 0.0
        cost += extra * (MOD_START + MOD_WEEK * (mod_end - ARRIVE) / 6)
        say(f"case {name}", end=end, week=week_of(end), late_weeks=(end - planned) / 6,
            saves_weeks=(base - end) / 6, cost=cost, worth=(base - end) / 6 * LOSS_WEEK,
            modules_done=week_of(mod_end), electricians_done=week_of(elec),
            blocks=" ".join(f"{x:.0f}" for x in ends(p)))
    for name, p in (("plan", ten(electrical=[0., 0.])), ("now", ten(REAL))):
        done = sum(min(max(0, TODAY - v[0]), v[1] - v[0]) for k, v in p.items()
                   if BLOCK[k.split("-")[1]][2] == "electrical")
        say(f"electrical crew-days {name}", done=done, left=160 - done, share=done / 160)
    for days in (18, 16, 15, 14, 13, 12):
        e, m = turnover(days)
        say(f"turnover {days} days a block", electrical_crew=e, module_crews=m)
    for until in (ARRIVE, 1000.):
        say(f"overtime of two hours until day {until:.0f}", end=overtime(until), saves=base - overtime(until))
    say("price of a crew", weeks_one_loss_week_buys=LOSS_WEEK / ELEC_WEEK)


# ------------------------------------------------------------ weather
def weather() -> None:
    d = datapack.load_hourly()
    v10 = d["ws_60m_ms"].to_numpy() * (10 / 60) ** .14           # teaching shear to 10 m
    t = d["t_air_c"].to_numpy()
    day, hour, month = np.arange(8760) // 24, d.index.hour.to_numpy(), d.index.month.to_numpy()
    work = (hour >= 6) & (hour < 18)
    bad = (v10 > 9) | (t > 38)
    say("weather year", lost=float(bad[work].mean()), wind=float((v10 > 9)[work].mean()),
        heat=float((t > 38)[work].mean()))
    rows = []
    for m in range(1, 13):
        w = work & (month == m)
        am, pm = w & (hour < 12), w & (hour >= 12)
        rows.append((m, f"{100 * bad[am].mean():.1f}", f"{100 * bad[pm].mean():.1f}"))
        say(f"weather month {m}", lost=float(bad[w].mean()), morning=float(bad[am].mean()),
            afternoon=float(bad[pm].mean()), wind=float((v10 > 9)[w].mean()), heat=float((t > 38)[w].mean()))
    csv("ch49-r-weather.csv", "m,am,pm", rows)
    for h in range(6, 18):
        s = hour == h
        say(f"weather hour {h}", year=float(bad[s].mean()), july=float(bad[s & (month == 7)].mean()),
            december=float(bad[s & (month == 12)].mean()))
    full = np.array([not bad[(day == k) & work].any() for k in range(365)])
    runs = np.array([bad[(day == k) & work].sum() for k in range(365)])
    # the module forecast again, month by month (week 41 opens October, day 280)
    calm_pace = 5100 / (1 - float(bad[work & (day >= 34 * 7) & (day < 280)].mean()))
    left, k = 62700.0, 280
    while left > 0:                          # January of the same data year follows December
        w = (day == k % 365) & work
        left -= calm_pace / 7 * (1 - float(bad[w].mean()))
        k += 1
    say("weather forecast", calm_pace=calm_pace, week=k / 7, flat=40 + 62700 / 5100)
    for a, b in ((6, 18), (5, 12), (5, 15)):
        w = (month == 7) & (hour >= a) & (hour < b)
        say(f"july from {a} to {b}", lost=float(bad[w].mean()), useful=float((b - a) * (1 - bad[w].mean())))
    for wk in WINDY:
        say(f"data year week {wk}", hours_lost=int(bad[work & (day // 7 == wk - 1)].sum()))
    say("weather days", clean=int(full.sum()), whole_lost=int((runs >= 9).sum()), some=int(((runs > 0)).sum()))


# ------------------------------------------------------------ delay
def delay() -> None:
    a, b = set(range(100, 112)), set(range(108, 120))         # owner: access; contractor: crew missing
    say("delay days", owner=len(a), contractor=len(b), both=len(a & b), total=len(a | b),
        only_owner=len(a - b), only_contractor=len(b - a))
    for spare in (0, 9):
        say(f"delay with float {spare}", moves=max(0, len(a | b) - spare),
            owner_alone=max(0, len(a) - spare), contractor_alone=max(0, len(b) - spare))


# ------------------------------------------------------------ systems
SHEETS = {   # system: (sheets, done, class A findings, needs)
    "AUX": (64, 52, 1, []), "CTL": (86, 86, 0, ["AUX"]), "MV": (58, 58, 0, ["AUX", "CTL"]),
    "CONV": (72, 72, 0, ["AUX", "CTL", "MV"]), "DC-W": (238, 232, 0, ["CONV"]), "DC-E": (222, 222, 0, ["CONV"]),
}


def startable(sheets: dict) -> list[str]:
    ok: list[str] = []
    for s, (n, d, a, needs) in sheets.items():
        if n == d and a == 0 and all(q in ok for q in needs):
            ok.append(s)
    return ok


def systems() -> None:
    n, d = sum(v[0] for v in SHEETS.values()), sum(v[1] for v in SHEETS.values())
    say("sheets", need=n, done=d, share=d / n, missing=n - d,
        complete=sum(v[0] == v[1] and v[2] == 0 for v in SHEETS.values()), startable=len(startable(SHEETS)))
    other = {**SHEETS, "AUX": (64, 64, 0, []), "DC-W": (238, 190, 1, ["CONV"])}
    n2, d2 = sum(v[0] for v in other.values()), sum(v[1] for v in other.values())
    say("sheets other", share=d2 / n2, startable=len(startable(other)), names=" ".join(startable(other)))
    left = [(35, 410), (36, 352), (37, 301), (38, 262), (39, 236), (40, 221)]
    drops = [a[1] - b[1] for a, b in zip(left, left[1:])]
    say("burn-down", drops=" ".join(map(str, drops)), first=40 + 221 / drops[0], mean=40 + 221 / fmean(drops),
        last=40 + 221 / drops[-1])
    closed, new = [70, 66, 58, 52, 44], [12, 15, 19, 26, 29]
    say("burn-down parts", net=" ".join(str(a - b) for a, b in zip(closed, new)))
    csv("ch49-r-burn.csv", "w,left", left)


def assets() -> None:
    d = {"CB09": (7180., 2890.), "T1": (7240., 2720.), "Q1": (7238., 2712.), "CB10": (7220., 2890.)}
    f = {"CB09": (7191., 2890.5), "T1": (7240.4, 2719.6), "Q1": (7238.2, 2711.7), "CB10": (7220.1, 2890.2)}
    for k in d:
        say(f"asset {k}", off=cn.distance(d[k], f[k]))
    say("mound", volume=462, truck=12, share=6 * 12 / 462, weight=6 * 12 * 18, layer=6 * 12 / 462 * 1.0)


# ------------------------------------------------------------ the same ground
def ground() -> None:
    wells, trips, nominal, scale = 1685., 104, 20., 18.4
    uses = dict(dust=2250., concrete=310., camp=780., curing=95.)
    says, real = wells + trips * nominal, wells + trips * scale
    say("water", tickets=trips * nominal, weighed=trips * scale, says=says, real=real, uses=sum(uses.values()),
        gap_ticket=says - sum(uses.values()), gap_real=real - sum(uses.values()), over=nominal / scale - 1,
        gap_share=(says - sum(uses.values())) / says, real_share=(real - sum(uses.values())) / real,
        trucks_day=trips / 26, dust=uses["dust"] / sum(uses.values()))
    say("pond", q=.5 * 62 / 3.6e6 * 21.4e4, vol=.5 * 62 / 3.6e6 * 21.4e4 * 1800)
    r = l32.reach()
    for k, km in r.items():
        say(f"reach {k}", km=km, minutes=l32.drive(km))
    for n in (5, 6, 18, 28):
        say(f"tower {n}", line_km=l32.tower_by_line(n), line_min=l32.drive(l32.tower_by_line(n)),
            road_km=l32.tower_by_road(n), road_min=l32.drive(l32.tower_by_road(n)))
    ok = [n for n in range(1, 29) if l32.drive(l32.tower_by_road(n)) <= 30]
    say("towers by road inside 30 min", last=max(ok), number=len(ok))
    csv("ch49-r-line.csv", "n,beside,road", [(n, f"{l32.drive(l32.tower_by_line(n)):.2f}",
                                               f"{l32.drive(l32.tower_by_road(n)):.2f}") for n in range(1, 29)])
    # tower sections between tension towers; two towers without access
    sections, closed = [(1, 8), (8, 15), (15, 22), (22, 28)], {11, 23}
    free = [s for s in sections if not any(s[0] <= t <= s[1] for t in closed)]
    say("line", access=28 - len(closed), share=(28 - len(closed)) / 28, sections_free=len(free))
    cut = 1.88 * 1.02                                            # km, last section of a wind string, chapter 24
    say("joint bays", cut=cut, drum=1.4, joints=math.ceil(cut / 1.4) - 1, long=math.ceil(3.1 / 1.4) - 1)
    say("house D", arrive=116, pass_by=2 * 116)
    m = np.arange(1, 19)
    curve = np.sin(np.pi * (m - .5) / 18) ** 1.5
    curve = 450 * curve / curve.max()
    done, rest = curve[:9].sum(), curve[9:].sum()
    say("workers", total=float(curve.sum()), first9=float(done), month9=float(curve[8]))
    for s in (.33, .35, .37):
        say(f"local {s}", needed=float((.4 * curve.sum() - s * done) / rest))
    say("camp", outside=450 * .67, beds=270, short=450 * .67 - 270, planned=450 * .6)
    csv("ch49-r-local.csv", "m,all,target", [(int(a), f"{b:.0f}", f"{.4 * b:.0f}") for a, b in zip(m, curve)])
    say("induction", people=7, invalid=3)


def exercises() -> None:
    say("ex locks 8", p=.95 ** 8)
    toy = {"A": (3, [], "a", 0), "B": (4, ["A"], "b", 1), "C": (6, ["A"], "c", 0), "D": (2, ["B", "C"], "b", 0)}
    say("ex toy", **{k: f"{v[0]:g}/{v[1]:g}/{v[2]:g}" for k, v in cn.logic_dates(toy).items()},
        days=length(cn.crew_schedule(toy, dict(a=[0.], b=[0.], c=[0.]))))
    say("ex toy B later", **{k: f"{v[2]:g}" for k, v in cn.logic_dates({**toy, "B": (6, ["A"], "b", 1)}).items()})
    say("ex five blocks", electrical=5 * 16, modules=5 * 12, two=length(ten(n=5, electrical=[0., 0.])),
        one=length(ten(n=5)))
    say("ex sample", see=1 - hyper0(80, 4, 20))
    say("ex ring 6", healthy=.03 * 5 / 6, broken=5 * .03)
    say("ex credit", share=cn.rules_of_credit(CREDIT, dict(received=1., mounted=.7, clamped=.5, serial=.5, inspected=0.)))
    say("ex forecast", weeks=30000 / fmean([4000, 4600, 4300]), fast=30000 / 4600, slow=30000 / 4000)
    say("ex recovery", worth=2.5 * 146, cost=15 + 12 * 14, net=2.5 * 146 - 15 - 12 * 14)
    say("ex reach", km=9.2, minutes=l32.drive(9.2), max_km=24 * 25 / 60, faster=9.2 / .4)
    say("ex water", tickets=160 * 18., real=160 * 16.5)
    say("ex post", h=3 * 18 * .15 * 1.9 ** 3 / (2 * 3.1))
    # project sheet: block 7
    look = dict(BLOCK)
    look["WP10"] = (13, *BLOCK["WP10"][1:])
    s = cn.logic_dates(look)
    say("project block 7", days=max(v[0] + look[k][0] + look[k][3] for k, v in s.items()),
        strings=s["WP12"][0], terms=s["WP13"][0], f14=s["WP14"][2], f06=s["WP06"][2], f11=s["WP11"][2])
    done = dict(received=1., mounted=.75, clamped=.6, serial=.55, inspected=.2)
    say("project credit", share=cn.rules_of_credit(CREDIT, done), mounted=.75 * MODULES)
    sheets = {"AUX": (64, 64, 0, []), "CTL": (86, 84, 0, ["AUX"]), "MV": (58, 58, 0, ["AUX", "CTL"]),
              "CONV": (72, 72, 0, ["AUX", "CTL", "MV"]), "DC-W": (238, 238, 0, ["CONV"]), "DC-E": (222, 210, 0, ["CONV"])}
    n, d = sum(v[0] for v in sheets.values()), sum(v[1] for v in sheets.values())
    say("project sheets", need=n, done=d, share=d / n, startable=" ".join(startable(sheets)))
    say("project ring", reads=.24 * .24 / .48, broken=.24, healthy=.02 * 12 * .02 / .26)
    say("project cable", laid=338, design=310, more=338 / 310 - 1)


def main() -> None:
    OUT.clear()
    for part in (network, field, ready, permits, yard, hidden, sampling, progress, recovery, weather, delay,
                 systems, assets, ground, exercises):
        part()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
