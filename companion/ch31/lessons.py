"""Chapter 31 (rewrite of 2026-12): the numbers of the lessons, the worked
examples and the project sheet, and the data of the new figures.

    python -m companion.ch31.lessons

Writes expected/lessons.txt and diagrams/data/ch31-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were: chapters 47
and 59 use some of them. Every input is a teaching value. None of the
results is a lift plan, a lashing plan, a route permit or a safe distance.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch14 import lessons as l14
from companion.ch14 import sources as s14
from companion.ch30 import lessons as l30
from companion.ch31 import sources as src
from companion.ch32 import lessons as l32
from companion.ch31.common import csv, emit
from plantp import datapack
from plantp import logistics as lg
from plantp import siting as st

G = 9.81
# ------------------------------------------------------------- values of other chapters
# [start: taken]
TOWER_T = 417.0                 # ch 30: tower with flanges and internals, t
WALLS = (50, 45, 36, 26)        # ch 30: walls of the four sections, mm
BARE_HZ = 0.56                  # ch 30: complete tower without the nacelle
TOP_D = 3.0                     # ch 30: diameter at the tower top, m
BASE_R, MOUND_H = 12.0, 1.0     # ch 30: base radius and height of the soil mound over it, m
PIT_M3, PIT_H = 25_400 / 12, 3.5  # ch 29: excavation of one base, m3 and depth
BOLT_H = 24.0                   # ch 30: bolting of one turbine, two tools, h
CLAY_KPA = 51.0                 # ch 29: allowed on the T07 clay (cu 20 kPa assumed)
OUTRIGGER = (2400.0, 2.5, 6.0)  # ch 29: outrigger load kN on a mat, m
TRAFO_T = (95.0, 72.0)          # ch 25: complete, and as transported, t
CONTAINER_T = 38.0              # ch 19: alternative plan only
ORDER_MONTH, DELIVERY = 16, 24  # ch 22: transformer order, months
FARM_MWH = 191_870.0            # ch 13: wind farm P50, before the losses of ch 15
PRICE = 70.0                    # u/MWh, ch 21
# [end: taken]

AXLE_LIMIT = 120.0              # kN, teaching permit value
RATE = 29.0                     # k u a day: main crane 25, assist crane 4
HOLD = 3.0                      # k u a day: one nacelle kept on site (space, guard, heating, handling)
MOB = 180.0                     # k u, one mobilisation of the main crane
WORK, MOVE = 10, 3              # crane days a turbine, days to the next pad
RHO = 1.1                       # kg/m3, a cold day at 1,200 m
DAY = (6, 18)                   # working hours
LOG: list[str] = []


def say(text: str) -> None:
    LOG.append(text)


# ------------------------------------------------------------- A: road
@lru_cache(maxsize=1)
def sections() -> tuple[float, ...]:
    """Mass of the four tower sections, t: chapter 30's walls, fittings spread evenly."""
    m = l30.pieces(WALLS, TOWER_T)[:, 3]
    return tuple(float(m[i:i + 25].sum() / 1e3) for i in (0, 25, 50, 75))


def axle(payload: float, trailer: float, n: int, share: float = .05) -> float:
    return lg.axle_loads(payload, 30., trailer, n, tractor_axles=4, tractor_share=share)[1]


TRAILER = {10: 30., 12: 36., 14: 34., 16: 42., 8: 25.}     # own mass, t, first-draft values
VEHICLES = [("nacelle", 160., 12, 40.), ("nacelle", 160., 16, 42.), ("section 1, first plan", 124., 14, 34.),
            ("section 1, now", None, 14, 34.), ("section 1, now", None, 16, 42.), ("section 2", 0, 14, 34.),
            ("section 1, as ch 47", 159., 16, 42.), ("transformer", 72., 8, 25.)]


def moment_ratio(gross_t: float, group: float, span: float, allowed: float) -> float:
    """Mid-span moment over the allowed one; of a group longer than the span only span/group of the load counts."""
    gross_t *= min(1., span / group)
    return lg.bridge_moment_ratio(gross_t * G, group, span, allowed)


def widening(r: float, ell: float) -> float:
    return r - math.sqrt(r * r - ell * ell) if ell < r else math.inf


SUPPORTS, OVER = 52., 22.      # blade trailer: distance of its two supports, blade behind the last one, m


def one_vehicle(r: float, supports: float = SUPPORTS, over: float = OVER) -> tuple[float, float]:
    """(inside, tip outside) of one vehicle whose two supports follow the centre line of radius r."""
    w = widening(r, supports / 2)
    return w, math.hypot(r - w, supports / 2 + over) - r


def envelope(payload: float, trailer: float, n: int, span: float, gap: float) -> float:
    """Largest moment under any axle, kN m: trailer axles 1.5 m apart, four tractor axles 1.4 m apart."""
    load = [((trailer + .95 * payload) * G / n, 1.5 * k) for k in range(n)]
    x0 = load[-1][1] + gap
    load += [((30 + .05 * payload) * G / 4, x0 + 1.4 * k) for k in range(4)]
    best = 0.
    for shift in np.arange(-load[-1][1], span, .1):
        on = [(q, x + shift) for q, x in load if 0 < x + shift < span]
        left = sum(q * (span - x) for q, x in on) / span
        for _, x in on:
            best = max(best, left * x - sum(q * (x - y) for q, y in on if y < x))
    return best


def radius_for(ell: float, w: float) -> float:
    return (ell * ell + w * w) / (2 * w)


