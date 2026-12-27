"""Chapter 43 (rewrite): every number of the lessons, plus the data of the figures.

The reviewer's preliminary design of the 63 MVA unit (A-458), the factory and
test records of T1 with planted synthetic faults (A-461 to A-463) and the PV
unit transformer in its present form: 5.5 MVA at 45 C, 1,200 m, in the sun, 6 %
(chapters 38 and 39). Prices, rates and factory data are teaching values.

Run from the project root:   python -m companion.ch43.lessons
Writes companion/ch43/expected/lessons.txt and diagrams/data/ch43-r-*.csv.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
from scipy.optimize import brentq

from companion.ch43 import examples_t, sources as src
from companion.ch43.calculator import SiteUnit
from companion.ch43.common import EXPECTED, csv
from plantp import transformer as tr, xfmrdesign as xd

OUT: list[str] = []
M, D, T, C = src.MAIN_B, src.DESIGN, src.TESTS, src.COSTS
V_HV, V_LV = 132e3 / math.sqrt(3), 33e3          # phase voltages: star, delta
I_HV, I_LV = 63e6 / (3 * V_HV), 63e6 / (3 * V_LV)  # phase currents
B0, B_SAT = 1.70, 2.03
KAPPA = 1.9                                      # peak factor of chapter 25
RHO_M = 8900.0                                   # kg/m3, copper
FF_LV, FF_HV = (I_LV * 300 / 3.5e6 / (2.05 * a) for a in (0.065, 0.110))
PV = dict(s=5.5e6, hv=33e3, lv=600.0, p0=4.1, pk=41.0, uk=6.0)   # offer U-A, ch 39
A_PV, B_PV = 6.84, 1.00
AIR, SITE = 45.0, 3.5                            # site air, C; 1 K altitude + 2.5 K sun
T1 = SiteUnit(42.2, 298.0, 57.0, 25.5)           # measured; oil 57 K, step 103.5 - 78


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, (float, np.floating)) else f"{k}={v}"
             for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------ the design on paper
def design(e_t: float = 110.0, j: float = 3.5, uk: float = 12.0, h: float | None = None,
           b: float = B0, w: float = 1.15, bf: float = 1.22) -> dict[str, float]:
    """One three-phase 63 MVA core-form design. The height is the one that gives
    the wanted impedance; copper space factors, gaps and end insulation are
    those of the reviewer's design."""
    ni = 21e6 / e_t
    core = xd.core_section(e_t, b, stacking=D["stacking"], fill=D["fill"])
    a_cu = ni / (j * 1e6)

    def shape(hh: float):
        a1, a2 = a_cu / (hh * FF_LV), a_cu / (hh * FF_HV)
        d1 = core["d"] + 2 * D["gap_core"] + a1
        return a1, a2, d1, d1 + a1 + D["a12"], d1 + a1 + 2 * D["a12"] + a2

    def ux(hh: float) -> float:
        a1, a2, _, dm, _ = shape(hh)
        return xd.ux_pct(50, ni, e_t, dm, D["a12"], a1, a2, hh)

    h = h or brentq(lambda x: ux(x) - uk, 0.65, 12)
    a1, a2, d1, dm, d2 = shape(h)
    centres = d2 + a2 + D["leg_gap"]
    m_core = xd.core_mass_kg(core["a_net"], h + D["end_ins"], centres, core["d"])
    vol = 3 * a_cu * math.pi * (d1 + d2)
    ohmic = xd.RHO_CU_75 * (j * 1e6) ** 2 * vol / 1e3
    p0, pk = m_core * w * bf / 1e3, ohmic * (1 + D["eddy_share"] + D["stray_share"])
    cost = 2.6 * m_core / 1e3 + C["copper"] * RHO_M * vol / 1e3 + C["a_kw"] * p0 + C["b_kw"] * pk
    return dict(e_t=e_t, a_net=core["a_net"], d=core["d"], h=h, a1=a1, a2=a2, d1=d1, dm=dm,
                d2=d2, centres=centres, core=m_core / 1e3, copper=RHO_M * vol / 1e3, p0=p0,
                ohmic=ohmic, pk=pk, ux=ux(h), cost=cost, tall=h + D["end_ins"] + 2 * core["d"], ni=ni)


