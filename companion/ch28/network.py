"""Chapter 28 (rewrite of 2026-12): the study model of Plant P.

Every one of the 22 units is a node. Values come from the rewritten chapters
and stand in one place, here:
- line 0.847 + j2.824 ohm (chapter 24), two main transformers 63 MVA, 12 %,
  bid B 42 / 290 kW (chapter 25), bus section open;
- cable sections and lengths of chapters 18 and 24 at 70 C;
- 22 units of 5.5 MVA behind 6 % transformers; no battery in the base plan.
Per unit on 100 MVA. Generation is positive. Teaching values A-341 to A-348.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch28 import common  # noqa: F401  (path of plantp)
from companion.ch24 import sources as s24
from companion.ch26 import lessons as l26
from plantp import gridstudy as gs

S_BASE = 100.0
W = 2 * math.pi * 50
ZB132, ZB33 = 132.0 ** 2 / S_BASE, 33.0 ** 2 / S_BASE
GRID = {900: 6.0, 1000: 10.0, 1500: 8.0}        # MVA: X/R at the connection point
LINE = dict(km=7.06, r=0.847, x=2.824, c_nf=9.0)
MAIN = dict(s=63.0, uk=0.12, p0=42.0, pk=290.0, i0=0.002, step=0.0125)
UNIT = dict(s=5.5, p=5.0, uk=0.06)
UNIT_TX = {"wind": dict(p0=7.0, pk=50.0, i0=0.012), "pv": dict(p0=4.5, pk=45.0, i0=0.008)}
BESS = dict(s=5.0, p=5.0, uk=0.06, p0=4.5, pk=45.0)
MAKER = 0.33                                     # maker's reactive limit, share of 5.5 MVA
FEEDERS = [*l26.HALF["A"], *l26.HALF["B"]]
HALF = {f: h for h, fs in l26.HALF.items() for f in fs}
KIND = {f: "wind" if f.startswith("W") else "pv" for f in FEEDERS}


def r_cable(mm: int, temp: float = 70.0) -> float:
    return s24.MV_CABLES[mm]["r20"] * (1 + 0.00403 * (temp - 20))


# [start: model]
class Plant:
    """Nodes: 0 connection point, 1 plant 132 kV bus, 2 and 3 the 33 kV bus
    halves A and B, then station and unit node of every unit, last the grid
    source (only when a grid strength is given)."""

    def __init__(self, grid=None, tap=(0.0, 0.0), coupler=False, out=(),
                 battery=False, xr=None, temp=70.0):
        self.br, self.shunt, self.units = [], {}, []
        add = lambda *a, **k: self.br.append(gs.Branch(*a, **k))
        add(0, 1, LINE["r"] / ZB132, LINE["x"] / ZB132,
            W * LINE["c_nf"] * 1e-9 * LINE["km"] * ZB132, status="LINE" not in out)
        r = MAIN["pk"] / 1e3 / MAIN["s"] * S_BASE / MAIN["s"]
        x = math.sqrt((MAIN["uk"] * S_BASE / MAIN["s"]) ** 2 - r * r)
        for k, name in enumerate(("T1", "T2")):
            add(1, 2 + k, r, x, tap=1 + tap[k], status=name not in out)
            if name not in out:
                self.load(1, MAIN["p0"] / 1e3, MAIN["i0"] * MAIN["s"])
        add(2, 3, 1e-6, 1e-5, status=coupler)
        n = 4
        for f in FEEDERS:
            at = 2 if HALF[f] == "A" else 3
            for km, mm in l26.sections(f):
                c = s24.MV_CABLES[mm]
                on = f not in out
                add(at, n, r_cable(mm, temp) * km / ZB33, c["x"] * km / ZB33,
                    W * c["c"] * 1e-6 * km * ZB33, status=on)
                t = UNIT_TX[KIND[f]]
                add(n, n + 1, t["pk"] / 1e3 / 5.5 * S_BASE / 5.5, UNIT["uk"] * S_BASE / 5.5, status=on)
                if on:
                    self.load(n, t["p0"] / 1e3, t["i0"] * 5.5)
                    self.units.append((n + 1, KIND[f], f, UNIT["s"]))
                at, n = n, n + 2
        if battery:
            for k in range(4):
                add(2 + k % 2, n, BESS["pk"] / 1e3 / 5 * S_BASE / 5, BESS["uk"] * S_BASE / 5)
                self.load(2 + k % 2, BESS["p0"] / 1e3, 0.008 * 5)
                self.units.append((n, "bess", "BESS", BESS["s"]))
                n += 1
        self.slack = 0
        if grid is not None:
            zm = S_BASE / grid
            q = GRID.get(grid, 6.0) if xr is None else xr
            rg = zm / math.sqrt(1 + q * q)
            add(n, 0, rg, rg * q)
            self.slack, n = n, n + 1
        self.n, self.z, self.cut = n, None, bool(out)
        self.y = gs.ybus(n, self.br)
        for k, s in self.shunt.items():
            self.y[k, k] += s

    def load(self, node, mw, mvar):
        self.shunt[node] = self.shunt.get(node, 0) + complex(mw, -mvar) / S_BASE

    def quick(self, s, e):
        """Voltages by the impedance matrix: v = v0 + Z conj(s / v), repeated.
        A second method beside Newton; None when it does not settle."""
        if self.z is None:
            keep = [k for k in range(self.n) if k != self.slack]
            try:
                self.z = np.linalg.inv(self.y[np.ix_(keep, keep)])
            except np.linalg.LinAlgError:
                return None
            self.keep, self.v0 = keep, -self.z @ self.y[keep, self.slack]
        v0, sk = self.v0 * e, s[self.keep]
        v = v0.copy()
        for _ in range(80):
            new = v0 + self.z @ np.conj(sk / v)
            if not np.all(np.isfinite(new)):
                return None
            if np.max(np.abs(new - v)) < 1e-10:
                full = np.full(self.n, e, complex)
                full[self.keep] = new
                return full
            v = new
        return None

    def solve(self, p, q, e=1.0, newton=False):
        """p, q: MW and Mvar of ONE unit by kind (dict) or by node."""
        kind = ["pq"] * self.n
        kind[self.slack] = "slack"
        ps, qs = np.zeros(self.n), np.zeros(self.n)
        for node, k, _, _ in self.units:
            ps[node] = (p.get(k, 0) if k in p else p.get(node, 0)) / S_BASE
            qs[node] = (q.get(k, 0) if k in q else q.get(node, 0)) / S_BASE
        v = None if newton or self.cut else self.quick(ps + 1j * qs, e)
        it = 0
        if v is None:
            res = gs.load_flow(self.y, kind, ps, qs, [e] * self.n)
            v, it = res["v"], res["iterations"]
        fl = gs.flows(v, self.br)
        poc = -fl[0]["s_ij"] * S_BASE
        vm = np.abs(v)
        cur = {node: math.hypot(ps[node], qs[node]) * S_BASE / vm[node] / size
               for node, _, _, size in self.units if vm[node] > 0}
        return dict(v=vm, ang=np.degrees(np.angle(v)), poc=poc, fl=fl, it=it, cur=cur,
                    p=ps.sum() * S_BASE, q=qs.sum() * S_BASE, loss=ps.sum() * S_BASE - poc.real,
                    vu=[vm[u[0]] for u in self.units], s1=abs(fl[1]["s_ij"]) * S_BASE, s2=abs(fl[2]["s_ij"]) * S_BASE)
# [end: model]


def p_for(net: Plant, mw: float, q: dict, e=1.0, wind=5.0) -> dict:
    """Unit MW that bring `mw` to the connection point: every turbine gives
    `wind`, the sun fills up; wind='equal' shares alike."""
    lo, hi = 0.0, 6.0
    for _ in range(40):
        m = (lo + hi) / 2
        p = {"wind": m, "pv": m} if wind == "equal" else {"wind": wind, "pv": m}
        lo, hi = (m, hi) if net.solve(p, q, e)["poc"].real < mw else (lo, m)
    return {"wind": m if wind == "equal" else wind, "pv": m}


def q_cap(limit: str, p: float, v: float, s: float = 5.5, derate: float = 1.0) -> float:
    """Most reactive power of one unit: its current, or the maker's share."""
    i = math.sqrt(max((derate * s * v) ** 2 - p * p, 0.0))
    return min(i, MAKER * s) if limit == "maker" else i


