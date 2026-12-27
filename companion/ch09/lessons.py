"""Chapter 9 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet, and the data of the new figures.

    python -m companion.ch09.lessons

Writes expected/lessons.txt and diagrams/data/ch09-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch09.common import csv, emit
from companion.ch09.examples_a import DEV_NPC, DEV_WIND, EFF_POINTS
from companion.ch10 import pvyear10
from plantp import datapack, dc, mppt as mp, pe, pvcell as pc

S2, S3, PI = math.sqrt(2), math.sqrt(3), math.pi
F1 = 50.0
FLOOR = 933.0
S_STACK, V_AC, F_SW, V_DC = 1.375e6, 600.0, 3000.0, 1000.0
I_RMS = S_STACK / (S3 * V_AC)
I_PK = I_RMS * S2
C_LINK = 12e-3
COEF = pe.fit_loss_coeffs(EFF_POINTS)


# ------------------------------------------------------------ group A
def buck_wave(v_in=1000.0, d=0.4, l_h=1e-3, f=10e3, i_mean=100.0, n=200):
    """Inductor voltage and current of an ideal buck over two periods."""
    t = np.arange(2 * n) / n                       # in periods
    on = (t % 1.0) < d
    v_l = np.where(on, v_in * (1 - d), -v_in * d)
    i = np.cumsum(v_l) / n / (f * l_h)
    return t, on, v_l, i - i.mean() + i_mean


def six_pulse_mean(v_ll: float, n: int = 600000) -> float:
    """Mean of the largest line voltage, by plain averaging."""
    th = np.linspace(0, 2 * PI, n, endpoint=False)
    v = [np.sin(th - 2 * PI * k / 3) for k in range(3)]
    return float((np.max(v, axis=0) - np.min(v, axis=0)).mean()
                 * v_ll * S2 / S3)


def block_harmonic(h: int, n: int = 120000) -> float:
    """h-th harmonic of the 120-degree block current, relative to the 1st."""
    th = (np.arange(n) + 0.5) * 2 * PI / n
    x = np.where((th > PI / 6) & (th < 5 * PI / 6), 1.0, 0.0) \
        - np.where((th > 7 * PI / 6) & (th < 11 * PI / 6), 1.0, 0.0)
    c = np.abs(np.fft.rfft(x))
    return float(c[h] / c[1])


# ------------------------------------------------------------ group B
def line_peak_needed(third: float, n: int = 20000) -> float:
    """Largest |phase reference| when a third harmonic `third` x sin 3a is
    added to a unit sine: the leg is linear while this is below 1 / m."""
    a = np.linspace(0, 2 * PI, n, endpoint=False)
    return float(np.max(np.abs(np.sin(a) + third * np.sin(3 * a))))


@lru_cache(maxsize=1)
def array_year() -> dict:
    """Chapter 10's array through the data-pack year, with the cable drop of
    chapter 6 (17.8 V at 13.11 A, in proportion to the current)."""
    s = pvyear10.strings()
    v, p = s["v_mp"], s["p_string"]
    i = np.divide(p, v, out=np.zeros_like(p), where=v > 0)
    return dict(s, i_mp=i, v_inv=np.where(v > 0, v - 17.8 / 13.11 * i, 0.0))


def below_floor(v_ac: float, drop: bool = True, shift: float = 1.0) -> dict:
    """Hours in which the MPP voltage at the inverter is under the floor of
    an inverter with AC voltage v_ac, and the energy left in the array."""
    a = array_year()
    floor = pe.vdc_min(v_ac, headroom=0.1)
    v = (a["v_inv"] if drop else a["v_mp"]) * shift
    ref, alpha = pvyear10.ref_sdm(), pc.PVM_550_DS.alpha_isc
    k_low = np.flatnonzero((a["v_mp"] > 0) & (v < floor))
    r = 17.8 / 13.11 if drop else 0.0
    lost = 0.0
    if shift == 1.0:
        for k in k_low:
            m = pc.at_conditions(ref, a["eff"][k], a["t_cell"][k], alpha)
            vs = floor + r * a["i_mp"][k]
            for _ in range(4):                    # string voltage at the floor
                vs = floor + r * float(m.i(vs / 26))
            lost += a["p_string"][k] - vs * max(float(m.i(vs / 26)), 0.0)
    return {"floor": floor, "hours": len(k_low),
            "bright": int(np.sum(a["poa"][k_low] > 500)),
            "lost": lost / a["p_string"].sum(),
            "day": int(np.sum(a["v_mp"] > 0))}


def npc_link_ripple(m: float, pf: float, mf: int = 60, n: int = 240000,
                    third: float = 0.0) -> float:
    """RMS ripple of the positive-rail current of a three-level bridge for
    unit RMS phase current (phase-disposition carriers, stiff midpoint)."""
    t = np.arange(n) / n / F1
    i_p = np.zeros(n)
    phi = math.degrees(math.acos(pf))
    for k in range(3):
        _, s = pe.spwm_leg(m, F1, mf * F1, n, levels=3, phase_deg=-120 * k,
                           third=third)
        i_p += (s > 0.5) * S2 * np.sin(2 * PI * F1 * t
                                       - math.radians(120 * k + phi))
    return float(np.sqrt(np.mean((i_p - i_p.mean()) ** 2)))


def carriers_in_phase(m=0.9, mf=51, n=204000) -> np.ndarray:
    """Line voltage of a three-level bridge whose two carriers are in phase
    (the other common arrangement), in units of half the link voltage."""
    t = np.arange(n) / n
    tri = np.abs(2 * ((mf * t) % 1) - 1)
    s = [np.where(q > 0, (q > tri) * 1.0, (q < tri - 1) * -1.0)
         for q in (m * np.sin(2 * PI * (t - k / 3)) for k in range(2))]
    return s[0] - s[1]


def hotter_cells(d_t: float, n_mod: int = 26) -> int:
    """Hours of the year below the 600 V floor with every cell d_t hotter."""
    a, ref = array_year(), pvyear10.ref_sdm()
    floor, hours = pe.vdc_min(600, headroom=0.1), 0
    for k in np.flatnonzero(a["v_mp"] > 0):
        v, i, _ = pc.at_conditions(ref, a["eff"][k], a["t_cell"][k] + d_t,
                                   pc.PVM_550_DS.alpha_isc).mpp()
        hours += n_mod * v - 17.8 / 13.11 * i < floor
    return int(hours)


def filtered_current(m=0.9, n=60000, in_phase=False) -> dict:
    """Leg voltage of one stack and its grid current after the damped LCL
    filter at 1000 V; the grid is a short circuit for the harmonics and the
    fundamental is the current at 5 MW."""
    leg = [pe.spwm_leg(m, F1, F_SW, n, levels=3, phase_deg=-120 * k)[1]
           * V_DC / 2 for k in range(3)]
    if in_phase:
        t = np.arange(n) / n
        tri = np.abs(2 * ((F_SW / F1 * t) % 1) - 1)
        leg = [np.where(q > 0, (q > tri) * 1.0, (q < tri - 1) * -1.0)
               * V_DC / 2
               for q in (m * np.sin(2 * PI * (t - k / 3)) for k in range(3))]
    x = np.fft.rfft(leg[0] - sum(leg) / 3) / n * 2
    h = np.arange(len(x))
    s = 2j * PI * F1 * np.maximum(h, 1)
    z_c, z_2 = 0.070 + 1 / (s * 608e-6), s * 50.9e-6
    i = x * z_c / (z_c + z_2) / (s * 55.7e-6 + z_c * z_2 / (z_c + z_2))
    i[:2] = 0
    i_1 = I_PK / 1.1
    i[201:] = 0
    thd = math.sqrt(np.sum(np.abs(i) ** 2)) / i_1
    i[1] = -1j * i_1
    return {"leg": leg[0], "i": np.fft.irfft(i / 2 * n, n), "thd": thd}


def l_from_ripple(v_step: float, f: float, di: float) -> float:
    return v_step / (8 * f * di)


# ------------------------------------------------------------ group C
def budget(s=5.5e6, p=5.0e6, f_sw=F_SW, v_ll=V_AC, v_dc=V_DC, m=0.95,
           t_cool=45.0) -> dict:
    """Loss budget of the central inverter (shares as in the first draft)."""
    pf = p / s
    i_rms = s / 4 / (S3 * v_ll)
    leg = pe.npc_leg_losses(i_rms * S2, m, math.degrees(math.acos(pf)), v_dc,
                            f_sw, DEV_NPC)
    semi = 12 * sum(leg.values())
    i_c = pe.dclink_ripple_current_rms(i_rms, m, pf)
    items = {"semi": semi, "inductors": 0.0035 * s, "damping": 4 * 915.0,
             "capacitors": 4 * i_c ** 2 * 0.1e-3, "busbars": 0.0008 * s,
             "control": 1.2e3, "cooling": 0.0010 * s}
    tot = sum(items.values())
    worst = max(leg.values())
    return dict(items, total=tot, eta=p / (p + tot), t1=worst, leg=leg,
                tj=t_cool + worst / 2 * 0.060, flow=tot / (3600 * 6.0),
                i_rms=i_rms)


def eff(p):
    return pe.efficiency_from_coeffs(p, COEF)


@lru_cache(maxsize=1)
def inverter_year() -> dict:
    """Ten 5 MW inverters fed by chapter 10's array (60 MWp)."""
    p_dc = pvyear10.dc_power()
    t = datapack.load_hourly()["t_air_c"].to_numpy(dtype=float)
    c0, c1, c2 = COEF
    x = p_dc / 50e6
    y = np.where(x > c0, (-(1 + c1) + np.sqrt((1 + c1) ** 2
                                              - 4 * c2 * (c0 - x))) / (2 * c2), 0)
    clip = np.minimum(y, 1.0)
    out = np.minimum(clip, pe.derating(t, 1200.0))
    return {"p_dc": p_dc, "x": x, "y": y, "loss": np.where(p_dc > 0, x - y, 0),
            "clip": y - clip, "derate": clip - out, "out": out, "t": t}


