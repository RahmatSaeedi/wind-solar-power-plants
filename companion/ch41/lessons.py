"""Chapter 41 (rewrite): every number of the lessons, the project sheet and the
exercises that the older scripts do not print, plus the data of the figures.

The module (PVM-550), its four data-sheet factors, the single-diode fit, the
mass of its parts and the array come from chapter 10; the PV energy from
chapter 15. The cell, the module maker, the lot, prices and factory data are
teaching values (A-442 to A-449). Changes against the first draft, each
recorded in section sec-ch41-data of the chapter:
  - the loss budget starts from chapter 10's own factors (42.2 mA/cm2, 0.693 V,
    0.789, 0.923), so that it ends at the label;
  - the parts weigh what chapter 10 says (glass 20 kg, frame 2.8 kg);
  - every module since the last good golden check is suspect, not only those
    after the first bad one;
  - present values at 7 % (book value), not 7.5 %.

Run from the project root:   python -m companion.ch41.lessons
Writes companion/ch41/expected/lessons.txt and diagrams/data/ch41-r-*.csv.
"""
from __future__ import annotations

import math
import random
from statistics import mean, median, pstdev, stdev

from scipy import stats

from companion.ch41 import examples_b as eb
from companion.ch41 import lab_d
from companion.ch41 import sources as src
from companion.ch41.common import DATA, EXPECTED, csv
from plantp import pvcell
from plantp import pvfab as fab
from plantp import quality as qa
from plantp.mppt import PVM_550

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------ shared inputs
DS = pvcell.PVM_550_DS
AREA, CELL_CM2 = 2.278 * 1.134, 165.6          # module m2; half cell cm2 (chapter 10)
LABEL = 550.0
LIMIT = dict(j=43.3, v=0.761, ff=0.893)        # Richter et al. 2013, rounded
VT = fab.thermal_voltage(25.0)
OPT_LOSS, OPT_GAIN = 0.985, 1.015              # glass and film; light from the gaps
RIBBON_W, BOX_W, MIX_W = 2.5, 0.55, 0.05       # W a module; ribbon: chapter 10
PV_GWH, PRICE, RATE, YEARS = 108.36, 70.0, 0.07, 25
ANN = (1 - (1 + RATE) ** -YEARS) / RATE
N_PLANT = src.MODULES_PLANT


# ------------------------------------------------------------ A. the cell
def budget() -> dict[str, float]:
    j = DS.isc / 2 / CELL_CM2 * 1000                 # mA/cm2, two halves in parallel
    v = DS.voc / 72
    ff = LABEL / (DS.voc * DS.isc)
    cover = 144 * CELL_CM2 / 1e4 / AREA
    p0 = LIMIT["j"] * LIMIT["v"] * LIMIT["ff"] / 100 * 1000 * AREA
    say("factors", j=j, v=v, ff=ff, cover=cover, eta=j * v * ff * cover / 100)
    say("limit", eta=p0 / AREA / 1000, watt=p0, light=1000 * AREA)
    p1 = p0 * cover
    p2 = p1 * j / LIMIT["j"]
    p3 = p2 * v / LIMIT["v"]
    ff0 = fab.fill_factor(v)
    p4 = p3 * ff0 / LIMIT["ff"]
    joints = RIBBON_W + BOX_W + MIX_W
    p5 = LABEL + joints
    say("budget", limit=p0, cover=p1, light=p2, volt=p3, shape=p4, cell=p5, label=LABEL)
    say("budget steps", cover=p0 - p1, light=p1 - p2, volt=p2 - p3, shape=p3 - p4, ohm=p4 - p5,
        joints=joints, total=p0 - LABEL)
    say("ideal ff", voc_over_vt=v / VT, ff0=ff0)
    # second route for the resistance step: chapter 10's fitted curve without Rs and Rsh
    sdm = pvcell.fit(DS)
    ideal = pvcell.SDM(DS.isc, sdm.i_0, sdm.a, 1e-6, 1e9)
    say("curve check", with_r=sdm.mpp()[2], without=ideal.mpp()[2], step=ideal.mpp()[2] - sdm.mpp()[2],
        rs_i2=DS.imp ** 2 * sdm.r_s)
    # order-free shares: logarithm of each factor
    keep = dict(volt=v / LIMIT["v"], area=cover, ohm=p5 / p4, shape=ff0 / LIMIT["ff"], light=j / LIMIT["j"], joints=LABEL / p5)
    whole = math.log(p0 / LABEL)
    say("log shares", **{k: -math.log(x) / whole * 100 for k, x in keep.items()})
    say("volt last", watt=LABEL * (LIMIT["v"] / v - 1), first=p0 * (1 - v / LIMIT["v"]))
    # the shape step: ideality 1 at the limit voltage against Auger only (ideality 2/3)
    ff1 = fab.fill_factor(LIMIT["v"])
    say("shape split", ff1_at_limit=ff1, auger=fab.fill_factor(LIMIT["v"], n=2 / 3), by_voltage=p3 * (ff1 - ff0) / LIMIT["ff"],
        by_type=p3 * (LIMIT["ff"] - ff1) / LIMIT["ff"])
    say("one mA", watt=p1 / LIMIT["j"], mA=LIMIT["j"] - j, finished=LABEL / j)
    for k, x in dict(reflection=0.3, shade=0.6, escape=0.2).items():
        say(f"light {k}", mA=x, watt=x * p1 / LIMIT["j"])
    csv("ch41-r-budget.csv", "k,lo,hi", [(1, 0, round(p0, 1)), (2, round(p1, 1), round(p0, 1)),
        (3, round(p2, 1), round(p1, 1)), (4, round(p3, 1), round(p2, 1)), (5, round(p4, 1), round(p3, 1)),
        (6, round(p5, 1), round(p4, 1)), (7, LABEL, round(p5, 1)), (8, 0, LABEL)])
    # the cell itself: tester values of the sorted cell
    cell_eta = p5 / (144 * CELL_CM2 / 1e4) / 1000 / (OPT_LOSS * OPT_GAIN)
    say("cell", eta=cell_eta, half_w=p5 / 144, full_w=p5 / 72, tester_sum=p5 / (OPT_LOSS * OPT_GAIN),
        ff=p5 / LABEL * ff, area_full=2 * CELL_CM2)
    say("ctm", glass=-(1 - OPT_LOSS) * p5 / (OPT_LOSS * OPT_GAIN),
        gaps=p5 / (OPT_LOSS * OPT_GAIN) * OPT_LOSS * (OPT_GAIN - 1),
        ribbon=-RIBBON_W, box=-BOX_W, mix=-MIX_W, ctm=LABEL * OPT_LOSS * OPT_GAIN / p5)
    say("ribbon full", watt=9.9, module=LABEL - (9.9 - RIBBON_W))
    return dict(j=j, v=v, ff=ff, p2=p2)


