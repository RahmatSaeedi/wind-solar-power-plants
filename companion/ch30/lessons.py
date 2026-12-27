"""Numbers and plot data of the rewritten chapter 30 (December 2026).

    python -m companion.ch30.lessons

Writes companion/ch30/expected/lessons.txt and diagrams/data/ch30-r-*.csv.
The first draft's outputs in expected/ stay as they are: chapters 47, 57
and 59 use some of them. What is different here: 184.6 MN m is read as a
design value (factor 1.35 inside); the tower is one stepped beam with one
mass set; dead weight is not multiplied by the edge factor of the wind;
ten pull-out tests get the factor of a sample; a clamped anchor joint
opens at preload / (1 - phi); gravel two metres thick is not a half-space.
Two towers are kept apart by name: the maker's published one (0.215 Hz, 340 t)
and the one with this chapter's walls (417 t). 1P is 11.5/60 Hz, not rounded.
The weights of the bases contain a mound of soil about 1 m high.
Teaching values of a fictional site, never a design.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.linalg import eigh

from companion.ch26 import lessons as l26
from companion.ch30 import sources as src
from companion.ch30.common import EXPECTED, csv
from plantp import cables, datapack, structures as st

G = 9.81
E, RHO = src.STEEL["e"], src.STEEL["rho"]
GAMMA_F, GAMMA_W = 1.35, 0.9          # load factor, factor on a helpful weight
M_D, H_D = 184.6, 1.60                # design extreme at the tower base, MN m and MN
M_K, H_K = M_D / GAMMA_F, H_D / GAMMA_F
M_P, H_P = 92.3, 0.92                 # largest value in production
DEL, HUB, TOP_T = 30.0, 100.0, src.TOP_T
WALLS_11, WALLS = (46, 40, 32, 26), (50, 45, 36, 26)
DEPTH, F_FIX = src.FOUNDATION["depth"], src.F1_FIXED
P1, P3 = 11.5 / 60, 3 * 5 / 60        # one and three blows a turn, Hz
LOW, HIGH = 1.1 * P1, 0.9 * P3        # allowed range with the teaching margin


def shell_t(walls) -> float:
    """Mass (t) of the bare shell: outer girth at mid-height x wall x length,
    the way of chapter 47's take-off (1 % more than the exact ring)."""
    return sum(RHO * math.pi * d * t / 1e3 * length / 1e3
               for (_s, d0, d1, _t, length), t in zip(src.TOWER, walls)
               for d in [(d0 + d1) / 2])


FITTINGS = 1.12                       # flanges, door frame, internals (teaching)
TOWER_PUB = src.TOWER_T               # 340 t, the maker's published mass
TOWER_11, TOWER = (round(FITTINGS * shell_t(w)) for w in (WALLS_11, WALLS))
DEPTH_ROCK = 9.0 - DEPTH              # m of soil under the base at T07
CONCRETE, SOIL_V = {20: 620, 24: 893}, {20: 800, 24: 1152}      # m3 (A-087)


def weight(d: int, tower_t: float = TOWER_PUB, soil: float | None = None) -> float:
    """Weight (MN) down to the underside of the base."""
    soil = SOIL_V[d] if soil is None else soil
    return ((TOP_T + tower_t) * G + CONCRETE[d] * 24 + soil * 18) / 1e3


def pit(d: int) -> float:
    return math.pi * d * d / 4 * DEPTH


WEIGHT = {d: round(weight(d), 1) for d in (20, 24)}             # as in chapters 4 and 29
OUT: list[str] = []


def put(line: str = "") -> None:
    OUT.append(line)


# ------------------------------------------------------------- the tower as a beam
def pieces(walls, total_t: float) -> np.ndarray:
    """(D, t, I, mass per metre) of 1 m pieces, mass scaled to the total."""
    rows = []
    for (_s, d0, d1, _t, length), t in zip(src.TOWER, walls):
        t /= 1000
        for k in range(int(length)):
            d = d0 + (d1 - d0) * (k + 0.5) / length
            a = math.pi / 4 * (d ** 2 - (d - 2 * t) ** 2)
            rows.append((d, t, math.pi / 64 * (d ** 4 - (d - 2 * t) ** 4), RHO * a))
    p = np.array(rows)
    p[:, 3] *= total_t * 1e3 / p[:, 3].sum()
    return p


