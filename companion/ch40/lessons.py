"""Chapter 40 (rewrite): every number of the lessons, the project sheet and the
exercises that the older scripts do not print, plus the data of the figures.

The integrator, its people, tools, hours, prices and failure rates are teaching
values (A-434 to A-441). Changes against the first draft, each recorded in
section sec-ch40-data of the chapter:
  - nine LV cables a phase (chapters 24 and 38): 54 crimped ends a skid, not 36;
  - torque wrench TW-14 delivered 61.1 N m at a setting of 70 (it read high in
    the first draft, which would have made the joints tighter, not looser);
  - the wrench explains only part of the rise of the joint resistance, so the
    cleaning record joins the genealogy and a 2 x 2 trial separates the causes;
  - all 24 joints are measured in station S3 by a second person who follows the
    fitter; the time that is left at S3 is in the line program;
  - one calendar: transformers at the integrator's works in week 74 as promised,
    78 as planned (chapter 39); the line starts one week after they arrive;
  - an outage of a block costs 8 (not 4) thousand u for checking the other skids;
  - DC link 12 mF a stack, 50 kilo-ohm bleed, up to 1500 V (chapter 9).

Run from the project root:   python -m companion.ch40.lessons
Writes companion/ch40/expected/lessons.txt and diagrams/data/ch40-r-*.csv.
"""
from __future__ import annotations

import math
import random
from statistics import mean, stdev

import numpy as np
from scipy import stats

from companion.ch40 import sources as src
from companion.ch40.common import EXPECTED, csv
from companion.ch40.examples_t import WEEKS
from companion.ch40.examples_v import pull_force
from plantp import quality as qa

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------ shared inputs
CABLES_A_PHASE, PHASES = 9, 3                 # chapters 24 and 38
CRIMP_MIN = 4.5                               # minutes a crimped end (A-435)
OP40_OLD = 14.0                               # hours with six cables a phase
ENDS = CABLES_A_PHASE * PHASES * 2
LINKS, JOINTS = 4, 24                         # parallel links a phase; joints a skid
I_PHASE = 5292.0                              # A, 5.5 MVA at 600 V (chapter 9)
LIMIT = 20.0                                  # micro-ohm (chapter 4)
U_NEW, U_CH4 = 0.47, 2.0                      # expanded uncertainty, micro-ohm
GOOD = ["S-01", "S-02", "S-03", "S-04", "S-08", "S-09", "S-10"]
SUSPECT = ["S-05", "S-06", "S-07"]
TAKT_H = 16.0
LABOUR = 0.06                                 # k u an hour of one fitter (A-435)
EVENT = dict(repair=35.0, checks=8.0, mw=5.0, cf=0.27, days=9, price=70.0)
F_FAIL = 0.25                                 # share of escaped weak joints that fail (A-440)


MEASURE_MIN = 4.0                             # minutes a joint, micro-ohmmeter
LAG = 2                                       # joints left when the fitter is ready: one link
ORDER, LEAD, PLAN, RECEIVE = 44, 30, 34, 1    # weeks: order, promise, latest planned, reception (ch 38, 39)
LEAD_SPREAD = 0.15                            # sigma of the logarithm, chapter 39


def route() -> list[tuple]:
    extra = (ENDS - 36) * CRIMP_MIN / 60
    return [(op, w, st, h + extra if op == "OP40" else h, y, rw)
            for op, w, st, h, y, rw in src.ROUTE]


ROUTE = route()


# ------------------------------------------------------------ A. the line
def learn(k: int) -> float:
    """Time factor of skid k: 85 % learning, table time from the eighth skid on."""
    return max(1.0, 125.0 / 79.0 * k ** math.log2(0.85))


def flow(scale=lambda k: 1.0, n=10, made=False, measure=0.0, rng=None, s1=1.0,
         arrive=lambda k: 0.0) -> tuple[list[float], list[tuple]]:
    """Schedule of the skid line. A station takes the visit that can start first,
    the older skid on a tie; S4 is visited twice. Rework is an average, or comes at
    random when a generator is given. `measure`: hours added at S3 (OP40);
    `arrive`: hour at which the transformer of skid k is ready; `s1`: factor on the
    time of the frame station (overtime)."""
    steps = [(op, st, h + (measure if op == "OP40" else 0.0), 1 - y, rw)
             for op, _, st, h, y, rw in ROUTE if made or op != "OP10"]
    at = {k: (arrive(k), 0) for k in range(1, n + 1)}       # skid: (free from, next step)
    free: dict[str, float] = {}
    ends, log = [0.0] * n, []
    while at:
        k = min(at, key=lambda k: (max(at[k][0], free.get(steps[at[k][1]][1], 0.0)), k))
        t, i = at[k]
        op, st, h, q, rw = steps[i]
        redo = q * rw if rng is None else (rw if rng.random() < q else 0.0)
        a = max(t, free.get(st, 0.0))
        b = a + (h + redo) * scale(k) * (s1 if st == "S1" else 1.0)
        free[st] = b
        log.append((k, op, st, a, b))
        if i + 1 == len(steps):
            ends[k - 1] = b
            del at[k]
        else:
            at[k] = (b, i + 1)
    return ends, log


FOLLOW = {"no measuring": 0.0, "two people": LAG * MEASURE_MIN / 60, "one person": 24 * MEASURE_MIN / 60}


