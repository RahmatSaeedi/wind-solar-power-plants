"""Chapter 46 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

The makers, drums, tools, readings and planted faults are teaching values
(A-482 to A-489). Design numbers come from chapters 23, 24 and 26. The older
scripts of this folder print the first draft and are kept only because other
chapters include their output.

Run from the project root:   python -m companion.ch46.lessons
Writes companion/ch46/expected/lessons.txt and diagrams/data/ch46-r-*.csv.
"""
from __future__ import annotations

import math
from collections import deque
from statistics import fmean, median, stdev

from companion.ch24 import lessons as l24
from companion.ch46.common import EXPECTED, csv
from companion.ch46.sources import WIRING_DESIGN, WIRING_MEASURED
from plantp import cablemfg as cm
from plantp.convmfg import fingerprint

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def phi(z: float) -> float:
    return .5 * (1 + math.erf(z / math.sqrt(2)))


# ------------------------------------------------------------ shared inputs
AL = .00403
R20_MAX = {240: .125, 400: .0778, 630: .0469}             # ohm/km, chapter 24
DIAM = {240: 92, 400: 106, 630: 121}                      # mm, chapter 24
U0 = 33 / math.sqrt(3)
R1, R2, EPS = 12.7, 20.7, 2.3                             # mm, chapter 24; XLPE
DRUMS = {"D401": (.0790, 24.0), "D402": (.0781, 22.0), "D403": (.0756, 12.0), "D404": (.0826, 25.0)}
MASS = {"D401": .982, "D404": .945}                       # kg of one metre of conductor
LIMITS = dict(open=35.0, spread=3.3, contact=45.0)        # chapter 26, factory limits


# ------------------------------------------------------------ A. the cable
def drums() -> None:
    for d, (raw, t) in DRUMS.items():
        r = cm.r_to_20(raw, t)
        say(f"drum {d}", raw=raw, temp=t, r20=r, pct=100 * (r / .0778 - 1),
            raw_ok=raw <= .0778, ok=r <= .0778)
    say("factor", t12=1 + AL * (12 - 20), t24=1 + AL * 4)
    say("one degree", pct=100 * AL)
    say("D403 warm core", at14=cm.r_to_20(.0756, 14.0), at12=cm.r_to_20(.0756, 12.0))
    say("D403 again", raw=.0778, temp=19.0, r20=cm.r_to_20(.0778, 19.0))
    say("self drum", raw=.1190, temp=8.0, r20=cm.r_to_20(.1190, 8.0))
    csv("ch46-r-drums.csv", "k,raw,r20", [(k, r, f"{cm.r_to_20(r, t):.5f}")
                                          for k, (r, t) in enumerate(DRUMS.values(), 1)])


def conductor() -> None:
    rho = 28.2                                            # ohm mm2 / km at 20 C
    say("section from R", limit=rho / .0778, d404=rho / cm.r_to_20(*DRUMS["D404"]))
    say("D404 against the thirty", sigmas=(cm.r_to_20(*DRUMS["D404"]) - .07760) / .00023)
    for d, m in MASS.items():
        r = cm.r_to_20(*DRUMS[d])
        say(f"mass {d}", kg=m, section=m / 2.70e-3, mass_change=100 * (m / MASS["D401"] - 1),
            r_change=100 * (r / cm.r_to_20(*DRUMS["D401"]) - 1))
    say("lay", ratio=(MASS["D401"] / 2.70e-3) / (rho / cm.r_to_20(*DRUMS["D401"])))
    hot = l24.r90(630)
    i = 368.326
    dv = math.sqrt(3) * i * 1.88 * (hot * .95 + .101 * math.sqrt(1 - .95 ** 2))
    say("W1 of string one", r90=hot, volts=dv, kw=3 * hot * 1.88 * i ** 2 / 1e3,
        kw_high=3 * hot * 1.041 * 1.88 * i ** 2 / 1e3, mwh=106.868, mwh_more=106.868 * .041,
        money=106.868 * .041 * 70 / 1e3)
    mean, s = .07760, .00023
    say("line capability", cpk=(.0778 - mean) / (3 * s), out=100 * (1 - phi((.0778 - mean) / s)),
        mean133=.0778 - 4 * s)


