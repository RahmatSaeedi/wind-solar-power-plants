"""Chapter 33 (rewrite 2026-12): every number of the lessons.

Run from the project root:   python -m companion.ch33.lessons
Writes companion/ch33/expected/lessons.txt and diagrams/data/ch33r-*.csv.

Sound: the half sphere of chapter 14 (Lw - 20 log r - 8, 2 dB/km, straight
line to the hub), not the full sphere of the first draft. Energy: 25 years
with ageing (mean 288.89 GWh, chapters 15 and 21). Import: 169 MWh a year
(chapter 17, plan without battery). Water: chapter 29. People: chapters 14 and 22.
All factors, prices, limits and survey results are teaching values
(A-376 to A-384); no country rule is assumed.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.special import exp1
from scipy import stats

from companion.ch14 import examples_i as ztv14
from companion.ch14 import lessons as l14
from companion.ch14 import lessons2 as l14b
from companion.ch14 import sources as s14
from companion.ch33 import sources as src
from companion.ch33.common import EXPECTED, csv
from plantp import datapack
from plantp import envsocial as es
from plantp import siting as st14

OUT: list[str] = []
XY = l14.lay()["W2b"]
CAMP, FARM_A = l14.CAMP, l14.FARM_A
HOUSES = {"camp": CAMP, "house A": FARM_A, "house C": s14.DWELLINGS["farmhouse C"],
          "house D": s14.DWELLINGS["roadside house D"], "village": src.VILLAGE_CENTRE}
PRICE = 70.0                                   # u/MWh
E1, EMEAN, LIFE = 295.14, 288.89, 25           # GWh
E_S1 = 293.50
OPER4, OPER8 = 3279.0, 2031.0                   # m3 raw a year, no battery (chapter 29); battery +180


def put(line: str = "") -> None:
    OUT.append(line)
    print(line)


def add(*lv: float) -> float:
    return es.db_sum(lv)


def poisson_ci(k: int, conf: float = .90) -> tuple[float, float]:
    a = 1 - conf
    return (0.0 if k == 0 else stats.chi2.ppf(a / 2, 2 * k) / 2,
            stats.chi2.ppf(1 - a / 2, 2 * k + 2) / 2)


def quiet(*names: int, off: tuple[int, ...] = ()) -> np.ndarray:
    lw = np.full(12, 106.0)
    lw[[n - 1 for n in names]] -= 2
    lw[[n - 1 for n in off]] = -99.0
    return lw


Q4 = quiet(5, 6, 10, 11)


# ------------------------------------------------------------ A: what reaches whom
def sound() -> None:
    for nm, p in HOUSES.items():
        lv = l14.noise(XY, p)
        d = np.hypot(XY[:, 0] - p[0], XY[:, 1] - p[1]).min()
        put(f"A noise {nm}: nearest {d:.0f} m, turbines {lv:.1f}, with background 28 {add(lv, 28):.1f};"
            f" over 40: {lv > 40}; over background + 5 = 33: {lv > 33}; all quiet {l14.noise(XY, p, lw=104.0):.1f}")
    c = l14.noise(XY, CAMP)
    put(f"A old sphere: camp {c - 3:.1f}, house A {l14.noise(XY, FARM_A) - 3:.1f}")
    put(f"A camp 28 + 33 {add(28, 33):.1f}; + turbines {add(28, 33, c):.1f}; + second farm 38 {add(28, 33, c, 38):.1f};"
        f" two farms {add(c, 38):.1f}; second farm alone 38")
    put(f"A 39.99 and 38: {add(39.99, 38):.1f}")
    lw = quiet(5, 6, 10, 11)
    put(f"A quiet four {l14.noise(XY, CAMP, lw=lw):.2f} / {l14.noise(XY, FARM_A, lw=lw):.2f}")
    lw6 = quiet(5, 10, 11, off=(6,))
    put(f"A T06 stopped, T05 T10 T11 quiet: camp {l14.noise(XY, CAMP, lw=lw6):.2f}, house A {l14.noise(XY, FARM_A, lw=lw6):.2f}")
    lw7 = quiet(off=(6,))
    put(f"A only T06 stopped: camp {l14.noise(XY, CAMP, lw=lw7):.2f}, A {l14.noise(XY, FARM_A, lw=lw7):.2f}")
    lw8 = quiet(7, off=(6,))
    put(f"A T06 stopped, T07 quiet: camp {l14.noise(XY, CAMP, lw=lw8):.2f}, A {l14.noise(XY, FARM_A, lw=lw8):.2f}")
    veq, _, _ = l14b._hours()
    pw, h = l14b.eb.l11.pack_power(veq), np.arange(len(veq))
    night = (h % 24 >= 22) | (h % 24 < 6)
    season = (h // 24 + 1 >= 91) & (h // 24 + 1 <= 304)
    share = float(pw[night & season].sum() / pw.sum())
    put(f"A T06 night share of the year's energy Apr-Oct {100 * share:.1f} %: {196.88 / 12 * share:.2f} GWh"
        f" = {PRICE * 196.88 / 12 * share:.0f} k u")
    moved = XY.copy()
    v = np.array(CAMP) - moved[5]
    moved[5] += v / np.hypot(*v) * 150
    put(f"C change: T06 150 m nearer, {math.dist(moved[5], CAMP):.0f} m: camp {l14.noise(moved, CAMP):.2f} from {c:.2f};"
        f" A {l14.noise(moved, FARM_A):.2f}; quiet four {l14.noise(moved, CAMP, lw=Q4):.2f}")


def rates(xy, av: float = .98) -> np.ndarray:
    b = src.BIRDS
    d = np.hypot(xy[:, 0] - s14.NEST[0], xy[:, 1] - s14.NEST[1])
    return b["passages_at_nest"] * np.exp(-d / b["decay_m"]) * b["p_collision"] * (1 - av)


def birds() -> None:
    d = np.hypot(XY[:, 0] - s14.NEST[0], XY[:, 1] - s14.NEST[1])
    r = rates(XY)
    for k in np.argsort(d)[:4]:
        put(f"A birds T{k + 1:02d}: {d[k]:.0f} m, exp {math.exp(-d[k] / 900):.3f}, passages {6000 * math.exp(-d[k] / 900):.0f}, {r[k]:.2f} a year")
    put(f"A birds all {r.sum():.2f}; nearest four {100 * np.sort(r)[-4:].sum() / r.sum():.0f} %; T06 {100 * r[5] / r.sum():.0f} %;"
        f" passages {r.sum() / .08 / .02:.0f}")
    for av in (.95, .98, .99, .995):
        put(f"A birds avoidance {av}: W2b {rates(XY, av).sum():.1f}, W1 {rates(l14.lay()['W1'], av).sum():.0f}")
    for dec in (600.0, 1200.0):
        put(f"A birds decay {dec:.0f} m: {(6000 * np.exp(-d / dec) * .08 * .02).sum():.1f}")
    lo, hi = stats.poisson.ppf([.05, .95], r.sum())
    put(f"A birds chance around 4.8: {lo:.0f} to {hi:.0f} in 90 % of years; none {100 * math.exp(-r.sum()):.1f} %")
    q = [0.99, 0.95]
    a = stats.poisson.ppf(.05, rates(XY, q[0]).sum()), stats.poisson.ppf(.95, rates(XY, q[1]).sum())
    put(f"A birds both: {a[0]:.0f} to {a[1]:.0f}")
    moved = XY.copy()
    v = np.array(CAMP) - moved[5]
    moved[5] += v / np.hypot(*v) * 150
    put(f"C change birds {rates(moved).sum():.2f}, {100 * (rates(moved).sum() / r.sum() - 1):.0f} %")
    # transit
    om = 11.5 * 2 * math.pi / 60
    tot = area = 0.0
    for rr in np.arange(.5, 75, 1.0):
        ch, an = 4.0 + (1 - 4.0) * (rr - 15) / 60 if rr > 15 else 4.0, 15 + (2 - 15) * (rr - 15) / 60 if rr > 15 else 15.0
        p = es.transit_probability(rr, ch, an, 3, om, 12.0, .6, 1.8)
        tot, area = tot + p * rr, area + rr
    put(f"A transit mean over the disc {tot / area:.3f}; omega {om:.3f} rad/s")
    for rr, ch, an in ((15, 4., 15.), (45, 2.5, 8.5), (75, 1., 2.)):
        g, a_ = math.radians(an), 12 / (rr * om)
        dep = ch * math.sin(g) + a_ * ch * math.cos(g)
        put(f"A transit r {rr}: blade {rr * om:.1f} m/s, depth {dep:.2f}, bird {max(.6, 1.8 * a_):.2f},"
            f" p {es.transit_probability(rr, ch, an, 3, om, 12.0, .6, 1.8):.3f}; spacing {12 * 2 * math.pi / (3 * om):.1f} m")


def bats() -> None:
    d = datapack.load_hourly()
    pc = datapack.load_power_curve()
    v = d["ws_100m_ms"].to_numpy()
    p = np.interp(v, pc.iloc[:, 0].to_numpy(), pc.iloc[:, 1].to_numpy())
    h, m = d.index.hour.to_numpy(), d.index.month.to_numpy()
    night = (h >= 19) | (h < 6)
    s = night & np.isin(m, (7, 8, 9, 10))
    for vc in (5.0, 6.0, 7.0):
        c = s & (v < vc)
        put(f"A bats Jul-Oct under {vc} m/s: {c.sum()} of {s.sum()} h, {100 * p[c].sum() / p.sum():.2f} % of the energy")
    put(f"A bats chapter 15 rule: 750 h, 2,252 MWh, 1.17 %, {2252 * PRICE / 1000:.0f} k u")


def land() -> None:
    parts = {"PV": (113.9, 1.0), "roads and pads": (10.0, 2.0), "substation": (2.5, 1.0), "towers": (.6, 1.0)}
    tot = sum(a for a, _ in parts.values())
    put(f"A land permanent {tot:.1f} ha, temporary 8.1; offset {sum(a * r for a, r in parts.values()):.1f} ha")
    n, rows = {}, []
    z = s14.terrain()
    step = 250.0
    xs, ys = np.arange(125.0, 13000, step), np.arange(125.0, 7000, step)
    for yy in ys:
        for xx in xs:
            k = ztv14.visible_count(XY, (xx, yy), z)
            n[k] = n.get(k, 0) + 1
            rows.append((f"{xx / 1e3:.3f}", f"{yy / 1e3:.3f}", k))
    csv("ch33r-ztv.csv", "x,y,n", rows)
    t = sum(n.values())
    put(f"A seen: all twelve {100 * n[12] / t:.0f} %, none {100 * n.get(0, 0) / t:.1f} %, one to eleven"
        f" {100 * (t - n[12] - n.get(0, 0)) / t:.0f} % of {t} cells ({len(xs)} x {len(ys)})")
    for nm, p in HOUSES.items():
        dd = np.hypot(XY[:, 0] - p[0], XY[:, 1] - p[1]).min()
        put(f"A angle {nm} {dd:.0f} m: {math.degrees(math.atan(175 / dd)):.1f} deg; sees {ztv14.visible_count(XY, p, z)}")
    put("A lights: 4380 h, detection 2 % = 88 h")
    for nm, p in (("cemetery", s14.CEMETERY), ("ruin", s14.RUIN)):
        put(f"B {nm}: nearest turbine {np.hypot(XY[:, 0] - p[0], XY[:, 1] - p[1]).min():.0f} m, substation {math.dist(p, s14.SITE_SUB):.0f} m")
    put("B ruin: line 426 m, corridor edge 376 m (chapter 14); first draft 120 m")
    put(f"B chance finds 45 km x 0.04 = {45 * .04:.1f}; none {100 * math.exp(-1.8):.0f} %")


# ------------------------------------------------------------ B: people
def people() -> None:
    men, wom, her = (64, 52, 0, 11, 12), (6, 9, 38, 9, 2), (2, 1, 4, 20, 0)
    t = sum(men) + sum(wom)
    mixed = men[0] + men[1] + wom[0] + wom[1]
    put(f"B meetings: women {sum(wom)} of {t} = {100 * sum(wom) / t:.0f} %, two village meetings {wom[0] + wom[1]} of {mixed}"
        f" = {100 * (wom[0] + wom[1]) / mixed:.0f} %; herders {sum(her)} of {t} = {100 * sum(her) / t:.0f} %, at the camp {100 * 20 / 27:.0f} %")
    put(f"B grazing: {600 / 780:.2f} animals/ha, income 72 k u; 3.1 ha: {3.1 * 600 / 780 * .12:.2f} k u a year;"
        f" pv 25 y 6 % {3.1 * 600 / 780 * .12 * (1 - 1.06 ** -25) / .06:.1f}; factor {(1 - 1.06 ** -25) / .06:.2f}")
    ex = 3.1 * 600 / 780 * .12
    put(f"B exact {ex:.3f}")
    loss = 72 * .30 * 90 / 214
    put(f"B south pasture closed 90 of 214 days, 30 % of the fodder: {72 * .3:.1f} x {90 / 214:.3f} = {loss:.1f} k u, a family {loss / 5:.1f},"
        f" of its income {100 * loss / 72:.0f} %")
    put(f"B cash 20 k u a family of five: income 14.4 a family; income under baseline when sold 25 % of the animals: {72 * .75:.0f}")
    put(f"B influx: 270/600 = {100 * 270 / 600:.0f} %, 270/3500 = {100 * 270 / 3500:.0f} %; clinic 22 + {270 * .02:.1f} = {22 + 5.4:.1f}"
        f" of 30 = {100 * 27.4 / 30:.0f} %; medic treats 3 of 4: {22 + 5.4 / 4:.2f} = {100 * 23.35 / 30:.0f} %")
    base = 360 + 10 * 40
    one, two = base + 60 + 1160, base + 60 + 2320
    put(f"B road: base {base}, + 60, one way {one} {10 * math.log10(one / base):.1f} dB; both ways {two} {10 * math.log10(two / base):.1f} dB;"
        f" half the trucks {10 * math.log10((base + 60 + 1160) / base):.1f} dB; cars only {10 * math.log10((base + 60) / base):.1f}")
    put(f"B house D to the main road {750 - 600} m; house C {1500 - 600} m")
    put(f"B guards: 3 / 6.57 = {3 / 6.57:.2f} per 1000 guard-days; interval {poisson_ci(3)[0] / 6.57:.2f} to {poisson_ci(3)[1] / 6.57:.2f}; 16/18 {100 * 16 / 18:.0f} %")
    put(f"B claims 450 x 45 % {450 * .45:.0f}, 36 % {450 * .36:.0f}")
    for nm, tr, a, c, g in (("S1", .95, 1, 1, 1), ("S2", .40, 0, 1, 0), ("steel", .70, 1, 0, 1)):
        put(f"B supplier {nm}: {.4 * tr + .3 * a + .2 * c + .1 * g:.2f}")
    put(f"B budget {55 + 40 + 90 + 35 + 20 + 30} of revenue {E1 * PRICE:.0f} k u = {100 * 270 / (E1 * PRICE):.1f} %;"
        f" fund 0.5 % {.005 * E1 * PRICE:.0f}")


# ------------------------------------------------------------ C: evidence
def survey() -> None:
    v = np.arange(4, 13)
    lw = np.minimum(106.0, 106.0 - 3.0 * (9 - v))
    night = l14.noise(XY, CAMP, lw=Q4)
    pred = night + (lw - 106.0)
    bg = 26.0 + 1.2 * (v - 4)
    rng = np.random.default_rng(3341)
    tot = np.array([add(p + .6, b) for p, b in zip(pred, bg)]) + rng.normal(0, .3, 9)
    tot = np.round(tot, 1)
    rows = []
    for i, x in enumerate(v):
        a = es.energy_difference_db(tot[i], round(bg[i], 1)) if tot[i] - bg[i] > 3 else float("nan")
        rows.append((x, tot[i], f"{bg[i]:.1f}", "nan" if math.isnan(a) else f"{a:.1f}", f"{pred[i]:.1f}"))
        put(f"C survey {x} m/s: total {tot[i]:.1f}, background {bg[i]:.1f}, turbines {a:.1f}, model {pred[i]:.1f}")
    csv("ch33r-survey.csv", "v,total,bg,alone,pred", rows)
    put(f"C 43 - 40: {es.energy_difference_db(43, 40):.1f}; 41 - 40: {es.energy_difference_db(41, 40):.1f}; 41.5 - 40 {es.energy_difference_db(41.5, 40):.1f}")


def power() -> None:
    def pw(days, n0=3.0, fall=.30, spread=1.0):
        n1 = n0 * (1 - fall)
        se0 = math.sqrt(2 * n0 * spread / days)
        se1 = math.sqrt((n0 + n1) * spread / days)
        return float(stats.norm.sf((1.645 * se0 - (n0 - n1)) / se1))
    for sp in (1.0, 3.0):
        put(f"C power spread {sp:.0f}: " + ", ".join(f"{d} d {100 * pw(d, spread=sp):.0f} %" for d in (10, 20, 40, 60, 80, 120)))
        put(f"C days for 80 %, spread {sp:.0f}: 30 % {next(d for d in range(5, 900) if pw(d, spread=sp) >= .8)},"
            f" 15 % {next(d for d in range(5, 900) if pw(d, fall=.15, spread=sp) >= .8)}")
    csv("ch33r-power.csv", "d,p1,p3", [(d, f"{100 * pw(d):.1f}", f"{100 * pw(d, spread=3.):.1f}") for d in range(4, 121, 2)])
    put(f"C 20 days: 60 and 42 birds, difference 18, sd {math.sqrt(102):.1f}")


def carcass() -> None:
    for nm, n, se, t, iv in (("raptors", 2, .85, 25, 14), ("bats 14", 9, .4, 4, 14), ("bats 3", 9, .4, 4, 3)):
        s = es.persistence_share(t, iv)
        p = se * s * .7
        lo, hi = poisson_ci(n)
        put(f"C carcass {nm}: stays {s:.2f}, found {p:.3f}, estimate {n / p:.1f}, {lo / p:.1f} to {hi / p:.1f}")
    p = .85 * es.persistence_share(25, 14) * .7
    r = rates(XY).sum()
    put(f"C none found: up to {-math.log(.05) / p:.1f} a year at 95 %; chance of none if 4.8: {100 * math.exp(-r * p):.0f} %;"
        f" found expected {r * p:.1f}")


# ------------------------------------------------------------ D: water
def cj(q, t, s, r, sec):
    return q / (4 * math.pi * t) * math.log(2.25 * t * sec / (r * r * s))


def theis(q, t, s, r, sec):
    """Full solution of the same model; cj() is its late-time form (u small)."""
    return q / (4 * math.pi * t) * float(exp1(r * r * s / (4 * t * sec)))


def two_wells(d, f=theis, r=3000):
    """Drawdown at r metres when both site wells pump at full rate for d days."""
    return f(4e-4, 1.5e-4, 2e-4, r, d * 86400.) + f(2.5e-4, 6e-5, 1e-4, r, d * 86400.)


def water() -> None:
    rech = 20e6 * .120 * .03
    vil, other = 600 * 100 * 365 / 1000, 9000.0
    wells = 30326 / 1.5
    for nm, x in (("operation 4 %", OPER4), ("operation 8 %", OPER8),
                  ("operation 4 % with battery", OPER4 + 180), ("operation 8 % with battery", OPER8 + 180), ("construction, our wells", wells),
                  ("construction, all local", 87457 / 1.5)):
        put(f"D {nm}: plant {x:,.0f}, all {vil + other + x:,.0f}, of recharge {100 * (vil + other + x) / rech:.0f} %,"
            f" dry half {200 * (vil + other + x) / rech:.0f} %; plant of users {100 * x / (vil + other + x):.0f} %")
    put(f"D recharge {rech:,.0f}; village {vil:,.0f}; before the plant {100 * (vil + other) / rech:.0f} %; spring 3.67 L/s = {3.67 * 86.4 * 365:,.0f} m3")
    put(f"D recharge 1 % {rech / 3:,.0f}, 5 % {rech * 5 / 3:,.0f}")
    xy_w1 = (7250.0, 3000.0)
    dist = min(math.dist(xy_w1, p) for p in s14.village())
    put(f"D well W-1 (borehole BH-09) to the nearest village house {dist:.0f} m, centre {math.dist(xy_w1, src.VILLAGE_CENTRE):.0f} m")
    year = 365 * 86400.0
    for nm, q, y in (("0.40 L/s 1 y", 4e-4, 1), ("0.40 L/s 10 y", 4e-4, 10), ("operation 1 y", OPER4 / year, 1),
                     ("operation 10 y", OPER4 / year, 10), ("operation 25 y", OPER4 / year, 25), ("0.40 L/s 540 d", 4e-4, 540 / 365)):
        put(f"D drawdown 3000 m {nm}: {cj(q, 1.5e-4, 2e-4, 3000, y * year):.2f} m; Q {1000 * q:.3f} L/s;"
            f" u {9e6 * 2e-4 / (4 * 1.5e-4 * y * year):.3f}")
    a, b = cj(4e-4, 1.5e-4, 2e-4, 3000, 540 * 86400.), cj(2.5e-4, 6e-5, 1e-4, 3000, 540 * 86400.)
    put(f"D both wells, 540 d: {a:.2f} + {b:.2f} = {a + b:.2f} m")
    put(f"D day when both reach 0.5 m: {next(d for d in range(60, 541) if cj(4e-4, 1.5e-4, 2e-4, 3000, d * 86400.) + cj(2.5e-4, 6e-5, 1e-4, 3000, d * 86400.) > .5)};"
        f" 1.0 m: {next(d for d in range(60, 541) if cj(4e-4, 1.5e-4, 2e-4, 3000, d * 86400.) + cj(2.5e-4, 6e-5, 1e-4, 3000, d * 86400.) > 1.0)}")
    put(f"D both wells, full solution: 540 d {two_wells(540):.2f} m; 0.5 m on day"
        f" {next(d for d in range(30, 541) if two_wells(d) > .5)}, 1.0 m on day {next(d for d in range(30, 541) if two_wells(d) > 1)};"
        f" operation 1 y {theis(OPER4 / year, 1.5e-4, 2e-4, 3000, year):.2f}, 25 y {theis(OPER4 / year, 1.5e-4, 2e-4, 3000, 25 * year):.2f} m")
    csv("ch33r-drawdown.csv", "d,oper,cons,limit",
        [(d, f"{theis(OPER4 / year, 1.5e-4, 2e-4, 3000, d * 86400.):.3f}", f"{two_wells(d):.3f}", 1)
         for d in range(100, 541, 10)])
    put(f"D washing paused: {14 * 156:,} m3 raw a year at 4 %, {6 * 156} at 8 %")
    put(f"D salinity {math.log(2000 / 1450) / math.log(1.03):.1f} y; at 5 % {math.log(2000 / 1450) / math.log(1.05):.1f}; after 5 y {1450 * 1.03 ** 5:.0f}")
    put(f"D wash film {109.2 / 280:.2f} L/m2; intensity {OPER4 / E1:.1f} and {OPER8 / E1:.1f} L/MWh, with battery {(OPER4 + 180) / E_S1:.1f}")
    camp = 4534 / 18 * .6 * .07
    put(f"D camp waste water mean {camp:.1f} m3/d, x 0.8 x 540 = {camp * .8 * 540:,.0f} m3 = {100 * camp * .8 * 540 / 57130:.0f} % of 57,130;"
        f" first draft {30 * .8 * 540:,.0f}")
    put(f"D brine 655 m3 x {2500 / .3:,.0f} mg/L = {655.2 * 2500 / .3 / 1e6:.1f} t salt a year; 281 m3 {280.8 * 2500 / .3 / 1e6:.1f} t")
    w = 4.6 * math.cos(math.radians(25))
    put(f"D drip: table {w:.2f} m in plan, x {w / .3:.1f}, 25 mm -> {25 * w / .3:.0f} mm")


# ------------------------------------------------------------ E: after a fire
def after_fire() -> None:
    d = datapack.load_hourly()
    wd = d["wd_100m_deg"].to_numpy()
    vx, vy = src.VILLAGE_CENTRE
    for nm, (px, py) in {"village": (vx, vy), "house A": FARM_A, "house C": HOUSES["house C"], "camp": CAMP}.items():
        b = math.degrees(math.atan2(px - 6500, py - 3500)) % 360
        frm = (b + 180) % 360
        for half in (22.5, 45.0):
            hit = np.abs((wd - frm + 180) % 360 - 180) <= half
            w6 = np.convolve(hit, np.ones(6), "valid") > 0
            put(f"E smoke {nm}: {math.dist((6500, 3500), (px, py)):.0f} m, wind from {frm:.0f} +/- {half}: {100 * hit.mean():.1f} % of hours;"
                f" at least one hour in a six-hour fire {100 * w6.mean():.1f} %")
    rng = np.random.default_rng(331)
    ni = rng.lognormal(math.log(55.0), .30, 12)
    up = float(np.exp(np.log(ni).mean() + 1.80 * np.log(ni).std(ddof=1)))
    put("E nickel " + " ".join(f"{x:.0f}" for x in np.sort(ni)) + f"; mean {ni.mean():.1f}, sd {ni.std(ddof=1):.1f},"
        f" upper {up:.0f}; ln mean {np.log(ni).mean():.3f}, sd {np.log(ni).std(ddof=1):.3f}")
    put(f"E spill 2000/30 = {2000 / 30:.0f} m3, x 1.7 = {2000 / 30 * 1.7:.0f} t; yard 2400/100 = 24")
    put("E pond 160 m3, 8 loads of 20")


# ------------------------------------------------------------ F: footprint
REPL, IMPORT, DIESEL, GRID = .08, 169.0, 8.0, .5


def footprint() -> None:
    it = src.LCA
    man = sum(a * f for a, f, _ in it.values()) / 1000
    for k, (a, f, c) in it.items():
        put(f"F {k}: {a:,.0f} x {f:,.0f} = {a * f / 1000:,.0f} t, {100 * a * f / 1000 / man:.0f} %, cov {c}")
    repl = REPL * man
    op = IMPORT * GRID * LIFE + DIESEL * 2.7 * LIFE
    kwh = EMEAN * LIFE
    tot = man + repl + op
    put(f"F manufacture {man:,.0f}, replacements {repl:,.0f}, operation {IMPORT * GRID * LIFE:,.0f} + {DIESEL * 2.7 * LIFE:,.0f} = {op:,.0f},"
        f" total {tot:,.0f} t; energy {kwh:,.0f} GWh; {1000 * tot / kwh / 1000:.2f} g/kWh")
    old = man + repl + 2340 * .3 * .5 * 25 + 540
    put(f"F first draft {old:,.0f} t / {295.1 * 25:,.1f} = {old / 295.1 / 25:.2f}; energy alone {old / kwh:.2f}; import alone {tot / 295.1 / 25:.2f}")
    put(f"F end-of-life credit {.05 * man:,.0f} t = {.05 * man / kwh:.2f} g/kWh")
    s0 = es.inventory_mc(it, 200_000)
    allv = es.inventory_mc(dict(it, **src.BESS_LCA), 200_000)          # same first eleven draws
    g0 = (s0 / 1000 * (1 + REPL) + op) / kwh
    k1 = kwh * E_S1 / E1
    g1 = (allv / 1000 * (1 + REPL) + op) / k1
    for nm, g in (("without battery", g0), ("with battery", g1), ("difference, same draws", g1 - g0)):
        p = np.percentile(g, [5, 50, 95])
        put(f"F {nm}: median {p[1]:.2f}, 90 % {p[0]:.2f} to {p[2]:.2f}")
    g1x = (es.inventory_mc(dict(it, **src.BESS_LCA), 200_000, seed=99) / 1000 * (1 + REPL) + op) / k1
    put(f"F if drawn apart, the battery plan is lower in {100 * (g1x < g0).mean():.0f} % of pairs; same draws {100 * (g1 < g0).mean():.0f} %")
    bes = sum(a * f for a, f, _ in src.BESS_LCA.values()) / 1000
    put(f"F battery {bes:,.0f} t x 1.08 = {bes * 1.08:,.0f}; / {k1:,.0f} = {bes * 1.08 / k1:.2f}; less energy {tot / k1 - tot / kwh:.2f};"
        f" det {(tot + bes * 1.08) / k1:.2f}; {100 * ((tot + bes * 1.08) / k1 / (tot / kwh) - 1):.1f} %")
    csv("ch33r-hist.csv", "g,a,b", [(f"{x:.2f}", f"{100 * ((g0 >= x - .125) & (g0 < x + .125)).mean():.2f}",
                                      f"{100 * ((g1 >= x - .125) & (g1 < x + .125)).mean():.2f}") for x in np.arange(8, 18.1, .25)])
    # shares of the variance
    var = {k: (a * f * c / 1000) ** 2 for k, (a, f, c) in it.items()}
    vt = sum(var.values())
    put(f"F spread {math.sqrt(vt):,.0f} t = {100 * math.sqrt(vt) / man:.1f} %: " + ", ".join(f"{k.split(',')[0][:22]} {100 * x / vt:.0f} %"
        for k, x in sorted(var.items(), key=lambda kv: -kv[1])))
    v2 = vt - var["PV modules (kWp)"] + (21000 * .10) ** 2
    man2 = man - 6000
    put(f"F modules 350, cov 0.10: {man2:,.0f} t, spread {math.sqrt(v2):,.0f} t = {100 * math.sqrt(v2) / man2:.1f} %;"
        f" g {(man2 * 1.08 + op) / kwh:.2f}")
    put(f"F all together (added, not squares): {sum(math.sqrt(x) for x in var.values()):,.0f} t = {100 * sum(math.sqrt(x) for x in var.values()) / man:.0f} %")
    # avoided
    for gf in (.3, .5, .7):
        put(f"F avoided at {gf}: year 1 {E1 * 1000 * gf:,.0f} t, mean {EMEAN * 1000 * gf:,.0f}; {tot / (E1 * 1000 * gf) * 12:.1f} months")
    yr = np.arange(25)
    fall = .5 + (.2 - .5) * yr / 24
    put(f"F avoided 25 y: constant {EMEAN * 25 * .5 / 1000:.2f} Mt, falling to 0.2 {float((EMEAN * fall).sum()) / 1000:.2f} Mt; own {tot / 1e6:.3f} Mt")
    put(f"F import falling grid: {169 * fall.sum():,.0f} t against {169 * 12.5:,.0f}; grid charge 30 %: 3600 MWh x .5 x 25 = 45,000 t = {45000 / k1:.1f} g")
    for g, m in ((.3, 300), (.6, 450), (.8, 550)):
        put(f"F module on a {g} grid: {150 + 500 * g:.0f} kg/kWp, {m * 60:,} t, {m * 60 * 1.08 / kwh:.2f} g/kWh")
    st = 12 * 372
    for nm, f in (("cut-off", .3 * 600 + .7 * 2300), ("50:50", None), ("end of life", .9 * 600 + .1 * 2300)):
        f = f or (1790 + 770) / 2
        put(f"F towers {nm}: {f:.0f} kg/t, {st * f / 1000:,.0f} t, {st * f / 1000 * 1.08 / kwh:.2f} g/kWh")
    put(f"F towers weighed 411 t: +{12 * 39 * 2:,} t = {12 * 39 * 2 * 1.08 / kwh:.2f} g/kWh")
    put(f"F replacements item by item {.5 * 2250 + 1800 + 270:,.0f} t = {100 * 3195 / man:.1f} %")


# ------------------------------------------------------------ round two of the reviews
W1_XY = (7250.0, 3000.0)                       # borehole BH-09 (chapter 29)
QUIET_GWH, QUIET_WINTER = .66 / 4, .13         # one turbine: Apr-Oct, Nov-Mar (chapter 14)
T06_NIGHT = 3.52                               # GWh, one turbine stopped at night Apr-Oct


def programmes() -> None:
    """Whole loss of each night programme, April to October."""
    for nm, q, off in (("four quiet", (5, 6, 10, 11), ()), ("six quiet", (5, 6, 7, 8, 10, 11), ()),
                       ("T06 off, 3 quiet", (5, 10, 11), (6,)), ("T06 off, 5 quiet", (5, 7, 8, 10, 11), (6,)),
                       ("T07 off, 5 quiet", (5, 6, 8, 10, 11), (7,)), ("T06 T07 off, 3 quiet", (5, 10, 11), (6, 7))):
        lw = quiet(*q, off=off)
        g = len(off) * T06_NIGHT + len(q) * QUIET_GWH
        put(f"R noise {nm}: camp {l14.noise(XY, CAMP, lw=lw):.2f}, A {l14.noise(XY, FARM_A, lw=lw):.2f};"
            f" loss {g:.2f} GWh = {g * PRICE:.0f} k u")
    put(f"R noise undecided, T06 and T07 stopped two of seven months: {2 / 7 * (2 * T06_NIGHT + 3 * QUIET_GWH):.2f} GWh"
        f" = {2 / 7 * PRICE * (2 * T06_NIGHT + 3 * QUIET_GWH):.0f} k u")
    put(f"R noise winter, T07 quiet: A {l14.noise(XY, FARM_A, lw=quiet(7)):.2f}; year {.66 + .13:.2f} GWh = {PRICE * .79:.0f} k u")
    far = XY.copy()
    v = far[5] - np.array(CAMP)
    far[5] += v / np.hypot(*v) * 150
    put(f"R T06 150 m away from the camp: {l14.noise(far, CAMP):.1f}; four quiet {l14.noise(far, CAMP, lw=Q4):.1f};"
        f" A {l14.noise(far, FARM_A, lw=Q4):.2f}")


def bird_ranges() -> None:
    d = np.hypot(XY[:, 0] - s14.NEST[0], XY[:, 1] - s14.NEST[1])
    w1 = l14.lay()["W1"]
    dr = np.hypot(w1[:, 0] - s14.NEST[0], w1[:, 1] - s14.NEST[1])
    n = lambda x, dec: 6000 * .08 * np.exp(-x / dec).sum()
    put(f"R birds all assumptions: {n(d, 600) * .01:.1f} to {n(d, 1200) * .05:.0f}")
    put("R birds ridge / plain: " + ", ".join(f"{k} m {n(dr, k) / n(d, k):.1f}" for k in (600, 900, 1200)))
    a = [(15, 4.0, 15.0), (45, 2.5, 8.5), (75, 1.0, 2.0)]
    om = 11.5 * 2 * math.pi / 60
    for r, c, b in a:
        g = math.radians(b)
        put(f"R blade r {r}: c sin b {c * math.sin(g):.2f} + c cos b v/(w r) {c * math.cos(g) * 12 / (om * r):.2f}")


def neighbours() -> None:
    sec = 540 * 86400.0
    pts = {"village (nearest house)": min((math.dist(W1_XY, p), p) for p in s14.village())[1], "spring": s14.SPRING,
           "house A": FARM_A, "house C": HOUSES["house C"]}
    ds = {k: math.dist(W1_XY, p) for k, p in pts.items()} | {"village 3000": 3000.0, "shepherd": 300.0,
                                                             "monitoring 1500": 1500.0, "monitoring 2000": 2000.0}
    for k, r in ds.items():
        rng = [theis(4e-4, 1.5e-4 * a, 2e-4 * b, r, sec) for a in (.5, 1, 2) for b in (.5, 1, 2, 5)]
        half = next((d for d in range(1, 541) if theis(4e-4, 1.5e-4, 2e-4, r, d * 86400.) >= .5), None)
        one = next((d for d in range(1, 541) if theis(4e-4, 1.5e-4, 2e-4, r, d * 86400.) >= 1), None)
        put(f"R W-1 alone, 540 d, {k}: r {r:.0f} m, {theis(4e-4, 1.5e-4, 2e-4, r, sec):.2f} m ({min(rng):.2f} to {max(rng):.2f});"
            f" 0.5 m on day {half}, 1.0 m on day {one}")
    k = theis(4e-4, 1.5e-4, 2e-4, 300, sec)
    for lim in (.5, 1.0):
        q = .4 * lim / k
        put(f"R W-1 rate that keeps the shepherd's well at {lim}: {q:.2f} L/s, {q * 86.4 * 540:,.0f} m3")
    for nm, need in (("full dust", 87457.0), ("half dust, with compaction", 55546.0)):
        for wn, w in (("both wells", 30326.4), ("W-1", 18662.4), ("shepherd 1.0", .4 / k * 86.4 * 540), ("no wells", 0.0)):
            put(f"R outside water, {nm}, {wn}: {need - w:,.0f} m3, tankers of 20 a day {(need - w) / 20 / 540:.1f}")
    u = lambda t: 9e6 * 2e-4 / (4 * 1.5e-4 * t * 86400)
    put(f"R u after 365 d {u(365):.3f}; day when u = 0.05: {9e6 * 2e-4 / (4 * 1.5e-4 * .05) / 86400:.0f};"
        f" full solution 1 y {theis(4e-4, 1.5e-4, 2e-4, 3000, 365 * 86400.):.2f}")


def second_round() -> None:
    vil, other, spring = 21900.0, 9000.0, 80000.0
    flow = 115700.0
    put(f"R spring + wells {flow + vil + other:,.0f}: infiltration on 20 km2 {100 * (flow + vil + other) / 2.4e6:.1f} %,"
        f" or area at 3 % {(flow + vil + other) / 3600:.0f} km2; spring use 2.54 L/s = {2.54 * 86.4 * 365:,.0f}")
    r = 45e6 * .12 * .03
    base = vil + other + spring
    put(f"R round 2: recharge {r:,.0f}, users {base:,.0f}")
    for nm, x in (("before", 0.0), ("operation 4 %", OPER4), ("operation 8 %", OPER8), ("operation 4 %, battery", OPER4 + 180),
                  ("construction, both wells", 30326 / 1.5), ("construction, all local", 87457 / 1.5),
                  ("construction half dust, all local", 55546 / 1.5), ("operation + another 20,000", OPER4 + 20000)):
        put(f"R round 2 {nm}: plant {x:,.0f}, all {base + x:,.0f}, {100 * (base + x) / r:.0f} % of recharge,"
            f" dry year {200 * (base + x) / r:.0f} %")


def footprint_extra() -> None:
    kwh = EMEAN * LIFE
    fall = .5 + (.2 - .5) * np.arange(25) / 24
    k1 = kwh * E_S1 / E1
    put(f"R decommissioning like transport + construction fuel: {40000 * 25 / 1000 + 900 * 2.7:,.0f} t = {(1000 + 2430) / kwh:.2f} g/kWh")
    put(f"R grid-charged battery, falling factor: {3600 * fall.sum():,.0f} t = {3600 * fall.sum() / k1:.1f} g/kWh")
    put(f"R second battery {4320 / k1:.2f} g/kWh; with the first {.71 + 4320 / k1:.1f}")
    base = 760
    put(f"R house D, empty trucks by another road: {10 * math.log10((base + 60 + 1160) / base):.1f} dB")
    put(f"R exact Poisson 90 %: 2 -> {poisson_ci(2)[0]:.2f} to {poisson_ci(2)[1]:.2f}; 3 -> {poisson_ci(3)[0]:.2f} to {poisson_ci(3)[1]:.2f}")


def studio() -> None:
    """Studio of Part VI: where does T07 stand? Three places, or eleven turbines."""
    from companion.ch14 import examples_c as c14
    from companion.ch32 import lessons as l32
    base = l14.farm(XY, l14.eb.speedups(XY))[1]
    el, az, days, step = c14.sun_year(2.0)
    za = float(c14.z_at([FARM_A])[0])
    for nm, p in (("stay", (4800., 2700.)), ("south", (4800., 2400.)), ("west", (4500., 2700.))):
        xy = XY.copy()
        xy[6] = p
        g = l14.farm(xy, l14.eb.speedups(xy))[1] - base
        m = st14.flicker_minutes(FARM_A, [p], 100., 75., el, az, step, z_house=za,
                                 z_turb=c14.z_at(np.array([p])), max_dist=2500.)
        hist = np.bincount(days, weights=m, minlength=366)
        rt = float(st14.distance_to_segments(np.array([p[0]]), np.array([p[1]]), [CAMP, (4200., 2200.)])[0])
        near = min(math.dist(p, q) for k, q in enumerate(XY) if k != 6)
        put(f"T {nm} {p}: house A {math.dist(p, FARM_A):.0f} m, four quiet A {l14.noise(xy, FARM_A, lw=Q4):.2f},"
            f" camp {l14.noise(xy, CAMP, lw=Q4):.2f}, winter T07 quiet A {l14.noise(xy, FARM_A, lw=quiet(7)):.2f};"
            f" flicker A {m.sum() / 60:.1f} h, days {int((hist > 0).sum())}, worst day {hist.max():.0f} min;"
            f" energy {g:+.2f} GWh = {g * PRICE:+.0f} k u; herd route {rt:.0f} m; next turbine {near:.0f} m; broken {l14.broken(*p)}")
    ten = np.delete(XY, 6, axis=0)
    lw = np.delete(Q4, 6)
    g = l14.farm(ten, l14.eb.speedups(ten))[1] - base
    put(f"T eleven turbines: {g:+.1f} GWh = {g * PRICE:+.0f} k u a year; four quiet A {l14.noise(ten, FARM_A, lw=lw):.1f},"
        f" camp {l14.noise(ten, CAMP, lw=lw):.1f}")
    lim = 5.14 * 20 / 2
    for t in (.5, 1.5, 2.5):
        put(f"T pressure under {t} m of stone: {2400 / ((2.5 + t) * (6 + t)):.0f} kPa against {lim:.0f}")
    put(f"T mat 6 x 7 m under 0.5 m: {2400 / (6.5 * 7.5):.1f} kPa")
    pad, lane = 50 * 35 * 2.5, 100 * 16 * 2.5
    v = pad + lane
    cost = v * 31 / 1000
    put(f"T fill: pad {pad:,.0f} + lane {lane:,.0f} = {v:,.0f} m3; at 25 + 6 u: {cost:.0f} k u; less planned pad stone"
        f" {45 * 30 * .5 * 25 / 1000:.0f} = {cost - 16.9:.0f}; share of 6,147: {100 * (cost - 16.9) / 6147:.1f} %; trucks {v * 2 / 25:.0f}")
    for n in (34, 116, 150):
        put(f"T house D with {n} trucks a day: {10 * math.log10((760 + 60 + 20 * n) / 760):.1f} dB; stone lasts {v * 2 / 25 / 34:.1f} days at 34")
    put(f"T pump 100 dB at house A: {l32.noise(100, math.dist((4800, 2700), FARM_A)):.1f}; with background 28"
        f" {add(28, l32.noise(100, math.dist((4800, 2700), FARM_A))):.1f}")
    r = l32.turbine_roads()
    for k in ("T07", "T12"):
        put(f"T medical to {k}: {r[k]:.2f} km, {l32.drive(r[k]):.1f} min")
    put(f"T west place {l32.drive(r['T07'] + .3):.1f} min; detour that keeps T12 at 30 min: {(30 - l32.drive(r['T12'])) * 25 / 60:.1f} km")
    # three approvals of chapter 31; the first convoy 21 days before the campaign is a studio assumption
    first, crane, last = 70 - 21, 70 + 75, 70 + 140
    stay, west, bypass = 21 + 42 + 35 + 14, 21 + 90 + 42 + 35 + 14, 21 + 10 + 14
    put(f"T approvals: convoys day {first}, standing crane {crane}, pad {last}; bypass {bypass} (float {first - bypass}),"
        f" stay {stay} (lane {crane - stay}, pad {last - stay}), west {west} (float {last - west})")
    put(f"T lane is dug from day {21 + 42}; first convoy {stay - first} days before it is ready, {(stay - first) / 4:.0f} convoys;"
        f" waiting with a hired crane {29 * (stay - first):,} k u")
    h = math.sqrt(119 / 2 / lim) - .3
    vb = 400 * 6 * .8
    put(f"T bypass: stone {h:.2f} m under a wheel group of {119 / 2:.0f} kN; {vb:,.0f} m3, {vb * 25 / 1000:.0f} k u, {vb * 2 / 25:.0f} trucks;"
        f" T12 in {l32.drive(r['T12'] + .4):.1f} min")
    inside = 60 - math.sqrt(60 ** 2 - 26 ** 2)
    outside = math.hypot(60 - inside, 48) - 60
    put(f"T blade in a bend of 60 m: {inside:.1f} inside, {outside:.1f} outside, strip {inside + outside:.1f} m")
    total = cost - 16.9 + vb * 25 / 1000
    put(f"T ground and bypass {total:.0f} k u; eleven turbines cost {-g * PRICE / total:.1f} times that in a year")
    put(f"T undecided pad: crane waits at {29} k u a day, 30 days {870}")


def main() -> None:
    OUT.clear()
    put("numbers of the lessons of chapter 33 (teaching inputs)")
    for f in (sound, birds, bats, land, people, survey, power, carcass, water, after_fire, footprint,
              programmes, bird_ranges, neighbours, second_round, footprint_extra, studio):
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
