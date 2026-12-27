"""Chapter 27 (rewrite of 2026-12): every number of the lessons, worked
examples and project sheet PQ-001.

    python -m companion.ch27.lessons

Writes expected/lessons.txt and diagrams/data/ch27-r-*.csv. The first-draft
programs stay as they were (chapter 59 and appendix X use their results).
Corrected here:
- the 33 kV bus is split: one half has one main transformer, its own cables
  and 11 units. The first draft put the cables and all 26 units of both
  halves on one transformer;
- cable sections and lengths are those of chapters 18 and 24, the filter
  capacitance per unit is that of chapter 7 (0.2 Mvar), behind the unit's
  transformer;
- the ramp is judged by the cloud edge of chapter 12, not by the synthetic day;
- the auxiliary board hangs on 400 kVA (chapter 23), not 250;
- the damped filter has its resistor across the reactor; the first draft put
  26 ohm in series, which would lose 96 kW at 50 Hz in each filter;
- the voltage change of a plant trip is solved, not only estimated.
Teaching values A-336 to A-340. Nothing here is a recommended design.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch24 import lessons as l24
from companion.ch24 import sources as s24
from companion.ch27 import examples_ad as ad
from companion.ch27 import examples_n as en
from companion.ch27 import examples_x as ex
from companion.ch27 import examples_y as ey
from companion.ch27 import lab_d as ld
from companion.ch27 import sources as src
from companion.ch27.common import DATA, EXPECTED
from plantp import pq

OUT: list[str] = []
S3 = math.sqrt(3)
W = 2 * math.pi * 50
KV = 33.0
ZB33 = KV ** 2 / 100              # ohm, base 100 MVA
ZB132 = 132.0 ** 2 / 100
LINE = (0.847, 2.824)             # ohm, 7.06 km of 132 kV line
X_MAIN, R_MAIN = 0.12 * 100 / 63, 0.29 / 63 * 100 / 63
X_UNIT = 0.06 * KV ** 2 / 5.5     # ohm at 33 kV, one unit transformer
R_UNIT = 0.007 * KV ** 2 / 5.5
Q_UNIT = 0.2                      # Mvar, filter capacitor of one unit (chapter 7)
GRID = {900: 6.0, 1000: 10.0, 1500: 8.0}          # MVA: X/R
ORDERS = (5, 7, 11, 13)
S_UNITS = 121.0                   # MVA, 22 units
ALPHA = {5: 1.4, 7: 1.4, 11: 2.0, 13: 2.0}
WIND, PV = src.EMISSION["wind converter"], src.EMISSION["PV inverter"]
I_UNIT = 5.5e3 / (S3 * KV)        # A at 33 kV
FILTER5 = (5.0, 4.7, 40.0)
# damped: the resistor lies across the reactor, so 50 Hz current passes it by
DAMPED = (2.0, 7.0, 1.5, "across")
DAMPED11 = (2.0, 10.5, 2.0, "across")          # aimed at the 11th only


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.5g}" for v in row) + "\n")


# ------------------------------------------------------------- the network
def cable_mvar() -> dict:
    """Charging of the 33 kV cables, Mvar: each half and all."""
    c = {f"WS{f}": sum(s24.MV_CABLES[l24.BASE[k + 1]]["c"] * km for k, km in enumerate(s))
         for f, s in l24.WS.items()}
    sec = l24.pv_sections()
    for name, part in (("PVF1", sec[:4]), ("PVF2", sec[4:7]), ("PVF3", sec[7:])):
        c[name] = sum(s24.MV_CABLES[{4: 630, 3: 400}.get(n, 240)]["c"] * km for n, km, _ in part)
    q = {k: KV ** 2 * W * v * 1e-6 for k, v in c.items()}
    return {"A": q["WS1"] + q["WS2"] + q["PVF3"], "B": q["WS3"] + q["PVF1"] + q["PVF2"], **q}


def grid_pu(s_sc: float) -> tuple:
    x = 100 / s_sc / math.sqrt(1 + 1 / GRID[s_sc] ** 2)
    return x / GRID[s_sc], x


# [start: zbus]
def z_up(h: float, s_sc: float, tx: int = 1, skin: float = 0.5) -> complex:
    """Ohm at 33 kV: grid, line and tx main transformers, at order h.
    Resistance grows with h ** skin (0.5: the root, a teaching rule)."""
    r, x = grid_pu(s_sc)
    r += LINE[0] / ZB132 + R_MAIN / tx
    x += LINE[1] / ZB132 + X_MAIN / tx
    return complex(r * h ** skin, h * x) * ZB33


def z_bus(h: float, n: int, s_sc: float = 1000, tx: int = 1, qc: float = 0.8,
          filters=(), g_unit: float = 0.0, q_unit: float = Q_UNIT,
          x_conv: float = 0.0, skin: float = 0.5) -> complex:
    """Impedance of one 33 kV bus with n units connected: network, cables,
    each unit's filter capacitor behind its transformer, filters.
    x_conv: reactance of the converter itself (pu, 50 Hz) across that
    capacitor; 0 means a current source, which shows no impedance."""
    y = 1 / z_up(h, s_sc, tx, skin) + 1j * h * qc / KV ** 2
    b = h * q_unit / KV ** 2
    if x_conv:
        b -= 5.5 / KV ** 2 / (h * x_conv)
    y += n / complex(R_UNIT * h ** skin, h * X_UNIT - 1 / b)
    y += n * g_unit / KV ** 2
    for q_f, h_t, qual, *across in filters:
        xc = KV ** 2 / q_f * h_t ** 2 / (h_t ** 2 - 1)
        xl = xc / h_t ** 2
        if across:
            y += 1 / (1 / (1 / (qual * xl * h_t) + 1 / (1j * h * xl)) - 1j * xc / h)
        else:
            y += 1 / complex(xl * h_t / qual, xl * h - xc / h)
    return 1 / y
# [end: zbus]


def h_hand(n: int, s: float, qc: float = 0.8) -> float:
    return math.sqrt(s / (qc + n * Q_UNIT))


def h_peak(n: int, s_sc: float = 1000, **kw) -> float:
    """Order of the lowest peak of the bus impedance."""
    hs = np.arange(2, 30, 0.02)
    z = np.array([abs(z_bus(h, n, s_sc, **kw)) for h in hs])
    k = next(i for i in range(1, len(hs) - 1) if z[i] > z[i - 1] and z[i] >= z[i + 1])
    return float(hs[k])


def amp(h: float, n: int, s_sc: float = 1000, tx: int = 1, **kw) -> float:
    return abs(z_bus(h, n, s_sc, tx, **kw)) / abs(z_up(h, s_sc, tx, kw.get("skin", 0.5)))


def u_bus(h: int, n_w: int, n_pv: int = 0, s_sc: float = 1000, **kw) -> float:
    """Harmonic voltage at the bus, % of nominal, from the units there."""
    i = pq.summation([WIND[h] / 100 * I_UNIT] * n_w + [PV[h] / 100 * I_UNIT] * n_pv, ALPHA[h])
    return 100 * i * abs(z_bus(h, n_w + n_pv, s_sc, **kw)) / (KV * 1e3 / S3)


def network() -> dict:
    q = cable_mvar()
    say("cables Mvar", **q)
    for s in GRID:
        for tx in (1, 2):
            say(f"fault level {s} tx {tx}", s=ZB33 * 100 / abs(z_up(1, s, tx)))
    say("one unit", i=I_UNIT, xt=X_UNIT, xc=KV ** 2 / Q_UNIT)
    return q


def summation() -> None:
    for h in ORDERS:
        cur = [WIND[h] / 100 * I_UNIT] * 12 + [PV[h] / 100 * I_UNIT] * 10
        say(f"sum of 22 at {h}", **{f"a{a}": pq.summation(cur, a) for a in (1, 1.4, 2)})
    one = WIND[5] / 100 * I_UNIT
    say("twelve turbines 5th", one=one, a1=12 * one, a14=12 ** (1 / 1.4) * one, a2=S3 * 2 * one)
    table("ch27-r-sum.csv", "n,a1,a14,a2", [(n, n, n ** (1 / 1.4), math.sqrt(n)) for n in range(1, 23)])


def resonance() -> None:
    hs = np.arange(2, 20.01, 0.05)
    table("ch27-r-scan.csv", "h,n0,n4,n8,n11",
          [(h, *(abs(z_bus(h, n)) for n in (0, 4, 8, 11))) for h in hs])
    say("hand 11th and 13th", n11=(325.7 / 121 - 0.8) / Q_UNIT, n13=(325.7 / 169 - 0.8) / Q_UNIT)
    rows = []
    for n in range(0, 12):
        a = {h: amp(h, n) for h in ORDERS}
        u = {h: u_bus(h, min(n, 8), max(0, n - 8)) for h in ORDERS}
        rows.append((n, h_hand(n, 325.7), h_peak(n) if n not in (1, 2) else 0,
                     a[5], a[7], a[11], a[13], u[5], u[7], u[11], u[13]))
        say(f"half A n {n}", hand=rows[-1][1], peak=rows[-1][2], a5=a[5], a7=a[7], a11=a[11],
            a13=a[13], u5=u[5], u7=u[7], u11=u[11], u13=u[13])
    table("ch27-r-units.csv", "n,hand,peak,a5,a7,a11,a13,u5,u7,u11,u13", rows)
    say("unit alone", h=math.sqrt(KV ** 2 / Q_UNIT / X_UNIT))
    for s in GRID:
        for tx, qc, top in ((1, 0.8, 11), (2, 1.6, 22)):
            worst = {h: max((amp(h, n, s, tx, qc=qc), n) for n in range(top + 1)) for h in ORDERS}
            say(f"worst {s} tx {tx}", full=h_peak(top, s, tx=tx, qc=qc),
                **{f"h{h}": f"{a:.1f} at {n}" for h, (a, n) in worst.items()})
    say("with battery 13", h=h_peak(13), a7=amp(7, 13), a11=amp(11, 13))
    for q in (0.2, 0.275):
        say(f"capacitor {q}", **{f"n{n}": h_peak(n, q_unit=q) for n in (4, 7, 8, 11)})
    # evening: only the wind strings run
    say("evening", half_a=h_peak(8), a11=amp(11, 8), half_b=h_peak(4), b13=amp(13, 4))
    # old result: one transformer, both halves, 1,500 MVA, 1.77 Mvar, 0.15 a unit
    say("first draft", h0=math.sqrt(365 / 1.77), h3=math.sqrt(365 / 2.22), h8=math.sqrt(365 / 2.97),
        h26=math.sqrt(365 / 5.67))


def assumptions() -> None:
    """What the scan rests on: the converter's own impedance, the rule for
    the resistance, the capacitor of a unit, the damping conductance."""
    for x in (0.0, 1.0, 0.6, 0.3, 0.15, 0.067):
        w = {h: max((amp(h, n, x_conv=x), n) for n in range(12)) for h in (11, 13)}
        d = max(amp(h, n, s, x_conv=x, filters=(DAMPED,)) for h in ORDERS for n in range(12) for s in GRID)
        say(f"converter {x}", full=h_peak(11, x_conv=x), a11=w[11][0], n11=w[11][1], a13=w[13][0], n13=w[13][1],
            damped=d, a5=amp(5, 11, x_conv=x))
    for name, e in (("constant", 0.0), ("root", 0.5), ("linear", 1.0)):
        a, n = max((amp(11, n, skin=e), n) for n in range(12))
        say(f"resistance {name}", a11=a, n=n, tuned=amp(11, 11, skin=e, filters=(FILTER5,)))
    for q in (0.2, 0.275):
        a, n = max((amp(11, n, q_unit=q, filters=(FILTER5,)), n) for n in range(12))
        say(f"5th filter, unit capacitor {q}", worst=a, n=n, all=amp(11, 11, q_unit=q, filters=(FILTER5,)))
    for g in (0.05, 0.1, 0.25, 0.5, 1.0):
        say(f"active damping {g}", pu=g / 5.5, worst=max(amp(h, n, s, g_unit=g) for h in ORDERS for n in range(12) for s in GRID))
    say("orders 17 and 19", a17=max((amp(17, n), n) for n in range(12)), a19=max((amp(19, n), n) for n in range(12)))
    qb = cable_mvar()["B"]
    say("half B, four units", h=h_peak(4, qc=qb), a13=amp(13, 4, qc=qb))
    say("closed coupler, 7th", a900=amp(7, 22, 900, 2, qc=1.6), a1000=amp(7, 22, 1000, 2, qc=1.6))


def at_connection(h: int, s: float, halves) -> list:
    """Harmonic voltage at the connection point (%) from each half of the bus:
    (turbines, inverters, Mvar of cable)."""
    r, x = grid_pu(s)
    z = abs(complex(r * math.sqrt(h), h * x)) * ZB132
    out = []
    for nw, npv, qc in halves:
        i = pq.summation([WIND[h] / 100 * I_UNIT] * nw + [PV[h] / 100 * I_UNIT] * npv, ALPHA[h])
        out.append(100 * i * amp(h, nw + npv, s, qc=qc) / 4 * z / (132e3 / S3))
    return out


def letter() -> None:
    """The windy evening of the letter: 8 turbines on half A, 4 on half B."""
    for s in GRID:
        for h in ORDERS:
            a, b = at_connection(h, s, ((8, 0, 0.8), (4, 0, 0.8)))
            say(f"evening {s} order {h}", a=a, b=b, both=pq.summation((a, b), ALPHA[h]))
    for n in (7, 8):
        a, _ = at_connection(11, 1000, ((n, 0, 0.8), (4, 0, 0.8)))
        say(f"evening, {n} turbines", a=a)
    say("evening share", line=0.81 * 0.227, bins=0.81 * 48.95 / 78.07, full=0.81,
        bg_line=math.sqrt(1.84 ** 2 - 0.18 ** 2), bg_bins=math.sqrt(1.84 ** 2 - 0.51 ** 2),
        bg_full=math.sqrt(1.84 ** 2 - 0.81 ** 2))
    k5 = 5 * 1.84 / 100
    say("fuse", i5=100 * k5, rms=100 * (math.sqrt(1 + k5 ** 2) - 1))
    for k in (1, 3, 10):
        k5, k11 = 5 * k * .0184, 11 * k * .0095
        say(f"fuse, factory bus x {k}", i5=100 * k5, i11=100 * k11, only11=100 * (math.sqrt(1 + k11 ** 2) - 1),
            only5=100 * (math.sqrt(1 + k5 ** 2) - 1))


def filters() -> None:
    c, l, xc, xl = pq.tuned_filter(5, 4.7, KV)
    say("filter", c=c, l=l, xc=xc, xl=xl, net=KV ** 2 / 5, rise=4.7 ** 2 / (4.7 ** 2 - 1))
    for d in (-0.05, 0.05):
        say(f"C {d}", h=4.7 / math.sqrt(1 + d))
    for name, f in (("none", ()), ("bank 5", "bank"), ("tuned", (FILTER5,)), ("damped", (DAMPED,))):
        kw = {"qc": 5.8} if f == "bank" else {"filters": f}
        say(f"half A all units, {name}", **{f"z{h}": abs(z_bus(h, 11, **kw)) for h in ORDERS},
            **{f"a{h}": amp(h, 11, **kw) for h in ORDERS})
    hs = np.arange(2, 20.01, 0.05)
    table("ch27-r-filter.csv", "h,none,bank,tuned,damped",
          [(h, abs(z_bus(h, 11)), abs(z_bus(h, 11, qc=5.8)), abs(z_bus(h, 11, filters=(FILTER5,))),
            abs(z_bus(h, 11, filters=(DAMPED,)))) for h in hs])
    # where the 5th goes, all units of half A
    for name, f in (("no filter", ()), ("with filter", (FILTER5,))):
        z = z_bus(5, 11, filters=f)
        r = 1 / z_bus(5, 11, filters=f) - 1 / z_bus(5, 11)
        say(f"5th split {name}", grid=100 * abs(z / z_up(5, 1000)), filt=100 * abs(z * r))
    x132 = 0.12 * KV ** 2 / 63
    say("filter from 132", xt=x132, h=math.sqrt(xc / (xl + x132)), hz=50 * math.sqrt(xc / (xl + x132)))
    hs2 = 216.7 / 50
    say("signal 216.7", z=abs(complex(xl * 4.7 / 40, (xl + x132) * hs2 - xc / hs2)))


OPTIONS = (("none", {}), ("bank", {"extra": 5.0}), ("tuned", {"filters": (FILTER5,)}),
           ("damped at 11", {"filters": (DAMPED11,)}), ("damped", {"filters": (DAMPED,)}), ("active", {"g_unit": 0.25}))


def remedies() -> None:
    """Worst over 0-11 units, three grid levels and both halves."""
    for name, opt in OPTIONS:
        kw = dict(opt)
        extra = kw.pop("extra", 0.0)
        best, per = (0, 0, 0, 0), {}
        for h in ORDERS:
            per[h] = max(((amp(h, n, s, qc=0.8 + extra, **kw)), n, s) for n in range(12) for s in GRID)
            best = max(best, (per[h][0], h, per[h][1], per[h][2]))
        u = max((u_bus(h, min(n, 8), max(0, n - 8), s, qc=0.8 + extra, **kw), h, n, s)
                for h in ORDERS for n in range(12) for s in GRID)
        say(f"remedy {name}", worst=best[0], h=best[1], n=best[2], s=best[3],
            u=u[0], uh=u[1], un=u[2], us=u[3], **{f"a{h}": f"{per[h][0]:.1f}@{per[h][1]}" for h in ORDERS})


def damped_loss() -> None:
    q, h_t, qual, _ = DAMPED
    c, l, xc, xl = pq.tuned_filter(q, h_t, KV)
    i = q * 1e3 / (S3 * KV)
    r = qual * xl * h_t
    say("damped filter", xc=xc, xl=xl, r=r, i=i, kw=3 * (i * xl) ** 2 / r / 1e3 / (1 + (xl / r) ** 2))
    xl11 = KV ** 2 / 2 * 10.5 ** 2 / (10.5 ** 2 - 1) / 10.5 ** 2
    say("series resistor of the first draft", r=xl11 * 10.5 / 2, kw=3 * i * i * xl11 * 10.5 / 2 / 1e3)


def background() -> None:
    for h in ORDERS:
        say(f"background {h}", none=amp(h, 11), night=amp(h, 0), bank=amp(h, 11, qc=5.8),
            tuned=amp(h, 11, filters=(FILTER5,)))
    say("7th with bank", worst=max(amp(7, n, qc=5.8) for n in range(12)),
        n=max(range(12), key=lambda n: amp(7, n, qc=5.8)))
    for v, z in ((0.5, .15), (1.0, .15), (1.0, .4), (2.0, .4)):
        say(f"response {v} {z}", driven=v / z, meas=math.hypot(1.2, v / z))
    # emission of the whole plant at the connection point, 5th, coupler open
    one = {}
    for half, nw, npv in (("A", 8, 3), ("B", 4, 7)):
        i = pq.summation([WIND[5] / 100 * I_UNIT] * nw + [PV[5] / 100 * I_UNIT] * npv, 1.4)
        one[half] = i * abs(z_bus(5, 11)) / abs(z_up(5, 1000))
        say(f"5th of half {half}", i=i, to_grid=one[half])
    i = pq.summation(one.values(), 1.4)
    for s in GRID:
        z5 = abs(complex(grid_pu(s)[0], 5 * grid_pu(s)[1])) * ZB132
        say(f"5th at the connection point {s}", i33=i, i132=i / 4, z=z5, u=100 * i / 4 * z5 / (132e3 / S3))
    say("5th, all in phase, 1000", u=100 * (28.8675 * amp(5, 11)) / 4 * abs(complex(grid_pu(1000)[0], 5 * grid_pu(1000)[1])) * ZB132 / (132e3 / S3))
    say("allocation", share=3.0 * (100 / 600) ** (1 / 1.4))


# --------------------------------------------------------- voltage and power
def solve_v(p: float, q: float, s_sc: float) -> float:
    """Voltage (pu) where the plant feeds p + jq (MW, Mvar) into a source of
    1 pu behind the grid impedance."""
    r, x = grid_pu(s_sc)
    v = 1 + 0j
    for _ in range(200):
        v = 1 + complex(r, x) * (complex(p, q) / 100 / v).conjugate()
    return abs(v)


def voltage() -> None:
    for s, xr in GRID.items():
        for name, a, b in (("30 to 0", 30, 0), ("100 to 70", 100, 70)):
            say(f"cloud {s} {name}", lin=-100 * pq.voltage_change(30, 0, s, xr),
                simple=-100 * 30 / xr / s, exact=100 * (solve_v(b, 0, s) - solve_v(a, 0, s)))
        for p, q in ((100, 0), (100, 33), (0, 33), (0, 10)):
            say(f"dU {s} {p} {q}", lin=100 * pq.voltage_change(p, q, s, xr), exact=100 * (solve_v(p, q, s) - 1))
        say(f"trip {s}", before=solve_v(100, 33, s), step=100 * (1 - solve_v(100, 33, s)),
            noq=100 * (1 - solve_v(100, 0, s)))
    for s, xr in ((325.7, 13.0),):
        say("dU 33 kV half", cloud=100 * pq.voltage_change(-15, 0, s, xr), q=100 * pq.voltage_change(0, 5, s, xr))
        say("filter in", bus=100 * 5 / s)
    say("cancel", q900=30 / 6, q1000=3.0, q1500=30 / 8)
    # flicker
    for s in (1500, 1000, 900, 300):
        one = 5.0 * 5.5 / s
        say(f"flicker {s}", one=one, twelve=one * math.sqrt(12))
    pst = [0.25, 0.30, 0.28, 0.35, 0.90, 0.32, 0.27, 0.26, 0.31, 0.29, 0.30, 0.28]
    say("plt", plt=(sum(p ** 3 for p in pst) / 12) ** (1 / 3), mean=float(np.mean(pst)),
        one=(0.9 ** 3 / 12) ** (1 / 3))
    dp = 5 * 0.02 * math.sqrt(12)
    say("3p", dp=dp, du=100 * pq.voltage_change(dp, 0, 900, 6), hz_low=3 * 5 / 60, hz_high=3 * 11.5 / 60)


def dips() -> None:
    a = ey.A
    for name, v in (("one phase", np.array([0.3, a * a, a])), ("two phases", np.array([1, -.5 + 0j, -.5 + 0j]))):
        for place, vv in (("132", v), ("33", ey.through_delta(v)), ("lv", ey.through_delta(ey.through_delta(v)))):
            m = np.abs(vv)
            say(f"dip {name} {place}", a=m[0], b=m[1], c=m[2], pos=ey.positive_seq(vv))
    for s in (900, 1000):
        zs = 132.0 ** 2 / s
        for u in (0.5, 0.7, 0.85):
            d = u / (1 - u) * zs / 0.4
            say(f"vulnerable {s} {u}", zs=zs, km=d, year=2 * 4 * d / 100)
    d = np.linspace(0, 200, 81)
    table("ch27-r-dipdist.csv", "d,u", zip(d, .4 * d / (17.424 + .4 * d)))
    for s in (1500, 900, 300):
        x = 121 / s
        for u0 in (0.5, 0.8):
            u = (u0 + 2 * x) / (1 + 2 * x)
            iq = 2 * (1 - u)
            if iq > 1:
                iq, u = 1.0, u0 + x
            say(f"support {s} {u0}", x=x, u=u, iq=iq)


def chain(v: float, p: float, q: float) -> tuple:
    """From p + jq (MW, Mvar) at the connection point, held at v pu, back to
    the 22 units: line, two main transformers, cables, unit transformers
    (nominal taps). Gives P, Q, terminal voltage and current / limit."""
    s, u = complex(p, q) / 100, complex(v)
    up = complex(LINE[0] / ZB132 + R_MAIN / 2, LINE[1] / ZB132 + X_MAIN / 2)
    i = (s / u).conjugate()
    u += up * i
    i += 1j * sum(cable_mvar()[k] for k in "AB") / 100 * u
    u += complex(R_UNIT, X_UNIT) / 22 / ZB33 * i
    s = u * i.conjugate()
    return s.real * 100, s.imag * 100, abs(u), abs(i) * 100 / S_UNITS


def most_q(v: float, limit: str) -> float:
    """Largest Mvar at the connection point with 100 MW there: the current of
    the units, or the maker's 33 % of the apparent power (chapter 20)."""
    lo, hi = -20.0, 90.0
    for _ in range(60):
        q = (lo + hi) / 2
        u = chain(v, 100, q)
        ok = u[3] <= 1 if limit == "current" else u[1] <= 0.33 * S_UNITS
        lo, hi = (q, hi) if ok else (lo, q)
    return lo