# [start: frequency]
def tower_mode(walls, total_t, top_t=TOP_T, k_rot=None):
    """First frequency (Hz) and shape of the stepped tower: beam elements of
    1 m, the softening by its own weight, and a rotational spring at the foot."""
    p = pieces(walls, total_t)
    n, m = len(p), p[:, 3]
    k, mass = np.zeros((2, 2 * n + 2, 2 * n + 2))
    above = top_t * 1e3 + np.cumsum(m[::-1])[::-1] - m / 2
    for i in range(n):
        s = slice(2 * i, 2 * i + 4)
        k[s, s] += E * p[i, 2] * np.array(
            [[12, 6, -12, 6], [6, 4, -6, 2], [-12, -6, 12, -6], [6, 2, -6, 4]])
        k[s, s] -= above[i] * G / 30 * np.array(
            [[36, 3, -36, 3], [3, 4, -3, -1], [-36, -3, 36, -3], [3, -1, -3, 4]])
        mass[s, s] += m[i] / 420 * np.array(
            [[156, 22, 54, -13], [22, 4, 13, -3],
             [54, 13, 156, -22], [-13, -3, -22, 4]])
    mass[-2, -2] += top_t * 1e3
    free = np.arange(2, 2 * n + 2)
    if k_rot is not None:
        free, k[1, 1] = np.r_[1, free], k[1, 1] + k_rot
    part = np.ix_(free, free)
    val, vec = eigh(k[part], mass[part], subset_by_index=[0, 0])
    shape = vec[:, 0][(0 if k_rot is None else 1)::2]
    return math.sqrt(val[0]) / (2 * math.pi), shape / shape[-1]
# [end: frequency]


def eff(tower_t: float) -> float:
    """Mass (t) that swings at the top: head and 0.24 of the tower."""
    return TOP_T + 0.24 * tower_t


def need_k(f: float, f_fix: float, m_t: float) -> float:
    """Rotational stiffness (N m/rad) that lets a tower of fixed frequency
    f_fix and effective mass m_t stand at f (the two springs in series)."""
    fr = 1 / math.sqrt(1 / f ** 2 - 1 / f_fix ** 2)
    return (2 * math.pi * fr) ** 2 * m_t * 1e3 * HUB ** 2


@lru_cache
def beam_k(f: float) -> float:
    """The same for the 417 t tower, from the beam model (bisection)."""
    lo, hi = 5e9, 5e12
    for _ in range(18):
        k = math.sqrt(lo * hi)
        lo, hi = (k, hi) if tower_mode(WALLS, TOWER, k_rot=k)[0] < f else (lo, k)
    return lo


def k_rot(r: float, g_mpa: float, nu: float) -> float:
    return st.rotational_stiffness(g_mpa * 1e6, r, nu)


SOIL = {"dense": (80.0, 0.30), "T07": (25.0, 0.35), "T07 wet": (20.0, 0.35)}


# ------------------------------------------------------------- A loads
def loads() -> None:
    w = [TOP_T * G / 1e3, TOWER * G / 1e3, 893 * 24 / 1e3, 1152 * 18 / 1e3]
    put("A1 weights MN: top %.2f tower %.2f concrete %.2f backfill %.2f sum %.2f; base and soil %.0f %%" % (
        *w, sum(w), 100 * sum(w[2:]) / sum(w)))
    put(f"   masses t: shell {shell_t(WALLS_11):.0f} -> {TOWER_11}; shell {shell_t(WALLS):.0f} -> {TOWER};"
        f" published {TOWER_PUB:.0f}; effective {eff(TOWER_PUB):.0f} {eff(TOWER):.0f}")
    for d in (20, 24):
        area, u = math.pi * d * d / 4, 9.81 * math.pi * d * d / 4 * DEPTH / 1e3
        mound = CONCRETE[d] + SOIL_V[d] - pit(d)
        put(f"   d {d}: weight {weight(d):.2f}; pit {pit(d):.0f} m3, in it {CONCRETE[d] + SOIL_V[d]}: mound"
            f" {mound:.0f} m3, {mound / area:.2f} m high")
        for name, t in (("published", TOWER_PUB), ("417 t", TOWER)):
            v = weight(d, t, pit(d) - CONCRETE[d])
            m_p, m_d = M_P + H_P * DEPTH, M_D + H_D * DEPTH
            lo = GAMMA_W * v - u
            e = m_d / lo
            put(f"      no mound, {name}: {weight(d, t):.1f} -> {v:.1f}; e prod dry {m_p / v:.2f} water {m_p / (v - u):.2f}"
                f" of {d / 8:.2f}; overturning water {lo * d / 2 / m_d:.2f}; storm x0.9 e {e:.2f} q "
                + (f"{lo * 1e3 / st.effective_area_circle(d / 2, e):.0f}" if e < d / 2 else "tips"))
    put(f"   50-year storm in 25 years: {100 * (1 - .98 ** 25):.0f} %")
    put(f"A2 characteristic {M_K:.1f} MN m {H_K:.3f} MN; design {M_D} {H_D}")
    for mr, vr, ms, vs in ((1.5, .1, 1, .2), (1.5, .1, 1, .3), (1.8, .1, 1, .3), (1.5, .05, 1, .1)):
        b = (mr - ms) / math.hypot(mr * vr, ms * vs)
        put(f"   beta R {mr} CoV {vr} S CoV {vs}: {b:.2f}  P {0.5 * math.erfc(b / 2 ** .5):.1e}")
    z = (np.arange(1000) + 0.5) / 10
    v = 41.1 * (z / 10) ** 0.11
    q = 0.5 * 1.09 * v ** 2
    d = 4.5 - 1.5 * z / 100
    f, m = (q * 0.6 * d).sum() * 0.1, (q * 0.6 * d * z).sum() * 0.1
    vh = 41.1 * 10 ** 0.11
    put(f"A3 hub gust {vh:.1f} m/s q {0.5 * 1.09 * vh ** 2:.0f} Pa; q10 {0.5 * 1.09 * 41.1 ** 2:.0f};"
        f" drag {f / 1e3:.0f} kN {m / 1e6:.1f} MN m = {m / 1e6 / M_K * 100:.0f} % of char")
    csv("ch30-r-wind.csv", "z,v,q", [(int(a), round(41.1 * (a / 10) ** .11, 2),
        round(0.545 * (41.1 * (a / 10) ** .11) ** 2)) for a in range(5, 101, 5)])
    hub = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    for name, walls, t in (("ch 11", WALLS_11, TOWER_11), ("final", WALLS, TOWER)):
        fb, sh = tower_mode(walls, t, top_t=0.0)
        vc = fb * 3.0 / 0.2
        n = int(((hub > .85 * vc) & (hub < 1.15 * vc)).sum())
        mm = pieces(walls, t)[:, 3]
        me = (mm * sh ** 2).sum() / (sh ** 2).sum()
        sc = [2 * me * 2 * math.pi * zz / (1.09 * 9) for zz in (.002, .01, .04)]
        put(f"A4 bare {name}: f {fb:.3f} Hz, v {vc:.1f} m/s, hours {n} = {n / 87.6:.0f} %;"
            f" m_e {me:.0f} kg/m, Sc " + " ".join(f"{x:.1f}" for x in sc))
    f_new = tower_mode(WALLS, TOWER)[0]
    put(f"   417 t tower with the nacelle: f {f_new:.3f} v {f_new * 3 / .2:.1f} m/s")
    cnt, _ = np.histogram(hub, bins=np.arange(0, 26, 1.0))
    csv("ch30-r-hubwind.csv", "v,h", [(i + .5, int(c)) for i, c in enumerate(cnt)])
    ag, tc = 0.25, 0.6
    me = eff(TOWER)
    sa = 2.5 * ag * tc * f_new
    vt = me * G * sa
    put(f"A5 with production {vt / 10 + M_P:.0f} of {M_K:.0f} MN m")
    put(f"A5 turbine T {1 / f_new:.2f} s Sa {sa:.4f} g m {me:.0f} t V {vt:.0f} kN M {vt / 10:.1f} MN m;"
        f" transformer {95 * G * .625:.0f} kN; turbine on plateau {me * G * .625:.0f} kN")