def pull(gross: float, slope: float, crr: float = .02) -> float:
    th = math.atan(slope)
    return gross * G * (math.sin(th) + crr * math.cos(th))


def slope_limit(driven_t: float, gross_t: float, mu: float, crr: float = .02) -> float:
    """tan of the steepest slope one tractor climbs before its wheels spin (small angles)."""
    return mu * driven_t / gross_t - crr


def convoys(sets: int, parking: int, cycle: int = 4) -> float:
    """Convoys a week: vehicle sets with a cycle in nights, and parking places."""
    return min(7 * sets / cycle, 7. * parking)


def road() -> None:
    s = sections()
    say("A sections t: " + ", ".join(f"{x:.1f}" for x in s) + f"; sum {sum(s):.0f}; first plan 124+96+71+50 = 341;"
        f" section 1 {s[0] - 124:+.1f} t = {100 * (s[0] / 124 - 1):.0f} %")
    for nm, pay, n, tr in VEHICLES:
        pay = s[0] if pay is None else s[1] if pay == 0 else pay
        say(f"A axle {nm}: ({tr:.0f} + 0.95 x {pay:.0f}) x 9.81 / {n} = {axle(pay, tr, n):.1f} kN;"
            f" tractor axle {(30 + .05 * pay) * G / 4:.0f}")
    say(f"A axle: heaviest payload on 16 axles at 120 kN {(120 * 16 / G - 42) / .95:.1f} t; on 14 "
        f"{(120 * 14 / G - 34) / .95:.1f} t")
    for nm, gross, grp in (("nacelle", 232., 24.), ("section 1", s[0] + 72, 24.), ("section 1 first plan", 124 + 64., 21.), ("section 2", s[1] + 64, 21.),
                           ("transformer", 127., 12.)):
        for b, span, allow in src.BRIDGES:
            r = moment_ratio(gross, grp, span, allow)
            say(f"A bridge {nm} {gross:.0f} t on {b} {span:.0f} m: M {r * allow:,.0f} kNm, ratio {r:.2f}")
    for nm, pay, tr, n in (("nacelle", 160., 42., 16), ("section 1", s[0], 42., 16), ("section 2", s[1], 34., 14)):
        q = [envelope(pay, tr, n, 32., gap) / 9000 for gap in (3., 4.5, 6.)]
        say(f"A bridge river, separate axles, {nm}: ratio {min(q):.2f}-{max(q):.2f}")
    b32 = (9000 / (232 * G))
    say(f"A bridge river: 8 - a/8 = {b32:.3f} -> group {8 * (8 - b32):.1f} m needed for the nacelle; "
        f"gross allowed at 24 m {9000 / (8 - 3) / G:.0f} t")
    csv("ch31-r-bridge.csv", "a,river,over", [(a, round(moment_ratio(232., a, 32, 9000), 3),
                                               round(moment_ratio(232., a, 24, 6500), 3)) for a in range(10, 33)])
    for r in (12, 10, 25, 40, 60, 90, 120, 150):
        say(f"A bend R {r}: blade half 37 m w {widening(r, 37):.1f}; trailer 6 m {widening(r, 6):.1f}; "
            f"12 m {widening(r, 12):.1f}; tip sweep 22 m {math.hypot(r, 22) - r:.1f}")
    for r in (12, 10, 60, 90, 114, 120, 150, 200):
        if r > SUPPORTS / 2:
            a, b = one_vehicle(r)
            say(f"A one vehicle R {r}: inside {a:.1f}, tip outside {b:.1f}, together {a + b:.1f} m")
        else:
            say(f"A one vehicle R {r}: supports {SUPPORTS:.0f} m apart have no solution")
    for ell, w in ((26, 3), (37, 3), (37, 6), (12.5, 3), (6, 3), (29, 3)):
        say(f"A bend radius for l {ell}, w {w}: {radius_for(ell, w):.0f} m")
    csv("ch31-r-bend.csv", "r,inside,tip,ends", [(r, *(round(x, 2) for x in one_vehicle(r)), round(widening(r, 37), 2))
                                                 for r in range(40, 205, 5)])
    for p in (0, .02, .04, .05, .064, .08, .10, .12):
        say(f"A grade {100 * p:.1f} %: pull {pull(232, p):.0f} kN")
    for mu in (.6, .3):
        say(f"A grip mu {mu}: one tractor on 38 t {mu * 38 * G:.0f} kN, limit {100 * slope_limit(38, 232, mu):.1f} %; "
            f"two {100 * slope_limit(68, 262, mu):.1f} %")
    say(f"A grip, three tractors, wet: {100 * slope_limit(98, 292, .3):.1f} %")
    say(f"A grade two tractors 6.4 %: pull {pull(262, .064):.0f}, grip wet {.3 * 68 * G:.0f}")
    csv("ch31-r-grade.csv", "p,pull", [(p / 2, round(pull(232, p / 200), 1)) for p in range(0, 25)])
    t = [(n, km, v, km / v) for n, km, v in src.ROUTE]
    say("A route h: " + ", ".join(f"{n} {h:.2f}" for n, _, _, h in t) + f"; drive {sum(x[3] for x in t):.1f}, "
        f"with 3 h stops {sum(x[3] for x in t) + 3:.1f}; km {sum(x[1] for x in t):.0f}; first two {t[0][3] + t[1][3]:.1f}")
    for sets, park in ((1, 1), (2, 1), (4, 1), (2, 2)):
        c = convoys(sets, park)
        say(f"A convoys {sets} sets {park} parking: {c:.2f} a week; 36 convoys {36 / c:.1f} weeks = {36 / c * 7:.0f} d;"
            f" 108 singles {108 / c * 7:.0f} d; days a turbine at 3 convoys {21 / c:.0f}")
    for nm, mi in (("town bypass", 25), ("district junctions", 15), ("ramp", 10)):
        say(f"A closure {nm}: {mi} min x 36 = {mi * 36 / 60:.0f} h; x 108 = {mi * 108 / 60:.0f} h")
    d = s14.DWELLINGS["roadside house D"]
    say(f"A map: house D to the road {d[1] - 600:.0f} m; track junction to entrance {7600 - 6500} m; village to the road "
        f"{6250 - 600} m; farmhouse C to the entrance {math.dist(s14.DWELLINGS['farmhouse C'], s14.SITE_ENTRANCE):.0f} m")
    for v in (15, 20, 25, 30):
        f = .5 * RHO * v * v * 1.2 * 74 * 3 * .6 / 1e3
        say(f"A crosswind {v}: {f:.1f} kN, ratio {f * 4 / (52 * G * 1.5):.2f}")
    w = 160 * G
    say(f"A securing: weight {w:.0f}; 0.8 g {.8 * w:.0f}, friction 0.3 {.3 * w:.0f}, rest {.5 * w:.0f}; side 0.5 g "
        f"{.5 * w:.0f}, rest {.2 * w:.0f} kN")


