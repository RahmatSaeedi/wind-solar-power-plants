"""Chapter 28 (rewrite of 2026-12): every number of the lessons.

    python -m companion.ch28.lessons            (about five minutes)

Writes expected/lessons.txt and diagrams/data/ch28-r-*.csv. The first-draft
programs stay as they were (chapters 50, 59 and appendices K and X use them).
The network and its data stand in network.py. Corrected here: 22 units of
5.5 MVA instead of 5.6 for the wind; cable sections of chapter 18; bid B's
transformer losses; no-load losses inside the network; losses hour by hour
with the hour's own wind and sun; the connection point held at a stated
voltage in the reactive-power study; one tap for every voltage.
Teaching values A-341 to A-348. Nothing here is a recommended design.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.interpolate import RectBivariateSpline

from companion.ch18 import lessons as l18
from companion.ch24 import lessons as l24
from companion.ch26 import lessons as l26
from companion.ch27 import lessons as l27
from companion.ch28 import network as nw
from companion.ch28.common import DATA, EXPECTED
from companion.ch28.network import Plant, most_q
from plantp import appraisal as ap
from plantp import gridstudy as gs

OUT: list[str] = []
S3 = math.sqrt(3)
QREQ = 100 * math.tan(math.acos(0.95))            # 32.87 Mvar at 100 MW
S_UNITS = 121.0


def say(key: str, **kw) -> None:
    items = ", ".join(f"{k}={v:.6g}" if isinstance(v, (int, float, np.number))
                      else f"{k}={v}" for k, v in kw.items())
    OUT.append(f"{key}: {items}")


def table(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(f"{v:.5g}" for v in row) + "\n")


# ------------------------------------------------------------- A data
def grid() -> None:
    for s, xr in nw.GRID.items():
        z = gs.thevenin(s, xr)
        ohm = abs(z) * nw.ZB132
        say(f"thevenin {s}", z=abs(z), r=z.real, x=z.imag, ohm=ohm, ka=s / S3 / 132, scr=s / 100)
    wrong = 100 / 900 + 2.824 / nw.ZB132 + 0.12        # 12 % taken on 100 MVA
    right = 100 / 900 + 2.824 / nw.ZB132 + 0.12 * 100 / 63
    say("wrong base", x_wrong=wrong, x_right=right, s_wrong=100 / wrong, s_right=100 / right,
        ka_wrong=100 / wrong / S3 / 33, ka_right=100 / right / S3 / 33, q_right=.12 / 126 * 100 ** 2, q_wrong=.12 / 200 * 100 ** 2)


def aggregate() -> None:
    for f in ("WS1", "PVF1"):
        sec = l26.sections(f)
        n = len(sec)
        full = sum(nw.r_cable(mm) * km * (n - k) ** 2 for k, (km, mm) in enumerate(sec))
        rall = sum(nw.r_cable(mm) * km for km, mm in sec)
        x = sum(l26.s24.MV_CABLES[mm]["x"] * km * (n - k) ** 2 for k, (km, mm) in enumerate(sec))
        say(f"equivalent {f}", r_total=rall, r_eq=full / n ** 2, share=full / n ** 2 / rall, x_eq=x / n ** 2,
            one_r1=full / n ** 2 / nw.r_cable(sec[0][1]), km=sum(k for k, _ in sec))
    # one string of four units, 5 MW each, at 33 kV and pf 1
    i = 5e6 / (S3 * 33e3)
    sec = l26.sections("WS1")
    detail = sum(3 * ((4 - k) * i) ** 2 * nw.r_cable(mm) * km for k, (km, mm) in enumerate(sec)) / 1e3
    tot = sum(nw.r_cable(mm) * km for km, mm in sec)
    say("string losses", detail=detail, all_at_end=3 * (4 * i) ** 2 * tot / 1e3, half=3 * (4 * i) ** 2 * tot / 2e3)


# ------------------------------------------------------------- B steady state
def newton() -> None:
    z = gs.thevenin(900, 6)
    b, c = 1 + 2 * z.real, abs(z) ** 2
    v = 1.0
    exact = math.sqrt((b + math.sqrt(b * b - 4 * c)) / 2)
    for k in range(5):
        g, dg = v ** 4 - b * v * v + c, 4 * v ** 3 - 2 * b * v
        say(f"newton {k}", v=v, g=g, dg=dg, step=-g / dg, err=abs(v - exact))
        v -= g / dg
    say("two bus", b=b, c=c, exact=exact, linear=1 + z.real)
    vs = np.linspace(.0, 1.1, 111)
    table("ch28-r-newton.csv", "v,g", zip(vs, vs ** 4 - b * vs ** 2 + c))
    say("low solution", v=math.sqrt((b - math.sqrt(b * b - 4 * c)) / 2))
    say("fixed point", n=fixed(z)[0], v=fixed(z)[1])
    net = Plant(1000)
    r = net.solve({"wind": 5.0, "pv": 4.2}, {"wind": 0, "pv": 0}, newton=True)
    v2, it = gauss_seidel(net, {"wind": 5.0, "pv": 4.2})
    say("whole network", nodes=net.n, newton=r["it"], gauss=it, poc_p=r["poc"].real, poc_q=r["poc"].imag,
        gauss_v=abs(v2[2]), newton_v=r["v"][2], diff=float(np.max(np.abs(np.abs(v2) - r["v"]))))


def fixed(z: complex) -> tuple:
    v = 1 + 0j
    for n in range(1, 100):
        new = 1 + z * (1 / v).conjugate()
        if abs(new - v) < 1e-7:
            return n, abs(new)
        v = new
    return n, abs(v)


# [start: gs]
def gauss_seidel(net: Plant, p: dict, tol: float = 1e-7) -> tuple:
    """Second method: each node in turn takes the voltage that satisfies
    its own balance."""
    s = np.zeros(net.n, complex)
    for node, k, _, _ in net.units:
        s[node] = p[k] / 100
    v = np.ones(net.n, complex)
    for it in range(1, 60000):
        most = 0.0
        for k in range(net.n):
            if k == net.slack:
                continue
            new = (np.conj(s[k] / v[k]) - net.y[k] @ v + net.y[k, k] * v[k]) / net.y[k, k]
            most = max(most, abs(new - v[k]))
            v[k] = new
        if most < tol:
            return v, it
    raise RuntimeError("no convergence")
# [end: gs]


def auto_tap(p: dict, q: dict, e: float, grid=900, target=1.0, **kw) -> tuple:
    """Tap step (both units alike) that brings the 33 kV halves nearest."""
    best = None
    for k in range(-8, 9):
        t = k * 0.0125
        r = Plant(grid, tap=(t, t), **kw).solve(p, q, e)
        d = max(abs(r["v"][2] - target), abs(r["v"][3] - target))
        if best is None or d < best[0]:
            best = (d, t, r)
    return best[1], best[2]


def show(name: str, t: float, r: dict) -> None:
    say(name, tap=100 * t, poc=r["v"][0], a=r["v"][2], b=r["v"][3], u_lo=min(r["vu"]), u_hi=max(r["vu"]),
        p=r["poc"].real, q=r["poc"].imag, loss=r["loss"], t1=r["s1"], t2=r["s2"], cur=max(r["cur"].values()))


def cases() -> None:
    full, no = {"wind": 5.0, "pv": 4.2}, {"wind": 0.0, "pv": 0.0}
    for name, p, e in (("idle, low source", no, 0.95), ("idle, high source", no, 1.05),
                       ("full, low source", full, 0.95), ("full, high source", full, 1.05),
                       ("evening wind, nominal", {"wind": 5.0, "pv": 0.0}, 1.0),
                       ("calm noon, nominal", {"wind": 0.0, "pv": 5.0}, 1.0)):
        r = Plant(900).solve(p, no, e)
        show(f"case {name}, tap 0", 0, r)
        show(f"case {name}, auto", *auto_tap(p, no, e))


@lru_cache(maxsize=None)
def best_q(limit: str, e: float, derate: float = 1.0, sign: int = 1, mw: float = 100.0,
           bank: float = 0.0, wind: float = 5.0) -> tuple:
    """Most reactive power at the connection point held at e, over the taps."""
    out, seen = None, {}

    def run(k):
        if k not in seen:
            net = Plant(tap=(k * .0125, k * .0125))
            if bank:
                for node in (2, 3):
                    net.y[node, node] += 1j * bank / 100      # per half
            try:
                seen[k] = most_q(net, mw, limit, e, wind, sign, derate)
            except RuntimeError:
                seen[k] = None
        return seen[k]

    for k in range(-8, 9, 4):
        run(k)
    good = lambda k: -999 if seen[k] is None else sign * seen[k]["poc"].imag
    for step in (2, 1):
        k0 = max(seen, key=good)
        for k in (k0 - step, k0 + step):
            if -8 <= k <= 8:
                run(k)
    k0 = max(seen, key=good)
    out = seen[k0]
    return k0 * 1.25, out


def need(net: Plant, q: float, e: float, wind: float = 5.0, limit: str = "current") -> dict:
    """The units bring 100 MW and q Mvar to the connection point at e; every
    unit takes the same share of its own capability."""
    lo, hi = 0.0, 1.6
    for _ in range(14):
        m = (lo + hi) / 2
        r = share(net, m, e, wind, limit)
        lo, hi = (m, hi) if r["poc"].imag < q else (lo, m)
    r["lam"] = m
    return r


def share(net, lam, e, wind, limit):
    qk, pv = {"wind": 0.0, "pv": 0.0}, 4.2
    for _ in range(5):
        r = net.solve({"wind": wind, "pv": pv}, qk, e)
        pv += (100 - r["poc"].real) / 10
        for kind, p in (("wind", wind), ("pv", pv)):
            v = np.mean([r["v"][n] for n, k, _, _ in net.units if k == kind])
            qk[kind] = lam * nw.q_cap(limit, p, v)
    r = net.solve({"wind": wind, "pv": pv}, qk, e)
    r["qk"], r["pv"] = dict(qk), pv
    return r


def reactive() -> None:
    """The promise of 32.9 Mvar, with the connection point held at e."""
    for e in (0.90, 0.95, 1.0, 1.05, 1.10):
        for limit in ("current", "maker"):
            for der in (1.0, 0.9):
                tap, r = best_q(limit, e, der)
                say(f"most {limit} {e} derate {der}", tap=tap, q=r["poc"].imag, p=r["poc"].real, lam=r["lam"],
                    u_lo=min(r["vu"]), u_hi=max(r["vu"]), bus=r["v"][2], pv=r["pu"]["pv"])
        tap, r = best_q("maker", e, 1.0, -1)
        say(f"most absorbed maker {e}", tap=tap, q=r["poc"].imag, u_lo=min(r["vu"]), u_hi=max(r["vu"]))
    for t in (0, -5, 5):
        for e in (0.90, 1.0, 1.05):
            r = most_q(Plant(tap=(t / 100, t / 100)), 100, "current", e)
            say(f"tap {t} at {e}", q=r["poc"].imag, lam=r["lam"], u_hi=max(r["vu"]), u_lo=min(r["vu"]))
    # the chain of the 32.9 Mvar, nominal tap
    for e in (1.0, 0.9):
        for t in (0, -0.0625) if e < 1 else (0,):
            r = need(Plant(tap=(t, t)), QREQ, e)
            say(f"deliver 32.9 at {e} tap {100 * t:.2f}", q_units=r["q"], lam=r["lam"], wind=r["qk"]["wind"], pv=r["qk"]["pv"],
                cur=max(r["cur"].values()), u_lo=min(r["vu"]), u_hi=max(r["vu"]), bus=r["v"][2], bus_b=r["v"][3], p=r["p"], t1=r["s1"], t2=r["s2"])
    r = share(Plant(tap=(0, 0)), 1.0, 1.0, 5.0, "maker")
    eats(r)
    eats(need(Plant(), QREQ, 1.0))
    # the power at which the maker's limit meets power factor 0.95
    for e in (0.9, 0.95, 1.0):
        lo, hi = 60.0, 100.0
        for _ in range(11):
            m = (lo + hi) / 2
            w = 5.0 * m / 100
            q = best_q("maker", e, 1.0, 1, m, 0.0, w)[1]["poc"].imag
            lo, hi = (m, hi) if q >= m * math.tan(math.acos(.95)) else (lo, m)
        p = l18.export()
        say(f"power for pf {e}", mw=lo, q=lo * QREQ / 100, hours=int((p > lo).sum()), mwh=float(np.clip(p - lo, 0, None).sum()))


def q_curves() -> None:
    """Most reactive power against the voltage of the connection point."""
    rows = []
    for e in np.arange(.90, 1.1001, .02):
        e = round(float(e), 2)
        row = [e]
        for limit in ("current", "maker"):
            r = most_q(Plant(), 100, limit, e)
            row += [r["poc"].imag, best_q(limit, e)[1]["poc"].imag]
        rows.append(row)
        say(f"q at {e}", cur0=row[1], cur=row[2], maker0=row[3], maker=row[4])
    table("ch28-r-qlimits.csv", "e,cur0,cur,mak0,mak", rows)
    r = need(Plant(tap=(-.0625, -.0625)), QREQ, .9)
    b = Plant(tap=(-.0625, -.0625)).solve({"wind": 5, "pv": r["pv"]}, r["qk"], 1.0)
    say("grid returns to 1.0, tap -6.25", bus=b["v"][2], bus_b=b["v"][3], unit=max(b["vu"]))


# ------------------------------------------------------------- studio
def flat(net: Plant, e: float, q_lim: float, derate: float = 1.0, mw: float = 100.0, wind: float = 5.0):
    """Every unit gives its written limit q_lim (Mvar) or, if less, what its
    current leaves; all together less when a terminal passes 1.10."""
    pv = (mw - 12 * wind) / 10 + .2

    def at(lam, pv):
        q = {}
        for _ in range(14):
            r = net.solve({"wind": wind, "pv": pv}, q, e)
            q = {n: lam * min(q_lim, math.sqrt(max((derate * 5.5 * r["v"][n]) ** 2 - (wind if k == "wind" else pv) ** 2, 0)))
                 for n, k, _, _ in net.units}
            pv += (mw - r["poc"].real) / 10
        return r

    r = at(1.0, pv)
    if min(r["vu"]) < .9:
        return None
    if max(r["vu"]) <= 1.1:
        return r
    lo, hi = 0.0, 1.0
    for _ in range(10):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if max(at(m, pv)["vu"]) <= 1.1 else (lo, m)
    return at(lo, pv)


def best_flat(e, share, derate=1.0, bank=(0.0, 0.0), mw=100.0, wind=5.0):
    out = None
    for k in range(-8, 9):
        net = Plant(tap=(k * .0125, k * .0125))
        for node, b in zip((2, 3), bank):
            net.y[node, node] += 1j * b / 100
        r = flat(net, e, share * 5.5, derate, mw, wind)
        if r and (out is None or r["poc"].imag > out[1]["poc"].imag):
            out = (1.25 * k, r)
    return out


def studio() -> None:
    volts = (.90, .95, 1.0, 1.05)
    for name, share, bank in (("today", .33, (0, 0)), ("written 0.45", .45, (0, 0)), ("written 0.50", .50, (0, 0)),
                              ("written 0.55", .55, (0, 0)), ("bank 2x4", .33, (4, 4)), ("bank 2x5", .33, (5, 5)),
                              ("bank 2x5, one out", .33, (5, 0))):
        for der in (1.0, .9):
            got = [best_flat(e, share, der, bank) for e in volts]
            say(f"studio {name} derate {der}", **{f"q{e}": g[1]["poc"].imag for e, g in zip(volts, got)},
                **{f"tap{e}": g[0] for e, g in zip(volts, got)}, least=min(g[1]["poc"].imag for g in got),
                s1=max(max(g[1]["s1"], g[1]["s2"]) for g in got))
    lo, hi = 60.0, 100.0
    for _ in range(9):
        m = (lo + hi) / 2
        q = min(best_flat(e, .33, .9, (5, 0), m, 5 * m / 100)[1]["poc"].imag for e in volts)
        lo, hi = (m, hi) if q >= m * QREQ / 100 else (lo, m)
    say("one bank out, power for pf 0.95", mw=lo, q=lo * QREQ / 100)
    for q in (2.0, 5.0):
        d = (q, 7.0, 1.5, "across")
        for name, kw in (("damped", dict(filters=(d,))), ("plain", dict(qc=.8 + q))):
            a = {h: max((l27.amp(h, n, g, **kw), n, g) for n in range(12) for g in l27.GRID) for h in (5, 7, 11, 13)}
            say(f"bank {q} {name}", **{f"a{h}": f"{v[0]:.1f}@{v[1]}/{v[2]}" for h, v in a.items()})
    say("bank step", poc=100 * 5 / 900, bus=100 * 5 / 314.6, amps=5e3 / (S3 * 33))
    r = Plant().solve({"wind": 0, "pv": 0}, {"wind": 0, "pv": 0}, 1.05)
    net = Plant()
    for node in (2, 3):
        net.y[node, node] += .05j
    b = net.solve({"wind": 0, "pv": 0}, {"wind": 0, "pv": 0}, 1.05)
    say("banks on at night, 1.05", bus=b["v"][2], without=r["v"][2], q=b["poc"].imag)
    p = l18.export()
    for mw in (83.4, 84.6):
        mwh = float(np.clip(p - mw, 0, None).sum())
        say(f"always at most {mw}", mwh=mwh, ku=mwh * .07)
    say("yearly cost", bank=500 * l18.YEARLY, limit=550 * l18.YEARLY)


def eats(r: dict) -> None:
    """Where the units' reactive power goes, Mvar."""
    fl = r["fl"]
    main = sum(fl[k]["loss"].imag for k in (1, 2)) * 100
    cab = sum(f["loss"].imag for k, f in enumerate(fl[4:]) if k % 2 == 0) * 100
    unit = sum(f["loss"].imag for k, f in enumerate(fl[4:]) if k % 2) * 100
    line = fl[0]["loss"].imag * 100
    say("budget of Q", units=r["q"], unit_tx=unit, cables=cab, mains=main, line=line, poc=r["poc"].imag,
        magnetising=r["q"] - unit - cab - main - line - r["poc"].imag)


