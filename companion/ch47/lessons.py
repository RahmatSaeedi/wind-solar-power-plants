"""Chapter 47 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

Loads, walls, masses and corrosion rates are those of chapter 30, the weak pour
F05 and its two rules those of chapter 29, the crane cycle that of chapter 31.
Factory data, limits and prices are teaching values (A-490 to A-497); the
records of tower M1 and their faults are synthetic.

Run from the project root:   python -m companion.ch47.lessons
Writes companion/ch47/expected/lessons.txt and diagrams/data/ch47-r-*.csv.
"""
from __future__ import annotations

import math
from datetime import date
from math import comb, pi
from statistics import NormalDist, mean, stdev

import numpy as np

from companion.ch47.common import EXPECTED, csv
from plantp import civilmfg as cm

OUT: list[str] = []
N01 = NormalDist()


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------ numbers of chapter 30
RHO = 7.85                                     # t/m3
WALLS = [(4.31, 50), (3.94, 45), (3.56, 36), (3.19, 26)]      # mean diameter m, mm
LEN, EXTRA = 25.0, 1.12                        # section length m, flanges and internals
M_DESIGN, N_TOP = 184.6, 6.75                  # MN m, MN at the tower foot
PRELOAD, PHI, BOLT = 1600.0, 0.14, 1375.0      # foot flange: kN, load share, kN design
DAMAGE1 = 0.93                                 # fatigue damage of the first section
HUB = 100.0
CRANE = 13                                     # days a turbine, ch 31: 10 of work, 3 of moving

# ------------------------------------------------------ records of tower M1 (synthetic)
WEIGHED = [147.0, 120.8, 87.0, 56.2]           # t on the scale
ORDER = dict(grade="S355", t_range=(20, 50), impact_c=-20, impact_j=27, cev_max=0.43)
HEATS = {
    "H5521": dict(grade="S355", t_mm=50, impact_c=-20, impact_j=(62, 71, 58), chem=dict(c=.16, mn=1.45, cu=.05)),
    "H5523": dict(grade="S355", t_mm=50, impact_c=0, impact_j=(48, 52, 45), chem=dict(c=.17, mn=1.40, cu=.04)),
    "H5524": dict(grade="S355", t_mm=45, impact_c=-20, impact_j=(41, 22, 39), chem=dict(c=.15, mn=1.38, cu=.04)),
    "H5530": dict(grade="S355", t_mm=45, impact_c=-20, impact_j=(55, 60, 57),
                  chem=dict(c=.20, mn=1.55, cr=.10, cu=.10)),
    "H5531": dict(grade="S275", t_mm=36, impact_c=-20, impact_j=(50, 48, 52), chem=dict(c=.14, mn=1.20, cu=.03)),
    "H5532": dict(grade="S355", t_mm=36, impact_c=-20, impact_j=(64, 61, 66), chem=dict(c=.15, mn=1.42, cu=.04)),
    "H5533": dict(grade="S355", t_mm=26, impact_c=-20, impact_j=(70, 68, 73), chem=dict(c=.14, mn=1.40, cu=.03)),
}
CANS = {f"1-{k:02d}": "H5521" if k <= 6 else "H5523" for k in range(1, 11)}
CANS |= {f"2-{k:02d}": "H5524" if k <= 5 else "H5530" for k in range(1, 11)}
CANS |= {f"3-{k:02d}": "H5531" if k <= 2 else "H5532" for k in range(1, 11)}
CANS["3-03"] = "?"                              # the mark was lost: one of the two
CANS |= {f"4-{k:02d}": "H5533" for k in range(1, 11)}
POURED = {"H5523": 11}                          # plates delivered from the heat

W = {"W-11": {"SAW": ({"PA", "PB"}, date(2027, 9, 1)), "FCAW": ({"PA", "PB", "PF"}, date(2027, 6, 1))},
     "W-12": {"SAW": ({"PA"}, date(2027, 2, 28))},
     "W-13": {"FCAW": ({"PA", "PB"}, date(2028, 1, 1))},
     "W-14": {"SAW": ({"PA", "PB"}, date(2027, 12, 1)), "FCAW": ({"PA", "PB", "PF", "PC"}, date(2027, 12, 1))}}