def calendar() -> None:
    """All 24 joints measured in S3, random rework, and the weeks of the project."""
    runs = {}
    for name, extra in FOLLOW.items():
        base, slow = flow(measure=extra)[0], flow(learn, measure=extra)[0]
        rng = random.Random(40)
        x = np.array([flow(learn, measure=extra, rng=rng)[0] for _ in range(20000)])
        runs[name] = x[:, -1]
        p50, p90 = np.quantile(x[:, -1], [.5, .9])
        say(f"line {name}", extra=extra, s3=15.6 + extra, no_learning=base[-1], first=slow[0],
            last=slow[-1], weeks=slow[-1] / 40, p50=float(p50), p90=float(p90),
            weeks90=float(p90) / 40, over240=float((x[:, -1] > 240).mean()))
    two = flow(learn, measure=FOLLOW["two people"])[0]
    for name, wk in (("promise", LEAD), ("latest planned", PLAN)):
        start = ORDER + wk + RECEIVE
        say(f"weeks {name}", arrive=ORDER + wk, start=start, first=start + two[0] / 40,
            tenth=start + two[-1] / 40, tenth90=start + float(np.quantile(runs["two people"], .9)) / 40)
    lead = LEAD * np.exp(LEAD_SPREAD * np.random.default_rng(39).standard_normal(200000))
    end = ORDER + lead + RECEIVE + np.random.default_rng(40).choice(runs["two people"], 200000) / 40
    q50, q80, q90 = np.quantile(end, [.5, .8, .9])
    say("weeks with late transformers", tenth50=float(q50), tenth80=float(q80), tenth90=float(q90),
        arrive90=float(ORDER + np.quantile(lead, .9)), in_time=float((lead <= PLAN).mean()))
    m = FOLLOW["two people"]
    for wk in (1, 2, 4):
        early = flow(learn, measure=m, arrive=lambda k: 0.0 if k <= 2 else 40.0 * wk)[0][-1] - 40 * wk
        say(f"first two transformers {wk} weeks earlier", last=early, gain=two[-1] - early)
    say("follower", fitter_min=1.15 * 0.95 * (2.15 + 1.23 + 0.44), measure_min=MEASURE_MIN,
        left_min=LAG * MEASURE_MIN)
    at = {(k, op): (a, b) for k, op, _, a, b in flow()[1]}
    say("from joints to factory test", **{f"S{k:02d}_h": at[k, "OP80"][1] - at[k, "OP40"][1] for k in (5, 6, 7)})
    bought = flow()[0][-1]
    made = flow(made=True)[0][-1]
    over = flow(made=True, s1=.8)[0][-1]                 # ten hours a day in place of eight
    crew, premium = 2, 1.5
    say("frame time", made=made, bought=bought, overtime=over, save_buy=made - bought,
        save_overtime=made - over, cost_buy=15.0,
        cost_overtime=.2 * 161.8 * crew * premium * LABOUR, overtime_h=.2 * 161.8)
    # frames welded before the transformers arrive: the frame station is ready ahead of the line
    s1 = [16.18 * k for k in range(1, 11)]
    lead_h = max(s1[k] - x[3] for k, x in enumerate(sorted(
        (x for x in flow()[1] if x[1] == "OP20"), key=lambda x: x[0])))
    say("frames ahead", start_earlier_h=lead_h, last=bought)


def line() -> None:
    say("lugs", ends_a_skid=ENDS, ends_ten=10 * ENDS, op40_h=ROUTE[3][3])
    say("joints", links=LINKS, joints=PHASES * LINKS * 2, amp=I_PHASE / LINKS,
        watt_12=(I_PHASE / LINKS) ** 2 * 12.4e-6, watt_20=(I_PHASE / LINKS) ** 2 * 20e-6,
        watt_62=(I_PHASE / LINKS) ** 2 * 62e-6)
    for k in (12.4, 20, 62):
        say(f"joint rise {k}", kelvin=(I_PHASE / LINKS) ** 2 * k * 1e-6 / 1.5)   # 1.5 W/K, chapter 4
    order = ORDER                                                   # planned order week (chapter 38)
    say("order", ready=order + LEAD, line_start=order + LEAD + RECEIVE,
        plan_ready=order + PLAN, plan_start=order + PLAN + RECEIVE)
    ys = [r[4] for r in ROUTE]
    rty = qa.rty(ys)
    say("rty", rty=rty, reworked=1 - rty, simple_mean=mean(ys), lowest=min(ys))
    run = 1.0
    for r in ROUTE:
        run *= r[4]
        say(f"rty {r[0]}", h=r[3], y=r[4], cum=run, rework=(1 - r[4]) * r[5])
    say("work", hours=sum(r[3] for r in ROUTE), rework=sum((1 - r[4]) * r[5] for r in ROUTE))
    for op in ("OP80", "OP60", "OP20"):
        y = {r[0]: r[4] for r in ROUTE}[op]
        new = min(1.0, y + 0.02) if op != "OP20" else 1.0
        say(f"rty better {op}", gain=rty / y * (new - y), rty=rty / y * new)
    one = rty / 0.92 * 0.96
    say("rty halve fat faults", rty=one)
    halves = qa.rty([1 - (1 - y) / 2 for y in ys])
    say("rty halve all faults", rty=halves)

    def stations(made: bool) -> dict:
        t: dict[str, float] = {}
        for op, _, st, h, y, rw in ROUTE:
            if op == "OP10" and not made:
                continue
            t[st] = t.get(st, 0) + h + (1 - y) * rw
        return t

    say("takt", takt=qa.takt(160, 10))
    for made in (True, False):
        t = stations(made)
        b = qa.line_balance(t)
        say(f"stations {'made' if made else 'bought'}", **{k: round(v, 2) for k, v in t.items()},
            neck=b["bottleneck"], cycle=float(b["cycle"]), eff=100 * b["efficiency"],
            ten_h=10 * b["cycle"])
    csv("ch40-r-stations.csv", "k,made,bought",
        [(k + 1, round(a, 2), round(b, 2)) for k, (a, b) in enumerate(
            zip(stations(True).values(), [0, *stations(False).values()]))])
    say("frame", make=9.5, buy=11.0, extra_ten=15.0)

    base, log = flow()
    slow, _ = flow(learn)
    say("flow", first=base[0], last=base[-1], weeks=base[-1] / 40, step=base[5] - base[4],
        gap=base[-1] - 160)
    mine = [x for x in log if x[0] == 1]
    say("first skid", work=sum(x[4] - x[3] for x in mine),
        wait=sum(b[3] - a[4] for a, b in zip(mine, mine[1:])), wait_before="OP70 at S4")
    say("flow learning", first=slow[0], last=slow[-1], weeks=slow[-1] / 40, step=slow[8] - slow[7])
    csv("ch40-r-gantt.csv", "skid,op,station,start,end",
        [(k, op, st, round(a, 2), round(b, 2)) for k, op, st, a, b in log])
    say("learning", b=math.log2(0.85), x2=2 ** math.log2(0.85), x4=0.85 ** 2,
        third=3 ** math.log2(0.85), reach=(79 / 125) ** (1 / math.log2(0.85)),
        **{f"n{k}": 100 * learn(k) for k in (1, 2, 3, 4, 7, 8)})
    csv("ch40-r-flow.csv", "k,base,slow,takt",
        [(k, round(a / 40, 3), round(b / 40, 3), round(16 * k / 40, 3))
         for k, (a, b) in enumerate(zip(base, slow), 1)])
    step = base[5] - base[4]
    say("little", wip=base[0] / step, first=base[0], step=step, wip8_h=8 * step, wip8_weeks=8 * step / 40,
        simple=base[0] + 9 * step, weeks_plan=(base[0] + 9 * step) / 40)
    say("oee", a=138 / 160, p=13 * 8 / 138, q=12 / 13, oee=12 * 8 / 160)
    say("kanban", a_day=8 / 16, cards=float(math.ceil(0.5 * 3 * 1.2)))
    say("reorder", safety=1.645 * 18 * math.sqrt(10), point=600 + 1.645 * 18 * math.sqrt(10))
    say("order quantity", a_year=15000, order=40.0, hold=.3, q=math.sqrt(2 * 15000 * 40 / .3),
        orders=15000 / 2000, cost=15000 / 2000 * 40 + 2000 / 2 * .3)
    say("joint time", normal=0.95 * (2.15 + 1.23 + 0.44), std=1.15 * 0.95 * (2.15 + 1.23 + 0.44),
        all24=24 * 1.15 * 0.95 * (2.15 + 1.23 + 0.44) / 60)