@lru_cache(maxsize=None)
def loss_map(mode: str):
    w, s = np.linspace(0, 60, 9), np.linspace(0, 50, 9)
    net = Plant()
    z, m = np.zeros((9, 9)), np.zeros((9, 9, 4))
    for i, a in enumerate(w):
        for j, b in enumerate(s):
            p = {"wind": a / 12, "pv": b / 10}
            q = {"wind": 0.0, "pv": 0.0}
            if mode == "pf95" and a + b > 0:
                for _ in range(6):
                    r = net.solve(p, q)
                    d = (r["poc"].real * QREQ / 100 - r["poc"].imag) / 22
                    q = {k: v + d for k, v in q.items()}
            r = net.solve(p, q)
            z[i, j] = r["loss"]
            fl = r["fl"]
            m[i, j] = [100 * fl[0]["loss"].real, 100 * sum(fl[k]["loss"].real for k in (1, 2)),
                       100 * sum(f["loss"].real for f in fl[4::2]), 100 * sum(f["loss"].real for f in fl[5::2])]
    return w, s, z, m


def losses() -> None:
    y = l18.year()
    w, pv = np.clip(y["w_av"], 0, 60), np.clip(y["pv_av"], 0, 50)
    for mode in ("q0", "pf95"):
        a, b, z, m = loss_map(mode)
        tot = float(RectBivariateSpline(a, b, z)(w, pv, grid=False).sum())
        part = [float(RectBivariateSpline(a, b, m[:, :, k])(w, pv, grid=False).sum()) for k in range(4)]
        say(f"year losses {mode}", all=tot, line=part[0], mains=part[1], cables=part[2], units=part[3], idle=tot - sum(part))
        full = float(RectBivariateSpline(a, b, z)(60, 42, grid=False))
        say(f"at full power {mode}", mw=full)
        # one constant share of wind and sun, as the first draft had it
        p = w + pv
        f = w.sum() / p.sum()
        say(f"constant share {mode}", share=f, all=float(RectBivariateSpline(a, b, z)(np.clip(p * f, 0, 60), np.clip(p * (1 - f), 0, 50), grid=False).sum()))
        mean = float(RectBivariateSpline(a, b, z)(w.mean(), pv.mean(), grid=False))
        say(f"loss of the mean {mode}", mwh=mean * 8760, w=w.mean(), pv=pv.mean())
    say("by hand", ch25=5608.74, model=float(y["el_loss"].sum()))