def family() -> None:
    rows = []
    for e in (70, 80, 90, 100, 110, 120, 130, 150, 170):
        g = design(e)
        rows.append((e, *(round(g[k], 3) for k in ("core", "copper", "h", "p0", "pk", "cost"))))
        say(f"family {e}", **{k: g[k] for k in ("d", "h", "core", "copper", "p0", "pk", "cost", "tall")})
    csv("ch43-r-family.csv", "e,core,copper,h,p0,pk,cost", rows)
    say("base", **design(110, h=2.05))
    say("limb constant", k110=110 / math.sqrt(21000), k170=170 / math.sqrt(21000))
    for j in (2.0, 2.5, 3.0, 3.5, 4.0, 4.5):
        g = design(110, j)
        say(f"density {j}", copper=g["copper"], ohmic=g["ohmic"], pk=g["pk"], core=g["core"], p0=g["p0"],
            h=g["h"], cost=g["cost"], only_copper=9 * 8.376 * 3.5 / j + .88 * 287.1 * j / 3.5)
    csv("ch43-r-density.csv", "j,alone,whole", [(round(j, 2), round(9 * 8.376 * 3.5 / j + .88 * 287.1 * j / 3.5, 1),
        round(design(110, j)["cost"], 1)) for j in np.arange(1.4, 5.01, 0.1)])
    say("density optimum alone", j=3.5 * math.sqrt(9 * 8.376 / (.88 * 287.1)))


def lead_map(leads, reversing: bool = True) -> dict[int, int]:
    """Turns in circuit at tap positions -8..+8. leads[i] is the turn of the tap
    winding where lead i leaves it (nine leads). Adding, the main winding is
    joined to lead 0; a reversing switch joins it to the last lead instead."""
    last = len(leads) - 1
    out = {n: 693 + leads[n] - leads[0] for n in range(last + 1)}
    for n in range(1, last + 1):
        far = leads[last] - leads[last - n] if reversing else leads[n] - leads[0]
        out[-n] = 693 - far
    return out


def turns() -> None:
    good = lead_map([9 * i for i in range(9)])
    late = lead_map([9 * i + (2 if i == 7 else 0) for i in range(9)])
    for n in sorted(good):
        want = 693 * (1 + n * .0125)
        if good[n] != late[n] or n in (-7, 0):
            say(f"lead 7 two turns late, tap {1.25 * n:+.2f}", good=good[n], late=late[n], design=100 * (good[n] / want - 1),
                error=100 * (late[n] / want - 1), read=100 * (late[n] / want - 1) + .04)
    for e in (100, 105, 120):
        nl = round(33e3 / e)
        nh = round(132e3 / math.sqrt(3) / (33e3 / nl))
        for st in (8, 9, 10):
            low, high = 100 * ((nh - 8 * st) / (.9 * nh) - 1), 100 * ((nh + 8 * st) / (1.1 * nh) - 1)
            if max(abs(low), abs(high)) < 1:
                say(f"taps at {e} V, {st} turns", nl=nl, nh=nh, low=low, high=high)
    say("turns", lv=V_LV / 110, hv=V_HV / 110, step=0.0125 * 693, i_hv=I_HV, i_lv=I_LV, i_line=63e6 / math.sqrt(3) / 33e3)
    for n in (8, 9):
        tab = xd.tap_table(693, 1.25, 8, n)
        worst = max(tab, key=lambda r: abs(r[2]))
        say(f"tap step {n}", worst=worst[2], at=worst[0], low=tab[0][2], high=tab[-1][2])
        if n == 9:
            csv("ch43-r-taps.csv", "tap,design", [(a, round(c, 3)) for a, _, c in tab])
    for p, e in T["ratio_err_pct"].items():
        n = 693 + round(p / 1.25) * 9
        d = 100 * (n / (693 * (1 + p / 100)) - 1)
        say(f"ratio T1 {p}", turns=n, design=d, measured=e, diff=e - d)
    say("ratio extra", turns=(0.62 - 0.31 - 0.04) / 100 * 756, whole_step=100 * 9 / 756,
        two=100 * 2 / 756)
    csv("ch43-r-tapst1.csv", "tap,err", list(T["ratio_err_pct"].items()))
    say("step volts", good=9 * 110, long=11 * 110, short=7 * 110, kva=9 * 110 * I_HV / 1e3, kva120=1.2 * 9 * 110 * I_HV / 1e3)