# ------------------------------------------------------------- B: lifts
HALF_CRANE = 4.5                # m, half the width over the tracks (side of the crane to the tower)
MAT = 6.0                       # m, mat length across a track 1.5 m wide
SLOPE = 1.5                     # m of run for each metre of the mound's side
TOE = BASE_R + SLOPE * MOUND_H
RADIUS = TOE + (MAT - 1.5) / 2 + HALF_CRANE


def pit_edge() -> float:
    """Radius at the ground of a cone-shaped pit with the bottom radius of the base."""
    lo, hi = BASE_R, 30.
    while hi - lo > 1e-6:
        r = (lo + hi) / 2
        v = math.pi * PIT_H / 3 * (BASE_R ** 2 + BASE_R * r + r * r)
        lo, hi = (lo, r) if v > PIT_M3 else (r, hi)
    return lo


LIFTS = [   # lift, load t (None: section), rigging t, radius m, tandem, near live
    ("section 1", 0, 6., RADIUS, True, False), ("section 2", 1, 5., RADIUS, False, False), ("section 3", 2, 5., RADIUS, False, False),
    ("section 4", 3, 4., RADIUS, False, False), ("nacelle", 160., 8., RADIUS, False, False),
    ("rotor star", 111., 9., RADIUS, True, False), ("single blade", 22., 8., RADIUS, False, False),
    ("transformer", 72., 6., 12., False, True)]


def grade_of(use: float, tandem: bool, live: bool) -> str:
    return "critical" if use > .8 or tandem or live else "complex" if use > .6 else "routine"


def load_of(x) -> float:
    return sections()[x] if isinstance(x, int) else x


CRANE_T, COUNTER_T, TRACK = 600., 250., (1.5, 12.)
AREAS = {"nacelle": (14 * 4.3, 168.), "rotor star": (3 * 74 * 2.5, 120.), "single blade": (74 * 2.5, 30.),
         "section 2": (25 * 4.12, None), "section 4": (25 * 3.38, None)}


def push(v: float, area: float) -> float:
    return lg.wind_on_load(v, area, rho=RHO) / 1e3