def reactive() -> None:
    table("ch27-r-qv.csv", "v,q", [(v, math.sqrt((121 * v) ** 2 - 100 ** 2)) for v in np.arange(.85, 1.101, .01)])
    for v in (.9, .95, 1.0, 1.05, 1.1):
        say(f"units Q at {v}", q=math.sqrt((121 * v) ** 2 - 100 ** 2))
    # the voltage of the units is not the voltage of the connection point
    for v in (1.0, 0.95, 0.9, 0.87):
        u = chain(v, 100, 32.9)
        say(f"chain {v}", q_units=u[1], current=u[3], v_units=u[2],
            poc_mva=math.hypot(100, 32.9) / v, most_current=most_q(v, "current"), most_maker=most_q(v, "maker"))
    i1 = 100e3 / (S3 * 132)
    for pf in (1.0, .98, .95, .90):
        i, qq = i1 / pf, 100 * math.tan(math.acos(pf))
        loss = 3 * i * i * LINE[0] / 1e3
        extra = loss - 3 * i1 * i1 * LINE[0] / 1e3
        say(f"pf {pf}", i=i, q=qq, loss=loss, extra=extra, paid=.6 * qq, cost=extra * .07, net=.6 * qq - extra * .07)
    for qq in (-33, 0, 33):
        say(f"plant end against connection {qq}", du=100 * (LINE[0] / ZB132 + qq / 100 * LINE[1] / ZB132))
    for p, qq in ((80, 20), (80, -20), (-15, 5), (-15, -5)):
        say(f"sign {p} {qq}", pf=abs(p) / math.hypot(p, qq))
    k = .33 / .05
    for s in (1500, 900, 300):
        say(f"Q(U) {s}", factor=1 / (1 + k / (s / 100)))
    for d in (.1, .3, .5, 1.0):
        say(f"angle error {d}", q=100 * math.sin(math.radians(d)))