# ------------------------------------------------------------ B. planning
OCC = {2: 1 / 2000, 3: 1 / 500, 5: 1 / 50}               # chance a skid (A-437, teaching scale)
MISS = {3: 0.10, 5: 0.40, 6: 0.50, 7: 0.70, 8: 0.80}     # chance the checks miss it
LOSS = {5: 10.0, 8: 200.0, 9: 1000.0, 10: 2000.0}        # k u, without harm to people


def fmea() -> None:
    rows = src.FMEA
    by_rpn = sorted(rows, key=lambda r: -qa.rpn(r["s"], r["o"], r["d"]))
    # severity group first (9-10, 7-8, the rest), RPN inside the group
    by_sev = sorted(rows, key=lambda r: (-qa.severity_class(r["s"]), -qa.rpn(r["s"], r["o"], r["d"])))
    say("fmea by rpn", order=" > ".join(f"{r['mode']}={qa.rpn(r['s'], r['o'], r['d'])}" for r in by_rpn))
    say("fmea by severity", order=" > ".join(f"{r['mode']}={qa.rpn(r['s'], r['o'], r['d'])}" for r in by_sev))
    for name, s, o, d in (("bond", 9, 2, 5), ("desiccant", 5, 3, 6), ("cone", 10, 2, 7),
                          ("die", 8, 3, 6), ("wire", 5, 5, 3)):
        say(f"risk {name}", rpn=s * o * d, per_skid=OCC[o] * MISS[d] * LOSS[s],
            in_skids=1 / (OCC[o] * MISS[d]))
    products = {a * b * c for a in range(1, 11) for b in range(1, 11) for c in range(1, 11)}
    say("rpn values", distinct=len(products), triples=1000)
    say("coverage", modes=len(rows), rows=5)


# ------------------------------------------------------------ C. measurement
CHECKS = {8: 70.4, 9: 69.8, 10: 70.6, 11: 70.1, 16: 61.1}      # analyser, N m, at a setting of 70


def wrench() -> None:
    tol, u = 7.0, 2.8
    say("tur", tur=tol / u, low=70 - tol + u, high=70 + tol - u, better=tol / 0.7)
    drop = CHECKS[16] / 70
    say("wrench", reading=CHECKS[16], pct=100 * (1 - drop), below_limit=63 - CHECKS[16],
        p_inside=1 - qa.phi((63 - CHECKS[16]) / (u / 2)), year=math.exp(-365 / 400),
        resist_factor=drop ** -0.5, predicted=12.4 * drop ** -0.5)
    say("suspect", last_good=11, found=16, days=5,
        by_tool=",".join(k for k, g in src.GENEALOGY.items()
                         if g["tool"] == "TW-14" and g["op40"][1] > 11))
    for r in (0.95, 0.90, 0.80):
        say(f"interval {r}", days=-400 * math.log(r))


def gauge() -> None:
    for name, data in (("hand", src.GRR), ("fixture", src.GRR_FIXTURE)):
        g = qa.grr_anova(data)
        sg = math.sqrt(g["repeatability"] + g["reproducibility"])
        x = np.asarray(data)
        diff = x[:, :, 0] - x[:, :, 1]
        say(f"grr {name}", repeat_var=g["repeatability"], reprod_var=g["reproducibility"],
            part_var=g["part"], sd_repeat=math.sqrt(g["repeatability"]),
            sd_reprod=math.sqrt(g["reproducibility"]), sd_gauge=sg, sd_part=math.sqrt(g["part"]),
            pct=g["grr_pct"], var_share=g["grr_pct"] ** 2 / 100,
            repeat_by_pairs=float(np.mean(diff ** 2) / 2),
            mean_a=float(x[:, 0].mean()), mean_b=float(x[:, 1].mean()), mean_c=float(x[:, 2].mean()))
        means = x.mean((0, 2))
        rep = float(np.mean(diff ** 2) / 2)
        hand = float(means.var(ddof=1)) - rep / 20
        say(f"inspectors {name}", var_means=float(means.var(ddof=1)), minus=rep / 20, var=hand,
            sd=math.sqrt(hand))
        process = stdev([v for s in GOOD for v in src.RESIST[s]])
        say(f"gauge against the process {name}", pct=100 * sg / process)
    one = src.GRR[0]
    say("grr joint 1", values=str(one).replace(", ", " "))
    # the same process seen through two instruments
    sp = math.sqrt(stdev([v for s in GOOD for v in src.RESIST[s]]) ** 2 - (U_NEW / 2) ** 2)
    for u in (U_NEW / 2, U_CH4 / 2):
        s = math.hypot(sp, u)
        say(f"seen through u={u:.3g}", process_sd=sp, seen_sd=s, cpk=(LIMIT - 12.44) / (3 * s))


def near_limit() -> None:
    u = U_NEW / 2
    for reading, uu in ((19.9, u), (19.5, u), (19.0, u), (18.6, u), (19.0, 1.0), (18.6, 1.0), (18.0, 1.0)):
        say(f"reading {reading} u {uu:.3g}", p_over=100 * (1 - qa.phi((LIMIT - reading) / uu)))
    parts = [0.10, 0.1 / math.sqrt(12), 0.11, 0.16, 0.08]
    say("budget", u=math.sqrt(sum(p * p for p in parts)), U=2 * math.sqrt(sum(p * p for p in parts)),
        limit_accept=LIMIT - 0.5)
    without = math.sqrt(sum(p * p for p in parts[1:]))
    no_people = math.sqrt(sum(p * p for i, p in enumerate(parts) if i != 3))
    say("budget better", perfect_meter=2 * without, same_inspector=2 * no_people)