def core() -> None:
    for n in (1, 2, 3, 5, 7, 9, 13):
        f, y = xd.stepped_fill(n)
        say(f"steps {n}", fill=f, half_heights="/".join(f"{v:.3f}" for v in y))
    f9, y9 = xd.stepped_fill(9)
    say("widths 9", mm="/".join(f"{1000 * .638 * math.sqrt(1 - v * v):.0f}" for v in y9))
    say("core", net=110 / (222 * 1.7), gross=110 / (222 * 1.7) / .97, d=design()["d"])
    g = design(110, h=2.05)
    for name, s in src.STEELS.items():
        p = g["core"] * s["w"] * s["bf"]
        say(f"steel {name}", p0=p, gain=(g["p0"] - p) * 6.84, extra=(s["price"] - 2.6) * g["core"])
    say("two cores", a=29.76 * 1.15 * 1.22, b=40.6 * .90 * 1.15, light_c25=34.8)
    say("sheet", eddy27=(math.pi * 50 * 1.7 * .27e-3) ** 2 / (6 * .48e-6 * 7650),
        eddy23=(math.pi * 50 * 1.7 * .23e-3) ** 2 / (6 * .48e-6 * 7650))
    say("sheets", count=.638 * .948 / .27e-3 * .97)
    for burr in (0, 10, 20, 40):
        k = 270 / (270 + 4 + 0.5 * burr) if burr else 270 / 274
        say(f"burr {burr}", k=k, b=1.7 * .97 / k, p0=design(110, h=2.05)["p0"] * .97 / k)
    # air in the joints
    path = 2 * (2.05 + .35 + g["centres"])
    for name, gap in (("step lap", .03e-3), ("single lap", .15e-3)):
        at = 25 * path + 2 * 1.7 / xd.MU0 * gap
        say(f"joint {name}", path=path, steel=25 * path, air=2 * 1.7 / xd.MU0 * gap, i0=100 * at / (math.sqrt(2) * 300 * I_LV))
    say("core earthed twice", amp=1.5 / 2e-3, kw=1.5 ** 2 / 2e-3 / 1e3)


# ------------------------------------------------------------ leakage field
def field_2d(wins, ni: float, height: float = 2.40, x_max: float = 1.2, n_max: int = 300):
    """Leakage field of two concentric windings, plane model: core at x = 0 and
    yokes at z = 0 and z = height of infinite permeability. wins holds
    (x0, x1, z0, z1, sign). Returns energy per metre and, for each winding, the
    axial force per metre and the largest compression inside it."""
    k = np.arange(1, n_max + 1) * math.pi / height
    xs = np.linspace(0, x_max, 1201)
    a = np.zeros((n_max, xs.size))
    for x0, x1, z0, z1, s in wins:
        j = s * ni / ((x1 - x0) * (z1 - z0))
        q = xd.MU0 * 2 * j / (height * k) * (np.sin(k * z1) - np.sin(k * z0))
        xp = np.linspace(x0, x1, 41)
        wt = np.full(41, (x1 - x0) / 40)
        wt[[0, -1]] /= 2
        for p, w in zip(xp, wt):
            a += (q * w / (2 * k))[:, None] * (np.exp(-k[:, None] * abs(xs - p)) + np.exp(-k[:, None] * (xs + p)))
    # the uniform part (n = 0): the field of an endless coil with the same turns
    a1, a12, a2 = wins[0][1] - wins[0][0], wins[1][0] - wins[0][1], wins[1][1] - wins[1][0]
    energy, forces = (xd.MU0 * ni / height) ** 2 / (2 * xd.MU0) * height * (a12 + (a1 + a2) / 3), []
    for x0, x1, z0, z1, s in wins:
        j = s * ni / ((x1 - x0) * (z1 - z0))
        an = a[:, (xs >= x0) & (xs <= x1)].mean(axis=1)
        energy += 0.5 * j * (x1 - x0) * float(np.sum(an * (np.sin(k * z1) - np.sin(k * z0)) / k))
        z = np.linspace(z0, z1, 1501)
        f = -j * (x1 - x0) * (an[:, None] * k[:, None] * np.sin(k[:, None] * z)).sum(0)
        cum = np.concatenate([[0.0], np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(z))])
        forces.append((float(cum[-1]), float(cum.max())))
    return energy, forces


def windings(offset: float = 0.0, h_lv: float = 2.05, h_hv: float = 2.05):
    """LV and HV rectangles in the 2.40 m window; offset moves the HV up."""
    z = (2.40 - h_lv) / 2
    zh = (2.40 - h_hv) / 2 + offset
    return [(.025, .090, z, z + h_lv, 1), (.165, .275, zh, zh + h_hv, -1)]