def nose() -> None:
    for s in (900, 300):
        rows = []
        net, x = Plant(s, xr=6), 0.0
        while True:
            try:
                r = net.solve({"wind": 5 * x, "pv": 4.2 * x}, {"wind": 0, "pv": 0})
            except RuntimeError:
                break
            rows.append((r["poc"].real, r["v"][0]))
            x += 0.02
        say(f"nose {s}", mw=rows[-1][0], v=rows[-1][1], at100=float(np.interp(100, *zip(*rows))))
        table(f"ch28-r-nose{s}.csv", "p,v", rows[::2] + rows[-1:])
        r0 = Plant(s, xr=6).solve({"wind": 5, "pv": 4.2}, {"wind": 1, "pv": 1})
        r1 = Plant(s, xr=6).solve({"wind": 5, "pv": 4.2}, {"wind": 1 + 10 / 22, "pv": 1 + 10 / 22})
        say(f"ten Mvar {s}", poc=100 * (r1["v"][0] - r0["v"][0]), bus=100 * (r1["v"][2] - r0["v"][2]),
            unit=100 * (np.mean(r1["vu"]) - np.mean(r0["vu"])))


def one_out() -> None:
    for pf in (0.95, 1.0):
        lo, hi = 0.3, 1.0
        for _ in range(16):
            x = (lo + hi) / 2
            net = Plant(tap=(0, 0), coupler=True, out=("T1",))
            q = 0.0
            for _ in range(6):
                r = net.solve({"wind": 5 * x, "pv": 5 * x}, {"wind": q, "pv": q})
                want = r["poc"].real * math.tan(math.acos(pf))
                q += (want - r["poc"].imag) / 22
            lo, hi = (x, hi) if r["s2"] <= 63 else (lo, x)
        # s2 is the power entering at the 132 kV side; the 33 kV side carries more
        side = abs(r["fl"][2]["s_ji"]) * 100
        say(f"one transformer pf {pf}", mw=r["poc"].real, q=r["poc"].imag, s132=r["s2"], s33=side, units_q=r["q"], bus=r["v"][2])
        lo, hi = 0.3, 1.0
        for _ in range(16):
            x = (lo + hi) / 2
            q = 0.0
            for _ in range(6):
                r = net.solve({"wind": 5 * x, "pv": 5 * x}, {"wind": q, "pv": q})
                q += (r["poc"].real * math.tan(math.acos(pf)) - r["poc"].imag) / 22
            lo, hi = (x, hi) if abs(r["fl"][2]["s_ji"]) * 100 <= 63 else (lo, x)
        p = l18.export()
        say(f"one transformer, 33 kV side, pf {pf}", mw=r["poc"].real, units=r["p"], bus=r["v"][2], tap=0,
            hours=int((p > r["poc"].real).sum()), year=87.6 * float(np.clip(p - r["poc"].real, 0, None).mean()))
    p = l18.export()
    day = p.reshape(365, 24).sum(1)
    table("ch28-r-oneout.csv", "h,p", zip(range(1, 8761, 40), np.sort(p)[::-1][::40]))
    lam = .006 * 7.06 * 12
    say("line out", mean=p.mean(), faults=lam * p.mean(), day_mean=day.mean(), calm=day.min(), calm_day=int(day.argmin()) + 1,
        median=float(np.median(day)))
    say("feeder out", ws3=68 / 8760 * .01 * 4.87 * 20 * float(l18.year()["w_av"].sum()) / 60)