def void_factor(aspect: float) -> float:
    """Field in an oblate gas void over the field in the polymer; aspect = diameter / thickness."""
    if aspect <= 1:
        return 3 * EPS / (2 * EPS + 1)
    e = math.sqrt(1 - 1 / aspect ** 2)
    n = (1 - math.sqrt(1 - e * e) / e * math.asin(e)) / e ** 2
    return EPS / (EPS - (EPS - 1) * n)


def field() -> None:
    inner, outer = cm.field_kv_mm(U0, R1, R1, R2), cm.field_kv_mm(U0, R2, R1, R2)
    say("field", inner=inner, outer=outer, mean=U0 / (R2 - R1))
    gap = 365 * 760 * .05 / (1.18 + math.log(760 * .05)) / 1e3 / .5       # Paschen, 0.5 mm of air
    say("void", flat=inner * EPS, flat_peak=inner * EPS * math.sqrt(2), air=gap,
        round_peak=inner * 3 * EPS / (2 * EPS + 1) * math.sqrt(2), round_factor=3 * EPS / (2 * EPS + 1))
    say("void by shape", **{f"d{d}": void_factor(d / .5) for d in (1, 2, 5, 10)})
    say("void outside", flat_peak=outer * EPS * math.sqrt(2))
    say("point", ball=3 * inner)
    say("capacitance", uf=2 * math.pi * 8.854e-12 * EPS / math.log(R2 / R1) * 1e9,
        thin=2 * math.pi * 8.854e-12 * EPS / math.log((R1 + 7.2) / R1) * 1e9)
    csv("ch46-r-field.csv", "x,e", [(f"{R1 + k * .4:.2f}", f"{cm.field_kv_mm(U0, R1 + k * .4, R1, R2):.4f}")
                                    for k in range(21)])


# D402: wall thickness along the drum, thin side and thick side, mm
def wall(x: float) -> tuple[float, float]:
    base = .18 + .03 * math.sin(x / 90)
    bump = .72 * math.exp(-((x - 930) / 26) ** 4)
    return 8.12 - base - bump, 8.12 + base + bump


def thickness() -> None:
    rows = [(x, *wall(x)) for x in range(0, 1401, 5)]
    ecc = [(x, 100 * (b - a) / b) for x, a, b in rows]
    bad = [x for x, e in ecc if e > 10]
    say("ends", start=wall(0)[0], start_max=wall(0)[1], end=wall(1400)[0], ecc0=ecc[0][1], ecc1=ecc[-1][1])
    worst = min(rows, key=lambda r: r[1])
    say("worst", metre=worst[0], thin=worst[1], thick=worst[2], ecc=max(e for _, e in ecc),
        first=bad[0], last=bad[-1], share=100 * (bad[-1] - bad[0]) / 1400)
    say("cut", piece1=bad[0], piece2=1400 - bad[-1], need_ws1w2=1224, need_pvf1w2=173)
    say("thin field", e=cm.field_kv_mm(U0, R1, R1, R1 + worst[1]),
        more=100 * (cm.field_kv_mm(U0, R1, R1, R1 + worst[1]) / cm.field_kv_mm(U0, R1, R1, R2) - 1))
    csv("ch46-r-wall.csv", "x,thin,thick", [(x, f"{a:.3f}", f"{b:.3f}") for x, a, b in rows])


def reports() -> None:
    say("sample of three", miss=math.comb(12, 3) / math.comb(14, 3))
    say("noise", floor=14, limit=10)


# laid drums D411 to D414 replace D401 to D404; drum -> (section, start mark, length m)
PIECES = {"D411": [("PVF3-W1", 0, 1400)], "D412": [("WS1-W2", 1400, 1224), ("PVF1-W2", 2624, 173)],
          "D413": [("PVF2-W1", 2800, 867), ("PVF3-W1", 3667, 293)],
          "D414": [("WS2-W2", 4200, 612), ("WS3-W2", 4812, 612)]}


