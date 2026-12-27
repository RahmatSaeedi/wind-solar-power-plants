"""Answers of the exercises, project steps and self-tests of chapter 30.

    python -m companion.ch30.exercises

Writes companion/ch30/expected/exercises.txt. Teaching values only.
"""
from __future__ import annotations

import math

from companion.ch30 import lessons as L
from companion.ch30.common import EXPECTED
from plantp import structures as st

G, E = 9.81, 210e9
NEED = L.need_k(L.LOW, .215, L.eff(L.TOWER_PUB)) / 1e9      # published tower, GN m/rad
OUT: list[str] = []


def put(line: str) -> None:
    OUT.append(line)


def broms(kp, length, e, gamma=18.0, d=0.15):
    return kp * gamma * d * length ** 3 / (2 * (e + length))


def sn(ds, cat=71.0):
    knee = cat * 0.4 ** (1 / 3)
    return 5e6 * (knee / ds) ** (3 if ds >= knee else 5)


def numbers() -> None:
    put(f"11 design at underside {1.35 * (120 + 1.0 * 3):.1f} MN m")
    b = 0.7 / math.hypot(1.7 * .08, .25)
    put(f"12 beta {b:.2f} P {0.5 * math.erfc(b / 2 ** .5):.1e}")
    v = 45 * 8 ** .11
    put(f"13 v80 {v:.1f} q {.545 * v * v:.0f}; ratio to 41.1: {(45 / 41.1) ** 2:.2f}")
    vc = .9 * 3.4 / .2
    hub = L.datapack.load_hourly()["ws_100m_ms"].to_numpy()
    n = int(((hub > .85 * vc) & (hub < 1.15 * vc)).sum())
    put(f"14 lock-in {vc:.1f} m/s, hours {n} = {n / 87.6:.1f} %")
    put(f"15 Sa {.625 * .6 / .9:.3f} V {2.5 * G * .625 * .6 / .9:.1f} kN")
    r, t = 2.0, .036
    s = 120 / (math.pi * r * r * t) + 5 / (2 * math.pi * r * t)
    el = .4 * .605 * 210e3 * t / r
    cap = 1 / (1 / el + 1 / 345)
    put(f"16 stress {120 / (math.pi * r * r * t):.0f} + {5 / (2 * math.pi * r * t):.0f} = {s:.0f}; el {el:.0f}"
        f" cap {cap:.0f} use {s / cap:.2f}")
    ds = 1.15 * 24 / .5
    put(f"17 range {ds:.1f} N {sn(ds):.2e} D {1e7 / sn(ds):.2f}")
    d1, d2 = 1e6 / sn(60), 2e7 / sn(35)
    put(f"18 N {sn(60):.2e} {sn(35):.2e} D {d1:.2f} + {d2:.2f} = {d1 + d2:.2f}")
    m = 271 + .24 * 417
    fr = math.sqrt(250e9 / (m * 1e3 * 1e4)) / (2 * math.pi)
    f = st.frequency_with_foundation(.230, 250e9, m * 1e3, 100)
    put(f"19 m {m:.0f} f_rot {fr:.2f} f {f:.4f}; over 1P {100 * (f / L.P1 - 1):.1f} under 3P {100 * (1 - f / .25):.1f}")
    a = math.pi * 121
    u = 9.81 * a * 1.5 / 1e3
    put(f"20 A {a:.0f} U {u:.1f} M_R {(0.9 * 41.5 - u) * 11:.0f} ratio {(0.9 * 41.5 - u) * 11 / 190.2:.2f}"
        f" e prod {95.5 / (41.5 - u):.2f} of 2.75")
    put(f"21 A' {st.effective_area_circle(12, 4.5):.0f} q {42300 / st.effective_area_circle(12, 4.5):.0f}")
    k = st.rotational_stiffness(40e6, 11, .3) / 1e9
    put(f"22 K {k:.0f} {100 * (k / NEED - 1):.0f} %")
    ft = 4 * 150 / (140 * 4.5) - 6 / 140
    put(f"23 F {1e3 * ft:.0f} preload left {1.2 * .86 * 1e3 * ft:.0f} at start {1.2 * .86 * 1e3 * ft / .85:.0f}")
    put(f"24 {2e-6 * 210e3 * 30:.1f} MPa {2e-6 * 210e3 * 30 * 2676 / 1e3:.0f} kN = {2e-6 * 210e3 * 30 * 2.676 / 12.5:.1f} %")
    put(f"25 side {broms(3.5, 2.4, 1.2):.1f} up {15 * .55 * 2.4:.1f}")
    w, sp = 883, 4.4
    put(f"26 M {w * sp ** 2 / 8 / 1e3:.2f} stress {w * sp ** 2 / 8 / 19:.0f} y"
        f" {5 * w * sp ** 4 / (384 * E * 142e-8) * 1e3:.1f} limit {sp * 5:.0f}")
    put(f"27 zinc {120 / 6:.0f} yr wall {3 - 2 * .03 * 5:.2f} mm")
    f = 2 * (3 * 30 + 12) * math.sin(math.radians(30))
    put(f"28 F {f:.0f} M {f * 22:.0f} leg {f * 22 / (math.sqrt(2) * 7):.0f} uplift {f * 22 / (math.sqrt(2) * 7) - 45:.0f}")
    ws = 280 - 2 * 22200 * 12 / (11 * 280)
    put(f"29 weight span {ws:.0f} vertical {11 * ws / 1e3:.2f} kN zero at {11 * 280 ** 2 / 44400:.1f} m")
    put(f"30 twist {12 / 5.9:.2f} mrad corner {12 / 5.9 * 2.278:.1f} mm")
    c = 893 * .30 + 57 * 1.9 + 417 * 2.0
    put(f"31 {893 * .3:.0f} + {57 * 1.9:.0f} + {417 * 2} = {c:.0f} t; per year {15989 * .5:.0f}; months {c / 7994.5 * 12:.1f}")
    put(f"32 top metre {math.pi / 4 * 5.5 ** 2:.1f} m3 = {100 * math.pi / 4 * 5.5 ** 2 / 893:.1f} %")
    put(f"34 G {5.5 / (2 / 60 + 3.5 / 25):.1f}; half-space 60 MPa K {st.rotational_stiffness(60e6, 12, .35) / 1e9:.0f}")
    put(f"35 fractile {21 - 1.922 * 3.5:.1f}")
    put(f"36 fractile {73.0 - 1.645 * 4.4:.1f}")
    put(f"39 sun 10 K {12e-6 * 10 * 1e4 / 7.5 * 100:.0f} cm")
    # 41: the mound over the base is taken away (tower of 417 t, water at the ground)
    v = L.weight(24, 417) - (L.CONCRETE[24] + L.SOIL_V[24] - L.pit(24)) * 18 / 1e3
    u = 9.81 * L.pit(24) / 1e3
    put(f"41 weight {L.weight(24, 417):.1f} to {v:.1f}; U {u:.1f}; e {95.5 / (v - u):.2f} of 3.00;"
        f" ratio {(.9 * v - u) * 12 / 190.2:.2f}")
    # 42: a table of three rows on the same twelve posts
    n = 104.1 * 1.5
    a = math.radians(25)
    up, si = (1.5 * n * math.cos(a) - 43.5) / 12, 1.5 * n * math.sin(a) / 12
    put(f"42 up {up:.1f} side {si:.1f}; x2 {2 * up:.1f} {2 * si:.1f}; L up {2 * up / 13.75:.2f};"
        + "".join(f" side at {d}: {broms(3, d, 1.6):.1f}" for d in (2.4, 2.5, 2.6)))
    put(f"43 throat {.707 * 12:.1f} mm; bolts {60 / (2 * .3 * 80):.2f}, with 1.25: {75 / 48:.2f}")
    put(f"44 grout {1800 / 25:.0f} h; bund 1.5 m {1000 * G * 1.5 ** 3 / 6 / 1e3:.1f} kN m/m")