LOG = [("C1-01", "W-11", "SAW", "PA", date(2027, 2, 10)), ("C1-02", "W-12", "SAW", "PA", date(2027, 3, 2)),
       ("L1-01", "W-12", "SAW", "PA", date(2027, 2, 12)), ("F1-01", "W-13", "FCAW", "PF", date(2027, 3, 5)),
       ("F1-02", "W-14", "FCAW", "PB", date(2027, 3, 6)), ("D1-01", "W-12", "FCAW", "PB", date(2027, 2, 20))]


def shell(d: float, t: float, length: float = LEN) -> float:
    return pi * d * t / 1000 * length * RHO


# ------------------------------------------------------ A. what has to be made
def amounts() -> None:
    raw = [shell(d, t) for d, t in WALLS]
    full = [EXTRA * x for x in raw]
    for k, (a, b, w) in enumerate(zip(raw, full, WEIGHED), 1):
        say(f"section {k}", shell=a, full=b, weighed=w, diff_pct=100 * (w / b - 1))
    say("tower", shell=sum(raw), full=sum(full), weighed=sum(WEIGHED), short=sum(full) - sum(WEIGHED),
        diff_pct=100 * (sum(WEIGHED) / sum(full) - 1), twelve=12 * 417)
    r = sum(WEIGHED) / sum(full)
    say("thin plate", wall=50 * r, stress_pct=100 * (1 / r - 1), damage=DAMAGE1 / r ** 5)
    for t in (49.0, 49.5):
        say(f"thin {t}", damage=DAMAGE1 * (50 / t) ** 5)
    # frequency: effective mass of ch 30
    a, b = 271 + .24 * 417, 271 + .24 * 411
    say("frequency", mass_only_pct=100 * (math.sqrt(a / b) - 1))
    say("site", concrete=12 * 893, bars=12 * 57, cans=480)
    say("site steel", tables=2100 * 15 / 9.81)
    # the same moment in every joint; at the foot the outside diameter is 4.50 m (ch 30)
    rad = (4.50 - .05) / 2
    n_line = M_DESIGN * 1e9 / (pi * (rad * 1000) ** 2)            # N/mm of weld
    say("weld line", n_per_mm=n_line, t_per_mm=n_line / 9810, stress=n_line / 50,
        weight_per_mm=N_TOP * 1e6 / (2 * pi * rad * 1000))
    say("flange bolt", kn=1000 * (4 * M_DESIGN / (120 * 4.30) - N_TOP / 120))
    say("anchor", kn=1000 * (4 * M_DESIGN / (160 * 4.30) - N_TOP / 160))
    say("closed to", kn=cm.opening_load(PRELOAD, 0, PHI))
    say("flange bolt in service", production=1000 * (4 * 92.3 / (120 * 4.30) - N_TOP / 120),
        storm=1000 * (4 * 137 / (120 * 4.30) - N_TOP / 120))


# ------------------------------------------------------ B. plate and weld
def steel() -> None:
    for h, c in HEATS.items():
        say(f"heat {h}", grade=c["grade"], cev=cm.cev(**c["chem"]), mean=mean(c["impact_j"]),
            low=min(c["impact_j"]), verdict=cm.impact(c, ORDER))
    say("impact rule", need=27, single=.7 * 27)
    say("plate", t=shell(4.31, 50, 2.5), per_heat=150 / shell(4.31, 50, 2.5))
    known = [k for k, h in CANS.items() if h == "H5523"]
    say("containment H5523", here=len(known), elsewhere=POURED["H5523"] - len(known))
    s275 = [k for k, h in CANS.items() if h in ("H5531", "?")]
    say("containment H5531", cans=" ".join(s275))
    # what the wrong grade does to section 3 (rule of ch 30)
    r, t = 3.56 / 2 * 1000, 36
    knock = .4 * .605 * 210000 * t / r
    cap = lambda fy: 1 / (1 / knock + 1 / fy)
    say("section 3 capacity", s355=cap(345), s275=cap(265), kept=cap(265) / cap(345),
        needed_mm=36 * cap(345) / cap(265))
    # hydrogen: time to leave the plate grows with the square of the way
    for t in (25, 36, 45, 50):
        say(f"hydrogen {t}", rel=(t / 25) ** 2)
    for j, who, proc, pos, day in LOG:
        q = W[who].get(proc)
        v = "no process" if q is None else "position" if pos not in q[0] else "late" if q[1] < day else "ok"
        say(f"weld {j}", who=who, verdict=v)