# ------------------------------------------------------------ D. the process
def cpk_interval(cpk: float, n: int, conf: float = .90) -> tuple[float, float]:
    """Exact interval of a one-sided Cpk (noncentral t distribution)."""
    t = 3 * math.sqrt(n) * cpk

    def solve(p: float) -> float:
        lo, hi = 0.0, 20.0
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if stats.nct.cdf(t, n - 1, 3 * math.sqrt(n) * mid) > p else (lo, mid)
        return lo
    return solve((1 + conf) / 2), solve((1 - conf) / 2)


def capability() -> dict:
    good = [v for s in GOOD for v in src.RESIST[s]]
    bad = [v for s in SUSPECT for v in src.RESIST[s]]
    res = {}
    for name, v in (("good", good), ("suspect", bad)):
        m, s, _, k = qa.cp_cpk(v, None, LIMIT)
        n = len(v)
        low, high = cpk_interval(k, n)
        res[name] = (m, s, k, n)
        say(f"capability {name}", n=n, mean=m, sd=s, z=(LIMIT - m) / s, cpk=k,
            ppm=qa.ppm_out(m, s, None, LIMIT), low=low, high=high, max=max(v),
            over_low=72 * float(stats.norm.sf(3 * low)), over_high=72 * float(stats.norm.sf(3 * high)))
    m, s, k, _ = res["suspect"]
    share = qa.ppm_out(m, s, None, LIMIT) / 1e6
    say("expected over", of72=72 * share, none=(1 - share) ** 72, z62=(62 - m) / s,
        rise=m / res["good"][0], rise_uohm=m - res["good"][0])
    say("five found", chance_poisson=float(stats.poisson.sf(4, 72 * share)), bench_cell_72=72 * float(
        stats.norm.sf((20 - 16.1) / 1.14673)))
    say("share found", p=5 / 72, low=float(stats.beta.ppf(.05, 5, 68)), high=float(stats.beta.ppf(.95, 6, 67)))
    for z in (3, 4, 5):
        say(f"tail z={z}", ppm=1e6 * (1 - qa.phi(z)), cpk=z / 3)
    pull = pull_force()                                        # crimp pull test, kN (A-436)
    m2, s2 = mean(pull), stdev(pull)
    k2 = (m2 - 4.4) / (3 * s2)
    p2 = qa.phi((4.4 - m2) / s2)
    say("crimp", mean=m2, sd=s2, z=(m2 - 4.4) / s2, cpk=k2, ppm=1e6 * p2, in540=10 * ENDS * p2,
        need_mean=4.4 + 4 * s2, need_sd=(m2 - 4.4) / 4,
        n=len(pull), low=cpk_interval(k2, len(pull))[0], high=cpk_interval(k2, len(pull))[1])
    # how far off can Cpk be with 10 or 35 readings? simulation of the good process
    rng = np.random.default_rng(401)
    for n in (10, 35, 100):
        x = rng.normal(res["good"][0], res["good"][1], (40000, n))
        c = (LIMIT - x.mean(1)) / (3 * x.std(1, ddof=1))
        say(f"cpk scatter n={n}", p05=float(np.quantile(c, .05)), p95=float(np.quantile(c, .95)))
    return res


def chart() -> dict:
    base = [src.RESIST[f"S-{k:02d}"] for k in range(1, 5)]
    lim = qa.xbar_r_limits(base)
    d2, d3 = qa.d2_d3(5)
    say("range factor", d4=1 + 3 * d3 / d2, **{f"d2_{k}": qa.d2_d3(k)[0] for k in (2, 3, 4, 5)})
    say("chart", centre=lim["x_centre"], rbar=lim["r_centre"], sigma=lim["sigma"], d2=d2,
        se=lim["sigma"] / math.sqrt(5), ucl=lim["x_ucl"], lcl=lim["x_lcl"], r_ucl=lim["r_ucl"],
        ranges=" ".join(f"{max(b) - min(b):.1f}" for b in base))
    rows = []
    for k, s in enumerate(src.SERIALS, 1):
        v = src.RESIST[s]
        rows.append((k, round(mean(v), 2), round(max(v) - min(v), 2), max(v)))
        say(f"chart {s}", mean=mean(v), range=max(v) - min(v), max=max(v),
            out=mean(v) > lim["x_ucl"] or mean(v) < lim["x_lcl"])
    csv("ch40-r-xbar.csv", "k,mean,range,max", rows)
    csv("ch40-r-joints.csv", "k,r", [(k + (i - 2) * 0.09, v) for k, s in enumerate(src.SERIALS, 1)
                                      for i, v in enumerate(src.RESIST[s])])
    p0 = 2 * (1 - qa.phi(3))
    say("false alarm", p=p0, arl=1 / p0, ten=1 - (1 - p0) ** 10, two_sigma=2 * (1 - qa.phi(2)),
        two_sigma_arl=1 / (2 * (1 - qa.phi(2))), two_sigma_ten=1 - (1 - 2 * (1 - qa.phi(2))) ** 10)
    se = lim["sigma"] / math.sqrt(5)
    for d in (0.5, 1.0, 1.5, 2.0):
        p = 1 - qa.phi(3 - d * math.sqrt(5)) + qa.phi(-3 - d * math.sqrt(5))
        say(f"arl shift {d}", p=p, arl=1 / p, uohm=d * lim["sigma"])
    wrench_only = 12.4 * (70 / 61.1) ** 0.5 - 12.4
    p = 1 - qa.phi((lim["x_ucl"] - lim["x_centre"] - wrench_only) / se)
    say("arl wrench only", shift=wrench_only, p=p, arl=1 / p)
    # limits from four skids are themselves uncertain
    rng = np.random.default_rng(402)
    g = rng.normal(0, 1, (20000, 4, 5))
    xb = g.mean((1, 2))
    r = (g.max(2) - g.min(2)).mean(1)
    a2 = 3 / (d2 * math.sqrt(5))
    up, lo = xb + a2 * r, xb - a2 * r
    ph = np.vectorize(qa.phi)
    pfa = 1 - ph(up * math.sqrt(5)) + ph(lo * math.sqrt(5))
    say("limits from four", p_median=float(np.median(pfa)), p_90=float(np.quantile(pfa, .9)),
        ucl_low=float(lim["x_centre"] + lim["sigma"] * np.quantile(up, .05)),
        ucl_high=float(lim["x_centre"] + lim["sigma"] * np.quantile(up, .95)))
    return lim


def components() -> None:
    for name, names in (("good", GOOD), ("all", src.SERIALS)):
        x = np.array([src.RESIST[s] for s in names])
        msb = 5 * x.mean(1).var(ddof=1)
        msw = x.var(1, ddof=1).mean()
        vb = max(0.0, (msb - msw) / 5)
        say(f"components {name}", between=vb, within=float(msw), share=100 * vb / (vb + msw),
            var_means=float(x.mean(1).var(ddof=1)), msw_over_5=float(msw / 5))