# --------------------------------------------------------------- measuring
def measuring() -> None:
    i_r = 5.5e6 / (S3 * 600)
    hf = {h: v / 100 * i_r for h, v in PV.items()}
    for load in (.05, .1, .3, .6, 1.0):
        say(f"distortion at {load}", i1=load * i_r, thd=100 * pq.thd(hf, load * i_r), tdd=100 * pq.tdd(hf, i_r))
    v = {5: 1.83, 7: .9, 11: .5, 13: .4}
    t = math.sqrt(sum(x * x for x in v.values()))
    say("thd u", thd=t, share5=100 * v[5] ** 2 / t ** 2)
    fs, rows = 10240.0, None
    for f_win in (49.8, 50.0):
        n = int(round(fs * 10 / f_win))
        tt = np.arange(n) / fs
        x = math.sqrt(2) * (np.sin(2 * math.pi * 49.8 * tt) + .012 * np.sin(2 * math.pi * 249 * tt)
                            + .003 * np.sin(2 * math.pi * 182 * tt))
        f, a = pq.spectrum(x, fs)
        a = 100 * a / a.max()
        at = lambda q: float(a[np.argmin(np.abs(f - q))])
        stray = a[(f > 300) & (f < 1000)].max()
        group = math.sqrt(sum(float(a[k]) ** 2 for k in range(len(f)) if 159 < f[k] < 191))
        say(f"window locked to {f_win}", h5=at(249), h182=at(182), stray=stray, at100=at(100), group=group)
        rows = (f, a) if rows is None else rows + (f, a)
    table("ch27-r-window.csv", "f,locked,fixed",
          [(b, p, q) for b, p, q in zip(rows[2], rows[1], rows[3]) if 90 <= b <= 400])
    w = src.week()
    v5 = w["v5_pct"]
    srt = np.sort(v5)[::-1]
    table("ch27-r-sorted.csv", "share,v5", [(100 * k / 1008, srt[k]) for k in range(0, 1008, 6)])
    say("week", mean=v5.mean(), p95=pq.percentile(v5, 95), top=v5.max(), above=int((v5 > pq.percentile(v5, 95)).sum()),
        two_h=pq.aggregate(v5, 12).max(), pmean=w["p_mw"].mean(), pmax=w["p_mw"].max())
    rng, bad = np.random.default_rng(280), v5.copy()
    flag = np.zeros(len(bad), bool)
    for k in rng.choice(len(bad), 40, replace=False):
        flag[k] = True
        bad[k] = 4.5 + rng.random()
    say("flagged", n=int(flag.sum()), with_=pq.percentile(bad, 95), without=pq.percentile(bad[~flag], 95))
    from plantp import ac
    ph = [m * complex(math.cos(math.radians(d)), math.sin(math.radians(d))) for m, d in zip((1, .98, 1.01), (0, -120, 120))]
    say("unbalance", u=100 * ac.unbalance_factor(*ph))
    for km in (7.06, 70.0):
        say(f"untransposed {km}", v2=.03 * km * 437, pct=100 * .03 * km * 437 / (132e3 / S3))
    for h in ORDERS + (17,):
        say(f"cvt {h}", gain=1 / abs(1 - (h / 10) ** 2))
    say("clock 20 ppm", day=20e-6 * 86400, week=20e-6 * 604800)
    comp = (5.0, 3.0, 1.0)
    u = math.sqrt(sum(c * c for c in comp))
    say("uncertainty", u=u, lo=1.83 * (1 - u / 100), hi=1.83 * (1 + u / 100), guard=2.0 / (1 + u / 100))
    say("dc", rated=i_r, half=.005 * i_r, mag=math.sqrt(2) * .003 * i_r, ratio=.005 / (.003 * math.sqrt(2)))
    # energising the 5 Mvar filter on one half at 1,000 MVA, no unit on
    h = math.sqrt(325.7 / 5.8)
    i = 5e3 / (S3 * KV)
    say("energise", h=h, hz=50 * h, i=i, peak=math.sqrt(2) * i * h, normal=math.sqrt(2) * i)
    # the 5 Mvar filter: its own coil is in the path (cables left out)
    _, _, xc, xl = pq.tuned_filter(5, 4.7, KV)
    xs = KV ** 2 / 325.7
    say("energise the filter", xs=xs, h=math.sqrt(xc / (xl + xs)), hz=50 * math.sqrt(xc / (xl + xs)),
        peak=KV * 1e3 * math.sqrt(2 / 3) / math.sqrt(xc * (xl + xs)))
    for f in (250, 1000, 2500, 5000, 9000):
        z = z_up(f / 50, 1000)
        zc = -1j * KV ** 2 / .8 / (f / 50)
        say(f"to grid {f} Hz", share=abs(zc / (zc + z)))
    say("supra resonance", hz=50 * math.sqrt(325.7 / .8))
    table("ch27-r-supra.csv", "f,share", [(f, abs((-1j * KV ** 2 / .8 / (f / 50)) / ((-1j * KV ** 2 / .8 / (f / 50))
          + z_up(f / 50, 1000)))) for f in np.logspace(2, 4.3, 160)])