def carriers() -> None:
    ni, atoms = 9.65e9, 5.0e22
    na = 1.0e16
    say("carriers", one_in=atoms / na, holes=na, electrons=ni ** 2 / na, ratio=na / (ni ** 2 / na))
    say("light carriers", rate=42.2e-3 / fab.Q_E, per_s=42.2e-3 / fab.Q_E / 0.0150)
    vt = 0.02569
    say("junction", v_bi=vt * math.log(na * 1e19 / ni ** 2))
    say("dark and light", dark_cm2=ni ** 2 / na * .016, light_cm3=42.2e-3 / fab.Q_E * 100e-6 / .016,
        nine_nines=atoms * 1e-9)
    tau = 1 / (1000 + 2 * 10 / .016)
    dn = 42.2e-3 / fab.Q_E / .016 * tau
    say("implied", tau_us=tau * 1e6, dn=dn, v=.02569 * math.log(dn * (na + dn) / ni ** 2), tau_100=1e6 / (1000 + 2 * 100 / .016))
    width = math.sqrt(2 * 1.0359e-12 * .889 / (fab.Q_E * na)) * 1e4
    say("extras", rho=1 / (fab.Q_E * na * 430), depletion_um=width)
    for tau in (1, 10, 50, 100, 1000):
        say(f"diffusion {tau}", um=fab.diffusion_length_um(27.0, tau * 1e-6))
    for n_t in (1e10, 1e11, 1e12):
        tau = 1 / (4e-14 * 1e7 * n_t)
        say(f"metal {n_t:.0e}", tau_us=tau * 1e6, one_in=atoms / n_t, um=fab.diffusion_length_um(27.0, tau))


J0 = dict(limit=5.9, bulk=9.0, emitter=22.0, contacts=30.0, rear=15.0)     # fA/cm2, A-442


def voltage(b: dict[str, float]) -> None:
    j, p2 = b["j"], b["p2"]
    j0 = j * 1e-3 / math.expm1(b["v"] / VT)
    say("j0", total=j0 * 1e15, parts=sum(J0.values()), limit=43.3e-3 / math.expm1(0.761 / VT) * 1e15)
    tot = sum(J0.values())
    say("volt all", v=fab.voc(j * 1e-3, tot * 1e-15))
    for k in ("bulk", "emitter", "contacts", "rear"):
        dv = VT * math.log(tot / (tot - J0[k]))
        say(f"volt {k}", share=J0[k] / tot, mv=dv * 1000, watt=LABEL * dv / b["v"])
    say("volt none", mv=VT * math.log(tot / J0["limit"]) * 1000)
    say("volt double", mv=VT * math.log(2) * 1000, watt=LABEL * VT * math.log(2) / b["v"])
    say("volt ex", a=fab.voc(0.042, 40e-15), b=fab.voc(0.042, 80e-15), c=fab.voc(0.042, 10e-15))
    # temperature coefficient of the voltage against the voltage itself
    for v in (0.62, 0.693, 0.74):
        say(f"tempco {v}", mv=-(1.206 - v + 3 * VT) / 298.15 * 1000,
            pct=-(1.206 - v + 3 * VT) / 298.15 / v * 100)