AREA_T = 2 * 2.278 * 26 * 1.134


def post_loads(edge: float = 1.5) -> tuple[float, float]:
    """(uplift, side) of an edge post, kN. The edge factor belongs to the wind only."""
    q = 0.5 * 1.09 * (41.1 * 0.2 ** 0.11) ** 2
    n = q * 1.2 * AREA_T / 1e3
    a = math.radians(25)
    dead = 52 * 0.27 + 15
    return (edge * n * math.cos(a) - dead) / 12, edge * n * math.sin(a) / 12


def pv() -> None:
    q = 0.5 * 1.09 * (41.1 * 0.2 ** 0.11) ** 2
    n = q * 1.2 * AREA_T / 1e3
    a = math.radians(25)
    up, side = post_loads()
    put(f"A6 table {AREA_T:.1f} m2 q {q:.0f} Pa normal {n:.1f} kN up {n * math.cos(a):.1f} side"
        f" {n * math.sin(a):.1f} dead {52 * .27 + 15:.1f}; snow {0.4 * AREA_T * math.cos(a):.0f} kN")
    put(f"   mean post up {post_loads(1)[0]:.2f} side {post_loads(1)[1]:.2f}; edge up {up:.2f} side {side:.2f}"
        f"  x2: {2 * up:.1f} {2 * side:.1f}")
    for name, f in (("dense", 25), ("loose", 12), ("gypsum", 10)):
        put(f"   {name} skin {f}: L {2 * up / (.55 * f):.2f} m")
    for kp in (3.0, 3.5):
        put(f"   Broms Kp {kp}: " + " ".join(f"{L}:{st.broms_lateral_sand(.15, L, 18, kp, 1.2):.1f}"
            for L in (1.2, 1.6, 2.0, 2.1, 2.2)))
    csv("ch30-r-post.csv", "l,pull,side", [(round(L, 2), round(.55 * 25 * L, 2),
        round(st.broms_lateral_sand(.15, L, 18, 3.0, 1.2), 2)) for L in np.arange(.6, 2.61, .1)])
    rng = np.random.default_rng(300)
    north, south = 26 + 5 * rng.standard_normal(10), 19 + 6 * rng.standard_normal(10)
    k = 1.833 * math.sqrt(1.1)
    for name, x in (("west", north), ("east", south)):
        put(f"   pull-out {name}: {np.round(np.sort(x), 1)} mean {x.mean():.1f} s {x.std(ddof=1):.1f}"
            f" fractile {x.mean() - k * x.std(ddof=1):.1f} (1.645: {x.mean() - 1.645 * x.std(ddof=1):.1f})"
            f" below {int((x < 2 * up).sum())}")
        csv(f"ch30-r-pull-{name}.csv", "x,y", [(round(v, 2), i + 1) for i, v in enumerate(np.sort(x))])
    for name, z, s in (("dry", 1, 6), ("moist", 3, 15), ("saline", 8, 40)):
        life = 85 / z
        t = 3 - 2 * max(0, 25 - life) * s / 1000
        put(f"   zinc {name}: {life:.1f} yr; wall at 25 yr {t:.2f} mm; coating for 25 yr {25 * z} um")
    span, wid = 26 * 1.134 / 5, 2 * 2.278 / 4
    w = q * 1.2 * wid
    m = w * span ** 2 / 8
    put(f"   purlin span {span:.2f} m w {w:.0f} N/m M {m / 1e3:.2f} kN m limit {span * 5:.1f} mm; I need"
        f" {5 * w * span ** 3 * 200 / (384 * E) * 1e8:.0f} cm4, W need {m / (355e6 / 1.1) * 1e6:.1f} cm3")
    for nme, wz, iz in (("C100", 9, 45), ("C120", 14, 84), ("C150", 19, 142), ("C200", 32, 320)):
        y = 5 * w * span ** 4 / (384 * E * iz * 1e-8) * 1e3
        s6 = span * 5 / 6
        put(f"   {nme} W {wz} I {iz}: middle {m / wz:.0f} MPa {y:.1f} mm; rim {1.5 * m / wz:.0f} MPa {1.5 * y:.1f} mm;"
            f" rim, six spans of {s6:.2f} m: {1.5 * y * (5 / 6) ** 4:.1f} of {5 * s6:.1f} mm")
    put(f"   rim: I need {1.5 * 5 * w * span ** 3 * 200 / (384 * E) * 1e8:.0f} cm4 at the same span")
    dl = 12e-6 * 26 * 1.134 * 74.3
    put(f"   rail 29.5 m x 74.3 K: {dl * 1e3:.0f} mm; restrained {E * 600e-6 * 12e-6 * 74.3 / 1e3:.0f} kN")


