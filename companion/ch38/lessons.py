"""Chapter 38 (rewrite): every number of the lessons, the project sheet and the
exercises that the older scripts do not print, plus the data of the figures.

Registers, hours, rates and return shares are teaching values (A-417 to A-424).
Ratings, masses, sections and requirement texts are those of chapters 9, 17,
18, 23, 25, 28, 30, 31 and 34; each is named where it enters.

Run from the project root:   python -m companion.ch38.lessons
Writes companion/ch38/expected/lessons.txt and diagrams/data/ch38-r-*.csv.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from companion.ch38 import examples_s, sources as src
from companion.ch38.common import EXPECTED, HERE, csv
from companion.ch38.examples_t import wording
from plantp import docctl as dc

OUT: list[str] = []
TODAY = 40                        # status date: week 40 of the detailed design
RATE = 0.095                      # k u an hour of engineering (A-422)
UNIT_EXTRA = 6                    # k u a transformer for the site clause, until the maker offers (A-422)


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------- A. register
def register() -> dict:
    docs = src.DOCS
    by = Counter(d["status"] for d in docs)
    scheme = [d["id"] for d in docs if not dc.id_ok(d["id"])]
    revs = [(d["id"], d["rev"], d["status"]) for d in docs if not dc.rev_ok(d["rev"], d["status"])]
    noname = [d["id"] for d in docs if d["status"] in ("APP", "IFC") and not d["approved_by"]]
    owner = [d["id"] for d in docs if not d["owner"]]
    say("register", n=len(docs), **by)
    say("register findings", numbers=len(scheme), revisions=len(revs), no_checker=len(noname),
        no_owner=len(owner), total=len(scheme) + len(revs) + len(noname) + len(owner),
        documents=len({*scheme, *(x[0] for x in revs), *noname, *owner}))
    table = Counter((dc.parse_id(d["id"])["discipline"], d["status"]) for d in docs if dc.id_ok(d["id"]))
    for dis in ("ELE", "CIV", "CTL", "MEC", "GEN", "PRJ"):
        row = {s: table[(dis, s)] for s in ("WIP", "IFR", "IFA", "APP", "IFC")}
        say(f"maturity {dis}", **row, sum=sum(row.values()), ifc=100 * row["IFC"] / sum(row.values()))
    say("maturity counted", total=sum(table.values()), lost=len(docs) - sum(table.values()))
    due = [d for d in docs if d["planned_week"] < TODAY]
    late = [d for d in due if d["status"] != "IFC"]           # the plan is "issued for construction"
    early = [d for d in late if d["status"] in ("WIP", "IFR")]   # not even sent for approval
    say("late", n=len(late), of=len(due), pct=100 * len(late) / len(due), before_approval=len(early),
        **{s: sum(d["status"] == s for d in late) for s in ("WIP", "IFR", "IFA", "APP")})
    by_dis = {}
    for dis in ("ELE", "CIV", "CTL", "MEC", "GEN", "PRJ"):
        rows = [d for d in late if dc.id_ok(d["id"]) and d["id"][4:7] == dis]
        by_dis[dis] = Counter(d["status"] for d in rows)
        say(f"late {dis}", n=len(rows), **{s: by_dis[dis][s] for s in ("WIP", "IFR", "IFA", "APP")},
            wip_not_due=sum(d["status"] == "WIP" and d["planned_week"] >= TODAY for d in docs
                            if dc.id_ok(d["id"]) and d["id"][4:7] == dis))
    bad = [k for k, h in src.HISTORY.items()
           if any(not dc.transition_ok(a, b) for a, b in zip(h, h[1:]))]
    say("histories", n=len(src.HISTORY), forbidden=len(bad), which="/".join(bad))
    return dict(by=by, table=table, late=len(late), by_dis=by_dis)


P_BACK = {"ELE": 0.25, "CIV": 0.15, "CTL": 0.30, "MEC": 0.10}
REVIEW, REVISE = 2.0, 1.0        # weeks; the last round needs no revision


def cycles() -> dict:
    out = {}
    for dis, p in P_BACK.items():
        out[dis] = (1 / (1 - p), REVIEW / (1 - p) + REVISE * p / (1 - p), p ** 2)
        say(f"cycle {dis}", p=p, rounds=out[dis][0], weeks=out[dis][1], third=100 * p * p)
    say("cycle ELE drawings", n=34, third=34 * P_BACK["ELE"] ** 2)
    m = (0.55 * 14 + 0.25 * 28 + 0.17 * 42) / 0.97
    say("measured cycle", days=m, second=25 / 45, third=17 / 20)
    return out


def queue() -> dict:
    weeks = list(range(30, 53))
    arr = [18 + 14 * math.exp(-((w - 42) / 5.0) ** 2) for w in weeks]
    out = {}
    for cap in (25.0, 30.0):
        b = examples_s.backlog(arr, cap)
        k = max(range(len(b)), key=b.__getitem__)
        first = next(w for w, x in zip(weeks, b) if x > 0)
        gone = next((w for w, x in zip(weeks[k:], b[k:]) if x <= 0), None)
        out[cap] = (b[k], weeks[k])
        say(f"queue {cap:.0f}", peak=b[k], week=weeks[k], last_waits=b[k] / cap, first=first, gone=gone, end=b[-1])
    say("arrivals", peak=max(arr), above25=sum(a > 25 for a in arr))
    csv("ch38-r-queue.csv", "week,arrivals,cap25,cap30",
        [(w, round(a, 2), round(x, 2), round(y, 2)) for w, a, x, y in
         zip(weeks, arr, examples_s.backlog(arr, 25.0), examples_s.backlog(arr, 30.0))])
    return out


# ------------------------------------------------- B. requirements, interfaces
REQ_ROWS = src.REQ_ROWS


def requirements() -> dict:
    n = len(REQ_ROWS)
    d, m, e = (sum(bool(r[k]) for r in REQ_ROWS) for k in (2, 3, 4))
    say("rvtm split", rows=n, design=d, method=m, evidence=e, design_pct=100 * d / n,
        method_pct=100 * m / n, evidence_pct=100 * e / n)
    whole: dict[str, list] = {}
    for r in REQ_ROWS:
        whole.setdefault(r[0][:3], []).append(r)
    dw = sum(any(r[2] for r in v) for v in whole.values())
    mw = sum(any(r[3] for r in v) for v in whole.values())
    ew = sum(any(r[4] for r in v) for v in whole.values())
    say("rvtm whole", rows=len(whole), design=dw, method=mw, evidence=ew, design_pct=100 * dw / 12,
        method_pct=100 * mw / 12)
    double = [k for k, v in whole.items() if len(v) > 1]
    say("split rows", double="/".join(double))
    flagged = {r: wording(t) for r, t in WORDING}
    say("wording", n=len(WORDING), flagged=sum(bool(v) for v in flagged.values()),
        which="/".join(k for k, v in flagged.items() if v))
    return dict(split=(n, d, m, e), whole=(len(whole), dw, mw, ew), flagged=flagged)


# four sentences of the lesson; the third passes the program and is still useless
WORDING = [
    ("a", "The auxiliary supply shall be adequate for operation."),
    ("b", "The plant shall follow a curtailment order within 60 s and shall record it."),
    ("c", "The plant shall limit export to 100 MW."),
    ("d", "Noise at the camp shall be approximately 45 dB."),
    ("e", "Protection shall clear a fault within 120 ms."),
]


def interface() -> dict:
    amp = {s: s * 1e6 / (math.sqrt(3) * 600) for s in (5.0, 5.5)}
    say("inverter current", a50=amp[5.0], a55=amp[5.5], cables50=math.ceil(amp[5.0] / 620),
        cables55=math.ceil(amp[5.5] / 620), exact55=amp[5.5] / 620, load8=amp[5.5] / 8, load9=amp[5.5] / 9)
    budget = (HERE.parents[0] / "ch09/expected/i_budget.txt").read_text(encoding="utf-8")
    parts = [float(x) for x in re.findall(r"([\d.]+) kW \(", budget)]      # seven losses of chapter 9
    say("inverter heat", parts=len(parts), total=sum(parts))
    states = Counter(bool(missing) for *_, missing in src.ICD)
    say("icd", items=len(src.ICD), agreed=states[False], open=states[True],
        which="/".join(str(k) for k, r in enumerate(src.ICD, 1) if r[-1]))
    say("fans", hours=24 * 3, mean_mw=111e3 / 10 / 8760, mwh=72 * 111e3 / 10 / 8760,
        money=72 * 111e3 / 10 / 8760 * 0.070)
    return amp


# ------------------------------------------------------- C. drawings, revision
SCHEDULE = {  # (mm2, km): ch 18 first choice (rev 1), ch 23 schedule (rev 2)
    "=WS1-W1": ((240, 1.10), (630, 1.88)), "=WS1-W2": ((240, 1.20), (400, 1.20)),
    "=WS1-W3": ((240, 0.60), (240, 0.60)), "=WS1-W4": ((240, 0.60), (240, 0.60)),
    "=PVF2-W3": ((240, 0.70), (240, 0.75)), "=PVF2-W5": ((240, 0.30), None),
}
NOTED = {("=WS1-W1", "mm2"), ("=WS1-W2", "mm2")}
TITLES = {   # what the title block of five sample drawings lacks
    "one-line diagram": [], "wiring of block 7": ["scale"],
    "data ring 2": ["legend", "references"], "foundation of block 7": ["revision", "checker"],
    "controller panel": ["references"],
}


def revision() -> list:
    found = []
    for tag, (a, b) in SCHEDULE.items():
        if b is None:
            found.append((tag, "row"))
            continue
        found += [(tag, f) for f, x, y in zip(("mm2", "km"), a, b) if x != y]
    silent = [f for f in found if f not in NOTED]
    say("revision diff", changes=len(found), noted=len(found) - len(silent), silent=len(silent),
        which="/".join(f"{t}:{f}" for t, f in silent))
    r = {240: 0.160, 400: 0.0997, 630: 0.0613}                        # ohm/km at 90 C, ch 24
    share = {"=WS1-W1": 1.0, "=WS1-W2": 0.75, "=WS1-W3": 0.5, "=WS1-W4": 0.25}

    def loss(k):
        return 3 * 368 ** 2 * sum(r[SCHEDULE[t][k][0]] * SCHEDULE[t][k][1] * s ** 2
                                  for t, s in share.items()) / 1e3
    w1 = 3 * 368 ** 2 * r[630] / 1e3
    say("string loss kW", rev1=loss(0), rev2=loss(1), rev2_old_length=loss(1) - w1 * 0.78, w1_extra=w1 * 0.78,
        hidden_pct=100 * w1 * 0.78 / loss(1))
    say("titles", drawings=len(TITLES), gaps=sum(map(len, TITLES.values())), complete=sum(not v for v in TITLES.values()))
    return found


# ------------------------------------------------------------- D. one number
def numbers() -> dict:
    say("tower", shell1=341, with1=341 * 1.12, shell2=341 + 32, with2=(341 + 32) * 1.12,
        effective=271 + 0.24 * 417)
    say("section 1", first=122.2, thick=122.2 + 10.6, with_parts=(122.2 + 10.6) * 1.12,
        short=(122.2 + 10.6) * 0.12)
    say("unit plate", at40_light=5.16737, at40_dark=4.87941, at45_light=5.41045, need=5.05981,
        margin_light=100 * (5.16737 / 5.05981 - 1), short_dark=100 * (1 - 4.87941 / 5.05981), margin_clause=100 * (5.5 / 5.05981 - 1),
        plate_needed=5.96048, plate_dark=6.31)                                       # ch 25 lessons
    cur = [("=PVF2-3-T1", 5.5, 5.6), ("=T1-Q2", 1600, 1250), ("station battery", 300, 250),
           ("tower section 1", 149, 124), ("=WS1-W1", 630, 240)]
    for t, a, b in cur:
        say(f"pair {t}", now=a, other=b)
    return {}


def stale() -> list:
    out = dc.stale_references(src.CURRENT, src.REFS)
    say("stale", links=len(src.REFS), found=len(out), old=sum(x[3] is not None for x in out),
        unknown=sum(x[3] is None for x in out))
    return out


C018_ROOT = "DC load list"
C018 = {   # station battery 250 -> 300 Ah (chapters 23 and 34); graph and hours are teaching values
    C018_ROOT: ["battery calculation", "charger data sheet"],
    "battery calculation": ["DC one-line", "charger data sheet", "battery room layout",
                            "purchase specification", "DC fault and fuse check"],
    "DC fault and fuse check": ["DC board drawing"],
    "DC one-line": ["DC board drawing"],
    "charger data sheet": ["DC board drawing", "AC load list"],
    "battery room layout": ["ventilation calculation", "floor load check"],
    "DC board drawing": ["cable schedule"],
    "purchase specification": ["FAT procedure"],
    "AC load list": [], "ventilation calculation": [], "floor load check": [],
    "cable schedule": [], "FAT procedure": [],
}
C018_H = {C018_ROOT: 2, "battery calculation": 8, "DC one-line": 4, "charger data sheet": 4,
          "battery room layout": 10, "DC fault and fuse check": 6, "purchase specification": 6,
          "DC board drawing": 6, "AC load list": 3, "ventilation calculation": 6, "floor load check": 8,
          "cable schedule": 4, "FAT procedure": 3}


def levels(graph: dict[str, list[str]], root: str) -> dict[str, int]:
    """Shortest distance of every document from the changed one."""
    dist = {root: 0}
    for d in [root, *dc.impacted(graph, root)]:
        for n in graph.get(d, []):
            dist.setdefault(n, dist[d] + 1)
    return dist


def graph_of(arrows, stop=frozenset()) -> dict[str, list[str]]:
    """Arrows as a graph; a document signed "no effect" passes nothing on."""
    g: dict[str, list[str]] = {}
    for a, b, _ in arrows:
        if a not in stop:
            g.setdefault(a, []).append(b)
    return g


def change() -> dict:
    full = levels(graph_of(src.ARROWS), src.ROOT)
    met = levels(graph_of(src.ARROWS, src.NO_EFFECT), src.ROOT)       # documents that are opened
    fixed = [d for d in met if d not in src.NO_EFFECT]
    look, fix = len(met) * src.LOOK_H, sum(src.CORRECT_H[d] for d in fixed)
    h = look + fix
    say("C-017", list=len(full), opened=len(met), corrected=len(fixed), look_h=look, correct_h=fix, hours=h,
        rework=h * RATE, units=10 * UNIT_EXTRA, total=h * RATE + 10 * UNIT_EXTRA)
    for k in range(max(met.values()) + 1):
        row = [d for d in met if met[d] == k]
        say(f"C-017 distance {k}", documents=len(row), look=len(row), correct=sum(src.CORRECT_H[d] for d in row if d in fixed))
    ceiling = len(full) * src.LOOK_H + sum(src.CORRECT_H[d] for d in full)
    say("C-017 ceiling", documents=len(full), hours=ceiling, saved=ceiling - h)
    three = ("equipment list", "transformer data sheet", "one-line diagram")          # what Kaveh knows
    k3 = sum(src.CORRECT_H[d] for d in three) + 3 * src.LOOK_H
    say("C-017 three", hours=k3, missed_docs=len(met) - 3, missed_h=h - k3, missed_pct=100 * (h - k3) / h)
    two = levels(C018, C018_ROOT)
    h2 = sum(C018_H[d] for d in two)
    say("C-018", documents=len(two), hours=h2, rework=h2 * RATE, price=9, total=h2 * RATE + 9)
    for k in range(max(two.values()) + 1):
        row = [d for d in two if two[d] == k]
        say(f"C-018 distance {k}", documents=len(row), hours=sum(C018_H[d] for d in row))
    say("C-018 battery", minutes=240 - 2, need=(150 + 44.7 * 238 + 100) / 60 * 1.11 * 1.25 * 1.10,
        charger=44.7 + 1.1 * 300 / 10, old_need=(150 + 40 * 238 + 100) / 60 * 1.11 * 1.25 * 1.10)
    say("C-018 time", request=30, order=36, work=3, left=36 - 30 - 3)
    for name, m in examples_s.STAGES:
        say(f"stage {name}", factor=m, money=h * RATE * m / 10)
    grid = {"grid bay CT ratio": ["line differential settings", "plant-end protection study"],
            "line differential settings": ["intertrip test", "relay settings file"],
            "plant-end protection study": ["relay settings file", "one-line diagram"],
            "relay settings file": ["FAT procedure"]}
    say("grid change", documents=len(dc.impacted(grid, "grid bay CT ratio")))
    return dict(full=full, met=met, hours=h, two=two, hours2=h2)


# --------------------------------------------------------------- E. control
def earned() -> dict:
    docs = src.DOCS
    bac = sum(d["hours"] for d in docs)
    due = sum(d["hours"] for d in docs if d["planned_week"] <= 40)
    credit = src.CREDIT["IFC"]
    pv = due * credit
    ev = sum(d["hours"] * src.CREDIT[d["status"]] for d in docs)
    ac = sum(d["spent"] for d in docs)
    spi, cpi = ev / pv, ev / ac
    goal = bac * credit                                  # credit of a finished design (all IFC)
    say("earned value", bac=bac, due=due, pv=pv, ev=ev, ac=ac, spi=spi, spi_old=ev / due, cpi=cpi,
        sv=ev - pv, cv=ev - ac, spent_pct=100 * ac / bac, earned_pct=100 * ev / bac)
    for s in ("WIP", "IFR", "IFA", "APP", "IFC"):
        hh = sum(d["hours"] for d in docs if d["status"] == s)
        say(f"credit {s}", n=sum(d["status"] == s for d in docs), hours=hh, share=src.CREDIT[s],
            earned=hh * src.CREDIT[s])
    ev_due = sum(d["hours"] * src.CREDIT[d["status"]] for d in docs if d["planned_week"] <= TODAY)
    say("earned value due", ev=ev_due, not_due=ev - ev_due, spi=ev_due / pv,
        documents=sum(d["planned_week"] > TODAY for d in docs))
    say("to issue", goal=goal, rest=goal - ev, same=ac + goal - ev, rate=ac + (goal - ev) / cpi, left=bac - ac,
        index=(goal - ev) / (bac - ac))
    eac = (bac / cpi, ac + bac - ev, ac + (bac - ev) / (cpi * spi))
    say("eac", same=eac[0], over=eac[1], rushed=eac[2], tcpi=(bac - ev) / (bac - ac), goal=goal)
    rows = []
    for w in range(6, 61, 2):
        rows.append((w, round(credit * sum(d["hours"] for d in docs if d["planned_week"] <= w), 1)))
    csv("ch38-r-scurve.csv", "w,pv", rows)
    return dict(bac=bac, pv=pv, ev=ev, ac=ac, spi=spi, cpi=cpi, eac=eac)


def queries() -> dict:
    t = src.TQS
    old = sum(x > 14 for x in t)
    say("queries", n=len(t), to14=len(t) - old, b15_30=sum(14 < x <= 30 for x in t), over30=sum(x > 30 for x in t),
        late=old, late_pct=100 * old / len(t), mean=sum(t) / len(t), oldest=max(t))
    say("queries little", rate=15, target=15 * 14 / 7, extra=len(t) - 15 * 14 / 7, weeks_if_mean=len(t) / 15)
    return dict(late=old)


def checks() -> dict:
    out = {}
    for m in (10, 20, 40, 80):
        out[m] = dc.detect_chance(200, 6, m)
        say(f"check {m}", chance=100 * out[m], found=6 * m / 200, left=6 - 6 * m / 200,
            power=100 * (1 - (1 - m / 200) ** 6))
    need = next(m for m in range(1, 201) if dc.detect_chance(200, 6, m) >= 0.95)
    say("check need", sample95=need)
    csv("ch38-r-checks.csv", "m,p", [(m, round(100 * dc.detect_chance(200, 6, m), 2)) for m in range(0, 201, 5)])
    return out


# order of the ten PV block transformers; weeks, predecessors (A-424)
ORDER_WORK = {
    "sign C-017 and correct specification": (1, []),
    "offers of the makers": (2, ["sign C-017 and correct specification"]),
    "short-circuit check": (1, ["sign C-017 and correct specification"]),
    "interface document": (1, ["sign C-017 and correct specification"]),
    "evaluate and register order": (1, ["offers of the makers", "short-circuit check", "interface document"]),
}
ORDER_DUE = 44


def order_path(work: dict, due: int = ORDER_DUE) -> tuple[dict, int]:
    """(earliest start, latest start, float to the due week) of each task; the
    clock starts at the end of week 40."""
    ef: dict[str, int] = {}
    for t, (d, pre) in work.items():
        ef[t] = max((ef[p] for p in pre), default=TODAY) + d
    lf: dict[str, int] = {}
    for t in reversed(list(work)):
        after = [n for n, (_, pre) in work.items() if t in pre]
        lf[t] = min((lf[n] - work[n][0] for n in after), default=due)
    return {t: (ef[t] - work[t][0], lf[t] - work[t][0], lf[t] - ef[t]) for t in work}, max(ef.values())


def path() -> dict:
    one, end = order_path(ORDER_WORK)
    for t, (a, b, f) in one.items():
        say(f"order {t}", weeks=ORDER_WORK[t][0], earliest=a, latest=b, slack=f)
    say("order end", rounds=1, week=end, slack=ORDER_DUE - end)
    # second round: the check changes the impedance, so specification and offers are made again
    two = {**{t: w for t, w in ORDER_WORK.items() if t != "evaluate and register order"},
           "second correction": (1, ["short-circuit check"]), "second offers": (2, ["second correction"]),
           "evaluate and register order": (1, ["second offers", "offers of the makers", "interface document"])}
    _, end2 = order_path(two)
    say("order end two", rounds=2, week=end2, slack=ORDER_DUE - end2)
    csv("ch38-r-cpm.csv", "k,start,weeks,float",
        [(k, a, ORDER_WORK[t][0], f) for k, (t, (a, _, f)) in enumerate(one.items(), 1)])
    # the order of the main transformers, weeks 10 to 26: exercise
    res = examples_s.cpm(examples_s.WORK)
    last = max(a + examples_s.WORK[t][0] for t, (a, _, _) in res.items())
    for t, (a, b, f) in res.items():
        say(f"cpm {t}", weeks=examples_s.WORK[t][0], start=a, latest=b, slack=f)
    slow = {**examples_s.WORK, "earthing study": (4 + 6, examples_s.WORK["earthing study"][1])}
    r2 = examples_s.cpm(slow)
    again = {**examples_s.WORK, "transformer spec": (2 + 4, examples_s.WORK["transformer spec"][1])}
    r3 = examples_s.cpm(again)
    say("cpm end", week=last, earthing_plus6=max(a + slow[t][0] for t, (a, _, _) in r2.items()),
        second_round=max(a + again[t][0] for t, (a, _, _) in r3.items()))
    pick = sorted(DESK, key=lambda t: (DESK[t][0], -DESK[t][1]))
    say("desk", first="/".join(pick[:4]), later="/".join(pick[4:]))
    return dict(one=one, end=end, end2=end2, res=res, last=last, pick=pick)


DESK = {   # documents on the reviewer's desk: float in weeks, documents that wait for it, can it hurt somebody?
    "panel labels": (6, 1, False), "block transformer specification": (0, 5, False),
    "earthing drawing": (3, 2, True), "pump cable route": (3, 4, False),
    "protection study": (0, 2, True), "battery room layout": (1, 2, True),
}


MADE = {"30 %": 40, "60 %": 50, "90 %": 30, "IFC": 0}
FIND = {"30 %": 0.5, "60 %": 0.6, "90 %": 0.6, "IFC": 0.5}
FIX_H = {"30 %": 1, "60 %": 3, "90 %": 6, "IFC": 10}
SITE_H = 60


def contain(find=None) -> tuple[float, float, list]:
    """Faults that reach the site, hours to correct all of them, rows."""
    find = find or FIND
    open_d, cost, rows = 0.0, 0.0, []
    for s, made in MADE.items():
        open_d += made
        f = open_d * find[s]
        open_d -= f
        cost += f * FIX_H[s]
        rows.append((s, made, f, open_d))
    return open_d, cost + open_d * SITE_H, rows


def containment() -> dict:
    base, cost, rows = contain()
    for s, made, f, left in rows:
        say(f"contain {s}", made=made, found=f, passed=left)
    say("contain base", site=base, share=100 * base / 120, hours=cost)
    for s in FIND:
        a, c, _ = contain({**FIND, s: FIND[s] + 0.10})
        say(f"contain +10 at {s}", site=a, less=base - a, hours=c, saved=cost - c)
    for share in (0.5, 0.6):                       # equal shares: the two late reviews tie
        eq = {**FIND, "90 %": share, "IFC": share}
        r = {k: contain({**eq, k: share + 0.10})[:2] for k in ("90 %", "IFC")}
        say(f"contain equal {share}", late90=r["90 %"][0], ifc=r["IFC"][0], hours90=r["90 %"][1], hours_ifc=r["IFC"][1])
    ch = examples_s.CHANGES
    say("volatility", first=sum(ch[:3]) / 3 / 1.8, last=sum(ch[-3:]) / 3 / 1.8, after=sum(ch[8:]))
    return dict(base=base, cost=cost)


DSM = {   # row needs the columns: six tasks of the lesson (A-424)
    "load flow": [], "short circuit": ["load flow", "transformer spec"],
    "transformer spec": ["load flow", "short circuit"], "cable sizing": ["load flow", "short circuit", "protection"],
    "protection": ["short circuit", "cable sizing"], "earthing": ["short circuit"],
}


def loops() -> list:
    g = [sorted(x) for x in examples_s.loops(list(DSM), DSM)]
    say("dsm", loops="|".join("+".join(x) for x in g if len(x) > 1), groups=len(g), marks=sum(map(len, DSM.values())))
    return g


RACI = {   # plant, grid operator, regulator (A-423)
    "connection diagram": "R A I", "route and line data": "C R -", "line protection settings": "C R -",
    "signals to the operator": "R A -", "sales meter": "R A C", "earth connection at the boundary": "A A -",
    "land and permits of the line": "A/R C I",
}


def grid() -> dict:
    n = {k: sum(x.split("/")[0] == "A" for x in v.split()) for k, v in RACI.items()}
    say("raci", rows=len(n), none=sum(v == 0 for v in n.values()), two=sum(v > 1 for v in n.values()),
        undecided=sum(v != 1 for v in n.values()))
    seen = 400 / 800 * 600
    say("line relay", real=400, seen=seen, missing=400 - seen)
    return n


# ----------------------------------------------------------- G. information
SENT = {"PLP-ELE-DWG-0104": "IFC", "PLP-ELE-CAL-0104": "IFA", "PLP-CIV-DWG-0109": "IFC",
        "PLP-CTL-LST-0102": "IFC", "PLP-CIV-DWG-0108": "IFR"}     # status written on the transmittal
RELEASE = {   # is the condition met in week 40?
    "specification approved": False,                   # C-017 is not signed
    "all interface items agreed": not any(r[-1] for r in src.ICD),
    "review comments closed": True, "design for manufacture and test reviewed": True,
    "hazard findings closed or accepted in writing": False,
    "inspection and test plan agreed": True, "FAT procedure approved": False,
    "all documents issued for construction": False,
}


def information() -> dict:
    rows = examples_s.register()
    count = Counter(r["tag"] for r in rows)
    ctx = dict(count=count, parents={f"=PVF{a}-{b}" for a in (1, 2, 3) for b in (1, 2, 3, 4)})
    ok = {n: sum(f(r, ctx) for r in rows) for n, f in examples_s.RULES.items()}
    clean = sum(all(f(r, ctx) for f in examples_s.RULES.values()) for r in rows)
    prod = math.prod(v / len(rows) for v in ok.values())
    say("data quality", rows=len(rows), **{k.replace(" ", "_"): v for k, v in ok.items()},
        clean=clean, share=100 * clean / len(rows), product=400 * prod, flagged=len(rows) - clean,
        faults=sum(400 - v for v in ok.values()))
    status = {d["id"]: d["status"] for d in src.DOCS}
    wrong = {d: (sent, status[d]) for d, sent in SENT.items() if status[d] != sent}
    say("transmittals", sent=len(SENT), wrong=len(wrong), which="/".join(f"{d}:{a}>{b}" for d, (a, b) in wrong.items()))
    score = sum(w * s for w, s, _ in src.HANDOVER.values()) / 15
    short = [k for k, (w, s, c) in src.HANDOVER.items() if c and s < 0.98]
    say("handover", score=100 * score, short=len(short), this_without_tests=100 * score - 100 * 3 / 15,
        zero_tests=100 * 12 / 15,
        after=100 * sum(w * (1.0 if c else s) for w, s, c in src.HANDOVER.values()) / 15)
    say("release", conditions=len(RELEASE), met=sum(RELEASE.values()))
    return dict(ok=ok, clean=clean, score=score, wrong=wrong)


# ----------------------------------------------------------- project, exercises
def project() -> dict:
    h = {"IFC": 400, "IFA": 300, "IFR": 200, "WIP": 100}
    ev = sum(v * src.CREDIT[k] for k, v in h.items())
    pv, ac, bac = 0.9 * 800, 680, 1200
    say("project ev", ev=ev, pv=pv, spi=ev / pv, cpi=ev / ac, eac=bac / (ev / ac))
    say("project queries", open=30, rate=15, days=30 / 15 * 7)
    say("project check", chance=100 * dc.detect_chance(60, 3, 15), left=3 - 3 * 15 / 60)
    return dict(ev=ev, pv=pv)


def exercises() -> dict:
    # ex: another package, another queue, another handover
    ev = 500 * .9 + 400 * .6 + 600 * .3 + 200 * .1
    say("ex ev", ev=ev, pv=.9 * 1300, spi=ev / (.9 * 1300), cpi=ev / 950, eac=2000 / (ev / 950),
        over=950 + 2000 - ev, tcpi=(2000 - ev) / (2000 - 950))
    say("ex cycles", p20=1 / .8, weeks=1.5 / .8 + .2 / .8, third=100 * .04, of60=60 * .04)
    q, worst = 0.0, []
    for a in (20, 28, 34, 30, 22, 14, 10):
        q = max(0.0, q + a - 24)
        worst.append(q)
    say("ex queue", backlog="/".join(f"{x:.0f}" for x in worst), drain=max(worst) / 24)
    say("ex little", waiting=12 * 1.5, days=30 / 12 * 7)
    say("ex check", c10=100 * dc.detect_chance(80, 4, 10), c30=100 * dc.detect_chance(80, 4, 30),
        c10of4=100 * (70 * 69 * 68 * 67) / (80 * 79 * 78 * 77))
    say("ex current", a=3.6e6 / (math.sqrt(3) * 690), n=3.6e6 / (math.sqrt(3) * 690) / 540)
    old = 3.0e6 / (math.sqrt(3) * 690)
    say("ex current old", a=old, n=math.ceil(old / 540), each=3.6e6 / (math.sqrt(3) * 690) / 5)
    q, more = 0.0, []
    for a in (20, 28, 34, 30, 22, 14, 10):
        q = max(0.0, q + a - 28)
        more.append(q)
    say("ex queue 28", backlog="/".join(f"{x:.0f}" for x in more), capacity=100 * (28 / 24 - 1),
        shorter=100 * (1 - max(more) / max(worst)))
    say("ex cable loss kW", w=3 * .21 * .10 * 250 ** 2 / 1000)
    say("ex relay", gap=300 - 300 / 500 * 400)
    say("ex plate", site=4.0 * .9, need=3.7 / .9, given_4_2=4.2 * .9)
    say("ex handover", score=(3 * .99 + 3 * .98 + 2 * .6 + 2 * 1.0) / 10, zero=(3 + 3 + 2) / 10)
    say("ex data", clean=300 * .98 * .96 * .99, worst=300 - 6 - 12 - 3, best=300 - 12)
    say("ex contain", left=((60 * .5 + 40) * .4) * .5, better=((60 * .5 + 40) * .4) * .3)
    work = {"A": (2, []), "B": (4, ["A"]), "C": (3, ["A"]), "D": (2, ["C"]), "E": (3, ["B", "D"])}
    r = examples_s.cpm(work, start=0)
    say("ex cpm", **{t: "/".join(map(str, v)) for t, v in r.items()},
        end=max(a + work[t][0] for t, (a, _, _) in r.items()))
    say("ex mass", tank=18.5 * 1.08, rev=(18.5 + 1.4) * 1.08)
    g = {"x": ["a", "b"], "a": ["c"], "b": ["c", "d"], "c": ["e"], "d": [], "e": []}
    say("ex graph", order="/".join(dc.impacted(g, "x")))
    pump = {"load list": ["cable schedule", "starter setting", "diesel calculation"], "cable schedule": ["tray drawing"]}
    say("ex extracts", reached="/".join(levels(pump, "load list")))
    return {}


SECTIONS = [register, cycles, queue, requirements, interface, revision, numbers, stale, change, earned,
            queries, checks, path, containment, loops, grid, information, project, exercises]


def main() -> None:
    OUT.clear()
    for f in SECTIONS:
        OUT.append(f"# {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    assert re.fullmatch(r"[\x09\x0a\x20-\x7e]*", text)
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