RS_CELL, W_PRINT = 0.64, 0.0030            # ohm cm2 of a cell (teaching value); printed finger, cm


def contact_share(rho_c: float, s: float, w_f: float = W_PRINT, rs_good: float = RS_CELL, rho_good: float = 1e-3) -> tuple[float, float, float]:
    """Contact part, total series resistance and share: the total grows with
    the contact; rs_good is the total with a good contact."""
    part = rho_c * s / w_f
    total = rs_good - rho_good * s / w_f + part
    return part, total, part / total


GRID = dict(w_eff=0.0015, w_print=0.0030, rho=120.0, j=0.0395, v=0.58)


def grid_k(rho: float) -> float:
    return rho * GRID["j"] / (12 * GRID["v"])


def grid() -> None:
    k = grid_k(GRID["rho"])
    w = GRID["w_eff"]
    s = (w / (2 * k)) ** (1 / 3)
    say("grid", k=k, s_mm=s * 10, shade=w / s * 100, ohm=k * s * s * 100, total=(w / s + k * s * s) * 100,
        fingers=round(18.2 / s), shade_mA=w / s * 43.3)
    for name, ww in (("wide", 0.0025),):
        say(f"grid {name}", total=(ww / s + k * s * s) * 100, watt=((ww - w) / s) * LABEL)
    for sm in (0.5, 0.8, 1.0, 1.5, 2.0):
        x = sm / 10
        say(f"grid at {sm}", shade=w / x * 100, ohm=k * x * x * 100, total=(w / x + k * x * x) * 100)
    k2 = grid_k(180.0)
    s2 = (w / (2 * k2)) ** (1 / 3)
    say("grid light emitter", s_mm=s2 * 10, total=(w / s2 + k2 * s2 * s2) * 100)
    for rho in (1e-3, 1e-2):
        part, total, share = contact_share(rho, s)
        say(f"contact {rho:g}", part=part, total=total, share=share, grows=total / RS_CELL)
    say("module rs per cell", ohm_cm2=.172 / 72 * 331.2)
    csv("ch41-r-grid.csv", "s,shade,ohm,total", [(round(x / 20, 2), round(w / (x / 200) * 100, 3),
        round(k * (x / 200) ** 2 * 100, 3), round((w / (x / 200) + k * (x / 200) ** 2) * 100, 3)) for x in range(8, 51)])
    for mg in (100, 70, 40):
        say(f"silver {mg}", kg=mg * 1e-6 * 72 * N_PLANT, mg_w=mg * 72 / 550)


def optics() -> None:
    say("quarter", nm=600 / (4 * 2.0), thick=80 * 4 * 2.0)
    say("reflect", bare=((3.9 - 1) / (3.9 + 1)) ** 2 * 100, twice=((3.9 - 1) / (3.9 + 1)) ** 4 * 100)
    for t, n in ((160, 1), (160, 2), (100, 1), (100, 2), (100, 4)):
        say(f"absorb {t}x{n}", share=1 - math.exp(-64 * t * 1e-4 * n))


# ------------------------------------------------------------ B. the route
def scheil(g: float, k: float) -> float:
    return k * (1 - g) ** (k - 1)


def route() -> None:
    for g in (0, .25, .5, .75, .9, .95):
        say(f"ingot {g}", iron=scheil(g, 1e-5) / 1e-5, gallium=scheil(g, .008) / .008, boron=scheil(g, .8) / .8)
    say("ingot gallium window", share=1 - (0.4 / 1.1) ** (1 / (1 - .008)), boron=1 - (0.4 / 1.1) ** (1 / .2))
    csv("ch41-r-ingot.csv", "g,iron,gallium,boron", [(round(g / 50, 2), *(round(scheil(g / 50, k) / k, 3)
        for k in (1e-5, .008, .8))) for g in range(0, 48)])
    for t, kerf in ((180, 120), (150, 55), (130, 45)):
        g_waf = 331.2 * t * 1e-4 * 2.33
        g_tot = 331.2 * (t + kerf) * 1e-4 * 2.33
        say(f"silicon {t}", wafer=g_waf, total=g_tot, g_w=g_tot * 72 / 550, tonne=g_tot * 72 * N_PLANT / 1e6,
            kerf_share=kerf / (t + kerf))
    say("wafer ppm", ppm=0.005 * 0.1 * 1e6, modules=1 - (1 - 0.0005) ** 72)
    # process window of the contact firing on a scale 0..1 (chapter 40 capability)
    for c, s in ((0.54, .03), (.66, .03), (.54, .06)):
        say(f"firing {c} {s}", cpk=min(c - .34, .74 - c) / (3 * s),
            out=(1 - qa.phi((c - .34) / s)) + (1 - qa.phi((.74 - c) / s)))
    f = 4.532
    v_i = [28.09, 27.65, 28.28, 27.63, 26.26, 27.82, 28.67, 27.19, 28.57]
    r = [f * x for x in v_i]
    say("sheet", mean=mean(r), low=min(r), high=max(r), spread=(max(r) - min(r)) / (max(r) + min(r)) * 100)
    lots = eb  # genealogy keeps the numbers of the first draft
    say("genealogy", lot=24000, a_module=72, modules=24000 / 72, day=2210, ratio=2210 / 334, script=lots.__name__)