# ------------------------------------------------------------- B tower
def fy_of(t: float) -> float:
    return 355 if t <= 16 else 345 if t <= 40 else 335 if t <= 63 else 325


def wall(i: int, t: float) -> dict:
    """Checks at the lower edge of section i (0 to 3) with wall t in mm."""
    d = src.TOWER[i][1]
    share = 1 - 0.25 * i
    tm = t / 1000
    wz = src.tube_w(d, tm)
    area = math.pi / 4 * (d ** 2 - (d - 2 * tm) ** 2)
    s_m = M_D * share / wz
    s_n = (TOP_T + TOWER * share) * G / 1e3 / area
    s_el = st.shell_buckling(E, tm, d / 2, 0.4) / 1e6
    cap = st.rankine(fy_of(t), s_el)
    ds = DEL * share / wz * 1.15
    return dict(d=d, s=s_m + s_n, s_n=s_n, s_el=s_el, cap=cap, use=(s_m + s_n) / cap, ds=ds,
                dam=1e7 / st.sn_life(ds, 71.0), dam3=1e7 / (2e6 * (71 / ds) ** 3))


def tower() -> None:
    for name, walls in (("ch 11", WALLS_11), ("final", WALLS)):
        for i, t in enumerate(walls):
            r = wall(i, t)
            put(f"B7 {name} s{i + 1} t {t}: stress {r['s']:.0f} (weight {r['s_n']:.0f}) el {r['s_el']:.0f} cap"
                f" {r['cap']:.0f} use {r['use']:.2f} x1.1 {1.1 * r['use']:.2f}; range {r['ds']:.1f}"
                f" damage {r['dam']:.2f} slope3 {r['dam3']:.2f}")
    for i in range(4):
        tb = next(t for t in np.arange(15, 90, 1) if wall(i, t)["use"] <= 1)
        tf = next(t for t in np.arange(15, 90, 1) if wall(i, t)["dam"] <= 1)
        tm = next(t for t in np.arange(15, 90, 1) if 1.1 * wall(i, t)["use"] <= 1)
        put(f"   section {i + 1}: least wall buckling {tb}, with 1.1 {tm}, fatigue {tf} mm")
    ds_d = 71 * (2 / 5) ** (1 / 3)
    put(f"   knee of the S-N curve {ds_d:.1f} MPa at 5e6")
    w50 = src.tube_w(4.5 - .38 * 2.4 / 25, .050)
    s = M_P * (1 - .024) / w50
    put(f"   door, 50 mm: nominal {s:.0f} MPa; Kt 3 {3 * s:.0f}; Kt 1.6 {1.6 * s:.0f}")
    csv("ch30-r-sn.csv", "n,s", [(f"{st.sn_life(x, 71):.4g}", x) for x in
        (160, 140, 120, 100, 80, 71, 60, 52.31, 45, 40, 35, 30, 25, 20)])
    cycles = {10: 5, 20: 3, 40: 2}                       # range MN m: number in one gust hour
    for m in (3, 4, 5):
        part = {k: n * k ** m for k, n in cycles.items()}
        tot = sum(part.values())
        put(f"   DEL of ten cycles, m {m}: {(tot / 10) ** (1 / m):.1f} MN m; share of the two largest"
            f" {100 * part[40] / tot:.0f} %")
    r = 0.197 / 0.184
    put(f"   wake TI 0.197/0.184 = {r:.3f}: m3 {r ** 3:.2f} m5 {r ** 5:.2f}")