def leakage() -> None:
    g = design(110, h=2.05)
    say("ux", base=g["ux"], ka=1 - .25 / (math.pi * 2.05), plain=g["ux"] / (1 - .25 / (math.pi * 2.05)))
    for name, kw in (("gap +10", dict(a12=.085)), ("gap -10", dict(a12=.065)), ("height +50", dict(h=2.10)),
                     ("height -50", dict(h=2.00)), ("gap +6", dict(a12=.081)), ("gap +9", dict(a12=.084))):
        a12, h = kw.get("a12", .075), kw.get("h", 2.05)
        dm = g["dm"] + (a12 - .075)
        say(f"ux {name}", u=xd.ux_pct(50, 300 * I_LV, 110.0, dm, a12, .065, .110, h))
    e, _ = field_2d(windings(), g["ni"])
    # W (per metre, one limb, rms At) -> x = 2 w W pi Dm / I^2 ; u = I x / V
    say("ux 2d", u=100 * 2 * math.pi * 50 * 2 * e * math.pi * g["dm"] / 21e6)
    say("gap field", rms=xd.MU0 * g["ni"] / 2.05, peak=math.sqrt(2) * xd.MU0 * g["ni"] / 2.05)
    b = math.sqrt(2) * xd.MU0 * g["ni"] / 2.05
    for t in (1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 5.0, 10.0):
        say(f"strand {t}", pct=100 * xd.eddy_ratio(50, b, t / 1e3, 3.5e6))
    csv("ch43-r-strand.csv", "t,p", [(round(t, 2), round(100 * xd.eddy_ratio(50, b, t / 1e3, 3.5e6), 3)) for t in np.arange(0, 5.01, .1)])
    say("disc", strands=11 * 6 * 1.2, j=I_HV / (11 * 6 * 1.2), discs=693 / 12, build=12 * 8.8)
    say("losses", r_lv=xd.resistance_ohm(300, g["d1"], I_LV / 3.5), r_hv=xd.resistance_ohm(693, g["d2"], I_HV / 3.5),
        ohmic=g["ohmic"], eddy=.06 * g["ohmic"], stray=.12 * g["ohmic"], pk=g["pk"], best=math.sqrt(g["p0"] / g["pk"]),
        k_half=100 * tr.efficiency(.38, 63_000, .95, g["p0"], g["pk"]), k_one=100 * tr.efficiency(1, 63_000, .95, g["p0"], g["pk"]))
    say("shunts", without=.12 * 243.3, saved=.06 * 243.3, money=.06 * 243.3 * .88)


def size() -> None:
    """From ampere-turns to tonnes: our unit, then a complete 10 MVA design."""
    g = design(110, h=2.05)
    a = g["ni"] / 3.5
    say("size", copper_mm2=a, share_lv=a / (65 * 2050), share_hv=a / (110 * 2050), d1=g["d1"], dm=g["dm"], d2=g["d2"],
        copper=3 * a * 1e-6 * math.pi * (g["d1"] + g["d2"]) * RHO_M / 1e3, window=2.05 + D["end_ins"], centres=g["centres"],
        yoke=2 * g["centres"] + g["d"], steel_m=3 * 2.40 + 2 * (2 * g["centres"] + g["d"]), core=g["core"])
    say("start volts", k63=110 / math.sqrt(63000), k40=95.1 / math.sqrt(40000))
    for h in (1.0, 1.1):
        say(f"small h={h}", **small(h))


def small(h: float, s: float = 10e6, hv: float = 33e3, lv: float = 11e3 / math.sqrt(3), n_lv: int = 144, j: float = 3.0,
          f1: float = .41, f2: float = .40, tube: float = .020, a12: float = .035, end: float = .15) -> dict[str, float]:
    """10 MVA, 33/11 kV Dyn, 8 %: the example worked by hand in the book."""
    e = lv / n_lv
    n_hv = round(hv / e)
    ni = s / 3 / e
    c = xd.core_section(e, B0, stacking=D["stacking"], fill=D["fill"])
    a = ni / (j * 1e6)
    a1, a2 = a / (h * f1), a / (h * f2)
    d1 = c["d"] + 2 * tube + a1
    dm, d2 = d1 + a1 + a12, d1 + a1 + 2 * a12 + a2
    centres = d2 + a2 + .03
    core = xd.core_mass_kg(c["a_net"], h + end, centres, c["d"]) / 1e3
    copper = 3 * a * math.pi * (d1 + d2) * RHO_M / 1e3
    return dict(e=e, n_hv=n_hv, a_net=c["a_net"], d=c["d"], ni=ni, a_mm2=a * 1e6, a1=a1, a2=a2, d1=d1, dm=dm, d2=d2,
                kr=1 - (a1 + a12 + a2) / (math.pi * h), width=a12 + (a1 + a2) / 3, u=xd.ux_pct(50, ni, e, dm, a12, a1, a2, h),
                centres=centres, core=core, copper=copper, p0=core * 1.15 * 1.22,
                ohmic=xd.RHO_CU_75 * (j * 1e6) ** 2 / RHO_M * copper, pk=1.18 * xd.RHO_CU_75 * (j * 1e6) ** 2 / RHO_M * copper)


def insulation() -> None:
    e0, _ = xd.field_in_gap(100, 75, 0)
    e1, p1 = xd.field_in_gap(100, 66, 9)
    say("gap", bare=e0, oil=e1, board=p1, strength75=2.43, strength16=4.25, m0=2.43 / e0, m1=4.25 / e1, exponent=math.log(4.25 / 2.43) / math.log(75 / 16.5))
    r0, r1 = 20.0, 80.0
    say("bushing", bare=76.2 / (r0 * math.log(r1 / r0)), mean=76.2 / (r1 - r0), outer=76.2 / (r1 * math.log(r1 / r0)))
    csv("ch43-r-bushing.csv", "r,bare,graded", [(r, round(76.2 / (r * math.log(4)), 3), round(76.2 / 60, 3)) for r in range(20, 81, 2)])
    say("layers", n=1 / (1 - 448 / 470))
    say("void", e=4.0 * 4.4)
    say("creep", straight=100 / 4.0, along=100 / 1.0)