# ------------------------------------------------------------- faults
def short_circuit() -> None:
    for g in (900, 1500):
        for c in (1.0, 1.1):
            for closed in (False, True):
                ik = l26.ik_bus(g, closed) / 1e3
                conv = l26.i_conv(22 if closed else 11) / 1e3
                say(f"33 kV {g} c {c} {'closed' if closed else 'open'}", grid=c * ik, conv=conv, total=c * ik + conv)
        say(f"132 kV {g}", grid=g / S3 / 132, duty=1.1 * g / S3 / 132 + l26.i_conv(22) / 4e3)
    # what the units add once the voltage between them and the fault is counted
    zs = l26.x_bus(1500)
    say("peak", xr=xr_bus(1500), kappa=1.02 + .98 * math.exp(-3 / xr_bus(1500)),
        ip=(1.02 + .98 * math.exp(-3 / xr_bus(1500))) * math.sqrt(2) * (1.1 * l26.ik_bus(1500) + l26.i_conv(11)) / 1e3, x=zs)
    for y in (0, 10, 25):
        s = 1500 * 1.02 ** y
        x = 100 / s + 2.824 / nw.ZB132 + .12 * 100 / 63
        say(f"growth {y}", s=s, ka132=1.1 * s / S3 / 132 + l26.i_conv(22) / 4e3, ka33=1.1 * l26.IB33 / x / 1e3 + l26.i_conv(11) / 1e3)