def lab() -> None:
    w = src.week()
    say("correlation", r=float(np.corrcoef(w["p_mw"], w["v5_pct"])[0, 1]))
    for name, hours in (("all", None), ("10-14", (10, 14)), ("0-5", (0, 5))):
        a, b, pa, pb = ld.compare(w, hours)
        say(f"compare {name}", high=a, low=b, p_high=pa, p_low=pb, diff=a - b)
    lo, hi = np.quantile(w["p_mw"], [1 / 3, 2 / 3])
    for name, sel in (("ch27-r-weekhigh.csv", w["p_mw"] >= hi), ("ch27-r-weeklow.csv", w["p_mw"] <= lo)):
        table(name, "hour,v5", zip(w["hour"][sel], w["v5_pct"][sel]))
    m = (w["hour"] >= 10) & (w["hour"] < 14)
    p, v = w["p_mw"][m], w["v5_pct"][m]
    bg, b = en.plant_coefficient(p, v)
    rng = np.random.default_rng(277)
    boot = [en.plant_coefficient(p[k], v[k])[1] for k in (rng.integers(0, len(p), len(p)) for _ in range(500))]
    q = np.percentile(boot, [5, 95])
    say("fit", bg=bg, at100=100 * b, lo=100 * q[0], hi=100 * q[1], n=len(p))
    day = np.arange(len(w["p_mw"]))[m] // 144
    days = [np.flatnonzero(day == k) for k in range(7)]
    boot = []
    for _ in range(2000):
        k = np.concatenate([days[j] for j in rng.integers(0, 7, 7)])
        boot.append(en.plant_coefficient(p[k], v[k])[1])
    q = np.percentile(boot, [5, 95])
    say("fit, whole days drawn", lo=100 * q[0], hi=100 * q[1])
    table("ch27-r-fit.csv", "x,y", [(a * a / 1000, c * c) for a, c in zip(p, v)])
    allw = en.plant_coefficient(w["p_mw"], w["v5_pct"])
    say("fit without fixing the hour", bg=allw[0], at100=100 * allw[1])
    ev = (w["hour"] >= 19) & (w["hour"] < 21)
    say("evening", p=w["p_mw"][ev].mean(), v5=w["v5_pct"][ev].mean(), bg=w["bg5_pct"][ev].mean(),
        plant=w["plant5_pct"][ev].mean(), v=math.hypot(1.9, .3))
    from companion.ch27 import examples_s  # noqa: F401  (before and after: same draw)
    rng = np.random.default_rng(281)
    bef, aft = 1.9 + .25 * rng.standard_normal(1008), 1.5 + .25 * rng.standard_normal(1008)
    d = [pq.percentile(rng.choice(bef, 1008), 95) - pq.percentile(rng.choice(aft, 1008), 95) for _ in range(400)]
    x = np.arange(.8, 2.8, .05)
    table("ch27-r-verify.csv", "v,before,after", [(c, 100 * np.mean(bef <= c), 100 * np.mean(aft <= c)) for c in x])
    say("verify", before=pq.percentile(bef, 95), after=pq.percentile(aft, 95), lo=np.percentile(d, 5), hi=np.percentile(d, 95))
    # neighbouring ten-minute values repeat each other: how much does a week know?
    v5 = w["v5_pct"]
    r1 = float(np.corrcoef(v5[1:], v5[:-1])[0, 1])
    say("neighbours in time", r=r1)
    for thr in (1.7, 1.8, 1.9):
        cnt = one = three = 0
        for o in v5 > thr:
            cnt = cnt + 1 if o else 0
            one += cnt == 1
            three += cnt == 3
        say(f"alarm {thr}", values=int((v5 > thr).sum()), one=one, three=three)
    rng = np.random.default_rng(278)
    load = rng.random(2000)
    h5 = .012 * 5292 * (.6 + .4 * load) * (1 + .15 * rng.standard_normal(2000))
    for a in (0, .5, .9):
        s = (load >= a) & (load < a + .1)
        say(f"bin {a}", i=float(np.percentile(h5[s], 95)), pct=float(np.percentile(h5[s], 95)) / 52.92)