def compound() -> None:
    """Lot C-17 runs from mark 2300 to an unwritten mark inside D414."""
    first, last = 2300, 5600
    hit = []
    for d, ps in PIECES.items():
        for sec, a, n in ps:
            m = max(0, min(a + n, last) - max(a, first))
            if m:
                hit.append((d, sec, m))
                say(f"lot {d} {sec}", metres=m, of=n)
    say("lot total", metres=sum(m for *_, m in hit), sections=len({s for _, s, _ in hit}),
        feeders=len({s.split("-")[0] for _, s, _ in hit}), all400=sum(n for p in PIECES.values() for *_, n in p))
    known = 4500                                          # if the changeover in D414 had been written
    say("lot if written", metres=sum(max(0, min(a + n, known) - max(a, first))
                                     for p in PIECES.values() for _, a, n in p),
        feeders=len({s.split("-")[0] for p in PIECES.values() for s, a, n in p if min(a + n, known) > max(a, first)}))


# ------------------------------------------------------------ B. joints
PULL = {"A": [19.9, 21.0, 19.2, 20.6, 20.3, 19.8], "B": [19.6, 20.4, 18.1, 16.4, 13.9, 12.6]}   # kN, days 1 to 6
PULL_MIN, LUGS_DAY = 16.0, 12


def holm() -> None:
    f, rho, h = 29.17e3, 1.72e-8, .9e9
    a1 = math.sqrt(f / (math.pi * h))
    say("contact", area=f / h * 1e6, share=100 * f / h * 1e6 / 1600, a1=1e3 * a1,
        r1=1e6 * cm.holm_r(f, rho, h, 1), r10=1e6 * cm.holm_r(f, rho, h, 10),
        a10=1e3 * a1 / math.sqrt(10), half=1e6 * cm.holm_r(f / 2, rho, h, 10))
    say("contact self", r4=1e6 * cm.holm_r(f, rho, h, 4), ratio=math.sqrt(4))


def crimps() -> None:
    both = [x for v in PULL.values() for x in v]
    say("pull all", mean=fmean(both), below=sum(x < PULL_MIN for x in both), n=len(both))
    for t, v in PULL.items():
        say(f"pull {t}", mean=fmean(v), s=stdev(v), low=min(v), z=(fmean(v) - PULL_MIN) / stdev(v))
    b, se = cm.trend(list(range(1, 7)), PULL["B"])
    say("tool B trend", slope=b, se=se)
    a, sa = cm.trend(list(range(1, 7)), PULL["A"])
    say("tool A trend", slope=a, se=sa)
    say("contain", days=4, lugs=4 * LUGS_DAY, ours=6 * 2 * 3)
    csv("ch46-r-crimps.csv", "day,a,b", [(k, x, y) for k, (x, y) in enumerate(zip(PULL["A"], PULL["B"]), 1)])


CYCLES = [0, 250, 500, 750, 1000]
FACTOR = {"L-A": [.62, .63, .63, .64, .64], "L-B": [.65, .72, .80, .87, .95]}


def ageing() -> None:
    for k, v in FACTOR.items():
        b, se = cm.trend(CYCLES, v)
        a = fmean(v) - b * fmean(CYCLES)
        say(f"cycling {k}", per1000=1000 * b, se=1000 * se, reach=(1 - a) / b, years=(1 - a) / b / 365)
    csv("ch46-r-cycle.csv", "n,a,b", list(zip(CYCLES, FACTOR["L-A"], FACTOR["L-B"])))


# ------------------------------------------------------------ C. switchgear
def typetest() -> None:
    say("short time", ordered=25 ** 2 * 3, tested=25 ** 2 * 1, need=12.5 ** 2, need135=13.5 ** 2,
        ratio=1 / 3)
    for p in (1.6, 1.8, 2.0):
        say(f"rise {p}", at1212=55 * (1212 / 1250) ** p, at1276=55 * (1276 / 1250) ** p,
            at1600=55 * 1.28 ** p, limit_a=1250 * (65 / 55) ** (1 / p), site_a=1250 * (60 / 55) ** (1 / p))
    say("self rise", at800=65 * (800 / 1000) ** 1.8, at1100=65 * 1.1 ** 1.8)
    csv("ch46-r-rise.csv", "i,k,lo,hi", [(i, *(f"{55 * (i / 1250) ** p:.2f}" for p in (1.8, 1.6, 2.0)))
                                         for i in range(600, 1701, 20)])


