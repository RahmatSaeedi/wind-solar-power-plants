"""Chapter 42 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

Loads, blade beam, gears and masses are those of chapters 8, 11, 30 and 31;
factory data, prices and durations are teaching values (A-450 to A-457), and
the planted faults are synthetic.

Run from the project root:   python -m companion.ch42.lessons
Writes companion/ch42/expected/lessons.txt and diagrams/data/ch42-r-*.csv.
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist, mean, stdev

import numpy as np
from scipy import stats as sps
from scipy.linalg import eigh

from companion.ch11 import examples_f, lab_d, rotor
from companion.ch11.lessons import RHO0, rated_state
from companion.ch42 import examples_m, examples_s, examples_t, examples_y, examples_z
from companion.ch42.common import EXPECTED, csv
from plantp import datapack, turbinemfg as tm, wind as w

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------ numbers of other chapters
THRUST = 931.0                    # kN, largest, reference air (ch 11)
FLAP = THRUST / 3 * 50 / 1000     # MN m at one blade root (ch 11)
EDGE = 4.75                       # MN m, weight of the blade (ch 11)
P_ROTOR, P_GBX = 5.32, 5.21       # MW before and after the gearbox (ch 11)
RPM_R, RPM_G = 11.5, 1155.0       # rotor, generator
CLEAR = 17.3                      # m, tip to tower, blade without load (ch 11)
D_DESIGN = 12.1                   # m, tip deflection of the design at the design load (ch 11)
REV20 = 75e6                      # turns of the rotor in 20 years (ch 11)
DESIGN = 2.0                      # design load / operating load; load factor 1.35 inside (A-451)
CHAR = 136.7 / 92.3               # characteristic extreme / operating, tower foot of ch 30
CAP_T, GLASS_T, CARBON_T = 7.9, 6.45, 1.45      # both hybrid caps (ch 11)


# ------------------------------------------------------ B. blade material
def composite() -> None:
    ef, em, rf, rm = 72.0, 3.2, 2.55, 1.15
    modulus = lambda v: v * ef + (1 - v) * em
    need = (45.0 - em) / (ef - em)
    wf45 = need * rf / (need * rf + (1 - need) * rm)
    say("fibre need", vf=need, wf=wf45)
    for wf in (0.65, 0.70, 0.75):
        v = tm.fibre_volume(wf, rf, rm)
        thick = need / v                           # same dry glass, more resin
        same_t = modulus(v) / 45.0                 # same thickness, less glass
        say(f"fibre {wf:.2f}", vf=v, e=modulus(v), thick_same_glass=thick,
            ei_same_glass=modulus(v) * thick / 45.0, ei_same_thickness=same_t,
            mass_same_glass=wf45 / wf)
    for v in (0.55,):
        say("fibre exercise", vf=v, e=modulus(v), wf=v * rf / (v * rf + (1 - v) * rm))
    # voids: density method, and what an error of the fibre share does
    free = 1 / (0.70 / rf + 0.30 / rm)
    say("voids", free=free, rho12=free * (1 - 0.034), v12=3.4,
        if_wf_068=100 * (1 - free * (1 - 0.034) * (0.68 / rf + 0.32 / rm)))
    # hybrid caps: stiffness counted in tonnes of glass (ch 11: 11.8 t glass = 3.2 t carbon)
    say("hybrid cap", total=GLASS_T + CARBON_T, as_glass=GLASS_T + CARBON_T * 11.8 / 3.2,
        glass_only_blade=22.0 + 11.8 - CAP_T)
    # infusion
    for l in (0.5, 1.0, 2.0, 4.0):
        say(f"infusion {l}", minutes=examples_s.fill_time(l) / 60)
    say("infusion reach", m=math.sqrt(120 / (examples_s.fill_time(1.0) / 60)),
        k_less_30=math.sqrt(120 * 0.7 / (examples_s.fill_time(1.0) / 60)))
    csv("ch42-r-infusion.csv", "l,t", [(round(x, 2), round(examples_s.fill_time(x) / 60, 2))
                                       for x in np.linspace(0, 2.2, 45)])
    # cure
    say("cure", s9=1 - 46.0 / 420, tg_s9=73.5, limit=0.95, residual_at_limit=0.05 * 420)
    say("exotherm", rise=420 * 0.30 / 1.0)
    # off axis, wrinkles
    e0 = examples_t.e_theta(0.0)
    for a in (2, 5, 8, 10, 15, 45, 90):
        say(f"offaxis {a}", e=examples_t.e_theta(a), kept=100 * examples_t.e_theta(a) / e0)
    csv("ch42-r-offaxis.csv", "a,e", [(a, round(examples_t.e_theta(a), 2)) for a in range(0, 91, 2)])
    for r in (0.01, 0.03, 0.05, 0.10):
        say(f"wrinkle {r}", kept=100 / (1 + 6 * r))
    # probability of detection
    for a in (10, 20, 30, 36, 40, 60):
        p = float(tm.pod(a, 20.0, 0.45)[0])
        say(f"pod {a}", one=100 * p, two=100 * (1 - (1 - p) ** 2))
    say("pod a90", mm=20 * math.exp(0.45 * NormalDist().inv_cdf(0.9)))
    csv("ch42-r-pod.csv", "a,one,two", [(a, round(100 * float(tm.pod(a, 20, .45)[0]), 2),
        round(100 * (1 - (1 - float(tm.pod(a, 20, .45)[0])) ** 2), 2)) for a in range(4, 81, 2)])
    say("scan", points_million=(126 + 25) / 0.002 ** 2 / 1e6, maps_gb=(126 + 25) / 0.002 ** 2 * 8 / 1e9,
        waves_gb=(126 + 25) / 0.002 ** 2 * 512 / 1e9)
    # bond line: one bead of paste, squeezed flat
    for gap in (4.0, 6.0, 9.0):
        say(f"bond line {gap:.0f}", width=600.0 / gap, need=100, gap_limit=600.0 / 100)
    say("repair 50", l20=20 * 50 / 1000, l12=12 * 50 / 1000)


# ------------------------------------------------------ C. the blade as a beam
ROOT, LEN, NEL = 2.0, 73.0, 146
X = (np.arange(NEL) + 0.5) * LEN / NEL
RAD = ROOT + X


def _beam_data():
    b, pk = rotor.blade(), rated_state(RHO0)
    force = w.bem(b, pk.tsr, pk.pitch).dt / 3 * RHO0 * pk.v ** 2
    m = w.flap_moments(b.r, force)
    h = examples_f.thickness_ratio(b.r) * b.chord
    cap = np.maximum(2 * m / (45e9 * 0.005 * 0.9 * h), 0.005)
    ei = 45e9 * 0.9 * (18.1 / 12.1) * cap * h ** 2 / 2       # stiffened caps of ch 11
    e10 = np.interp(10.0, b.r, ei)
    stiff = np.where(RAD < 10, e10 * (1 + 1.5 * (10 - RAD) / 8), np.interp(RAD, b.r, ei))
    glass = np.interp(RAD, b.r, 2 * 0.9 * (18.1 / 12.1) * cap * 1950.0)   # kg/m of both caps
    line = np.interp(RAD, b.r, 2 * force / b.dr)
    return stiff, glass, line


EI0, CAPS, LINE = _beam_data()
CAPS = CAPS * np.clip((68.0 - RAD) / 4.0, 0, 1)          # the caps run out before the tip
CAPS = CAPS * CAP_T * 1e3 / (CAPS.sum() * LEN / NEL)     # both hybrid caps 7.9 t (ch 11)
P_TAPER = LEN / (22.0 - ROOT) - 2
MASS0 = 22e3 * (P_TAPER + 1) / LEN * (1 - X / LEN) ** P_TAPER


def blade(ei=1.0, mass=0.0, tip_kg=0.0, tip_r=70.0) -> dict[str, float]:
    """First flap frequency on the stand, mass, first mass moment about the
    rotor axis and tip deflection. ei: factor along the blade; mass: added
    kg/m; tip_kg: lumped mass at tip_r."""
    dx, n = LEN / NEL, NEL
    ei_, mm = EI0 * ei, MASS0 + mass
    k_, m_ = np.zeros((2 * n + 2,) * 2), np.zeros((2 * n + 2,) * 2)
    load = np.zeros(2 * n + 2)
    ke = np.array([[12, 6 * dx, -12, 6 * dx], [6 * dx, 4 * dx ** 2, -6 * dx, 2 * dx ** 2],
                   [-12, -6 * dx, 12, -6 * dx], [6 * dx, 2 * dx ** 2, -6 * dx, 4 * dx ** 2]]) / dx ** 3
    me = np.array([[156, 22 * dx, 54, -13 * dx], [22 * dx, 4 * dx ** 2, 13 * dx, -3 * dx ** 2],
                   [54, 13 * dx, 156, -22 * dx], [-13 * dx, -3 * dx ** 2, -22 * dx, 4 * dx ** 2]]) * dx / 420
    for e in range(n):
        s = slice(2 * e, 2 * e + 4)
        k_[s, s] += ei_[e] * ke
        m_[s, s] += mm[e] * me
        load[s] += LINE[e] * np.array([dx / 2, dx ** 2 / 12, dx / 2, -dx ** 2 / 12])
    j = 2 * int(round((tip_r - ROOT) / dx))
    m_[j, j] += tip_kg
    f = math.sqrt(eigh(k_[2:, 2:], m_[2:, 2:], eigvals_only=True, subset_by_index=[0, 0])[0]) / (2 * math.pi)
    return dict(f=f, mass=float(mm.sum() * dx + tip_kg),
                moment=float((mm * RAD).sum() * dx + tip_kg * tip_r) / 1000,
                tip=float(np.linalg.solve(k_[2:, 2:], load[2:])[-2]))


def twins() -> dict[str, dict[str, float]]:
    """Two blades with the same frequency and different causes."""
    mid = (RAD > 20) & (RAD < 50)
    ref = blade()
    cases = {
        "ref": ref,
        "resin": blade(mass=0.01 * MASS0),
        "plies": blade(ei=np.where(mid, 0.9, 1.0), mass=np.where(mid, -0.1 * CAPS, 0.0)),
        "B-27": blade(tip_kg=60.0),
        "B-20": blade(ei=np.where(mid, 0.875, 1.0)),
    }
    for k, c in cases.items():
        say(f"blade {k}", f=c["f"], df=100 * (c["f"] / ref["f"] - 1), mass=c["mass"] / 1000,
            dmass=100 * (c["mass"] / ref["mass"] - 1), moment=c["moment"], dmoment=c["moment"] - ref["moment"],
            tip=100 * (c["tip"] / ref["tip"] - 1))
    # the simple estimate for a stiffness change spread along the blade
    r = cases["B-20"]["f"] / ref["f"]
    say("stiffness from f", k=100 * (r * r - 1), tip=100 * (1 / (r * r) - 1))
    e0 = examples_t.e_theta(0.0)
    ang = next(a / 10 for a in range(0, 300) if examples_t.e_theta(a / 10) / e0 < 0.875)
    say("angle for 0.875", deg=ang)
    # modal mass seen from the tip: 60 kg at 70 m
    say("modal mass", t=60 / ((ref["f"] / cases["B-27"]["f"]) ** 2 - 1) / 1000)
    say("caps mass", t=float(CAPS.sum() * LEN / NEL) / 1000)
    share = CAPS / MASS0
    say("caps share", most=100 * float(share.max()), at=float(RAD[share.argmax()]),
        glass_most=100 * float(share.max()) * 11.8 / CAP_T)
    csv("ch42-r-span.csv", "r,blade,cap", [(round(float(RAD[k]), 2), round(float(MASS0[k]), 1), round(float(CAPS[k]), 1))
                                          for k in range(0, NEL, 3)])
    out = RAD > 50
    say("outer third", mass=100 * float(MASS0[out].sum() / MASS0.sum()),
        moment=100 * float((MASS0 * RAD)[out].sum() / (MASS0 * RAD).sum()))
    r54 = blade(tip_kg=3.8e3 / 70)
    say("balance weight", kg=3.8e3 / 70, df=100 * (r54["f"] / ref["f"] - 1))
    say("mass at root", df=100 * (blade(tip_kg=60.0, tip_r=6.0)["f"] / ref["f"] - 1))
    # static test and clearance
    test = 12.7
    b20 = test * cases["B-20"]["tip"] / ref["tip"]
    for name, d in (("design", D_DESIGN), ("tested blade", test), ("B-20", b20)):
        say(f"clearance {name}", tip=d, left=CLEAR - d, pct=100 * (1 - d / CLEAR))
    say("deflection limit", m=0.7 * CLEAR, stiffer=100 * (test / (0.7 * CLEAR) - 1))
    parts = {"cap stiffness 3 % low": test * (1 / 0.97 - 1), "prebend 0.15 m short": 0.15,
             "blade 0.15 deg": 75 * math.tan(math.radians(0.15)), "tower top 0.10 deg": 75 * math.tan(math.radians(0.10))}
    for k, v in parts.items():
        say(f"budget {k}", m=v)
    say("clearance characteristic", tip=test * CHAR / DESIGN, pct=100 * (1 - test * CHAR / DESIGN / CLEAR))
    say("budget sum", worst=sum(parts.values()), rss=math.sqrt(sum(v * v for v in parts.values())))
    # fatigue test
    for n in (2e6, 5e6):
        say(f"fatigue {n:.0e}", factor=(REV20 / n) ** 0.1, days_09=n / 0.9 / 86400)
    say("fatigue 1.15", equivalent=2e6 * 1.15 ** 10, share=100 * 2e6 * 1.15 ** 10 / REV20)
    for ref_n in (75e6, 5e6, 2e6, 1e6):              # cycles for which the maker states the equivalent load
        say(f"fatigue reference {ref_n / 1e6:.0f}", lives=2e6 * 1.15 ** 10 / ref_n)
    say("fatigue load error", life=100 * (0.98 ** 10 - 1))
    return cases


def weights() -> None:
    rng = random.Random(4231)
    x = [rng.gauss(22.01, 0.045) for _ in range(30)]
    x[19], x[26] = 22.00, 22.06
    ref = x[:15]
    mr = mean(abs(a - b) for a, b in zip(ref, ref[1:]))
    c, s = mean(ref), mr / 1.128
    say("weights", centre=c, sd=s, low=c - 3 * s, high=c + 3 * s, outside=sum(abs(v - c) > 3 * s for v in x))
    csv("ch42-r-weights.csv", "b,t", [(k + 1, round(v, 3)) for k, v in enumerate(x)])
    m = [483.1, 487.9, 481.6, 488.2, 484.4, 482.7]       # six blades, t m; B-27 = 488.2
    rand = [tm.set_unbalance(m[:3]), tm.set_unbalance(m[3:])]
    order = sorted(m)
    srt = [tm.set_unbalance(order[:3]), tm.set_unbalance(order[3:])]
    om = RPM_R * 2 * math.pi / 60
    say("sets", as_built1=rand[0], as_built2=rand[1], sorted1=srt[0], sorted2=srt[1],
        best=tm.best_sets_bruteforce(m), force_worst=max(rand) * om ** 2, force_sorted=max(srt) * om ** 2)
    d = [w_ - min(order[3:]) for w_ in order[3:]]
    root = [(9.6, 12.4)]                                 # t on the root cradle, on the cradle at 40 m from the axis
    for a, b in root:
        say("two cradles", mass=a + b, centre=(a * 2.0 + b * 37.5) / (a + b))
    say("sets two-step", excess="/".join(f"{v:.1f}" for v in d), check=math.sqrt(sum(v * v for v in d) - d[0] * d[1] - d[1] * d[2] - d[2] * d[0]))


def finish() -> None:
    rng = random.Random(4219)
    row = []
    for b in ("B-131", "B-132", "B-133"):
        v = [rng.gauss(560.0, 30.0) for _ in range(20)]
        if b == "B-133":
            v[7:10] = [372.0, 365.0, 381.0]
        row.append(v)
        say(f"coating {b}", mean=mean(v), low=min(v))
    csv("ch42-r-coating.csv", "k,a,b", [(k + 1, round(row[1][k]), round(row[2][k])) for k in range(20)])
    say("receptor R4", mohm=420, kv=0.420 * 100)
    pos = {"A": [25.0, 45.0, 68.0], "B": [30.0, 50.0, 68.0], "two": [35.0, 68.0],
           "six": [15.0, 28.0, 40.0, 52.0, 62.0, 70.0]}
    for k, p in pos.items():
        f, m = examples_z.saddle_forces(p)
        say(f"saddles {k}", worst=100 * float((m / examples_z.target(examples_z.STATIONS)).max() - 1))
    f, _ = examples_z.saddle_forces(pos["B"])
    csv("ch42-r-saddles.csv", "r,target,test", [(r, round(float(examples_z.target(r)), 3),
        round(sum(fi * max(a - r, 0) for fi, a in zip(f, pos["B"])), 3)) for r in range(0, 76, 3)])


# ------------------------------------------------------ D. root joint, hub
def root_joint() -> None:
    phi, dia, om = 0.15, 3.2, RPM_R * 2 * math.pi / 60
    axial = 22e3 * om ** 2 * 22.0 / 1000
    pulls = [444 + d for d in (-31, 14, 22, -9, 3, 27, -18, 6, -22, 31, -11, -12)]
    k12 = sps.nct.ppf(0.75, 11, NormalDist().inv_cdf(0.95) * math.sqrt(12)) / math.sqrt(12)
    k5 = sps.nct.ppf(0.75, 4, NormalDist().inv_cdf(0.95) * math.sqrt(5)) / math.sqrt(5)
    say("insert tests", mean=mean(pulls), sd=stdev(pulls), low=min(pulls), k12=float(k12), k5=float(k5),
        char=mean(pulls) - k12 * stdev(pulls), char5=mean(pulls) - k5 * stdev(pulls))
    char = mean(pulls) - k12 * stdev(pulls)
    for n in (96, 128):
        op, ex = (1000 * tm.insert_tension(m * 1e6, n, dia) / 1e6 for m in (FLAP, DESIGN * FLAP))
        both = 1000 * tm.insert_tension(math.hypot(DESIGN * FLAP, EDGE) * 1e6, n, dia) / 1e6 + axial / n
        need_min = (1 - phi) * ex
        say(f"root {n}", operating=op, characteristic=CHAR * op, design=ex, with_edge_axial=both, preload_min=need_min,
            target=need_min / 0.9 / 0.95, bond_margin=char / ex, bolt_operating=320 + phi * op,
            spacing_mm=math.pi * dia * 1000 / n)
    say("root 320", opens=320 / (1 - phi), low_tension=320 * 0.9 * 0.95, opens_low=320 * 0.9 * 0.95 / (1 - phi),
        low_torque=320 * 0.75 * 0.95, opens_torque=320 * 0.75 * 0.95 / (1 - phi))
    weak = NormalDist(mean(pulls), stdev(pulls)).cdf(DESIGN * 202.04)
    say("weak inserts", share=100 * weak, of288=288 * weak, char_margin=char / (CHAR * 202.04))
    # inserts on their circle
    say("insert circle", worst=2.79, limit=1.5, spacing=math.pi * 3200 / 96)


def bolts() -> None:
    f = examples_m.tighten(list(range(96)))
    for k, a in enumerate(f, 1):
        say(f"pass {k}", low=100 * float(a.min()), mean=100 * float(a.mean()))
    csv("ch42-r-passes.csv", "bolt,p1,p2,p3", [(k + 1, *(round(100 * float(a[k]), 1) for a in f)) for k in range(96)])
    say("pass one by hand", left=100 * (1 - 0.06 - 0.03 - 0.01))
    counts = {"inserts": 3 * 96, "hub to shaft": 90, "pitch bearings": 360, "yaw": 140, "tower flanges": 360, "anchors": 160}
    n = sum(counts.values())
    say("tightening", per_turbine=n, plant=12 * n, missed=12 * n / 2000)
    say("flange sample", p=100 * (1 - math.comb(351, 36) / math.comb(360, 36)))
    # settling of a tower flange bolt: M64, grip 300 mm, load factor 0.14 (ch 30)
    kb = 210e3 * 2676 / 300 / 1000                     # kN/mm
    per = kb * (1 - 0.14)
    say("settling", kb=kb, kc=kb * (1 / 0.14 - 1), per_mm=per)
    for name, z in (("bare", 0.012), ("painted", 0.072)):
        fp = 1600 * 0.9 - per * z
        say(f"settling {name}", mm=z, lost=per * z, pct=per * z / 16, left=1600 - per * z,
            opens=(1600 - per * z) / 0.86, opens_low=fp / 0.86, margin=fp / 0.86 / 1375)


def hub() -> None:
    for name, m in (("flange", 0.100), ("body", 0.060), ("web", 0.030), ("feeder", 0.120)):
        say(f"solid {name}", minutes=3.0e4 * m * m)
    say("solid exercise", plate=3.0e4 * 0.04 ** 2, cube_modulus_mm=300 / 6)
    say("plate modulus 200", m=0.200 / 2)
    k = lambda s, a: 1.12 * s * math.sqrt(math.pi * a / 1000)
    say("shaft crack", ac=(60 / (1.12 * 150)) ** 2 / math.pi * 1000, k3=k(150, 3.0))
    # growth of the 3 mm crack: da/dN = C (dK)^3, tensile range 40 MPa a turn (teaching)
    cc, dsig = 6.9e-12, 40.0
    a, year, rows = 3.0e-3, 0.0, []
    per_year = REV20 / 20
    while a * 1000 < 40.6:                               # half a year at a time
        rows.append((year, round(a * 1000, 1)))
        for _ in range(2000):
            if a * 1000 < 40.6:
                a += cc * (1.12 * dsig * math.sqrt(math.pi * a)) ** 3 * per_year / 4000
        year += 0.5
    y_, n_ = 1.12 * dsig * math.sqrt(math.pi), 2.0
    say("crack growth", dk=1.12 * dsig * math.sqrt(math.pi * 0.003), first=cc * 1000 * (1.12 * dsig * math.sqrt(math.pi * .003)) ** 3,
        years="/".join(f"{t}:{v}" for t, v in rows),
        life=n_ / (cc * y_ ** 3) * (0.003 ** -0.5 - 0.0406 ** -0.5) / per_year)
    say("shrink", dt=1000 * tm.shrink_delta_t(0.0003, 0.90, clearance_m=0.0002) / 1000,
        only_fit=tm.shrink_delta_t(0.0003, 0.90))
    say("hub cost", cast12=18 + 7.2 + 75, fab12=24 + 25.2 + 5, even=840 / (0.06 * 300 + 6))
    say("surface", polished=262, machined=210, skin=131)


# ------------------------------------------------------ E. drivetrain
def gears() -> None:
    for name, load in (("nominal", 2500.0), ("edge", 2500.0 * 1.3)):
        b = math.sqrt(4 * load * 40.0 / (math.pi * 115e3))
        say(f"contact {name}", b=b, p=2 * load / (math.pi * b), depth=0.786 * b, need=2.5 * 0.786 * b)
    csv("ch42-r-contact.csv", "z,t1,t2", [(round(z, 3), *(round(0.0 if z == 0 else
        2 * q / (math.pi * bb) * examples_y.shear_profile(z / bb), 1)
        for q, bb in ((2500.0, 1.0521), (3250.0, 1.1995)))) for z in np.linspace(0, 4, 81)])
    say("contact margin", mm=2.09 - 2.07)
    force = 4.42e3 / 3 / 0.55 / 2                       # kN at each of the two meshes of a planet
    for d in (5, 10, 20, 40):
        kk = 1 + 2 / 3 * 8.0 * d / force
        say(f"sharing {d}", force=force, factor=kk, life=100 * kk ** (-10 / 3))
    say("sharing four", factor=1 + 3 / 4 * 8.0 * 20 / (force * 3 / 4))
    # back to back
    eta = 0.98
    say("back to back", supply=1000 * P_ROTOR * (1 - eta ** 2), one=1000 * P_ROTOR * (1 - eta), at97=1000 * P_ROTOR * (1 - 0.97 ** 2))
    direct = math.hypot(0.003 * 5320, 0.003 * 5214)
    say("loss measured", direct=direct, direct_pct=100 * direct / 106, read=0.003 * 471, supply_error=math.hypot(0.003 * 471, 0.05 * 260),
        each=math.hypot(0.003 * 471, 0.05 * 260) / 2, pct=100 * math.hypot(0.003 * 471, 0.05 * 260) / 2 / 106)
    ab, bc, ca = 211.0, 223.0, 216.0
    say("three gearboxes", a=(ab + ca - bc) / 2, b=(ab + bc - ca) / 2, c=(bc + ca - ab) / 2)
    pair = math.hypot(0.003 * 471, 0.05 * 260)
    say("three gearboxes error", independent=math.sqrt(3) / 2 * pair, common=pair / 2)
    say("alignment", front=-(0.30 + 0.12 * 0.6), back=-(0.30 + 0.12 * 1.8))
    say("balance", e=2.5 / (RPM_G * 2 * math.pi / 60) * 1000, u=2.5 / (RPM_G * 2 * math.pi / 60) * 1000 * 4000)


F1, TEETH = RPM_G / 60, 30        # high-speed shaft; pinion of the third stage (ch 11)
PER_REV = 256


def _signal(name: str, revs: int = 80, seed: int = 4207):
    """Bench acceleration sampled 256 times a turn (synthetic). G04: the mesh
    tone grows and falls once a turn; T-9: a reference unit with one
    tooth ground down on purpose; G07: strong 1x; G09: strong 2x."""
    rng = np.random.default_rng(seed + sum((k + 1) * ord(c) for k, c in enumerate(name)))
    n = revs * PER_REV
    ph = np.arange(n) / PER_REV                         # turns
    am = np.ones(n) * (1 + rng.normal(0, 0.02))
    if name == "G04":
        am = am * (1 + 0.44 * np.sin(2 * np.pi * ph))
    if name == "T-9":
        u = (ph % 1.0) * TEETH
        am = am * (1 - 0.9 * np.exp(-0.5 * ((u - 11.0) / 0.55) ** 2))
    a1, a2 = (1.81 if name == "G07" else 0.20), (1.30 if name == "G09" else 0.10)
    return (a1 * np.sin(2 * np.pi * ph) + a2 * np.sin(4 * np.pi * ph + 0.3)
            + am * np.sin(2 * np.pi * TEETH * ph) + rng.normal(0, 0.15, n))


def _lines(sig):
    amp = np.abs(np.fft.rfft(sig)) * 2 / len(sig)
    order = np.arange(len(amp)) * PER_REV / len(sig)
    at = lambda o: float(amp[int(round(o * len(sig) / PER_REV))])
    return order, amp, at


def runin() -> None:
    say("bench", shaft=F1, mesh=TEETH * F1)
    released = []
    for name in [f"G{k:02d}" for k in range(1, 11)] + ["T-9"]:
        s = _signal(name)
        _, _, at = _lines(s)
        pairs = sum(max(at(TEETH - k), at(TEETH + k)) > 0.02 for k in range(1, 13))
        if name not in ("G04", "G07", "G09", "T-9"):
            released.append(at(TEETH))
        say(f"unit {name}", rms=float(np.sqrt(np.mean(s ** 2))), x1=at(1), x2=at(2), mesh=at(TEETH),
            side=(at(TEETH - 1) + at(TEETH + 1)) / 2, depth=(at(TEETH - 1) + at(TEETH + 1)) / at(TEETH), pairs=pairs)
    rows = []
    for name, col in (("G01", 0), ("G04", 1), ("G07", 2), ("G09", 3)):
        o, a, _ = _lines(_signal(name))
        keep = (o >= 0) & (o <= 36)
        rows.append((o[keep], a[keep]))
    csv("ch42-r-spectra.csv", "o,g01,g04,g07,g09", [(round(float(rows[0][0][k]) * F1, 2), *(round(float(r[1][k]), 4) for r in rows))
                                                  for k in range(len(rows[0][0])) if k % 80 in (0, 8, 72)])
    # time-synchronous average, mesh tone kept, amplitude over one turn
    env = {}
    for name in ("G01", "G04", "T-9"):
        s = _signal(name).reshape(-1, PER_REV).mean(axis=0)
        z = np.fft.fft(s)
        keep = np.zeros(PER_REV)
        keep[TEETH - 12:TEETH + 13] = 2
        env[name] = np.abs(np.fft.ifft(z * keep))
        say(f"turn {name}", low=float(env[name].min()), high=float(env[name].max()))
    csv("ch42-r-turn.csv", "deg,g01,g04,t9", [(round(360 * k / PER_REV, 1), *(round(float(env[n][k]), 3) for n in env)) for k in range(0, PER_REV, 2)])
    # vectors: coupling half turned by 180 degrees on the shaft of G07
    v = lambda a, d: a * complex(math.cos(math.radians(d)), math.sin(math.radians(d)))
    v1, v2 = v(1.81, 40), v(1.39, 216)
    s, c = (v1 + v2) / 2, (v1 - v2) / 2
    ang = lambda q: math.degrees(math.atan2(q.imag, q.real))
    say("turned coupling", shaft=abs(s), shaft_deg=ang(s), coupling=abs(c), coupling_deg=ang(c))
    say("settle", minutes=40 * math.log(30.0), tau=40)
    # iron in the oil: last four hours
    h = [0, 2, 4, 6, 8, 10, 12]
    good = [12 * (1 - math.exp(-t / 3)) for t in h]
    bad = [g + 1.5 * t for g, t in zip(good, h)]
    say("iron", good_rise=good[-1] - good[-3], bad_rise=bad[-1] - bad[-3], good12=good[-1], bad12=bad[-1])
    csv("ch42-r-iron.csv", "h,good,g04", [(t, round(g, 2), round(b, 2)) for t, g, b in zip(h, good, bad)])
    say("filter", beta10=0.9, level200=0.9 / 0.995)
    say("baseline", units=len(released), mean=mean(released), sd=stdev(released), alert=mean(released) + 3 * stdev(released),
        sd_low=stdev(released) * math.sqrt(6 / float(sps.chi2.ppf(0.975, 6))), sd_high=stdev(released) * math.sqrt(6 / float(sps.chi2.ppf(0.025, 6))))
    # averaged wave and its envelope, for the sketch
    s4 = _signal("G04").reshape(-1, PER_REV).mean(axis=0)
    ph = np.arange(PER_REV) / PER_REV
    s4 = s4 - 0.2 * np.sin(2 * np.pi * ph) - 0.1 * np.sin(4 * np.pi * ph + 0.3)
    csv("ch42-r-wave.csv", "deg,wave,env", [(round(360 * k / PER_REV, 1), round(float(s4[k]), 3), round(float(env["G04"][k]), 3)) for k in range(PER_REV)])


def generator() -> None:
    g = [4.21, 4.34, 4.30, 4.06, 3.79, 3.66, 3.71, 3.94]
    m = mean(g)
    ex = 2 / 8 * sum(v * math.cos(math.radians(45 * k)) for k, v in enumerate(g))
    ey = 2 / 8 * sum(v * math.sin(math.radians(45 * k)) for k, v in enumerate(g))
    e = math.hypot(ex, ey)
    left = [v - m - ex * math.cos(math.radians(45 * k)) - ey * math.sin(math.radians(45 * k)) for k, v in enumerate(g)]
    say("air gap", mean=m, ex=ex, ey=ey, e=e, pct=100 * e / m, toward=(math.degrees(math.atan2(ey, ex)) + 180) % 360,
        rest=max(map(abs, left)))
    csv("ch42-r-gap.csv", "deg,g,fit", [(d, "" if d % 45 else g[(d // 45) % 8], round(m + ex * math.cos(math.radians(d)) + ey * math.sin(math.radians(d)), 3)) for d in range(0, 361, 9)])
    # second reading with the rotor turned half a turn: seat stays, rotor's own run-out changes sign
    g2 = [4.18, 4.33, 4.28, 4.04, 3.80, 3.68, 3.73, 3.95]
    ex2 = 2 / 8 * sum(v * math.cos(math.radians(45 * k)) for k, v in enumerate(g2))
    ey2 = 2 / 8 * sum(v * math.sin(math.radians(45 * k)) for k, v in enumerate(g2))
    say("air gap turned", ex=ex2, ey=ey2, e=math.hypot(ex2, ey2), toward=(math.degrees(math.atan2(ey2, ex2)) + 180) % 360,
        seat=math.hypot(ex + ex2, ey + ey2) / 2, runout=math.hypot(ex - ex2, ey - ey2) / 2, seat_pct=100 * math.hypot(ex + ex2, ey + ey2) / 2 / m)
    r1, r2 = 15.20, 18.30
    hot = r2 / r1 * (20 + 234.5) - 234.5
    say("heat run", hot=hot, rise=hot - 28, site=40 + hot - 28)
    # warmer copper has more resistance: at most the whole rise grows with it (ch 8: rise from copper loss)
    rise0 = hot - 28
    for tc in (40.0, 50.0, 55.0):
        r_ = rise0
        for _ in range(50):
            r_ = rise0 * (234.5 + tc + r_) / (234.5 + hot)
        say(f"coolant {tc:.0f}", rise=r_, mean=tc + r_, hot_spot=tc + r_ + 10)
    say("heat run 70 %", rise=0.7 ** 2 * 45.0)
    # cooler and dust: loss 35 % fixed, 65 % with load squared (ch 8)
    d = datapack.load_hourly()
    t = d["t_air_c"].to_numpy(float)
    v = lab_d.hourly()
    p = np.clip(np.asarray(lab_d.pack_power(np.asarray(w.density_equivalent_speed(v[0], v[2]))), float), 0, None)
    share = p / p.max()
    say("site", hot=float(t.max()), cold=float(t.min()), above35=int((t > 35).sum()), above40=int((t > 40).sum()))
    for f in (1.0, 0.85, 0.70):
        cap = np.clip(f * (65 - t) / 30, 0, None)
        most = np.sqrt(np.clip((cap - 0.35) / 0.65, 0, None))
        cut = np.clip(share - most, 0, None)
        say(f"cooler {f}", hours=int((cut > 1e-9).sum()), mwh=float(cut.sum() * 5 * 12), most_at_peak=100 * float(min(1, most[t.argmax()])))
    say("oil flow", kg_s=106 / (1.9 * 10), air_kg_s=106 / (1.005 * 15))
    # insulation life: ten kelvin halve it (ch 8); coolant 10 K above the air, hot spot 54 K x load share squared above it
    spot = t + 10 + 54 * share ** 2 * (share > 0)
    for name, more in (("clean", 0.0), ("dusty", 10.0)):
        use = 2.0 ** ((spot + more - 94.0) / 10)
        say(f"insulation {name}", hottest=float((spot + more).max()), above94=int((spot + more > 94).sum()),
            equivalent_h=float(use.sum()), life_factor=8760 / float(use.sum()))
    say("insulation rule", at104=2.0 ** -1, at114=2.0 ** -2, one_day=2.0 ** ((114 - 94) / 10) * 24)


# ------------------------------------------------------ F. nacelle and site
def nacelle() -> None:
    r = (47.1, 44.3, 35.2, 33.4)                        # front left, front right, back left, back right
    tot = sum(r)
    x = 2.0 * (r[0] + r[1] - r[2] - r[3]) / tot
    y = 1.5 * (r[0] - r[1] + r[2] - r[3]) / tot
    say("centre of gravity", total=tot, x=x, y=y, off=1000 * math.hypot(x - 0.20, y))
    one = 0.005 * 40.0                                  # each cell 0.5 % of its reading
    say("cog error", x_mm=1000 * 2.0 * math.sqrt(4) * one / tot, y_mm=1000 * 1.5 * math.sqrt(4) * one / tot)
    say("cog swap", y=1.5 * (r[1] - r[0] + r[3] - r[2]) / tot)
    shocks = [1.1, 1.3, 1.2, 1.6, 2.4, 1.4, 1.3, 1.2, 1.5, 1.1, 3.2, 1.7]
    say("shocks", over="/".join(f"N-{k + 1:02d}" for k, s in enumerate(shocks) if s > 2.0))
    p0, p1 = 3.0 + 1.013, 2.975 + 1.013
    say("leak", raw=1000 * (p0 - p1), gas=1000 * p0 * 2 / 295.15, left=1000 * (p0 * 293.15 / 295.15 - p1))
    # small checks of other parts
    say("yaw", one=2 * 0.4 * 300 * 2.0 / 1000, need=math.ceil(6.0 * 1.5 / 0.48))
    say("pitch", kw=450 * math.radians(8), kj=450 * math.pi / 2)
    i690 = 5.076e6 / 0.95 / math.sqrt(3) / 690
    say("tower cable", a690=i690, a33k=i690 * 690 / 33000)
    for name, a in (("white", 0.25), ("grey", 0.60)):          # a quarter of the absorbed heat gets inside
        say(f"cover {name}", kelvin=a * 120 * 900 / 4 / 1000 / (6 * 1.005))
    say("gear grade", db=20 * math.log10(1.4))
    # weld of the nacelle frame: equivalent range 32 MPa in 1e8 cycles, curve of ch 30
    for cat in (71.0, 90.0, 112.0):
        knee = cat * (2 / 5) ** (1 / 3)
        life = 5e6 * (knee / 32.0) ** (3 if 32.0 >= knee else 5)
        say(f"frame weld {cat:.0f}", knee=knee, life=life, damage=1e8 / life)
    say("repair windows", best=396, worst=104)
    say("scarf", mass20=(2 * 1.0 + 0.1) * 20 * 1.9 * 0.5)


def _caps():
    """25 cap thicknesses at three stations, tolerance +-6 % (A-456)."""
    rng = random.Random(4214)
    for r, nom, cv in ((10.0, 65.0, 0.012), (30.0, 47.0, 0.012), (50.0, 25.0, 0.025)):
        x = [nom * (1 + rng.gauss(0.0, cv)) for _ in range(25)]
        yield r, nom, stdev(x), min(1.06 * nom - mean(x), mean(x) - 0.94 * nom) / (3 * stdev(x))


# ------------------------------------------------------ G. decisions and money
def money() -> None:
    for r, nom, sd, cpk in _caps():
        say(f"cap thickness {r:.0f}", nominal=nom, sd=sd, cpk=cpk)
    say("run-in value", expected=1 * 0.4 * 1010.0, cost=120, even=100 * 120 / 1010)
    say("gearbox stops", per_year=12 * 0.05, chance=100 * (1 - math.exp(-0.6)), life20=12 * 0.05 * 20)
    ann = (1 - 1.07 ** -20) / 0.07
    say("crane", per_year=0.6 * 450, pv=0.6 * 450 * ann)
    say("moulds", week=2 * 168 * 0.85 / 30, weeks38=38 / (2 * 168 * 0.85 / 30))
    say("local", blades=30000 / (45 - 10), share=100 * 36 * 35 / 30000)
    say("quality cost", total=130 + 240 + 730 + 1280, fail=(730 + 1280) / 130)
    b = lambda p: 100 * (1 - sum(math.comb(36, k) * p ** k * (1 - p) ** (36 - k) for k in range(3)))
    say("serial", p1=b(0.01), p3=b(0.03), p10=b(0.10))
    lb = lambda n, c=1.5: c - 1.645 * math.sqrt(1 / (9 * n) + c * c / (2 * (n - 1)))
    say("cpk bound", n5=lb(5), n10=lb(10), n30=lb(30))


# ------------------------------------------------------ project sheet WM-001, examples, exercises
def project() -> None:
    om = RPM_R * 2 * math.pi / 60
    first, swap = [484.9, 484.1, 488.9], [484.9, 484.1, 485.6]
    for name, m in (("as sent", first), ("with B-34", swap)):
        u = tm.set_unbalance(m)
        say(f"sheet set {name}", u=u, force=u * om ** 2, weights="/".join(f"{1000 * (max(m) - v) / 70:.0f}" for v in m))
    say("sheet B-33", df=100 * (0.976 / 0.981 - 1), dmass=22.24 - 22.0, dmoment=488.9 - 484.0,
        resin_moment=0.24 * 22.0, tip_kg_would_be=4900 / 70, tip_f=100 * (math.sqrt(1.0265 / (1.0265 + 0.070)) - 1))
    say("sheet root", kept=371 * 0.95, need=0.85 * 404.08, if_tool_reading=371 * 0.9 * 0.95)
    say("sheet B-33 chart", sigmas=(22.24 - 22.0157) / 0.0313969, limit=22.1099)
    say("sheet heat run", rise=22.0, at_full=22.0 / 0.7 ** 2)
    r_ = (45.2, 44.8, 35.3, 34.7)
    x = 2.0 * (r_[0] + r_[1] - r_[2] - r_[3]) / sum(r_)
    y = 1.5 * (r_[0] - r_[1] + r_[2] - r_[3]) / sum(r_)
    say("sheet nacelle", total=sum(r_), x=x, y=y, off=1000 * math.hypot(x - 0.2, y))


def tolerance_k(n: int) -> float:
    return float(sps.nct.ppf(0.75, n - 1, NormalDist().inv_cdf(0.95) * math.sqrt(n)) / math.sqrt(n))


def exercises() -> None:
    om = RPM_R * 2 * math.pi / 60
    f = lambda m, n, d: 1000 * tm.insert_tension(m * 1e6, n, d) / 1e6
    ex = f(16.0, 80, 2.6)
    k8 = tolerance_k(8)
    say("ex worked", op=f(8.0, 80, 2.6), ext=ex, opens=250 / 0.88, need=0.88 * ex / 0.9 / 0.95, k8=k8,
        char=372 - k8 * 15, ratio=(372 - k8 * 15) / ex, n=4 * 16000 / (2.6 * (372 - k8 * 15) / 1.25))
    f92 = f(16.0, 92, 2.6)
    say("ex worked 92", ext=f92, ratio=(372 - k8 * 15) / f92, need=0.88 * f92 / 0.9 / 0.95)
    mod = 1.0265
    say("ex step", kg=3100 / 70, df=100 * (math.sqrt(mod / (mod + 3.1 / 70)) - 1), seen=100 * (0.960 / 0.981 - 1))
    v = tm.fibre_volume(0.72, 2.55, 1.15)
    say("ex 6", v=v, e=v * 72 + (1 - v) * 3.2, thick=0.6076 / v)
    say("ex 8", minutes=examples_s.fill_time(1.5, k=3e-10) / 60 if "k" in examples_s.fill_time.__code__.co_varnames else examples_s.fill_time(1.5, 3e-10) / 60)
    say("ex 9", cure=1 - 33 / 420)
    rho = lambda wf: 1 / (wf / 2.55 + (1 - wf) / 1.15)
    say("ex 10", v70=100 * (1 - 1.835 / rho(0.70)), v71=100 * (1 - 1.835 / rho(0.71)))
    u = tm.set_unbalance([485.0, 486.2, 483.9])
    say("ex 11", u=u, force=u * om ** 2)
    say("ex 12", kg=2200 / 70, df=100 * (math.sqrt(mod / (mod + 2.2 / 70)) - 1))
    say("ex 13", pct=100 * (1 - 11.6 / CLEAR))
    say("ex 14", factor=25 ** 0.1, days=3e6 / 0.9 / 86400)
    say("ex 15", ext=f(31.033, 112, 3.2), ratio=402.45 / f(31.033, 112, 3.2), target=0.85 * f(31.033, 112, 3.2) / 0.9 / 0.95)
    say("ex 17", kn=1610.95 * 0.04, pct=1610.95 * 0.04 / 16)
    say("ex 18", minutes=3e4 * 0.075 ** 2)
    b = math.sqrt(4 * 3000 * 40 / (math.pi * 115e3))
    say("ex 19", b=b, depth=0.786 * b, need=2.5 * 0.786 * b)
    kk = 1 + 2 / 3 * 8 * 30 / 1339.39
    say("ex 20", factor=kk, life=100 * kk ** (-10 / 3))
    say("ex two makers", difference=5.0, error=6.54 * math.sqrt(2))
    say("ex 21", kw=5320 * (1 - 0.975 ** 2), one=5320 * 0.025)
    t2 = 18.9 / 15.2 * 254.5 - 234.5
    say("ex 24", hot=t2, site=40 + t2 - 28)
    say("ex 29", p=100 * (1 - 0.95 ** 24 - 24 * 0.05 * 0.95 ** 23))
    say("self answers", e15=100 * (1 - 15 / 420), sag125=100 * (1 - 12.4 / CLEAR), n12=3 * 1.2 ** 10,
        opens360=360 / 0.9, k5=444 - 2.46 * 20.3, t28=1.18 * 254.5 - 234.5, wall80=3e4 * 0.04 ** 2,
        one36=100 * (1 - 0.99 ** 36), gap30=1610.95 * 0.03, half=1 + 2 / 3 * 160 / 669.7)


def main() -> None:
    composite()
    twins()
    weights()
    finish()
    root_joint()
    bolts()
    hub()
    gears()
    runin()
    generator()
    nacelle()
    money()
    project()
    exercises()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    print("\n".join(OUT))