# --------------------------------------------------------------- services
def eye_response(f: float) -> float:
    """Relative sensitivity of the lamp-eye-brain chain of the flickermeter
    (weighting filter for a 230 V, 60 W reference lamp), 1.0 at its peak."""
    w = 2 * math.pi * np.array([4.05981, 9.15494, 2.27979, 1.22535, 21.9])
    lam, w1, w2, w3, w4 = w
    s = 2j * math.pi * f
    first = 1.74802 * w1 * s / (s * s + 2 * lam * s + w1 * w1)
    return abs(first * (1 + s / w2) / ((1 + s / w3) * (1 + s / w4)))


def eye() -> None:
    f = np.geomspace(0.2, 30, 120)
    table("ch27-r-eye.csv", "f,s", [(a, eye_response(a)) for a in f])
    say("sensitivity", at025=eye_response(0.25), at0575=eye_response(0.575),
        at88=eye_response(8.8), at20=eye_response(20))


def counting() -> None:
    """The broken-cloud day of chapter 12 on 50 MW of PV, minute data."""
    from companion.ch12 import sources as s12
    pv = np.clip(50.0 * s12.minute_days()["broken"]["true"] / 1000.0 * 0.9, 0, 50.0)
    for lim in (10, 5, 2):
        f = pq.ramp_exceedance(pv, lim)
        one = np.abs(np.diff(pv))
        say(f"ramp {lim}", minutes=float((one > lim).sum()), share=100 * f,
            up=float((np.diff(pv) > lim).sum()), ten=float((np.abs(pv[10:] - pv[:-10]) > 10 * lim).sum()))


