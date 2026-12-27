"""Chapter 6 (rewrite of 2026-12): every number of the lessons, worked
examples, project sheet and exercises, and the data of the new figures.

    python -m companion.ch06.lessons

Writes expected/lessons.txt and diagrams/data/ch06-*.csv. The first-draft
programs (examples.py, examples2.py, solutions.py) stay as they were.
"""
from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from plantp import datapack, dc  # noqa: E402

DATA = HERE.parents[1] / "diagrams" / "data"
E, KB, ME = dc.ELEMENTARY_CHARGE, dc.BOLTZMANN, 9.1093837e-31
N_CU = 8.49e28

M = dc.PVM_550
# The module has 144 half cells: two parallel halves of 72 cells in series.
# The ideality factor is chosen so that the string's maximum power equals the
# datasheet value (26 x 41.96 V x 13.11 A); dc.PVM_550.n_cells = 144 is the
# number of cells on the module, not the number in series.
M72 = replace(M, n_cells=72)
IDEALITY = 1.5459
NS, NP, L_F, L_S = 26, 24, 180.0, 70.0
V_S, I_S, I_F = NS * M.v_mp, M.i_mp, NP * M.i_mp
V_MPPT_MIN, V_MAX = 933.0, 1500.0


def curve(v, g=1000.0, t=25.0):
    return dc.pv_iv_curve(M72, NS, v, g, t, IDEALITY)


def mpp(g=1000.0, t=25.0):
    v = np.linspace(0, dc.string_voc(M, NS, t), 40001)
    p = v * curve(v, g, t)
    k = int(p.argmax())
    return float(v[k]), float(p[k] / v[k]), float(p[k])


def load_point(r, g=1000.0, t=25.0):
    lo, hi = 0.0, dc.string_voc(M, NS, t)
    for _ in range(80):
        mid = (lo + hi) / 2
        if float(curve(mid, g, t)) > mid / r:
            lo = mid
        else:
            hi = mid
    return lo, lo / r


def r_loop(length, area, metal="aluminium", t=50.0):
    return 2 * dc.conductor_resistance(length, area, metal, t)


def year_current():
    """Hourly current of a string as a fraction of its standard value.

    The current follows the irradiance, so x = G/1000, with G the horizontal
    irradiance of the data pack.  No performance ratio here: it stands for
    losses of voltage and power, not of current (review finding 1)."""
    g = datapack.load_hourly()["ghi_wm2"].to_numpy()
    return g / 1000.0


def energy_factor(x):
    """loss share over the year / loss share at full current"""
    return float((x ** 2).sum() / x.sum())


def touch_current(v, r_plus, r_minus, r_body):
    """Current through a person who touches '+' of a floating DC circuit.
    r_plus, r_minus: insulation resistances from each pole to earth."""
    v_th = v * r_plus / (r_plus + r_minus)
    r_th = r_plus * r_minus / (r_plus + r_minus)
    return v_th / (r_th + r_body)


def cable4():
    """string cable, 4 mm2 copper: R20/m, R_th, C_th"""
    r20 = dc.conductor_resistance(1.0, 4.0, "copper", 20.0)
    r_th = 1 / (10 * math.pi * 0.006)
    c = (dc.VOLUMETRIC_HEAT_CAPACITY["copper"] * 4e-6
         + 1.9e6 * math.pi * (3.0e-3 ** 2 - 1.13e-3 ** 2))
    return r20, r_th, c


def write_csv(name, header, rows):
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(f"{x:.5g}" for x in r) + "\n")