def frequency() -> None:
    for name, walls, t in (("ch 11", WALLS_11, TOWER_11), ("final", WALLS, TOWER)):
        row = [tower_mode(walls, t)[0]]
        row += [tower_mode(walls, t, k_rot=k_rot(12, *SOIL[s]))[0] for s in SOIL]
        put(f"B11 {name} {t:.0f} t: fixed {row[0]:.4f} | 24 m dense {row[1]:.4f} T07 {row[2]:.4f}"
            f" wet {row[3]:.4f}; over 1P " + " ".join(f"{100 * (x / P1 - 1):.1f}" for x in row)
            + "; under 3P " + " ".join(f"{100 * (1 - x / P3):.1f}" for x in row))
    put("   lowest speed that puts the final tower inside, rpm: " + " ".join(f"{x / .045:.2f}" for x in row))
    put(f"   window {LOW:.4f} to {HIGH:.4f} Hz; 12 % rule {1.12 * P1:.5f} Hz")
    m_eff = eff(TOWER_PUB) * 1e3
    need = need_k(LOW, F_FIX, eff(TOWER_PUB))
    f_new = tower_mode(WALLS, TOWER)[0]
    put(f"B10 published tower: m_eff {m_eff / 1e3:.1f} t; f_rot"
        f" {math.sqrt(need / (m_eff * HUB ** 2)) / 2 / math.pi:.3f}; K need {need / 1e9:.1f} GN m/rad;"
        f" for 12 %: {need_k(1.12 * P1, F_FIX, eff(TOWER_PUB)) / 1e9:.0f}")
    put(f"    417 t tower: K need {need_k(LOW, f_new, eff(TOWER)) / 1e9:.1f} (springs) {beam_k(LOW) / 1e9:.1f} (beam);"
        f" K at the upper limit {need_k(HIGH, f_new, eff(TOWER)) / 1e9:.0f} (springs) {beam_k(HIGH) / 1e9:.0f} (beam)")
    for r in (10, 12):
        for s, (g, nu) in SOIL.items():
            k = k_rot(r, g, nu)
            f = st.frequency_with_foundation(F_FIX, k, m_eff, HUB)
            put(f"   d {2 * r} {s}: K {k / 1e9:.1f} ({100 * (k / need - 1):+.0f} % of need) f {f:.4f}"
                f" margin {100 * (f / P1 - 1):.1f} %")
    csv("ch30-r-stiff.csv", "k,f", [(k, round(st.frequency_with_foundation(F_FIX, k * 1e9, m_eff, HUB), 5))
                                    for k in list(range(30, 100, 5)) + list(range(100, 601, 20))])

    def radius(g=25.0, margin=0.10, m=m_eff):
        k = need_k(P1 * (1 + margin), F_FIX, m / 1e3)
        return (k * 3 * .65 / (8 * g * 1e6)) ** (1 / 3)
    put("   radius at T07: base %.2f; G -30/+30 %% %.2f %.2f; margin 8/11/12 %% %.2f %.2f %.2f" % (
        radius(), radius(17.5), radius(32.5), radius(margin=.08), radius(margin=.11), radius(margin=.12)))
    csv("ch30-r-radius.csv", "p,r", [(round(100 * x, 2), round(radius(margin=x), 2))
                                     for x in np.arange(.05, .1201, .002)])
    for eps, nme in ((1e-5, "small"), (2e-4, "operation"), (1e-3, "storm")):
        g = 75 / (1 + eps / 1e-4)
        k = k_rot(12, g, .35)
        put(f"   strain {eps:g} {nme}: G/G0 {1 / (1 + eps / 1e-4):.2f} G {g:.1f} K {k / 1e9:.0f} f"
            f" {st.frequency_with_foundation(F_FIX, k, m_eff, HUB):.4f}")
    rng = np.random.default_rng(30)
    for med, cov, nu in ((80, .3, .3), (25, .3, .35), (25, .5, .35)):
        g = med * np.exp(math.sqrt(math.log(1 + cov ** 2)) * rng.standard_normal(200000))
        k = 8 * g * 1e6 * 12 ** 3 / (3 * (1 - nu))
        put(f"   24 m base, median G {med} CoV {cov}: P(K < need) {np.mean(k < need):.3f}"
            f"; 417 t tower above the range {np.mean(k > beam_k(HIGH)):.2f}")
    p = pieces(WALLS, TOWER)
    zz = np.arange(100) + .5
    curv = H_P * 1e6 * (HUB - zz) / (E * p[:, 2])
    y = (curv * (HUB - zz)).sum()
    kt = k_rot(12, *SOIL["T07"])
    put(f"   deflection at peak thrust {y:.2f} m; rocking {95.5e6 / kt * 1e3:.2f} mrad = {95.5e6 / kt * 100:.3f} m")
    for dt in (5, 10, 15):
        put(f"   sun {dt} K: {12e-6 * dt * 1e4 / (2 * 3.75) * 1e3:.0f} mm")
    for r in (.8, .9, .95):
        put(f"   DAF r {r}: " + " ".join(f"{1 / math.hypot(1 - r * r, 2 * zt * r):.1f}" for zt in (.005, .02, .05)))