# WEEKS: (tests, first-pass failures) of the factory acceptance test, week by week
def pchart() -> None:
    n = sum(a for a, _ in WEEKS)
    d = sum(b for _, b in WEEKS)
    p = d / n
    rows = []
    for k, (a, b) in enumerate(WEEKS, 1):
        ucl = p + 3 * math.sqrt(p * (1 - p) / a)
        rows.append((k, round(b / a, 4), round(ucl, 4)))
        say(f"pchart week {k}", tests=a, fails=b, share=b / a, ucl=ucl)
    a9, b9 = WEEKS[8]
    q = (d - b9) / (n - a9)
    tail = sum(math.comb(a9, k) * q ** k * (1 - q) ** (a9 - k) for k in range(b9, a9 + 1))
    say("pchart", tests=n, fails=d, p=p, without=q, chance_week9=tail)
    csv("ch40-r-pchart.csv", "week,share,ucl", rows)


# ------------------------------------------------------------ E. sample, all or none
def hyper(N: int, D: int, n: int, c: int) -> float:
    return sum(math.comb(D, k) * math.comb(N - D, n - k) for k in range(min(c, n, D) + 1)) / math.comb(N, n)


def sampling() -> None:
    N = 600
    n, c = qa.find_plan(0.01, 0.05)
    say("plan", n=n, c=c, good=qa.p_accept(n, c, .01), bad=qa.p_accept(n, c, .05))
    for n1, c1 in ((20, 0), (50, 1), (132, 3)):
        say(f"plan {n1}/{c1}", good=qa.p_accept(n1, c1, .01), bad=qa.p_accept(n1, c1, .05),
            half=qa.p_accept(n1, c1, .02))
    step = {cc: next((k for k in range(1, 400) if qa.p_accept(k, cc, .05) <= .10), None) for cc in range(4)}
    for cc, k in step.items():
        say(f"plan search c={cc}", n_for_bad=k, good=qa.p_accept(k, cc, .01))
    # the lot that is really bought: 600 lugs
    best = None
    for k in range(1, 400):
        for cc in range(0, 6):
            if hyper(600, 30, k, cc) <= .10 and hyper(600, 6, k, cc) >= .95:
                best = (k, cc)
                break
        if best:
            break
    say("plan lot 600", n=best[0], c=best[1], good=hyper(600, 6, *best), bad=hyper(600, 30, *best),
        same132_good=hyper(600, 6, 132, 3), same132_bad=hyper(600, 30, 132, 3))
    csv("ch40-r-oc.csv", "p,a,b,c", [(round(100 * p, 2), round(qa.p_accept(20, 0, p), 4),
                                       round(qa.p_accept(50, 1, p), 4), round(qa.p_accept(132, 3, p), 4))
                                      for p in np.arange(0, .1001, .0025)])
    for n1, k in ((54, 1.94), (55, 1.95)):                  # by measurement: accept if (limit - mean)/s >= k
        good, bad = (float(1 - stats.nct.cdf(k * math.sqrt(n1), n1 - 1, math.sqrt(n1) * stats.norm.isf(p)))
                     for p in (.01, .05))
        say(f"variables plan {n1}", k=k, good=good, bad=bad)
    aoq = [(p, p * qa.p_accept(132, 3, p) * (N - 132) / N) for p in np.arange(0, .1, .0005)]
    pk = max(aoq, key=lambda t: t[1])
    say("aoq", worst=100 * pk[1], at=100 * pk[0], at5=100 * .05 * qa.p_accept(132, 3, .05) * (N - 132) / N)


def miss() -> None:
    for bad in (1, 2, 3):
        say(f"five of 24 with {bad} bad", miss=hyper(24, bad, 5, 0))
    minutes = 4.0
    k1 = 2 * minutes / 60 * LABOUR
    energy = EVENT["mw"] * EVENT["cf"] * 24 * EVENT["days"]
    event = energy * EVENT["price"] / 1000 + EVENT["repair"] + EVENT["checks"]
    k2 = F_FAIL * event
    say("event", mwh=energy, energy_ku=energy * EVENT["price"] / 1000, total=event)
    say("all or none joints", k1=k1, k2=k2, ratio=k1 / k2, one_in=k2 / k1,
        all240=240 * k1, per_skid=24 * k1, hours_skid=24 * minutes / 60)
    for p in (0.0002, 0.001, 0.02):
        say(f"joint policy p={p}", none=240 * p * k2, all=240 * k1,
            sample=50 * k1 + 190 * p * k2)
    for name, a, b, p in (("relay", .40, 45., .03), ("mv insulation", .15, 60., .002),
                          ("nameplate", .02, .3, .05), ("torque marks", .05, 20., .004)):
        say(f"kp {name}", ratio=a / b, p=p, rule="all" if p > a / b else "none",
            all=a, none=p * b)


# escape chain of a weak joint (over 20 micro-ohm, or on its way there)
P0 = 0.02                                     # weak joints made, today (A-440)
LOOK, METER, FIVE, SITE = 0.10, 0.95, 5 / 24, 0.50   # share each check finds
FIX = dict(station=0.05, fat=0.6, site=6.0)   # k u to put one weak joint right


def chain(p: float, station: float, extra: float, joints: int = 240) -> dict:
    """station: share found in S3; the factory test always reads five joints a skid."""
    made = joints * p
    left = made
    row = dict(made=made)
    fixing = 0.0
    for stage, see in (("station", station), ("fat", FIVE), ("site", SITE)):
        found = left * see
        fixing += found * FIX[stage]
        left -= found
        row[stage] = found
        row[f"{stage}_ku"] = found * FIX[stage]
    row.update(service=left, fail=left * F_FAIL, cost_event=left * F_FAIL * 63.4, spent=extra)
    row["cost"] = extra + fixing + row["cost_event"]
    return row