def weekly_voltage() -> None:
    """A synthetic week of grid voltage, with and without Q(U). The plant
    gives 33 Mvar for 5 % and never more than 33."""
    grid = np.clip(1.0 + np.cumsum(np.random.default_rng(283).normal(0, 0.002, 1008)), 0.90, 1.10)
    for s in (1500, 900):
        for name, k in (("free", 0.0), ("Q(U)", 660.0)):
            de = grid - 1
            v = de / (1 + k / s)
            q = np.clip(-k * v, -33, 33)
            v = np.where(np.abs(k * v) > 33, de + q / s, v)
            lo, hi = np.percentile(100 + 100 * v, [5, 95])
            say(f"week {s} {name}", lo=lo, hi=hi, spread=hi - lo, limited=100 * float(np.mean(np.abs(q) >= 33)))


def loop_gain() -> None:
    """An integrating voltage loop with a delay: after a line trip the grid
    falls from 900 to 300 MVA and the loop gain grows threefold."""
    delay, dt = 0.3, 0.001
    for s, tau in ((900, 1.5), (300, 0.5), (200, 1.5 * 200 / 900)):
        y, hist = 0.0, [0.0] * int(delay / dt)
        out = []
        for _ in range(int(12 / dt)):
            hist.append(y)
            y += dt / tau * (1 - hist[-1 - int(delay / dt)])
            out.append(y)
        say(f"loop {s}", scr=s / 100, tau=tau, gain_delay=delay / tau, overshoot=100 * (max(out) - 1))
    say("power factor with distortion", pf=0.98 / math.sqrt(1 + 0.1 ** 2))
    f = lambda t: 0.85 * (t - 0.15) / 1.35
    say("envelope of chapter 26", at02=f(0.2), at03=f(0.3), at05=f(0.5), at1=f(1.0), t70=0.15 + 1.35 * .7 / .85, t80=0.15 + 1.35 * .8 / .85)


