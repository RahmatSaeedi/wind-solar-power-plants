"""Chapter 4 (rewrite 2026-12): numbers printed in the lessons.

Run from the project root:   python -m companion.ch04.lessons
Writes companion/ch04/expected/lessons.txt and diagrams/data/ch04-r-*.csv.
Data: Plant P Reference Data Pack 1.0.0 (synthetic year), scenario S0.
Turbine values follow chapters 11 and 30, transformer values chapter 43,
fault currents chapters 23-24. Joint, contact and ageing values are teaching values.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion.ch03 import lessons as c3  # noqa: E402
from plantp import datapack, materials as mt, physics as ph  # noqa: E402

HERE = Path(__file__).resolve().parent
G0 = 9.81
RHO = 1.056                                   # kg/m3, mean site density
AREA = math.pi * 75.0 ** 2
CT, CP = 0.852, 0.485                         # chapter 11, best operating point
OMEGA = 11.5 * 2 * math.pi / 60               # rad/s at rated power
TOP_T, TOWER_T, BLADE_T = 271.0, 340.0, 22.0  # t
ETA = (("gearbox", 0.98), ("generator", 0.975), ("converter", 0.985), ("transformer", 0.99))
CU, AL = (1.72e-8, 0.00393), (2.82e-8, 0.00403)     # ohm m at 20 C, 1/K
H_AIR = 10.0                                  # W/(m2 K), convection and radiation together
I_N1 = 1102.0                                 # A, one 63 MVA transformer at 33 kV
HA_JOINT, K0, EA, T_FAIL = 1.5, 0.08, 70e3, 105.0   # W/K above the bar, 1/a at 40 C, J/mol, C
R_GAS = 8.314
table = c3.table


def section_current(frame):
    """Current of one half of the 33 kV bus (A): half of the plant."""
    _, _, p = c3.plant_power(frame)
    return np.asarray(p) * 1e6 / (math.sqrt(3) * 33e3 * 0.95) / 2


def bar(metal, width, thick):
    """(resistance at 20 C in ohm/m, cooled surface in m2/m)"""
    return metal[0] / (width * thick), 2 * (width + thick)


def bar_temperature(i, metal, width, thick, t_room):
    """Steady temperature with resistance that grows with temperature."""
    r20, surface = bar(metal, width, thick)
    k = np.asarray(i, dtype=float) ** 2 * r20 / (H_AIR * surface)
    return t_room + k * (1 + metal[1] * (np.asarray(t_room) - 20)) / (1 - k * metal[1])


def growth_rate(temp_c):
    """Growth of the contact resistance per year at the joint temperature."""
    return K0 * np.exp(EA / R_GAS * (1 / 313.15 - 1 / (np.asarray(temp_c) + 273.15)))


def joint_life(r0, current, room, years=30, cooling=HA_JOINT):
    """Joint heated above its own bar (80 x 10 copper), which is above the room.

    (age in years when the joint passes 105 C or None, yearly maxima, final resistance)"""
    r, tops = r0, []
    bar_t = np.asarray(bar_temperature(current, CU, 0.08, 0.01, room))
    for year in range(years):
        top = 0.0
        for d in range(365):
            s = slice(24 * d, 24 * d + 24)
            t = bar_t[s] + current[s] ** 2 * r / cooling
            top = max(top, float(t.max()))
            if t.max() > T_FAIL:
                return year + d / 365, tops + [top], r
            r *= math.exp(float(growth_rate(t).mean()) / 365)
        tops.append(top)
    return None, tops, r


def round_base(radius, concrete, backfill, moment, shear, depth=3.5):
    """(vertical force MN, eccentricity m, r/4)"""
    n = (concrete * 24 + backfill * 18) / 1e3 + (TOP_T + TOWER_T) * G0 / 1e3
    return n, (moment + shear * depth) / n, radius / 4


def group_a():
    q = 0.5 * RHO * 100
    thrust = q * AREA * CT
    p_mech = 5e6 / 0.94
    wind = 0.5 * RHO * AREA * 1000 / 1e6
    out = ["A. force, motion, air",
           f"  area {AREA:.0f} m2; q(10 m/s) {q:.1f} Pa; thrust {thrust / 1e3:.0f} kN = "
           f"{thrust / G0 / 1e3:.0f} t; moment at 100 m {thrust / 1e4:.1f} MN m; "
           f"weight above base {(TOP_T + TOWER_T) * G0 / 1e3:.2f} MN",
           f"  shaft {p_mech / 1e6:.2f} MW at {OMEGA:.4f} rad/s: {p_mech / OMEGA / 1e6:.2f} MN m; "
           f"generator {11.5 * 100.4:.0f} rpm {p_mech / OMEGA / 100.4 / 1e3:.1f} kN m; "
           f"tip {OMEGA * 75:.1f} m/s"]
    steps, x = [("wind", wind), ("rotor", wind * CP)], wind * CP
    for name, eta in ETA:
        x *= eta
        steps.append((name, x))
    out.append("  chain at 10 m/s (MW): " + ", ".join(f"{n} {v:.3f}" for n, v in steps)
               + f"; drive {math.prod(e for _, e in ETA):.3f}; heat {(wind * CP - x) * 1e3:.0f} kW")
    table("ch04-r-chain.csv", "k,p", enumerate(v for _, v in steps))
    m, length = BLADE_T * 1e3, 73.0
    inertia = 3 * m * length ** 2 / 6
    energy = 0.5 * inertia * OMEGA ** 2
    out += [f"  inertia 3 m L^2/6 = {inertia:.3e}, uniform rod {2 * inertia:.3e} kg m2; "
            f"energy {energy / 1e6:.1f} MJ = {energy / 3.6e6:.1f} kWh; H {energy / 5.5e6:.1f} s; "
            f"down to 80 % speed {0.36 * energy / 1e6:.1f} MJ = {0.36 * energy / 5e6:.1f} s of 5 MW",
            f"  blade: pull {m * OMEGA**2 * 22 / 1e3:.0f} kN, weight {m * G0 / 1e3:.0f} kN, "
            f"root moment {m * G0 * 22 / 1e6:.2f} MN m; turns in 20 a at 10 rpm {10 * 60 * 8760 * 20:.2e}",
            f"  air: p(1200) {float(ph.standard_pressure(1200)):.1f} hPa; exponent "
            f"{G0 / (287.05 * 0.0065):.2f}; rho(877 hPa, 15 C) {float(ph.air_density(877.2, 15)):.3f}",
            f"  table wind: q(30) {0.5 * 1.09 * 900:.0f} Pa, module {0.5 * 1.09 * 900 * 2.278 * 1.134 * 1.2 / 1e3:.2f} kN "
            f"against {28 * G0 / 1e3:.2f} kN; table 52 modules {52 * 0.5 * 1.09 * 900 * 2.583 * 1.2 / 1e3:.0f} kN"]
    z = np.linspace(0, 100, 2001)
    diam = 4.5 - 1.5 * z / 100
    for v, rho in ((10.0, RHO), (36.6, 1.15)):
        load = 0.5 * rho * (v * (z / 100) ** 0.171) ** 2 * 0.6 * diam
        out.append(f"  tower drag at {v} m/s: {np.trapezoid(load, z) / 1e3:.1f} kN, "
                   f"{np.trapezoid(load * z, z) / 1e6:.2f} MN m")
    w_t = 10.82 * 2 * math.pi / 60 * 50
    w_n = 10 * 2 / 3
    w = math.hypot(w_t, w_n)
    phi = math.atan2(w_n, w_t)
    lift = 0.5 * RHO * w ** 2 * 2.0
    out.append(f"  section r 50 m: tangential {w_t:.1f}, axial {w_n:.2f}, W {w:.1f} m/s, phi {math.degrees(phi):.2f} deg; "
               f"L {lift:.0f}, D {lift / 100:.0f} N/m; drive {lift * (math.sin(phi) - 0.01 * math.cos(phi)):.0f}, "
               f"without drag {lift * math.sin(phi):.0f}, thrust {lift * (math.cos(phi) + 0.01 * math.sin(phi)):.0f} N/m")
    for r, conc, fill in ((10.0, 620.0, 800.0), (12.0, 893.0, 1152.0)):
        for case, mom, shear in (("production", 92.3, 0.92), ("storm", 184.6, 1.60)):
            n, e, lim = round_base(r, conc, fill, mom, shear)
            avg = n * 1e3 / (math.pi * r * r)
            out.append(f"  base r {r:.0f} m {case}: N {n:.1f} MN, e {e:.2f} m, r/4 {lim:.2f} m, "
                       f"mean pressure {avg:.0f} kPa, edge {avg * (1 + 4 * e / r):.0f} / {avg * (1 - 4 * e / r):.0f}, "
                       f"overturning factor {n * r / (mom + shear * 3.5):.2f}")
    return out


def group_b(day, year):
    hot = float(year["t_air_c"].max())
    out = ["B. heat",
           f"  power module 494 W: junction {45 + 494 * 0.0596:.1f} C; interface twice as resistive "
           f"{45 + 494 * (0.0596 + 0.0156):.1f} C"]
    g, ta = day["ghi_wm2"].to_numpy(), day["t_air_c"].to_numpy()
    k = int(np.argmax(g))
    tc = np.asarray(ph.pv_cell_temp_noct(ta, g, 45.0))
    out.append(f"  module at {k}: G {g[k]:.0f}, air {ta[k]:.1f}, cell {tc[k]:.1f} C, "
               f"{-0.35 * (tc[k] - 25):.1f} %; day {np.sum(g * -0.35 * (tc - 25)) / g.sum():.1f} %")
    r20, s = bar(CU, 0.08, 0.01)
    out.append(f"  bar Cu 80x10: {r20 * 1e6:.2f} uohm/m, {s:.2f} m2/m, runaway "
               f"{math.sqrt(H_AIR * s / (r20 * CU[1])):.0f} A")
    for i in (460.4, 920.8, 1102, 1600, 2000):
        kk = i * i * r20 / (H_AIR * s)
        t = float(bar_temperature(i, CU, 0.08, 0.01, 40.0))
        out.append(f"    {i:6.0f} A: {i * i * r20:6.2f} W/m (20 C), k {kk:.2f} K, k alpha {kk * CU[1]:.3f}, "
                   f"T {t:.1f} C, rise {t - 40:.1f} K")
    amps = np.arange(0, 2401, 50.0)
    table("ch04-r-heating.csv", "i,t,simple",
          zip(amps, bar_temperature(amps, CU, 0.08, 0.01, 40.0), 40 + amps ** 2 * r20 / (H_AIR * s)))
    cap = 8960 * 385 * 8e-4
    tau = cap / (H_AIR * s)
    t0, t1 = (float(bar_temperature(i, CU, 0.08, 0.01, 40.0)) for i in (921, 2000))
    tau2 = tau / (1 - 2000 ** 2 * r20 * CU[1] / (H_AIR * s))
    out.append(f"  bar heat capacity {cap:.0f} J/(K m), tau {tau / 60:.1f} min (with feedback at 2000 A "
               f"{tau2 / 60:.1f}); 921 -> 2000 A: {t0:.1f} -> {t1:.1f} C; after 10/30/60 min "
               + ", ".join(f"{t1 + (t0 - t1) * math.exp(-m * 60 / tau2):.1f}" for m in (10, 30, 60)))
    mins = np.arange(0, 151, 3.0)
    table("ch04-r-overload.csv", "m,t", zip(mins, t1 + (t0 - t1) * np.exp(-mins * 60 / tau2)))
    kal = ph.adiabatic_k(2700 * 897.0, 2.82e-8, 228.0) / 1e6
    kcu = ph.adiabatic_k(8960 * 385.0, 1.72e-8, 234.5) / 1e6
    ln = math.log((250 + 228) / (90 + 228))
    out.append(f"  fault: K Al {kal:.0f}, Cu {kcu:.0f} A s^0.5/mm2; 90->250 C: {kal * math.sqrt(ln):.0f}; "
               f"240 mm2, 12.5 kA, 1 s -> "
               f"{ph.adiabatic_final_temp(12.5e3, 1.0, 240e-6, 90, 2700 * 897.0, 2.82e-8, 228.0):.0f} C; "
               f"time to 250 C {(kal * math.sqrt(ln) * 240 / 12.5e3) ** 2:.2f} s")
    out.append("  camera set 0.95, room 30, joint 80 C: " + ", ".join(
        f"eps {e}: {ph.apparent_temperature(80, e, 0.95, 30):.1f}" for e in (0.95, 0.6, 0.2, 0.05))
        + f"; peak wavelength at 80 C {ph.wien_peak_um(353.15):.1f} um")
    dt = 65.7 + 8.6
    out.append(f"  rail 29.5 m, {dt:.1f} K: {29.5e3 * 12e-6 * dt:.1f} mm; held: {210e3 * 12e-6 * dt:.0f} MPa; "
               f"Cu on Si 100 K: strain {14.4e-6 * 100:.2e}, {110e3 * 14.4e-4:.0f} MPa")
    loss = 5e6 * (1 / 0.985 - 1)
    out.append(f"  block 5 MW, 98.5 %: {loss / 1e3:.0f} kW; air for 15 K: sea {ph.air_flow_for_heat(loss, 15, 1.2):.2f}, "
               f"site {ph.air_flow_for_heat(loss, 15, 1.05):.2f} m3/s; fan power x {(1.2 / 1.05) ** 2:.2f}; "
               f"hottest hour {hot:.1f} C")
    delta = (year["p_hpa"] / 1013.25) * (293.15 / (year["t_air_c"] + 273.15))
    out.append(f"  relative air density: mean {delta.mean():.3f}, lowest {delta.min():.3f}")
    heat = 3 * 250 ** 2 * 0.160e-3
    out.append(f"  cable 250 A: {heat:.1f} W/m; soil rise at 0.8 m, 80 mm: " + ", ".join(
        f"rho {r}: {ph.kennelly_resistance(r, 0.8, 0.08):.3f} K m/W {heat * ph.kennelly_resistance(r, 0.8, 0.08):.0f} K"
        for r in (0.7, 1.0, 2.5)) + f"; sun {0.6 * 1000 * 0.08:.0f} W/m")
    return out


def group_c():
    u0 = 33e3 / math.sqrt(3)
    cap = 2 * math.pi * 8.854e-12 * 2.3 / math.log(1.8)
    out = ["C. fields, light, waves",
           f"  coax U0 {u0 / 1e3:.2f} kV: E in {ph.coax_field(u0, .010, .010, .018) / 1e6:.2f}, out "
           f"{ph.coax_field(u0, .018, .010, .018) / 1e6:.2f}, mean {u0 / 8e3:.2f} kV/mm; C {cap * 1e9:.3f} uF/km, "
           f"Ic {2 * math.pi * 50 * cap * u0 * 1e3:.2f} A/km, dielectric loss {mt.dielectric_loss_w_per_m(u0, 50, cap, 4e-4) * 1e3:.1f} W/km"]
    ip, i_n = 32.0e3, 920.8 * math.sqrt(2)
    out.append(f"  bars 0.25 m: fault peak {ip / 1e3} kA {ph.parallel_force_per_m(ip, ip, .25):.0f} N/m; normal peak "
               f"{i_n:.0f} A {ph.parallel_force_per_m(i_n, i_n, .25):.2f} N/m; current x {ip / i_n:.1f}, force x {(ip / i_n) ** 2:.0f}")
    core = 110 / (4.44 * 50 * 1.7)
    out.append(f"  core: 110 V a turn, 1.7 T -> {core:.3f} m2; turns {33e3 / 110:.0f}, {132e3 / math.sqrt(3) / 110:.1f}; "
               f"+10 % voltage {1.7 * 1.1:.2f} T; sheet 0.27/0.35: {(0.27 / 0.35) ** 2:.2f}; magnetising peak " + ", ".join(
                   f"gap {g} mm {ph.magnetising_current(1.7, 6.0, 30000, g / 1e3, 300):.2f} A" for g in (0, .2, 1.0)))
    out.append("  skin: Cu {:.2f} mm, Al {:.2f} mm; ratio ".format(
        ph.skin_depth(1.72e-8, 50) * 1e3, ph.skin_depth(2.82e-8, 50) * 1e3) + ", ".join(
        f"{a}: {ph.ac_dc_ratio_round(math.sqrt(a / math.pi) / 1e3, 1.72e-8, 50):.3f}" for a in (240, 630, 1000, 2000)))
    table("ch04-r-skin.csv", "a,r", ((a, ph.ac_dc_ratio_round(math.sqrt(a / math.pi) / 1e3, 1.72e-8, 50))
                                      for a in range(50, 2051, 50)))
    out.append(f"  reactance: cable {2 * math.pi * 50 * ph.line_inductance_per_m(.05, .00874) * 1e3:.3f}, line "
               f"{2 * math.pi * 50 * ph.line_inductance_per_m(1.26, .009) * 1e3:.3f} ohm/km; poles at 11.5 rpm "
               f"{120 * 50 / 11.5:.0f}; 4 poles 1500 rpm")
    for d, t in ((4.0, 0.030), (4.4, 0.031)):
        sec = mt.tube_section(d, t)
        m_tower = 7850 * sec.area * 100
        k = 3 * 210e9 * sec.second_moment / 1e6
        m = TOP_T * 1e3 + 0.24 * m_tower
        out.append(f"  tower D {d} t {t * 1e3:.0f}: I {sec.second_moment:.3f} m4, k {k / 1e3:.0f} kN/m, "
                   f"m {m / 1e3:.0f} t, f1 {math.sqrt(k / m) / 2 / math.pi:.3f} Hz (1P {11.5 / 60:.3f}, 3P {11.5 / 20:.3f})")
    rpm = np.arange(0, 13.1, 0.5)
    table("ch04-r-campbell.csv", "rpm,p1,p3", zip(rpm, rpm / 60, rpm / 20))
    ds = [math.hypot(800 + 1050 * c, 750 * r) for c in range(4) for r in (-1, 0, 1)]
    lv = [106 - 20 * math.log10(d) - 8 for d in ds]
    near = sorted(lv)[-3:]
    out.append("  sound 106 dB(A), hemisphere: " + ", ".join(f"{d} m {106 - 20 * math.log10(d) - 8:.1f}" for d in (250, 500, 1000))
               + f"; farm: nearest {max(lv):.1f}, farthest {min(lv):.1f} ({max(ds):.0f} m), all {ph.sum_levels_db(lv):.1f}, "
               f"three nearest {ph.sum_levels_db(near):.1f}, without the nearest {ph.sum_levels_db(sorted(lv)[:-1]):.1f}")
    e = 40e6 * 3600
    rotor = 0.5 * 3 * 22e3 * 73 ** 2 / 6 * OMEGA ** 2
    out.append(f"  40 MWh: water 100 m {e / G0 / 100 / 1e3:.0f} t; rotors {e / rotor:.0f}; cells of 1.005 kWh "
               f"{40e3 / 1.0048:.0f}; LFP {96485 / 3.6 / 157.76:.0f} mAh/g; heat 157 A {157 ** 2 * .25e-3:.2f} W a cell, "
               f"{39936 * 157 ** 2 * .25e-3 / 1e3:.0f} kW")
    out.append(f"  photon 1.12 eV: {1239.84 / 1.12:.0f} nm; share above gap {ph.planck_fraction_above(1.12):.3f}; "
               f"ultimate {ph.ultimate_efficiency(1.12):.3f}")
    return out


def bolt_line(d, p, d2, a_s, torque):
    """M-bolt: preload for three friction factors and stress while tightening."""
    f = {k: torque / (k * d) for k in (0.15, 0.20, 0.25)}
    return f, p / (2 * math.pi * 0.20 * d * 1e3), f[0.20] * 1e3 / a_s


KNEE = 71 * (2 / 5) ** (1 / 3)                 # MPa, range at 5e6 cycles


def two_slope_life(s_mpa):
    """Cycles to failure of a class-71 weld: slope 3, then slope 5 beyond 5e6 cycles."""
    s_mpa = np.asarray(s_mpa, dtype=float)
    return np.where(s_mpa >= KNEE, 2e6 * (71 / s_mpa) ** 3, 5e6 * (KNEE / s_mpa) ** 5)


def group_d():
    out = ["D. behaviour of materials"]
    sec = mt.tube_section(4.5, 0.046)
    w = sec.second_moment / 2.25
    mom, axial = 79.5e6, (TOP_T + TOWER_T) * 1e3 * G0
    out.append(f"  tower base 4.5 m x 46 mm: A {sec.area:.3f} m2, I {sec.second_moment:.3f} m4, W {w:.3f} m3; "
               f"bending {mom / w / 1e6:.0f} MPa, axial {axial / sec.area / 1e6:.1f} MPa; solid bar of equal area: "
               f"d {math.sqrt(4 * sec.area / math.pi):.2f} m, bending {mom / (math.pi * (4 * sec.area / math.pi) ** 1.5 / 32) / 1e6:.0f} MPa")
    f, share, sig = bolt_line(0.012, 1.75, 10.863, 84.3, 70.0)
    tau = 16 * (f[0.20] * (0.16 * 1.75 + 0.58 * 0.15 * 10.863) / 1e3) / (math.pi * (10.36e-3) ** 3) / 1e6
    out.append("  M12, 70 N m: " + ", ".join(f"K {k}: {v / 1e3:.1f} kN" for k, v in f.items())
               + f"; share that stretches {100 * share:.1f} %; stress {sig / 1e3:.0f} MPa; torsion {tau:.0f} MPa; "
               f"equivalent {mt.von_mises(sig / 1e3, tau):.0f} MPa")
    pull = 4 * 92.3e3 / (120 * 4.3) - axial / 120 / 1e3
    out.append(f"  flange 120 bolts on 4.3 m: pull {pull:.0f} kN, bolt feels {0.12 * pull:.0f} kN; loose x {1 / 0.12:.1f}, "
               f"damage x {(1 / 0.12) ** 3:.0f}")
    rng = np.arange(10, 81, 10)
    cnt = np.array([2e8, 3e7, 6e6, 1.5e6, 4e5, 1e5, 2e4, 4e3])
    life = mt.basquin_cycles(rng, 71, 2e6, 3)
    out.append("  fatigue shares: " + ", ".join(f"{s}: {n / q:.3f}" for s, n, q in zip(rng, cnt, life))
               + f"; sum {np.sum(cnt / life):.2f}; +10 % {1.1 ** 3 * np.sum(cnt / life):.2f}")
    table("ch04-r-damage.csv", "s,d", zip(rng, cnt / life))
    two = two_slope_life(rng)
    out.append("  two slopes: " + ", ".join(f"{s}: {n / q:.3f}" for s, n, q in zip(rng, cnt, two))
               + f"; sum {np.sum(cnt / two):.2f}; with cut-off {np.sum((cnt / two)[rng > 28.7]):.2f}; "
               f"range +10 % {np.sum(cnt / two_slope_life(1.1 * rng)):.2f}")
    out.append("  crack at 200 MPa: " + ", ".join(f"{k}: {1e3 * mt.critical_crack(k * 1e6, 200e6):.1f} mm" for k in (100, 50, 30)))
    out.append(f"  ageing: 70 kJ/mol x2 every {mt.halving_interval_k(70e3, 60):.1f} K near 60 C, 100 kJ/mol "
               f"{mt.halving_interval_k(100e3, 90):.1f} K near 90 C; 40 -> 60/80/100 C: "
               + ", ".join(f"{mt.arrhenius_factor(70e3, 40, t):.1f}" for t in (60, 80, 100)))
    temps = np.arange(20, 111, 2.0)
    table("ch04-r-rate.csv", "t,r", zip(temps, growth_rate(temps) / K0))
    out.append(f"  corrosion 0.1 A/m2: Zn {mt.faraday_loss_um_per_yr(.1, 65.38, 2, 7.14):.0f}, "
               f"Fe {mt.faraday_loss_um_per_yr(.1, 55.85, 2, 7.87):.0f} um/a; 85 um at 0.7/2/4: "
               + ", ".join(f"{85 / r:.0f}" for r in (0.7, 2, 4)) + " a")
    return out


def group_e():
    b, m = 1.64, 1.64 * 2700 / 8960
    force = 4 * 70 / (0.20 * 0.012)
    hard = 1e9
    touch = force / hard
    spot = lambda n: CU[0] / 2 * math.sqrt(math.pi * hard / (force * n))
    out = ["E-F. choice, making, inspection",
           f"  Al for Cu: area x {b}, mass x {m:.3f}, metal cost x {m * 2.6 / 9:.3f}",
           f"  contact: four M12, {force / 1e3:.0f} kN on copper of hardness 1 GPa: touching {touch * 1e6:.0f} mm2 of "
           f"{6400 - 4 * math.pi * 49:.0f} mm2 = {100 * touch / (6400e-6 - 4 * math.pi * 49e-6):.1f} %; one spot "
           f"{spot(1) * 1e6:.2f} uohm, ten spots {spot(10) * 1e6:.2f}; the 80 mm of bar {80e-3 * bar(CU, .08, .01)[0] * 1e6:.2f} uohm",
           "  force 1, 1/2, 1/4: resistance x 1, {:.2f}, {:.2f}".format(math.sqrt(2), 2)]
    return out


def puzzle(year):
    i = section_current(year)
    room = year["t_air_c"].to_numpy() + 15.0
    out = [f"F9. joint: largest {i.max():.0f} A, mean {i.mean():.0f} A, rms {np.sqrt(np.mean(i ** 2)):.0f} A; "
           f"room mean {room.mean():.1f}, max {room.max():.1f} C"]
    rows = {}
    for r0 in (10, 20, 30, 60):
        age, tops, _ = joint_life(r0 * 1e-6, i, room)
        rows[r0] = tops
        out.append(f"  {r0} uohm: heat at largest {i.max() ** 2 * r0 * 1e-6:.1f} W, rise {i.max() ** 2 * r0 * 1e-6 / HA_JOINT:.1f} K, "
                   f"at mean current {i.mean() ** 2 * r0 * 1e-6 / HA_JOINT:.1f} K above the bar; first-year top {tops[0]:.1f} C; "
                   f"105 C after {'30+' if age is None else format(age, '.1f')} a")
    with open(c3.DATA / "ch04-r-joint.csv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("y,a,b,c,d\n")
        for y in range(25):
            fh.write(f"{y + 1}," + ",".join(f"{rows[r][y]:.1f}" if y < len(rows[r]) else "nan" for r in rows) + "\n")
    for cool in (1.5, 2.0):
        age, *_ = joint_life(30e-6, i, room, years=40, cooling=cool)
        out.append(f"  30 uohm with {cool} W/K: {'40+' if age is None else format(age, '.1f')} a")
    def above_room(amp, r0):
        return float(bar_temperature(amp, CU, .08, .01, 40.0)) - 40 + amp ** 2 * r0 * 1e-6 / HA_JOINT
    out.append("  fin conductance of one bar " + f"{math.sqrt(H_AIR * .18 * 390 * 8e-4):.2f} W/K; above the room: " + "; ".join(
        f"{amp} A " + ", ".join(f"{r0} uohm {above_room(amp, r0):.1f} K" for r0 in (10, 20, 60)) for amp in (305, 460, 921, 1102)))
    r, bt = 60e-6, np.asarray(bar_temperature(i, CU, .08, .01, room))
    for q in range(7):
        out.append(f"  60 uohm joint after {3 * q} months: {r * 1e6:.1f} uohm, at 921 A {921 ** 2 * r / HA_JOINT:.1f} K above the bar")
        for d in range(91 * q, 91 * q + 91):
            s = slice(24 * (d % 365), 24 * (d % 365) + 24)
            r *= math.exp(float(growth_rate(bt[s] + i[s] ** 2 * r / HA_JOINT).mean()) / 365)
    one = np.minimum(2 * i, I_N1)
    out.append("  bars with one transformer out, room = air + 15 K, limit 90 C:")
    for name, metal, w, t in (("Cu 60x5", CU, .06, .005), ("Cu 80x5", CU, .08, .005), ("Cu 80x10", CU, .08, .01),
                              ("Al 80x10", AL, .08, .01), ("Al 100x10", AL, .10, .01)):
        both = [bar_temperature(c, metal, w, t, room) for c in (i, one)]
        kg = (8960 if metal is CU else 2700) * w * t
        out.append(f"    {name:10s} {bar(metal, w, t)[0] * 1e6:5.1f} uohm/m {kg:4.1f} kg/m  half {both[0].max():5.1f} C, "
                   f"{int((both[0] > 90).sum())} h; one transformer {both[1].max():5.1f} C, {int((both[1] > 90).sum())} h")
    return out


def turbine_year(year):
    curve = datapack.load_power_curve()
    v = year["ws_100m_ms"].to_numpy()
    t, p = year["t_air_c"].to_numpy(), year["p_hpa"].to_numpy()
    ph_hub = p * (1 - 0.65 / (t + 273.15)) ** (ph.G0 / (ph.R_DRY * 0.0065))
    rho = np.asarray(ph.air_density(ph_hub, t - 0.65))
    e_wind = np.sum(0.5 * rho * v ** 3) * AREA / 1e9
    e_out = np.sum(np.interp(v * (rho / 1.225) ** (1 / 3), curve["wind_speed_ms"], curve["power_kw"])) / 1e6
    steel, comp, cop, conc = 340 + 271 - 60 - 6 + 27 + 60, 66.0, 25.0, 893 * 2.4
    emb = steel * 25 + comp * 100 + cop * 60 + conc * 1.5
    return [f"example 1: wind {e_wind:.1f} GWh, Betz {e_wind * 16 / 27:.1f}, turbine {e_out:.2f}, "
            f"{100 * e_out / e_wind:.1f} % of the wind, {100 * e_out / e_wind * 27 / 16:.1f} % of Betz, "
            f"capacity factor {100 * e_out / 43.8:.1f} %; mean hub density {rho.mean():.3f}",
            f"  embodied {emb:.0f} GJ, {emb / (e_out * 3600) * 12:.1f} months"]


def main() -> None:
    day, year = datapack.load_hourly("day_summer"), datapack.load_hourly()
    text = "\n".join(group_a() + group_b(day, year) + group_c() + group_d() + group_e()
                     + puzzle(year) + turbine_year(year)) + "\n"
    (HERE / "expected" / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