def main() -> None:
    out: list[str] = []
    p = out.append
    al, cu = "aluminium", "copper"

    p("== charge, voltage, resistance")
    q = I_S * 3600
    p(f"Q in 1 h {q:.0f} C; electrons {q / E:.3e}; "
      f"drift {I_S / (N_CU * E * 4e-6) * 1000:.3f} mm/s; "
      f"1 m in {N_CU * E * 4e-6 / I_S / 3600:.2f} h")
    p(f"energy {q * V_S / 1e6:.2f} MJ = {q * V_S / 3.6e6:.2f} kWh")
    p(f"time between collisions {ME / (N_CU * E ** 2 * 1.72e-8):.2e} s")
    p(f"100 m 4 mm2: Cu {dc.conductor_resistance(100, 4, cu):.3f}, "
      f"Al {dc.conductor_resistance(100, 4, al):.3f} ohm; area ratio "
      f"{2.82 / 1.72:.3f}; mass ratio {2.82 / 1.72 * 2.70 / 8.96:.3f}")
    p(f"Cu 100 m 4 mm2 at 70 C {dc.conductor_resistance(100, 4, cu, 70):.3f}")
    p(f"R_ins 100 m "
      f"{dc.cylinder_insulation_resistance(1e13, 1.13e-3, 3.0e-3, 100) / 1e9:.1f}"
      " GOhm; 10,000 modules: dry 100 kOhm, wet 5 kOhm")

    p("== energy of a day")
    p(f"sine day {14.3 * 24 / math.pi:.1f} kWh; mean over 12 h "
      f"{14.3 * 2 / math.pi:.2f} kW")

    p("== string curve (72 cells in series, fitted ideality)")
    for g, t in ((1000, 25), (1000, 65), (500, 25), (1000, 70), (1000, -10)):
        v, i, w = mpp(g, t)
        p(f"G {g} T {t}: Vmp {v:.0f} V, Imp {i:.2f} A, P {w / 1000:.2f} kW, "
          f"Voc {dc.string_voc(M, NS, t):.1f}, "
          f"Isc {dc.string_isc(M, g, t):.2f}")
    for r in (40.0, 80.0, 83.5, 160.0):
        v, i = load_point(r)
        p(f"load {r:.1f} ohm: {v:.0f} V {i:.2f} A {v * i / 1000:.2f} kW")
    v, i = load_point(83.5, 500)
    p(f"load 83.5 ohm at half sun: {v:.0f} V {i:.2f} A {v * i / 1000:.2f} kW; "
      f"possible {mpp(500)[2] / 1000:.2f} kW")
    vv = np.linspace(0, 1297.4, 131)
    write_csv("ch06-iv-new.csv", "v,i1000,i500,ihot,p", [
        (a, float(curve(a)), float(curve(a, 500)), float(curve(a, 1000, 65)),
         a * float(curve(a)) / 1000) for a in vv])

    p("== feeder")
    for area in (240, 300, 400):
        r = r_loop(L_F, area)
        p(f"{area}: R {r:.4f} dV {r * I_F:.2f} V {100 * r * I_F / V_S:.2f} % "
          f"loss {r * I_F ** 2:.0f} W")
    amin = dc.area_for_drop(I_F, L_F, 0.01 * V_S, al, 50)
    p(f"A_min {amin:.1f}")

    p("== year")
    x = year_current()
    k = energy_factor(x)
    f = {a: r_loop(L_F, a) * I_F / V_S for a in (240, 400)}
    e_box = V_S * I_F * x.sum() / 1000
    p(f"factor {k:.4f}; peak x {x.max():.3f}; equivalent hours {x.sum():.0f}")
    p(f"box energy {e_box:.0f} kWh")
    for a in (240, 400):
        p(f"{a}: full {100 * f[a]:.2f} % year {100 * f[a] * k:.2f} % "
          f"{f[a] * k * e_box:.0f} kWh")
    p(f"saving {(f[240] - f[400]) * k * e_box:.0f} kWh a box; x175 "
      f"{175 * (f[240] - f[400]) * k * e_box / 1000:.0f} MWh")
    fs = r_loop(L_S, 4, cu) * I_S / V_S
    fs6 = r_loop(L_S, 6, cu) * I_S / V_S
    p(f"string cable 70 m 4 mm2: loop {r_loop(L_S, 4, cu):.4f} ohm "
      f"{r_loop(L_S, 4, cu) * I_S:.2f} V {100 * fs:.2f} % "
      f"year {100 * fs * k:.2f} %; 6 mm2 {100 * fs6:.2f} % {100 * fs6 * k:.2f} %")
    p(f"total 4+240: full {100 * (fs + f[240]):.2f} % "
      f"year {100 * (fs + f[240]) * k:.2f} %; 4+400: "
      f"{100 * (fs + f[400]):.2f} % {100 * (fs + f[400]) * k:.2f} %")
    edges = np.linspace(0, 1.1, 12)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = (x > lo) & (x <= hi)
        rows.append((100 * (lo + hi) / 2, 100 * x[s].sum() / x.sum(),
                     100 * (x[s] ** 2).sum() / (x ** 2).sum(), s.sum()))
    write_csv("ch06-energy-weight.csv", "mid,energy,loss,hours", rows)
    p("bins (mid %, energy %, loss %, h): "
      + "; ".join(f"{a:.0f} {b:.1f} {c:.1f} {d}" for a, b, c, d in rows))

    hi = x > 0.5
    p(f"above half: energy {100 * x[hi].sum() / x.sum():.1f} %, loss "
      f"{100 * (x[hi] ** 2).sum() / (x ** 2).sum():.1f} %; "
      f"hours with x >= 1: {(x >= 1).sum()}")

    p("== Kelvin")
    kk = f[240] * k * e_box * 240
    a_opt = math.sqrt(0.05 * kk / (0.08 * 0.015 * 360))
    write_csv("ch06-kelvin-year.csv", "area,capital,losses,total", [
        (a, 0.432 * a, 0.05 * kk / a, 0.432 * a + 0.05 * kk / a)
        for a in range(100, 801, 10)])
    p(f"K {kk:.0f}; A* {a_opt:.0f}; cost at A* "
      f"{2 * math.sqrt(0.05 * kk * 0.08 * 5.4):.0f}; "
      + ", ".join(f"{a}: {0.432 * a:.0f}+{0.05 * kk / a:.0f}="
                  f"{0.432 * a + 0.05 * kk / a:.0f}" for a in (240, 300, 400, 500, 630)))

    p("== heating")
    r20, rth, cth = cable4()
    al_cu = dc.TEMP_COEFF[cu]
    p(f"R20 {r20 * 1000:.2f} mOhm/m R_th {rth:.2f} C_th {cth:.1f} "
      f"tau {rth * cth:.0f} s; I_c {dc.runaway_current(r20, al_cu, rth):.1f} A")
    for i, ta in ((14, 30), (40, 30), (60, 30), (60, 50)):
        t = dc.conductor_temperature_closed_form(i, r20, al_cu, ta, rth)
        one = ta + i * i * r20 * (1 + al_cu * (ta - 20)) * rth
        p(f"I {i} Ta {ta}: one step {one:.1f}, solved {t:.1f} C")
    rows = []
    for t in np.linspace(30, 190, 81):
        prod = [i * i * r20 * (1 + al_cu * (t - 20)) for i in (40, 60, 110)]
        rows.append((t, *prod, (t - 30) / rth))
    write_csv("ch06-heat-balance.csv", "t,p40,p60,p110,out", rows)
    t40 = dc.conductor_temperature_closed_form(40, r20, al_cu, 30, rth)
    keff = 1 - 40 ** 2 * r20 * al_cu * rth
    tau40 = rth * cth / keff
    p(f"40 A step: final {t40:.1f}; tau_eff {tau40:.0f} s; after 1 tau_eff "
      f"{30 + (t40 - 30) * (1 - math.exp(-1)):.1f} C; after 1 min "
      f"{30 + (t40 - 30) * (1 - math.exp(-60 / tau40)):.1f} C")
    write_csv("ch06-heat-step.csv", "t,temp", [
        (s / 60, 30 + (t40 - 30) * (1 - math.exp(-s / tau40)))
        for s in range(0, 2101, 30)])

    p("== short circuit")
    kal, kcu = dc.adiabatic_k(al, 90, 250), dc.adiabatic_k(cu, 90, 250)
    i_r = 1331.2 / 0.108  # rack with its connections, as in chapter 19
    p(f"k Al {kal:.1f} Cu {kcu:.1f}; rack {i_r / 1000:.2f} kA = {i_r / 335.5:.0f} boxes; 240 Al "
      f"{(kal * 240 / i_r) ** 2:.2f} s; 150 Al {(kal * 150 / i_r) ** 2:.2f} s; 50 ms needs "
      f"{i_r * math.sqrt(0.05) / kal:.0f} mm2 Al")
    p(f"4 mm2 Cu at 13.98 A: {(kcu * 4 / 13.98) ** 2:.0f} s by the formula "
      "(not valid: heat escapes)")

    i_b = 15 * 24 * 13.98
    p(f"feeder back-feed 15 boxes {i_b:.0f} A = {i_b / 335.5:.0f} boxes; 240 Al "
      f"{(kal * 240 / i_b) ** 2:.0f} s")
    g_r = [1 / (0.108 + r) for r in (0.005, 0.010, 0.020)]
    du = 300 / sum(g_r)
    p(f"racks: G {', '.join(f'{a:.3f}' for a in g_r)} sum {sum(g_r):.2f} S; "
      f"dV {du:.2f} V; I {', '.join(f'{a * du:.1f}' for a in g_r)}")

    v2 = (I_F + 22 * I_S) / 40
    p(f"two boxes in line: V2 {v2:.2f} V1 {v2 + I_F / 50:.2f} V, "
      f"{100 * (v2 + I_F / 50) / V_S:.2f} %; box 1 alone V2 {I_F / 40:.2f} "
      f"V1 {I_F / 40 + I_F / 50:.2f}")

    p("== string length")
    for t in (-20, -15, -10, 25, 70):
        vm = M.v_oc * (1 - 0.0027 * (t - 25))
        p(f"T {t}: Voc module {vm:.2f}, 26: {26 * vm:.0f}, 27: {27 * vm:.0f}, "
          f"max {math.floor(1500 / vm)}")
    t27 = 25 - (1500 / (27 * 49.9) - 1) / 0.0027
    t26 = 25 - (1500 / (26 * 49.9) - 1) / 0.0027
    p(f"27 modules reach 1500 V at {t27:.1f} C; 26 at {t26:.1f} C")
    vh = mpp(1000, 70)[0]
    p(f"Vmp(70): crude {V_S * (1 - 0.0027 * 45):.0f}, model {vh:.0f}; "
      f"27: {vh * 27 / 26:.0f}")
    write_csv("ch06-window.csv", "t,voc26,vmp26,voc27,vmp27", [
        (t, dc.string_voc(M, 26, t), mpp(1000, t)[0],
         dc.string_voc(M, 27, t), mpp(1000, t)[0] * 27 / 26)
        for t in range(-25, 81, 5)])

    p("== faults, fuses, touch")
    p(f"backfeed 23: {23 * 13.98:.1f} A = {23 * 13.98 / 25:.1f} x 25 A; "
      f"2: {2 * 13.98:.2f}; 1.5 Isc {1.5 * 13.98:.2f}")
    for name, rm, rp, body in (("dry", 200e3, 200e3, 1e3), ("wet", 10e3, 10e3, 1e3),
                               ("first fault on -", 1e-9, 200e3, 1e3)):
        p(f"touch {name}: {1000 * touch_current(V_S, rp, rm, body):.1f} mA")
    six = [1.4, 1.5, 0.08, 1.3, 1.6, 1.4]
    p(f"six boxes: {1000 / sum(1 / r for r in six):.0f} kOhm; without the third "
      f"{1000 / sum(1 / r for r in six if r != 0.08):.0f} kOhm; "
      f"third share {100 / 0.08 / sum(1 / r for r in six):.0f} %")
    p(f"connector 0.5 mOhm {5e-4 * I_S ** 2:.3f} W, 20 mOhm "
      f"{0.02 * I_S ** 2:.2f} W")
    p(f"pairs {4196 * 27}; 113 bad: {113 * 0.02 * I_S ** 2:.0f} W")

    p("== control circuit")
    for a in (2.5, 4.0, 6.0):
        r = r_loop(250, a, cu, 30)
        p(f"{a}: loop {r:.3f}, drop {5 * r:.1f}, coil {93.5 - 5 * r:.1f}")

    p("== Euler")
    rows = []
    for dt in (10.0, 5.0, 2.0, 1.0, 0.5):
        t, y = dc.rc_discharge_euler(9, 10e3, 1e-3, 30, dt)
        p(f"dt {dt}: {y[-1]:.3f} V, error {y[-1] - 9 * math.exp(-3):+.3f}")
    write_csv("ch06-euler.csv", "t,exact", [
        (s, 9 * math.exp(-s / 10)) for s in np.linspace(0, 30, 61)])
    t, y = dc.rc_discharge_euler(9, 10e3, 1e-3, 30, 5)
    write_csv("ch06-euler5.csv", "t,v", list(zip(t, y)))

    p("== project sheet: box 2, 20 strings, 140 m")
    i2 = 20 * I_S
    a2 = dc.area_for_drop(i2, 140, 0.01 * V_S, al, 50)
    r2 = r_loop(140, 240)
    p(f"I {i2:.1f} A; P {V_S * i2 / 1000:.1f} kW; A_min {a2:.1f}; 240: "
      f"R {r2:.4f} dV {r2 * i2:.2f} V {100 * r2 * i2 / V_S:.2f} % "
      f"loss {r2 * i2 ** 2:.0f} W; 185: "
      f"{100 * r_loop(140, 185) * i2 / V_S:.2f} %")
    p(f"year {100 * r2 * i2 / V_S * k:.2f} %; energy {V_S * i2 * x.sum() / 1e6:.0f} "
      f"MWh; lost {r2 * i2 / V_S * k * V_S * i2 * x.sum() / 1000:.0f} kWh")
    p(f"backfeed {19 * 13.98:.1f} A; half current loss {r2 * (i2 / 2) ** 2:.0f} W")
    p(f"Vmp hot {vh:.0f} - string {r_loop(L_S, 4, cu) * I_S:.1f} - feeder "
      f"{r2 * i2:.1f} = {vh - r_loop(L_S, 4, cu) * I_S - r2 * i2:.0f} V")

    p("== worked example 1: box 1, 24 strings, 4 mm2 + 400 mm2")
    rs, rf = r_loop(L_S, 4, cu), r_loop(L_F, 400)
    p(f"at full sun: string drop {rs * I_S:.2f} V, feeder {rf * I_F:.2f} V, "
      f"inverter {V_S - rs * I_S - rf * I_F:.1f} V; loss 24 x "
      f"{rs * I_S ** 2:.1f} + {rf * I_F ** 2:.0f} = "
      f"{24 * rs * I_S ** 2 + rf * I_F ** 2:.0f} W = "
      f"{100 * (24 * rs * I_S ** 2 + rf * I_F ** 2) / (V_S * I_F):.2f} %")

    text = "\n".join(out) + "\n"
    (HERE / "expected" / "lessons.txt").write_text(
        text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
