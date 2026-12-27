"""Numbers and plot data of the rewritten chapter 11 (December 2026).

    python -m companion.ch11.lessons

Writes companion/ch11/expected/lessons.txt and diagrams/data/ch11-r-*.csv.
Site density 1.056 kg/m3 unless a line says otherwise. The first draft's
outputs in expected/ stay as they are (other chapters quote some of them).
Corrected against the first draft: the moment of inertia of the rotor (the
blade's centre of mass had been used as its radius of gyration) and the
response of a blade element to a local change of wind (torque from BEM at
constant rotor speed, not the square of the wind).
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch11 import dynamics, examples_e, examples_f, examples_g
from companion.ch11 import lab_d, lab_f, rotor
from companion.ch11.common import EXPECTED, csv
from plantp import stats, wind as w

RHO, RHO0, R, A = rotor.RHO_SITE, rotor.RHO0, rotor.RADIUS, rotor.AREA
RPM = 30 / math.pi
G = 9.81
M_BLADE, L_BLADE, R_CG, HUB_J = 22e3, 73.0, 22.0, 45e3 * 1.5 ** 2
J_GEN = 4.0e6                       # generator seen from the slow shaft
OUT: list[str] = []


def put(line: str) -> None:
    OUT.append(line)


# ------------------------------------------------------------- inertia
def rotor_inertia() -> float:
    """Chapter 4: linear mass per metre, zero at the tip. A blade of mass m
    and length L that starts at the axis then has J = m L^2 / 6."""
    return 3 * M_BLADE * L_BLADE ** 2 / 6


J_ROTOR = rotor_inertia()
J_M = J_ROTOR + J_GEN


# ------------------------------------------------------------- largest thrust
def rated_state(rho: float, t: w.Turbine | None = None) -> w.OperatingPoint:
    """Operating point at the steady rated wind, just before the blades start
    to pitch. The largest thrust stands here, not on the 0.5 m/s grid."""
    t = t or rotor.turbine()
    lo, hi = 8.0, 13.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if w.operate(t, mid, rho).power_w < t.rated_w - 500:
            lo = mid
        else:
            hi = mid
    return w.operate(t, lo, rho)


def with_peak(rho: float):
    """Wind speeds and operating points of the steady curve with the rated
    state added, so that interpolation keeps the peak."""
    ops = sorted([*rotor.curve(rho), rated_state(rho)], key=lambda o: o.v)
    return np.array([o.v for o in ops]), ops


# ------------------------------------------------------------- A aerodynamics
def why_three() -> None:
    b = rotor.blade()
    share = 3 * float(np.sum(b.chord * b.dr)) / A
    v = 10.0
    pw = 0.5 * RHO * A * v ** 3
    om = 8 * v / R
    put(f"A1 blade area / disc {100 * share:.2f} %; P_wind(10) {pw / 1e6:.2f} MW,"
        f" Betz {16 / 27 * pw / 1e6:.2f} MW; thrust at a=1/3"
        f" {8 / 9 * 0.5 * RHO * A * v ** 2 / 1e3:.0f} kN")
    for vv in (5, 7.1, 8, 20):
        put(f"A1 P_wind({vv}) {0.5 * RHO * A * vv ** 3 / 1e6:.3f} MW")
    phi = math.radians(7.84)
    ww = (2 / 3) / math.sin(phi)
    put(f"A1 ring 45 m: W/v {ww:.2f}, squared {ww ** 2:.1f}, sigma 0.0424,"
        f" C_L 0.884 -> C_T {ww ** 2 * 0.04244 * 0.884 * math.cos(phi):.3f}")
    put(f"A1 blade passes every {60 / (3 * om * RPM):.2f} s at {om * RPM:.1f} rpm;"
        f" air moves {60 / (3 * om * RPM) * 2 / 3 * v:.1f} m")
    # same blade at rest (feathered to the wind at 90 deg, C_D about 2 flat)
    put(f"A1 blades standing, C 1.3: C_T {1.3 * share:.3f}")


def needed_area() -> None:
    """Share of the disc that optimum blades (Schmitz, C_L 0.88) cover."""
    rows = []
    for lam in np.arange(1.0, 12.01, 0.25):
        r = np.linspace(2.5, R, 400)
        phi = 2 / 3 * np.arctan(R / (lam * r))
        c = 8 * math.pi * r * (1 - np.cos(phi)) / (3 * 0.88)
        s = 100 * 3 * np.trapezoid(c, r) / A
        rows.append((f"{lam:.2f}", f"{s:.3f}"))
        if lam in (1.0, 2.0, 4.0, 6.0, 8.0, 10.0):
            put(f"A1 needed blade area at tsr {lam:.0f}: {s:.1f} %")
    csv("ch11-r-area.csv", "tsr,share", rows)


def aerofoil() -> None:
    phi = math.radians(7.84)
    for al in (0, 4, 6, 8, 10, 12, 14, 16):
        cl, cd = (float(x) for x in w.polar(float(al)))
        put(f"A2 alpha {al}: CL {cl:.3f} CD {cd:.4f} L/D {cl / cd:.0f}")
    cl, cd = (float(x) for x in w.polar(6.04))
    t, n = cl * math.sin(phi) - cd * math.cos(phi), cl * math.cos(phi) + cd * math.sin(phi)
    put(f"A2 ring: drive {t:.4f} (lift {cl * math.sin(phi):.4f}, drag"
        f" {cd * math.cos(phi):.4f}), axial {n:.3f}, axial/drive {n / t:.1f}")
    q = 0.5 * RHO * (10 * (2 / 3) / math.sin(phi)) ** 2 * 4.0
    put(f"A2 per metre at 10 m/s: W {10 * (2 / 3) / math.sin(phi):.1f} m/s, axial"
        f" {q * n / 1e3:.2f} kN/m, driving {q * t / 1e3:.3f} kN/m")
    csv("ch11-r-polar.csv", "a,cl,cd,ld", [
        (f"{x:.1f}", f"{float(w.polar(x)[0]):.4f}", f"{float(w.polar(x)[1]):.5f}",
         f"{float(w.polar(x)[0] / w.polar(x)[1]):.2f}") for x in np.arange(-4, 20.01, 0.5)])


def tip() -> None:
    lam = 8.0
    rows = []
    for r in list(np.arange(40, 75, 1.0)) + [74.5, 74.9]:
        phi = 2 / 3 * math.atan(1 / (lam * r / R))
        f = 2 / math.pi * math.acos(math.exp(-3 * (R - r) / (2 * r * math.sin(phi))))
        rows.append((f"{r:.1f}", f"{f:.4f}"))
        if r in (45, 60, 65, 70, 72, 73, 74):
            put(f"A4 F({r:.0f} m) {f:.3f}, phi {math.degrees(phi):.2f}")
    csv("ch11-r-tip.csv", "r,f", rows)
    b = rotor.blade()
    many = w.Blade(b.r, b.dr, b.chord / 100, b.twist, R, b.hub, 300)
    nodrag = lambda al: (w.polar(al)[0], 0 * np.asarray(al))
    for tsr in (8.0, 8.5):
        put(f"A6 tsr {tsr}: Betz {16 / 27:.4f} Glauert {w.glauert_cp_max(tsr):.4f}"
            f" no drag no tip {w.bem(many, tsr, polar_fn=nodrag).cp:.4f} no tip"
            f" {w.bem(many, tsr).cp:.4f} no drag {w.bem(b, tsr, polar_fn=nodrag).cp:.4f}"
            f" full {w.bem(b, tsr).cp:.4f} CT {w.bem(b, tsr).ct:.4f}")
    r = w.bem(b, 8.0)
    outer = b.r > 0.9 * R
    put(f"A4 outer tenth: torque share {100 * r.dq[outer].sum() / r.dq.sum():.1f} %,"
        f" without tip loss {100 * w.bem(many, 8.0).dq[outer].sum() / w.bem(many, 8.0).dq.sum():.1f} %")


def blade_shape() -> None:
    b = rotor.blade()
    free = w.design_blade(max_chord=99.0)
    rows = [(f"{r:.2f}", f"{c:.3f}", f"{f:.3f}", f"{t:.2f}")
            for r, c, f, t in zip(b.r, b.chord, free.chord, b.twist)]
    csv("ch11-r-blade.csv", "r,chord,free,twist", rows)
    for r in (10, 15, 20, 30, 45, 60, 70):
        f1 = math.atan(R / (8 * r))
        phi = 2 / 3 * f1
        c = 8 * math.pi * r * (1 - math.cos(phi)) / (3 * 0.88)
        put(f"A5 r {r}: phi1 {math.degrees(f1):.2f} phi {math.degrees(phi):.2f}"
            f" twist {math.degrees(phi) - 6:.2f} chord {c:.2f}")
    k = free.chord <= 4.8
    put(f"A5 chord cap 4.8 m binds inside r {b.r[k & (b.r > 10)][0]:.1f} m")
    for tsr in (8.0, 8.5):
        res = w.bem(b, tsr)
        st = b.r[res.alpha > 12.0]
        put(f"A5 tsr {tsr}: alpha > 12 deg inside r {st.max() + b.dr[0] / 2:.1f} m ="
            f" {100 * (st.max() + b.dr[0] / 2) / R:.0f} % R; torque share"
            f" {100 * res.dq[res.alpha > 12].sum() / res.dq.sum():.1f} %;"
            f" area share {100 * ((st.max() + b.dr[0] / 2) / R) ** 2:.1f} %;"
            f" alpha at 5 m {res.alpha[1]:.0f}, 10 m {np.interp(10, b.r, res.alpha):.0f}")
        half = b.r > R / 2
        put(f"A5 tsr {tsr}: outer half torque share {100 * res.dq[half].sum() / res.dq.sum():.0f} %")
    csv("ch11-r-alpha.csv", "r,alpha", [(f"{x:.2f}", f"{y:.2f}") for x, y in
                                        zip(b.r, w.bem(b, 8.0).alpha)])


def cp_curves() -> None:
    b = rotor.blade()
    for p in (0.0, 2.0, 5.0, 10.0):
        lam = np.arange(3, 14.01, 0.25)
        cp = [w.bem(b, float(x), p).cp for x in lam]
        k = int(np.argmax(cp))
        put(f"A6 pitch {p:.0f}: Cp max {cp[k]:.3f} at {lam[k]:.2f}")
    for x in (4.0, 6.0, 7.0, 8.0, 8.5, 10.0, 12.0):
        res = w.bem(b, x)
        put(f"A6 tsr {x}: Cp {res.cp:.4f} CT {res.ct:.3f} cut {100 * (1 - res.cp / 0.4847):.1f} %"
            f" annuli a>0.4 {int((res.a > 0.4).sum())} of 40")
    for x in (0.5, 1, 2, 4, 8, 8.5):
        put(f"A7 Glauert {x}: {w.glauert_cp_max(x):.4f}")


# ------------------------------------------------------------- B operation
def operation() -> None:
    for rho, tag in ((RHO, "site"), (RHO0, "ref")):
        ops = {o.v: o for o in rotor.curve(rho)}
        for v in (3, 4, 5, 6, 7, 8, 9, 10, 10.5, 11, 12, 15, 20, 25):
            o = ops[float(v)]
            put(f"B1 {tag} v {v}: P {o.power_w / 1e3:.0f} kW rpm {o.omega * RPM:.2f} tsr"
                f" {o.tsr:.2f} pitch {o.pitch:.1f} Cp {o.cp:.3f} CT {o.ct:.3f} thrust"
                f" {o.thrust_n / 1e3:.0f} kN torque {o.torque_nm / 1e6:.2f} MNm")
        m = rated_state(rho)
        put(f"B1 {tag} peak thrust {m.thrust_n / 1e3:.0f} kN at {m.v:.2f} m/s, pitch"
            f" {m.pitch:.1f}, {m.omega * RPM:.2f} rpm")
        lo, hi = 9.0, 12.0
        t = rotor.turbine()
        for _ in range(30):
            mid = (lo + hi) / 2
            if w.operate(t, mid, rho).power_w < t.rated_w - 500:
                lo = mid
            else:
                hi = mid
        put(f"B1 {tag} rated wind (steady) {hi:.2f} m/s; speed limit reached at"
            f" {t.omega_max * R / t.tsr_opt:.2f} m/s, min speed below"
            f" {t.omega_min * R / t.tsr_opt:.2f} m/s")
    csv("ch11-r-regions.csv", "v,rpm,pitch,thrust,power",
        [(f"{o.v:.2f}", f"{o.omega * RPM:.3f}", f"{o.pitch:.2f}", f"{o.thrust_n / 1e3:.1f}",
          f"{o.power_w / 1e6:.3f}") for o in with_peak(RHO)[1]])
    k, k0 = dynamics.k_law(RHO), dynamics.k_law(RHO0)
    put(f"B2 k site {k / 1e3:.0f} ref {k0 / 1e3:.0f} kN m s2")
    for v in (7, 8, 9, 10):
        om = 8.5 * v / R
        put(f"B2 v {v}: omega {om:.3f} rad/s {om * RPM:.2f} rpm torque {k * om ** 2 / 1e6:.3f}")
    om8 = 8.5 * 8 / R
    put(f"B2 wind jumps 8 -> 10 at {om8 * RPM:.2f} rpm: aero"
        f" {dynamics.aero_torque(10.0, om8, 0) / 1e6:.3f} gen {k * om8 ** 2 / 1e6:.3f} MNm")
    # wrong density in k: speed settles at another tip-speed ratio
    lam = np.arange(4.0, 12.0, 0.01)
    cps = np.interp(lam, dynamics.LAM, [w.bem(rotor.blade(), float(x)).cp for x in dynamics.LAM])
    # aero torque = k0 om^2  <=> rho/2 A R^3 cp/lam^3 = k0
    f = 0.5 * RHO * A * R ** 3 * cps / lam ** 3 - k0
    j = np.flatnonzero((f[:-1] > 0) & (f[1:] <= 0))[-1]
    put(f"B2 k of 1.225 used at site: tsr {lam[j]:.2f}, Cp {cps[j]:.4f}"
        f" ({100 * (cps[j] / cps.max() - 1):.2f} %)")
    rows = []
    for rpm in np.arange(3, 12.01, 0.25):
        o = rpm / RPM
        rows.append((f"{rpm:.2f}", *(f"{dynamics.aero_torque(v, o, 0) / 1e6:.4f}" for v in (6., 8., 10.)),
                     f"{k * o * o / 1e6:.4f}"))
    csv("ch11-r-torque.csv", "rpm,v6,v8,v10,gen", rows)
    # pitching at constant speed, 15 m/s
    t = rotor.turbine()
    lam15 = t.omega_max * R / 15
    for p in (0, 5, 8, 10, 12):
        res = w.bem(t.blade, lam15, float(p))
        put(f"B3 v 15 pitch {p}: P {res.cp * 0.5 * RHO * A * 15 ** 3 * 0.94 / 1e6:.2f} MW"
            f" thrust {res.ct * 0.5 * RHO * A * 225 / 1e3:.0f} kN"
            f" alpha 60 m {np.interp(60, t.blade.r, res.alpha):.1f}")
    put(f"B3 wind power at 15 {0.5 * RHO * A * 15 ** 3 / 1e6:.1f}, at 25"
        f" {0.5 * RHO * A * 25 ** 3 / 1e6:.0f} MW; 5 MW needs Cp"
        f" {5 / 0.94 / (0.5 * RHO * A * 25 ** 3 / 1e6):.4f} at 25,"
        f" {5 / 0.94 / (0.5 * RHO * A * 15 ** 3 / 1e6):.3f} at 15")


def yaw() -> None:
    for e in (5, 8, 10, 20):
        c = math.cos(math.radians(e))
        put(f"B4 error {e}: cos2 {100 * (1 - c ** 2):.2f} % cos3 {100 * (1 - c ** 3):.2f} %")
    v, wd, rho = lab_d.hourly()
    p = lab_d.pack_power(w.density_equivalent_speed(v, rho))
    for e in (5.0, 8.0):
        c = math.cos(math.radians(e))
        q = lab_d.pack_power(w.density_equivalent_speed(v, rho) * c)
        put(f"B4 constant vane offset {e:.0f}: energy {100 * (q.sum() / p.sum() - 1):.2f} %"
            f" = {(p.sum() - q.sum()) / 1e3:.0f} MWh a turbine")
        q2 = lab_d.pack_power(w.density_equivalent_speed(v, rho) * c ** (2 / 3))
        put(f"B4 constant vane offset {e:.0f}, square of the cosine:"
            f" {(p.sum() - q2.sum()) / 1e3:.0f} MWh a turbine")
    # nacelle position as a state: it turns only outside the 8 deg band
    pos, travel, twist, peak, moves, turns = float(wd[0]), 0.0, 0.0, 0.0, 0, 0
    for vi, di in zip(v, wd):
        if vi <= 3.0:
            continue
        err = (di - pos + 180.0) % 360.0 - 180.0
        if abs(err) > 8.0:
            pos, travel, twist, moves = float(di), travel + abs(err), twist + err, moves + 1
            peak = max(peak, abs(twist))
        if abs(twist) > 900.0:                      # 2.5 turns: untwist
            turns, twist = turns + 1, 0.0
    put(f"B4 yaw state, 8 deg band: {moves} moves, {travel / 360:.0f} turns, net"
        f" {twist / 360:.1f} turns, largest {peak / 360:.1f}, untwists {turns}")


def stopping() -> None:
    t = rotor.turbine()
    om = t.omega_max
    e = 0.5 * J_ROTOR * om ** 2
    put(f"B5 J one blade {J_ROTOR / 3 / 1e6:.2f}e6, rotor {J_ROTOR / 1e6:.1f}e6, with generator"
        f" {J_M / 1e6:.1f}e6; hub adds {HUB_J / 1e6:.2f}e6")
    put(f"B5 radius of gyration {math.sqrt(J_ROTOR / (3 * M_BLADE)):.1f} m; E rotor"
        f" {e / 1e6:.1f} MJ, with generator {0.5 * J_M * om ** 2 / 1e6:.1f} MJ")
    q = t.rated_w / t.eta / om
    put(f"B5 loss of grid at rated: torque {q / 1e6:.2f} MNm, dw/dt {q / J_M:.4f} rad/s2,"
        f" 10 % overspeed in {0.1 * om / (q / J_M):.2f} s")
    dt = 0.01
    v_r = rated_state(RHO).v
    for v in (v_r, 12.0, 20.0):
        for delay in (0.3, 2.0):
            op = w.operate(t, v, RHO)
            x, p, peak, tt, stop, rows = om, op.pitch, om, 0.0, None, []
            while tt < 60 and x > 0.05:
                if tt > delay:
                    p = min(p + 8.0 * dt, 90.0)
                lam = max(x * R / v, 0.3)
                res = w.bem(t.blade, lam, p, iterations=60) if int(tt / dt) % 10 == 0 else res
                x += dt * res.cp * 0.5 * RHO * A * v ** 3 / max(x, 0.05) / J_M
                peak = max(peak, x)
                if int(tt / dt) % 20 == 0:
                    rows.append((f"{tt:.1f}", f"{x * RPM:.3f}", f"{p:.1f}"))
                if stop is None and x < 0.2 * om:
                    stop = tt
                tt += dt
                if stop:
                    break
            put(f"B5 v {v:.2f} delay {delay}: peak {peak * RPM:.2f} rpm (+{100 * (peak / om - 1):.1f} %),"
                f" below 20 % speed after {stop if stop is None else round(stop, 1)} s,"
                f" pitch then {p:.0f}")
            if v == 12.0:
                csv(f"ch11-r-stop{int(delay * 10)}.csv", "t,rpm,pitch", rows)
    # a disc brake asked to absorb the whole energy
    put(f"B5 brake: steel disc 300 kg, 500 J/kgK: rise {0.5 * J_M * om ** 2 / (300 * 500):.0f} K")


def flywheel() -> None:
    dt = 0.05
    tt = np.arange(0.0, 150.0, dt)
    wind = np.where(tt < 20.0, 7.0, 9.0)
    k, eps = dynamics.k_law(), 1e-4
    for j, tag in ((J_M, "J"), (36.0e6, "first draft J")):
        om, pe = dynamics.simulate_region2(wind, dt, j)
        w0, w1 = om[int(19 / dt)], om[-1]
        t63 = tt[np.argmax(om >= w0 + 0.632 * (w1 - w0))] - 20
        ta = (dynamics.aero_torque(9.0, w1 + eps, 0) - dynamics.aero_torque(9.0, w1 - eps, 0)) / (2 * eps)
        put(f"B6 {tag}: {w0 * RPM:.2f} -> {w1 * RPM:.2f} rpm, 63 % after {t63:.1f} s, tau"
            f" {j / (2 * k * w1 - ta):.2f} s, 3k omega: {j / (3 * k * w1):.2f} s; stored"
            f" {0.5 * j * (w1 ** 2 - w0 ** 2) / 1e6:.1f} MJ; P after 0.5 s {pe[int(20.5 / dt)] / 1e3:.0f},"
            f" final {pe[-1] / 1e3:.0f} kW")
        if tag == "J":
            i7 = int(27 / dt)
            put(f"B6 seven seconds after the step: speed {100 * (om[i7] - w0) / (w1 - w0):.0f} %, power"
                f" {100 * (pe[i7] - pe[int(19 / dt)]) / (pe[-1] - pe[int(19 / dt)]):.0f} % of the way")
            csv("ch11-r-step.csv", "t,rpm,mw,ideal", [
                (f"{x:.1f}", f"{y * RPM:.3f}", f"{p / 1e6:.4f}",
                 f"{0.94 * 0.5 * RHO * A * u ** 3 * 0.4847 / 1e6:.4f}")
                for x, y, p, u in zip(tt[::10], om[::10], pe[::10], wind[::10]) if x <= 80])
            put(f"B6 rate of rise just after: {(om[int(20.5 / dt)] - w0) / 0.5 * RPM:.3f} rpm/s")
    cp = w.bem(rotor.blade(), 8.5).cp
    for mean, ti in ((6.0, 0.10), (7.0, 0.10), (7.0, 0.16)):
        wi = dynamics.turbulent_wind(mean, ti, 10.0, dt, 1800.0, seed=61)
        ideal = (0.94 * 0.5 * RHO * A * wi ** 3 * cp).sum()
        for sc in (1.0, 0.25):
            j = J_M * sc
            om, pe = dynamics.simulate_region2(wi, dt, j)
            stored = 0.94 * 0.5 * j * (om[-1] ** 2 - om[0] ** 2) / dt
            put(f"B6 tracking mean {mean} TI {ti} J x {sc}: loss"
                f" {100 * (1 - (pe.sum() + stored) / ideal):.2f} %")


def pitch_loop() -> None:
    old = dynamics.J_TOTAL
    dynamics.J_TOTAL = J_M
    try:
        data = {}
        for v in (12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 24.0):
            op, dth, dom = dynamics.sensitivities(v)
            kp, ki = dynamics.pi_gains(-dth, -dom)
            data[v] = (op.pitch, dth, dom, kp, ki)
            put(f"B7 v {v:.0f}: pitch {op.pitch:.1f} dT/dpitch {dth * math.pi / 180 / 1e3:.0f} kNm/deg"
                f" D {-dom / 1e6:.1f} MNms Kp {kp:.2f} s Ki {ki:.3f}")
        th = np.array([d[0] for d in data.values()])
        g = np.array([-d[1] for d in data.values()])
        slope, g0 = np.polyfit(th, g, 1)
        kp, ki = data[12.0][3], data[12.0][4]
        for v in (12.0, 16.0, 22.0):
            _, dth, dom, *_ = data[v]
            wn = math.sqrt(-dth * ki / J_M)
            put(f"B7 fixed gains at {v:.0f}: wn {wn:.2f} rad/s zeta"
                f" {(-dom - dth * kp) / (2 * J_M * wn):.2f}")
        put(f"B7 tower 0.215 Hz = {0.215 * 2 * math.pi:.2f} rad/s; 0.186 Hz ="
            f" {0.186 * 2 * math.pi:.2f} rad/s")
        dt = 0.02
        tt = np.arange(0, 60, dt)
        wi = np.interp(tt, [0, 10, 14, 60], [18.0, 18.0, 23.0, 23.0])
        fx = dynamics.simulate_gust(wi, dt, kp, ki)
        sc = dynamics.simulate_gust(wi, dt, kp, ki, (g0, slope, data[12.0][0]))
        for tag, (om, pt) in (("fixed", fx), ("scheduled", sc)):
            put(f"B7 gust 18-23 {tag}: peak {om.max() * RPM:.2f} rpm"
                f" (+{100 * (om.max() / rotor.turbine().omega_max - 1):.1f} %), max rate"
                f" {np.abs(np.diff(pt)).max() / dt:.1f} deg/s, pitch {pt[0]:.1f} -> {pt[-1]:.1f}")
        csv("ch11-r-gust.csv", "t,v,fixed,sched", [
            (f"{a:.1f}", f"{b:.2f}", f"{c * RPM:.3f}", f"{d * RPM:.3f}")
            for a, b, c, d in zip(tt[::10], wi[::10], fx[0][::10], sc[0][::10])])
    finally:
        dynamics.J_TOTAL = old


def curve() -> None:
    v, p0, s0, _ = rotor.curve_arrays(RHO0)
    _, p1, s1, _ = rotor.curve_arrays(RHO)
    pack = lab_d.pack_power(v)
    for x in (4, 6, 8, 9, 10, 10.5, 11, 12, 13):
        k = int(round(x / 0.5))
        put(f"B8 v {x}: steady {p0[k]:.0f} turb {s0[k]:.0f} pack {pack[k]:.0f} | site turb {s1[k]:.0f}"
            f" equiv {np.interp(x * (RHO / RHO0) ** (1 / 3), v, s0):.0f} pack equiv"
            f" {float(lab_d.pack_power(x * (RHO / RHO0) ** (1 / 3))):.0f}")
    put(f"B8 factor (1.056/1.225)^(1/3) {(RHO / RHO0) ** (1 / 3):.4f}")
    csv("ch11-r-curve.csv", "v,steady,smooth,pack", [
        (f"{a:.1f}", f"{b / 1e3:.4f}", f"{c / 1e3:.4f}", f"{d / 1e3:.4f}")
        for a, b, c, d in zip(v, p0, s0, pack) if a <= 20])
    for a, b in ((9, 11), (10, 12), (6, 8)):
        put(f"B8 mean of steady at {a} and {b}: {(np.interp(a, v, p0) + np.interp(b, v, p0)) / 2:.0f}"
            f" against {np.interp((a + b) / 2, v, p0):.0f}")


# ------------------------------------------------------------- C energy
def farm() -> None:
    v, wd, rho = lab_d.hourly()
    c, hrs, e = lab_d.energy_by_bins(v, lab_d.pack_power)
    for ci, hi, ei in zip(c, hrs, e):
        if hi:
            put(f"C1 bin {ci:.1f}: {hi} h {float(lab_d.pack_power(ci)):.0f} kW {ei:.0f} MWh"
                f" {100 * ei / e.sum():.1f} %")
    ser = lab_d.pack_power(v).sum() / 1e3
    k, cw = stats.weibull_fit_mle(v)
    put(f"C1 bins {e.sum():.0f} series {ser:.0f} MWh; Weibull k {k:.2f} c {cw:.2f}; mean {v.mean():.2f};"
        f" P at mean wind {float(lab_d.pack_power(v.mean())):.0f} kW x 8760 ="
        f" {float(lab_d.pack_power(v.mean())) * 8.76:.0f} MWh; mean power {ser / 8.76:.0f} kW")
    x = np.arange(0.005, 40, 0.01)
    f = k / cw * (x / cw) ** (k - 1) * np.exp(-(x / cw) ** k)
    put(f"C1 energy from the fitted Weibull curve {87.6 * (f * lab_d.pack_power(x)).sum() / 1e3:.0f} MWh")
    sh = lambda a, b: 100 * e[(c > a) & (c < b)].sum() / e.sum()
    hs = lambda a, b: 100 * hrs[(c > a) & (c < b)].sum() / hrs.sum()
    put(f"C1 7-13 m/s: {sh(7, 13):.1f} % of energy in {hs(7, 13):.1f} % of hours; above 13:"
        f" {sh(13, 30):.1f} % in {hs(13, 30):.1f} %; below 7: {sh(0, 7):.1f} % in {hs(0, 7):.1f} %")
    csv("ch11-r-bins.csv", "v,hshare,eshare", [
        (f"{ci:.1f}", f"{100 * hi / hrs.sum():.2f}", f"{100 * ei / e.sum():.2f}")
        for ci, hi, ei in zip(c, hrs, e) if ci < 21])
    veq = w.density_equivalent_speed(v, rho)
    d = lab_d.pack_power(veq).sum() / 1e3
    put(f"C2 hourly density {d:.0f} MWh ({100 * (d / ser - 1):.2f} %); mean rho {rho.mean():.3f}"
        f" ({100 * (rho.mean() / RHO0 - 1):.1f} %); winter/summer rho"
        f" {np.percentile(rho, 1):.2f}..{np.percentile(rho, 99):.2f}; 12 turbines"
        f" {12 * ser / 1e3:.2f} -> {12 * d / 1e3:.2f} GWh; plain rho scaling"
        f" {12 * ser * rho.mean() / RHO0 / 1e3:.2f}")
    below = v < 11
    put(f"C2 change below 11 m/s {100 * (lab_d.pack_power(veq)[below].sum() / lab_d.pack_power(v)[below].sum() - 1):.1f} %,"
        f" above {100 * (lab_d.pack_power(veq)[~below].sum() / lab_d.pack_power(v)[~below].sum() - 1):.1f} %")
    for x in (3, 4, 5, 8, 10):
        df = w.jensen_deficit(0.852, x * 150.0, 150.0, 0.05)
        q8 = 0.5
        put(f"C3 {x}D CT 0.852: deficit {df:.4f}, 9 m/s -> {9 * (1 - df):.2f}, power ratio pack"
            f" {float(lab_d.pack_power(9 * (1 - df)) / lab_d.pack_power(9.0)):.3f}, wake dia"
            f" {150 + 2 * 0.05 * x * 150:.0f} m")
    put(f"C3 8D CT 0.35: {w.jensen_deficit(0.35, 1200.0, 150.0, 0.05):.4f}")
    prev = lab_d.prevailing(wd)
    put(f"C3 prevailing {prev:.0f} deg")
    for name, xy0 in lab_d.layouts().items():
        ef, ew, sf, sw = lab_d.farm_energy(lab_d.rotate(xy0, prev))
        put(f"C3 {name}: {ef / 1e3:.2f} -> {ew / 1e3:.2f} GWh loss {100 * (1 - ew / ef):.2f} %")
        if name.startswith("A"):
            for q in range(12):
                put(f"C3 A sector {15 + 30 * q}: loss {100 * (1 - sw[q] / sf[q]):.1f} % of"
                    f" {sf[q] / sf.sum() * 100:.1f} % energy")
            put(f"C3 capacity factor {ew / 1e3 / (60 * 8.76):.3f}, full-load hours {ew / 60:.0f}")
    vh = v * 1.0
    for r in (68.0, 75.0, 81.0):
        put(f"C4 D {2 * r:.0f}: area {math.pi * r * r:.0f} m2, {5e6 / (math.pi * r * r):.0f} W/m2,"
            f" rpm at 90.3 m/s {90.3 / r * RPM:.2f}, torque {5 / 0.94 / (90.3 / r):.2f} MNm,"
            f" sweep ratio {(r / 75) ** 2:.3f}, cube {(r / 75) ** 3:.3f}, 2.5 {(r / 75) ** 2.5:.3f}")
    # the same three blades as in examples_h: each designed for its own radius
    tr = {r: rated_state(RHO0, w.Turbine(w.design_blade(radius=r), tsr_opt=rotor.tsr_opt(),
                                         omega_max=90.3 / r)) for r in (68.0, 75.0, 81.0)}
    for r, o in tr.items():
        put(f"C4 D {2 * r:.0f}: rated wind {o.v:.2f} m/s, peak thrust {o.thrust_n / 1e3:.0f} kN"
            f" ({100 * (o.thrust_n / tr[75.0].thrust_n - 1):+.1f} %), CT {o.ct:.4f} Cp {o.cp:.4f};"
            f" one blade shape for all {100 * ((r / 75) ** (2 / 3) - 1):+.1f} %")
    for d_ in (500, 600, 900, 1500):
        s = math.hypot(d_, 100)
        put(f"C6 {d_} m: slant {s:.0f}, Lp {float(w.sound_pressure_level(106.0, s, 0.002)):.1f}")
    put(f"C6 50 log(10.5/11.5) {50 * math.log10(10.5 / 11.5):.2f} dB; sum of 43.0 and 43.0"
        f" {w.sum_levels([43.0, 43.0]):.1f}; 46 and 40 {w.sum_levels([46.0, 40.0]):.2f}")


# ------------------------------------------------------------- D loads
def shear_shadow() -> None:
    b = rotor.blade()
    om = 8.5 * 8.0 / R
    grid = np.arange(4.0, 13.01, 0.25)
    dq = np.array([w.bem(b, om * R / x).dq * x ** 2 for x in grid])       # per annulus
    dt = np.array([w.bem(b, om * R / x).dt * x ** 2 for x in grid])
    base_q = np.array([np.interp(8.0, grid, dq[:, i]) for i in range(len(b.r))])
    base_t = np.array([np.interp(8.0, grid, dt[:, i]) for i in range(len(b.r))])
    x_r = 6.0 + b.r * (math.sin(math.radians(5)) + math.sin(math.radians(3)))
    psi = np.radians(np.arange(0, 360, 2))
    res = {}
    for shadow in (False, True):
        q, m = [], []
        for ang in psi:
            z = 100 + math.cos(ang) * b.r
            y = math.sin(ang) * b.r
            v = 8.0 * (z / 100) ** 0.2
            if shadow and math.cos(ang) < 0:
                v = v * (1 - 2.2 ** 2 * (x_r ** 2 - y ** 2) / (x_r ** 2 + y ** 2) ** 2)
            q.append(sum(np.interp(v[i], grid, dq[:, i]) for i in range(len(b.r))) / base_q.sum())
            m.append(sum(np.interp(v[i], grid, dt[:, i]) * b.r[i] for i in range(len(b.r)))
                     / (base_t * b.r).sum())
        res[shadow] = (np.array(q), np.array(m))
    q, m = res[True]
    n = len(psi) // 3
    tot = (q + np.roll(q, n) + np.roll(q, 2 * n)) / 3
    put(f"D6 shear 0.20 at 8 m/s: tip low {8 * 0.25 ** 0.2:.2f} high {8 * 1.75 ** 0.2:.2f} m/s")
    put(f"D6 one blade torque {100 * q.min():.0f}..{100 * q.max():.0f} %, without tower"
        f" {100 * res[False][0].min():.0f}..{100 * res[False][0].max():.0f} %; flap moment"
        f" {100 * m.min():.0f}..{100 * m.max():.0f} %, without tower {100 * res[False][1].min():.0f}.."
        f"{100 * res[False][1].max():.0f} %")
    t2 = res[False][0]
    tot2 = (t2 + np.roll(t2, n) + np.roll(t2, 2 * n)) / 3
    put(f"D6 rotor torque {100 * tot.min():.1f}..{100 * tot.max():.1f} %, without tower"
        f" {100 * tot2.min():.1f}..{100 * tot2.max():.1f} %")
    csv("ch11-r-shear.csv", "psi,blade,rotor", [
        (f"{math.degrees(a):.0f}", f"{100 * x:.2f}", f"{100 * y:.2f}") for a, x, y in zip(psi, q, tot)])
    for i in (0, -1):
        put(f"D6 tower deficit at r {b.r[i]:.1f}: x {x_r[i]:.1f} m, {100 * 2.2 ** 2 / x_r[i] ** 2:.1f} %")
    for s in (0.1, 0.17, 0.2, 0.3, 0.4):
        put(f"D6 REWS shear {s}: {w.rotor_equivalent_speed(10.0, 100.0, 75.0, s):.3f} m/s,"
            f" energy flux {100 * ((w.rotor_equivalent_speed(10.0, 100.0, 75.0, s) / 10) ** 3 - 1):.1f} %")


def loads() -> None:
    om = rotor.turbine().omega_max
    put(f"D5 gravity moment {M_BLADE * G * R_CG / 1e6:.2f} MNm; centrifugal"
        f" {M_BLADE * om ** 2 * R_CG / 1e3:.0f} kN = {om ** 2 * R_CG / G:.1f} x weight"
        f" {M_BLADE * G / 1e3:.0f} kN")
    for rho, tag in ((RHO, "site"), (RHO0, "ref")):
        pk = rated_state(rho)
        put(f"D5 {tag}: thrust {pk.thrust_n / 1e3:.0f} kN at {pk.v:.2f}; per blade"
            f" {pk.thrust_n / 3e3:.0f}; flap T/3 x 50 {pk.thrust_n / 3 * 50 / 1e6:.1f};"
            f" tower base {pk.thrust_n * 100 / 1e6:.1f} MNm")
    v, _, _ = lab_d.hourly()
    vg, ops = with_peak(RHO)
    rpm = np.interp(v, vg, [o.omega * RPM for o in ops], left=0, right=0)
    rev = rpm.sum() * 60
    put(f"D5 turns a year {rev / 1e6:.2f}e6, 20 years {20 * rev / 1e6:.0f}e6; run hours"
        f" {int((rpm > 0).sum())}, mean {rev / 60 / (rpm > 0).sum():.2f} rpm")
    # rainflow by hand: 0 3 1 4 0
    put(f"D7 rainflow 0,3,1,4,0: {w.rainflow([0, 3, 1, 4, 0])}")
    cyc = [(8.0, 100.0), (4.0, 1000.0), (2.0, 10000.0)]
    for m in (10, 4):
        tot = sum(n * s ** m for s, n in cyc)
        put(f"D7 cycles 100x8, 1000x4, 10000x2, m {m}: DEL(600) {w.damage_equivalent_load(cyc, m, 600):.2f};"
            f" shares {', '.join(f'{100 * n * s ** m / tot:.1f}' for s, n in cyc)} %")
    # planetary: rated torque split
    put(f"D3 ratios {1 + 99 / 21:.4f} {1 + 97 / 23:.4f} {101 / 30:.4f} total"
        f" {(1 + 99 / 21) * (1 + 97 / 23) * 101 / 30:.2f}; mesh {99 * 11.5 / 60:.2f},"
        f" {97 * 11.5 / 60 * (1 + 99 / 21):.2f}, {101 * 11.5 / 60 * (1 + 99 / 21) * (1 + 97 / 23):.1f} Hz")
    q = 5e6 / 0.94 / om
    for i in (1.0, 34.8, 100.37):
        put(f"D2 ratio {i}: {11.5 * i:.0f} rpm, {q / i / 1e3:.0f} kNm")
    # bearing
    thrust = np.interp(v, vg, [o.thrust_n for o in ops], left=0, right=0)
    fr = 111e3 * G
    p = fr + 2 * thrust
    run = rpm > 0
    peq = (np.sum(p[run] ** (10 / 3) * rpm[run]) / rpm[run].sum()) ** 0.3
    pm = np.sum(p[run] * rpm[run]) / rpm[run].sum()
    put(f"D4 radial {fr / 1e3:.0f} kN, thrust max {thrust.max() / 1e3:.0f}, mean P {pm / 1e3:.0f}, Peq"
        f" {peq / 1e3:.0f} kN; L10 at 11 MN {(11e6 / peq) ** (10 / 3):.0f} Mrev ="
        f" {(11e6 / peq) ** (10 / 3) / (rev / 1e6):.0f} years; 9 MN"
        f" {(9e6 / peq) ** (10 / 3) / (rev / 1e6):.0f}; 10 % more load life x {1.1 ** (-10 / 3):.3f}")
    # blade beam pieces by hand
    put(f"D8 EI rule check: strain 0.005, h at 30 m; stiffness factor {18.1 / 12.1:.2f}")
    b, pk = rotor.blade(), rated_state(RHO0)
    force = w.bem(b, pk.tsr, pk.pitch).dt / 3 * RHO0 * pk.v ** 2
    m_op = w.flap_moments(b.r, force)
    root = float(w.flap_moments(np.r_[b.hub, b.r], np.r_[0.0, force])[0])
    h = examples_f.thickness_ratio(b.r) * b.chord
    cap = np.maximum(2 * m_op / (45e9 * 0.005 * 0.9 * h), 0.005)
    kappa = np.where(b.r >= 10.0, m_op / (45e9 * 0.9 * cap * h ** 2 / 2), 0.0)
    tip = float(np.cumsum(np.cumsum(kappa * b.dr) * b.dr)[-1])
    i30 = int(np.argmin(np.abs(b.r - 30.0)))
    put(f"D8 at the rated state: root {root / 1e6:.1f} MNm; r {b.r[i30]:.1f} m operating"
        f" {m_op[i30] / 1e6:.2f}, extreme {2 * m_op[i30] / 1e6:.1f} MNm, h {h[i30]:.2f} m, cap"
        f" {1e3 * cap[i30]:.0f} mm; tip {tip:.1f} m, extreme {2 * tip:.1f} m")
    # tower base, flange
    z = math.pi * 2.25 ** 2 * 0.046
    area = math.pi * 4.5 * 0.046
    wt = 611e3 * G
    m0 = rated_state(RHO0).thrust_n * 100 / 1e6
    put(f"D10 W {z:.3f} m3, area {area:.3f} m2; {m0:.1f} MNm -> {m0 / z:.0f} MPa; axial {wt / area / 1e6:.1f};"
        f" weight {wt / 1e6:.2f} MN; extreme {2 * m0 / z + wt / area / 1e6:.0f} MPa")
    f = 4 * m0 * 1e6 / (120 * 4.3) - wt / 120
    fx = 8 * m0 * 1e6 / (120 * 4.3) - wt / 120
    put(f"D10 bolt pull {f / 1e3:.0f} kN, extreme {fx / 1e3:.0f}; opens at {1600 / 0.88:.0f} kN")
    # imbalance
    s = np.array([22.00, 22.10, 21.95]) * 1e3 * 22
    u = abs(np.sum(s * np.exp(1j * np.radians([0, 120, 240]))))
    put(f"E4 residual {u:.0f} kg m, force {u * om ** 2 / 1e3:.2f} kN; 100 kg at 22 m"
        f" {2200 * om ** 2 / 1e3:.2f} kN; at 9.74 rpm {2200 * (8.5 * 9 / R) ** 2 / 1e3:.2f} kN")
    ct0, ct1 = (w.bem(rotor.blade(), 8.5, x).ct for x in (0.0, 0.5))
    dT = (ct0 - ct1) * 0.5 * RHO * 81 * A / 3
    put(f"E4 0.5 deg at 9 m/s site: one-blade thrust {dT / 1e3:.1f} kN -> moment {dT * 50 / 1e3:.0f} kNm")
    n, dr, fr_ = 12, 0.2, 1155 / 60
    put(f"E8 BPFO {n / 2 * fr_ * (1 - dr):.1f} Hz; shaft {fr_:.2f}; mesh 30 {30 * fr_:.1f}")


def reliability() -> None:
    f = examples_g.FAILURES
    tot = sum(r * h for _, r, h, _ in f)
    for name, r, h, _ in f:
        put(f"E9 {name}: {r}/yr x {h} h = {r * h:.1f} h, {100 * r * h / tot:.1f} %")
    put(f"E9 total {tot:.1f} h = {100 * tot / 8760:.2f} %; count {sum(r for _, r, _, _ in f):.2f}/yr;"
        f" MTBF {8760 / sum(r for _, r, _, _ in f):.0f} h")
    put(f"E9 gearbox stop halved: {tot - 36:.1f} h -> availability {100 * (1 - (tot - 36) / 8760):.2f} %")


def project() -> None:
    """Sheet GEN-011: the 162 m rotor with the lessons' formulas."""
    r = 81.0
    a = math.pi * r * r
    put(f"P area {a:.0f}, {5e6 / a:.0f} W/m2; omega {90.3 / r:.4f} rad/s {90.3 / r * RPM:.2f} rpm;"
        f" torque {5 / 0.94 / (90.3 / r):.2f} MNm; ratio to 1155 {1155 / (90.3 / r * RPM):.1f}")
    k = 0.5 * RHO * a * r ** 3 * 0.485 / 8.5 ** 3
    put(f"P k {k / 1e3:.0f} kN m s2")
    v_r = (5e6 / 0.94 / (0.5 * RHO * a * 0.485)) ** (1 / 3)
    put(f"P rated wind with Cp 0.485: {v_r:.2f}; speed limit at {90.3 / 8.5:.2f} m/s")
    put(f"P thrust at 10 m/s CT 0.852: {0.852 * 0.5 * RHO * a * 100 / 1e3:.0f} kN; hub 106 m ->"
        f" {0.852 * 0.5 * RHO * a * 100 * 106 / 1e6:.1f} MNm (150 m: 79.5)")
    put(f"P 1P {90.3 / r * RPM / 60:.3f} 3P {90.3 / r * RPM / 20:.3f} Hz")
    df = w.jensen_deficit(0.852, 1200.0, 162.0, 0.05)
    put(f"P wake at 1200 m: {df:.4f}; 9 m/s -> {9 * (1 - df):.2f}")
    put(f"P ice 1.5(D+H) {1.5 * (162 + 106):.0f} m; tip height {106 + 81} m; flashes"
        f" {2 * 9 * math.pi * 187 ** 2 / 1e6:.2f}/yr")
    xy = lab_d.layouts()["A: 2 rows of 6, 4D x 8D"]
    gx, gy = np.meshgrid(np.arange(-600, 3700, 5.0), np.arange(-600, 1900, 5.0))
    hit = np.zeros(gx.shape, bool)
    for a_, b_ in xy:
        hit |= (gx - a_) ** 2 + (gy - b_) ** 2 < 525.0 ** 2
    put(f"P lightning 150 m: {2 * math.pi * .525 ** 2:.2f}/yr, twelve apart {24 * math.pi * .525 ** 2:.1f},"
        f" layout A {2 * hit.sum() * 25 / 1e6:.1f}")
    put(f"P 3P at 5 rpm {5 / 20:.3f} Hz; 150 m at 11.5 rpm {11.5 / 20:.3f} Hz; noise 700 m, hub 100 m"
        f" {float(w.sound_pressure_level(106.0, math.hypot(700, 100), 0.002)):.1f} dB(A);"
        f" 0.215 Hz needs more than {0.215 * 20:.1f} rpm")
    s = math.hypot(700, 106)
    put(f"P noise 700 m: {float(w.sound_pressure_level(106.0, s, 0.002)):.1f} dB(A) slant {s:.0f}")
    # energy from the lesson's table: area factor below 10 m/s, 5 MW cap above
    v, _, _ = lab_d.hourly()
    c, hrs, e = lab_d.energy_by_bins(v, lab_d.pack_power)
    fac = (81 / 75) ** 2
    e2 = np.minimum(e * fac, hrs * 5.0)
    e2 = np.where(e > 0, e2, 0)
    g = [(3, 7), (7, 10), (10, 13), (13, 26)]
    for a_, b_ in g:
        k_ = (c > a_) & (c < b_)
        put(f"P energy {a_}-{b_}: {hrs[k_].sum()} h, {e[k_].sum():.0f} -> {e2[k_].sum():.0f} MWh")
    put(f"P energy total {e.sum():.0f} -> {e2.sum():.0f} ({100 * (e2.sum() / e.sum() - 1):.1f} %)")
    v_r2 = 8.5 * v_r / r
    put(f"P at rated: {v_r2:.4f} rad/s {v_r2 * RPM:.2f} rpm, torque {5 / 0.94 / v_r2:.2f} MNm;"
        f" thrust {0.852 * 0.5 * RHO * a * v_r ** 2 / 1e3:.0f} kN, moment"
        f" {0.852 * 0.5 * RHO * a * v_r ** 2 * 106 / 1e6:.1f} MNm")
    w0 = 8.5 * 10.556 / 75
    put(f"P 150 m at rated: {w0 * RPM:.2f} rpm, torque {5 / 0.94 / w0:.2f}; thrust"
        f" {0.852 * 0.5 * RHO * A * 10.556 ** 2 / 1e3:.0f} kN, moment"
        f" {0.852 * 0.5 * RHO * A * 10.556 ** 2 * 100 / 1e6:.1f}")