CONTACTS = {   # 630 A panels, micro-ohm, three poles
    "WS1": (35, 36, 34), "WS2": (36, 35, 37), "PVF3": (34, 58, 36), "BESS-A": (35, 34, 35), "SST-A": (36, 35, 36),
    "ET-A": (34, 35, 35), "WS3": (35, 44, 35), "PVF1": (36, 35, 36), "PVF2": (34, 36, 35), "BESS-B": (35, 35, 36),
    "SST-B": (36, 34, 35), "ET-B": (35, 36, 34)}


def contacts() -> None:
    x = [v for t in CONTACTS.values() for v in t]
    m = median(x)
    mad = median(abs(v - m) for v in x)
    s = 1.4826 * mad
    say("family", n=len(x), median=m, mad=mad, s=s, line=m + 3.5 * s)
    for v in (44, 58, 37):
        say(f"contact {v}", z=(v - m) / s, extra_w=(v - m) * 1e-6 * 390 ** 2)
    say("ordinary z", z44=(44 - fmean(x)) / stdev(x), z58=(58 - fmean(x)) / stdev(x), s=stdev(x))
    say("site", before=CONTACTS["BESS-A"][0], after=44, pct=100 * (44 / CONTACTS["BESS-A"][0] - 1))
    say("nine micro-ohm in a fault", kw=9e-6 * 12500 ** 2 / 1e3, ten_in_incomer=10e-6 * 1212 ** 2)
    csv("ch46-r-contacts.csv", "k,r", [(f"{k + (p - 1) * .22:.2f}", v)
                                       for k, t in enumerate(CONTACTS.values(), 1) for p, v in enumerate(t)])


OPEN = {"WS1": (28, 29, 31), "WS2": (33, 33, 34), "WS3": (30, 30, 31), "PVF1": (29, 39, 30)}      # ms
RELEASE, OVER, GAP = 20.0, 10.0, 10.0                                                          # ms, mm, mm


def timing() -> None:
    for p, t in OPEN.items():
        sp = cm.pole_spread(t)
        say(f"open {p}", slow=max(t), spread=float(sp), ok=max(t) <= 35 and sp <= 3.3)
    for v in (1.0, .75):
        say(f"travel {v:g}", apart=RELEASE + OVER / v, gap=RELEASE + (OVER + GAP) / v, after=GAP / v)
    csv("ch46-r-travel.csv", "t,good,slow", [(t, *(f"{max(0, min(24, (t - RELEASE) * v)):.2f}" for v in (1.0, .75)))
                                             for t in range(0, 61, 2)])


# ---- interlock: state = breaker closed, truck in, earth switch closed, door open
MOVES = {"close breaker": (0, 1), "open breaker": (0, 0), "truck in": (1, 1), "truck out": (1, 0),
         "close earth": (2, 1), "open earth": (2, 0), "open door": (3, 1), "close door": (3, 0)}
# [start: rules]
RULES = {  # move: condition on (breaker, truck, earth, door) before it
    "close breaker": lambda b, t, e, d: t, "truck in": lambda b, t, e, d: not b and not e,
    "truck out": lambda b, t, e, d: not b, "close earth": lambda b, t, e, d: not t,
    "open earth": lambda b, t, e, d: not d, "open door": lambda b, t, e, d: e}
# [end: rules]


def explore(rules: dict, start=(0, 0, 0, 0)) -> dict:
    """Every state reachable from start by permitted moves, with the shortest path to it."""
    path, todo = {start: []}, deque([start])
    while todo:
        s = todo.popleft()
        for name, (k, v) in MOVES.items():
            if s[k] != v and rules.get(name, lambda *a: True)(*s):
                n = tuple(v if j == k else x for j, x in enumerate(s))
                if n not in path:
                    path[n] = path[s] + [name]
                    todo.append(n)
    return path


def forbidden(s) -> bool:
    b, t, e, d = s
    return bool((e and t) or (d and not e) or (b and not t))