def escape() -> None:
    k1 = 2 * MEASURE_MIN / 60 * LABOUR
    five = 50 * k1                            # the five readings of the factory test
    full = five + 240 * k1                    # and all joints in S3
    prevent = 3.0                             # k u: shift checks, cleaning signature, training
    cases = {"today": (P0, LOOK, five), "measure all": (P0, METER, full),
             "prevent half": (P0 / 2, LOOK, five + prevent),
             "prevent nine tenths": (P0 / 10, LOOK, five + prevent),
             "both": (P0 / 10, METER, full + prevent)}
    for name, (p, see, extra) in cases.items():
        say(f"escape {name}", **chain(p, see, extra))
    # how small must p be so that today's checks let through as few as measuring all?
    ratio = (1 - METER) / (1 - LOOK)
    say("escape equal", p=100 * P0 * ratio, cut=1 / ratio)
    a, b = chain(P0, METER, full)["cost"], chain(P0 / 10, METER, full + prevent)["cost"]
    say("prevention on top", saving=a - b)
    unit = (a - full) / P0
    say("prevention pays above", p=100 * prevent / (0.9 * unit))
    say("three modest", three=.3 ** 3, one=.05, common=.2 + .8 * ((.3 - .2) / .8) ** 3)
    one_joint = dict(station=.05, fat=.6, site=6.0, service=F_FAIL * 63.4)
    say("cost by stage", **{k: v / .05 for k, v in one_joint.items()})
    csv("ch40-r-stage.csv", "k,cost", [(k, v) for k, v in enumerate(one_joint.values(), 1)])
    say("cost of quality", prevention=15.0, appraisal=21.0, internal=4.8, external=71.4,
        total=112.2, ext_share=100 * 71.4 / 112.2, prevent_share=100 * 15 / 112.2)


def ladder() -> None:
    read = {"S-04": (1100, 38), "S-09": (1500, 21), "S-01": (2600, 22), "S-10": (1900, 30)}
    for s, (r, t) in read.items():
        say(f"insulation {s}", read=r, at=t, at20=r * 2 ** ((t - 20) / 10))
    made = 1200 / 500 * 10
    say("wiring", made=made, hand=made * .05, hand_fat=made * .05 * .4, tester=made * .001,
        tester_fat=made * .001 * .4, none_fat=made * .4)


# ------------------------------------------------------------ F. the hot joint of S-06
# (serial: build days of OP40, wrench, fitter, cleaning signature, lug lot, link batch, transformer)
GENE = {
    "S-01": ("3-4", "TW-11", "E1", "yes", "L-2205", "K-31", "TX-5101"),
    "S-02": ("5-6", "TW-11", "E1", "yes", "L-2205", "K-31", "TX-5102"),
    "S-03": ("7-8", "TW-14", "E2", "yes", "L-2207", "K-31", "TX-5104"),
    "S-04": ("9-10", "TW-14", "E2", "yes", "L-2207", "K-32", "TX-5103"),
    "S-05": ("12-13", "TW-14", "E3", "no", "L-2208", "K-32", "TX-5106"),
    "S-06": ("13-14", "TW-14", "E3", "no", "L-2208", "K-32", "TX-5105"),
    "S-07": ("15-16", "TW-14", "E3", "no", "L-2208", "K-33", "TX-5107"),
    "S-08": ("17-18", "TW-11", "E1", "yes", "L-2208", "K-33", "TX-5108"),
    "S-09": ("19-20", "TW-15", "E2", "yes", "L-2209", "K-33", "TX-5110"),
    "S-10": ("21-22", "TW-15", "E2", "yes", "L-2209", "K-33", "TX-5109"),
}


def trace() -> None:
    names = ("days", "wrench", "fitter", "cleaned", "lugs", "links", "tx")
    me = dict(zip(names, GENE["S-06"]))
    hits = {}
    for i, name in enumerate(names):
        if name in ("days", "tx"):
            continue
        same = [s for s, g in GENE.items() if g[i] == me[name]]
        if name == "wrench":                         # only after the last good check, day 11
            same = [s for s in same if int(GENE[s][0].split("-")[1]) > 11]
        hits[name] = same
        say(f"forward {name}", value=me[name], n=len(same), skids=" ".join(same))
    union = sorted(set().union(*hits.values()))
    inter = sorted(set.intersection(*map(set, hits.values())))
    say("contain", union=" ".join(union), n_union=len(union), common=" ".join(inter))
    say("contain wrench all", skids=" ".join(s for s, g in GENE.items() if g[1] == "TW-14"))
    say("found on site", weak=5, of=72, share=100 * 5 / 72, of_all=100 * 5 / 240, none_in_three=(
        hyper(24, 3, 5, 0) * hyper(24, 1, 5, 0) ** 2))
    say("without records", skids=10, joints=240, joints_suspect=72, joints_union=24 * len(union))


# workshop trial: 20 joints, torque 70 or 61.1 N m, surface brushed or not
TRUE = {(0, 0): 12.4, (1, 0): 12.4 * (70 / 61.1) ** .5, (0, 1): 12.4 * 1.20,
        (1, 1): 12.4 * 1.20 * (70 / 61.1) ** .5}


def trial() -> dict:
    rng = random.Random(4)
    data = {cell: [round(rng.gauss(m, 0.8), 1) for _ in range(5)] for cell, m in TRUE.items()}
    m = {k: mean(v) for k, v in data.items()}
    s = math.sqrt(mean(stdev(v) ** 2 for v in data.values()))
    a = (m[1, 0] + m[1, 1] - m[0, 0] - m[0, 1]) / 2
    b = (m[0, 1] + m[1, 1] - m[0, 0] - m[1, 0]) / 2
    ab = (m[1, 1] - m[0, 1] - m[1, 0] + m[0, 0]) / 2
    se = 2 * s / math.sqrt(20)
    for k, v in data.items():
        say(f"trial torque_low={k[0]} not_brushed={k[1]}", mean=m[k], sd=stdev(v),
            values=" ".join(map(str, v)))
    say("trial effects", torque=a, brush=b, both=ab, s=s, se=se, t_torque=a / se, t_brush=b / se,
        t_both=ab / se, sum=a + b, share_torque=a / (a + b), ratio=b / a)
    csv("ch40-r-trial.csv", "x,brushed,not_brushed",
        [(0, round(m[0, 0], 2), round(m[0, 1], 2)), (1, round(m[1, 0], 2), round(m[1, 1], 2))])
    say("one at a time", needed=30, note="same precision for two effects without the interaction")
    return data


def action() -> None:
    # how long must the evidence run? zero weak joints in n if the share had stayed p
    for p in (0.02, 0.05):
        for c in (0.90, 0.95):
            say(f"no weak joint p={p} c={c}", n=float(math.ceil(math.log(1 - c) / math.log(1 - p))))
    say("ten skids no weak", p=(1 - .02) ** 240, three=(1 - .02) ** 72)
    k1 = 2 * 4 / 60 * LABOUR
    say("open three skids", joints=72, hours=72 * .25, cost=72 * .25 * 2 * LABOUR)
    say("retrofit", factory_each=.48, site_each=2.16, factory=5 * .48, site=5 * 2.16, two_versions=20.0)
    say("measure 72", cost=72 * k1)