# ------------------------------------------- six blades, examples, exercises
def six_blades() -> None:
    b3 = rotor.blade()
    for name, scale in (("same", 1.0), ("half", 0.5)):
        b6 = w.Blade(b3.r, b3.dr, scale * b3.chord, b3.twist, b3.radius, b3.hub, 6)
        res = w.bem(b6, 8.0)
        lam = np.arange(4.0, 12.01, 0.25)
        cps = [w.bem(b6, float(x)).cp for x in lam]
        q = int(np.argmax(cps))
        put(f"A1 six blades, {name} chord: tsr 8 Cp {res.cp:.3f} CT {res.ct:.3f}; best {cps[q]:.3f} at {lam[q]:.2f}")


def examples() -> None:
    ker = 0.5 * 1.002 * A
    om = 8.5 * 9.5 / R
    p = ker * 9.5 ** 3 * 0.485
    put(f"X1 wind {ker * 9.5 ** 3 / 1e6:.2f} MW; shaft {p / 1e6:.2f}; electric {0.94 * p / 1e3:.0f} kW;"
        f" {om:.3f} rad/s {om * RPM:.2f} rpm; torque {p / om / 1e6:.2f} MNm; thrust"
        f" {ker * 9.5 ** 2 * 0.852 / 1e3:.0f} kN; base {ker * 9.5 ** 2 * 0.852 * 100 / 1e6:.0f} MNm")
    d = w.jensen_deficit(0.852, 1200.0, 150.0, 0.05)
    f = (1.002 / RHO0) ** (1 / 3)
    vw = 9.5 * (1 - d)
    put(f"X2 factor {f:.4f}; deficit {d:.3f}; wake {vw:.2f} m/s; equivalent {vw * f:.2f};"
        f" pack {float(lab_d.pack_power(vw * f)):.0f} kW; first row {float(lab_d.pack_power(9.5 * f)):.0f} kW;"
        f" row energy one hour {6 * (float(lab_d.pack_power(vw * f)) + float(lab_d.pack_power(9.5 * f))) / 1e3:.1f} MWh")
    mean = 188.16e3 / 12 / 8760
    put(f"X3 mean {1e3 * mean:.0f} kW; one stop {1440 * mean:.0f} MWh; expected farm"
        f" {12 * 0.05 * 1440 * mean:.0f} MWh/yr; halved saves {6 * 0.05 * 1440 * mean:.0f} MWh ="
        f" {6 * 0.05 * 1440 * mean * 50 / 1e3:.1f} k u")