def xr_bus(g: float) -> float:
    z = gs.thevenin(g, nw.GRID[g])
    r = z.real + .847 / nw.ZB132 + .29 / 63 * 100 / 63
    x = z.imag + 2.824 / nw.ZB132 + .1905
    return x / r


def earth_fault() -> None:
    """Earth fault on the plant's own 132 kV bus, line included; the
    zero-sequence reactances (grid 1.4 as in chapter 26, line 3 times) are A-346."""
    ib = 100e3 / S3 / 132
    for g in (900, 1500):
        zg, zl = gs.thevenin(g, nw.GRID[g]), complex(.847, 2.824) / nw.ZB132
        z1, z0 = zg + zl, 1.4 * zg + 3 * zl
        zt = complex(0, .12 * 100 / 63)
        for n in (0, 1, 2):
            z = z0 if n == 0 else 1 / (1 / z0 + n / zt)
            tot = abs(3 / (2 * z1 + z)) * ib
            say(f"earth fault {g} with {n} stars", ka=tot / 1e3, three=ib / abs(z1) / 1e3,
                neutral=tot * abs(z / zt) * n / 1e3 if n else 0)


def distance() -> None:
    """Fault through 2 ohm at a share d of the line from the plant's end."""
    zl = complex(.847, 2.824)
    own = l26.i_conv(22) / 4
    for g in (900, 1500):
        zg = gs.thevenin(g, nw.GRID[g]) * nw.ZB132
        for d in (.5, .8):
            grid_i = 132e3 / S3 / abs(zg + (1 - d) * zl + 2)
            z = abs(d * zl + 2 * (1 + grid_i / own))
            say(f"relay {g} at {d}", grid=grid_i, own=own, ratio=grid_i / own, r_seen=2 * (1 + grid_i / own),
                z_seen=z, z_true=abs(d * zl), z_line=abs(zl), other=abs((1 - d) * zl + 2 * (1 + own / grid_i)))
    say("plant current of load", ratio=own / 437.4)


# ------------------------------------------------------------- C dynamics
def ride_through() -> None:
    t = np.arange(0, 1.5, 0.001)
    p0 = 100 / S_UNITS
    keep = {}
    for g in (1500, 900):
        z = gs.thevenin(g, nw.GRID[g], S_UNITS)
        for dip in (0.2, 0.5):
            e = np.where((t >= 0.1) & (t < 0.25), dip, 1.0)
            for k in (0.0, 2.0, 2.5):
                o = gs.frt_sim(t, e, z, p0, k=k)
                m, after = (t > .18) & (t < .25), t >= .25
                back = t[after][np.argmax(o["p"][after] >= .9 * p0)] - .25
                say(f"ride {g} dip {dip} k {k}", u=o["u"][m].mean(), q=121 * o["q"][m].max(), p=121 * o["p"][m].mean(),
                    peak=o["u"][after].max(), back=back)
                keep[g, dip, k] = o
    env = np.where(t < .1, 0, np.where(t < .25, 0, np.where(t < 1.6, .85 * (t - .25) / 1.35, .85)))
    a, b = keep[900, .2, 0.0], keep[900, .2, 2.0]
    table("ch28-r-frt.csv", "t,env,u0,u2,p2", zip(1000 * t[::5], env[::5], a["u"][::5], b["u"][::5], 121 * b["p"][::5]))
    say("envelope", least=float(min((o["u"] - env).min() for o in keep.values())))