def interlock() -> None:
    good = explore(RULES)
    allowed = sum(s[k] != v and RULES.get(n, lambda *a: True)(*s) for s in good for n, (k, v) in MOVES.items())
    say("interlock good", states=len(good), forbidden=sum(map(forbidden, good)), allowed=allowed,
        blocked=4 * len(good) - allowed)
    for gone in RULES:
        bad = explore({k: v for k, v in RULES.items() if k != gone})
        worst = sorted((s for s in bad if forbidden(s)), key=lambda s: len(bad[s]))
        say(f"without {gone}", states=len(bad), forbidden=len(worst), first=worst[0] if worst else "-",
            path=" > ".join(bad[worst[0]]) if worst else "-")
    path = explore({k: v for k, v in RULES.items() if k != "truck out"})[(1, 0, 0, 0)]
    say("ex truck out", path=" > ".join(path))
    half = explore({**RULES, "truck in": lambda b, t, e, d: not b})      # the planted fault
    say("truck in rule keeps breaker only", path=" > ".join(half[(1, 1, 1, 0)]), states=len(half),
        forbidden=sum(map(forbidden, half)))


def interfaces() -> None:
    for mm, d in DIAM.items():
        say(f"bend {mm}", mm=12 * d, room=1300, fits=12 * d <= 1300)


def cores() -> None:
    amps_pri = {"min": 4100, "max open": 7140, "max closed": 12500}
    for k, i in amps_pri.items():
        say(f"core {k}", sec=i / 600, volts=i / 600 * 4.5, twice=i / 600 * 9)
    say("metering core", ends_at=40 / 4.5 * 600)
    say("incomer core", sec=12500 / 1600, volts=12500 / 1600 * 6.5 * 2)


# ------------------------------------------------------------ D. panels
def wiring() -> None:
    d = cm.point_to_point({frozenset(c) for c in WIRING_DESIGN}, {frozenset(c) for c in WIRING_MEASURED})
    say("point to point", links=len(WIRING_DESIGN), missing=len(d["missing"]), extra=len(d["extra"]))
    for k, v in d.items():
        say(f"p2p {k}", list=" ; ".join("-".join(c) for c in v))
    say("wire faults", expected=1800 / 1000, none=math.exp(-1.8), left=1.8 * .05, some_left=1 - math.exp(-.09))


BREAKERS = ["T1-Q1", "T1-Q2", "WS1", "WS2", "PVF3", "BC", "T2-Q2"]
HALF_A = ["T1-Q2", "WS1", "WS2", "PVF3", "BESS-A", "SST-A", "ET-A"]
HALF_B = ["T2-Q2", "WS3", "PVF1", "PVF2", "BESS-B", "SST-B", "ET-B"]
ALL_BREAKERS = ["T1-Q1", "T2-Q1", *HALF_A, "BC", *HALF_B]          # two of 132 kV, fifteen of 33 kV
INTENT = {"relay WS1": {"WS1"}, "failure WS1": {"T1-Q2", "WS2", "PVF3", "BC"}, "differential T1": {"T1-Q1", "T1-Q2"}}
BUILT = {**INTENT, "failure WS1": {"T2-Q2", "WS2", "PVF3", "BC"}}


def trips() -> None:
    cells = len(INTENT) * len(BREAKERS)
    must = sum(map(len, INTENT.values()))
    wrong = [(r, b) for r in INTENT for b in BREAKERS if (b in INTENT[r]) != (b in BUILT[r])]
    say("matrix", cells=cells, must=must, stay=cells - must, wrong=len(wrong), where=" ; ".join(map("/".join, wrong)))
    fault, bf, brk = .256, .150, .060
    say("failure clearing", right=fault + bf + brk, wrong=.602 + brk)
    say("full matrix", rows=20, columns=len(ALL_BREAKERS), cells=20 * len(ALL_BREAKERS))


FEEDER = {"I_phase_A": .833, "TMS": .10, "curve": "IEC normal inverse", "I_earth_A": .40, "t_earth_s": .50,
          "I_earth_high_A": 12.0, "t_failure_s": .150, "CT": "600/1", "CBCT": "100/1"}