def most_q(net: Plant, mw: float, limit: str, e=1.0, wind=5.0, sign=1, derate=1.0,
           band=(0.90, 1.10), bess_p=0.0, p=None) -> dict:
    """Largest reactive power at the connection point with `mw` there. Every
    unit gives the share lam of what it can at its own terminal voltage; lam
    falls until all terminals stay in the band."""
    given = p

    def at(lam):
        q, res = {}, None
        pw = given or {"wind": wind if wind != "equal" else mw / 22, "pv": (mw - 60) / 10 if wind != "equal" else mw / 22}
        for _ in range(12):
            res = net.solve({**{n: (bess_p if k == "bess" else pw[k]) for n, k, _, _ in net.units}}, q, e)
            q = {n: sign * lam * q_cap(limit, bess_p if k == "bess" else pw[k], res["v"][n], s, derate if k != "bess" else 1.0)
                 for n, k, _, s in net.units}
            if given is None:
                miss = mw - res["poc"].real
                if wind == "equal":
                    pw = {k: v + miss / 22 for k, v in pw.items()}
                else:
                    pw["pv"] += miss / 10
        res = net.solve({n: (bess_p if k == "bess" else pw[k]) for n, k, _, _ in net.units}, q, e)
        res["pu"], res["qu"] = dict(pw), q
        return res

    def fine(r):
        return band is None or (min(r["vu"]) >= band[0] - 1e-6 and max(r["vu"]) <= band[1] + 1e-6)

    r = at(1.0)
    if fine(r):
        r["lam"] = 1.0
        return r
    lo, hi, best = 0.0, 1.0, None
    for _ in range(13):
        m = (lo + hi) / 2
        r = at(m)
        lo, hi, best = (m, hi, r) if fine(r) else (lo, m, best)
    if best is None:
        best = at(0.0)
    best["lam"] = lo
    return best
