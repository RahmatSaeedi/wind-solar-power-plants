"""Chapter 7 (rewrite of 2026-12): every number of the lessons, worked
examples and the project sheet AC-001.

    python -m companion.ch07.lessons

Writes expected/lessons.txt and diagrams/data/ch07-r-*.csv. The first-draft
programs (examples_*.py, lab_d.py, integrated.py) stay as they were.
"""
from __future__ import annotations

import cmath
import math

import numpy as np

from companion.ch07.common import DATA, EXPECTED
from companion.ch07.lab_d import LOADS, LED_H, meter_record
from plantp import ac
from plantp.phasors import symmetrical_components

S3, W = math.sqrt(3), 2 * math.pi * 50
OUT: list[str] = []

# shared data of the chapter
R_KM, X_KM, C_KM = 0.125, 0.116, 0.21e-6    # 240 mm2 Al, 20 C (chapter 24)
KM, KM_ALL = 5.0, 21.0                      # wind feeder 1; six feeders
P_F, PF = 20e6, 0.95
S_SC, XR = 1000.0, 10.0                     # grid at the POC, MVA
S_T, UK, I0 = 126.0, 0.12, 0.003            # two main transformers together
N_U, S_U, UK_U, P_U = 22, 5.5, 0.06, 5.0    # units and their transformers
V = 230.0


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def pol(z: complex) -> str:
    return f"{abs(z):.5g}/_{math.degrees(cmath.phase(z)):.2f}"


def ph(mag: float, deg: float) -> complex:
    return cmath.rect(mag, math.radians(deg))


def q_of(p: float, pf: float) -> float:
    return p * math.tan(math.acos(pf))


def neutral(p, q, v=230.0):
    """Neutral current (A) from the phase powers in kW and kvar."""
    total = 0
    for angle, pk, qk in zip((0, -120, 120), p, q):
        v_ph = cmath.rect(v, math.radians(angle))
        total += (1000 * complex(pk, qk) / v_ph).conjugate()
    return abs(total)


def one_phase() -> None:
    for v in (400, 33e3, 132e3):
        i = ac.line_current_a(100e6, v, 1.0)
        say("why", V=v, I=i, loss_ratio=(i / ac.line_current_a(
            100e6, 132e3, 1.0)) ** 2)
    say("wave", peak=V * math.sqrt(2), period_ms=20, omega=W,
        v_2ms=V * math.sqrt(2) * math.sin(W * 2e-3), t30_ms=20 * 30 / 360,
        deg_3ms=360 * 50 * 0.003, lost_cycles=60 * 0.2,
        clock_s=60 * 0.2 / 50, peak33=33 / S3 * math.sqrt(2),
        peak33LL=33 * math.sqrt(2))
    r = V ** 2 / 2000
    say("heater", R=r, I=V / r, Im=V / r * math.sqrt(2),
        P_dc325=2 * V ** 2 / r)
    say("rms_shapes", sine=1 / math.sqrt(2), triangle=1 / S3,
        half_on=10 / math.sqrt(2), form=math.pi / 2 / math.sqrt(2))
    a, b = ph(87.48, 0), ph(92.08, -18.19)
    say("two_units", sum=pol(a + b), arithmetic=87.48 + 92.08,
        parts=f"{b.real:.2f}{b.imag:+.2f}j")
    x = W * 0.1
    say("inductor", X=x, I=V / x, E=0.5 * 0.1 * 2 * (V / x) ** 2,
        X5=5 * x, X_dc_R=V / 0.5)
    ic = 33e3 / S3 * W * C_KM
    say("cable", L_mH=X_KM / W * 1e3, Xc_kohm=1 / (W * C_KM) / 1e3, Ic=ic,
        kvar_km=S3 * 33e3 * ic / 1e3, I_5km=5 * ic, I_all=KM_ALL * ic,
        Mvar_all=S3 * 33e3 * ic * KM_ALL / 1e6)
    c = 5e6 / (W * 33e3 ** 2)
    say("cap", X100=1 / (W * 100e-6), I100=V * W * 100e-6, C_bank_uF=c * 1e6,
        I_bank=5e6 / S3 / 33e3)
    z = 8 + 6j
    say("motor", Z=abs(z), I=V / abs(z), pf=8 / 10, ang=pol(z),
        VR=8 * 23, VX=6 * 23)
    y = 1 / 10 + 1 / (-20j)
    say("par", Y=f"{y:.3f}", Z=pol(1 / y))
    v_l = V * (2 + 1j) / (2.05 + 1.10j)
    say("source", V=pol(v_l), drop_pct=100 * (1 - abs(v_l) / V))