def relays() -> None:
    old = {**FEEDER, "I_phase_A": .800}
    order = dict(reversed(list(FEEDER.items())))
    say("digest approved", d=fingerprint(FEEDER)[:8])
    say("digest WS2", d=fingerprint(old)[:8])
    say("digest other order", d=fingerprint(order)[:8])
    say("digest differences", keys=" ".join(k for k in FEEDER if FEEDER[k] != old[k]))

    def t(i, pick):
        return .1 * .14 / ((i / pick) ** .02 - 1)
    say("injection", five_times=t(5, 1), at2500_new=t(2500, 500), at2500_old=t(2500, 480), band=.034)
    say("pickup", old=480, need=486, load=405)


def change() -> None:
    k5 = .012
    for name, m in (("base", .33), ("factor 1.1", .30)):
        say(f"margin {name}", before=m, after=m - k5)
    say("failure timer", before=60 + 20 + 60, after=60 + 12 + 20 + 60, set=150, spare_after=150 - 60 - 12 - 20)
    say("allowed relay", ms=150 - 140)


def coils() -> None:
    for n, mm in ((1, 2.5), (1, 4.0), (2, 4.0), (2, 6.0)):
        say(f"coil {n} on {mm:g}", volts=96.2 - 5 * n * 2 * 200 * .022 / mm, need=77)


def dc_demand() -> None:
    """Whole line-up against the first and last minute of chapter 23's battery (150 A, 100 A)."""
    coil, motor, standing = 5.0, 8.0, 44.7
    n, half = 15, len(HALF_A) + 1                          # half A and the coupler
    say("dc all open", coils=2 * coil * n, total=2 * coil * n + standing, first_minute=150)
    say("dc half opens", breakers=half, coils=2 * coil * half, total=2 * coil * half + standing)
    say("dc springs", all_motors=motor * n, total=motor * n + standing, last_minute=100,
        at_once=math.floor((100 - standing) / motor))


# secondary circuits as three wire lists draw them; every PE point has its own name
CT_WIRES = [("WS1:T1-1S1", "WS1:X1-1"), ("WS1:X1-1", "relay:F11-1"), ("WS1:X1-1", "PE:WS1-panel-a"),
            ("WS1:T1-2S1", "WS1:X1-2"), ("WS1:X1-2", "meter:P1-1"), ("WS1:X1-2", "PE:WS1-panel-b"),
            ("meter:P1-1", "PE:meter-panel"), ("PVF2:T1-1S1", "PVF2:X1-1"), ("PVF2:X1-1", "relay:F19-1"),
            ("PVF2:T1-2S1", "PVF2:X1-2"), ("PVF2:X1-2", "meter:P2-1"), ("PVF2:X1-2", "PE:PVF2-panel")]


def ctearth() -> None:
    for g in cm.circuits(CT_WIRES):
        core = next(t for t in g if ":T1-" in t)
        v = sum(t.startswith("PE:") for t in g)
        say(f"earths {core.replace(':T1-', ' core ')[:-2]}", n=v, ok=v == 1)


def gas() -> None:
    y = [100.02, 99.87, 99.80, 99.66, 99.57, 99.49, 99.32, 99.27]
    b, se = cm.trend(list(range(8)), y)
    now = fmean(y) + b * 3.5
    say("gas", per_year=12 * b, se=12 * se, now=now, years=(now - 93) / (-12 * b), se_ratio=-b / se)
    b3, se3 = cm.trend([0, 1, 2], y[:3])
    say("gas three months", per_year=12 * b3, se=12 * se3)
    say("density with temperature", p20=1.40, cold=1.40 * (273.15 - 25) / 293.15)
    csv("ch46-r-gas.csv", "m,y,fit", [(k, v, f"{fmean(y) + b * (k - 3.5):.4f}") for k, v in enumerate(y)])


# ------------------------------------------------------------ E. traceability
def schedule_rows() -> list[dict]:
    rows = []
    turb = {1: range(1, 5), 2: range(5, 9), 3: range(9, 13)}
    for s, km in l24.WS.items():
        prev = f"WS{s}-panel"
        for k, (n, t) in enumerate(zip(km, turb[s]), 1):
            rows.append({"id": f"WS{s}-W{k}", "from": prev, "to": f"T{t:02d}", "type": "33 kV Al XLPE",
                         "size_mm2": l24.BASE[k], "length_m": round(1000 * n), "cores": 3})
            prev = f"T{t:02d}"
    pv, k0 = l24.pv_sections(), 0
    for f, n in ((1, 4), (2, 3), (3, 3)):
        prev = f"PVF{f}-panel"
        for k in range(1, n + 1):
            units, km, _ = pv[k0]
            k0 += 1
            rows.append({"id": f"PVF{f}-W{k}", "from": prev, "to": f"PVF{f}-{k}", "type": "33 kV Al XLPE",
                         "size_mm2": {4: 630, 3: 400}.get(units, 240), "length_m": round(1000 * km), "cores": 3})
            prev = f"PVF{f}-{k}"
    return rows