def forces() -> None:
    ni = 21e6 / 110 / .12 * math.sqrt(2) * KAPPA
    g = design(110, h=2.05)
    b = xd.MU0 * ni / 2.05
    hv = xd.hoop_stress_mpa(ni, 2.05, g["d2"], 693, I_HV / 3.5)
    lv = xd.hoop_stress_mpa(ni, 2.05, g["d1"], 300, I_LV / 3.5)
    say("sc", i_hv=I_HV / .12, i_lv=I_LV / .12, ni=ni / 1e6, b=b, p=b * b / 2 / xd.MU0 / 1e6, hoop_hv=hv, hoop_lv=lv, d1=g["d1"], d2=g["d2"])
    span = math.pi * g["d1"] / 24
    for t in (1.2, 1.5, 2.5, 10.0):
        say(f"buckling {t}", free=xd.buckling_free_mpa(110e9, t / 1e3, g["d1"]), span=span,
            held=xd.buckling_supported_mpa(110e9, t / 1e3, span))
    say("impedance 12.6", ratio=(12 / 12.6) ** 2)
    say("grid 1500", ratio=(.12 / (.12 + 63 / 1500)) ** 2)
    turn = math.pi * g["dm"]
    for off in (0, 1.0, 5.5, 11.0, 18.0, 20.0):
        _, f = field_2d(windings(off / 1e3), ni)
        say(f"axial {off}", lv=f[0][0] * turn / 1e3, hv=f[1][0] * turn / 1e3, squeeze_lv=f[0][1] * turn / 1e3, squeeze_hv=f[1][1] * turn / 1e3)
    _, f = field_2d([(.025, .090, .174, 2.226, 1), (.165, .275, .174, 2.215, -1)], ni)
    say("axial T1", lv=f[0][0] * turn / 1e3, hv=f[1][0] * turn / 1e3)
    est = xd.MU0 * ni ** 2 * turn * .0055 / 2.05 / 1e3
    say("axial estimate", kn=est, b_r=xd.MU0 * ni * .0055 / 2.05)
    for s in (0, .5, 1, 2, 2.5, 8 / 3):
        say(f"clamp {s:.3g}", left=2.0 - .25 * 3 * s)
    j = 3.5 / .12
    say("thermal", j=j, dt=.0211e-6 * (j * 1e6) ** 2 * 2 / 3.45e6, dt8=.0211e-6 * (3.5e6 / .08) ** 2 * 2 / 3.45e6)
    for name, ad in (("along", 3), ("across", 1), ("vertical", 2)):
        say(f"bracing {name}", mn=45.1 * 9.81 * ad / 1e3)
    say("proof", none=.05 * 3500, review=30 + .05 * .3 * 3500, test=220.0, p_review=30 / (.7 * 3500), p_test=190 / (.3 * 3500),
        fault=30 / (.7 * .05 * 3500))
    base, _ = field_2d(windings(), 190909)
    low, _ = field_2d([(.025, .090, .174, 2.226, 1), (.165, .275, .174, 2.215, -1)], 190909)
    say("HV 11 mm short", u=12.02 * low / base)