def ndt() -> None:
    # a flat crack in a radiograph: height a, opening w, tilt from the beam
    a, w, wall = 5.0, .05, 50.0
    for deg in (0, 2, 5, 10, 30):
        th = math.radians(deg)
        way = a if deg == 0 else min(a, w / math.sin(th))
        say(f"radiograph {deg}", way=way, pct=100 * way / wall)
    csv("ch47-r-xray.csv", "deg,pct", [(d, round(100 * min(a, w / math.sin(math.radians(max(d, .3)))) / wall, 4))
                                       for d in np.arange(0, 20.1, .25)])
    # one tenth of the attachments
    miss = lambda bad, n, lot=60: comb(lot - bad, n) / comb(lot, n)
    for n in (2, 6, 12, 30):
        say(f"attachments {n}", find3=1 - miss(3, n), find1=1 - miss(1, n), find6=1 - miss(6, n))
    n = next(k for k in range(1, 61) if 1 - miss(3, k) >= .9)
    say("attachments 90", n=n, share=n / 60)
    csv("ch47-r-share.csv", "pct,find", [(round(100 * k / 60, 2), round(100 * (1 - miss(3, k)), 2)) for k in range(0, 61)])
    say("attachments done", planned=.10 * 30, done=1.2, share=1.2 / 30)
    say("seams", length=9 * 13.5 + 25 + 27, repair=1.4, pct=100 * 1.4 / (9 * 13.5 + 25 + 27))
    # repairs: two ways to count, two welders
    for who, m, rep, seams, hit in (("W-11", 110., 1.1, 10, 4), ("W-14", 64., 1.6, 11, 2)):
        say(f"repairs {who}", by_length=100 * rep / m, by_seam=100 * hit / seams)


# ------------------------------------------------------ C. shape
CUT = [2, -1, 12, -9, 1, 0, -7, 2, 4, -2]       # mm, plate length against the drawing, section 1


def shape() -> None:
    for k in range(9):
        e = cm.seam_offset(CUT[k], CUT[k + 1])
        say(f"seam {k + 1}", step=e, factor=cm.offset_factor(e, 50))
    worst = cm.seam_offset(12, -9)
    more = (cm.offset_factor(worst, 50) / cm.offset_factor(3.0, 50)) ** 5
    w = lambda d: pi / 32 * (d ** 4 - (d - .1) ** 4) / d          # section modulus, 50 mm wall
    for z in (0., 7.5):                                           # foot; third seam, cans of 2.5 m
        ratio = w(4.50) / w(4.50 - (4.50 - 4.12) * z / LEN) * (1 - z / HUB)
        dam = DAMAGE1 * ratio ** 5
        say(f"seam at {z:g} m", stress_ratio=ratio, damage=dam, with_step=dam * more)
    say("step damage", at_limit=cm.offset_factor(3.0, 50), worst=cm.offset_factor(worst, 50),
        ratio=(cm.offset_factor(worst, 50) / cm.offset_factor(3.0, 50)) ** 5,
        damage=DAMAGE1 * (cm.offset_factor(worst, 50) / cm.offset_factor(3.0, 50)) ** 5,
        thin_wall=cm.offset_factor(3.0, 26))
    d = 4310.0
    out = lambda o: o / 100 * d / 4
    say("ovality", diff82=.0082 * d, out82=out(.82), out50=out(.50), crossed=out(.82) + out(.50),
        aligned=out(.82) - out(.50), limit=out(.70), limit_diff=.007 * d)
    csv("ch47-r-oval.csv", "a,one,two,tw", [(x, round(out(.82) * math.cos(2 * math.radians(x)), 3),
        round(out(.50) * math.cos(2 * math.radians(x)), 3),
        round(-out(.50) * math.cos(2 * math.radians(x)), 3)) for x in range(0, 361, 5)])
    # wavy flange: part of the preload bends it shut
    k, low = 200.0, .9 * PRELOAD
    for g in (0., .55, 1.1, 1.2, 1.6):
        say(f"flange {g}", closing=k * g, opens=cm.opening_load(low, k * g, PHI),
            ratio=cm.opening_load(low, k * g, PHI) / BOLT)
    say("flange limit", mm=(low - (1 - PHI) * BOLT) / k, need=(1 - PHI) * BOLT, low=low)
    csv("ch47-r-flange.csv", "g,opens", [(round(g, 2), round(cm.opening_load(low, k * g, PHI), 1))
                                         for g in np.arange(0, 2.01, .1)])
    # anchor cage
    say("cage grout", low_side=40 + .92 * 4.3)
    say("cage", before=.08, after=.92, hub=.92 * HUB, high=.92 * 4.3, moved=(.92 - .08) * 4.3,
        budget=.92 + .60 + .93, budget_flat=.60 + .93, day_one=100 * (.92 + .60) / 3,
        year_25=100 * (.92 + .60 + .93) / 3)