def frequency() -> None:
    t = np.arange(0, 40, .01)
    base = dict(gov=(.05, 6.0, .2))
    small = (2000, 3.0)
    down = (110.0, .04, .2, 0.0, 1.0, 100.0)
    held = (110.0, .04, .2, 10.0, 1.0, 100.0)
    batt = (110.0, .04, .2, 20.0, .5, 100.0)
    curves = {}
    for sysn, (s, h) in (("small", small), ("large", (20000, 4.0))):
        for name, loss in (("plant trips", 100.0), ("loses generation", .075 * s if s == 2000 else 1000.0)):
            for who, pl in (("none", None), ("plant full", down), ("held 10", held), ("battery 20", batt)):
                if name == "plant trips" and who != "none":
                    continue
                o = gs.freq_event(t, s, h, loss, plant=pl, **base)
                say(f"freq {sysn} {name} {who}", nadir=o["nadir"], rocof=o["rocof"], hand=-loss * 50 / (2 * h * s))
                curves[sysn, name, who] = o["f"]
        for who, pl in (("none", None), ("plant full", down)):
            o = gs.freq_event(t, s, h, -.075 * s if s == 2000 else -1000.0, plant=pl, **base)
            say(f"freq {sysn} loses load {who}", top=o["f"].max(), mw=o["plant_mw"].min())
            curves[sysn, "load", who] = o["f"]
    pick = [("small", "loses generation", w) for w in ("none", "plant full", "battery 20")] + [("small", "load", w) for w in ("none", "plant full")]
    table("ch28-r-freq.csv", "t,none,full,batt,up0,up1", zip(t[::20], *(curves[k][::20] for k in pick)))
    for f in (50.1, 50.3, 50.5):
        say(f"droop at {f}", mw=max(f - 50.2, 0) / (.04 * 50) * 110)


# [start: vloop]
def v_loop(s_sc: float, ki: float, delay: float = 0.10, t_end: float = 8.0,
           dt: float = 0.002):
    """Voltage at the connection point after a -2 % step of the grid at 1 s:
    measuring filter 0.05 s, integrator ki (Mvar per pu and second), delay,
    units with 0.15 s, limit 33 Mvar."""
    buf = [0.0] * int(delay / dt)
    vm = q = integ = 0.0
    out = []
    for k in range(int(t_end / dt)):
        v = (-0.02 if k * dt >= 1 else 0.0) + q / s_sc
        vm += (v - vm) * dt / 0.05
        integ = min(max(integ - ki * vm * dt, -33.0), 33.0)
        buf.append(integ)
        q += (buf.pop(0) - q) * dt / 0.15
        out.append(v)
    return np.arange(len(out)) * dt, np.array(out)
# [end: vloop]


def phase_margin(gain: float) -> tuple[float, float]:
    """Speed (1/s) and phase margin (degrees) of the loop above: 90 degrees of
    the integrator, less a dead time of 0.10 s and two lags."""
    w = gain
    for _ in range(60):
        w = gain / math.sqrt((1 + (.05 * w) ** 2) * (1 + (.15 * w) ** 2))
    return w, 90 - math.degrees(.1 * w + math.atan(.05 * w) + math.atan(.15 * w))


def voltage_loop() -> None:
    curves = {}
    for name, s, ki in (("900 tuned", 900, 900.0), ("300 same", 300, 900.0), ("300 retuned", 300, 300.0),
                        ("200 same", 200, 900.0), ("120 same", 120, 900.0)):
        t, v = v_loop(s, ki)
        rec, tt = v[t >= 1], t[t >= 1] - 1
        bad = np.abs(rec) > .002
        say(f"v loop {name}", gain=ki / s, overshoot=100 * max(rec.max(), 0) / .02, settle=tt[np.nonzero(bad)[0][-1]],
            final=100 * rec[-1], q=-rec[-1])
        curves[name] = v
    table("ch28-r-vloop.csv", "t,a,b,c", zip(t[::25], *(100 * curves[k][::25] for k in ("900 tuned", "300 same", "300 retuned"))))
    # the delay that the loop bears: phase 90 + delays = 180 degrees
    for g in (1.0, 3.0, 4.5, 7.5):
        w, pm = phase_margin(g)
        say(f"margin gain {g}", w=w, deg=pm)
    for sl in (.02, .04, .08):
        for s in (900, 1500):
            u = (.95 + 33 / (sl * s)) / (1 + 33 / (sl * s))
            q = min((1 - u) / sl * 33, 33)
            say(f"slope {sl} on {s}", u=.95 + q / s, q=q)


def islanding() -> None:
    from companion.ch17 import sources as s17
    p = l18.export()
    load = s17.regional()["total"]
    lo, hi = 1 / 1.1 ** 2 - 1, 1 / .85 ** 2 - 1
    r = (load - p) / p.clip(1e-6)
    ok = p > 1
    say("load window", lo=lo, hi=hi, load_lo=load.min(), load_hi=load.max(), load_mean=load.mean())
    inside = ok & (r >= lo) & (r <= hi)
    tight = ok & (np.abs(r) < .05)
    say("blind hours", hours=int(inside.sum()), share=100 * inside.mean(), within5=int(tight.sum()))
    dq = lambda f: 1.0 * ((50 / f) ** 2 - 1)
    say("reactive window qf 1", at49=dq(49), at51=dq(51))
    h, e = np.histogram(np.clip(r[ok], -1, 3), bins=40, range=(-1, 3))
    table("ch28-r-ndz.csv", "x,n", zip((e[:-1] + e[1:]) / 2, h))
    for a in (.99, .999, .999999):
        say(f"channel {a}", out=(1 - a) * 8760, blind=(1 - a) * inside.sum())
    say("drift", deg03=.5 * 360 * 2 * .3 ** 2, deg05=.5 * 360 * 2 * .5 ** 2, deg1=.5 * 360 * 2 * 1.0)