# ------------------------------------------------------------ heat and flux
def heat() -> None:
    p_onan, p_onaf = 42 + 290 * (50 / 63) ** 2, 332.0
    say("oil flow", onan=p_onan, kg=p_onan / (1.9 * 20), litre=p_onan / (1.9 * 20) / .870, onaf=p_onaf / (1.9 * 20),
        drive_pa=870 * 7.5e-4 * 20 * 9.81 * 2)
    limit = tr.hot_spot(1.0, 40.0)

    def allowed(extra: float) -> float:
        return brentq(lambda k: tr.hot_spot(k, 40 + extra) - limit, .4, 1.2)

    sun = 52 * (((49.5 + 3.0) / 49.5) ** .8 - 1)
    for name, ex in (("45", 5.0), ("45 1200", 6.0), ("45 1200 sun", 6.0 + sun)):
        say(f"PV plate {name}", k=allowed(ex), plate=5.5 / allowed(ex))
    # T1 on the site: measured rises
    fit = xd.cooling_curve(T["cool_t_min"], T["cool_r_hv"])
    say("T1 hot spot", h=(103.5 - 78) / 20.5, rise=57 + 25.5, site=T1.hot_spot(1, AIR), factor=fit["r0"])
    from companion.ch25.lessons import hourly_loads
    from plantp import datapack
    air = datapack.load_hourly()["t_air_c"].to_numpy(float)
    loads = hourly_loads()
    for name, a, b in (("T1", 57.0, 25.5), ("on the guarantee", 60.0, 1.3 * 17), ("chapter 25", 52.0, 26.0)):
        for site in (1.0, SITE):
            u = SiteUnit(42.2, 298.0, a, b, site)
            say(f"site {name} +{site}", full=u.hot_spot(1, AIR), k=u.allowed(AIR), mva=63 * u.allowed(AIR))
    for t in (20, 25, 30, 35, 40, 45):
        say(f"allowed at {t}", k=T1.allowed(t), mva=63 * T1.allowed(t))
    csv("ch43-r-limit.csv", "t,mva", [(t, round(63 * T1.allowed(t), 2)) for t in range(10, 47, 2)])
    for tag, k in loads.items():
        hs = np.array([T1.hot_spot(x, t) for x, t in zip(k, air)])
        say(f"year {tag}", kmax=k.max(), hs=hs.max(), over118=int((hs > 118).sum()))
    k1, mw, plate = loads["one left"], 63 * .916, limit_k()
    for site in (1.0, SITE):
        u = SiteUnit(42.2, 298.0, 57.0, 25.5, site)
        fixed, moving = mw * u.cut(k1, air, u.allowed(AIR)), mw * u.cut(k1, air)
        say(f"one unit +{site}", fixed=fixed, fixed_ku=.07 * fixed, moving=moving, moving_ku=.07 * moving,
            hours=int(sum(x > u.allowed(t) for x, t in zip(k1, air))))
    say("cap 62.0", mwh=mw * T1.cut(k1, air, plate), ku=.07 * mw * T1.cut(k1, air, plate), hours=int((k1 > plate).sum()))
    say("three hours", moving=T1.cut([.6, 1, 1], [45, 30, 45]), fixed=T1.cut([.6, 1, 1], [45, 30, 45], T1.allowed(45)),
        hs=T1.hot_spot(.6, 45), hs30=T1.hot_spot(1, 30), loss=sum(T1.loss(k) for k in (.6, 1, 1)))


def limit_k() -> float:
    """Load that keeps the mean winding rise of T1 at 65 K."""
    def rise(k: float) -> float:
        return 46 * ((42.2 + 298 * k * k) / 340.2) ** .8 + 20.5 * k ** 1.6
    return brentq(lambda k: rise(k) - 65, .5, 1.2)


def flux_states() -> None:
    say("limit k", k=limit_k(), mva=63 * limit_k())
    law = lambda b: math.exp(8 * (b - B0))
    for name, u in (("rated", 1.0), ("target 1.04", 1.04), ("target 1.05", 1.05), ("ten per cent", 1.10),
                    ("return, 33 kV bus", 1.151), ("old 1.10/0.95", 1.10 / .95)):
        say(f"main {name}", b=B0 * u, mag=law(B0 * u), i0=.20 * law(B0 * u), left=100 * (B_SAT / (B0 * u) - 1))
    for tap in (-10, -8.75, 0, 10):
        n = 693 + round(tap / 1.25) * 9
        for u in (1.0, 1.05, 1.10):
            say(f"energise {tap} at {u}", n=n, b=B0 * u * 693 / n)
    for b in (1.50, 1.55, 1.60, 1.65, 1.70):
        say(f"PV B={b}", at104=1.04 * b, at118=1.18 * b, left=100 * (B_SAT / (1.18 * b) - 1), mag=law(1.18 * b) / law(b))
    say("PV most B", b=B_SAT / 1.18, with_5=B_SAT / 1.18 / 1.05)
    csv("ch43-r-flux.csv", "u,main,pv", [(round(u, 3), round(1.7 * u, 4), round(1.6 * u, 4)) for u in np.arange(1.0, 1.2001, .01)])


# ------------------------------------------------------------ PV unit
def pv_design(b: float = 1.60, j: float | None = None, n_lv: int = 16, a12: float = .022, w: float = 1.15,
              bf: float = 1.22, uk: float = 6.0) -> dict[str, float]:
    e_t = PV["lv"] / math.sqrt(3) / n_lv
    i_lv = PV["s"] / (math.sqrt(3) * PV["lv"])
    ni = n_lv * i_lv
    c = xd.core_section(e_t, b, fill=.93)

    def geo(h: float, jj: float):
        a_cu = ni / (jj * 1e6)
        a1, a2 = a_cu / (h * .65), a_cu / (h * .40)
        d1 = c["d"] + .02 + a1
        return a_cu, a1, a2, d1, d1 + a1 + a12, d1 + a1 + 2 * a12 + a2

    def solve(jj: float):
        f = lambda h: xd.ux_pct(50, ni, e_t, geo(h, jj)[4], a12, *geo(h, jj)[1:3], h) - uk
        low = 6.0                              # the taller of the two heights that fit
        while f(low) < 0 and low > .3:
            low -= .02
        h = brentq(f, low, 6)
        a_cu, a1, a2, d1, dm, d2 = geo(h, jj)
        vol = 3 * a_cu * math.pi * (d1 + d2)
        return h, a1, a2, d1, dm, d2, vol, xd.RHO_CU_75 * (jj * 1e6) ** 2 * vol / 1e3 * 1.15

    j = j or brentq(lambda jj: solve(jj)[-1] - PV["pk"], 1.0, 6.0)
    h, a1, a2, d1, dm, d2, vol, pk = solve(j)
    m = xd.core_mass_kg(c["a_net"], h + .10, d2 + a2 + .03, c["d"])
    return dict(e_t=e_t, i_lv=i_lv, j=j, d=c["d"], a_net=c["a_net"], h=h, a1=a1, a2=a2, dm=dm, core=m / 1e3,
                copper=RHO_M * vol / 1e3, p0=m * (b / 1.7) ** 2 * w * bf / 1e3, p0_good=m * (b / 1.7) ** 2 * .9 * 1.12 / 1e3, pk=pk)