# ------------------------------------------------------------ group E
def dip(v, k=2.0):
    return pe.frt_currents(v, k)


def rlc_pulse(c=C_LINK, v0=1000.0, r=0.05, l_h=20e-6):
    """Closed form of the first current peak of a charged capacitor into R-L
    (under-damped)."""
    a, w0 = r / (2 * l_h), 1 / math.sqrt(l_h * c)
    zeta = a / w0
    wd = math.sqrt(w0 ** 2 - a ** 2)
    t = math.atan2(wd, a) / wd
    return zeta, t, v0 / (wd * l_h) * math.exp(-a * t) * math.sin(wd * t)


def link_fault(c=C_LINK, v0=1000.0, r=0.05, l_h=20e-6, dt=1e-7,
               t_end=3e-3) -> dict:
    """The same fault step by step; at zero voltage the bridge diodes take
    over the current, so the capacitor is not charged backwards."""
    v, i, out = v0, 0.0, []
    zero = None
    for k in range(round(t_end / dt)):
        i += dt * (v - r * i) / l_h
        v = max(v - dt * i / c, 0.0)
        if v == 0.0 and zero is None:
            zero = k * dt
        out.append((k * dt, i, v))
    a = np.array(out)
    top = int(np.argmax(a[:, 1]))
    return {"wave": a, "peak": a[top, 1], "t_peak": a[top, 0],
            "v_peak": a[top, 2], "v_1ms": a[round(1e-3 / dt), 2],
            "zero": zero}


