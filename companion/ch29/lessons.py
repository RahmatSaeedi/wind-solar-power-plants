"""Chapter 29 (rewrite of 2026-12): the numbers of the lessons, worked
examples and project sheet CV-001 that are new or corrected.

    python -m companion.ch29.lessons

Writes expected/lessons.txt and diagrams/data/ch29-r-*.csv. The first-draft
programs and outputs stay as they were (other chapters include them).
Corrected here: the road of layout W2b instead of the public village track;
boreholes BH-09 and BH-10 away from the 20 kV line; two PV fences; soft clay
from the surface at T07; water of chapter 18; 70 u/MWh.
Teaching values A-349 to A-355; screening only, never a design.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from companion.ch14 import sources as s14
from companion.ch29 import sources as src
from companion.ch29.common import DATA, EXPECTED
from companion.ch29.examples_a import idw
from plantp import civil as cv
from plantp import datapack
from plantp import materials as mt
from plantp import siting as st
from plantp import stats as sx

OUT: list[str] = []
G = s14.GRID
GW = 9.81
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
SUMMER = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0], bool)
WASH4 = np.array([0, 0, 0, 0, 2, 3, 2, 2, 3, 2, 0, 0])       # chapter 18
WASH8 = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0])
WASH_M3, RO = 109.2, 0.70                                    # chapter 18
PEOPLE = 25 * 0.120 * DAYS                                   # m3 a month
BATTERY = 15.0                                               # m3 a month
ROAD = [(6500.0, 600.0), (4890.0, 1690.0), (4800.0, 2700.0)]  # ch 14, round farm 1


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.5g}" if isinstance(v, (float, np.floating))
                              else str(v) for v in row) + "\n")


def spots(vals) -> str:
    return " ".join(f"{v:.0f}" for v in vals)


# ------------------------------------------------------------- A ground
def ground() -> None:
    parts = (1.0, 2.0, 1.0, 0.5)
    s = math.sqrt(sum(v * v for v in parts))
    say("survey", sigma=s, two=2 * s, without_rover=math.sqrt(s * s - 4))
    say("level", limit=12 * math.sqrt(6.20), share=14 * 1.30 / 6.20)
    gsd = 2.41e-6 * 100 / 8.8e-3
    say("drone", gsd_cm=100 * gsd, width=5472 * gsd, line_gap=5472 * gsd * .35)
    pads = []
    z = s14.terrain()
    slope = st.slope_percent(z, G.cell)
    for x, y in src.TURBINES:
        sl = float(slope[int(round(y / G.cell)), int(round(x / G.cell))])
        pads.append(30 * sl / 100 * 45 ** 2 / 8)
    say("pads 45 x 30 long side downhill", low=min(pads), high=max(pads), all12=sum(pads))
    for b in src.BOREHOLES[-2:]:
        say(f"borehole {b.name}", x=b.xy[0], y=b.xy[1], to_line=abs(b.xy[0] - 7600))
    for name, xc, v1, v2 in src.SEISMIC:
        say(f"refraction {name[:4]}", root=math.sqrt((v2 - v1) / (v2 + v1)),
            depth=cv.refraction_depth(xc, v1, v2))
    # what the neighbours would say about T07
    bh = [b for b in src.BOREHOLES if "(T" in b.name and "T07" not in b.name]
    top = [next(ly.top for ly in b.layers if "dense" in ly.soil) for b in bh]
    t07 = src.TURBINES[6]
    d = [math.dist(t07, b.xy) for b in bh]
    w = [1 / v ** 2 for v in d]
    for b, v, t, k in zip(bh, d, top, w):
        say(f"weight {b.name}", d=v, top=t, percent=100 * k / sum(w), times=t * k / sum(w))
    n = src.WADI
    say("wadi line at x of T07", y=float(np.interp(4800, [n[0][0], n[1][0]], [n[0][1], n[1][1]])))
    say("T07 from its neighbours", estimate=idw(t07, [b.xy for b in bh], top),
        nearest=min(d), tops=" ".join(str(v) for v in top))
    say("two-point weights at T02", w1=1 / 600 ** 2 / (2 / 600 ** 2))
    for dia in (5, 10, 20, 40):
        r = dia / 2
        say(f"lens {dia} m", r24=(r / (12 + r)) ** 2)
    rng = np.random.default_rng(7)
    pats = {"one": [(0, 0)],
            "four": [(0, 0)] + [(8 * math.cos(a), 8 * math.sin(a)) for a in (.5, 2.594, 4.689)],
            "seven": [(0, 0)] + [(9 * math.cos(a), 9 * math.sin(a)) for a in np.arange(6) * math.pi / 3]}
    rows = []
    for dia in (5, 10, 15, 20, 30, 40):
        r = dia / 2
        rad, ang = (12 + r) * np.sqrt(rng.random(200_000)), 2 * math.pi * rng.random(200_000)
        cx, cy = rad * np.cos(ang), rad * np.sin(ang)
        p = [np.any([np.hypot(cx - a, cy - b) <= r for a, b in v], axis=0).mean() for v in pats.values()]
        rows.append((dia, *[100 * q for q in p]))
        say(f"lens found {dia} m", one=100 * p[0], four=100 * p[1], seven=100 * p[2])
    table("ch29-r-lens.csv", "d,one,four,seven", rows)


def strength() -> None:
    for name, n in (("dense", 33), ("T07", 18)):
        n60, hi = n * 45 / 60, n * 80 / 60
        phi = 27.1 + .3 * n60 - .00054 * n60 ** 2
        _, nq, ng = cv.bearing_factors(phi)
        q = cv.bearing_square(0, phi, 19, 24, 3.5)
        say(f"spt {name}", n60=n60, n60_high=hi, phi=phi, nq=nq, ng=ng, q_ult=q, fs=q / 177)
    area = math.pi * 144
    mean = 48_200 / area
    say("pressure 24 m", area=area, mean=mean, dug=3.5 * 19, net=mean - 66.5)
    for e in (60, 25):
        say(f"settlement E {e}", mm=1000 * cv.elastic_settlement(mean, 24, e * 1000),
            net_mm=1000 * cv.elastic_settlement(mean - 66.5, 24, e * 1000))
    for w in (3.5, 3.0, 2.0, 0.5, 0.0):
        u = GW * area * max(3.5 - w, 0)
        say(f"water at {w} m", uplift=u, left=48_200 - u, e=95_500 / (48_200 - u))
    # the 50-year storm of chapter 30: tower-foot moment and shear
    storm = 136.7 + 1.19 * 3.5
    for w in (3.5, 3.0, .5):
        say(f"storm, water at {w} m", moment=storm,
            e=storm * 1000 / (48_200 - GW * area * (3.5 - w)))
    n60 = 18 * .75
    _, nq, ng = cv.bearing_factors(27.1 + .3 * n60 - .00054 * n60 ** 2)
    for w in (25.0, 0.5):
        go = 19.0 if w >= 3.5 else (19 * w + 9.2 * (3.5 - w)) / 3.5
        gb = 19.0 if w > 24 else 9.2
        say(f"bearing water {w}", q=go * 3.5 * nq + .4 * gb * 24 * ng)
    v = np.array([31, 34, 29, 33, 36, 30, 32, 35.0])
    t = stats.t.ppf(.95, 7)
    s = v.std(ddof=1)
    say("characteristic", mean=v.mean(), s=s, t=t, big=v.mean() - t * s / math.sqrt(8),
        spot=v.mean() - t * s * math.sqrt(9 / 8))
    for h in (1.0, 1.5, 2.0, 3.0):
        f = math.tan(math.radians(36)) * h
        say(f"cut 1:{h}", dry=f, seep=f * (20 - GW) / 20)
    for h in (1.0, 1.5, 2.0):
        f = math.tan(math.radians(31.05)) * h
        say(f"T07 sand cut 1:{h}", dry=f, seep=f * (20 - GW) / 20)
    say("wet stable", h=1.3 * 20 / (20 - GW) / math.tan(math.radians(36)))


# ------------------------------------------------------------- B roads
def crane() -> None:
    p, b, w = 2400.0, 2.5, 6.0
    cu = 20.0
    allow = 5.14 * cu / 2
    for z in (0, .5, 1.0, 2.5):
        say(f"crane at {z} m", kpa=cv.spread_pressure(p, b, w, z))
    s = b + w
    z = (-s + math.sqrt(s * s - 4 * (b * w - p / allow))) / 2
    say("crane on clay", cu=cu, limit=allow, depth=z, area=p / allow)
    say("foot on sand", bearing_sand=(1 + .0) * .4 * 19 * 2.5 * 26.2 + 2.5 * 19 * 20.75)
    say("container", mean=38 * GW / (6.1 * 2.4), four_feet=38 * GW / 4, eight_t=8 * 38)
    for cbr in (3, 8, 15):
        h = math.sqrt(60 / (30 * cbr)) - .3
        say(f"stone CBR {cbr}", limit=30 * cbr, thick=h)


def road() -> None:
    z = s14.terrain()
    pts, step = [], 25.0
    for a, b in zip(ROAD[:-1], ROAD[1:]):
        n = int(round(math.dist(a, b) / step))
        pts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    pts.append(ROAD[-1])
    xy = np.array(pts)
    ds = np.hypot(*np.diff(xy, axis=0).T)
    s = np.r_[0, np.cumsum(ds)]
    ground_z = G.interp(z, xy[:, 0], xy[:, 1])
    gr = 100 * np.abs(np.diff(ground_z)) / ds
    pad = 9
    ext = np.r_[np.full(pad, ground_z[0]), ground_z, np.full(pad, ground_z[-1])]
    smooth = np.convolve(ext, np.ones(2 * pad + 1) / (2 * pad + 1), "valid")
    k = int(np.argmax(smooth - ground_z))
    wadi = 1200 + .05 * (xy[k, 0] - 4000)
    say("road ground", km=s[-1] / 1000, steepest=gr.max(), low=ground_z.min(), at=s[ground_z.argmin()])
    say("smoothed line", window=(2 * pad + 1) * step, fill=smooth[k] - ground_z[k], at=s[k],
        x=xy[k, 0], y=xy[k, 1], wadi_y=wadi)
    form = np.minimum(smooth, ground_z + 0.3)
    form[0], form[-1] = ground_z[0], ground_z[-1]
    say("lowered line", steepest=(100 * np.abs(np.diff(form)) / ds).max())
    wide = 6.0
    seg = np.r_[ds, 0] / 2 + np.r_[0, ds] / 2
    for name, line in (("smoothed", smooth), ("lowered", form)):
        cut = np.clip(ground_z - line, 0, None) * wide * seg
        fill = np.clip(line - ground_z, 0, None) * wide * seg
        mass = np.cumsum(.9 * cut - fill)
        say(f"earth {name}", cut=cut.sum(), fill=fill.sum(), end=mass[-1], largest=np.abs(mass).max(),
            low=mass.min(), high=mass.max())
        if name == "lowered":
            table("ch29-r-road.csv", "s,ground,smooth,line,mass",
                  zip(s / 1000, ground_z, smooth, form, mass))
    for r in (60, 80, 120, 200):
        say(f"bend {r} m", l20=r - math.sqrt(r * r - 400), l40=r - math.sqrt(r * r - 1600),
            short20=200 / r, short40=800 / r)
    say("blade 74 m at 60 m, half effective", w=60 - math.sqrt(3600 - 37 ** 2))
    for at in (900, 1050, 1200, 1350, 1500, 2700, 2775, 2850):
        i = int(np.argmin(np.abs(s - at)))
        say(f"profile {at}", ground=ground_z[i], smooth=smooth[i], line=form[i], x=xy[i, 0], y=xy[i, 1])


def traffic() -> None:
    def esal(*a):
        return sum((x / 80) ** 4 for x in a)
    trucks = {"concrete": (8340 / 8, esal(60, 100, 100) + esal(50, 40, 40)),
              "stone": (60_000 * 2 / 25, esal(60, 75, 75, 75) + esal(50, 30, 30, 30)),
              "water": (75_600 / 20, esal(60, 95, 95) + esal(50, 35, 35))}
    for k, (n, e) in trucks.items():
        say(f"traffic {k}", trips=n, esal=e, total=n * e)
    say("one axle", a100=esal(100), a119=esal(119), a20=esal(20), a40=esal(40))
    say("half the water", saved=.5 * 75_600 / 20 * trucks["water"][1],
        share=.5 * 75_600 / 20 * trucks["water"][1] / 40_715)


PLANT_COST = 114_000.0      # thousand u, wind and PV installed (A-287)


def cost() -> None:
    old, sub = 4500.0, 480.0
    two = 2 * 2 * (670 + 850)
    more = two - old
    say("fence", old=old + sub, new=two + sub, more=more, cost=more * 40 / 1000)
    say("perimeter road", stone_u_m=6 * .3 * 25, cost=more * 6 * .3 * 25 / 1000,
        dust=more * 6 * 1.5 * 300 / 1000)
    say("both", ku=(more * 40 + more * 45) / 1000, of=(more * 85) / 1000 / 5107)
    vol = 893.0
    c = 12 * (vol - 620)
    say("concrete 24 m", extra=c, total=12 * vol + 900, cost=c * (180 + 90 * 1.2) / 1000,
        share=c * .288 / 5107, water=c * .28)
    first = {"stone": 28_000 * 6 * .3 * 25, "pads": 12 * 40 * 40 * .5 * 25, "earth": 60_000 * 6,
             "ditch": 56_000 * 8, "culvert": 420 * 300, "concrete": 8340 * 180,
             "steel": 8340 * .09 * 1200, "fence": (old + sub) * 40, "platform": 6000 * 12}
    new = dict(first, stone=(28_000 + more) * 6 * .3 * 25, pads=12 * 45 * 30 * .5 * 25,
               concrete=(12 * vol + 900) * 180, steel=(12 * vol + 900) * .09 * 1200, fence=(two + sub) * 40)
    for k in first:
        say(f"takeoff {k}", first=first[k] / 1000, corrected=new[k] / 1000)
    a, b = sum(first.values()) / 1000, sum(new.values()) / 1000
    say("takeoff total", first=a, corrected=b, more=b - a, share_of_plant=100 * (b - a) / PLANT_COST,
        first_share=100 * a / PLANT_COST, steel_t=(12 * vol + 900) * .09)
    r1, r2 = 24 / 2 + 1.5, 20 / 2 + 1.5
    say("pit", first=12 * math.pi * r2 ** 2 * 3.7, corrected=12 * math.pi * r1 ** 2 * 3.7)
    say("culvert by crossings", main=10 * 12, line=6 * 12, rest=420 - 120 - 72)
    say("road lengths", heavy=10.2, line=6.2, rest=28 - 10.2 - 6.2)


# ------------------------------------------------------------- C water that comes
def flood() -> None:
    e = src.extremes()
    mu, beta = sx.gumbel_fit_moments(e["rain_1h"])
    tc = cv.kirpich_tc(2500, .01)
    pipe = cv.pipe_full_q(.024, .9, .01)
    say("gumbel rain", mu=mu, beta=beta, tc=tc, scale=(60 / tc) ** .6, pipe=pipe)
    qs = {}
    for t in (10, 25, 50, 100):
        r = cv.gumbel_return(mu, beta, t)
        i = r * (60 / tc) ** .6
        qs[t] = cv.rational_peak(.35, i, 3.2)
        say(f"storm {t}", rain=r, i=i, q=qs[t], pipes=qs[t] / pipe, life=100 * (1 - (1 - 1 / t) ** 25))
    a = math.pi * .81 / 4

    def hw(q, n):
        return .45 + (q / n / (.6 * a)) ** 2 / (2 * GW)
    for n in (10, 7, 5):
        say(f"headwater {n} open", hw=hw(qs[50], n), hw100=hw(qs[100], n))
    say("fewest open", q_pipe=.6 * a * math.sqrt(2 * GW * (1.5 - .45)),
        n=qs[50] / (.6 * a * math.sqrt(2 * GW * (1.5 - .45))))
    for q in (50, 150, 300):
        lo, hi = .01, 10
        for _ in range(60):
            y = (lo + hi) / 2
            f = cv.manning_q(.035, 40 * y, 40 + 2 * y, .006)
            lo, hi = (y, hi) if f < q else (lo, y)
        say(f"wadi {q}", depth=y, level=1201.65 + y, v=q / 40 / y, pipes=q / pipe)
    b, y = .5, .4
    area, per = (b + 2 * y) * y, b + 2 * y * math.sqrt(5)
    for sl in (.5, 2, 6):
        say(f"ditch {sl} %", v=cv.manning_q(.030, area, per, sl / 100) / area, dam=.3 / sl * 100)
    z = s14.terrain()
    say("levels", sub=float(G.interp(z, np.array([6500.]), np.array([3500.]))[0]),
        bed_up=src.channel_invert(7000.), bed_down=src.channel_invert(6000.))
    path = [(6500.0 + k * 100, src.channel_invert(6500.0 + k * 100)) for k in range(0, 21, 5)]
    say("bed upstream", spots=" ".join(f"{x:.0f}:{v:.1f}" for x, v in path))
    # does the wadi leave its channel on the ground of chapter 14?
    lowest = 99.0
    for x in np.arange(5500.0, 12_901, 100):
        yw = float(np.interp(x, [src.WADI[0][0], src.WADI[1][0]], [src.WADI[0][1], src.WADI[1][1]]))
        ys = np.arange(yw - 400, yw + 401, 25.0)
        h = G.interp(z, np.full_like(ys, x), ys)
        k = int(h.argmin())
        north, south = h[k:].max(), h[:k + 1].max()
        lowest = min(lowest, north - h[k])
        if x in (6500, 6600, 7000, 8000):
            say(f"bank at {x:.0f}", bed=h[k], y=ys[k], north=north - h[k], south=south - h[k])
    say("lowest north bank 5.5 to 12.9 km", m=lowest, deepest=2.17)
    true50 = 16 - 6 * math.log(-math.log(.98))
    i50 = true50 * (60 / tc) ** .6
    q50 = cv.rational_peak(.35, i50, 3.2)
    say("true 50-year rain of the synthetic law", rain=true50, i=i50, q=q50, pipes=q50 / pipe)
    say("compaction water", m3=60_000 * .95 * 1.987 * (.102 - .05))


# ------------------------------------------------------------- D water we use
def tank(supply, washes, battery=False, cap=1600.0, keep=0.0, years=10):
    """Treated-water tank, full at the start. People and battery take well
    water first; the rest is treated. A wash is skipped when it would take
    the tank below `keep`. Lists: one value a year; trace: every month."""
    stock, short = cap, 0.0
    done, low, trace = [], [], []
    for year in range(years):
        done.append(0)
        low.append(cap)
        for m in range(12):
            other = PEOPLE[m] + (BATTERY if battery else 0.0)
            left = supply[m] - other
            if left < 0:
                stock += left
                left = 0.0
            stock = min(stock + RO * left, cap)
            for _ in range(washes[m]):
                if stock - WASH_M3 >= keep:
                    stock -= WASH_M3
                    done[-1] += 1
                else:
                    short += WASH_M3
            low[-1] = min(low[-1], stock)
            trace.append(stock)
    return dict(done=done, low=low, short=short, trace=trace)


def use() -> None:
    concrete, dust, people = 8340 * .28, 28_000 * 6 * 1.5 * 300 / 1000, 4534 * 30 * 70 / 1000
    total = concrete + dust + people
    wells = .65 / 1000 * 86400 * 540
    say("construction", concrete=concrete, dust=dust, people=people, total=total, wells=wells,
        short=total - wells, share=dust / total, loads=(total - wells) / 20, cover=wells / total,
        permit=1500 * 18)
    comp = 60_000 * .95 * 1.987 * (.102 - .05)
    say("with compaction", total=total + comp, added=comp)
    say("half watering 30 km/h", total=total - dust / 2, short=total - dust / 2 - wells,
        with_comp=total - dust / 2 + comp, short_comp=total - dust / 2 + comp - wells)
    say("dust per km and day", ch14=10_800 / 270 / 10.2, ch22=2.0, ch29=6 * 1.5)
    say("factor to chapter 22", length=28 / 25, rate=4.5, dust=dust / 15_000)
    # the two wells over 18 months, for every starting month
    per = []
    for start in range(12):
        ms = [(start + k) % 12 for k in range(18)]
        per.append(sum(sum(w["safe_l_s"] * 86.4 * 30 * (w["summer_factor"] if SUMMER[m] else 1)
                           for w in src.WELLS.values()) for m in ms))
    say("wells with summer yield", least=min(per), most=max(per), short_low=total - max(per),
        short_high=total - min(per), with_comp_low=total + comp - max(per),
        with_comp_high=total + comp - min(per), reduced_low=total - dust / 2 + comp - max(per),
        reduced_high=total - dust / 2 + comp - min(per))
    say("days of the well", p_south=21_600 / 40, years4=total / 3279, years8=total / 2031,
        years4_comp=(total + comp) / 3279, share4=100 * 3279 / total)
    for name, w in src.WELLS.items():
        q = w["safe_l_s"] / 1000
        say(f"well {name}", month=q * 86400 * 30, summer=q * 86400 * 30 * w["summer_factor"],
            s_well=cv.cooper_jacob(q, w["t_m2_s"], w["s"], .3, 30 * 86400),
            s_300=cv.cooper_jacob(q, w["t_m2_s"], w["s"], 300, 30 * 86400),
            s_300_18=cv.cooper_jacob(q, w["t_m2_s"], w["s"], 300, 540 * 86400))
    say("well u", u=2.25 * 1.5e-4 * 30 * 86400 / (.09 * 2e-4), log=math.log(2.25 * 1.5e-4 * 30 * 86400 / (.09 * 2e-4)),
        front=4e-4 / (4 * math.pi * 1.5e-4))
    raw = {}
    for name, w in (("4 %", WASH4), ("8 %", WASH8)):
        for bat in (True, False):
            r = w * WASH_M3 / RO + PEOPLE + BATTERY * bat
            raw[name, bat] = r
            say(f"raw {name} battery {bat}", year=r.sum(), peak=r.max(), month=int(r.argmax()) + 1,
                used=(w * WASH_M3 + PEOPLE + BATTERY * bat).sum(), brine=w.sum() * WASH_M3 * (1 / RO - 1))
    w1 = src.WELLS["W-1"]
    full = w1["safe_l_s"] / 1000 * 86400 * DAYS
    normal = np.where(SUMMER, full * w1["summer_factor"], full)
    dry = np.where(SUMMER, normal * .6, normal * .9)
    severe = np.where(SUMMER, full * .3, full * .8)
    for name, sup in {"normal": normal, "dry": dry, "severe": severe}.items():
        say(f"supply {name}", year=sup.sum(), july=sup[6], months=spots(sup))
        for wn, w in (("4 %", WASH4), ("8 %", WASH8)):
            r = tank(sup, w)
            say(f"tank {name} {wn}", done=spots(r["done"]), low=min(r["low"]), stock=spots(r["trace"][-12:]))
    traces = {}
    for limit in (150, 200, 300):
        for wn, w in (("4 %", WASH4), ("8 %", WASH8)):
            for bat in (False, True):
                r = tank(np.minimum(severe, limit), w, battery=bat)
                key = f"permit {limit} {wn} battery {bat}"
                traces[key] = r["trace"]
                say(key, supply=12 * limit, need=raw[wn, bat].sum(), balance=12 * limit - raw[wn, bat].sum(),
                    left_for_washes=(12 * limit - PEOPLE.sum() - BATTERY * 12 * bat) / (WASH_M3 / RO))
                say(key + " by year", done=spots(r["done"]), low=spots(r["low"]))
    table("ch29-r-water.csv", "m,need,normal,dry,stockn,stockd,stocks",
          zip(range(1, 13), raw["4 %", False], normal, dry, tank(normal, WASH4)["trace"][-12:],
              tank(dry, WASH4)["trace"][-12:], traces["permit 300 4 % battery False"][-12:]))
    table("ch29-r-tank10.csv", "y,p1508,p1504,p2008,p3004",
          zip([k / 12 for k in range(1, 121)], *[traces[f"permit {k} % battery False"]
                                                 for k in ("150 8", "150 4", "200 8", "300 4")]))
    # a reserve rule in two severe years with a 200 m3 permit
    for keep in (0, 400):
        r = tank(np.minimum(severe, 200), WASH4, keep=keep, years=2)
        say(f"two dry years, 200 a month, keep {keep}", done=spots(r["done"]), low=spots(r["low"]))
    # soiling loss of a skipped wash: chapter 10's yearly table
    say("soiling cost of fewer washes", ku_per_year_14=80.7, ku_none=478.2,
        mwh_4=80_705 / 50, mwh_8=142_614 / 50, mwh_none=478_247 / 50)
    air = datapack.load_hourly()["t_air_c"]
    say("frost hours", below0=int((air < 0).sum()), below5=int((air < -5).sum()))
    say("evaporation", depth=2.8 * .7, open_tank=2.8 * .7 * 2500 / 1.5, net=2.8 * .7 - .11,
        pond4=655.2 / 1.85, pond8=280.8 / 1.85, roof=1000 * .11 * .85)
    for r in (.5, .6, .7, .8):
        say(f"RO {100 * r:.0f} %", raw=1528.8 / r, brine=1528.8 / r - 1528.8, mg=2500 / (1 - r))
    lost = {"none": (478_247, 0), "truck 4 %": (80_705, 229_320), "truck 8 %": (142_614, 98_280),
            "manual 10 d": (61_239, 471_744), "robot 12 d": (66_503, 281_900 - 66_503)}
    for k, (v, c) in lost.items():
        say(f"cleaning {k}", mwh=v / 50, at50=(v + c) / 1000, at70=(v * 1.4 + c) / 1000)
    say("manual hours", persons=36 * 109_200 / 1500 * 8)


# ------------------------------------------------------------- E quality
def quality() -> None:
    a, b, c = np.polyfit([6, 8, 10, 12, 14], [1.86, 1.95, 1.99, 1.96, 1.88], 2)
    w = -b / 2 / a
    top = c - b * b / 4 / a
    d = math.sqrt(.05 * top / -a)
    say("proctor", a=a, b=b, c=c, w=w, top=top, low=w - d, high=w + d)
    for name, v in {"km 0-1": [96.9, 95.5, 96.5, 98.1, 97.4, 97.6], "km 1-2": [99, 94, 97.5, 92.5, 98.5, 96],
                    "T05": [94.2, 95.3, 94, 94.4, 93.8, 93.2]}.items():
        v = np.array(v)
        say(f"lot {name}", mean=v.mean(), s=v.std(ddof=1), judged=v.mean() - .5 * v.std(ddof=1))
    say("hot", first=(.22 * (40 * 1900 + 45 * 380) + 32 * 165 + 40 * 40) / (.22 * 2280 + 205),
        cold=(.22 * (40 * 1900 + 45 * 380) + 5 * 165 + 40 * 40) / (.22 * 2280 + 205),
        ice=(.22 * (40 * 1900 + 45 * 380) + 5 * 82.5 + 40 * 40 - 80 * 82.5) / (.22 * 2280 + 205),
        night=(.22 * (28 * 1900 + 35 * 380) + 5 * 165 + 28 * 40) / (.22 * 2280 + 205))
    r = mt.adiabatic_rise(380, 330)
    say("mass pour", rise=r, core=30 + .85 * r, slag=mt.adiabatic_rise(380, 265), ash=mt.adiabatic_rise(380, 270))
    for km in (3, 45):
        cyc = 10 + 2 * km / 40 * 60 + 20
        say(f"supply {km} km", cycle=cyc, trucks=60 * cyc / 60 / 8, age=10 + km / 40 * 60 + 15)
    say("pour hours", v620=620 / 60, v893=893 / 60)
    say("haul", quarry=4800 * 70, mixed=2880 * 4 + 1920 * 70, fuel_all=4800 * 70 * .4 / 1000,
        fuel_mixed=(2880 * 4 + 1920 * 70) * .4 / 1000)
    say("sample 13/1", p10=100 * (.9 ** 13 + 13 * .1 * .9 ** 12), p5=100 * (.95 ** 13 + 13 * .05 * .95 ** 12))
    a = math.pi * 11.5 ** 2
    say("spoil", dug=12 * a * 3.7, topsoil=285_200 * .15)
    say("sediment", water=.025 * 300_000 * .5, soil=16.6 * 30 * 3 / 12 / 1.5)


def main() -> None:
    for f in (ground, strength, crane, road, traffic, cost, flood, use, quality):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