def lifts() -> None:
    for nm, m, rig, r, tan, live in LIFTS:
        m = load_of(m)
        cap = lg.chart_capacity(r, src.CRANE_CHART)
        u = (m + rig) / cap
        say(f"B lift {nm}: {m:.0f}+{rig:.0f} = {m + rig:.0f} t at {r:.2f} m, chart {cap:.1f}, use {u:.2f}, {grade_of(u, tan, live)}")
    say(f"B mound: toe {TOE:.1f} m from the tower axis, mat outside the track {(MAT - 1.5) / 2:.2f}, crane half width {HALF_CRANE}:"
        f" smallest radius {RADIUS:.2f} m; first plan 16 m puts the near track edge at {16 - HALF_CRANE:.1f} m, inside {BASE_R:.0f}")
    say(f"B pit edge at the ground {pit_edge():.1f} m; mats clear of the refilled pit need {pit_edge() + RADIUS - TOE:.1f} m")
    say(f"B pad: from {TOE:.1f} to {TOE + 30:.1f} m, 45 m along; crane centre {RADIUS - TOE:.2f} m inside its edge")
    for r in (14, 15, 16, 17, 18, 20, 21):
        say(f"B nacelle at {r} m: chart {lg.chart_capacity(r, src.CRANE_CHART):.0f}, use "
            f"{168 / lg.chart_capacity(r, src.CRANE_CHART):.2f}, load moment {168 * r:,} t m; chart moment "
            f"{lg.chart_capacity(r, src.CRANE_CHART) * r:,.0f}")
    lo, hi = 12., 40.
    while hi - lo > 1e-4:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lg.chart_capacity(mid, src.CRANE_CHART) > 210 else (lo, mid)
    say(f"B nacelle reaches 0.80 at {lo:.1f} m, 1.00 at {np.interp(-168, [-c for _, c in src.CRANE_CHART], [r for r, _ in src.CRANE_CHART]):.1f} m")
    csv("ch31-r-chart.csv", "r,c", src.CRANE_CHART)
    tot = (CRANE_T + COUNTER_T + 168) * G
    area = 2 * TRACK[0] * TRACK[1]
    say(f"B tracks: {tot:.0f} kN on {area:.0f} m2 = {tot / area:.0f} kPa, edge twice {2 * tot / area:.0f}; empty "
        f"{(CRANE_T + COUNTER_T) * G / area:.0f} kPa; against the outrigger mat {2 * tot / area / (2400 / 15):.1f} times")
    front = TOE + TRACK[1] / 2
    cf = lg.chart_capacity(front, src.CRANE_CHART)
    say(f"B load over the front: radius {front:.1f} m, chart {cf:.0f}, use {168 / cf:.2f}")
    p_ = pit_edge()
    say(f"B near mat {TOE:.1f}-{TOE + MAT:.1f} m: {p_ - TOE:.1f} m on refill, {TOE + MAT - p_:.1f} m on natural ground")
    one = .7 * tot
    say(f"B edge under the mat with e = L/6: {2 * one / 72:.0f} kPa; under 0.5 m of gravel mean {one / (6.5 * 12.5):.0f}")
    for wide in (1.5, 6.):
        for z in (0., .5, 2.5):
            say(f"B one track 70 % {one:.0f} kN, width {wide} m, depth {z}: {lg_spread(one, wide, 12., z):.0f} kPa")
    walk = .5 * (CRANE_T + COUNTER_T) * G
    for wide in (1.5, 6.):
        say(f"B walking, one track {walk:.0f} kN, width {wide}, depth 0.5: {lg_spread(walk, wide, 12., .5):.0f} kPa")
    for nm, (a, m) in AREAS.items():
        m = m or load_of(1 if nm == "section 2" else 3) + 5
        say(f"B wind {nm} {a:.0f} m2, {m:.0f} t: " + "; ".join(
            f"{v} m/s {push(v, a):.1f} kN {100 * push(v, a) / (m * G):.1f} %" for v in (6, 8, 10, 12)))
    for v in (8, 10, 12):
        say(f"B sway of a blade on 15 m of rope at {v}: {15 * push(v, 185) / (30 * G):.2f} m; nacelle {15 * push(v, 60.2) / (168 * G):.2f}")
    csv("ch31-r-push.csv", "v,star,blade,nacelle", [(v, round(push(v, 555), 2), round(push(v, 185), 2), round(push(v, 60.2), 2))
                                                    for v in range(0, 13)])
    w = 168 * G
    for a in (0, 30, 60, 90, 120, 150):
        say(f"B sling {a} deg: {w / 2 / math.cos(math.radians(a / 2)):.0f} kN, factor {1 / math.cos(math.radians(a / 2)):.2f}, "
            f"squeeze {w / 2 * math.tan(math.radians(a / 2)):.0f}")
    csv("ch31-r-sling.csv", "a,t,s", [(a, round(w / 2 / math.cos(math.radians(a / 2))), round(w / 2 * math.tan(math.radians(a / 2))))
                                      for a in range(0, 145, 5)])
    say(f"B bolting: ch 30 {BOLT_H:.0f} h a turbine with two tools; four tools {BOLT_H / 2:.0f} h; five joints, mean "
        f"{BOLT_H / 5:.1f} and {BOLT_H / 10:.1f} h")


def lg_spread(p: float, b: float, w: float, z: float) -> float:
    return p / ((b + z) * (w + z))


# ------------------------------------------------------------- the partly built tower
@lru_cache(maxsize=8)
def bare(n: int) -> tuple[float, float, float]:
    """(Hz, top diameter, critical wind m/s) of the lowest n sections without a nacelle."""
    p = l30.pieces(WALLS, TOWER_T)[:25 * n]
    keep = l30.pieces
    try:
        l30.pieces = lambda walls, total: p
        f, _ = l30.tower_mode(WALLS, TOWER_T, top_t=1e-6)
    finally:
        l30.pieces = keep
    d = 4.5 - 1.5 * n / 4
    return float(f), d, float(f * d / .2)


@lru_cache(maxsize=1)
def wind() -> np.ndarray:
    return datapack.load_hourly()["ws_100m_ms"].to_numpy()


def share_near(v_c: float, height: float = 100., band: float = .15) -> float:
    v = wind() * (height / 100) ** .17
    return float(((v > (1 - band) * v_c) & (v < (1 + band) * v_c)).mean())


def tower_nights() -> None:
    for n in (1, 2, 3, 4):
        f, d, vc = bare(n)
        say(f"B bare tower {n} sections: {f:.2f} Hz, top {d:.2f} m, critical wind {vc:.1f} m/s, "
            f"{100 * share_near(vc, 25 * n):.1f} % of the hours at its top")
    v = wind().reshape(365, 24)
    f, d, vc = bare(4)
    lo, hi = .85 * vc, 1.15 * vc
    night = np.concatenate([np.r_[v[k, 18:], v[(k + 1) % 365, :6]][None] for k in range(365)])
    hit = ((night > lo) & (night < hi)).sum(1)
    say(f"B nights (18-06): band {lo:.1f}-{hi:.1f} m/s; nights with an hour in it {100 * (hit > 0).mean():.0f} %, "
        f"with 3 h or more {100 * (hit >= 3).mean():.0f} %")
    lo, hi = .85 * bare(3)[2], 1.15 * bare(3)[2]
    v3 = night * .75 ** .17
    hit3 = ((v3 > lo) & (v3 < hi)).sum(1)
    say(f"B nights, three sections: band {lo:.1f}-{hi:.1f}; nights with an hour in it {100 * (hit3 > 0).mean():.0f} %")