def dispatch() -> None:
    t = np.arange(0, 400, .5)
    p, cur, delay = [], 80.0, 4
    for x in t:
        goal = 60.0 if x >= delay else 80.0
        cur += max(min(goal - cur, 10 / 120), -10 / 120)
        p.append(cur)
    p = np.array(p)
    say("dispatch", inside2=t[np.argmax(p <= 62.0)], ramp_only=18 / 10 * 60)
    say("return", ramp_min=8.0, wait=1.0, lost=80 / 60 + .5 * 80 * 8 / 60)
    for ramp in (21 / 60, 2.0):
        for sp in (100.0, 99.0, 98.0):
            o = gust(sp, ramp)
            say(f"gust {ramp:.2f} set {sp:.0f}", peak=o.max(), over=.02 * float((o > 100.05).sum()), hand=sp + 1.5 * ramp)
    n = int(30 / .02)
    x = np.arange(n) * .02
    table("ch28-r-gust.csv", "t,avail,s100,s98", zip(x[::10], np.minimum(90 + 2 * np.maximum(x - 5, 0), 110)[::10],
                                                    gust(100, 2.0)[:n:10], gust(98, 2.0)[:n:10]))
    pw = l18.year()["poc"]
    for sp in (99.5, 99.0, 98.0):
        say(f"margin {sp}", mwh=float(np.clip(np.minimum(pw, 100) - sp, 0, None).sum()), hours=int((pw > sp).sum()))
    say("latency", total=1.0 + .2 + .3 + .5)
    say("signals", values=12 * 20 + 10 * 15 + 40 + 2 * 8 / 10, day_gb=(12 * 20 + 10 * 15 + 40 + 1.6) * 86400 * 8 / 1e9)


def gust(setpoint: float, ramp: float, dt: float = .02) -> np.ndarray:
    """The available power rises from 90 to 110 MW; the controller sees the
    export 1 s late, the units follow with 0.5 s."""
    n = int(120 / dt)
    avail = np.minimum(90 + ramp * np.maximum(np.arange(n) * dt - 5, 0), 110)
    out, cap, lag = np.full(n, 90.0), 110.0, int(1 / dt)
    for k in range(1, n):
        seen = out[max(k - lag, 0)]
        cap = setpoint if seen >= setpoint - 1e-3 else (110.0 if cap > setpoint else setpoint)
        out[k] = out[k - 1] + (min(avail[k], cap) - out[k - 1]) * dt / .5
    return out


def predictions() -> None:
    for name, mw, w in (("low", 20.0, 1.0), ("half", 55.0, 2.75), ("full", 100.0, 5.0)):
        for sign in (1, -1):
            r = most_q(Plant(), mw, "maker", 1.0, w, sign, p=None) if mw >= 100 else at_power(mw, sign)
            say(f"predict {name} {sign:+d}", p=r["poc"].real, q=r["poc"].imag, u_lo=min(r["vu"]), u_hi=max(r["vu"]))
    # tap position read two steps wrong
    a = Plant(1000).solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0})
    b = Plant(1000, tap=(.025, .025)).solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0})
    say("tap two steps", bus=a["v"][2], wrong=b["v"][2], diff=100 * (a["v"][2] - b["v"][2]), poc=100 * (a["v"][0] - b["v"][0]))
    from companion.ch28.examples_c import model_check  # noqa: F401  (method kept from the first draft)
    rng = np.random.default_rng(282)
    t = np.arange(0, 1, .001)
    e = np.where((t >= .1) & (t < .25), .30, 1.0)
    z = gs.thevenin(1200, 7, S_UNITS)
    sim, meas = gs.frt_sim(t, e, z, .7, k=2.0, tau=.02), gs.frt_sim(t, e, z, .7, k=2.2, tau=.012)
    m = meas["q"] + .01 * rng.standard_normal(len(t))
    table("ch28-r-validate.csv", "t,sim,meas", zip(1000 * t[::4], sim["q"][::4], m[::4]))
    for w, v in gs.validation_errors(t, sim["q"], m, {"before": (0, .1), "during": (.1, .25), "after": (.25, 1.0)}).items():
        say(f"model against record, {w}", **v)


def at_power(mw: float, sign: int, limit: str = "maker", e: float = 1.0, tap: float = 0.0) -> dict:
    p = {"wind": mw / 22, "pv": mw / 22}
    for _ in range(4):
        r = most_q(Plant(tap=(tap, tap)), mw, limit, e, sign=sign, p=p)
        p = {k: v + (mw - r["poc"].real) / 22 for k, v in p.items()}
    return r


# ------------------------------------------------------------- E, F strength and services
def strength() -> None:
    mw = [100, 80, 60]
    for s in (900, 1500):
        ss = [s, s, .73 * s]
        say(f"wscr {s}", alone=s / 100, together=gs.wscr(ss, mw), with50=gs.wscr(ss + [s], mw + [50]), escr=gs.escr(s, 4 + 1.6, 100))
    for g in (900, 1500):
        net = Plant(g)
        y = np.delete(np.delete(net.y, net.slack, 0), net.slack, 1)
        z = np.linalg.inv(y)
        ws1 = [n for n, _, f, _ in net.units if f == "WS1"]
        say(f"places {g}", poc=100 / abs(z[0, 0]) / 100, bus=100 / abs(z[2, 2]) / 55, bus_mva=100 / abs(z[2, 2]),
            unit=100 / abs(z[ws1[-1], ws1[-1]]) / 5, unit_mva=100 / abs(z[ws1[-1], ws1[-1]]))
        # all 11 units of the half act together
        idx = [n for n, _, f, _ in net.units if nw.HALF[f] == "A"]
        zt = np.mean([sum(z[a, b] for b in idx) / 11 for a in idx])
        say(f"units together {g}", mva=100 / abs(zt), ratio=100 / abs(zt) / 55)