# ------------------------------------------------------------- C foundation
def foundation() -> None:
    m_d = M_D + H_D * DEPTH
    m_p = M_P + H_P * DEPTH
    put(f"C13 at the underside: production {m_p:.1f}, design {m_d:.1f} MN m")
    for d in (20, 24):
        r, area = d / 2, math.pi * d * d / 4
        for name, u in (("dry", 0.0), ("water at ground", 9.81 * area * DEPTH / 1e3)):
            v = WEIGHT[d]
            lo = GAMMA_W * v - u
            put(f"   d {d} {name}: U {u:.1f}; resisting {lo * r:.0f} ratio {lo * r / m_d:.2f}; slide"
                f" {lo * .36:.1f} MN ratio {lo * .36 / H_D:.1f}; e prod {m_p / (v - u):.2f} of {r / 4:.2f}")
            for g in (1.0, GAMMA_W):
                e, a, q = st.foundation_pressure((g * v - u) * 1e3, m_d * 1e3, r)
                put(f"      weight x{g}: e {e:.2f} m A' {a:.0f} of {area:.0f} m2 ({a / area:.2f}) q {q:.0f} kPa")
    a = st.effective_area_circle(12, 3.0)
    put(f"   hand: e 3 r 12 A' {a:.1f}")
    csv("ch30-r-aeff.csv", "x,a", [(round(x, 2), round(st.effective_area_circle(1, x) / math.pi, 4))
                                   for x in np.arange(0, 1.0, .04)])
    need = need_k(LOW, F_FIX, eff(TOWER_PUB)) / 1e9
    layer = {g: DEPTH_ROCK / (2 / 60 + (DEPTH_ROCK - 2) / g) for g in (25, 20)}
    part = 9.81 * math.pi * 3.0 / 1e3               # water 0.5 m below the ground, per r2
    for name, r, g, nu, wet, cost in (
            ("S1 dense", 10, 80, .30, 0, 620 * .288), ("S1 T07", 10, 25, .35, 0, 620 * .288),
            ("S1 wet", 10, 20, .35, 1, 620 * .288),
            ("S2 dense", 12, 80, .30, 0, 893 * .288), ("S2 T07", 12, 25, .35, 0, 893 * .288),
            ("S2 wet", 12, 20, .35, 1, 893 * .288),
            ("S3 T07", 12, layer[25], .35, 0, 893 * .288 + math.pi * 14 ** 2 * 2 * .045),
            ("S3 wet", 12, layer[20], .35, 1, 0)):
        k = k_rot(r, g, nu) / 1e9
        w = WEIGHT[2 * r] - wet * part * r * r
        put(f"C16 {name}: G {g:.1f} e/r {m_p / w / r:.3f} K {k:.0f} ({100 * (k / need - 1):+.0f} %) cost {cost:.0f};"
            f" f published {st.frequency_with_foundation(F_FIX, k * 1e9, eff(TOWER_PUB) * 1e3, HUB):.4f}"
            f" 417 t {tower_mode(WALLS, TOWER, k_rot=k * 1e9)[0]:.4f}")
    rock = 1 + 12 / (6 * DEPTH_ROCK)
    put(f"   rock {DEPTH_ROCK} m under the base: factor {rock:.2f}, K {rock * k_rot(12, 25, .35) / 1e9:.0f}")
    put(f"   S4 piles cost {560 * .288 + 24 * 6:.0f}")
    q, short = pile_limit()
    put(f"   pile test: limit {q:.0f} kN, elastic shortening {short:.1f} mm, shifted line {short + 9:.1f} mm")
    n, dia, v = 160, 4.3, (TOP_T + TOWER) * G / 1e3
    f = 4 * M_D / (n * dia) * 1e3 - v / n * 1e3
    put(f"C17 anchors: weight {v:.2f} MN; 4M/nD {4 * M_D / (n * dia) * 1e3:.0f}; F {f:.0f} kN; on the clamp"
        f" x0.86 = {.86 * f:.0f}; DEL {4 * DEL / (n * dia) * 1e3:.0f} kN -> bolt {.14 * 4 * DEL / (n * dia) * 1e3:.0f}")
    for p in (600, 1000, 1250, 1075):
        put(f"   preload {p}: opens at {p / .86:.0f}, ratio {p / .86 / f:.2f}")
    f2 = (4 * M_D / (120 * 4.30) - v / 120) * 1e3
    put(f"   flange bolts of the tower, 120 on 4.30 m: F {f2:.0f} kN; preload 1600 opens at {1600 / .88:.0f}")
    csv("ch30-r-joint.csv", "f,tight,slack", [(x, round(1250 + .14 * x if x < 1250 / .86 else x), x)
                                              for x in list(range(0, 1401, 100)) + [1453, 1600, 1800]])
    for lo, hi in ((4.0, 4.6), (3.9, 4.7)):
        a = math.pi / 4 * (hi ** 2 - lo ** 2)
        w = math.pi / 32 * (hi ** 4 - lo ** 4) / hi
        s1, s2 = (n * 1.25 + v) / a, M_D / w
        put(f"   grout {lo}-{hi}: A {a:.2f} m2 W {w:.2f} m3: {s1:.1f} + {s2:.1f} = {s1 + s2:.1f} MPa;"
            f" class 90 / 1.5 = {90 / 1.5:.0f}")
    x = np.linspace(2.75, 12, 20001)
    seg = np.trapezoid((x - 2.75) * 2 * np.sqrt(144 - x ** 2), x)
    net = 181 - (893 * 24 + 1152 * 18) / 452.4
    put(f"C18 slab: net pressure {net:.0f} kPa, static moment {seg:.0f} m3, over {2 * math.sqrt(144 - 2.75 ** 2):.1f} m:"
        f" {net * seg / (2 * math.sqrt(144 - 2.75 ** 2)) / 1e3:.2f} MN m/m; As {2.4e6 / (435e6 * .9 * 1.6) * 1e6:.0f} mm2/m"
        f" = {2.4e6 / (435e6 * .9 * 1.6) * 1e6 / 804.2:.2f} bars, spacing {1000 / (2.4e6 / (435e6 * .9 * 1.6) * 1e6 / 804.2):.0f} mm")