def binning() -> dict[str, float]:
    """Cells 14.00 +- 0.08 A in 0.1 A bins; tester repeatability 0.02 A."""
    n, rng = 200_000, random.Random(41)
    width, sd, rep = 0.1, 0.08, 0.02
    out = {}
    for name, shift in (("clean", 0.0), ("drift", 0.07)):
        moved, seen = 0, {}
        for _ in range(n):
            x = rng.gauss(14.0, sd)
            y = x * 1 + shift + rng.gauss(0, rep)
            bx, by = math.floor(x / width + 1e-9), math.floor(y / width + 1e-9)
            moved += bx != by
            seen.setdefault(by, []).append(x)
        inside = math.sqrt(sum(pstdev(v) ** 2 * len(v) for v in seen.values()) / n)
        out[name] = moved / n
        say(f"bins {name}", moved=moved / n, spread_pct=inside / 14 * 100, loss_pct=11.25 * (inside / 14) ** 2 * 100)
    say("bins unsorted", spread_pct=sd / 14 * 100, loss_pct=11.25 * (sd / 14) ** 2 * 100,
        loss_w=11.25 * (sd / 14) ** 2 * LABEL)
    say("bins uniform", sd=width / math.sqrt(12), pct=width / math.sqrt(12) / 14 * 100)
    return out


# ------------------------------------------------------------ C. the module
BOM = [("glass", 20.0), ("frame", 2.8), ("encapsulant", 2.6), ("backsheet", 1.1), ("cells", 0.89),
       ("ribbon", 0.35), ("box and cable", 0.60)]


def parts() -> None:
    tot = sum(m for _, m in BOM)
    say("bom", total=tot, plant_t=tot * N_PLANT / 1000, glass=20 / tot)
    say("module price", u=0.114 * 550, plant_ku=0.114 * 550 * N_PLANT / 1000)
    say("half cut", full=9.9, half=9.9 / 4, saved=9.9 * .75)
    for name, area in (("one row up", None),):
        say("shade row", full=275.1, half=412.6, column=360.2)
    a = (math.sqrt(2) - 1) / 2
    w = 2400 * 1.134
    say("clamp", a=a, mm=a * 2278, ends=w * 2.278 ** 2 / 8, best=w * (a * 2.278) ** 2 / 2, line=w,
        ratio=(1 / 8) / (a * a / 2), kn=w * 2.278 / 1000)
    for x in (100 / 2278, .05, .10, .15, .207, .25, .30):
        sup, mid = x * x / 2, (1 - 2 * x) ** 2 / 8 - x * x / 2
        say(f"clamp at {x}", support=sup * w * 2.278 ** 2, middle=mid * w * 2.278 ** 2)
    csv("ch41-r-clamp.csv", "a,sup,mid", [(round(x / 100, 2), round((x / 100) ** 2 / 2 * w * 2.278 ** 2, 1),
        round(max(0, (1 - x / 50) ** 2 / 8 - (x / 100) ** 2 / 2) * w * 2.278 ** 2, 1)) for x in range(0, 41)])
    i = 13.98 * 1.25
    for n in (1, 2, 3):
        say(f"diode {n}", amp=i, watt=i * .45, tj=70 + i * .45 * (9 + 3 * (n - 1)))
    say("diode dark", rate=2 ** ((164 - 141) / 10))
    say("insulation", block=10920, dry_k=400e6 / 10920 / 1e3, wet_k=40e6 / 10920 / 1e3,
        dry_ma=545.5 / (400e6 / 10920) * 1e3, wet_ma=545.5 / (40e6 / 10920) * 1e3)


def line_rate() -> None:
    day = 22 * 3600 / 30 * .85 * .985
    say("line", a_day=day, days=N_PLANT / day, weeks=N_PLANT / day / 6, buffer=4 * 3600 / 30, containers=177)
    say("el two gates", cracked=N_PLANT * .006, before=4.2, after=59.1, esc_before=1.6, esc_after=32.8)