# ------------------------------------------------------ D. bars and concrete
BARS = {"B1": (32, 11.0, 320), "B2": (32, 70.0, 26), "T1": (25, 10.0, 300), "P1": (32, 4.5, 180), "L1": (16, 3.0, 1400)}
SHOP = [("B1", 32, 11.0, 320), ("B2", 32, 70.0, 26), ("T1", 20, 10.0, 300), ("P1", 32, .0045, 180),
        ("L1", 16, 3.0, 1400), ("L1", 16, 3.0, 1400)]
F05 = [33.5, 35.0, 31.8]
SD_CONCRETE, GOOD = 3.8, 41.7
TRUCKS = [   # minutes from the plant to empty, concrete C, water added L: the first 15 of F05
    (52, 33, 0), (58, 33, 0), (61, 34, 0), (55, 34, 0), (63, 35, 0), (70, 35, 0), (96, 37, 0), (66, 36, 40),
    (72, 37, 0), (65, 38, 0), (59, 38, 0), (64, 38, 0), (88, 39, 0), (61, 39, 0), (57, 39, 0)]


def concrete() -> None:
    t = 0
    for m, (d, l, n) in BARS.items():
        x = cm.bar_mass(d) * l * n / 1000
        t += x
        say(f"bars {m}", drawing=x)
    s = 0
    for m, d, l, n in SHOP:
        x = cm.bar_mass(d) * l * n / 1000
        s += x
        say(f"shop {m}", mass=x)
    say("bars total", drawing=t, shop=s, diff=s - t, pct=100 * (s / t - 1))
    say("bar rule", exact=pi / 4 * 1e-6 * 7850 * 162)
    say("trucks", number=893 / 8, late=sum(a > 90 for a, *_ in TRUCKS), hot=sum(b > 32 for _, b, _ in TRUCKS),
        wet=sum(c > 0 for *_, c in TRUCKS), sample_share=3 / 112)
    lnb = math.log(18.5)
    base = 165 / 380
    for litres in (40, 100, 200, 230):
        dw = litres / 8 / 380
        say(f"water {litres}", per_m3=litres / 8, wc=base + dw, loss_pct=100 * (1 - math.exp(-lnb * dw)))
    loss = 1 - mean(F05) / GOOD
    say("water needed", loss_pct=100 * loss, dwc=-math.log(1 - loss) / lnb, per_truck=-math.log(1 - loss) / lnb * 380 * 8)
    say("one hundredth", pct=100 * (1 - math.exp(-lnb * .01)))
    csv("ch47-r-water.csv", "wc,f", [(round(x, 3), round(GOOD * math.exp(-lnb * (x - base)), 2))
                                     for x in np.arange(.40, .561, .01)])
    # acceptance: mean of three against two limits
    say("F05", mean=mean(F05), low=min(F05))
    for mu in (33.4, 35.0, 37.0, 39.0, 41.25, 41.7, 44.0):
        a, b = (cm.pass_probability(mu, SD_CONCRETE, 3, x) for x in (35, 39))
        say(f"accept {mu}", fck=mu - 1.645 * SD_CONCRETE, rule35=a, rule39=b)
    say("accept six", bad35=cm.pass_probability(37, SD_CONCRETE, 6, 35), bad39=cm.pass_probability(37, SD_CONCRETE, 6, 39),
        good39=cm.pass_probability(41.7, SD_CONCRETE, 6, 39))
    rng = np.random.default_rng(47)               # second part of the rule: no cube below 31
    for mu in (37.0, 41.7):
        x = rng.normal(mu, SD_CONCRETE, (2_000_000, 3))
        ok = x.mean(axis=1) >= 39
        say(f"accept two parts {mu}", mean_only=float(ok.mean()), both=float((ok & (x.min(axis=1) >= 31)).mean()))
    say("one bad truck", mean=mean([48, 46, 24]))
    say("seven days", good=.70 * GOOD, f05=.70 * mean(F05))
    for tag, fy, fu in (("RB-01", 520, 640), ("RB-03", 540, 560), ("RB-06", 650, 760)):
        say(f"bar {tag}", ratio=fu / fy)
    csv("ch47-r-oc.csv", "mu,a,b", [(round(m, 2), round(100 * cm.pass_probability(m, SD_CONCRETE, 3, 35), 2),
        round(100 * cm.pass_probability(m, SD_CONCRETE, 3, 39), 2)) for m in np.arange(30, 46.1, .5)])
    cores = [32.1, 30.4, 33.0]
    say("cores", mean=mean(cores), low=min(cores), need=.85 * 35, single=.75 * 35)
    # foundation from an assumed ground: the mound
    for h in (1.0, .5, 0.):
        v = 40.6 + (48.9 - 40.6) * h
        say(f"mound {h}", v=v)