# ------------------------------------------------------------- D making, E line
def making() -> None:
    for p, (v, a, s) in enumerate(((32, 600, 9.5), (33, 620, 9.0), (31, 590, 10.5), (34, 660, 9.2),
                                   (32, 610, 7.0), (30, 560, 10.0)), 1):
        put(f"D25 pass {p}: {.8 * v * a / s / 1e3:.2f} kJ/mm")
    as_m48 = 1473.0
    put(f"D27 M48 preload 0.7 x 1000 x {as_m48:.0f}: {.7 * as_m48:.0f} kN; lowest " + " ".join(
        f"{.7 * as_m48 * (1 - x):.0f}" for x in (.25, .15, .10)))
    girth = math.pi * (src.TOWER[0][1] + src.TOWER[0][2]) / 2
    put(f"D26 section 1: ten cans, girth {girth:.1f} m, seams {9 * girth + 25:.0f} m, with the flange welds"
        f" {11 * girth + 25:.0f}")
    one = pieces(WALLS, TOWER)[:25, 3].sum() / 1e3
    put(f"   section 1: shell {one / FITTINGS:.0f} t, with fittings {one:.0f} t; chapter 47 plans 159 t")
    put(f"   lug: {124 * G * .65:.0f} kN for 124 t, {round(one) * G * .65:.0f} for {one:.0f} t,"
        f" {159 * G * .65:.0f} for 159 t")
    put("   life with DEL 26 instead of 30: " + " ".join(f"m {m}: {25 * (30 / 26) ** m:.0f}" for m in (3, 5)))
    days = np.array([7, 30, 60, 120, 240, 365])
    mm = np.array([6.0, 9.5, 11.0, 12.6, 14.1, 15.0])
    b, a = np.polyfit(np.log10(days), mm, 1)
    put(f"D29 settlement {b:.2f} log t + {a:.2f}; 25 yr {b * math.log10(9125) + a:.1f} mm")
    for k in (1, 3, 6):
        put(f"   loose {k}: sample 12 -> {1 - math.comb(120 - k, 12) / math.comb(120, 12):.2f},"
            f" 60 -> {1 - math.comb(120 - k, 60) / math.comb(120, 60):.2f}")


def tension(h1: float, w1: float, w2: float, dt: float, ea: float = 26e6, al: float = 19e-6,
            span: float = 300.0) -> float:
    """Horizontal tension after a change of load and temperature (N): the wire's
    length from sag equals its length from stretch and heat."""
    lo, hi = 1e3, 2e5
    c = h1 - ea * w1 ** 2 * span ** 2 / (24 * h1 ** 2) - ea * al * dt
    for _ in range(80):
        h = (lo + hi) / 2
        if h - ea * w2 ** 2 * span ** 2 / (24 * h ** 2) - c > 0:
            hi = h
        else:
            lo = h
    return h


EARTH = 15 / 35                       # tension of the earth wire over a phase wire


def bend(t_kn: float, angle: float) -> float:
    """Sideways force (kN) of three phase wires and the earth wire at a bend."""
    return 2 * (3 + EARTH) * t_kn * math.sin(math.radians(angle / 2))


def storm_tension() -> float:
    """Tension of a phase wire (kN) in the design storm, at 15 degrees."""
    q = .545 * (41.1 * 2 ** .11) ** 2
    return tension(19e3, 11, math.hypot(11, q * .024), 0) / 1e3


PILE_TEST = ((0, 0), (600, 2.0), (1200, 4.3), (1800, 6.9), (2400, 15.4), (3000, 31.4))   # kN, mm