def feeder(p=P_F, q=None, km=KM, x_km=X_KM):
    q = q_of(p, PF) if q is None else q
    zf = complex(R_KM, x_km) * km
    i = (complex(p, q) / (S3 * 33e3)).conjugate()
    vs = 33e3 / S3 + zf * i
    return dict(I=abs(i), R=zf.real, X=zf.imag, Q=q / 1e6,
                dv_exact=S3 * abs(vs) - 33e3,
                dv=(zf.real * p + zf.imag * q) / 33e3,
                part_P=zf.real * p / 33e3, part_Q=zf.imag * q / 33e3,
                pct=(zf.real * p + zf.imag * q) / 33e3 ** 2 * 100,
                angle=math.degrees(cmath.phase(vs)),
                loss_kW=3 * abs(i) ** 2 * zf.real / 1e3)


def feeders() -> None:
    say("feeder", **feeder())
    say("feeder_pf1", **feeder(q=0.0))
    say("feeder_absorb", **feeder(q=-q_of(P_F, PF)))
    say("feeder_absorb_half", **feeder(q=-0.5 * q_of(P_F, PF)))
    say("feeder_ch3", new=feeder(20.71e6)["dv"],
        old=feeder(20.71e6, x_km=0.110)["dv"])
    f0 = ac.resonance_hz(0.1, 100e-6)
    say("series_res", f0=f0, Qf=ac.q_series(2, 0.1, 100e-6), I=V / 2,
        VL=V / 2 * ac.reactance_l(f0, 0.1))
    s33 = 1 / (1 / S_SC + UK / S_T)
    q_cab = S3 * 33e3 * 33e3 / S3 * W * C_KM * KM_ALL / 1e6
    for q in (q_cab, q_cab + 5, q_cab + 15, q_cab + N_U * 0.2):
        say("parallel_res", S33=s33, Qc=q, h=math.sqrt(s33 / q),
            f=50 * math.sqrt(s33 / q))
    n = 33 / 0.69
    say("tx", n=n, n2=n * n, X_lv_mohm=UK_U * 0.69 ** 2 / S_U * 1e3,
        X_hv=UK_U * 33 ** 2 / S_U, busbar_hv=1e-3 * n * n,
        n600=33 / 0.6, Im_A=I0 * 63e6 / S3 / 132e3, Qm_two=I0 * S_T)


def one_phase_drop() -> None:
    """Group A: one core of wind feeder 1 against its return at earth."""
    i, phi = P_F / S3 / 33e3 / PF, math.acos(PF)
    r, x, u = R_KM * KM, X_KM * KM, 33e3 / S3
    dv = i * (r * math.cos(phi) + x * math.sin(phi))
    exact = abs(u + i * ph(1, -math.degrees(phi)) * complex(r, x)) - u
    say("drop one phase", V=u, I=i, phi=math.degrees(phi),
        part_R=i * r * math.cos(phi), part_X=i * x * math.sin(phi), dv=dv,
        exact=exact, pct=100 * dv / u, loss_kW=i * i * r / 1e3)
    say("drop resistive", dv=i * r, absorb=i * (r * math.cos(phi)
                                                 - x * math.sin(phi)))
    hot = 1 + 0.00403 * 70                       # aluminium, 20 -> 90 C
    f = feeder()
    say("feeder hot", factor=hot, loss_kW=f["loss_kW"] * hot,
        dv=f["part_P"] * hot + f["part_Q"], rating=410 * .675)
    say("feeder spread", share=(1 + 2 + 3 + 4) / 16, dv=f["dv"] * 10 / 16)


def ladder(p=1.0, q=0.0, steps=5) -> list:
    """Load flow by hand: all units at the 33 kV bus, reactances only.

    Each step: current from the last bus voltage, then both voltages.
    """
    xg, xt, v, rows = 0.1, UK * 100 / S_T, 1 + 0j, []
    for _ in range(steps):
        i = (complex(p, q) / v).conjugate()
        poc, v = 1 + 1j * xg * i, 1 + 1j * (xg + xt) * i
        s = poc * i.conjugate()
        rows.append(dict(i_re=i.real, i_im=i.imag, I=abs(i),
                         poc=abs(poc), bus=abs(v), bus_re=v.real,
                         bus_im=v.imag, Q=100 * s.imag))
    return rows


def poc_voltage(p, q) -> float:
    """Exact voltage at the POC (pu) behind the grid impedance."""
    z = (1 + 1j * XR) / math.hypot(1, XR) * 100 / S_SC
    v = 1 + 0j
    for _ in range(200):
        v = 1 + z * (complex(p, q) / v).conjugate()
    return abs(v)