# ------------------------------------------------------ E. zinc and the PV field
ZINC = {"Z-01": [92, 98, 105, 88, 101, 96, 110, 94], "Z-02": [72, 69, 80, 75, 66, 78, 71, 70]}
ROWS = {1: -1, 2: 3, 3: 4, 4: 0, 5: 2, 6: -2, 7: 31, 8: -6, 9: 2, 10: -2}


def field() -> None:
    for lot, x in ZINC.items():
        m, s, n = mean(x), stdev(x), len(x)
        lower = m - 1.895 * s / math.sqrt(n)
        say(f"zinc {lot}", mean=m, sd=s, low=min(x), lower=lower, salt=m / 8, wet=m / 3, dry=m / 1,
            salt_low=lower / 8, wet_low=lower / 3, dry_low=lower)
    say("zinc need 25", salt=25 * 8, wet=25 * 3, dry=25 * 1)
    say("zinc mass", g_per_um=7.14, face=85 * 7.14, both=2 * 85 * 7.14, steel=3.0 * 7850 / 1000,
        pct=100 * 2 * 85 * 7.14 / (3.0 * 7850), z02=2 * mean(ZINC["Z-02"]) * 7.14)
    # torque tube: drive in the middle, 30 m to each end
    g, r, t, half, c = 80e9, .068, .004, 30.0, 2.278
    j = 2 * pi * r ** 3 * t
    say("tube", j=j * 1e6)
    for v in (12.0, 18.0, 25.0, 41.1):
        q = .5 * 1.09 * v ** 2
        m = q * .1 * c ** 2
        a = m * half ** 2 / (2 * g * j)
        say(f"wind {v:g}", q=q, per_m=m, drive=m * 60 / 1000, share=m * 60 / 1000 / 40, twist=math.degrees(a),
            edge_mm=1000 * a * c / 2)
    for b in (.08, .15, .21):
        say(f"play {b}", edge_mm=1000 * math.radians(b) * c / 2)
    csv("ch47-r-tube.csv", "x,tw", [(round(x, 1), round(math.degrees(.5 * 1.09 * 18 ** 2 * .1 * c ** 2
        * (half * x - x ** 2 / 2) / (g * j)), 4)) for x in np.arange(0, 30.1, 1)])
    tube_y = [0.0, 3.1, 5.8, 9.4, 14.2, 18.9, 16.0, 13.1, 9.0, 4.4, 0.4]     # every 6 m
    off, at = cm.straightness([6 * k for k in range(11)], tube_y)
    say("tube bow", mm=off, at=at)
    say("rigs", rig_days=25200 / 220)
    say("thermal", mm=30 * 12e-6 * 80 * 1000)
    # posts: 10 rows of 12, one row moved as a whole
    rng = np.random.default_rng(4707)
    pts, outside = [], {}
    for row, shift in ROWS.items():
        e = rng.normal(0, 7.1, 12)
        e = e - e.mean()
        y = shift + e * 7.1 / e.std(ddof=1)
        outside[row] = int((abs(y) > 25).sum())
        pts += [(row, round(float(v), 1)) for v in y]
    csv("ch47-r-posts.csv", "row,off", pts)
    off7 = [v for r_, v in pts if r_ == 7]
    say("posts", outside=sum(outside.values()), in_row7=outside[7], inside_row7=12 - outside[7],
        pct=100 * sum(outside.values()) / 120, mean7=mean(off7), se=7.1 / math.sqrt(12), sigmas=31 / (7.1 / math.sqrt(12)),
        chance_pct=100 * 2 * (1 - N01.cdf(25 / 7.1)))
    say("bearing gap", set_at_25=30 * 12e-6 * 40 * 1000, longer_from_5=30 * 12e-6 * 60 * 1000, shorter_from_5=30 * 12e-6 * 20 * 1000)
    say("fasteners", n=math.log(.05) / math.log(.99), diag=math.hypot(3.6, 2.4))