# ------------------------------------------------------------- weather
def day_run(day: int, limit: float, factor: float = 1.) -> int:
    """Longest run of working hours below the limit on a day of the year."""
    v = wind().reshape(365, 24)[day % 365, DAY[0]:DAY[1]] * factor
    best = run = 0
    for x in v:
        run = run + 1 if x < limit else 0
        best = max(best, run)
    return best


NEEDS = {"one section": (12., 4), "nacelle": (10., 6), "section 4 and nacelle": (10., 10), "rotor star": (8., 8),
         "single blade": (10., 4), "three single blades": (10., 12)}


def good_days(limit: float, hours: int, factor: float = 1.) -> np.ndarray:
    return np.array([day_run(k, limit, factor) >= hours for k in range(365)])


def longest_bad(ok: np.ndarray) -> int:
    best = run = 0
    for x in np.r_[ok, ok]:
        run = 0 if x else run + 1
        best = max(best, run)
    return min(best, 365)


def campaign(start: int, rule: str = "together", n: int = 12, factor: float = 1., extra: int = 0,
             rotor: str = "star") -> tuple[int, int, int, int]:
    """(days, days lost to wind, nights a bare tower stood, last day index).

    Ten work days a turbine, some of which need wind below a limit in the
    working hours; a day that fails is repeated. Three days to the next pad."""
    lim = {"S": (12., 8), "s": (12., 4), "4": (12., 4), "N": (10., 6), "T": (10., 10), "R": (8., 8), "B": (10., 4), "-": (99., 1)}
    # setting up, two sections, one section, [section 4 + nacelle | apart], ..., rotor, finishing
    top = ["T", "-"] if rule == "together" else ["4", "N"]
    seq = ["-", "S", "s"] + top + (["-", "R", "-", "-", "-"] if rotor == "star" else ["-", "B", "B", "B", "-"])
    t, lost, naked = start, 0, 0
    for _ in range(n):
        for k in seq:
            limit, h = lim[k]
            while day_run(t, limit, factor) < h:
                t += 1
                lost += 1
                if rule != "together" and k == "N":
                    naked += 1
            t += 1
            if rule != "together" and k == "4":
                naked += 1
        t += MOVE + extra
    return t - start, lost, naked, t


FIRST = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])


def three_nights(start: int, rule: str = "together", factor: float = 1.) -> tuple[int, int]:
    """(nights a three-section tower stands in a campaign, those with an hour in its critical band)."""
    lo, hi = .85 * bare(3)[2], 1.15 * bare(3)[2]
    v = wind().reshape(365, 24) * .75 ** .17
    lim = {"S": (12., 8), "s": (12., 4), "4": (12., 4), "N": (10., 6), "T": (10., 10), "R": (8., 8)}
    seq = ["-", "S", "s"] + (["T", "-"] if rule == "together" else ["4", "N"]) + ["-", "R", "-", "-", "-"]
    t, nights, hit = start, 0, 0
    for _ in range(12):
        put = None
        for k in seq:
            while k != "-" and day_run(t, *lim[k][:1], factor) < lim[k][1]:
                t += 1
            if k == "s":
                put = t
            if k in "T4" and put is not None:
                for d in range(put, t):
                    h = np.r_[v[d % 365, 18:], v[(d + 1) % 365, :6]]
                    nights += 1
                    hit += bool(((h > lo) & (h < hi)).any())
                put = None
            t += 1
        t += MOVE
    return nights, hit


def weather() -> None:
    d = datapack.load_hourly()
    a = math.log(d["ws_100m_ms"].mean() / d["ws_60m_ms"].mean()) / math.log(100 / 60)
    say(f"B height: shear exponent 60-100 m {a:.2f}; hook at 112 m: factor {1.12 ** a:.3f}")
    for nm, (lim, h) in NEEDS.items():
        ok = good_days(lim, h)
        m = [int(ok[FIRST[k]:FIRST[k] + (list(FIRST) + [365])[k + 1] - FIRST[k]].sum()) for k in range(12)]
        say(f"B days for {nm} ({h} h below {lim:.0f} in 06-18): {ok.sum()} = {100 * ok.mean():.0f} %; longest row of bad days "
            f"{longest_bad(ok)}; by month {m}")
        for f, why in ((1.02, "hook height"), (1.3, "limit read as a gust")):
            say(f"    {why} x {f}: {good_days(lim, h, f).sum()} days")
    b = np.array([good_days(*NEEDS[k]) for k in ("section 4 and nacelle", "rotor star")])
    days = np.r_[FIRST, 365]
    csv("ch31-r-days.csv", "m,top,rotor", [(k + 1, int(b[0][days[k]:days[k + 1]].sum()), int(b[1][days[k]:days[k + 1]].sum()))
                                           for k in range(12)])
    # the first draft's trap: windows at any hour against days with daylight
    for lim, h in ((10., 6), (8., 8)):
        say(f"B windows any hour {h} h < {lim:.0f}: {lg.weather_windows(wind(), lim, h)}; days in working hours {good_days(lim, h).sum()}")