def services() -> None:
    s = src.voltage_step()
    m = pq.step_metrics(s["t"], s["q"], 0, 20)
    say("step", **m)
    table("ch27-r-step.csv", "t,q", zip(s["t"], s["q"]))
    f = src.frequency_event()
    d = pq.droop_fit(f["f"] - 50, (f["p"] - 80) / 100, .2)
    k = int(np.argmax(f["f"]))
    over = f["f"] > 50.0
    slope = np.polyfit(f["f"][over], f["p"][over], 1)[0]
    say("droop with the dead band in the fit", droop=100 * 100 / (-slope * 50), slope=slope)
    say("droop line", slope=100 / (d / 100 * 50))
    say("droop", fit=d, fmax=f["f"][k], want=100 * (f["f"][k] - 50.2) / 2, got=80 - f["p"][k],
        want5=100 * .3 / 2)
    table("ch27-r-droop.csv", "f,p", [(a, b) for a, b in zip(f["f"], f["p"]) if a > 50.0])
    say("cloud", pct=30 / 84 * 60, over10=30 / (30 / 84 * 60), wait10=3.0, wait5=6.0)
    exp = 7 * 86400 // 4
    say("telemetry", expected=exp, lost=.009 * exp, hour=3600 / 4, share=(3600 / 4) / (.009 * exp),
        got=100 * (1 - .009))
    lost, exc = 6 + 14 + 24 + 9, 30
    say("availability", strict=100 * (1 - lost / (8760 - exc)), upgrade_excused=100 * (1 - (lost - 24) / (8760 - exc - 24)),
        no_battery=100 * (1 - (lost - 9) / (8760 - exc)), allowed=.005 * (8760 - exc))
    t = .25 * math.log(75 / 8)
    say("recovery", t90=.25 * math.log(75 / (85 - .9 * 80 - 5)), alt=t)
    zeta, wn = .06, 2 * math.pi * .8
    lam = 2 * math.pi * zeta / math.sqrt(1 - zeta ** 2)
    say("ringdown", lam=lam, ratio=math.exp(-lam), a1=2.06, a2=2.06 * math.exp(-lam),
        back=lam / math.sqrt(4 * math.pi ** 2 + lam ** 2), t10=math.log(10) / (zeta * wn), t10_16=math.log(10) / (.16 * wn))
    t = np.arange(0, 10, .02)
    table("ch27-r-ring.csv", "t,z6,z16", [(a, 3 * math.exp(-.06 * wn * a) * math.cos(wn * a), 3 * math.exp(-.16 * wn * a) * math.cos(wn * a)) for a in t])
    rt = np.where(t < .15, 5, 5 + 75 * (1 - np.exp(-(t - .15) / .25)))
    table("ch27-r-recovery.csv", "t,p", [(-.2, 80), (0, 80), (0, 5)] + [(a, b) for a, b in zip(t, rt) if a <= 2])
    meters = 101.8 - (.9 + .6 + .4 + .5)
    say("meters", want=meters, gap=98.9 - meters, pct=100 * (98.9 - meters) / 98.9)