def planted() -> list[dict]:
    rows = schedule_rows()
    by = {r["id"]: r for r in rows}
    by["WS1-W2"]["length_m"] = 1.20
    by["WS2-W3"]["size_mm2"] = "240mm2"
    by["WS3-W2"]["to"] = "T13"
    by["PVF1-W3"]["type"] = ""
    by["PVF2-W1"]["size_mm2"] = 240                       # a design size, but too small: 292 A
    by["PVF3-W3"]["id"] = "PVF3-W2"
    return rows


def schedule() -> None:
    good, rows = schedule_rows(), planted()
    ends = {r[k] for r in good for k in ("from", "to")}
    faults = cm.check_schedule(rows, ends, {240, 400, 630})
    say("schedule", rows=len(rows), clean=len(cm.check_schedule(good, ends, {240, 400, 630})), faults=len(faults))
    for c, m in faults:
        say(f"fault {c}", text=m)
    say("schedule truth", ids_missing=" ".join(sorted({r["id"] for r in good} - {r["id"] for r in rows})),
        need=292, may240=277, may400=351)
    say("schedule km", km=sum(r["length_m"] for r in good) / 1000)


MISSING = [("WS1-W3", "site test"), ("WS2-W1", "lug"), ("WS2-W1", "as built"), ("WS3-W2", "termination"),
           ("PVF1-W2", "as built"), ("PVF3-W3", "drum")]


def dossier() -> None:
    names = [r["id"] for r in schedule_rows()]
    n, papers, gone = len(names), 6, len(MISSING)
    open_ = {c for c, _ in MISSING if c in names}
    say("dossier", papers=n * papers, present=n * papers - gone, pct=100 * (1 - gone / (n * papers)),
        circuits_open=len(open_), complete=n - len(open_), circuits_pct=100 * (1 - len(open_) / n))
    say("chance all", pct=100 * (1 - gone / (n * papers)) ** papers)
    say("as laid", plan=1224, laid=1310, left=1400 - 1310, need=173, d413_left=1400 - 867 - 293)


def spares() -> None:
    for p, used, total, plan in (("WS1", 48, 58, 4), ("WS2", 53, 58, 1), ("PVF3", 50, 60, 6)):
        left = total - used - plan
        say(f"spare {p}", free=total - used, pct=100 * (total - used) / total, left=left, left_pct=100 * left / total)


# ------------------------------------------------------------ project and worked examples
def project() -> None:
    label, a, b, ohm, t = 1500, 4500, 5978, .1830, 17.0
    real = b - a
    say("project drum", label_r=ohm / label * 1000, label_r20=cm.r_to_20(ohm / label * 1000, t), real=real,
        real_r=ohm / real * 1000, r20=cm.r_to_20(ohm / real * 1000, t),
        over=100 * (cm.r_to_20(ohm / real * 1000, t) / .125 - 1))
    pulls = {"C": [20.6, 19.4, 20.1, 21.2], "D": [20.1, 17.1, 24.9, 16.3]}
    for k, v in pulls.items():
        say(f"project tool {k}", mean=fmean(v), s=stdev(v), low=min(v))
    base, sb = 20.3, .8                                   # both tools, week before
    for k, v in pulls.items():
        off = [d for d, x in enumerate(v, 1) if abs(x - base) > 3 * sb]
        good = min(off) - 1 if off else len(v)
        say(f"project suspects {k}", days_off=" ".join(map(str, off)) or "-", lugs=6 * (len(v) - good))
    say("project open", times="30 31 34", spread=4.0)
    say("project contacts", family=35, s=1.4826, z43=(43 - 35) / 1.4826, change=100 * (43 / 35 - 1))
    say("project ct", primary=.833 * 400, load=292, load110=292 * 1.1)
    say("project heat", w43=43e-6 * 292 ** 2, w35=35e-6 * 292 ** 2)