def exercises() -> None:
    e = lambda n, t: put(f"EX{n} {t}")
    ker = 0.5 * RHO * A
    e(11, f"{ker * 343 / 1e6:.2f} MW, {ker * 343 * 0.485 / 1e6:.2f}, {0.94 * ker * 343 * 0.485 / 1e6:.2f}")
    e(12, f"{8.5 * 8 / R:.3f} rad/s {8.5 * 8 / R * RPM:.2f} rpm tip {8.5 * 8:.0f} m/s")
    e(13, f"Cp {4 * .25 * .75 ** 2:.4f} CT {4 * .25 * .75:.2f}")
    p1 = math.degrees(math.atan(R / (8 * 50.0)))
    ph = 2 / 3 * p1
    e(14, f"phi1 {p1:.2f} phi {ph:.2f} twist {ph - 6:.2f} chord {8 * math.pi * 50 * (1 - math.cos(math.radians(ph))) / (3 * .88):.2f}")
    fx = 1.5 * 3 / (72 * math.sin(math.radians(4.8)))
    e(15, f"f {fx:.3f} F {2 / math.pi * math.acos(math.exp(-fx)):.3f}")
    k = 0.5 * 1.1 * math.pi * 60 ** 5 * 0.46 / 8 ** 3
    e(16, f"k {k / 1e3:.0f} kNm s2; at 1.0 rad/s {k / 1e3:.0f} kNm, {k / 1e6:.2f} MW; wind there {60 / 8:.1f} m/s")
    e(17, f"rated wind rho 1.0: {(2 * 5e6 / (1.0 * A * .485 * .94)) ** (1 / 3):.2f}")
    w0 = 10.3 / RPM
    w1 = math.sqrt(w0 ** 2 + 2 * 3.0e6 * 1.5 / J_M)
    e(18, f"omega {w0:.4f} E {0.5 * J_M * w0 ** 2 / 1e6:.1f} MJ -> {w1 * RPM:.2f} rpm ({100 * (w1 / w0 - 1):.1f} %)")
    c12 = math.cos(math.radians(12))
    e(19, f"cos2 {100 * (1 - c12 ** 2):.1f} cos3 {100 * (1 - c12 ** 3):.1f}")
    ro = 87500 / (287.05 * (273.15 - 10))
    e(20, f"rho {ro:.3f} veq {8 * (ro / RHO0) ** (1 / 3):.2f}; summer {87500 / (287.05 * 313.15):.3f} {8 * (87500 / (287.05 * 313.15) / RHO0) ** (1 / 3):.2f}")
    en = 3000 * .4 + 2500 * 1.6 + 1500 * 3.8 + 600 * 5
    e(21, f"energy {en:.0f} MWh CF {en / 43800:.3f} FLH {en / 5:.0f}")
    dj = w.jensen_deficit(0.80, 6 * 136.0, 136.0, 0.075)
    e(22, f"deficit {dj:.3f} wind {10 * (1 - dj):.2f}")
    l5 = float(w.sound_pressure_level(106.0, math.hypot(500, 100), 0.002))
    l8 = float(w.sound_pressure_level(106.0, math.hypot(800, 100), 0.002))
    e(23, f"{l5:.1f} {l8:.1f} sum {w.sum_levels([l5, l8]):.1f}")
    e(24, f"ratio {1 + 91 / 19:.2f} sun {12 * (1 + 91 / 19):.1f} rpm mesh {91 * 12 / 60:.1f} Hz")
    e(25, f"life {1.15 ** (-10 / 3):.3f} C {1.15:.2f}")
    for m in (10, 4):
        put(f"EX26 m {m}: DEL {((50 * 10 ** m + 600 * 5 ** m) / 600) ** (1 / m):.2f} share big {100 * 50 * 10 ** m / (50 * 10 ** m + 600 * 5 ** m):.1f} %")
    pull = 4 * 70.0 / (120 * 4.3) - 5.99 / 120
    e(27, f"pull {1e3 * pull:.0f} kN bolt {120 * pull:.0f}; preload 0.8: opens {0.8e3 * 1.6 / 0.88:.0f}")
    e(28, f"unbalance {math.sqrt(470**2 + 474**2 + 471**2 - 470*474 - 474*471 - 471*470):.2f} t m, force {math.sqrt(470**2 + 474**2 + 471**2 - 470*474 - 474*471 - 471*470) * 1e3 * 1.204 ** 2 / 1e3:.1f} kN")
    e(29, f"BPFO {7 * 20 * (1 - 0.18):.1f} order {7 * 0.82:.2f}")
    e(30, f"hours {1.0 * 10 + .4 * 60 + .04 * 1200:.0f} availability {100 * (1 - (10 + 24 + 48) / 8760):.2f}")
    e(41, f"B-A {201.23 * (1 - .0017) - 188.16:.1f} GWh, C-A {201.23 * (1 - .1056) - 188.16:.1f}")
    e(42, f"quiet {0.0181 * 16769:.0f} MWh {0.0181 * 16769 * 50 / 1e3:.1f} k u")
    t = 9e6 / (45e9 * .004 * .8 * 1.1)
    e(43, f"cap {1e3 * t:.0f} mm; carbon same strain {1e3 * t / 3:.0f}")
    e(44, f"window {1.1 * 10.65 / 60:.3f} .. {0.9 * 3 * 4.6 / 60:.3f}; min rpm for 0.215 {0.215 * 60 / 3 / 0.9:.2f}")
    a7 = (1 - math.sqrt(.3)) / 2
    e(49, f"a {a7:.3f} Cp {4 * a7 * (1 - a7) ** 2:.3f} loss {100 * (1 - 4 * a7 * (1 - a7) ** 2 / (16 / 27)):.1f} thrust {100 * (1 - .7 * 9 / 8):.1f}")
    x = R / .05 * (math.sqrt((1 - math.sqrt(.148)) / .10) - 1)
    e(51, f"x {x:.0f} m {x / 150:.1f} D")
    e(53, f"growth {188.16e3 * .005 * 50 / 1e3:.0f} k u/yr2 T {math.sqrt(2 * 94 / (188.16e3 * .005 * 50 / 1e3)):.1f} yr")
    put(f"ST bpfo16 {8 * 10 * .85:.0f}; six D {float(w.jensen_deficit(.852, 900., 150., .05)):.3f};"
        f" 3 dB rpm {100 * (1 - 10 ** (-3 / 50)):.1f} %; C+10 % life {1.1 ** (10 / 3):.2f}; h+10 % {1.21:.2f};"
        f" 8 to 10 {1.25 ** 10:.1f}; tower 8 m {100 * (2.2 / 8) ** 2:.1f} %; tip187 {100 * ((187 / 175) ** 2 - 1):.0f} %;"
        f" gravity {18e3 * G * 20 / 1e6:.2f}; ratio {1150 / 10:.0f} torque {5.32e6 / (1150 / RPM) / 1e3:.1f} kNm;"
        f" 1P 12.5 {100 * (.215 / (12.5 / 60) - 1):.1f} %")
    pc = lambda v, r: float(lab_d.pack_power(v * (r / RHO0) ** (1 / 3)))
    put(f"ST winter 9 m/s {pc(9, 1.13):.0f} summer {pc(9, .99):.0f}; quiet 900 m"
        f" {float(w.sound_pressure_level(104.0, math.hypot(900, 100), .002)):.1f}")


def main() -> None:
    for fn in (why_three, needed_area, aerofoil, tip, blade_shape, cp_curves, operation, yaw, stopping, flywheel,
               pitch_loop, curve, farm, shear_shadow, loads, reliability, project,
               six_blades, examples, exercises):
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