def gel() -> None:
    """Individuals chart of laminator 2: the readings of the first draft."""
    rows = [ln.split(",") for ln in (DATA / "ch41-gel.csv").read_text().splitlines()[1:]]
    y = [float(r[1]) for r in rows]
    base = y[:15]
    mr = mean(abs(a - b) for a, b in zip(base, base[1:]))
    c, w = mean(base), 3 * mr / 1.128
    first = next(k + 1 for k, v in enumerate(y) if v < c - w)
    say("gel", centre=c, low=c - w, high=c + w, first=first, value=y[first - 1], lowest=min(y), days=len(y),
        mr=mr, held=(first - 24) * 2210 // 3)
    say("water", g_day=1.5 * AREA, hold_g=.002 * 2600, days=.002 * 2600 / (1.5 * AREA))


# ------------------------------------------------------------ D. the label
CHAIN = dict(primary=.4, secondary=.6, working=.8, tester=.9)


def chain() -> None:
    u = math.sqrt(sum(x * x for x in CHAIN.values()))
    say("chain", u=u, U=2 * u, watt=2 * u / 100 * 550, lab=math.sqrt(.4 ** 2 + .6 ** 2 + .35 ** 2))
    say("stc", p=fab.to_stc(540.0, 985.0, 27.0))
    say("flash classes", before=6 * math.hypot(.57, .77) / 5, after=6 * math.hypot(.57, .14) / 5)
    say("chain shares", **{k: x * x / u ** 2 for k, x in CHAIN.items()})
    better = math.sqrt(.4 ** 2 + .6 ** 2 + .8 ** 2 + .45 ** 2)
    say("chain better tester", U=2 * better)
    say("chain sum", simple=sum(CHAIN.values()))
    for dt in (.5, 1, 2):
        say(f"flash temp {dt}", watt=.0035 * dt * 550, share=.0035 * dt * 550 / 5)


def lot() -> dict:
    lab_d_path = lab_d.DATA_FILE
    good, golden, problems = lab_d.parse(lab_d_path)
    before = [p for s, p in golden if s < 2400]
    after = [p for s, p in golden if s >= 2400]
    say("file", good=len(good), problems=len(problems), golden=len(golden))
    say("golden", mean=mean(before), sd=stdev(before), limit=3 * stdev(before), after=mean(after),
        shift=mean(after) - mean(before), pct=(mean(after) - mean(before)) / 551 * 100, n_after=len(after))
    d = lab_d.drift_quiet()
    fixed = lab_d.corrected(good, d)
    n_after = sum(r["seq"] >= 2400 for r in good)
    say("suspect", certain=n_after, gap=sum(2300 <= r["seq"] < 2400 for r in good),
        if_stopped=sum(2300 <= r["seq"] < 2400 for r in good))
    cls = lambda p: int(p // 5 * 5)
    sh = mean(after) - mean(before)
    se = stdev(before) * math.sqrt(1 / len(before) + 1 / len(after))
    count = lambda d_w: sum(cls(r["p"]) != cls(r["p"] / (1 + d_w / mean(before))) for r in good if r["seq"] >= 2400 and r["p"] > 400)
    say("drift range", se=se, two_se=2 * se, low=count(sh - 2 * se), mid=count(sh), high=count(sh + 2 * se))
    moved = [(a, b) for a, b in zip(good, fixed) if a["p"] > 400 and cls(a["p"]) != cls(b["p"])]
    say("labels", moved=len(moved), share=len(moved) / n_after, rule=(mean(after) - mean(before)) / 5)
    say("below label", as_flashed=sum(550 > r["p"] for r in good), corrected=sum(550 > r["p"] for r in fixed))
    say("plant drift", kw=(mean(after) - mean(before)) / 551 * N_PLANT * .55, ku=(mean(after) - mean(before)) / 551
        * PV_GWH * PRICE * ANN)
    ps = [r["p"] for r in fixed]
    med = median(ps)
    mad = median(abs(x - med) for x in ps)
    say("robust", median=med, mad=mad, sigma=mad / .6745, low=med - 3.5 * mad / .6745, high=med + 3.5 * mad / .6745,
        mean=mean(ps), sd=stdev(ps), z_low=(mean(ps) - 538) / stdev(ps), z_rob=.6745 * (538 - med) / mad)
    flags = fab.flag_outliers(ps)
    held = [k for k in flags if good[k]["seq"] < 2300]
    say("L-17 counts", bad_rows=len(problems), no_reading=3000 - len(good), certain=n_after, between=100, other_flags=len(held), refl=n_after + 100,
        chain=2 * se)
    say("flags", n=len(flags), chance=2 * (1 - qa.phi(3.5)) * len(ps), low_sum=sum(med - ps[k] for k in flags if ps[k] < med))
    whole = [p for p in ps if p > 400]
    say("lot mean", corrected=mean(ps), raw=mean(r["p"] for r in good), sd=stdev(whole), whole=mean(whole))
    rows = [(r["seq"], round(r["p"], 1)) for r in good if 535 < r["p"] < 570]
    csv("ch41-r-flash.csv", "seq,p", rows[::4])
    csv("ch41-r-golden.csv", "seq,p", golden)
    return dict(fixed=fixed)


def parallel_loss(base, d: float, n: int = 210) -> float:
    """Loss when the weak string shares one tracker with n - 1 sound strings:
    all strings have one voltage, their currents add."""
    import numpy as np
    weak = pvcell.SDM(base.i_l * (1 - d), base.i_0, base.a, base.r_s, base.r_sh)
    i = np.linspace(0.0, base.isc, 6000)
    vw = np.where(i < weak.isc, np.maximum(weak.v(np.minimum(i, weak.isc)), -1.5), -1.5)
    v_str = 25 * base.v(i) + vw                       # falls with i
    volt = np.linspace(26 * 38.0, 26 * 44.0, 6001)
    i_weak = np.interp(volt, v_str[::-1], i[::-1])
    p = volt * ((n - 1) * base.i(volt / 26) + i_weak)
    return float(n * 26 * base.mpp()[2] - p.max())


def modules_in_string() -> None:
    """26 modules in series; module 1 carries less current by a share d. The
    string may run at its current or push it into bypass (three diodes)."""
    base = pvcell.fit(DS)
    import numpy as np
    p0 = base.mpp()[2]
    rows, curves = [], {}
    for d in (0, .01, .02, .03, .04, .05, .07, .10, .15, .20, .30, .50, .80):
        weak = pvcell.SDM(base.i_l * (1 - d), base.i_0, base.a, base.r_s, base.r_sh)
        i = np.linspace(.2, 13.9, 6000)
        vs = base.v(i)
        vw = np.where(i < weak.isc, np.maximum(weak.v(np.minimum(i, weak.isc)), -1.5), -1.5)
        p = float(((25 * vs + vw) * i).max())
        own = weak.mpp()[2]
        par = parallel_loss(base, d)
        curves[d] = ((25 * vs + vw) * i / 1000, i)
        rows.append((d, 26 * p0 - p, p0 - own, 26 * p0 - p - (p0 - own), par, parallel_loss(base, d, 20)))
    # cells: 24 half cells of one sub-string, one of them weak, no diode of its own
    cells = {}
    for d in (.02, .05, .10, .20):
        sub = lab_d.cell_string([1.0] * 23 + [1 - d])
        sound = lab_d.cell_string([1.0] * 24)
        full = fab.cells_pmax(sound)
        alone = sum(c.mpp()[1] for c in sound)
        cells[d] = ((1 - fab.cells_pmax(sub) / full) * 100, (alone - sum(c.mpp()[1] for c in sub)) / alone * 100)
    for d, tot, own, extra, par, par20 in rows:
        say(f"string weak {d}", total_w=tot, own_w=own, extra_w=extra, share=tot / (26 * p0) * 100, with_20=par20, with_210=par,
            share_210=par / (26 * p0) * 100)
    for d, (tot, own) in cells.items():
        say(f"cells weak {d}", total_pct=tot, own_pct=own, extra_pct=tot - own)
    csv("ch41-r-weak.csv", "d,total,own,plant", [(round(100 * a, 1), round(b, 1), round(c, 1), round(e, 1)) for a, b, c, _, e, _ in rows])
    pts = []
    for amp in [x / 100 for x in range(900, 1396, 3)]:
        pts.append((amp, *(round(float(np.interp(amp, curves[d][1], curves[d][0])), 3) for d in (0, .01, .07, .15))))
    csv("ch41-r-curve.csv", "i,d0,d1,d7,d15", pts)
    for d in (0, .01, .07, .15):
        k = int(curves[d][0].argmax())
        say(f"curve {d}", amp=float(curves[d][1][k]), kw=float(curves[d][0][k]))
    for s in (.2, .3, .7, 2, 3):
        say(f"spread {s}", loss=11.25 * (s / 100) ** 2 * 100, string_w=11.25 * (s / 100) ** 2 * 26 * 550,
            plant_mwh=11.25 * (s / 100) ** 2 * PV_GWH * 1000)
    v = np.linspace(26 * 38.0, 26 * 44.0, 6001)
    i = np.linspace(0, base.isc, 6000)
    short = np.interp(v, ((25 + 2 / 3) * base.v(i))[::-1], i[::-1])       # one diode shorted, third gone
    both = v * (209 * base.i(v / 26) + short)
    lost = float(210 * 26 * p0 - both.max())
    say("third", watt=550 / 3, plant_share=550 / 3 / 14300 * 100, with_210=lost, share_210=lost / (26 * p0) * 100)


def claim() -> None:
    lab, s = .8, 4.6 / 550.5 * 100                     # chapter 10: laboratory and spread of 12
    for n in (12, 48, 100, 1000):
        say(f"mean of {n}", u=math.sqrt(lab ** 2 + s ** 2 / n), U_w=2 * math.sqrt(lab ** 2 + s ** 2 / n) * 5.5)
    # after ten years: loss since delivery, two laboratories against kept control modules
    s10, two, rel = 1.0, math.sqrt(2) * .8, .3
    rows = []
    for n in (5, 20, 100):
        say(f"claim {n}", absolute=2 * math.sqrt(two ** 2 + s10 ** 2 / n), relative=2 * math.sqrt(rel ** 2 + s10 ** 2 / n))
    for n in range(2, 101, 2):
        rows.append((n, round(2 * math.sqrt(two ** 2 + s10 ** 2 / n), 3), round(2 * math.sqrt(rel ** 2 + s10 ** 2 / n), 3)))
    csv("ch41-r-claim.csv", "n,absolute,relative", rows)
    say("claim two labs", u=two, U=2 * two)
    say("smallest shown 100", absolute=2.927 * math.sqrt(two ** 2 + s10 ** 2 / 100), relative=2.927 * math.sqrt(rel ** 2 + s10 ** 2 / 100))
    say("floor", y10=.98 - .0055 * 9, y25=.98 - .0055 * 24)


# ------------------------------------------------------------ E. twenty-five years
K_EV = 8.617e-5


def peck(ea: float, rh: float, tf: float = 35.0, tt: float = 85.0, rt: float = 85.0, m: float = 3.0) -> float:
    return math.exp(ea / K_EV * (1 / (tf + 273.15) - 1 / (tt + 273.15))) * (rt / rh) ** m


def cycle_years(m: float, swing: float, n: int = 200, test: float = 125.0) -> float:
    return n * (test / swing) ** m / 365


def life() -> None:
    for ea in (.5, .7, .9):
        for rh in (30, 60):
            say(f"damp {ea} {rh}", heat=math.exp(ea / K_EV * (1 / 308.15 - 1 / 358.15)), wet=(85 / rh) ** 3,
                af=peck(ea, rh), years=1000 * peck(ea, rh) / 8760)
    for m, tf in ((2, 35), (3, 35), (4, 35), (3, 45)):
        say(f"damp mid m{m} t{tf}", years=1000 * peck(.7, 45, tf, m=m) / 8760)
    span = [1000 * peck(ea, rh, tf, m=m) / 8760 for ea in (.5, .9) for rh in (30, 60) for tf in (35, 45) for m in (2, 4)]
    say("damp all", low=min(span), high=max(span))
    span = [cycle_years(m, sw) for m in (1.5, 2.5) for sw in (35, 55)]
    say("cycles all", low=min(span), high=max(span))
    say("cycles", af=(125 / 40) ** 2, years=200 * (125 / 40) ** 2 / 365)
    for n in (2, 8, 60, 299):
        say(f"no failure {n}", share=(1 - .05 ** (1 / n)) * 100)
    for x in (.003, .004, .010, .015, .020):
        say(f"lid {x}", gwh=PV_GWH * x, ku=PV_GWH * x * PRICE, pv=PV_GWH * x * PRICE * ANN)
    d = .011 * PV_GWH * PRICE * ANN
    say("lid pair", gwh=.011 * PV_GWH, pv=d, u_per_w=d * 1000 / (N_PLANT * 550), of_price=d * 1000 / (N_PLANT * 550) / .114)
    aged = sum(.011 * PV_GWH * PRICE * (1 - .005 * (y - 1)) / (1 + RATE) ** y for y in range(1, YEARS + 1))
    say("lid pair aged", pv=aged, ratio=aged / d, u_per_w=aged * 1000 / (N_PLANT * 550))
    say("annuity", a=ANN, one_watt=PV_GWH * 1000 * PRICE * ANN / N_PLANT / 550)
    say("ageing", y25_half=1 - .005 * 24, y25_warranty=.98 - .0055 * 24)


def site() -> None:
    for p in (.02, .01, .005):
        say(f"el {p}", n=math.ceil(math.log(.05) / math.log(1 - p)))
    say("pallet", none_01=qa.p_accept(31, 1, .005), rough=1 - qa.p_accept(31, 1, .08))
    for v in (49.90, 50.42):
        say(f"cold {v}", s26=26 * v * 1.108, s27=27 * v * 1.108)
    for r in (.25, 1.5, 10):
        say(f"joint {r}", watt=13.11 ** 2 * r * 1e-3, kelvin=13.11 ** 2 * r * 1e-3 * 25)
    say("clamps", outside=20, of=200, crew=19)
    say("loop", near=2e-7 * 67.8 / 50 * 1e10, small=2e-7 * .175 / 50 * 1e10, ratio=67.8 / .175)


# ------------------------------------------------------------ project sheet MA-001
GOLD2 = [551.2, 550.8, 551.1, 550.9, 551.3, 549.4, 549.2, 549.5]      # every 100 modules
LAB2 = [546.9, 549.8, 552.1, 544.6, 550.7, 548.3, 551.5, 547.2, 545.9, 549.1, 553.0, 548.8]
FAC2 = 551.8


def project() -> None:
    b = GOLD2[:5]
    say("ma golden", mean=mean(b), sd=stdev(b), first=GOLD2.index(549.4) * 100, after=mean(GOLD2[5:]),
        shift=mean(GOLD2[5:]) - mean(b), pct=(mean(GOLD2[5:]) - mean(b)) / 551 * 100)
    m, s = mean(LAB2), stdev(LAB2)
    U = 2 * math.sqrt((.008 * m) ** 2 + s * s / 12)
    say("ma lab", mean=m, sd=s, sem=s / math.sqrt(12), U=U, low=m - U, high=m + U, diff=m - 550,
        diff_pct=(m - 550) / 550 * 100)
    say("ma el", p2=1 - qa.p_accept(31, 1, .005), p_all=1 - qa.p_accept(31, 1, .005) ** 5)
    say("ma lid", ku=(.012 - .005) * PV_GWH * PRICE * ANN, per_w=(.012 - .005) * PV_GWH * PRICE * ANN * 1000 / 60.06e6)
    say("ma volt", v=fab.voc(.0422, 60e-15), base=fab.voc(.0422, 81.9e-15),
        watt=550 * (fab.voc(.0422, 60e-15) / fab.voc(.0422, 81.9e-15) - 1))
    say("ma peel", cpk=(1.61 - 1.0) / .75, ppm=(1 - qa.phi((1.61 - 1) / .25)) * 1e6)


def exercises() -> None:
    say("x area", limit=.294 * 2000, real=.215 * 2000)
    say("x doping", one_in=5e22 / 2e15, n=9.65e9 ** 2 / 2e15)
    say("x diff", um=fab.diffusion_length_um(27.0, 25e-6))
    say("x voc", v=fab.voc(.0415, 40e-15), v2=fab.voc(.0415, 120e-15))
    k = grid_k(100.0)
    s = (.002 / (2 * k)) ** (1 / 3)
    say("x grid", s_mm=s * 10, shade=.002 / s * 100, ohm=k * s * s * 100)
    say("x coat", nm=550 / (4 * 2.1))
    say("x ingot", g=1 - 1 / 5, at=1 / (1 - .8))
    say("x silicon", g=331.2 * 175e-4 * 2.33, per_w=331.2 * 175e-4 * 2.33 * 72 / 580)
    say("x chain", u=math.sqrt(.4 ** 2 + .5 ** 2 + .6 ** 2 + .7 ** 2))
    say("x mismatch", pct=11.25 * .015 ** 2 * 100, w=11.25 * .015 ** 2 * 26 * 550)
    say("x cpk", cpk=(1.9 - 1) / (3 * .2))
    vals = [552, 551, 553, 550, 552, 554, 541, 551, 553]
    m = median(vals)
    say("x robust", median=m, mad=median(abs(v - m) for v in vals), z=.6745 * (541 - m) / median(abs(v - m) for v in vals))
    say("x peck", heat=peck(.6, 85, 50), wet=(85 / 40) ** 3, af=peck(.6, 40, 50), years=1000 * peck(.6, 40, 50) / 8760)
    say("x cycle", af=(125 / 50) ** 2, years=200 * 6.25 / 365)
    say("x clamp", mm=.2071 * 1800, ratio=1 / 8 / (.2071 ** 2 / 2))
    say("x sample", n=math.ceil(math.log(.05) / math.log(.97)), n2=(1 - .05 ** (1 / 60)) * 100)
    say("x lid", ku=.006 * PV_GWH * PRICE * ANN)
    say("x takt", a_day=20 * 3600 / 36 * .8 * .98, days=N_PLANT / (20 * 3600 / 36 * .8 * .98))
    say("x box", n=30000 / 72)
    say("x drift", labels=3.0 / 5 * 400, stop=200)
    say("x rel", ab=2 * math.sqrt(1.13 ** 2 + 1.5 ** 2 / 25), rel=2 * math.sqrt(.3 ** 2 + 1.5 ** 2 / 25))
    say("x t", t=float(stats.norm.cdf(2)))


def main() -> None:
    OUT.append("# chapter 41, numbers of the rewritten lessons (teaching values; synthetic lot)")
    b = budget()
    carriers()
    voltage(b)
    grid()
    optics()
    route()
    binning()
    parts()
    line_rate()
    gel()
    chain()
    lot()
    modules_in_string()
    claim()
    life()
    site()
    project()
    exercises()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    print("\n".join(OUT))