def two_bus(scr: float, p: float, q: float, x_r: float = 10.0) -> float:
    """Voltage of a plant that sends p + jq (per unit of its rating) to a
    stiff 1.0 source through 1/scr: exact solution of the two-bus circuit."""
    x = x_r / math.hypot(1.0, x_r) / scr
    a, b = x / x_r * p + x * q, x * p - x / x_r * q
    return math.sqrt((2 * a + 1 + math.sqrt((2 * a + 1) ** 2
                                            - 4 * (a * a + b * b))) / 2)


def current_loop(bw_hz: float, t_end=6e-3, l_pu=0.128, r_pu=0.005) -> tuple:
    """Step of the current loop sampled at 6 kHz: each voltage is computed
    from one sample, applied at the next and held for one sample."""
    wb, wc, dt = 2 * PI * F1, 2 * PI * bw_hz, 1e-6
    kp, ki, n = l_pu / wb * wc, r_pu * wc, round(1 / 6000 / dt)
    i = z = v = wait = 0.0
    t, out = np.arange(round(t_end / dt)) * dt, []
    for k, tk in enumerate(t):
        if k % n == 0:
            v, e = wait, (1.0 if tk >= 1e-3 - 1e-9 else 0.0) - i
            z += ki * e * n * dt
            wait = kp * e + z
        i += (v - r_pu * i) * wb / l_pu * dt
        out.append(i)
    return t, np.array(out)


def share_the_cut(wind=60.0, pv=50.0, loss=2.0, limit=100.0, battery=5.0):
    """Cut of a windy, sunny hour: the battery first, the rest in proportion."""
    cut = wind + pv - loss - limit
    rest = max(cut - battery, 0.0)
    return cut, rest * wind / (wind + pv), rest * pv / (wind + pv)


def split_semi(i_pk, m=0.95, pf=0.909, v_dc=V_DC, f_sw=F_SW) -> dict:
    """Semiconductor loss of the inverter split into the part that follows
    the current (thresholds), its square (resistances) and the switching."""
    phi = math.degrees(math.acos(pf))

    def run(**k):
        return 12 * sum(pe.npc_leg_losses(i_pk, m, phi, v_dc, f_sw,
                                          dict(DEV_NPC, **k)).values())
    zero_e = dict(e_on_off=0.0, e_rr=0.0)
    lin = run(r_t=0.0, r_d=0.0, **zero_e)
    sq = run(v_t0=0.0, v_d0=0.0, **zero_e)
    return {"lin": lin, "sq": sq, "sw": run() - lin - sq}


def stack_ripple(shift=0.0, m=0.98, v_dc=V_DC, f_sw=F_SW, ind=55.7e-6,
                 spc=400) -> np.ndarray:
    """Ripple of the phase current of one three-phase three-level stack,
    carriers in phase, common offset -(max + min)/2, floating star point."""
    n = round(f_sw / 50) * spc
    t = np.arange(n) / (50 * n)
    ref = [m * np.sin(2 * np.pi * (50 * t - k / 3)) for k in range(3)]
    off = -(np.max(ref, 0) + np.min(ref, 0)) / 2
    tri = np.abs(2 * ((f_sw * t + shift) % 1) - 1)
    v = [np.where(q + off > 0, (q + off > tri) * 1.0,
                  (q + off < tri - 1) * -1.0) * v_dc / 2 for q in ref]
    i = np.cumsum(v[0] - sum(v) / 3 - ref[0] * v_dc / 2) * (t[1] - t[0]) / ind
    return i - i.mean()


