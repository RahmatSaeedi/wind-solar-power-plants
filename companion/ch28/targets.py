"""Chapter 28, after the reviews: the tap changer holds a bus voltage.

    python -m companion.ch28.targets           (about five minutes)

The first round searched the best tap for every voltage. A real tap changer
does not know the reactive power: it holds the 33 kV bus half near a target.
Here each main transformer moves its own tap to the target. The file also
gives the other numbers that the reviews asked for. Teaching values.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch27 import lessons as l27
from companion.ch28 import lessons as L
from companion.ch28 import network as nw
from companion.ch28.common import DATA, EXPECTED
from companion.ch28.network import Plant
from plantp import gridstudy as gs

VOLTS = (.90, .95, 1.0, 1.05)
STEP = .0125
OUT: list[str] = []


def say(key, **kw):
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}"
                                      for k, v in kw.items()))
    print(OUT[-1], flush=True)


def net_with(tap, bank=(0., 0.), **kw):
    net = Plant(tap=tap, **kw)
    for node, b in zip((2, 3), bank):
        net.y[node, node] += 1j * b / 100
    return net


# [start: flat]
def flat(net, e, lim, derate=1.0, mw=100.0, sign=1):
    """Every unit gives lim (Mvar) or what its current leaves; all together
    less when a terminal would pass 1.10 (or fall below 0.90)."""
    x = mw / 100
    wind, pv = 5 * x, 4.2 * x

    def at(lam, pv):
        q = {}
        for _ in range(14):
            r = net.solve({"wind": wind, "pv": pv}, q, e)
            q = {n: sign * lam * min(lim, math.sqrt(max(
                (derate * 5.5 * r["v"][n]) ** 2 - (wind if k == "wind" else pv) ** 2, 0)))
                for n, k, _, _ in net.units}
            pv += (mw - r["poc"].real) / 10
        r["pv"], r["qk"] = pv, q
        return r

    def fine(r):
        return max(r["vu"]) <= 1.1 + 1e-6 if sign > 0 else min(r["vu"]) >= .9 - 1e-6
    r = at(1.0, pv)
    if fine(r):
        return r
    lo, hi = 0.0, 1.0
    for _ in range(10):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if fine(at(m, pv)) else (lo, m)
    return at(lo, pv)
# [end: flat]


# [start: target]
def hold(e, share, target, derate=1.0, bank=(0., 0.), mw=100.0, sign=1):
    """Each transformer steps its tap until its own bus half is nearest to
    the target. Returns (taps in %, load flow)."""
    k, seen = [0, 0], {}
    for _ in range(40):
        t = tuple(k)
        if t in seen:
            break
        r = seen[t] = flat(net_with((t[0] * STEP, t[1] * STEP), bank), e, share * 5.5, derate, mw, sign)
        for j in (0, 1):
            d = r["v"][2 + j] - target
            if abs(d) > .6 * STEP:
                move = max(1, int(abs(d) / STEP * .7))
                k[j] = max(-8, min(8, k[j] + (move if d > 0 else -move)))
    err = lambda t: abs(seen[t]["v"][2] - target) + abs(seen[t]["v"][3] - target)
    t = min(seen, key=err)
    return (1.25 * t[0], 1.25 * t[1]), seen[t]
# [end: target]


CASES = (("today 0.33", .33, (0, 0)), ("written 0.45", .45, (0, 0)), ("written 0.50", .5, (0, 0)),
         ("written 0.55", .55, (0, 0)), ("bank 2x4", .33, (4, 4)), ("bank 2x5", .33, (5, 5)),
         ("bank 2x5 less 5 %", .33, (4.75, 4.75)), ("bank 2x5.5", .33, (5.5, 5.5)),
         ("bank 2x5.5 less 5 %", .33, (5.225, 5.225)),
         ("bank 2x6", .33, (6, 6)), ("bank 2x6 less 5 %", .33, (5.7, 5.7)),
         ("bank 1x10", .33, (10, 0)), ("bank 2x5 one out", .33, (5, 0)), ("bank 2x6 one out", .33, (6, 0)),
         ("bank 2x6 less 5 % one out", .33, (5.7, 0)))


def studio():
    for name, share, bank in CASES:
        for der in (1.0, .9):
            for tg in (1.0, 1.02, 1.03, 1.04, 1.05):
                if tg in (1.02, 1.03) and "2x6" not in name and "0.55" not in name:
                    continue
                g = [hold(e, share, tg, der, bank) for e in VOLTS]
                say(f"{name} derate {der} target {tg}", **{f"q{e}": r["poc"].imag for e, (_, r) in zip(VOLTS, g)},
                    least=min(r["poc"].imag for _, r in g), tap90=f"{g[0][0][0]}/{g[0][0][1]}", tap105=g[3][0][0],
                    u_hi=max(max(r["vu"]) for _, r in g), bus_hi=max(r["v"][2] for _, r in g),
                    s=max(max(r["s1"], r["s2"]) for _, r in g))


def power(target, share=.33, bank=(0, 0), der=1.0, best=False):
    lo, hi = 60.0, 100.0
    for _ in range(9):
        m = (lo + hi) / 2
        q = min(hold(e, share, target, der, bank, m)[1]["poc"].imag for e in VOLTS)
        lo, hi = (m, hi) if q >= m * L.QREQ / 100 else (lo, m)
    return lo


def powers():
    p = L.l18.export()
    for tg in (1.0, 1.04):
        m = power(tg)
        say(f"today, power for pf 0.95, target {tg}", mw=m, hours=int((p > m).sum()), mwh=float(np.clip(p - m, 0, None).sum()))
        for b in (5.0, 5.5, 6.0, 5.7):
            say(f"one bank of {b} left, derate 0.9, target {tg}", mw=power(tg, bank=(b, 0), der=.9))
    for mw in (83.0, 83.4):
        x = float(np.clip(p - mw, 0, None).sum())
        say(f"always at most {mw}", mwh=x, ku=x * .07, hours=int((p > mw).sum()))


def returns():
    """The grid comes back from 0.90 to 1.00 before a tap has moved."""
    for name, bank, tg in (("none", (0, 0), 1.0), ("none", (0, 0), 1.04), ("2x6", (6, 6), 1.0), ("2x6", (6, 6), 1.04)):
        tap, r = hold(.9, .33, tg, 1.0, bank)
        net = net_with((tap[0] / 100, tap[1] / 100), bank)
        for how, q in (("keep", 1.815), ("zero", 0.0), ("absorb", -1.815)):
            b = net.solve({"wind": 5, "pv": r["pv"]}, {"wind": q, "pv": q}, 1.0)
            say(f"return {name} target {tg} units {how}", tap=tap[0], bus=max(b["v"][2:4]), unit=max(b["vu"]), q=b["poc"].imag)


def absorb():
    q = L.QREQ
    for e in VOLTS:
        for t in (0.0, -5.0, 5.0):
            net, qu = net_with((t / 100, t / 100)), 0.0
            pv = 4.2
            for _ in range(30):
                r = net.solve({"wind": 5, "pv": pv}, {"wind": qu, "pv": qu}, e)
                pv += (100 - r["poc"].real) / 10
                qu += (-q - r["poc"].imag) / 22
            say(f"take 32.9 at {e} tap {t}", each=qu, u_lo=min(r["vu"]), u_hi=max(r["vu"]), bus=r["v"][2])
        t, r = hold(e, .33, 1.0, sign=-1)
        say(f"most taken at {e}, target 1.0", q=r["poc"].imag, u_lo=min(r["vu"]), tap=t[0])


def locked():
    rows = []
    for e in np.arange(.90, 1.1001, .02):
        e = round(float(e), 2)
        row = [e, *(flat(net_with((t, t)), e, lim)["poc"].imag
                    for t in (-.0625,) for lim in (9.9, 1.815)),
               *(hold(e, share, tg)[1]["poc"].imag for share in (1.8, .33) for tg in (1.0, 1.04))]
        rows.append(row)
        say(f"locked/target at {e}", lock_cur=row[1], lock_mak=row[2], cur100=row[3], cur104=row[4], mak100=row[5], mak104=row[6])
    with open(DATA / "ch28-r-target.csv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("e,lcur,lmak,c100,c104,m100,m104\n")
        fh.writelines(",".join(f"{v:.4g}" for v in r) + "\n" for r in rows)
    r = flat(net_with((.025, .025)), 1.05, 1.815)
    say("tap +2.5 at 1.05, maker", q=r["poc"].imag, u_hi=max(r["vu"]))
    for e in VOLTS:
        for tg in (1.0, 1.04):
            for der in (1.0, .9):
                t, r = hold(e, 1.8, tg, der)
                say(f"current limit {e} target {tg} derate {der}", q=r["poc"].imag, tap=t[0], u_hi=max(r["vu"]))
    for mw in (20, 60, 80, 100):
        say(f"U-Q at {mw} MW, maker, target 1.04", **{f"q{e}": hold(e, .33, 1.04, mw=mw)[1]["poc"].imag for e in (.95, 1.0, 1.05)})


def small():
    z = gs.thevenin(900, 6)
    r, x = z.real, z.imag
    for p, q in ((1.0, 0.0), (1.0, .329)):
        b, c = 1 + 2 * (r * p + x * q), abs(z) ** 2 * (p * p + q * q)
        v = math.sqrt((b + math.sqrt(b * b - 4 * c)) / 2)
        say(f"one node p {p} q {q}", b=b, c=c, v=v, linear=1 + r * p + x * q)
        g, v1 = 1 - b + c, 1.0
        for k in range(3):
            g, d = v1 ** 4 - b * v1 ** 2 + c, 4 * v1 ** 3 - 2 * b * v1
            say(f"  newton {k}", v=v1, g=g, d=d)
            v1 -= g / d
    say("nose of the grid alone", mw=100 / (2 * (abs(z) - r)))
    t = np.arange(0, 1.5, .001)
    for s0, bank in ((1.0, 0), (1.05, 0), (.95, 0)):
        e = np.where((t >= .1) & (t < .25), .2, s0)
        o = gs.frt_sim(t, e, gs.thevenin(900, 6, L.S_UNITS), 100 / 121, k=2.0)
        say(f"peak after the fault, source {s0}", peak=o["u"][t >= .25].max())
    y = L.l18.year()
    w, s = np.clip(y["w_av"], 0, 60), np.clip(y["pv_av"], 0, 50)
    from scipy.interpolate import RectBivariateSpline
    for temp in (70, 90):
        net = Plant(temp=temp)
        a, b = np.linspace(0, 60, 9), np.linspace(0, 50, 9)
        z, pvu = np.zeros((9, 9)), np.zeros((9, 9))
        for i, m in enumerate(a):
            for j, n in enumerate(b):
                r = net.solve({"wind": m / 12, "pv": n / 10}, {"wind": 0, "pv": 0})
                z[i, j] = r["loss"]
                fl = r["fl"][5::2]
                pvu[i, j] = 100 * sum(f["loss"].real for f, u in zip(fl, net.units) if u[1] == "pv")
        tot = float(RectBivariateSpline(a, b, z)(w, s, grid=False).sum())
        lp = float(RectBivariateSpline(a, b, pvu)(w, s, grid=False).sum())
        say(f"year losses, cable {temp} C", all=tot, solar_unit_load=lp, solar_unit_idle=10 * 4.5 * 8.76,
            main_idle=2 * 42 * 8.76, unit_idle=(12 * 7 + 10 * 4.5) * 8.76)
    r = Plant().solve({"wind": 5, "pv": 4.2}, {"wind": 0, "pv": 0})
    say("power of each transformer at full output", t1=r["s1"], t2=r["s2"])
    r = Plant().solve({"wind": 5, "pv": 0}, {"wind": 0, "pv": 0})
    say("same, evening wind", t1=r["s1"], t2=r["s2"])
    say("half and its units", unit=5.5 / .06, eleven=11 * 5.5 / .06, together=1 / (1 / 315 + .06 / 60.5))
    for g in L.l27.GRID:
        pass


def harmonics():
    d6, d2 = (6.0, 4.7, 1.5, "across"), (2.0, 7.0, 1.5, "across")
    hs = np.arange(2, 25.01, .05)
    for name, f in (("6 at 4.7", (d6,)), ("6 at 4.7 and 2 at 7", (d6, d2)), ("2 at 7", (d2,)), ("none", ())):
        top = max((l27.amp(h, n, g, filters=f), h, n, g) for h in hs for n in range(12) for g in l27.GRID)
        say(f"scan {name}", top=top[0], h=top[1], n=top[2], g=top[3],
            **{f"a{h}": max(l27.amp(h, n, g, filters=f) for n in range(12) for g in l27.GRID) for h in (3, 4, 5, 7, 11, 13)})
    k = 4.7 ** 2 / (4.7 ** 2 - 1)
    say("capacitor", factor=k, mvar=6 * k, kv=33 * k, at1068=1.068 * k, kv1068=33 * 1.068 * k)
    xl = 33 ** 2 / 6 / 4.7 ** 2
    kw = (33 / (4.7 ** 2 - 1)) ** 2 / (1.5 * 4.7 * xl) * 1e3
    say("resistor", kw=kw, high=2 * kw * 353 * .07 / 1e3, year=2 * kw * 8760 * .07 / 1e3)


def main():
    small(); harmonics(); returns(); absorb(); locked(); powers(); studio()
    (EXPECTED / "targets.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