def pv_unit() -> None:
    for n in (14, 15, 16, 17, 18):
        e = 600 / math.sqrt(3) / n
        say(f"PV turns {n}", e_t=e, hv=33e3 / e, whole=round(33e3 / e), err=100 * (round(33e3 / e) * e / 33e3 - 1), a_net=e / 222 / 1.6)
    for b in (1.55, 1.60, 1.70):
        say(f"PV design {b}", **pv_design(b))
    say("PV tap", step=.025 * 1524, whole=38, err=100 * ((1524 + 76) / (1524 * 1.05) - 1))
    i = PV["s"] / (math.sqrt(3) * 600)
    say("PV dc", i=i, amp=.005 * i, at=.005 * i * 16, mag=25 * 3.2 + 2 * 1.7 / xd.MU0 * .03e-3, ratio=.005 * i * 16 / (25 * 3.2 + 2 * 1.7 / xd.MU0 * .03e-3))
    dp0, dpk = 4.31 - 4.10, 42.9 - 41.0
    say("PV no 3", noload=dp0 * 6.84, load=dpk * 1.0, all=dp0 * 6.84 + dpk, ten=10 * (dp0 * 6.84 + dpk),
        p0_pct=100 * dp0 / 4.1, pk_pct=100 * dpk / 41, total=100 * (dp0 + dpk) / 45.1)


# ------------------------------------------------------------ mass and cost
def mass() -> None:
    g = design(110, h=2.05)
    tank_down = 29.8 + 8.4 + 6.0 + 16.0 + 2.0
    say("mass", core=g["core"], copper=g["copper"], shipped=tank_down, full=tank_down + 19.4 + 3.6,
        weighed=45.1 + 15.6 + 2.0, active=29.8 + 8.4 + 6.0, margin=72 - 62.7)
    say("copper of ch 25", at3=RHO_M * 264e3 / (.0211e-6 * 9e12) / 1e3, at35=RHO_M * 264e3 / (.0211e-6 * 12.25e12) / 1e3)
    base = g["cost"]
    p0, pk = 6.84 * g["p0"], .88 * g["pk"]
    say("money", all=base, steel=2.6 * g["core"], copper=9 * g["copper"], p0=p0, pk=pk, one10_p0=.1 * p0, one10_pk=.1 * pk)
    say("offer", all=1700 + 6.84 * 42 + .88 * 290, tested=1700 + 6.84 * 42.2 + .88 * 298, cut=.2 * 6.84 + 8 * .88)


# ------------------------------------------------------------ factory
def factory() -> None:
    acts, done = examples_t.ACTS, {}
    for a, (weeks, before) in acts.items():
        done[a] = weeks + max((done[b] for b in before), default=0)
    say("schedule", **{a.replace(" ", "_").replace(",", ""): v for a, v in done.items()})
    for t in (0, 20, 40, 60, 80):
        sat = xd.water_solubility_ppm(t)
        say(f"water {t}", sat=sat, rs18=100 * 18 / sat, rs10=100 * 10 / sat)
    csv("ch43-r-water.csv", "t,s", [(t, round(xd.water_solubility_ppm(t), 1)) for t in range(0, 91, 5)])
    say("water in oil", kg=18e-6 * 19.4e3, paper=.005 * 8000)
    q = lambda h: 27 * math.exp(-h * math.log(27 / .3) / 102)
    say("drying law", tau=102 / math.log(90), removed=27 * 102 / math.log(90), at48=q(48), at60=q(60),
        left48=q(48) * 102 / math.log(90), left102=.3 * 102 / math.log(90))
    csv("ch43-r-drying.csv", "h,q", [(h, round(q(h), 2)) for h in range(0, 121, 4)])
    r_ph = .0824
    for r in (2e-6, 50e-6):
        say(f"lead joint {r * 1e6:.0f}", w=I_LV ** 2 * r, pct=100 * r / r_ph)
    ab = 2 / 3
    say("delta", ab=ab, high=100 * ((1.02 * 2 / 3.02) * 3 / 2 - 1), others=100 * ((1 * 2.02 / 3.02) * 3 / 2 - 1),
        spread=100 * ((1.02 * 2) / (2.02) - 1))
    say("settle", tau=60 / 2.53, one=60 / 2.53 * math.log(100) / 60, tenth=60 / 2.53 * math.log(1000) / 60, hundredth=60 / 2.53 * math.log(1e4) / 60)