def hardware() -> None:
    for k in range(4):
        say(f"units failed {k}", h=4.7 / math.sqrt(1 - k / 12), cap=100 * (1 - k / 12))
    # duty of the filter's capacitor: fundamental and harmonics together
    _, _, xc, xl = pq.tuned_filter(5, 4.7, KV)
    share = {1: 1.0, 5: .35, 7: .10, 11: .05}
    base = i_f = 5e3 / (S3 * KV)
    volts = {h: k * i_f * xc / h / (KV * 1e3 / S3) for h, k in share.items()}
    say("capacitor duty", **{f"u{h}": v for h, v in volts.items()}, peak=sum(volts.values()),
        rms=math.sqrt(sum(k * k for k in share.values())), amps=base * math.sqrt(sum(k * k for k in share.values())))
    for name, tap in (("factory", False), ("on site", True)):
        h = ad.tuned_orders(10000, tap)
        say(f"tuned {name}", mean=h.mean(), p99=float(np.percentile(h, 99)), over=100 * float(np.mean(h > 4.85)))
        c, e = np.histogram(h, bins=np.arange(4.4, 5.05, .02))
        table(f"ch27-r-tune{'b' if tap else 'a'}.csv", "h,share", zip((e[1:] + e[:-1]) / 2, 100 * c / 10000))
    i = 5e3 / (S3 * KV)
    p = {1: 3 * i ** 2 * .08 / 1e3}
    for h, s in ((5, .35), (7, .10), (11, .05)):
        p[h] = 3 * (s * i) ** 2 * .08 * (1 + .05 * h * h) / 1e3
    say("reactor kW", **{f"h{h}": v for h, v in p.items()}, total=sum(p.values()))
    sp = {"six pulse": {5: .70, 7: .50, 11: .12, 13: .08}, "choke": {5: .35, 7: .20, 11: .08, 13: .06},
          "active": {5: .03, 7: .02, 11: .01, 13: .01}}
    for name, c in sp.items():
        for sn, uk in ((250, .04), (400, .06)):
            for kw in (60, 160):
                say(f"board {name} {sn} {kw}", thd=100 * uk * kw / sn * math.sqrt(sum((h * v) ** 2 for h, v in c.items())))


def main() -> None:
    OUT.clear()
    for f in (network, summation, resonance, assumptions, letter, filters, remedies, damped_loss, background, voltage, dips, reactive,
              measuring, lab, eye, counting, weekly_voltage, loop_gain, services, hardware):
        OUT.append(f"# {f.__name__}")
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