def season() -> None:
    base = 12 * (WORK + MOVE)
    for rule in ("together", "apart"):
        r = np.array([campaign(s, rule)[:3] for s in range(365)])
        say(f"D campaign {rule}: base {base}; days min {r[:, 0].min()}, median {np.median(r[:, 0]):.0f}, max {r[:, 0].max()};"
            f" best start day {r[:, 0].argmin()}, worst {r[:, 0].argmax()}; lost {r[:, 1].min()}-{r[:, 1].max()};"
            f" bare nights {r[:, 2].min()}-{r[:, 2].max()}")
        say("    by month (1st): " + ", ".join(str(campaign(int(FIRST[k]), rule)[0]) for k in range(12))
            + ("; bare nights " + ", ".join(str(campaign(int(FIRST[k]), rule)[2]) for k in range(12)) if rule == "apart" else ""))
    for rule in ("together", "apart"):
        for f in (1.02, 1.3):
            r = np.array([campaign(s, rule, factor=f)[0] for s in range(365)])
            say(f"D campaign {rule}, wind x {f}: min {r.min()}, median {np.median(r):.0f}, max {r.max()}")
        q = np.array([three_nights(s, rule) for s in range(365)])
        say(f"D nights with three sections, {rule}: {q[:, 0].min()}-{q[:, 0].max()}, median {np.median(q[:, 0]):.0f}; "
            f"in the critical band median {np.median(q[:, 1]):.0f}")
    say(f"D six turbines end on day {6 * WORK + 5 * MOVE}, eleven on day {11 * WORK + 10 * MOVE}; difference "
        f"{5 * (WORK + MOVE)}; June campaign {campaign(151)[0] / 30.4:.1f} months, so it starts by month "
        f"{40 - campaign(151)[0] / 30.4:.1f} to end at month 40")
    r = np.array([campaign(s, "together", rotor="single")[0] for s in range(365)])
    say(f"D campaign with single blades: min {r.min()}, median {np.median(r):.0f}, max {r.max()}")
    r = np.array([campaign(s, "together", factor=1.3)[0] for s in range(365)])
    say(f"D campaign, limits read as gusts: min {r.min()}, median {np.median(r):.0f}, max {r.max()}")
    csv("ch31-r-season.csv", "m,days,lost", [(k + 1, campaign(int(FIRST[k]))[0], campaign(int(FIRST[k]))[1]) for k in range(12)])
    v = wind()
    mon = np.r_[FIRST, 365] * 24
    say("D mean wind by month: " + ", ".join(f"{v[mon[k]:mon[k + 1]].mean():.1f}" for k in range(12)))


# ------------------------------------------------------------- C: receipt and store
def store() -> None:
    fp = []
    for nm, (_, l_, w, _, n) in src.COMPONENTS.items():
        fp += [l_ * w] * n
    say(f"C store: one turbine {sum(fp):.0f} m2 bare, {lg.laydown_area(fp):,.0f} with aisles; blades {3 * 74 * 4.2:.0f} m2 = "
        f"{100 * 3 * 74 * 4.2 / sum(fp):.0f} %; pad {45 * 30} m2; boom strip {(140 + 20) * 12} m2")
    k = 25 * G
    for feet, area in ((2, .25), (4, .25), (4, 1.)):
        say(f"C cradle {feet} x {area}: {.65 * k / (feet * area):.0f} kPa")
    a = 74 * 3 * .6
    for v in (20, 25, 30, 35, 41):
        q = .5 * 1.09 * v * v / 1e3
        lift, drag = q * 74 * 3 * .5, 1.2 * q * a
        say(f"C stored blade {v} m/s: lift {lift:.0f} of {k:.0f} kN; side push {drag:.0f}, friction 0.4 with lift "
            f"{.4 * (k - lift):.0f}, without {.4 * k:.0f}")
    lo = math.sqrt(.4 * k * 1e3 / (.5 * 1.09 * (1.2 * a + .4 * 111)))
    say(f"C stored blade slides from {lo:.1f} m/s")
    for p in (.5, 1, 2, 4, 6, 10):
        say(f"C sampling {p} %: accepted {accept(50, 1, p / 100):.2f}")
    csv("ch31-r-oc.csv", "p,a", [(p / 2, round(accept(50, 1, p / 200), 4)) for p in range(0, 25)])
    say(f"C one in 160 bad, none in a sample of 20: {1 - 20 / 160:.3f}")
    for nm, vol in (("converter", 12.), ("switchgear panel", 6.), ("control cabinet", 2.)):
        say(f"C desiccant {nm}: {lg.desiccant_kg(vol, 3):.1f} and {lg.desiccant_kg(vol, 9):.1f} kg")
    say(f"C keeping 4 nacelles 8 weeks: {4 * (2 * 2 + 4 * .5 + 8 * .5 + 4 * 1 + 2 * .5):.0f} h")
    for nm, rate, lead in (("wire rope", .1, 10), ("hoses", 2., 3), ("pumps", .3, 6), ("mats", 1.5, 4)):
        mean = rate * lead / 4.33
        k_, cum = stock(mean)
        say(f"C spares {nm}: mean {mean:.2f}, stock {k_}, P {cum:.3f}; with none {math.exp(-mean):.2f}")
    say(f"C damage list: {4 * 3 + 6 * .5 + 8 + 40 + 2 * 1.5:.0f} k u")


def accept(n: int, c: int, p: float) -> float:
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(c + 1))


def stock(mean: float, level: float = .95) -> tuple[int, float]:
    k, term = 0, math.exp(-mean)
    cum = term
    while cum < level:
        k += 1
        term *= mean / k
        cum += term
    return k, cum


@lru_cache(maxsize=1)
def slips(n: int = 200_000, seed: int = 31) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(0, 4, n) + rng.exponential(1.5, n) + rng.choice([0, 0, 0, 0, 1, 2], n)