def pile_limit(offset: float = 4 + 600 / 120, stiff: float = 30e9 * math.pi * .09 / 14) -> tuple:
    """Load (kN) where the settlement curve meets the shifted elastic line,
    and the elastic shortening there (mm)."""
    q, s = np.array(PILE_TEST).T
    x = np.linspace(0, 3000, 30001)
    gap = np.interp(x, q, s) - (x * 1e6 / stiff + offset)
    i = int(np.argmax(gap >= 0))
    return float(x[i]), float(x[i] * 1e6 / stiff)


def bus_currents() -> dict:
    """Fault current today (kA, chapter 26) and its peak (chapter 24)."""
    unit = l26.K_CONV * l26.amp(5)
    bus = {"33 kV open": (l26.ik_bus(1500) + l26.i_conv(11) + 2 * unit) / 1e3,
           "33 kV closed": (l26.ik_bus(1500, True) + l26.i_conv(22) + 4 * unit) / 1e3}
    bus = {k: round(v, 1) for k, v in bus.items()}          # as printed there
    out = {k: (v, cables.peak_ka(v, 14)) for k, v in bus.items()}
    out["132 kV"] = (7.2, cables.peak_ka(7.2, 15))
    return out


def line() -> None:
    v = 41.1 * 2 ** .11
    q = .545 * v ** 2
    w = q * .024
    tot = 3 * w * .3 + w / 2 * .3 + 8
    put(f"E31 gust {v:.1f} q {q:.0f} wire {w:.1f} N/m x300 {w * .3:.2f} kN earth {w * .15:.2f} total {tot:.1f};"
        f" at 24 m {tot * 24:.0f} kN m")
    put(f"   tension: storm at 15 C {tension(19e3, 11, math.hypot(11, w), 0) / 1e3:.1f} kN;"
        f" calm at -9 C {tension(19e3, 11, 11, -24) / 1e3:.1f}; calm 75 C {tension(19e3, 11, 11, 60) / 1e3:.1f}")
    storm = storm_tension()
    days = (("every day", 19.0), ("cold night", tension(19e3, 11, 11, -24) / 1e3), ("storm", storm))
    put(f"   first draft design 35 kN: tower {bend(35, 86):.0f}, legs {bend(35, 86) * 24 / 2 ** .5 / 8 - 45:.0f}")
    for name, t in days:
        f = bend(t, 86)
        leg = f * 24 / (math.sqrt(2) * 8)
        put(f"E32 {name}: T {t:.1f} earth {EARTH * t:.1f} kN; bend 86: phase {2 * t * math.sin(math.radians(43)):.1f}"
            f" tower {f:.1f} x{f / tot:.1f} of {tot:.1f}; M {f * 24:.0f}; leg {leg:.0f} uplift {leg - 45:.0f}")
    for a in (30, 40, 44, 45, 86, 43):
        put(f"E32 storm, angle {a}: phase {2 * storm * math.sin(math.radians(a / 2)):.1f} tower {bend(storm, a):.1f} kN"
            f" x{bend(storm, a) / tot:.1f}")
    pull = bend(storm, 86)
    for b in (6, 8, 10):
        leg = pull * 24 / (math.sqrt(2) * b)
        put(f"   legs base {b}: M {pull * 24:.0f} diagonal {leg:.0f} uplift {leg - 45:.0f}; square to a face"
            f" {pull * 24 / (2 * b):.0f}")
    csv("ch30-r-angle.csv", "a,f", [(a, round(bend(storm, a), 1)) for a in range(0, 101, 5)])
    tc = tension(19e3, 11, 11, -24)
    for d in (0, 5, 10, 15, 20, 25):
        put(f"E33 hollow {d}: weight span {300 - 2 * tc * d / (11 * 300):.0f} m")
    put(f"   zero at {11 * 300 ** 2 / (2 * tc):.1f} m")
    for ws in (300, 200, 100):
        put(f"   swing weight span {ws}: {math.degrees(math.atan(w * 300 / (11 * ws + 300))):.0f} deg")
    put(f"E34 transformer V {95 * G * .625:.0f} kN M {95 * G * .625 * 2.0:.0f} resist {95 * G * 2.25:.0f};"
        f" friction .3: {95 * G * .3:.0f} kN; tips from Sa {2.25 / 2.0:.2f} g")
    now = bus_currents()
    for nme, ip, a in (*((k, v[1], 2.5 if k[:3] == "132" else .5) for k, v in now.items()),
                       ("33 kV gear", 63, .5), ("132 kV gear", 31.5 * 2.6, 2.5)):
        f = 2e-7 * (ip * 1e3) ** 2 / a
        put(f"   {nme}: ik {now[nme][0] if nme in now else 0:.1f} ip {ip:.1f} kA {f:.0f} N/m; middle bar of three {.866 * f:.0f}")
    for k in (4000, 900, 20000, 80000):
        f = math.sqrt(k * 1e3 / 1800) / (2 * math.pi)
        t = 1 / f
        sa = .25 if t < .03 else .25 * (1 + 1.5 * (t - .03) / .07) if t < .1 else .625
        put(f"   breaker k {k}: f {f:.1f} Hz Sa {sa:.2f} g V {1.8 * G * sa:.1f} kN")


def main() -> None:
    for step in (loads, pv, tower, frequency, foundation, making, line):
        step()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