def steps() -> None:
    put(f"S1 30/688 t weight {30 * G / 1e3 / 48.9 * 100:.1f} %")
    put(f"S2 beta {.8 / math.hypot(.18, .3):.2f}")
    put(f"S3 gust 20 m {41.1 * 2 ** .11:.1f}")
    put(f"S4 chimney {.8 * 2 / .2:.0f} m/s")
    put(f"S5 {2 * G * .625 * .5:.1f} kN")
    put(f"S6 {.545 * 900 * 134.3 * 1.2 / 1e3:.0f} kN")
    put(f"S7 {.4 * .605 * 210e3 * .03 / 2:.0f} MPa")
    put(f"S8 D at 27: {1e7 / sn(44.86 * .9):.2f}")
    put(f"S9 f {st.frequency_with_foundation(.215, 100e9, 352.6e3, 100):.4f}")
    put(f"S10 3P x0.9 {.9 * 3 * 5.3 / 60:.4f}")
    put(f"S10b 120 m {12e-6 * 10 * 14400 / 7.5 * 100:.0f} cm")
    u = 9.81 * 452.4 * 1.5 / 1e3
    put(f"S11 U {u:.1f} ratio {(.9 * L.WEIGHT[24] - u) * 12 / 190.2:.2f}")
    put(f"S12 share {st.effective_area_circle(12, 6) / (math.pi * 144):.2f}")
    k = st.rotational_stiffness(25e6, 13, .35) / 1e9
    put(f"S13 K {k:.0f} +{100 * (k / NEED - 1):.0f} %")
    put(f"S14 G {5.5 / (3 / 60 + 2.5 / 25):.1f}")
    put(f"S15 {800 / .86:.0f}")
    put(f"S16 As {1.8e6 / (.9 * 1.6 * 435):.0f} bars {1.8e6 / (.9 * 1.6 * 435) / 804:.1f}")
    put(f"S17 {4 + 900 / 120:.1f} mm")
    put(f"S18 {broms(3, 1.8, 1.2):.1f}")
    put(f"S19 {22 - 1.922 * 1.5:.1f}")
    put(f"S20 zinc 17 yr wall {3 - .08 * 8:.2f}")
    put(f"S21 {9 * (50 / 18) ** 2:.0f} yr")
    put(f"S22 {883 * 25 / 8 / 19:.0f} MPa {5 * 883 * 625 / (384 * E * 142e-8) * 1e3:.1f} mm")
    put(f"S23 design angle with 1.4:"
        f" {math.degrees(math.atan(math.tan(math.radians(30.8)) / 1.4)):.1f} deg")
    put(f"S24 {.8 * 33 * 640 / 8.2 / 1e3:.2f} kJ/mm")
    put(f"S25 limit {100 * (.04 + 3 * math.sqrt(.04 * .96 / 80)):.1f} % week {100 * 9 / 80:.1f} %")
    put(f"S26 {.8 * 1031:.0f} kN; life {25 * (30 / 28) ** 3:.0f} yr")
    put(f"S28 {3 * 25.7 * .25:.1f} kN")
    f = L.bend(L.storm_tension(), 30)
    put(f"S29 {f:.0f} kN x{f / 35:.1f}")
    ws = 300 - 2 * 22200 * 15 / 3300
    put(f"S30 {ws:.0f} m {11 * ws / 1e3:.1f} kN")
    put(f"S31 panel b/h {.3 / 1.2:.2f}")
    # fading examples
    q = .545 * 45 ** 2
    put(f"X1 q {q:.0f}")
    m_d = 1.35 * (110 + .95 * 3)
    v = 38.0
    put(f"X1 base 22 m: M_d {m_d:.0f}; e {m_d / v:.2f}; A' {st.effective_area_circle(11, m_d / v):.0f}"
        f" q {v * 1e3 / st.effective_area_circle(11, m_d / v):.0f}; resist {.9 * v * 11:.0f} ratio {.9 * v * 11 / m_d:.2f};"
        f" e prod {80 / v:.2f} of 2.75; K {st.rotational_stiffness(50e6, 11, .3) / 1e9:.0f}"
        f" f {st.frequency_with_foundation(.24, st.rotational_stiffness(50e6, 11, .3), 330e3, 95):.4f}")
    n = 1.2 * .5 * 1.09 * 34.4 ** 2 * 134.3 / 1e3
    for deg in (25, 15):
        a = math.radians(deg)
        up, si = (1.5 * n * math.cos(a) - 29) / 12, 1.5 * n * math.sin(a) / 12
        put(f"X2 tilt {deg}: up {up:.1f} side {si:.1f}; x2 {2 * up:.1f} {2 * si:.1f}; L up {2 * up / (25 * .55):.2f};"
            f" side at 1.6 {broms(3, 1.6, 1.2):.1f} 1.7 {broms(3, 1.7, 1.2):.1f} 2.1 {broms(3, 2.1, 1.2):.1f}")
    pk = math.radians(30.8)
    td = math.tan(pk) / 1.25
    pd = math.atan(td)
    nq = math.tan(math.pi / 4 + pd / 2) ** 2 * math.exp(math.pi * td)
    ng, gam = 2 * (nq + 1) * td, 19 - 9.81
    e = 190.2 / 27.9
    be, le = 2 * (12 - e), 2 * math.sqrt(144 - e * e)
    bw = math.sqrt(st.effective_area_circle(12, e) * be / le)
    put(f"T07 design soil: tan {td:.3f} phi {math.degrees(pd):.1f} Nq {nq:.1f} Ng {ng:.1f} B' {bw:.1f}"
        f" q_d {gam * 3.5 * nq + .4 * gam * bw * ng:.0f} kPa")
    put(f"storm characteristic at the underside {136.7 + 3.5 * 1.185:.1f}: e {140.8 / 48.2:.2f} {140.8 / 32.7:.2f}")
    for g in (32e6, 27e6):
        put(f"news G {g / 1e6:.0f}: K {st.rotational_stiffness(g, 12, .35) / 1e9:.0f}"
            f" {100 * (st.rotational_stiffness(g, 12, .35) / 1e9 / NEED - 1):.0f} %")
    put(f"news line {2 * (3 * 30 + 13) * math.sin(math.radians(43)):.0f} kN")
    for angle in (43, 86):
        f = L.bend(L.storm_tension(), angle)
        leg = f * 24 / (math.sqrt(2) * 8)
        put(f"X3 angle {angle}: {f:.0f} kN leg b 8 {leg:.0f} uplift {leg - 45:.0f}")


def main() -> None:
    numbers()
    steps()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