# ------------------------------------------------------ F. release
def register():
    """Synthetic register: two reports a week for a year; every fifth waits for another's signature."""
    rng = np.random.default_rng(47)
    rows = []
    for k in range(-80, 104):
        day = 3.5 * k
        slow = k % 5 == 0
        life = float(rng.uniform(130, 210)) if slow else float(rng.uniform(5, 23))
        rows.append((day, day + life, slow))
    return rows


def release() -> None:
    rows = register()
    days = np.arange(182, 364)
    open_ = np.array([sum(a <= d < b for a, b, _ in rows) for d in days])
    closed = [b - a for a, b, _ in rows if 182 <= a < 364 and b < 364]
    came = sum(182 <= a < 364 for a, *_ in rows)
    lam = came / 26
    true = [b - a for a, b, _ in rows if 182 <= a < 364]
    say("register", came=came, per_week=lam, open_mean=float(open_.mean()), open_end=int(open_[-1]),
        closed_mean=mean(closed), closed_n=len(closed), little_days=7 * float(open_.mean()) / lam, true_mean=mean(true),
        slow_share=.2, slow_days=(45 - .8 * 13) / .2)
    say("little", w=7 * 13 / 2, two_weeks=2 * 2)
    csv("ch47-r-open.csv", "day,n", [(int(d - 182) / 7, int(n)) for d, n in zip(days, open_) if (d - 182) % 7 == 0])
    # start of the fabrication before the crane: 13 days a turbine in chapter 31
    for a in (9, 13, 16, 17):
        lead = 11 * max(a - CRANE, 0) + a
        say(f"lead {a}", days=lead, with_buffer=lead + 7)
    say("lead first tower", ready_before=11 * (17 - CRANE))
    say("late section", cost=7 * 29)
    say("reviewer", records=86 * 48, days=86 * 48 / 280)
    csv("ch47-r-lead.csv", "n,crane,shop", [(k, CRANE * (k - 1), 17 * k - 61) for k in range(1, 13)])