def peak_to_peak(i: np.ndarray, spc: int = 400) -> float:
    """Largest change of a ripple within one carrier period."""
    return max(np.ptp(i[k:k + spc + 1])
               for k in range(0, len(i) - spc, spc // 4))


MONTH = np.repeat(np.arange(12), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31,
                                  30, 31])        # month of each day


def thermal_year(r_factor: float = 1.0) -> dict:
    """Daily swing of the junction of T1: 494 W a module and 0.060 K/W at the
    full loss of 83.8 kW, in proportion to the loss; coolant 5 K above air
    when idle and 10 K above at full loss."""
    y = inverter_year()
    q = y["loss"] * 5e6 / 83.8e3
    tj = y["t"] + 5.0 + 5.0 * q + 494 * 0.060 * r_factor * q
    sw = np.ptp(tj.reshape(-1, 24), axis=1)
    dmg = (sw / 40.0) ** 5
    return {"swing": sw, "damage": dmg.sum(), "max": tj.max(),
            "share": [dmg[MONTH == k].sum() / dmg.sum() for k in range(12)]}


def one_hour() -> dict:
    """13:00 to 14:00 on 23 June: array of chapter 10, one inverter."""
    k = (31 + 28 + 31 + 30 + 31 + 22) * 24 + 13
    a, y = array_year(), inverter_year()
    out = y["out"][k] * 5e6
    return {"poa": a["poa"][k], "t": y["t"][k], "tc": a["t_cell"][k],
            "v_mp": a["v_mp"][k], "v_inv": a["v_inv"][k], "p_dc":
            y["p_dc"][k] / 10, "p_ac": out, "i_ac": out / S3 / 600,
            "q": math.sqrt(5.5e6 ** 2 - out ** 2), "loss": y["loss"][k] * 5e6}


# ------------------------------------------------------------ output
def main() -> None:
    o: list[str] = []
    w = o.append
    w("A. switch, average, devices, rectifier")
    w(f"A1 linear 500 V x 100 A = {500 * 100 / 1e3:.0f} kW; switch: "
      f"{2 * 100 * .5:.0f} + {.05 * 10e3:.0f} W, eff "
      f"{50e3 / (50e3 + 600):.4f}")
    w(f"A1 converters {10 * 5.5:.0f} + {12 * 5.26:.1f} + 22 = "
      f"{55 + 12 * 5.26 + 22:.0f} MVA; 1 % of 295 GWh = 2.95 GWh")
    d = 0.4
    w(f"A2 buck 1000 -> 400 V: D {d}, on 40 us, ripple "
      f"{pe.buck_ripple(1000, d, 1e-3, 10e3):.0f} A; boost 600 -> 1000 V: D "
      f"{pe.boost_duty(600, 1000):.2f}, I_in {50e3 / 600:.1f} A, L "
      f"{600 * .4 / (.2 * 50e3 / 600 * 16e3) * 1e3:.2f} mH")
    ix = 0.8 / (2.5e-3 - 0.7e-3)
    w(f"A3 IGBT = MOSFET at {ix:.0f} A; at 100 A "
      f"{(0.8 + .07) * 100:.0f} / {2.5e-3 * 1e4:.0f} W; at 800 A "
      f"{(0.8 + .7e-3 * 800) * 800:.0f} / {2.5e-3 * 64e4:.0f} W")
    w(f"A4 six-pulse 400 V: peak {400 * S2:.0f}, valley {400 * S2 * S3 / 2:.0f}, "
      f"mean {pe.rectifier_6p_vdc(400):.1f} (averaged {six_pulse_mean(400):.1f}); "
      f"0.1 mH at 200 A {pe.rectifier_6p_vdc(400, 1e-4, 200):.1f} V")
    w("A4 harmonics " + ", ".join(f"h{h} {block_harmonic(h):.3f}"
                                  for h in (3, 5, 7, 11, 13)))
    w("B. sine, window, levels, filter")
    for v in (400, 600, 630, 690):
        w(f"B3 {v} V: peak {v * S2:.0f} V; sine only {pe.vdc_min(v, 'spwm'):.0f}"
          f"; +10 % {pe.vdc_min(v, headroom=.1):.0f} V")
    w(f"B3 headroom product 1.05 x 1.03 x 1.02 = {1.05 * 1.03 * 1.02:.3f}")
    w(f"B3 third harmonic 1/6: peak {line_peak_needed(1 / 6):.4f} = sqrt3/2; "
      f"gain {1 / line_peak_needed(1 / 6):.4f}")
    for v in (600, 630, 690):
        b = below_floor(v)
        w(f"B4 {v} V: floor {b['floor']:.0f}; {b['hours']} h of {b['day']} "
          f"light hours, {b['bright']} in strong sun; energy left "
          f"{100 * b['lost']:.3f} %")
    a = array_year()
    vi = a["v_inv"][a["v_mp"] > 0]
    w(f"B4 voltage at the inverter: min {vi.min():.0f}, median "
      f"{np.median(vi):.0f}, max {vi.max():.0f} V; without cable 933 V: "
      f"{below_floor(600, drop=False)['hours']} h")
    w(f"B4 rated current of 5.5 MVA: 600 V {5.5e6 / S3 / 600:.0f} A, 630 V "
      f"{5.5e6 / S3 / 630:.0f} A, 690 V {5.5e6 / S3 / 690:.0f} A")
    di = 0.2 * I_PK
    l1 = l_from_ripple(V_DC / 2, F_SW, di)
    z_b = V_AC ** 2 / S_STACK
    w1 = 2 * PI * F1
    c = 0.05 / (w1 * z_b)
    l2 = 11 / ((2 * PI * F_SW) ** 2 * c)
    fr = pe.lcl_resonance(l1, l2, c)
    rd = 1 / (3 * 2 * PI * fr * c)
    w(f"B6 stack I {I_RMS:.0f} A rms, {I_PK:.0f} A peak; ripple {di:.0f} A; L1 "
      f"{l1 * 1e6:.1f} uH; Z_b {z_b:.4f} ohm; C {c * 1e6:.0f} uF; L2 "
      f"{l2 * 1e6:.1f} uH; f_res {fr:.0f} Hz; R_d {rd * 1e3:.0f} mohm, "
      f"{3 * rd * (V_AC / S3 * w1 * c) ** 2:.0f} W")
    w(f"B6 L only {l1 * 1e7:.0f} uH: drop {w1 * l1 * 10 * I_RMS:.0f} V of "
      f"{V_AC / S3:.0f} V; energy {.5 * l1 * (1.1 * I_PK) ** 2:.0f} J, gap "
      f"{.5 * l1 * (1.1 * I_PK) ** 2 / (1 / (2 * 4e-7 * PI)) * 1e6:.0f} cm3")
    w("C. losses, heat, link")
    ipk = 5.26e6 / S3 / 690 * S2
    m = 2 * S2 * 690 / S3 / 1150
    dv = DEV_WIND
    ct, cd = pe.conduction_losses(ipk, m, .95, dv["v_t0"], dv["r_t"], dv["v_d0"],
                                  dv["r_d"])
    st, sd = pe.switching_losses(ipk, 1150, 2500, dv["e_on_off"], dv["e_rr"],
                                 dv["i_ref"], dv["v_ref"])
    w(f"C1 turbine grid side: I_pk {ipk:.0f} A, m {m:.3f}; IGBT {ct:.0f} + "
      f"{st:.0f} W, diode {cd:.0f} + {sd:.0f} W; six: {6 * (ct + cd) / 1e3:.1f}"
      f" + {6 * (st + sd) / 1e3:.1f} = {6 * (ct + cd + st + sd) / 1e3:.1f} kW = "
      f"{600 * (ct + cd + st + sd) / 5.0e6:.2f} % of 5.0 MW; equal at "
      f"{2500 * (ct + cd) / (st + sd):.0f} Hz")
    p_pk = math.sqrt(COEF[0] / COEF[2])
    w(f"C3 c0 {COEF[0] * 5e3:.1f} kW, c1 {COEF[1]:.5f}, c2 {COEF[2]:.5f}; peak "
      f"{float(eff(p_pk)):.4f} at {p_pk:.2f}; 5 % {float(eff(.05)):.4f}; Euro "
      f"{pe.weighted_efficiency(COEF, pe.EURO_WEIGHTS):.4f}, CEC "
      f"{pe.weighted_efficiency(COEF, pe.CEC_WEIGHTS):.4f}")
    y = inverter_year()
    tot = y["p_dc"].sum() / 1e6
    e = {k: 50 * y[k].sum() for k in ("loss", "clip", "derate", "out")}
    w(f"C4 year: DC {tot:.0f} MWh, conversion {e['loss']:.0f} ("
      f"{100 * e['loss'] / tot:.2f} %), clipped {e['clip']:.0f}, derated "
      f"{e['derate']:.0f}, AC {e['out']:.0f} MWh; site-weighted efficiency "
      f"{1 - e['loss'] / tot:.4f}; hours above 40 C {np.sum(y['t'] > 40)}, "
      f"max {y['t'].max():.1f} C")
    lev = np.array([.05, .1, .2, .3, .5, 1.0])
    edge = np.r_[0, (lev[1:] + lev[:-1]) / 2, 9]
    sh = [y["p_dc"][(y["x"] > a0) & (y["x"] <= b0)].sum() / 1e6 / tot
          for a0, b0 in zip(edge[:-1], edge[1:])]
    w("C4 share of DC energy near load " + ", ".join(
        f"{100 * q:.0f} %: {100 * s0:.0f}" for q, s0 in zip(lev, sh)))
    w(f"C4 hours with DC above 4.5 MW an inverter: {np.sum(y['p_dc'] > 45e6)}")
    r1 = pe.dclink_ripple_current_rms(I_RMS, .95, 1.0)
    r2 = pe.dclink_ripple_current_rms(I_RMS, .95, .909)
    w(f"C5 link ripple: two-level closed form {r1:.0f} A (pf 1), {r2:.0f} A "
      f"(pf 0.909); three-level simulated {I_RMS * npc_link_ripple(.95, 1.0):.0f}"
      f" / {I_RMS * npc_link_ripple(.95, .909):.0f} A")
    w(f"C5 energy 12 mF: 1500 V {.5 * C_LINK * 1500 ** 2 / 1e3:.1f} kJ, 1000 V "
      f"{.5 * C_LINK * 1e6 / 1e3:.1f} kJ; 1.25 MW from 1050 to 950 V "
      f"{.5 * C_LINK * (1050 ** 2 - 950 ** 2) / 1.25e6 * 1e3:.2f} ms; 50 kohm: "
      f"tau {50e3 * C_LINK:.0f} s, to 50 V {600 * math.log(30):.0f} s")
    b = budget()
    w("C8 budget kW: " + ", ".join(f"{k} {b[k] / 1e3:.1f}" for k in
                                  ("semi", "inductors", "damping", "capacitors",
                                   "busbars", "control", "cooling", "total")))
    w(f"C8 eta {b['eta']:.4f}; T1 {b['t1']:.0f} W; T_j {b['tj']:.1f} C; flow "
      f"{b['flow']:.2f} kg/s; sheet loss at 5 MW {sum(COEF) * 5e3:.1f} kW")
    b2 = budget(v_dc=1000.0, m=.98)
    w(f"C8 with m 0.98 instead of 0.95: semiconductors {b2['semi'] / 1e3:.1f} kW")
    w("D. source side")
    c8 = mp.PVM_550.at(800, 45, 26)
    w(f"D1 800 W/m2, 45 C: MPP {c8.mpp()[0]:.0f} V, {c8.mpp()[1] / 1e3:.2f} kW")
    w(f"D4 chopper: {1250 ** 2 / 5.32e6:.3f} ohm; link 30 mF 1150 -> 1250 V: "
      f"{.5 * .03 * (1250 ** 2 - 1150 ** 2):.0f} J in "
      f"{.5 * .03 * (1250 ** 2 - 1150 ** 2) / 5.32e6 * 1e3:.2f} ms; 150 ms x 5 MW ="
      f" {5e6 * .15 / 1e6:.2f} MJ")
    e_pv = inverter_year()["out"].sum() * 50
    for name, n, lam, h, mis in (("central", 10, .5, 72, .006),
                                 ("string", 167, .15, 24, .003)):
        w(f"D3 {name}: {n} units, {n * lam:.1f} failures a year, lost "
          f"{lam * h * e_pv / 8760:.0f} MWh ({100 * lam * h / 8760:.2f} %), "
          f"mismatch {mis * e_pv:.0f} MWh")
    q = one_hour()
    w("X1 13:00 on 23 June: " + ", ".join(f"{k} {v:.1f}" for k, v in q.items()))
    p45 = inverter_year()["p_dc"] > 45e6
    mon = np.repeat(MONTH, 24)
    w("F2 hours above 4.5 MW by month: " + " ".join(
        str(int(p45[mon == k].sum())) for k in range(12)))
    one = stack_ripple()
    tot = sum(stack_ripple(k / 4) for k in range(4))
    w(f"B7 simulated ripple of one stack {peak_to_peak(one):.0f} A, four "
      f"aligned {4 * peak_to_peak(one):.0f} A, four shifted "
      f"{peak_to_peak(tot):.0f} A")
    m13 = 2 * S2 * V_AC / S3 / 1300
    w(f"B6 top of the window, 1300 V, m {m13:.3f}: ripple "
      f"{peak_to_peak(stack_ripple(m=m13, v_dc=1300.0)):.0f} A; link ripple "
      f"{pe.dclink_ripple_current_rms(I_RMS, m13, .909):.0f} A, simulated "
      f"{I_RMS * npc_link_ripple(m13, .909):.0f} A")
    v2 = [pe.spwm_leg(.9, F1, 2550, 204000, phase_deg=-120 * k)[1]
          for k in range(2)]
    a2 = pe.spectrum(v2[0] - v2[1], F1)[1]
    a3 = pe.spectrum(carriers_in_phase(), F1)[1]
    w(f"B2 voltage distortion, m 0.9: two-level to order 200 "
      f"{pe.thd(a2, 200):.3f}, all orders {pe.thd(a2):.3f}; three-level with "
      f"carriers in phase {pe.thd(a3, 200):.3f}")
    w(f"B6 grid current of one stack at 5 MW after the filter: distortion "
      f"{100 * filtered_current()['thd']:.2f} %, carriers in phase "
      f"{100 * filtered_current(in_phase=True)['thd']:.2f} %")
    w(f"B4 every cell 3 K hotter: {hotter_cells(3.0)} h below 933 V")
    ty = thermal_year()
    w(f"F5 daily swing: max {ty['swing'].max():.0f}, median "
      f"{np.median(ty['swing']):.0f}, min {ty['swing'].min():.0f} K; hottest "
      f"{ty['max']:.0f} C; damage share by month " + " ".join(
          f"{100 * k:.0f}" for k in ty["share"]))
    r25 = thermal_year(1.25)
    w(f"F5 thermal resistance +25 %: median swing "
      f"{np.median(r25['swing']):.0f} K, damage x "
      f"{r25['damage'] / ty['damage']:.1f}")
    for vv, ff, dd in ((600., 3000., 1000.), (630., 2500., 1000.)):
        ip = S_STACK / S3 / vv * S2
        g = split_semi(ip, v_dc=dd, f_sw=ff)
        w(f"P  split {vv:.0f} V: linear {g['lin'] / 1e3:.1f}, square "
          f"{g['sq'] / 1e3:.1f}, switching {g['sw'] / 1e3:.1f} kW; L1 "
          f"{l_from_ripple(dd / 2, ff, .2 * ip) * 1e6:.1f} uH")
    w("P  resonance at 2.5 kHz, limit 1250 Hz: first filter "
      f"{pe.lcl_resonance(l1, l2, c):.0f} Hz; larger L1 "
      f"{pe.lcl_resonance(l_from_ripple(500, 2500, .2 * ip), l2, c):.0f} Hz")
    w("E. grid side")
    z, t, i = rlc_pulse()
    w(f"E7 capacitor pulse: zeta {z:.2f}, peak {i / 1e3:.1f} kA at "
      f"{t * 1e3:.2f} ms")
    lf = link_fault()
    w(f"E7 step by step: {lf['peak'] / 1e3:.1f} kA at {lf['t_peak'] * 1e3:.3f}"
      f" ms with {lf['v_peak']:.0f} V left; {lf['v_1ms']:.0f} V at 1 ms; empty "
      f"at {lf['zero'] * 1e3:.2f} ms")
    w("E1 current loop, one sample + hold: " + "; ".join(
        f"{b} Hz overshoot {100 * (current_loop(b)[1].max() - 1):.0f} %"
        for b in (300, 600)))
    for scr in (10, 5, 3, 2):
        w(f"E4 SCR {scr}: P = 1 {100 * (two_bus(scr, 1, 0) - 1):+.1f} %; Q = "
          f"0.33 {100 * (two_bus(scr, 0, .33) - 1):.1f} %, linear "
          f"{33 / scr * 10 / math.sqrt(101):.1f} %")
    n40 = (COEF[0] + COEF[1] * .4 + COEF[2] * .16) * 5e3
    w(f"E2 ten inverters, 4380 night hours: idle "
      f"{COEF[0] * 5e4 * 4.38:.0f} MWh; with 2 Mvar each {n40:.1f} kW a unit, "
      f"{n40 * 43.8:.0f} MWh")
    w(f"E6 limit 1.1: I+ alone P 0.77, swing 0.33, link "
      f"{.33 * 1.25e6 / (2 * PI * 100 * C_LINK * 1000):.0f} V; balanced I+ "
      f"{.77:.2f}, I- {.33:.2f}, P {.7 * .77 - .3 * .33:.2f}")
    w(f"E10 forty stacks, ten clocks: 1.42 % / sqrt(10) = "
      f"{1.42 / math.sqrt(10):.2f} %")
    w("E11 cut {:.1f} MW: battery 5.0, wind {:.2f}, PV {:.2f} MW".format(
        *share_the_cut()))
    w("E5 dips: " + "; ".join(f"V {v}: Iq {dip(v)[0]:.2f}, Ip {dip(v)[1]:.2f}, "
                             f"P {v * dip(v)[1]:.2f}" for v in (.85, .7, .5, .2)))
    w("P. project: offer of a 630 V inverter for block 2, 2.5 kHz")
    for v_ll, f in ((600.0, 3000.0), (630.0, 2500.0)):
        q = budget(v_ll=v_ll, f_sw=f, v_dc=1000.0)
        w(f"P  {v_ll:.0f} V, {f:.0f} Hz: I {q['i_rms']:.0f} A a stack, semi "
          f"{q['semi'] / 1e3:.1f}, total {q['total'] / 1e3:.1f} kW, eta "
          f"{q['eta']:.4f}, T1 {q['t1']:.0f} W, T_j {q['tj']:.1f} C, flow "
          f"{q['flow']:.2f} kg/s")
    emit("lessons", o)
    data()


def data() -> None:
    t, a = current_loop(300)
    b = current_loop(600)[1]
    e = np.where(t < 1e-3, 0, 1 - np.exp(-2 * PI * 300 * (t - 1e-3)))
    csv("ch09-r-icurrent.csv", "t,ideal,a,b", [
        (f"{1e3 * t[k]:.2f}", f"{e[k]:.4f}", f"{a[k]:.4f}", f"{b[k]:.4f}")
        for k in range(0, len(t), 20)])
    csv("ch09-r-dcfault.csv", "t,i,v", [
        (f"{1e3 * q[0]:.3f}", f"{q[1] / 1e3:.3f}", f"{q[2] / 1e3:.4f}")
        for q in link_fault()["wave"][::150]])
    fc = filtered_current()
    csv("ch09-r-filtered.csv", "t,v,i", [
        (f"{k / 3e3:.4f}", f"{fc['leg'][k]:.0f}", f"{fc['i'][k]:.1f}")
        for k in range(0, 60000, 40)])
    r1 = stack_ripple()
    r4 = sum(stack_ripple(k / 4) for k in range(4))
    k0 = len(r1) // 3                    # two carrier periods
    csv("ch09-r-interleave.csv", "t,one,sum4", [
        (f"{(k - k0) / 400 / F_SW * 1e6:.1f}", f"{r1[k]:.1f}",
         f"{r4[k] / 4:.1f}") for k in range(k0, k0 + 801, 5)])
    csv("ch09-r-tjyear.csv", "day,swing", [
        (k + 1, f"{x:.1f}") for k, x in enumerate(thermal_year()["swing"])])
    t, on, v_l, i = buck_wave()
    csv("ch09-r-buck.csv", "t,vsw,i",
        [(f"{a:.4f}", int(b), f"{c0:.2f}") for a, b, c0 in
         zip(t[::2], on[::2], i[::2])])
    x = np.arange(0, 1001, 20)
    csv("ch09-r-devices.csv", "i,igbt,mos",
        [(k, f"{.8 + .7e-3 * k:.4f}", f"{2.5e-3 * k:.4f}") for k in x])
    th = np.linspace(0, 360, 361)
    ph = [np.sin(np.radians(th - 120 * k)) for k in range(3)]
    vd = (np.max(ph, axis=0) - np.min(ph, axis=0)) * 400 * S2 / S3
    csv("ch09-r-rect.csv", "a,vd,vab", [
        (int(a), f"{b:.1f}", f"{c0:.1f}") for a, b, c0 in
        zip(th, vd, (ph[0] - ph[1]) * 400 * S2 / S3)])
    # references with and without third harmonic, at the linear limit
    s = np.sin(np.radians(th))
    s3 = np.sin(np.radians(3 * th))
    csv("ch09-r-third.csv", "a,plain,inj,third",
        [(int(a), f"{2 / S3 * b:.4f}", f"{2 / S3 * (b + c0 / 6):.4f}",
          f"{2 / S3 * c0 / 6:.4f}") for a, b, c0 in zip(th, s, s3)])
    a = array_year()
    vi = a["v_inv"][a["v_mp"] > 0]
    pp = a["p_string"][a["v_mp"] > 0]
    ed = np.arange(880, 1181, 20)
    h, _ = np.histogram(vi, ed)
    en, _ = np.histogram(vi, ed, weights=pp)
    csv("ch09-r-vmp.csv", "v,h,e", [
        (int(q + 10), int(k), f"{100 * z / pp.sum():.2f}")
        for q, k, z in zip(ed[:-1], h, en)])
    f = np.linspace(500, 6000, 56)
    ipk = 5.26e6 / S3 / 690 * S2
    d = DEV_WIND
    ct, cd = pe.conduction_losses(ipk, .98, .95, d["v_t0"], d["r_t"], d["v_d0"],
                                  d["r_d"])
    rows = []
    for q in f:
        st, sd = pe.switching_losses(ipk, 1150, q, d["e_on_off"], d["e_rr"],
                                     d["i_ref"], d["v_ref"])
        rows.append((f"{q / 1e3:.2f}", f"{6e-3 * (ct + cd):.2f}",
                     f"{6e-3 * (st + sd):.2f}", f"{6e-3 * (ct + cd + st + sd):.2f}"))
    csv("ch09-r-fsw.csv", "f,cond,sw,tot", rows)
    p = np.linspace(.03, 1, 98)
    csv("ch09-r-eff.csv", "p,eff,c0,c1,c2", [
        (f"{q:.3f}", f"{100 * float(eff(q)):.3f}", f"{5e3 * COEF[0]:.3f}",
         f"{5e3 * COEF[1] * q:.3f}", f"{5e3 * COEF[2] * q * q:.3f}") for q in p])
    ta = np.arange(20, 61, 1)
    csv("ch09-r-derate.csv", "t,lo,hi", [
        (int(q), f"{5 * float(pe.derating(q, 1000)):.3f}",
         f"{5 * float(pe.derating(q, 1200)):.3f}") for q in ta])
    tt = np.linspace(0, 15, 151)
    csv("ch09-r-precharge.csv", "t,v,i", [
        (f"{q:.1f}", f"{1100 * (1 - math.exp(-q / 2.64)):.1f}",
         f"{20 * math.exp(-q / 2.64):.3f}") for q in tt])
    c = mp.PVM_550
    vv = np.arange(0, 1291, 10)
    cs = [c.at(1000, 25, 26), c.at(500, 25, 26), c.at(1000, 65, 26)]
    csv("ch09-r-pv.csv", "v,a,b,c", [
        (int(q),) + tuple(f"{float(k.p(q)) / 1e3 if q < k.voc else 0:.3f}"
                          for k in cs) for q in vv])
    # one switching leg: mean over each carrier period follows the sine
    n, mf, m = 3600, 15, .8
    _, sw = pe.spwm_leg(m, F1, mf * F1, n)
    mean = np.repeat(sw.reshape(mf, -1).mean(axis=1), n // mf)
    ang = np.arange(n) * 360 / n
    csv("ch09-r-leg.csv", "a,s,mean,ref", [
        (f"{q:.1f}", int(b), f"{z:.4f}", f"{.5 + .5 * m * math.sin(math.radians(q)):.4f}")
        for q, b, z in zip(ang[::3], sw[::3], mean[::3])])


if __name__ == "__main__":
    main()