def forming() -> None:
    for d in (10, 20, 40):
        say(f"jump {d}", x15=gs.phase_jump_current(d, .15), x30=gs.phase_jump_current(d, .30))
    say("low fault", grid=400 / .06 / (S3 * .4) / 1e3, island=1.2 * 125 / (S3 * .4) / 1e3)
    for df in (.05, .1, .2):
        say(f"slip {df}", deg_s=360 * df, window=20 / (360 * df), travel=.08 * 360 * df)
    for d in (5, 10, 20):
        say(f"close at {d}", pu=gs.sync_power(1, 1, .2, d), mw=20 * gs.sync_power(1, 1, .2, d))


def envelope() -> None:
    rows = []
    for mw in (0, 20, 40, 60, 80, 100):
        row = [mw]
        for limit, sign, bat in (("current", 1, 0), ("maker", 1, 0), ("maker", -1, 0), ("maker", 1, 1)):
            if mw < 100:
                r = at_power(mw, sign, limit) if not bat else with_battery(mw)
            else:
                r = most_q(Plant(battery=bool(bat)), 100, limit, 1.0, 5.0, sign)
            row.append(r["poc"].imag)
        rows.append(row)
        say(f"envelope {mw}", current=row[1], maker=row[2], absorb=row[3], battery=row[4], need=.3287 * mw)
    table("ch28-r-envelope.csv", "p,cur,maker,absorb,batt", rows)
    for b in (0, 5, 10, 15, 20):
        fit = min(b + 5, 20)
        say(f"battery share {b}", q=math.sqrt(400 - fit ** 2))


def with_battery(mw: float) -> dict:
    p = {"wind": mw / 22, "pv": mw / 22}
    for _ in range(4):
        r = most_q(Plant(battery=True), mw, "maker", 1.0, p=p)
        p = {k: v + (mw - r["poc"].real) / 22 for k, v in p.items()}
    return r


def fight() -> None:
    for mode in ("follow", "slope", "integral"):
        qp = ql = 0.0
        for _ in range(int(120 / .02)):
            q = max(min(qp + ql, 33.0), -33.0)
            v = .995 + q / 900
            u = v + .015 + q / 1000
            qp = max(min(qp + 300 * (1 - v) * .02, 33), -33)
            if mode == "slope":
                ql = -100 * (u - 1)
            elif mode == "integral":
                ql = max(min(ql + 300 * (1 - u) * .02, 33), -33)
        say(f"two controllers {mode}", plant=qp, units=ql, v=v, u=u)


def night() -> None:
    r = Plant(900).solve({"wind": 0, "pv": 0}, {"wind": 0, "pv": 0})
    say("night all on", q=r["poc"].imag, p=r["poc"].real, bus=r["v"][2])
    p = l18.export()
    idle = int((p < 1).sum())
    say("night cost", hours=idle, kw=.003 * 121e3, mwh=.003 * 121 * idle)
    r = at_power(0.0, 1)
    say("night most", q=r["poc"].imag, u=max(r["vu"]))
    b = Plant(900, battery=True).solve({"wind": 0, "pv": 0, "bess": -5.0}, {"wind": 0, "pv": 0})
    say("night charging", p=b["poc"].real, q=b["poc"].imag, bus=b["v"][2])


def locus() -> None:
    """The 13th harmonic of one half with four units on, over the grid levels
    and X/R the operator might give."""
    vals = []
    for s in range(900, 1501, 25):
        for xr in (5, 8, 12):
            l27.GRID[s + xr / 100] = xr
            vals.append((l27.amp(13, 4, s + xr / 100), s, xr))
            del l27.GRID[s + xr / 100]
    lo, hi = min(vals), max(vals)
    say("locus 13th, 4 units", least=lo[0], at_s=lo[1], most=hi[0], most_s=hi[1], most_xr=hi[2], nominal=l27.amp(13, 4, 1000))


def money() -> None:
    e = 295.1e3
    for name, c in (("shallow", 4380.0), ("deep", 4380.0 + 6000 * 100 / 250)):
        say(f"charge {name}", capex=c, yearly=c * l18.YEARLY, per_mwh=c * l18.YEARLY * 1e3 / e)
    p = l18.export()
    f = float(((p / 100) ** 2).sum())
    i = 100e3 / (S3 * 132)
    for name, kv, r, km, n in (("132 radial", 132, .12, 7.06, 1), ("three 33 kV", 33, .06, 12.0, 3)):
        a = 100e3 / (S3 * kv)
        full = 3 * a * a * r * km / n / 1e6
        say(f"way {name}", amps=a / n, full=full, year=full * f)
    say("squared hours", f=f, i=i)
    tasks = {"request": (1.0, []), "network model": (3.0, ["request"]), "RMS models": (2.0, ["request"]),
             "EMT models": (4.0, ["request"]), "grid-end settings": (3.0, ["request"]),
             "steady studies": (1.5, ["network model"]), "RMS studies": (2.0, ["steady studies", "RMS models"]),
             "EMT studies": (2.0, ["RMS studies", "EMT models"]), "protection": (1.5, ["steady studies", "grid-end settings"]),
             "report": (1.0, ["EMT studies", "protection"]), "review": (2.0, ["report"])}
    tot, crit, slack = ap.critical_path(tasks)
    late = {**tasks, "EMT models": (7.0, ["request"])}
    say("schedule", months=tot, critical=" > ".join(crit), emt_slack=slack["EMT models"], late=ap.critical_path(late)[0])


FUNCS = (grid, aggregate, newton, cases, reactive, q_curves, losses, nose, one_out, short_circuit, earth_fault, distance, ride_through, frequency,
         voltage_loop, islanding, dispatch, predictions, strength, forming, envelope, fight, night, locus, money, studio)


def main() -> None:
    OUT.clear()
    for f in FUNCS:
        OUT.append(f"# {f.__name__}")
        f()
        print(f.__name__, "done", flush=True)
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