def store() -> None:
    water = 30 * .5 * 10
    say("desiccant", water=water, days=800 / water, six_weeks=42 * water / 1000,
        gel_kg=42 * water / 1000 / .2, sealed_days=800 / (water / 10))


# ------------------------------------------------------------ G. reliability before shipping
def growth() -> None:
    t, T = src.PILOT, src.PILOT_T
    n = len(t)
    logs = sum(math.log(T / x) for x in t)
    b = n / logs
    g = qa.crow_amsaa(t, T)
    say("growth", n=n, sum_ln=logs, beta=b, cum=T / n, now=T / (n * b), check=g["mtbf_now"],
        first_half=sum(x <= T / 2 for x in t), second_half=sum(x > T / 2 for x in t))
    rng = np.random.default_rng(37)               # what the same test would say if it were run again
    est = []
    for _ in range(20000):
        k = rng.poisson(n)
        if k > 1:
            est.append(T / k * float(np.mean(-np.log(rng.random(k)))) / b)
    say("growth scatter", low=float(np.quantile(est, .05)), high=float(np.quantile(est, .95)))
    lam = n / T ** b
    # MTBF now = t^(1-b)/(lam b); reach 1000 h
    need = (1000 * lam * b) ** (1 / (1 - b))
    say("growth need", hours=need, more=need - T, times=need / T)
    say("growth last three", hours=T - 900, fails=3, mtbf=(T - 650) / 3)
    csv("ch40-r-growth.csv", "t,n", [(0, 0)] + [(x, k) for k, x in enumerate(t, 1)] + [(T, n)])
    csv("ch40-r-growthfit.csv", "t,n", [(x, round(lam * x ** b, 3)) for x in range(0, 2001, 40)])


def zero() -> None:
    for c in (.6, .8, .9, .95):
        say(f"zero failures C={c}", factor=-math.log(1 - c), hours=-1000 * math.log(1 - c),
            each_of_ten=-100 * math.log(1 - c))
    say("one failure", factor=float(stats.chi2.ppf(.9, 4) / 2))
    say("zero bad pass", mtbf300=math.exp(-2303 / 300), mtbf1000=math.exp(-2303 / 1000),
        mtbf4000=math.exp(-2303 / 4000))
    # exact lower bound with k failures: Poisson tail
    def bound(k: int, T: float, c: float) -> float:
        lo, hi = 1e-9, 100.0
        for _ in range(200):
            mid = (lo + hi) / 2
            tail = sum(math.exp(-mid) * mid ** i / math.factorial(i) for i in range(k + 1))
            lo, hi = (mid, hi) if tail > 1 - c else (lo, mid)
        return T / lo
    say("returns bound", point=43800 / 4, low95=bound(4, 43800, .95), low90=bound(4, 43800, .90))


def latent() -> None:
    n, share, beta, eta = 60, .02, .7, 300.0
    k = n * share
    rows = []
    for cost in (6.0, 40.0):
        best = None
        for h in range(0, 1001, 4):
            left = k * math.exp(-(h / eta) ** beta)
            c = n * h * .001 + left * cost
            if best is None or c < best[1]:
                best = (h, c, left)
        say(f"burn-in cost {cost:g}", none=k * cost, best_h=best[0], best=best[1], left=best[2])
    for h in (0, 24, 48, 168, 336):
        left = k * math.exp(-(h / eta) ** beta)
        say(f"burn-in {h} h", caught=k - left, left=left, rack=n * h * .001,
            swap=n * h * .001 + 6 * left, trip=n * h * .001 + 40 * left)
        rows.append((h, round(n * h * .001 + 6 * left, 2), round(n * h * .001 + 40 * left, 2)))
    csv("ch40-r-burnin.csv", "h,swap,trip",
        [(h, round(n * h * .001 + 6 * k * math.exp(-(h / eta) ** beta), 3),
          round(n * h * .001 + 40 * k * math.exp(-(h / eta) ** beta), 3)) for h in range(0, 505, 8)])
    say("burn-in failing", h24=1 - math.exp(-(24 / eta) ** beta), h168=1 - math.exp(-(168 / eta) ** beta))
    rate = lambda t: beta / eta * (t / eta) ** (beta - 1)
    say("burn-in rate", h10=rate(10), h1000=rate(1000), ratio=rate(10) / rate(1000))
    for c in (2, 5, 10, 20):
        say(f"cycles {c}", found=1 - math.exp(-.12 * c))
    say("returns", failed=7, of=60, share=7 / 60, rate_ratio=(100 / 4000) ** (.36 - 1))


def strength() -> None:
    for m, s in ((250, 25), (300, 25), (300, 50)):
        z = (m - 148) / math.hypot(s, 15)
        say(f"strength {m}/{s}", factor=m / 148, z=z, p=1 - qa.phi(z))


# ------------------------------------------------------------ H. people and place
def ehs() -> None:
    c, v = .012, 1500.0
    r = 50e3                                    # bleed resistor of chapter 9
    say("dc link", kj=.5 * c * v * v / 1000, four=4 * .5 * c * v * v / 1000, tau=r * c,
        t50=r * c * math.log(v / 50), minutes=r * c * math.log(v / 50) / 60,
        v5=v * math.exp(-300 / (r * c)))
    w = 26.2 * 9.81
    for a in (60, 45, 30):
        say(f"sling {a}", weight=w, leg=qa.sling_leg(w, 2, a), four=qa.sling_leg(w, 4, a))
    litres = 60 * 2 * .25 * 10
    for name, g, keep in (("solvent", 420, 1), ("high solids", 250, 1), ("abated", 420, .2)):
        say(f"paint {name}", litres=litres, kg=litres * g * keep / 1000)
    say("waste", total=2910, hazardous=80, share=100 * 80 / 2910)


# ------------------------------------------------------------ project sheet and worked examples
SPARE = {"S-08": [10.6, 15.0, 11.8, 12.4, 13.4]}


def project() -> None:
    """Sheet MQ-001: the MV termination of the ten skids (data printed in the sheet)."""
    contact = [[24.1, 25.3, 24.6], [25.0, 24.2, 25.7], [24.8, 25.9, 24.4], [25.5, 24.7, 24.9]]
    flat = [x for g in contact for x in g]
    m, s = mean(flat), stdev(flat)
    d2 = qa.d2_d3(3)[0]
    rbar = mean(max(g) - min(g) for g in contact)
    sig = rbar / d2
    new = [28.2, 27.6, 28.9]
    say("project chart", mean=m, sd=s, rbar=rbar, d2=d2, sigma=sig, ucl=m + 3 * sig / math.sqrt(3),
        lcl=m - 3 * sig / math.sqrt(3), new=mean(new), z=(35 - m) / s, cpk=(35 - m) / (3 * s),
        max=max(new))
    k1, k2 = .15, .5 * (35 + 20.4 + 8)
    say("project kp", k1=k1, k2=k2, ratio=k1 / k2, p=.01, rule="all" if .01 > k1 / k2 else "none",
        all30=30 * k1, none30=30 * .01 * k2)
    say("project miss", one_a_skid=2 / 3, )
    say("project risk", rpn_cone=140, rpn_die=144)
    y = [.97, .98, .95]
    say("project yield", rty=qa.rty(y), of30=30 * (1 - .98))
    say("project demo", n95=float(math.ceil(math.log(.05) / math.log(.99))), thirty=.99 ** 30)