def nodal(q_end=0.0) -> dict:
    """POC, 33 kV bus, end of wind feeder 1; pu on 100 MVA; constant power."""
    zg = (1 + 1j * XR) / math.hypot(1, XR) * 100 / S_SC
    zt = complex(0.290 / 63 * 100 / 126, UK * 100 / S_T)
    zf = complex(R_KM, X_KM) * KM / 10.89
    b = W * C_KM * KM * 10.89 / 2
    y = np.array([[1 / zg + 1 / zt, -1 / zt, 0],
                  [-1 / zt, 1 / zt + 1 / zf + 1j * b, -1 / zf],
                  [0, -1 / zf, 1 / zf + 1j * b]])
    s = np.array([0, 0.80, complex(0.20, q_end)])
    v = np.ones(3, complex)
    for _ in range(60):
        i = np.conj(s / v)
        i[0] += 1 / zg
        v = np.linalg.solve(y, i)
    s_poc = v[0] * np.conj((v[0] - 1) / zg)
    return dict(poc=abs(v[0]), bus=abs(v[1]), end=abs(v[2]),
                ang=math.degrees(cmath.phase(v[1])),
                P=100 * s_poc.real, Q=100 * s_poc.imag)


def three_phase() -> None:
    p, q = V * 100 * math.cos(math.pi / 6), V * 100 * 0.5
    say("pinst", P=p / 1e3, Q=q / 1e3, pmax=(p + V * 100) / 1e3,
        pmin=(p - V * 100) / 1e3, P3=3 * p / 1e3)
    say("copper", I1=1e5 / V, I3=1e5 / 3 / V, loss1=2 * (1e5 / V) ** 2,
        loss3=3 * (1e5 / 3 / V) ** 2, metal=1.5 / 6)
    vab = ph(400 / S3, 0) - ph(400 / S3, -120)
    say("vll", Vph=400 / S3, Vab=pol(vab), ph33=33 / S3, ph132=132 / S3)
    say("star_delta", I_star=400 / S3 / 10, P_star=400 ** 2 / 10 / 1e3,
        I_branch=40, I_line=40 * S3, P_delta=3 * 1.6 * 10)
    for name, p, v, pf in (
            ("aux 180 kW", 180e3, 400, 0.80), ("aux 180 kW", 180e3, 400, 0.95),
            ("feeder", 20e6, 33e3, 0.95), ("poc", 100e6, 132e3, 0.95),
            ("poc", 100e6, 132e3, 0.90), ("poc", 100e6, 132e3, 1.0),
            ("pv unit", 5e6, 600, 0.95), ("pv unit 1", 5e6, 600, 1.0),
            ("wt unit", 5e6, 690, 0.95), ("wt unit 1", 5e6, 690, 1.0),
            ("unit hv", 5e6, 33e3, 0.95), ("unit hv1", 5e6, 33e3, 1.0),
            ("bus", 100.5e6, 33e3, 0.95)):
        say("line", what=name, pf=pf, S=p / pf / 1e3,
            I=ac.line_current_a(p, v, pf))
    for v in (132, 33, 0.69, 0.6, 0.4):
        say("base", kV=v, Z=v * v / 100, I=1e5 / S3 / v)
    zt = UK * 100 / S_T
    say("pu", tx_two=zt, tx_one=UK * 100 / 63, grid=100 / S_SC,
        total=zt + 100 / S_SC, S33=100 / (zt + 0.1),
        S33_split=100 / (UK * 100 / 63 + 0.1),
        feeder=f"{R_KM * KM / 10.89:.4f}+j{X_KM * KM / 10.89:.4f}",
        unit=UK_U * 100 / S_U)
    va, vb, vc = ac.balanced_set(V)
    zs = (4 + 1.5j, 8 + 3j, 16 + 0j)
    i, i_n, _ = ac.unbalanced_wye((va, vb, vc), zs)
    say("unbal", ia=pol(i[0]), ib=pol(i[1]), ic=pol(i[2]), iN=pol(i_n))
    s0, s1, s2 = symmetrical_components(*i)
    say("unbal_seq", I0=abs(s0), I1=abs(s1), I2=abs(s2), ratio=abs(s2 / s1))
    i2, _, vn = ac.unbalanced_wye((va, vb, vc), zs, None)
    say("broken", Vn=pol(vn), Va=abs(i2[0] * zs[0]), Vb=abs(i2[1] * zs[1]),
        Vc=abs(i2[2] * zs[2]))
    # two resistive loads only, a hand case: 23 ohm on a, 92 ohm on b
    vl = S3 * V
    say("broken_two", I=vl / 115, Va=vl * 23 / 115, Vb=vl * 92 / 115)
    # u2 from three line voltages 400, 396, 404
    ab, bc, ca = 400.0, 396.0, 404.0
    beta = (ab ** 4 + bc ** 4 + ca ** 4) / (ab ** 2 + bc ** 2 + ca ** 2) ** 2
    root = math.sqrt(3 - 6 * beta)
    say("u2", beta=beta, u2=100 * math.sqrt((1 - root) / (1 + root)),
        dev=100 * 4 / 400)
    r, x = 0.0754 * 0.08, 0.080 * 0.08
    say("lv_drop", R_m=r * 1e3, X_m=x * 1e3,
        dv=150.7 * (r * 0.891 + x * math.sin(math.acos(0.891))),
        one=2 * 16 * 7.41 * 0.05, one_pct=2 * 16 * 7.41 * 0.05 / 2.3,
        three=16 * 7.41 * 0.05, three_pct=16 * 7.41 * 0.05 / 2.3)
    faults()