# ------------------------------------------------------ project sheet, examples, exercises
def project() -> None:
    # sheet TW-001: section M2-3 (36 mm) and post lot Z-05, foundation F09
    say("p mass", shell=shell(3.56, 36), full=EXTRA * shell(3.56, 36), weighed=86.1,
        pct=100 * (86.1 / (EXTRA * shell(3.56, 36)) - 1))
    say("p cev", h1=cm.cev(.15, 1.44, cu=.03), h2=cm.cev(.18, 1.56, cr=.05, cu=.06))
    say("p step", e=cm.seam_offset(9, -8), factor=cm.offset_factor(cm.seam_offset(9, -8), 36))
    say("p ndt", planned=.1 * 24, done=1.8, pct=100 * 1.8 / 24)
    z = [81, 88, 79, 90, 84, 86, 83, 89]
    say("p zinc", mean=mean(z), sd=stdev(z), low=min(z), lower=mean(z) - 1.895 * stdev(z) / math.sqrt(8), wet=mean(z) / 3,
        wet_low=(mean(z) - 1.895 * stdev(z) / math.sqrt(8)) / 3)
    c = [41.2, 42.6, 40.7]
    say("p cubes", mean=mean(c), low=min(c), pass_if_bad=cm.pass_probability(37, 3.8, 3, 39))
    say("p oval", pct=.61, limit=.7)
    # worked example: small tower, take-off and load path
    raw = [shell(3.0, 24, 20), shell(2.6, 18, 20)]
    say("x takeoff", s1=raw[0], s2=raw[1], full=1.12 * sum(raw))
    r = 1500.0
    n = 35e9 / (pi * r * r)
    knock = .4 * .605 * 210000 * 24 / r
    weight = 2.2e6 / (2 * pi * r * 24)
    say("x buckling", knock=knock, cap=1 / (1 / knock + 1 / 345), weight=weight, pressed=n / 24 + weight,
        used=(n / 24 + weight) * (1 / knock + 1 / 345))
    say("x path", n=n, stress=n / 24, bolt=1000 * (4 * 35 / (80 * 2.9) - 2.2 / 80), opens=cm.opening_load(.9 * 800, 0, .14))
    say("x step", e=cm.seam_offset(6, -10), factor=cm.offset_factor(cm.seam_offset(6, -10), 24))
    # exercises
    say("e shell", t=shell(3.94, 45), can=shell(3.94, 45, 2.5))
    say("e cev", v=cm.cev(.16, 1.50, cr=.08, ni=.03, cu=.06))
    say("e hydrogen", h36=48 * (36 / 50) ** 2, t24=50 * math.sqrt(.5))
    n = next(k for k in range(1, 81) if 1 - comb(76, k) / comb(80, k) >= .9)
    say("e sample", eight=1 - comb(76, 8) / comb(80, 8), n90=n, share=100 * n / 80)
    say("e step", e=cm.seam_offset(8, -7), f36=cm.offset_factor(cm.seam_offset(8, -7), 36))
    say("e oval", out=.006 * 3560 / 4, diff=.006 * 3560)
    say("e flange", wave5=(.95 * PRELOAD - (1 - PHI) * BOLT) / 200, opens=cm.opening_load(1440, 200 * .8, .14), ratio=cm.opening_load(1440, 160, .14) / 1375)
    say("e cage", hub=.5 * 100, high=.5 * 4.3, left=3 - 1.6 - .6, left_hub=(3 - 1.6 - .6) * 100, left_edge=(3 - 1.6 - .6) * 4.3)
    rows = [cm.bar_mass(d) * l * k / 1000 for d, l, k in ((20, 6, 240), (22, 6, 240), (25, 7, 200), (25, 7, 172))]
    say("e bar rows", a=rows[0], a_shop=rows[1], b=rows[2], b_shop=rows[3], total=rows[0] + rows[2], shop=rows[1] + rows[3])
    say("e bars", mass=cm.bar_mass(25) * 9.0 * 260 / 1000, wrong=cm.bar_mass(28) * 9.0 * 260 / 1000)
    dw = 60 / 7.5 / 380
    say("e water", per_m3=60 / 7.5, wc=165 / 380 + dw, loss=100 * (1 - math.exp(-math.log(18.5) * dw)))
    say("e water 10", dw=math.log(1 / .9) / math.log(18.5), litres=math.log(1 / .9) / math.log(18.5) * 380 * 8)
    say("e equal errors", limit=(37 + 41.7) / 2, error=cm.pass_probability(37, 3.8, 3, 39.35), n=(1.645 * 3.8 / 2.35) ** 2)
    say("e accept", p35=cm.pass_probability(38, 3.0, 3, 35), p39=cm.pass_probability(38, 3.0, 3, 39), fck=38 - 1.645 * 3)
    say("e zinc", mass=2 * 100 * 7.14, wet=100 / 3, salt=100 / 8)
    q = .5 * 1.09 * 15 ** 2 * .1 * 2.278 ** 2
    j = 2 * pi * .068 ** 3 * .004
    say("e tube", twist=math.degrees(q * 900 / (2 * 80e9 * j)), short=math.degrees(q * 400 / (2 * 80e9 * j)))
    say("e tube length", l=math.sqrt(2 * 632000 * math.radians(1) / q))
    say("e little", w=7 * 9 / 1.5, quick=1.2 * 1.5, slow=.3 * 20)
    say("e lead", d=11 * 3 + 16, pace40=(40 + 11 * CRANE) / 12)
    say("e posts", se=8 / math.sqrt(12), z=9 / (8 / math.sqrt(12)), n=(3 * 7.1 / 5) ** 2, smallest=3 * 7.1 / math.sqrt(12))
    say("e xray", way=.1 / math.sin(math.radians(6)), pct=100 * .1 / math.sin(math.radians(6)) / 36,
        lost_deg=math.degrees(math.asin(.1 / (.015 * 36))))


def main() -> None:
    for f in (amounts, steel, ndt, shape, concrete, field, release, project):
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
