"""Chapter 8 (rewrite of 2026-12): the numbers of the lessons, the project
sheet and the exercises, and the data of the new figures.

    python -m companion.ch08.lessons

Writes expected/lessons.txt and diagrams/data/ch08-r-*.csv. The first-draft
programs stay as they were; their results that still hold are not repeated.
One basis: rotor 5.32 MW at 11.5 rpm, gearbox 0.98, generator 0.975,
converter 0.985 (chapters 4 and 11).
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch08.common import DATA, EXPECTED
from companion.ch08.examples_a import MOTOR
from companion.ch08.examples_more2 import size_pm_machine
from companion.ch08.examples_more3 import negative_sequence, run_up
from plantp import datapack
from plantp import machines as m
from plantp import wind

S3, MU0 = math.sqrt(3), 4e-7 * math.pi
P_NET, ETA = 5.0e6, 0.94
E_GEAR, E_GEN, E_CONV = 0.98, 0.975, 0.985
P_ROTOR = P_NET / ETA
P_SHAFT = P_ROTOR * E_GEAR
P_GEN = P_NET / E_CONV
FIXED = 0.35
N_ROT, N_GEN = 11.5, 1155.0
PRICE, RATE, YEARS = 70.0, 0.07, 25
V_DC = 1150.0
LAMBDA = 8.5                    # best tip-speed ratio of the blade model, group_c
L_S = 0.10e-3                   # synchronous inductance, H: 0.41 per unit
ALPHA_B = -0.0012               # remanence of the magnet, 1/K
T_LOAD0 = 40.0                  # starting torque of the compressor, N m
OUT: list[str] = []


def say(key: str, *values, fmt: str = ".4g") -> None:
    OUT.append(f"{key}: " + ", ".join(
        v if isinstance(v, str) else format(v, fmt) for v in values))


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(x if isinstance(x, str) else f"{x:.5g}" for x in r) + "\n")


def annuity(rate=RATE, years=YEARS):
    return (1 - (1 + rate) ** -years) / rate


# ------------------------------------------------------------ A: torque
def group_a() -> None:
    v = math.pi * 0.8 * N_GEN / 60
    say("chain MW rotor, shaft, gen, net", P_ROTOR / 1e6, P_SHAFT / 1e6, P_GEN / 1e6, 5.0)
    say("surface speed, emf, force, power e i, F v", v, 0.9 * 1.1 * v, 990.0,
        0.9 * 1.1 * v * 1000, 990 * v)
    for g in (4e-3, 3e-3, 5e-3):
        air, fe = 0.9 / MU0 * 2 * g, 0.9 / (MU0 * 2000) * 1.2
        say(f"gap {g * 1e3:.0f} mm: air, iron A, share", air, fe, 100 * air / (air + fe))
    say("iron at mu 500, 100", 0.9 / (MU0 * 500) * 1.2, 0.9 / (MU0 * 100) * 1.2)
    f = m.electrical_freq_hz(N_GEN, 6)
    phi = 2 / math.pi * 0.9 * math.pi * 0.8 * 1.1 / 6
    say("f, pole area, flux, E, N kw", f, math.pi * 0.8 * 1.1 / 6, phi, 690 / S3,
        690 / S3 / (4.44 * f * phi))
    say("poles for 50 Hz at 11.5", 6000 / N_ROT)
    t = m.torque_nm(P_SHAFT, N_GEN)
    say("T rotor MNm, gen kNm", m.torque_nm(P_ROTOR, N_ROT) / 1e6, t / 1e3)
    say("sigma force per m2 over the rotor of 0.8 x 1.1", t / (2 * math.pi / 4 * 0.64 * 1.1) / 1e3)
    for name, n, p, dl, j, ps in (("geared", 1155.0, 6, 0.73, 4.5e6, P_SHAFT),
                                  ("medium", 420.0, 24, 1.0, 4.0e6, P_SHAFT),
                                  ("direct", 11.5, 120, 5.0, 2.5e6, P_ROTOR)):
        r = size_pm_machine(ps, n, p, dl, j)
        say(f"{name}: T kNm, Vr, D, L, f, Cu t, mag t, Fe t, active t, Pcu kW, Pfe kW",
            r["T"] / 1e3, r["T"] / 80e3, r["D"], r["L"], r["f"], r["m_cu"] / 1e3, r["m_mag"] / 1e3,
            r["m_fe"] / 1e3, (r["m_cu"] + r["m_mag"] + r["m_fe"]) / 1e3, r["P_cu"] / 1e3, r["P_fe"] / 1e3)
    say("conductors in series x rms V x kw", 2 * 6.23 * .9 * 1.1 * v / math.sqrt(2) * .945)
    say("Q left at 5.08 of 5.4 MVA, Mvar", math.sqrt(5.4 ** 2 - (P_GEN / 1e6) ** 2))
    say("gearbox ratio for 1000 rpm", 1000 / N_ROT)
    say("I at 5.4 MVA 690, 3300; pf", 5.4e6 / S3 / 690, 5.4e6 / S3 / 3300, P_GEN / 5.4e6)
    for vv, n, a, r in ((690, 12, 240, .0754), (3300, 3, 150, .124)):
        i = P_GEN / S3 / vv / 0.94
        say(f"tower cable {vv} V: I, loss kW, Cu t", i, 3 * i * i * r * .11 / n * 1.2 / 1e3,
            3 * n * a * 1e-6 * 110 * 8.96)


# ------------------------------------------------------ B: machines on a grid
def group_b() -> None:
    im = m.InductionMachine(**MOTOR)
    s = im.slip_for_shaft_power(30e3)
    r = im.operate(s)
    say("motor slip, n, I, pf, T, Pin, Pag, Pcu2, eff", s, r["n_rpm"], abs(r["i1"]), r["pf"],
        r["torque"], r["p_in"], r["p_ag"], r["p_cu2"], 30e3 / r["p_in"], fmt=".5g")
    st = im.operate(1.0)
    say("start I, ratio, T, pf", abs(st["i1"]), abs(st["i1"]) / abs(r["i1"]), st["torque"], st["pf"])
    slips = np.linspace(.01, .5, 4901)
    tq = [im.operate(x)["torque"] for x in slips]
    say("pull-out T, slip", max(tq), slips[int(np.argmax(tq))])
    i90 = m.InductionMachine(**dict(MOTOR, v_ph=207.0))
    say("pull-out at 0.9 V", max(i90.operate(x)["torque"] for x in slips))
    z = MOTOR["v_ph"] / st["i1"]
    zb = .64
    tx = complex(.012 * zb, math.sqrt(.06 ** 2 - .012 ** 2) * zb) + complex(3.02e-3, 3.2e-3)
    for name, zs in (("transformer", tx), ("backup xd'", complex(.008, .16))):
        for how, k in (("DOL", 1.0), ("star-delta", 1 / 3), ("soft 3x", 3 * abs(r["i1"]) / abs(st["i1"])),
                       ("soft 4x", 4 * abs(r["i1"]) / abs(st["i1"])), ("converter 1x pf~1", 0)):
            if k:
                d = 1 - abs((z / k) / (z / k + zs))
            else:
                d = abs(r["i1"]) * zs.real / 230
            say(f"dip % {name} {how}", 100 * d)
    say("|z_lr|, |z tx|, |z g|, simple ratio", abs(z), abs(tx), abs(complex(.008, .16)), abs(tx) / (abs(z) + abs(tx)))
    # starting torque at the motor, with the dip of the source, against T_LOAD0
    for sg in (160, 200):
        zs = complex(.008, .16) * 200 / sg
        for how, k in (("DOL", 1.0), ("star-delta", 1 / 3), ("soft 3x", 3 * abs(r["i1"]) / abs(st["i1"])),
                       ("soft 4x", 4 * abs(r["i1"]) / abs(st["i1"]))):
            left = abs((z / k) / (z / k + zs))
            t0 = st["torque"] * (k if how == "star-delta" else k * k)
            say(f"start on {sg} kVA {how}: line A, T full V, dip %, T with dip, ok", abs(st["i1"]) * k, t0,
                100 * (1 - left), t0 * left ** 2, str(t0 * left ** 2 >= T_LOAD0 and left >= .85))
    say("half m v2 load 1, 15 kg m2 kJ", .5 * (50 * math.pi) ** 2 / 1e3, 7.5 * (50 * math.pi) ** 2 / 1e3)
    tr = r["torque"]
    for name, vv, jj, load, te in (
            ("comp 100", 1, 1.0, lambda x: T_LOAD0 + .2 * tr * x * x, 3),
            ("comp 81", .813, 1.0, lambda x: T_LOAD0 + .2 * tr * x * x, 3),
            ("fan 100", 1, 15.0, lambda x: tr * (x / .9835) ** 2, 20),
            ("fan 81", .813, 15.0, lambda x: tr * (x / .9835) ** 2, 20)):
        q = run_up(vv, jj, load, t_end=te)
        say(f"run-up {name}: t95, rotor kJ", q["t95"], q["e95"][0] / 1e3)
    acc_ = [run_up(vv, 1.0, lambda x: T_LOAD0 + .2 * tr * x * x, t_end=2) for vv in (1, .942, .813)]
    csv("ch08-r-accel.csv", "t,n100,n94,n81", [(acc_[0]["rec"][i][0], *[q["rec"][i][1] for q in acc_]) for i in range(0, 1500, 20)])
    for u in (1, 2, 3, 5):
        for kw in np.arange(30, 10, -.05):
            sk = im.slip_for_shaft_power(1e3 * kw)
            if abs(im.operate(sk)["i1"]) + abs(negative_sequence(u, sk)["i1"]) <= abs(r["i1"]):
                break
        say(f"unbalance {u} %: load that keeps the worst phase at rated current, %", 100 * kw / 30)
        i2 = abs(negative_sequence(u, s)["i1"])
        k = i2 / abs(r["i1"])
        say(f"unbalance {u} %: I2 %, worst phase heat", 100 * k, (1 + k) ** 2)
    ir = 200e3 / S3 / 400
    for pf in (.8, 1.0):
        i = complex(pf, -math.sqrt(1 - pf * pf))
        e = m.sm_emf(1 + 0j, i, 2.5)
        say(f"sync pf {pf}: E pu, delta", abs(e), math.degrees(math.atan2(e.imag, e.real)))
    say("half load at E 2: delta, Q; Pmax kW", math.degrees(math.asin(.4 * 2.5 / 2)),
        (2 * math.cos(math.asin(.5)) - 1) / 2.5, .8 * 200)
    say("rated I", ir)
    say("10 deg pu", 2 * math.sin(math.radians(5)))
    say("beat s at 0.1 Hz; current pu 10 deg over xd''+xg .18", 10.0, .1743 / .18)
    env = lambda t: (1 / .12 - 1 / .2) * math.exp(-t / .03) + (1 / .2 - .4) * math.exp(-t / .4) + .4
    say("fault pu at 0, .02, .1, .5, 1", *[env(t) for t in (0, .02, .1, .5, 1.0)])
    csv("ch08-r-fault.csv", "t,i", [(t, env(t)) for t in np.linspace(0, 1, 201)])
    loads = ((12, .9), (8, .95), (60, .85), (25, .85), (3, .95), (4, .9))
    p = sum(a for a, _ in loads)
    q = sum(a * math.tan(math.acos(b)) for a, b in loads)
    say("backup P, Q, S, S+25 %", p, q, math.hypot(p, q), 1.25 * math.hypot(p, q))
    for sg in (125, 200, 275):
        zg = complex(.01, .2) * 160 / sg
        say(f"DOL dip on {sg} kVA", 100 * (1 - abs(z / (z + zg))))
    k_s = .8 * math.cos(math.asin(.5 / .8))
    w = math.sqrt(2 * math.pi * 50 * k_s / 2)
    say("swing d0, Ks, Hz", math.degrees(math.asin(.5 / .8)), k_s, w / 2 / math.pi)
    d, wr, rows = math.asin(.5 / .8), 0.0, []
    for i in range(3001):
        t = i * 1e-3
        if i % 15 == 0:
            rows.append((t, math.degrees(d)))
        acc = 2 * math.pi * 50 / 2 * (.6 - .8 * math.sin(d) - .02 * wr)
        wr += acc * 1e-3
        d += wr * 1e-3
    csv("ch08-r-swing.csv", "t,d", rows)
    say("swing new angle, peak", math.degrees(math.asin(.6 / .8)), max(x[1] for x in rows))


# ------------------------------------------------------------ C: free speed
def cp_curve():
    blade = wind.design_blade(radius=75.0)
    lam = np.arange(2.0, 20.01, .25)
    return lam, np.array([max(0.0, wind.bem(blade, float(x)).cp) for x in lam])


def rotor_year(speed) -> np.ndarray:
    """Net W in every hour for the rotor speeds (rpm) given for every hour."""
    lam, cp = cp_curve()
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    tsr = speed * math.pi / 30 * 75 / np.maximum(v, .1)
    c = np.interp(tsr, lam, cp, left=0.0, right=0.0)
    p = np.minimum(.5 * 1.056 * math.pi * 75 ** 2 * v ** 3 * c * ETA, P_NET)
    p[(v < 3) | (v > 25)] = 0
    return p


def free_gap(n=10.25) -> float:
    """MWh a year that one fixed rotor speed loses against the free speed."""
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    free = np.clip(LAMBDA * v / 75 * 30 / math.pi, 5.0, N_ROT)
    return (rotor_year(free).sum() - rotor_year(np.full_like(v, n)).sum()) / 1e6


def group_c() -> None:
    lam, cp = cp_curve()
    k = int(np.argmax(cp))
    say("lambda opt, cp", lam[k], cp[k])
    area = math.pi * 75 ** 2
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    rho = 1.056

    def yearly(n=None, lo=5.0, hi=11.5):
        """Net MWh; n = fixed rotor speed, None = the best speed in lo..hi."""
        return hourly(np.clip(lam[k] * v / 75 * 30 / math.pi, lo, hi) if n is None else np.full_like(v, n)).sum() / 1e6

    def hourly(speed):
        tsr = speed * math.pi / 30 * 75 / np.maximum(v, .1)
        c = np.interp(tsr, lam, cp, left=0.0, right=0.0)
        p = np.minimum(.5 * rho * area * v ** 3 * c * ETA, P_NET)
        p[(v < 3) | (v > 25)] = 0
        # above rated wind pitch holds rated power at either speed
        return p
    free = yearly()
    say("free-speed year MWh; mean wind", free, v.mean())
    best = max((yearly(n), n) for n in np.arange(6, 12.01, .25))
    say("best fixed speed rpm, MWh, loss %", best[1], best[0], 100 * (1 - best[0] / free))
    two = lambda hi: np.maximum(hourly(np.full_like(v, hi / 1.5)), hourly(np.full_like(v, hi))).sum() / 1e6
    b2 = max((two(h), h) for h in np.arange(8, 14, .25))
    say("two speeds 1:1.5: high rpm, MWh, loss %", b2[1], b2[0], 100 * (1 - b2[0] / free))
    say("fixed speed against free, MWh a year", free - best[0])
    for n in (8.0, 10.0, 11.5):
        say(f"fixed {n}: loss %", 100 * (1 - yearly(n) / free))
    dfig = yearly(lo=11.5 * 1050 / 1800, hi=11.5)
    say("limited range 6.7-11.5: loss %", 100 * (1 - dfig / free))
    rows = []
    for n in np.arange(3, 13.01, .1):
        w = n * math.pi / 30
        rows.append([n] + [.5 * rho * area * u ** 3 * float(np.interp(w * 75 / u, lam, cp, left=0, right=0)) / 1e6
                           for u in (5.0, 7.0, 9.0)])
    csv("ch08-r-freespeed.csv", "n,p5,p7,p9", rows)
    for j, u in enumerate((5.0, 7.0, 9.0)):
        col = [r[j + 1] for r in rows]
        i = int(np.argmax(col))
        at = float(np.interp(best[1], [r[0] for r in rows], col))
        say(f"wind {u}: best rpm, MW, MW at best fixed", rows[i][0], col[i], at)
    say("rpm at lambda opt for 7, 10 m/s", *[lam[k] * u / 75 * 30 / math.pi for u in (7, 10)])
    for n in (1800, 1950, 1050):
        s = m.slip(1500, n)
        p = P_SHAFT if n >= 1800 else P_SHAFT * (n / 1800) ** 3
        say(f"DFIG {n}: s, shaft, stator, rotor MW", s, p / 1e6, p / (1 - s) / 1e6, m.dfig_rotor_power(p, s) / 1e6)
    e_pk = 690 * math.sqrt(2 / 3)
    lim = V_DC / S3 * .95
    say("EMF 600 rpm, 15 % over, its line peak", 690 * 600 / 1155, 690 * 1.15, 690 * 1.15 * math.sqrt(2))
    say("phase peak rated, limit, rpm at limit", e_pk, lim, 1155 * lim / e_pk)
    psi = e_pk / (2 * math.pi * 57.75)
    iq = m.torque_nm(P_SHAFT, N_GEN) / (1.5 * 3 * psi)
    say("psi, iq pk, rms, share of 4518", psi, iq, iq / math.sqrt(2), iq / math.sqrt(2) / 4518)
    say("id for 1400 rpm A pk, no torque", (e_pk * 1400 / 1155 - lim) / (2 * math.pi * 70 * L_S))
    x_drop = 2 * math.pi * 57.75 * L_S * iq
    say("X pu; drop of iq, phase peak at rated torque, rpm at limit", 2 * math.pi * 57.75 * L_S / (690 ** 2 / 5.4e6),
        x_drop, math.hypot(e_pk, x_drop), 1155 * lim / math.hypot(e_pk, x_drop))
    for tm in (-10, 20, 100):
        kf = 1 + ALPHA_B * (tm - 20)
        say(f"magnet {tm} C: flux, control rpm, diode rpm, A for rated torque", kf, 1155 * lim / e_pk / kf,
            1155 * V_DC / (e_pk * S3) / kf, iq / math.sqrt(2) / kf)
    amps = lambda mva: 1.1 * mva * 1e6 / S3 / 33e3
    say("fault coupler closed: wind 66, PV 55 MVA A, share % of 8.96 kA", amps(66), amps(55), 100 * amps(121) / 8960)
    say("fault one section: 60.5 MVA A, share % of 6.0 kA", amps(60.5), 100 * amps(60.5) / 6000)
    say("synchronous 121 MVA x'' .2 kA", 121e6 / S3 / 33e3 / .2 / 1e3)
    say("inertia energy at H 5.86e7", .5 * 5.86e7 * (N_ROT * math.pi / 30) ** 2 / 1e6)
    e0 = .5 * 5.86e7 * (N_ROT * math.pi / 30) ** 2
    for t in (.15, .5, 1.0):
        say(f"dip {t} s: MJ, speed +%", P_ROTOR * t / 1e6, 100 * (math.sqrt(1 + P_ROTOR * t / e0) - 1))


# --------------------------------------------------------- D: losses, heat
def loss_year(share=FIXED, eta=E_GEN, k=1.5):
    """Hourly output and loss (W) of one generator: iron and friction follow
    speed ** k, copper follows torque squared. k = 1.5 is a teaching value."""
    h, c = datapack.load_hourly(), datapack.load_power_curve()
    v = h["ws_100m_ms"].to_numpy()
    p = 1e3 * np.interp(v, c["wind_speed_ms"], c["power_kw"]) / E_CONV
    n = np.clip(LAMBDA * v / 75 * 30 / math.pi, 5.0, N_ROT) / N_ROT
    t = p / P_GEN / n
    base = P_GEN * (1 / eta - 1)
    return p, np.where(p > 0, base * (share * n ** k + (1 - share) * t * t), 0.0)


def hours(k=1.5) -> tuple:
    """Equivalent hours at rated loss: running, speed part, torque part, x^2."""
    p, fix = loss_year(1.0, .5, k)
    _, load = loss_year(0.0, .5, k)
    run = p > 0
    return run.sum(), fix[run].sum() / P_GEN, load[run].sum() / P_GEN, ((p / P_GEN) ** 2).sum()


def group_d() -> None:
    loss = P_GEN * (1 / E_GEN - 1)
    say("rated loss kW, copper, core, friction, rest", loss / 1e3, *[loss * k / 1e3 for k in (.42, .28, .07, .23)])
    for sh in (.2, .35, .5):
        say(f"eff fixed {sh} at 10,25,50,100 %", *[m.efficiency(x, P_GEN, E_GEN, sh) for x in (.1, .25, .5, 1)])
    say("best load for 35 %", math.sqrt(.35 / .65))
    csv("ch08-r-eff.csv", "x,e20,e35,e50", [(x, *[100 * m.efficiency(x, P_GEN, E_GEN, sh) for sh in (.2, .35, .5)])
                                              for x in np.arange(.04, 1.101, .01)])
    af = annuity()
    res = {}
    for sh in (.2, .35, .5):
        p, q = loss_year(sh)
        res[sh] = q.sum() / 1e6
        say(f"  exponent 1, 1.5, 2: loss MWh", *[loss_year(sh, k=k)[1].sum() / 1e6 for k in (1, 1.5, 2)])
        say(f"year share {sh}: out MWh, loss MWh, mean eff", p.sum() / 1e6, res[sh], 100 * p.sum() / (p.sum() + q.sum()), fmt=".5g")
    p, q = loss_year()
    say("run share, low half share hours", (p > 0).mean(), ((p > 0) & (p < .5 * P_GEN)).mean() / (p > 0).mean())
    hist, edges = np.histogram((p / P_GEN)[p > 0], bins=10, range=(0, 1.0001))
    csv("ch08-r-loadhist.csv", "x,h", [(.5 * (i + j), float(k)) for i, j, k in zip(edges[:-1], edges[1:], hist)])
    say("at rated eff loss MWh, ratio", p.sum() / 1e6 * (1 / E_GEN - 1), res[.35] / (p.sum() / 1e6 * (1 / E_GEN - 1)))
    run, h_n, h_t, h_x = hours()
    say("hours running, speed part, torque part, sum x^2", run, h_n, h_t, h_x, fmt=".5g")
    for k in (1, 1.5, 2):
        say(f"exponent {k}: speed part, torque part MWh; bid B MWh", loss * .35 * hours(k)[1] / 1e6, loss * .65 * h_t / 1e6,
            loss_year(.2, .973, k)[1].sum() / 1e6)
    say("constant-speed law MWh", loss * (.35 * run + .65 * h_x) / 1e6)
    say("annuity; value 1 kW speed part, 1 kW torque part (u)", af, h_n * PRICE / 1e3 * af, h_t * PRICE / 1e3 * af)
    d = 12 * (res[.35] - res[.2])
    say("12 machines: loss 35, 20, diff MWh, u/yr, PV", 12 * res[.35], 12 * res[.2], d, d * PRICE, d * PRICE * af, fmt=".5g")
    say("20 yr GWh, turbine-years, farm-years", 12 * res[.35] * 20 / 1e3, 12 * res[.35] * 20 / (p.sum() / 1e6), 12 * res[.35] * 20 / (12 * p.sum() / 1e6))
    ch = lambda x: [m.efficiency(x, 1, e, s) for e, s in ((.98, .3), (.975, .35), (.985, .2))]
    for x in (1, .5, .25, .1):
        say(f"chain at {x}", *ch(x), math.prod(ch(x)))
    pcu = .42 * loss
    say("rise K, mean, hot spot; at 110, 120 %", .8 * pcu / 1e3, 40 + .8 * pcu / 1e3, 50 + .8 * pcu / 1e3,
        .8 * pcu * 1.21 / 1e3, .8 * pcu * 1.44 / 1e3)
    say("air m3/s 20 K, water kg/s 8 K", loss / (1.2 * 1005 * 20), loss / (4180 * 8))
    say("life at 94+.. rel to rated, 110, 120 %", *[m.life_factor(50 + .8 * pcu * k / 1e3, 50 + .8 * pcu / 1e3, 1e5) for k in (1.21, 1.44)])
    say("life rel 130: 110 120 140 150", *[m.life_factor(t, 130, 1e5) for t in (110, 120, 140, 150)])
    # two bodies
    gw, gc, cw, cc, pfe = 1900.0, 6000.0, .35e6, 5.0e6, .28 * loss
    tau_w, tau_c = cw / gw / 60, cc / gc / 60
    say("tau winding, core min; steady winding, core", tau_w, tau_c, 40 + (pcu + pfe) / gc + pcu / gw, 40 + (pcu + pfe) / gc)

    def over(minutes):
        tw, tc, rows, top = 40 + (pcu + pfe) / gc + pcu / gw, 40 + (pcu + pfe) / gc, [], 0
        for i in range(0, 90 * 60):
            k = 1.69 if 600 <= i < 600 + 60 * minutes else 1.0
            if i % 20 == 0:
                rows.append((i / 60, tw, tc))
            f = gw * (tw - tc)
            tw += (k * pcu - f) / cw
            tc += (pfe + f - gc * (tc - 40)) / cc
            top = max(top, tw)
        return top, rows
    a, ra = over(1)
    b, rb = over(15)
    say("peak 1 min, 15 min, steady at 130 %", a, b, 40 + (1.69 * pcu + pfe) / gc + 1.69 * pcu / gw)
    csv("ch08-r-gust.csv", "t,w1,w15,c15", [(x[0], x[1], y[1], y[2]) for x, y in zip(ra, rb)])
    say("impulse: 2 x 1150 against 976", 2 * V_DC, 690 * math.sqrt(2), 2 * V_DC / (690 * math.sqrt(2)))


# ------------------------------------------------------------ E: building
def group_e() -> None:
    for s in (.35, .5, 1.0, 20):
        say(f"eddy {s} mm 57.75 Hz W/kg", math.pi ** 2 * 2e6 * (s / 1e3) ** 2 * 57.75 ** 2 * 1.5 ** 2 / 6 / 7650)
    for y in (9, 8, 7):
        say(f"kw span {y}/9 orders 1 5 7", *[m.winding_factor(54, 6, y, h) for h in (1, 5, 7)])
    say("kw 5/6 pitch q 2 48/8", *[m.winding_factor(48, 8, 5, h) for h in (1, 5, 7)])
    u = m.residual_unbalance(3000, 2.5, N_GEN)
    say("balance e um, U, F", u["e_um"], u["u_gmm"] / 1e3, u["force_n"])
    t = m.torque_nm(P_SHAFT, N_GEN)
    say("shaft MPa gen 0.18, rotor 0.75, 6x", 16 * t / math.pi / .18 ** 3 / 1e6, 16 * m.torque_nm(P_ROTOR, N_ROT) / math.pi / .75 ** 3 / 1e6, 96 * t / math.pi / .18 ** 3 / 1e6)
    pm, half = .9 ** 2 / 2 / MU0, math.pi * .8 * 1.1 / 2
    say("pressure kPa, half surface, pull 0.4 mm: gap 4, gap 16.6", pm / 1e3, half, .1 * pm * half / 1e3, .4 / 16.6 * pm * half / 1e3)
    p, _ = loss_year()
    _, tq = loss_year(0.0, .5)
    vv = datapack.load_hourly()["ws_100m_ms"].to_numpy()[p > 0]
    n = np.clip(LAMBDA * vv / 75 * 30 / math.pi, 5.0, N_ROT) / N_ROT * N_GEN
    rel = .4 + .6 * np.sqrt(tq[p > 0] / P_GEN)
    # average over revolutions: slow hours count less
    peq = float(((rel ** 3 * n).sum() / n.sum()) ** (1 / 3))
    rev = float((n * 60).sum())
    l_r = 12 ** 3 * 1e6
    say("bearing: Peq, Mrev/yr, L10 h rated, years at rated load & speed, years", peq, rev / 1e6, l_r / (N_GEN * 60), l_r / (N_GEN * 60) / 8760, l_r / peq ** 3 / rev)
    for lo, hi in ((0, .6), (.6, .85), (.85, 1.1)):
        k = (rel >= lo) & (rel < hi)
        say(f"bearing bin {lo}-{hi}: share of turns, cube-mean load", n[k].sum() / n.sum(),
            float(((rel[k] ** 3 * n[k]).sum() / n[k].sum()) ** (1 / 3)))
    say("C/P for 25 years", 12 * (25 / (l_r / peq ** 3 / rev)) ** (1 / 3))
    say("aluminium winding: area, mass against copper", 1.64, 1.64 * 2.70 / 8.96)
    b = m.bearing_freqs(N_GEN, 14, .04, .22)
    say("bearing freqs", b["fr"], b["bpfo"], b["bpfi"], b["bpfo"] / b["fr"])


# ------------------------------------------------------------ F: choice
TOPO = {"DFIG": [(.98, .30), (.970, .35), (.996, .20)], "HS": [(.98, .30), (.975, .35), (.985, .20)],
        "MS": [(.985, .30), (.975, .35), (.985, .20)], "DD": [(.960, .30), (.985, .20)]}
SCORE = {"DFIG": [3, 3, 5, 5], "HS": [5, 3, 5, 3], "MS": [5, 4, 4, 3], "DD": [5, 4, 2, 2]}
W = [30, 20, 20, 15, 15]
DFIG_RANGE = 0.9929             # share of the free-speed energy, group_c (6.7 to 11.5 rpm)


def topo_energy(eta: dict | None = None, slow: bool = False) -> dict:
    """Net MWh a year. eta: other generator efficiencies; slow: losses follow
    speed ** 1.5 and torque squared instead of the constant-speed law."""
    p, _ = loss_year()
    rot = p * E_CONV / ETA
    x = rot / rot.max()
    v = datapack.load_hourly()["ws_100m_ms"].to_numpy()
    n = np.clip(LAMBDA * v / 75 * 30 / math.pi, 5.0, N_ROT) / N_ROT if slow else np.ones_like(x)
    out = {}
    for name, st in TOPO.items():
        q = rot.copy()
        for i, (e, sh) in enumerate(st):
            if eta and name in eta and i == 1:
                e = eta[name]
            loss = (1 / e - 1) * (sh * n ** 1.5 + (1 - sh) * (x / n) ** 2)
            q = q * np.where(x > 0, x / (x + loss), 0.0)
        # the DFIG frees the speed only down to 1050/1800 of rated speed
        out[name] = q.sum() / 1e6 * (DFIG_RANGE if name == "DFIG" else 1.0)
    return out


def totals(e: dict, w=W, score=SCORE) -> dict:
    """Matrix totals; energy scores 3 plus one point for each percent."""
    return {k: (w[0] * (3 + 100 * (e[k] / e["HS"] - 1)) + sum(a * b for a, b in zip(w[1:], score[k]))) / 100 for k in e}


def group_f() -> None:
    e = topo_energy()
    lo, hi = min(e.values()), max(e.values())
    say("energy MWh", *[f"{k} {v:.0f} ({100 * (v / e['HS'] - 1):+.2f} %)" for k, v in e.items()])
    for name, rule in (("min-max", lambda x: 1 + 4 * (x - lo) / (hi - lo)), ("1 point per %", lambda x: 3 + 100 * (x / e["HS"] - 1))):
        for ww in (W, [20, 30, 20, 15, 15], [20, 20, 20, 15, 25]):
            say(f"{name} weights {ww}", *[f"{k} {(ww[0] * rule(e[k]) + sum(a * b for a, b in zip(ww[1:], SCORE[k]))) / 100:.2f}" for k in e])
    say("energy scores min-max, per %", *[f"{k} {1 + 4 * (v - lo) / (hi - lo):.1f} {3 + 100 * (v / e['HS'] - 1):.1f}" for k, v in e.items()])
    rows = []
    for name, rule in (("mm", lambda x: 1 + 4 * (x - lo) / (hi - lo)), ("pp", lambda x: 3 + 100 * (x / e["HS"] - 1))):
        rows.append([(W[0] * rule(e[k]) + sum(a * b for a, b in zip(W[1:], SCORE[k]))) / 100 for k in e])
    csv("ch08-r-matrix.csv", "i,mm,pp", [(i, a, b) for i, (a, b) in enumerate(zip(*rows))])
    out = lambda kw: P_GEN / 1e3 / (P_GEN / 1e3 + kw)
    show = lambda d, base=None: [f"{k} {v:.2f}" + (f" ({100 * (d[k] / base - 1):+.2f} %)" if base else "") for k, v in d.items()]
    cases = {"equal 97.5 %": None, "MS on its sizing loss 170": {"MS": out(170)},
             "both on sizing losses": {"HS": out(100), "MS": out(170)},
             "both scaled by 130/100": {"HS": out(130), "MS": out(221)}}
    for name, eta in cases.items():
        for slow in (False, True):
            d = topo_energy(eta, slow)
            say(f"{name}, speed law {slow}", *show(d, d["HS"]))
            say("   totals", *show(totals(d)))
    low = dict(SCORE, MS=[5, 3, 4, 3])
    say("weights 20 20 20 15 25", *show(totals(e, [20, 20, 20, 15, 25])), "| MS reliability 3:", *show(totals(e, [20, 20, 20, 15, 25], low)))
    say("weights as printed, MS reliability 3", *show(totals(e, W, low)))
    u = PRICE * annuity()
    p, _ = loss_year()
    conv = lambda k=1.5: loss_year(.2, E_CONV, k)[1].sum() / 1e6 * P_NET / P_GEN
    for name, mwh in (("one fixed speed", free_gap()), ("converter losses", conv()), ("DD against HS", e["DD"] - e["HS"]),
                      ("generator failures of one turbine", 599 / 12), ("1 % of energy", e["HS"] / 100)):
        say(f"cost table {name}: MWh/yr, u in 25 years", mwh, mwh * u, fmt=".5g")
    say("failures 25 yr, unavail %, MWh per yr", 12 * .05 * 25, 100 * .05 * 20 / 365, .05 * 20 * 24 * 2.08 * 12)


def main() -> None:
    for g in (group_a, group_b, group_c, group_d, group_e, group_f):
        OUT.append(f"-- {g.__name__}")
        g()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