def first_peak(xr: float) -> float:
    """Largest first peak over sqrt2 I_k, fault at voltage zero (R-L)."""
    phi = math.atan(xr)
    th = np.linspace(0, 2 * math.pi, 200001)
    return float(np.max(np.sin(th - phi) + math.sin(phi)
                        * np.exp(-th / xr)))


def faults() -> None:
    zg = (1 + 1j * XR) / math.hypot(1, XR) * 0.1
    zt = complex(0.290 / 63 * 100 / 126, 0)
    zt = complex(zt.real, math.sqrt((UK * 100 / S_T) ** 2 - zt.real ** 2))
    for name, z, kv in (("poc", zg, 132), ("bus33", zg + zt, 33),
                        ("bus33 split", zg + 2 * zt, 33)):
        ik = 100 / abs(z) / S3 / kv
        xr = z.imag / z.real
        k = first_peak(xr)
        say("fault", at=name, z=abs(z), XR=xr, Ssc=100 / abs(z), Ik=ik,
            k=k, peak=k * math.sqrt(2) * ik, tau_ms=xr / W * 1e3)


def power() -> None:
    qc = 180 * (math.tan(math.acos(.8)) - math.tan(math.acos(.95)))
    say("pf", Q1=q_of(180, .8), Qc=qc, Q2=q_of(180, .95), I1=324.76, I2=273.5,
        dI=100 * (1 - .8 / .95), dloss=100 * (1 - (.8 / .95) ** 2))
    for p, pf in ((100, 1.0), (100, 0.95), (100, 0.90)):
        say("rating", P=p, pf=pf, S=p / pf, Q=q_of(p, pf), of126=p / pf / 1.26,
            of100=p / pf, of63=p / pf / 0.63)
    for p in (5.0, 4.5, 4.0, 2.5, 0.0):
        say("cap_q", P=p, Q=math.sqrt(S_U ** 2 - p * p),
            Q_lowV=math.sqrt((0.9 * S_U) ** 2 - p * p)
            if p < .9 * S_U else float("nan"))
    say("inv", I600=5.5e6 / S3 / 600, S_at_0p9=0.9 * S_U, I690=S_U * 1e6 / S3 / 690)
    for s in (1500, 1000, 500, 250):
        say("qv", Ssc=s, per_Mvar=100 / s, dv10=1000 / s, dv33=3290 / s,
            SCR=s / 100)
    r = 0.1 / math.hypot(1, XR)
    for q in (0, 0.329, -0.329):
        say("poc_dv", Q=q, dv=100 * (r + r * XR * q))


def main_transformers(size: float, n=2, p=100.0, pf=PF) -> dict:
    """Reactive demand and load of n main transformers of size MVA."""
    s_n, q = n * size, q_of(p, pf)
    q_t = UK * (math.hypot(p, q) / s_n) ** 2 * s_n + I0 * s_n
    s = math.hypot(p, q + q_t)
    return dict(size=size, Q=q_t, S=s, load_pct=100 * s / s_n,
                heat_pct=100 * (s / s_n) ** 2)


def one_out(size: float, pf=PF) -> float:
    """Largest P at the POC with one transformer (33 kV side at rating)."""
    q_t, a, b = (UK + I0) * size, 0.0, size
    for _ in range(60):
        m = (a + b) / 2
        a, b = (m, b) if math.hypot(m, q_of(m, pf) + q_t) < size else (a, m)
    return a