def worked() -> None:
    """Three fading examples on a small workshop that makes 40 earth-bond straps a day."""
    ys = [.98, .96, .99, .94]
    say("worked rty", rty=qa.rty(ys), of200=200 * qa.rty(ys))
    say("worked takt", takt=7.5 * 60 / 45, neck=11.0, a_day=7.5 * 60 / 11.0)
    v = [[52, 49, 55, 51], [50, 53, 54, 48], [51, 56, 50, 52], [49, 52, 53, 54], [55, 50, 51, 53]]
    lim = qa.xbar_r_limits(v)
    fl = [x for g in v for x in g]
    m, s, _, k = qa.cp_cpk(fl, None, 70)
    say("worked chart", centre=lim["x_centre"], rbar=lim["r_centre"], d2=qa.d2_d3(4)[0],
        sigma=lim["sigma"], ucl=lim["x_ucl"], lcl=lim["x_lcl"], sd=s, cpk=k)
    say("worked shift", mean=59.0, p=1 - qa.phi((lim["x_ucl"] - 59.0) / (lim["sigma"] / 2)),
        cpk=(70 - 59) / (3 * s), ppm=qa.ppm_out(59, s, None, 70))
    say("worked miss", p=hyper(40, 2, 8, 0))
    say("worked kp", ratio=.004 / 1.6, p=.01)


def exercises() -> None:
    say("ex rty", five=.96 ** 5, need=.90 ** .2)
    say("ex takt", takt=2 * 7.5 * 5 * 4 / 25, rate=300 / 13)
    say("ex little", weeks=12 / 3, wip=3 * 2.5)
    say("ex learning", x2=200 * .9, x4=200 * .81, x3=200 * 3 ** math.log2(.9))
    say("ex interval", days=-300 * math.log(.95))
    say("ex near", p=100 * (1 - qa.phi((100 - 98.5) / 1.0)), accept=100 - 1.645)
    say("ex capability", cpk=min(10.05 - 10.02, 10.02 - 9.95) / (3 * .012),
        ppm=qa.ppm_out(10.02, .012, 9.95, 10.05), centred=qa.ppm_out(10.0, .012, 9.95, 10.05))
    say("ex 13", cpk=(5.20 - 5.06) / (3 * .05), ppm=qa.ppm_out(5.06, .05, 4.80, 5.20),
        centred_cpk=.20 / (3 * .05), centred=qa.ppm_out(5.0, .05, 4.80, 5.20))
    say("ex 17", ratio=.02 / 9, all=800 * .02, none=800 * .0015 * 9)
    fails = (15, 60, 130, 290, 600, 1100)
    lg = sum(math.log(1500 / x) for x in fails)
    say("ex 20", s=lg, beta=6 / lg, cum=1500 / 6, now=1500 / 6 * lg / 6)
    say("ex 22", kj=.5 * .015 * 1200 ** 2 / 1000, tau=12e3 * .015, t=12e3 * .015 * math.log(1200 / 50))
    say("ex 31", chance=.97 ** 120, need=float(math.ceil(math.log(.05) / math.log(.97))))
    say("self capability", z=(20 - 14) / 1.6, cpk=(20 - 14) / 4.8)
    say("ex chart", ucl=50 + 3 * 2 / 2, p53=1 - qa.phi((53 - 52) / 1.0), arl=1 / (1 - qa.phi(1.0)))
    say("ex sampling", p0=.98 ** 60, n95=float(math.ceil(math.log(.05) / math.log(.98))),
        c1=qa.p_accept(80, 1, .05))
    say("ex miss", p=hyper(36, 1, 6, 0), p2=hyper(36, 2, 6, 0))
    say("ex kp", ratio=.03 / 12, all500=500 * .03, none500=500 * .004 * 12)
    say("ex escape", a=.04 * .3 * .4 * .5, of1000=1000 * .04 * .3 * .4 * .5,
        half=.02 * .3 * .4 * .5, better=.04 * .3 * .4 * .25)
    say("ex wrench", torque=54.0 / 70, force=54.0 / 70, resist=(70 / 54.0) ** .5)
    say("ex doe", a=((5.4 - 4.8) + (6.2 - 5.2)) / 2, b=((5.2 - 4.8) + (6.2 - 5.4)) / 2,
        ab=((6.2 - 5.2) - (5.4 - 4.8)) / 2)
    logs = sum(math.log(1000 / x) for x in (20, 70, 160, 380, 800))
    say("ex growth", s=logs, beta=5 / logs, now=1000 / 5 * logs / 5, cum=200.0)
    say("ex zero", hours=-2000 * math.log(.1), each=-2000 * math.log(.1) / 20, passes=math.exp(-4605 / 700))
    say("ex burn", left=3 * math.exp(-(100 / 400) ** .6), caught=3 - 3 * math.exp(-(100 / 400) ** .6))
    say("ex insulation", a=900 * 2 ** 1.2, b=1400 * 2 ** .2)
    say("ex discharge", t=8e3 * .02 * math.log(1100 / 50), kj=.5 * .02 * 1100 ** 2 / 1000)
    say("ex sling", leg=180 / (2 * math.sin(math.radians(50))))
    say("ex desiccant", days=1200 / (20 * .4 * 12))
    say("ex coq", now=6 + 14 + 9 + 41, after=12 + 14 + 6 + 15)
    say("ex pareto", share=100 * (22 + 13) / 50)
    say("ex joint heat", w=1323.0 ** 2 * 18e-6, k=1323.0 ** 2 * 18e-6 / 1.5)
    say("ex frame", save=100 * 1.5 - 160)


def main() -> None:
    OUT.clear()
    for fn in (line, calendar, fmea, wrench, gauge, near_limit, capability, chart, components, pchart, sampling,
               miss, escape, ladder, trace, trial, action, store, growth, zero, latent, strength, ehs,
               project, worked, exercises):
        OUT.append(f"# {fn.__name__}")
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