def worked() -> None:
    raw, t = .0474, 26.0
    r20 = cm.r_to_20(raw, t)
    r = r20 * (1 + AL * 70) * 1.02
    i = 390.0
    say("worked drum", r20=r20, r90=r, kw=3 * r * 1.88 * i ** 2 / 1e3,
        volts=math.sqrt(3) * i * 1.88 * (r * .95 + .101 * .31225), pct=100 * math.sqrt(3) * i * 1.88 * (
            r * .95 + .101 * .31225) / 33000)
    say("worked check", ratio=(390 / 368.326) ** 2, kw=46.9286 * (390 / 368.326) ** 2)


def exercises() -> None:
    say("ex drum", r20=cm.r_to_20(.0461, 6.0), over=100 * (cm.r_to_20(.0461, 6.0) / .0469 - 1))
    say("ex temp error", pct=100 * AL * 3)
    say("ex section", mm2=28.2 / .125, d=28.2 / .0469)
    r1, r2 = 10.0, 18.0
    say("ex field 240", inner=cm.field_kv_mm(U0, r1, r1, r2), outer=cm.field_kv_mm(U0, r2, r1, r2),
        flat_peak=cm.field_kv_mm(U0, r1, r1, r2) * EPS * math.sqrt(2))
    say("ex thin", e=cm.field_kv_mm(U0, r1, r1, r1 + 7.1), more=100 * (math.log(1.8) / math.log(1.71) - 1))
    say("ex sample", miss=math.comb(10, 4) / math.comb(12, 4))
    f = 21e3
    say("ex holm", r=1e6 * cm.holm_r(f, 1.72e-8, .9e9, 10), ratio=math.sqrt(29.17 / 21))
    say("ex plating", ratio=math.sqrt(.25))
    say("ex cycle", a=.60, slope=.06 / 500, reach=(1 - .60) / (.06 / 500))
    say("ex rise", k=60 * (700 / 630) ** 1.8, i=630 * (65 / 60) ** (1 / 1.8))
    say("ex short", s=(25 / 20) ** 2, tested=20 ** 2 * 3, need=25 ** 2 * 1)
    x = [41, 40, 42, 41, 40, 47]
    m = median(x)
    mad = median(abs(v - m) for v in x)
    say("ex family", m=m, mad=mad, z=(47 - m) / (1.4826 * mad))
    say("ex travel", apart=22 + 9 / .9, gap=22 + 19 / .9, slow=22 + 9 / .6)
    say("ex springs", at_once=math.floor((100 - 45) / 12), turns=math.ceil(15 / math.floor((100 - 45) / 12)))
    say("ex factory plan", hours=113 * 12 / 60, days=113 * 12 / 60 / 7, owner=.4 * 113 * 12 / 60 / 7)
    say("ex spare", left=80 - 66 - 3, pct=100 * 11 / 80)
    say("ex wires", expected=12000 / 500, left=24 * .02, clean=math.exp(-.48))
    say("ex timer", ms=45 + 15 + 20 + 60)

    say("ex marks", m=8916 - 7510, r=.0668 / 1.406)
    say("ex marks20", r20=cm.r_to_20(.0668 / 1.406, 21.0), label=cm.r_to_20(.0668 / 1.43, 21.0))
    say("ex dossier", papers=100 * 78 / 80, circuits=100 * 14 / 16)
    say("ex loss", kw=3 * .0613331 * 1.05 * 1.71 * 390 ** 2 / 1e3)
    say("ex gas", years=(100 - 92) / 1.6, z=1.6 / .9)


def main() -> None:
    OUT.clear()
    for fn in (drums, conductor, field, thickness, reports, compound, holm, crimps, ageing, typetest, contacts, timing,
               interlock, interfaces, cores, wiring, trips, relays, change, coils, dc_demand, ctearth, gas, schedule, dossier,
               spares, project, worked, exercises):
        OUT.append(f"# {fn.__name__}")
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