# ------------------------------------------------------------ the test bay
def bay() -> None:
    say("noload", d=-.03, p0=43.5 * .97, i_line=.0010 * 1102.2)
    r_hv, r_lv = T["r_hv_ohm"], T["r_lv_ohm"]
    ohm25 = 3 * (I_HV ** 2 * r_hv + I_LV ** 2 * r_lv) * (260 / 257) / 1e3
    k = 310 / 260
    say("load loss", ohm25=ohm25, rest=268 - ohm25, k=k, ohm75=ohm25 * k, rest75=(268 - ohm25) / k, all=ohm25 * k + (268 - ohm25) / k,
        wrong=268 * k, mva=63 * .126, pf=.298 / (63 * .126))
    say("r check", hv75=r_hv * 310 / 257, lv75=r_lv * 310 / 257, design_hv=.6288, design_lv=.0824)
    say("half current", ratio=298 / 72.1)
    say("noload powers", low=math.log(42.2 / 33.8) / math.log(1 / .9), high=math.log(54.1 / 42.2) / math.log(1.1))
    # heat run
    fit = xd.cooling_curve(T["cool_t_min"], T["cool_r_hv"])
    temp = lambda r: r / r_hv * 257 - 235
    say("cooling", r0=fit["r0"], tau=fit["tau"], a=fit["a"], b=fit["b"], theta=temp(fit["r0"]), rise=temp(fit["r0"]) - 21,
        late=temp(T["cool_r_hv"][0]) - 21)
    t, r = np.array(T["cool_t_min"]), np.array(T["cool_r_hv"])
    say("cooling line", early=temp(r[0] + (r[0] - r[1])) - 21, half=temp(r[0]) - temp(r[1]))
    first4 = xd.cooling_curve(t[:4], r[:4])
    say("cooling four", rise=temp(first4["r0"]) - 21)
    step1, step2 = r[0] - r[1], r[1] - r[2]
    hand = r[0] + step1 * step1 / step2
    say("hand", q=step2 / step1, r0=hand, rise=temp(hand) - 21)
    say("chance", p=100 * (1 - NormalDist(66.5, .8).cdf(65)))
    csv("ch43-r-cooling.csv", "t,r,rise", [(round(x, 1), round(fit["a"] + fit["b"] * math.exp(-x / fit["tau"]), 5),
        round(temp(fit["a"] + fit["b"] * math.exp(-x / fit["tau"])) - 21, 2)) for x in np.arange(0, 21, .5)])
    csv("ch43-r-coolpts.csv", "t,r,rise", [(a, b, round(temp(b) - 21, 2)) for a, b in zip(t, r)])
    say("sound", lw=68 + 10 * math.log10(24 * 3.5), order=72 + 20 * math.log10(2) + 8)
    say("waveform", extra=.5 + .5 * 1.03 ** 2, p0=43.5 / (.5 + .5 * 1.03 ** 2))
    say("pd", per=500 / 2.5, q=.6 * 200, back=math.sqrt(120 ** 2 - 30 ** 2))
    for g in ("H2", "CH4", "C2H6", "C2H4", "C2H2", "CO", "CO2"):
        up = src.DGA["after"][g] - src.DGA["before"][g]
        say(f"gas {g}", up=up, ml=up * 22)
    say("diverter litres", v=.8 * 22000 / 2000)
    say("tan delta", a=.0042 * math.exp(-.024 * 12), b=.0031 * math.exp(-.024 * 4))
    for name, x in (("A", (62, 71, 58, 69, 74, 65)), ("B", (48, 76, 39, 70, 81, 55))):
        say(f"breakdown {name}", mean=float(np.mean(x)), sd=float(np.std(x, ddof=1)), cv=float(100 * np.std(x, ddof=1) / np.mean(x)))
    say("late", mwh=1860 * 21 / 30.4, money=1860 * 21 / 30.4 * .07)
    say("extra loss", mwh=(.2 + 8 * .147) * 8.76)
    say("guard band", band=.5 - .1)
    say("spill", low=1 / .9 - 1, high=1 - 1 / 1.1, four=4 * (1 / .9 - 1))


def main() -> None:
    OUT.clear()
    for f in (family, turns, core, leakage, size, insulation, forces, heat, flux_states, pv_unit, mass, factory, bay):
        OUT.append(f"# {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