def balance(p=100.0, pf=PF, sign=1) -> dict:
    """Reactive power from the POC inwards to the units (voltages 1.0 pu)."""
    q = sign * q_of(p, pf)
    s = math.hypot(p, q)
    q_main = UK * (s / S_T) ** 2 * S_T + I0 * S_T
    q1 = q + q_main
    i = math.hypot(p, q1) * 1e6 / 6 / S3 / 33e3
    q_x = 6 * 3 * i * i * X_KM * KM_ALL / 6 / 1e6
    q_c = W * C_KM * KM_ALL * 33e3 ** 2 / 1e6
    q2 = q1 + q_x - q_c
    su = math.hypot(p, q2) / N_U
    q_ut = N_U * UK_U * su * su / S_U
    q3 = q2 + q_ut
    can = N_U * math.sqrt(S_U ** 2 - (p / N_U) ** 2)
    return dict(P=p, Qpoc=q, S_poc=s, main=q_main, bus=q1,
                S_bus=math.hypot(p, q1), feeders=q_x, cables=q_c, hv=q2,
                unit_tx=q_ut, units=q3, each=q3 / N_U, can=can,
                can_each=can / N_U, margin=can - q3,
                S_unit=math.hypot(p, q3) / N_U)


def waves() -> None:
    e = LED_H
    thd = math.sqrt(sum(x * x for x in e.values()))
    t = np.linspace(0, 2 * math.pi, 20000, endpoint=False)

    def wave(harm):
        # each odd harmonic peaks (with the right sign) at the voltage peak
        w = np.sin(t)
        for h, a in harm.items():
            w = w + a * np.sin(h * t) * (-1) ** ((h - 1) // 2)
        return w
    led = wave(e)
    rms = math.sqrt(1 + thd ** 2)
    say("led", thd=100 * thd, rms=rms,
        crest=np.max(np.abs(led)) * math.sqrt(2) / rms, pf=1 / rms,
        meter=np.mean(np.abs(led)) * math.pi / 2, neutral=3 * math.hypot(e[3], e[9]),
        n_over_ph=3 * math.hypot(e[3], e[9]) / rms,
        K=(1 + sum((h * a) ** 2 for h, a in e.items())) / rms ** 2,
        loss_n=(3 * math.hypot(e[3], e[9]) / rms) ** 2)
    say("inv_i", thd=100 * math.hypot(.04, .03), rms=math.sqrt(1.0025),
        pf=1 / math.sqrt(1.0025), K=(1 + .04 + .0441) / 1.0025)
    say("square", h1=4 / math.pi, thd=100 * math.sqrt(math.pi ** 2 / 8 - 1))
    s33 = 100 / (0.1 + UK * 100 / S_T)
    x = 33 ** 2 / s33
    i1 = 50e6 / S3 / 33e3
    v5, v7 = .04 * i1 * 5 * x, .03 * i1 * 7 * x
    u = 33e3 / S3
    say("vthd", Xsc=x, I1=i1, I5=.04 * i1, I7=.03 * i1, V5=v5, V7=v7,
        p5=100 * v5 / u, p7=100 * v7 / u, thd=100 * math.hypot(v5, v7) / u)
    say("cap5", i5=5 * .05, rms=math.hypot(1, .25))
    n = N_U
    for h, a in ((5, .04), (7, .03)):
        one = 100 * a * 5e6 / S3 / 33e3 * h * x / u
        say("sum_h", h=h, one=one, a1=one * n, a14=one * n ** (1 / 1.4),
            a2=one * math.sqrt(n))
    va, vb, vc = ac.balanced_set(V)
    i, _, _ = ac.unbalanced_wye((va, vb, vc), (4 + 1.5j, 8 + 3j, 16 + 0j))
    s = [v * k.conjugate() for v, k in zip((va, vb, vc), i)]
    tot = sum(s)
    say("sdefs", P=tot.real / 1e3, Q=tot.imag / 1e3, Svec=abs(tot) / 1e3,
        Sar=sum(map(abs, s)) / 1e3, pfv=tot.real / abs(tot),
        pfa=tot.real / sum(map(abs, s)), Sa=abs(s[0]) / 1e3,
        Sb=abs(s[1]) / 1e3, Sc=abs(s[2]) / 1e3)
    say("D", D=math.sqrt(rms ** 2 - 1))


def measuring() -> None:
    va, vb, vc = ac.balanced_set(400 / S3)
    z = 8 + 6j
    ia, ib, ic = va / z, vb / z, vc / z
    # meters in lines a and c, voltage against b
    w1 = ((va - vb) * ia.conjugate()).real
    w2 = ((vc - vb) * ic.conjugate()).real
    say("twowatt", I=abs(ia), Pph=3 * abs(ia) ** 2 * 8 / 1e3 / 3, W1=w1 / 1e3,
        W2=w2 / 1e3, P=(w1 + w2) / 1e3, Q=S3 * abs(w1 - w2) / 1e3)
    say("ct", factor=400 / 5 * 300, I_sec=368.3 / 80, V_sec=110)
    say("dip", residual=166 / 230, cycles=0.12 * 50)
    say("sheet", S=S3 * 690 * 4400 / 1e6, V_need=5.5e6 / S3 / 4400,
        pct=100 * 5.5e6 / S3 / 4400 / 690, dc=5 / .985,
        heat=(5 / .985 - 5) * 1e3, Q=math.sqrt((S3 * .690 * 4.4) ** 2 - 25))
    say("ct_error", GWh=295 * .002, money=295e3 * .002 * 70)
    r = meter_record()
    p = {k: r["p_" + k] for k in "abc"}
    q = {k: r["q_" + k] for k in "abc"}
    raw = sum(p[k].sum() for k in "abc") / 6
    fix = p["a"] - p["b"] + p["c"]
    fq = q["a"] - q["b"] + q["c"]
    e, eq = fix.sum() / 6, fq.sum() / 6
    b30 = fix.reshape(-1, 3).mean(axis=1).max()
    b60 = fix.reshape(-1, 6).mean(axis=1).max()
    k = int(np.argmax(fix))
    say("record", raw=raw, fixed=e, share=100 * raw / e, kvarh=eq,
        mean=e / 24, pf=e / math.hypot(e, eq), peak10=fix.max(),
        t_peak=f"{k // 6}:{k % 6 * 10:02d}", peak30=b30, peak60=b60,
        LF=e / 24 / b30, ea=p["a"].sum() / 6, eb=p["b"].sum() / 6,
        ec=p["c"].sum() / 6)
    hour = np.arange(144) / 6
    with open(DATA / "ch07-r-record.csv", "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write("h,pa,pb,pc,fixed,raw,vmin\n")
        for j in range(144):
            fh.write(f"{hour[j]:.3f},{p['a'][j]:.2f},{p['b'][j]:.2f},"
                     f"{p['c'][j]:.2f},{fix[j]:.2f},"
                     f"{p['a'][j] + p['b'][j] + p['c'][j]:.2f},"
                     f"{min(r['vmin_a'][j], r['vmin_b'][j]):.1f}\n")
    for name, sg, ang in (("ok", 1, 0), ("reversed", 1, 180),
                          ("current swap b", 1, 120), ("swap c", 1, -120)):
        say("sign", case=name, angle=-31.79 + ang,
            p=math.cos(math.radians(-31.79 + ang)))


def schedule(extra=()):
    """Per-phase P and Q (kW, kvar) of the schedule S0 plus extra loads."""
    p, q = dict.fromkeys("abc", 0.0), dict.fromkeys("abc", 0.0)
    rows = [d for d in LOADS if d.scenario == "S0"] + list(extra)
    for d in rows:
        for k in d.phases:
            w = d.p_kw * d.diversity / len(d.phases)
            p[k] += w
            q[k] += q_of(w, d.pf)
    return p, q


def supply(p, q, sizes=(100, 160, 250, 400), margin=1.25) -> dict:
    s = {k: math.hypot(p[k], q[k]) for k in "abc"}
    i = {k: 1e3 * s[k] / V for k in "abc"}
    pt, qt = sum(p.values()), sum(q.values())
    ang = dict(a=0, b=-120, c=120)
    i_n = abs(sum(ph(i[k], ang[k] - math.degrees(math.atan2(q[k], p[k])))
                  for k in "abc"))
    eq = 3 * max(s.values())
    pick = next(x for x in sizes if x >= margin * eq)
    drop = (0.012 * pt + math.sqrt(.06 ** 2 - .012 ** 2) * qt) / pick
    ih = 6e3 / (V * .95) * math.sqrt(sum(a * a for a in LED_H.values()))
    return dict(P=pt, Q=qt, S=math.hypot(pt, qt), pf=pt / math.hypot(pt, qt),
                Ia=i["a"], Ib=i["b"], Ic=i["c"], IN=i_n,
                IN_h=math.hypot(i_n, ih), Ih=ih, S_equiv=eq,
                need=margin * eq, pick=pick, I_rated=pick / S3 / .4,
                load_pct=100 * eq / pick, drop=100 * drop,
                Qc95=qt - q_of(pt, .95) if pt / math.hypot(pt, qt) < .95
                else 0)


def auxiliary() -> None:
    for name, extra in (("S0", ()), ("S1", [d for d in LOADS
                                            if d.scenario == "S1"])):
        p, q = schedule(extra)
        for k in "abc":
            say(f"sched {name}", phase=k, P=p[k], Q=q[k],
                S=math.hypot(p[k], q[k]), I=1e3 * math.hypot(p[k], q[k]) / V)
        say(f"supply {name}", **supply(p, q))
    p, q = schedule([d for d in LOADS if d.scenario == "S1"])
    r, x = 0.0754 * .08 / 2, 0.080 * .08 / 2
    i = 1e3 * math.hypot(p["a"], q["a"]) / V
    c = p["a"] / math.hypot(p["a"], q["a"])
    say("cable S1", dv=i * (r * c + x * math.sqrt(1 - c * c)), pf_a=c,
        i=i)
    for d in LOADS:
        w = d.p_kw * d.diversity
        say("load", name=d.name, P=d.p_kw, use=d.diversity, at_peak=w,
            Q=q_of(w, d.pf), phases=d.phases)
    say("sum_installed_S0", P=sum(d.p_kw for d in LOADS
                                  if d.scenario == "S0"))


def project() -> None:
    """Sheet AC-001: lamps 2 kW on each phase, control load stays on a."""
    p, q = lamps_only()
    i1 = 6e3 / (V * .95)
    ih = i1 * math.hypot(LED_H[3], LED_H[9])         # triplens add up
    for k in "abc":
        say("ac001", phase=k, P=p[k], Q=q[k], S=math.hypot(p[k], q[k]),
            I=1e3 * math.hypot(p[k], q[k]) / V)
    r = supply(p, q)
    r["Ih"], r["IN_h"] = ih, math.hypot(r["IN"], ih)
    say("ac001 supply", **r)
    say("ac001 neutral", route2=neutral(p.values(), q.values()),
        Ia_h=math.hypot(r["Ia"], r["Ih"]), Isc_kA=250 / .06 / S3 / 400)
    ang = dict(a=0, b=-120, c=120)
    for name, (pp, qq) in (("before", schedule([d for d in LOADS
                           if d.scenario == "S1"])), ("after", (p, q))):
        i = [ph(1e3 * math.hypot(pp[k], qq[k]) / V, ang[k]
                - math.degrees(math.atan2(qq[k], pp[k]))) for k in "abc"]
        s0, s1, s2 = symmetrical_components(*i)
        say("ac001 seq", when=name, I0=abs(s0), I1=abs(s1), I2=abs(s2),
            ratio=100 * abs(s2 / s1))
    say("ac001 qc", Qc=r["Q"] - q_of(r["P"], .95), S_after=r["P"] / .95)


def lamps_only() -> dict:
    """Sheet AC-001: control load stays on a, lamps 2 kW on each phase."""
    p, q = schedule([d for d in LOADS if d.scenario == "S1"])
    for k, w in (("a", -4.0), ("b", 2.0), ("c", 2.0)):
        p[k] += w
        q[k] += q_of(w, .95)
    return p, q


def options() -> None:
    """The three ways of balancing, all with the same neutral model."""
    s1 = [d for d in LOADS if d.scenario == "S1"]
    i1 = 6e3 / (V * .95)
    third = i1 * math.hypot(LED_H[3], LED_H[9])      # spread: triplens only
    all_h = i1 * math.sqrt(sum(a * a for a in LED_H.values()))
    base = schedule(s1)
    moved = tuple(dict(x) for x in base)
    for x, w in ((moved[0], 8.0), (moved[1], q_of(8., .95))):
        x["a"] -= w
        x["b"] += w
    both = tuple(dict(x) for x in moved)
    for x, w in ((both[0], 2.0), (both[1], q_of(2., .95))):
        x["a"] -= 2 * w
        x["b"] += w
        x["c"] += w
    for name, (p, q), ih in (("as built", base, all_h),
                             ("control to b", moved, all_h),
                             ("lamps only", lamps_only(), third),
                             ("both", both, third)):
        s = {k: math.hypot(p[k], q[k]) for k in "abc"}
        i = {k: 1e3 * s[k] / V for k in "abc"}
        mean = sum(i.values()) / 3
        i_n = neutral(p.values(), q.values())
        zs = [ph(i[k], a - math.degrees(math.atan2(q[k], p[k])))
              for k, a in zip("abc", (0, -120, 120))]
        _, s1_, s2_ = symmetrical_components(*zs)
        say("option", name=name, Pa=p["a"], Pb=p["b"], Pc=p["c"], Qa=q["a"],
            Qb=q["b"], Qc=q["c"], Sa=s["a"], Sb=s["b"], Sc=s["c"],
            Ia=i["a"], Ib=i["b"], Ic=i["c"], IN50=i_n, IN_h=ih,
            IN=math.hypot(i_n, ih), dev=100 * max(
                abs(x - mean) for x in i.values()) / mean,
            u2=100 * abs(s2_ / s1_), need=3.75 * max(s.values()),
            load=300 * max(s.values()) / 250)
        for k, z in zip("abc", zs):
            say("  phasor", phase=k, re=z.real, im=z.imag)
    base0 = schedule()
    for k, a in zip("abc", (0, -120, 120)):
        z = ph(1e3 * math.hypot(base0[0][k], base0[1][k]) / V,
               a - math.degrees(math.atan2(base0[1][k], base0[0][k])))
        say("S0 phasor", phase=k, I=pol(z), re=z.real, im=z.imag)
    say("lamp true pf", pf=.95 / 1.43576,
        Ia_h=math.hypot(150.7, all_h), Ic_h=math.hypot(237.3, all_h / 3))


def second_round() -> None:
    """Numbers added after the reviews of 2026-12-24."""
    one_phase_drop()
    for k, d in enumerate(ladder()):
        say("ladder", step=k + 1, **d)
    for size in (50, 55, 63):
        say("main tx", **main_transformers(size), one_out=one_out(size))
    say("bus current", P_only=1e8 / S3 / 33e3, pf95=1e8 / S3 / 33e3 / PF,
        with_q=109.171e6 / S3 / 33e3, units_fault=N_U * S_U / S3 / 33)
    say("balance98", **balance(pf=.98))
    for size in (S_SC,):
        for q in (.329, 0, -.329, -.0943):
            z = 100 / size
            r, x = z / math.hypot(1, XR), z * XR / math.hypot(1, XR)
            say("poc exact", Q=q, dv=100 * (poc_voltage(1, q) - 1),
                rule=100 * (r + x * q), second=100 * x * x / 2)
    q_cab, q_f = balance()["cables"], N_U * .2
    for s33, share in ((512.436, 1.0), (344.408, .5)):
        for name, n, bank in (("off", 0, 0), ("off", 0, 15), ("on", 1, 0),
                              ("on", 1, 15)):
            qc = (q_cab + n * q_f) * share + bank
            say("res", S=s33, units=name, bank=bank, Q=qc,
                h=math.sqrt(s33 / qc))
    say("res fifth", units=(512.436 / 25 - q_cab - 15) / .2)
    say("vthd poc", share=.1 / .195238, thd=2.83095 * .1 / .195238,
        split=2.83095 * 512.195 / 344.262)
    for v, s in ((33, 20), (.4, .25)):
        say("ohm085", kV=v, S=s, zb=v * v / s, pct=85 * s / v / v)
    say("inv dawn", A=.02 * 4811.25 * .30, other=.05 * 4811.25,
        share=2 * .30)
    say("neutral pf", ex=abs(ph(10, -math.degrees(math.acos(.95)))
                             + ph(10, -120)))
    say("ct cyclic", ratio=math.cos(math.radians(31.79 + 120)) / .85,
        other=math.cos(math.radians(31.79 - 120)) / .85)
    say("led tx", phase_a=1e3 * 58.1239 / 230,
        drop_a=100 * 3 * (.012 * 51.1 + .0587878 * 27.6979) / 250,
        drop_c=100 * 3 * (.012 * 48.4 + .0587878 * 25.2067) / 250)
    ys = [1 / z for z in (4 + 1.5j, 8 + 3j, 16 + 0j)]
    top = sum(v * y for v, y in zip(ac.balanced_set(V), ys))
    say("millman", Ya=f"{ys[0]:.4f}", Yb=f"{ys[1]:.4f}", Yc=f"{ys[2]:.4f}",
        sumY=f"{sum(ys):.4f}", top=pol(top), Vn=pol(top / sum(ys)))
    say("cable poc", Q_cab=q_cab, Im_main=I0 * S_T, left=q_cab - I0 * S_T,
        five_km=q_cab * 5 / 21)


def csvs() -> None:
    f = np.linspace(20, 100, 161)
    with open(DATA / "ch07-r-z.csv", "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write("f,z\n")
        for k in f:
            fh.write(f"{k:.2f},{abs(ac.rlc_series(2, .1, 100e-6, k)):.3f}\n")


def main() -> None:
    one_phase()
    feeders()
    for q in (0.0, -0.05):
        say("nodal", q_end=q, **nodal(q))
    three_phase()
    power()
    for sg in (1, -1):
        say("balance", **balance(sign=sg))
    say("balance90", **balance(p=90))
    q_night = balance()["cables"] - I0 * S_T
    say("night", Q=q_night)
    waves()
    measuring()
    auxiliary()
    project()
    options()
    second_round()
    csvs()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8",
                                          newline="\n")
    print(text)


if __name__ == "__main__":
    main()