def port() -> None:
    for sets, wk in ((6, 3), (12, 2), (12, 1)):
        w = [k // wk * 7 for k in range(sets)]
        say(f"A port {sets} sets, {wk} a week: last waits {w[-1]} d, {.5 * sum(max(0, x - 21) for x in w):.0f} k u")
    w = [k * 13 for k in range(12)]
    say(f"A port at the crane's pace, 13 d a set: last {w[-1]} d, paid {.5 * sum(max(0, x - 21) for x in w):.0f} k u; two ships "
        f"six sets each {.5 * 2 * sum(max(0, x - 21) for x in w[:6]):.0f} k u")
    rng = np.random.default_rng(31)
    n = 200_000
    d = rng.lognormal(math.log(5), .5, n) + np.where(rng.random(n) < .08, rng.uniform(5, 20, n), 0.)
    say(f"A customs: P50 {np.percentile(d, 50):.1f}, P90 {np.percentile(d, 90):.1f}, over 21 d {100 * (d > 21).mean():.1f} %, "
        f"with a 14 d queue {100 * (d > 7).mean():.0f} %")


# ------------------------------------------------------------- D: programme
@lru_cache(maxsize=1)
def turbine_km() -> np.ndarray:
    """Distance between turbines along the road tree of chapter 14, km."""
    xy = np.vstack([np.array(s14.SITE_ENTRANCE), l14.lay()["W2b"]])
    edges, _ = st.minimum_spanning_tree(xy)
    d = np.full((13, 13), 1e9)
    np.fill_diagonal(d, 0)
    for i, j, *_ in edges:
        i, j = int(i), int(j)
        d[i, j] = d[j, i] = math.dist(xy[i], xy[j]) / 1000
    for k in range(13):
        d = np.minimum(d, d[:, [k]] + d[[k], :])
    return d[1:, 1:]


def shortest(last: int | None = None) -> tuple[float, list[int]]:
    """Shortest order of the twelve pads (Held-Karp), with a given last one."""
    d, n = turbine_km(), 12
    best = {(1 << j, j): (0., [j]) for j in range(n)}
    for size in range(1, n):
        new = {}
        for (mask, j), (c, path) in best.items():
            for k in range(n):
                if mask >> k & 1:
                    continue
                q = (mask | 1 << k, k)
                if q not in new or c + d[j, k] < new[q][0] - 1e-9:
                    new[q] = (c + d[j, k], path + [k])
        best = new
    ends = [v for (m, j), v in best.items() if last is None or j == last]
    c, p = min(ends, key=lambda x: x[0])
    return c, [k + 1 for k in p]


HOSPITAL = 35 + 10              # min: ch 32's drive between town and tower, taken for the way back


def help_times() -> dict[str, float]:
    """Minutes from the alarm at T07, chapter 32's numbers: on the ground, and at a hospital in the town."""
    day = l32.rescue(l32.drive(l32.turbine_roads()["T07"]))
    night, two, ambulance = l32.rescue(l32.HOME_TEAM), 2 + 1 + 15 + 10, l32.HOME_TEAM
    return {k: v for n, x in (("day", day), ("night", night), ("two", two))
            for k, v in ((n, x), (n + " hospital", max(x, ambulance) + HOSPITAL))}


def programme() -> None:
    say("D help, min: " + ", ".join(f"{k} {v:.0f}" for k, v in help_times().items()))
    for nm, last in (("free", None), ("T07 last", 6)):
        c, p = shortest(last)
        say(f"D order {nm}: {c:.1f} km, {p}")
    for m in (400, 600, 900, 1500, 3000):
        say(f"D crane move {m} m: walk {m / 500 + m / 400:.1f} h, rebuild {60 + m / 500:.0f} h")
    leave = MOB + 7 * RATE
    say(f"D T07 not ready: waiting {RATE:.0f} k u a day; leaving and coming back {MOB:.0f} + 7 x {RATE:.0f} = {leave:.0f} k u; "
        f"equal at {leave / RATE:.1f} days")
    late = slips()
    for b in (0, 3, 5, 7, 10, 14):
        idle = np.maximum(0, late - b).mean()
        say(f"D buffer {b} d: late {100 * (late > b).mean():.1f} %, idle {idle:.2f} d = {RATE * idle:.1f} k u, storage "
            f"{HOLD * b:.0f}, sum {RATE * idle + HOLD * b:.1f}; one more day saves {RATE * (late > b).mean():.1f}")
    cost = [(b / 2, round(RATE * float(np.maximum(0, late - b / 2).mean()), 2), HOLD * b / 2,
             round(RATE * float(np.maximum(0, late - b / 2).mean()) + HOLD * b / 2, 2)) for b in range(0, 33)]
    csv("ch31-r-buffer.csv", "b,idle,store,sum", cost)
    say(f"D buffer cheapest {min(cost, key=lambda r: r[3])}")
    e = FARM_MWH / 12 / 365
    for n in (1, 2):
        days = math.ceil(12 / n) * (WORK + MOVE)
        say(f"D cranes {n}: {days} d, {n * MOB + n * days * RATE:,.0f} k u")
    say(f"D turbine-days: one crane {13 * sum(range(1, 13))}, two {2 * 13 * sum(range(1, 7))}")
    done = [13 * (k + 1) - 13 * math.ceil((k + 1) / 2) for k in range(12)]
    say(f"D two cranes: {sum(done)} turbine-days earlier x {e:.1f} MWh x {PRICE:.0f} = {sum(done) * e * PRICE / 1e3:,.0f} k u, "
        f"only if each turbine may export at once; zero when the grid date decides")
    parts = {"sea": 210., "port": 35., "road": 160., "escort and permits": 55., "receipt and store": 25.,
             "cranes": (MOB + 156 * RATE) / 12}
    tot = sum(parts.values())
    say(f"D cost a turbine: {tot:.0f} k u; " + ", ".join(f"{k} {v:.0f} ({100 * v / tot:.0f} %)" for k, v in parts.items()))
    say(f"D diesel: 156 x 1,450 L = {156 * 1.45:.0f} m3, {156 * 1.45 * 2.7:.0f} t CO2")
    w = []
    v = wind()
    for k in range(364):
        run, t = 0, 24 * k + 6
        while run < 10:
            run = run + 1 if v[t % 8760] < 10 else 0
            t += 1
        w.append(t - 10 - (24 * k + 6))
    w = np.array(w)
    say(f"D wait for 10 h below 10 at any hour from 06:00: none {100 * (w <= 0).mean():.0f} %, mean {w.mean():.1f}, worst {w.max()} h")
    ok = good_days(10., 10)
    wd = [next(j for j in range(365) if ok[(k + j) % 365]) for k in range(365)]
    say(f"D wait in working days: none {100 * (np.array(wd) == 0).mean():.0f} %, mean {np.mean(wd):.2f} d = "
        f"{RATE * np.mean(wd):.0f} k u, worst {max(wd)} d = {RATE * max(wd):.0f} k u")
    csv("ch31-r-wait.csv", "d,share", [(j, round(100 * float((np.array(wd) == j).mean()), 1)) for j in range(0, max(wd) + 1)])
    say(f"D transformer: order month {ORDER_MONTH}, delivery {DELIVERY} months, on site month {ORDER_MONTH + DELIVERY}")


# ------------------------------------------------------------- E: export works
def tension_end(parts, w: float = 74., mu: float = .35, r0: float = 0.) -> float:
    """Pull (kN) after a list of ('s', metres) and ('b', degrees)."""
    t = r0
    for k, x in parts:
        t = t + mu * w * x / 1e3 if k == "s" else t * math.exp(mu * math.radians(x))
    return t


def wound(d: float, km: float, wide: float, barrel: float) -> tuple[int, float]:
    """(layers, outer diameter m) of a cable wound turn beside turn on a barrel."""
    per, left, k = math.floor(wide / d), km * 1000, 0
    while left > 0:
        k += 1
        left -= per * math.pi * (barrel + (2 * k - 1) * d)
    return k, barrel + 2 * k * d


DRUMS = [("630 mm2", 5, 1.4, 14.9), ("400 mm2", 4, 1.4, None), ("240 mm2", 5, 1.5, None)]


def export() -> None:
    n = sum(q[1] for q in DRUMS)
    say(f"E drums, ch 24: {n} ({', '.join(f'{a} x {b} km {c}' for c, a, b, _ in DRUMS)}); storage "
        f"{lg.laydown_area([3. * 2.6] * n):.0f} m2")
    c = 7.06 * 3 * 1.03
    say(f"E line: conductor {c:.1f} km -> {math.ceil(c / 2.5)} reels, earth wire {math.ceil(7.06 * 1.03 / 2.5)}, of {2.5 * 1.1:.2f} t; "
        f"5 stringing sections, 10 puller and tensioner sites")
    for d, name in ((.0920, "240"), (.106, "400"), (.121, "630")):
        say(f"E drum {name}: 15 x D = {15 * d:.2f} m -> barrel {2 * (15 * d - d / 2):.2f} m")
    for d, km, name in ((.121, 1.4, "630"), (.106, 1.4, "400"), (.0920, 1.5, "240")):
        q = [wound(d, km, w, 29 * d) for w in (2.4, 3.0)]
        say(f"E drum {name}, {km} km, 2.4 and 3.0 m wide: layers {q[0][0]} and {q[1][0]}, wound diameter {q[0][1]:.1f} and "
            f"{q[1][1]:.1f} m")
    for nm, parts in (("300 m straight", [("s", 300)]), ("two bends", [("s", 100), ("b", 90)] * 2 + [("s", 100)]),
                      ("four bends", [("s", 60), ("b", 90)] * 4 + [("s", 60)])):
        say(f"E pull {nm}: {tension_end(parts):.1f} kN of 36")
    v = datapack.load_hourly()["ws_60m_ms"].to_numpy() * (20 / 60) ** .17
    ok = sum(max_run(v[24 * k + 6:24 * k + 18] < 10) >= 8 for k in range(365))
    say(f"E stringing: days with 8 h below 10 m/s at 20 m in 06-18: {ok}; mean wind there {v.mean():.1f}")
    for mu, nm in ((.05, "PTFE"), (.10, "greased steel"), (.25, "dry steel")):
        say(f"E skid {nm}: {mu * 72 * G:.0f} kN")
    say(f"E transformer slope: 1 % of tilt gives {.01 * 72 * G:.0f} kN; slides by itself on PTFE from 5 % = "
        f"{math.degrees(math.atan(.05)):.1f} deg")
    say(f"E transformer turned at R 10 m: l 6 {widening(10, 6):.1f}, l 12 {widening(10, 12)}")
    say(f"E battery, alternative plan: 8 x {CONTAINER_T:.0f} = {8 * CONTAINER_T:.0f} t, axle on 6 trailer axles, 12 t trailer "
        f"{axle(38., 12., 6):.0f} kN; six trucks and two more")


def max_run(ok) -> int:
    best = run = 0
    for x in ok:
        run = run + 1 if x else 0
        best = max(best, run)
    return best


def main() -> None:
    LOG.clear()
    road()
    lifts()
    tower_nights()
    weather()
    store()
    port()
    programme()
    season()
    export()
    emit("lessons", LOG)


if __name__ == "__main__":
    main()
