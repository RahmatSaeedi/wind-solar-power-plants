"""Chapter 44 (rewrite): every number of the lessons, plus the data of the figures.

One product, chapter 9's 5.5 MVA solar inverter in its final form, followed from the
drawing to the gate of the factory. The factory, its records and all planted faults
are synthetic (A-466 to A-473). The simulated state machine and trackers are teaching
models; they are no control software for a real machine.

Run from the project root:   python -m companion.ch44.lessons
Writes companion/ch44/expected/lessons.txt and diagrams/data/ch44-r-*.csv.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy import stats

from companion.ch09 import lessons as l9
from companion.ch15 import sources as s15
from companion.ch44 import examples_b, examples_s, examples_t, examples_u, lab_d
from companion.ch44 import sources as src
from companion.ch44.common import EXPECTED, csv
from plantp import convmfg as cm, mppt, pe

OUT: list[str] = []
UNITS = 10
R_JC, R_TIM, R_HS = 0.028, 0.016, 0.016          # K/W, sum 0.060 of chapter 9
P_MOD, T_COOL = 494.0, 45.0                      # W a module of T1, C
T_LIMIT, U_T = 90.0, 1.5                         # heat-run rule of chapter 9
LIFE_OK = 45.0                                   # years to wear-out, sound module (A-467)
PRICE, RATE, YEARS = 70.0, 0.07, 25              # u/MWh, chapter 21
BLOCK_DAY = 2.08                                 # k u a day, one block out (chapter 39)
Q_STACK = 3 * sum(pe.npc_leg_losses(l9.I_PK, .95, math.degrees(math.acos(.909)), 1000.,
                                    3000., l9.DEV_NPC).values())      # W, 12.53 kW


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.5g}" if isinstance(v, (float, np.floating)) else f"{k}={v}"
             for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def annuity(r=RATE, n=YEARS) -> float:
    return (1 - (1 + r) ** -n) / r


@lru_cache(maxsize=1)
def stack_out() -> dict:
    """One of four stacks isolated from the common link: the block still takes all the
    array gives up to 75 % of its power. Hours of the plant's year (model 15.1); the
    second share counts the 100 MW export limit as well."""
    y, c, t = s15.plant_year(), s15.ModelConfig(), s15.hourly_inputs()[4]
    dc = (1 - c.soiling) * (1 - c.shading) * c.lt_pv * (1 - c.degr_y1)
    give = y["pv_inv"] / 50.0 * dc
    lim = np.minimum(0.98, pe.derating(t, 1200.0))
    full, three = np.minimum(give, lim), np.minimum(give, 0.75 * lim)
    lost = 5.0 * (full - three) * c.av_pv
    poc = np.minimum(y["poc"], c.export_mw) - np.minimum(y["poc"] - lost, c.export_mw)
    day = lambda a: a.reshape(-1, 24).sum(axis=1)
    d = 1 - day(three) / day(full)
    return dict(share=float(1 - three.sum() / full.sum()), block_mwh=float(5 * full.sum() * c.av_pv),
                lost_mwh=float(lost.sum()), poc_mwh=float(poc.sum()), hours=int((full > three).sum()),
                worst_day=float(d.max()), days_nothing=int((d < .001).sum()))


STACK_DAY = BLOCK_DAY * stack_out()["share"]
MWH_DAY = BLOCK_DAY * 1e3 / PRICE                # MWh a day of one block


# ------------------------------------------------------------ A. the box
TREE = [  # item, count, price each k u, FIT each: failure rates of chapter 9
    ("fans and pumps", 1, 6.0, 15000.0), ("gate-driver boards", 48, 0.25, 187.5),
    ("control boards", 2, 1.2, 1500.0), ("power modules", 96, 0.9, 100.0),
    ("auxiliary supplies", 2, 0.6, 3000.0), ("contactors and switches", 1, 9.0, 5000.0),
    ("sensors and insulation monitor", 24, 0.08, 200.0),
    ("link capacitors", 96, 0.06, 4000 / 96), ("filter", 1, 18.0, 0.0),
    ("busbars and cold plates", 8, 0.7, 0.0), ("enclosure and cables", 1, 12.0, 0.0)]


def tree() -> dict:
    cost = {n: c * p for n, c, p, _ in TREE}
    fit = {n: c * f for n, c, _, f in TREE}
    return dict(cost=cost, fit=fit, c=sum(cost.values()), f=sum(fit.values()))


def leg(phi_deg: float, m=0.95, v_dc=1000.0) -> dict:
    return pe.npc_leg_losses(l9.I_PK, m, phi_deg, v_dc, 3000.0, l9.DEV_NPC)


# ------------------------------------------------------------ B. heat path and life
@lru_cache(maxsize=None)
def damage(r_factor: float) -> tuple[float, float]:
    t = l9.thermal_year(r_factor)
    return float(np.median(t["swing"])), float(t["damage"])


def life(r_total: float) -> dict:
    """Junction temperature, median daily swing and years to wear-out of a T1 module
    whose junction-to-coolant resistance is r_total."""
    sw, d = damage(round(r_total / 0.060, 6))
    d0 = damage(1.0)[1]
    return dict(tj=T_COOL + P_MOD * r_total, swing=sw, dmg=d / d0, years=LIFE_OK * d0 / d)


def ageing(rate_per_1000: float) -> dict:
    """The interface resistance grows with the number of daily cycles."""
    d0, used = damage(1.0)[1], 0.0
    for y in range(YEARS):
        r = R_JC + R_HS + R_TIM * (1 + rate_per_1000 * 0.365 * (y + 0.5))
        used += damage(round(r / 0.060, 3))[1] / d0 / LIFE_OK
    r_end = R_TIM * (1 + rate_per_1000 * 0.365 * YEARS)
    return dict(used=used, r_end=r_end, tj_end=T_COOL + P_MOD * (R_JC + R_HS + r_end))


def plate(k_block: float) -> dict:
    """Four parallel plates, flow ~ 1/sqrt(k); film part of R_HS ~ flow^-0.8."""
    g = [1.0, 1.0, k_block ** -0.5, 1.0]
    q = 3.9 * g[2] / sum(g)
    f = q / 0.975
    r_hs = R_HS * f ** -0.8
    rise = Q_STACK / (3600 * q)
    return dict(q=q, f=f, rise=rise, r_hs=r_hs, others=3.9 * g[0] / sum(g),
                d_tj=P_MOD * (r_hs - R_HS) + (rise - Q_STACK / (3600 * .975)) / 6)


# ------------------------------------------------------------ E. the family of 48 modules
@lru_cache(maxsize=1)
def family(seed: int = 4409, n: int = 48, bad: int = 37, void: float = 0.55) -> dict:
    rng = np.random.default_rng(seed)
    p = P_MOD * rng.normal(1, 0.03, n)
    tim = R_TIM * rng.normal(1, 0.12, n)
    hs = R_HS * rng.normal(1, 0.05, n)
    tim[bad] = R_TIM / (1 - void)
    p[bad], hs[bad] = P_MOD, R_HS
    t = T_COOL + p * (R_JC + tim + hs)
    med = float(np.median(t))
    s = 1.4826 * float(np.median(np.abs(t - med)))
    z = (t - med) / s
    return dict(t=t, med=med, s=s, z=z, bad=bad + 1, hot=float(t[bad]),
                next=float(np.sort(t)[-2]))


def false_alarms(n=20000, seed=44) -> dict:
    """Share of sound machines (48 modules, no bad print) with a module above 3 or 4 spreads."""
    rng = np.random.default_rng(seed)
    t = T_COOL + P_MOD * rng.normal(1, .03, (n, 48)) * (
        R_JC + R_TIM * rng.normal(1, .12, (n, 48)) + R_HS * rng.normal(1, .05, (n, 48)))
    med = np.median(t, axis=1, keepdims=True)
    top = ((t - med) / (1.4826 * np.median(np.abs(t - med), axis=1, keepdims=True))).max(axis=1)
    return dict(over3=float((top > 3).mean()), over4=float((top > 4).mean()))


def rule_power(void: float, n=20000, seed=45, heavy=False) -> float:
    """Chance that the four-spread rule holds a machine: one module of 48 has `void` of the
    chip area without paste. heavy: Student t with 4 degrees instead of normal spreads."""
    rng = np.random.default_rng(seed)
    draw = (lambda: rng.standard_t(4, (n, 48)) / math.sqrt(2)) if heavy else (lambda: rng.normal(size=(n, 48)))
    p, tim, hs = P_MOD * (1 + .03 * draw()), R_TIM * (1 + .12 * draw()), R_HS * (1 + .05 * draw())
    tim[:, 0] /= 1 - void
    t = T_COOL + p * (R_JC + tim + hs)
    med = np.median(t, axis=1, keepdims=True)
    z = (t - med) / (1.4826 * np.median(np.abs(t - med), axis=1, keepdims=True))
    return float(((z[:, 0] if void else z.max(axis=1)) > 4).mean())


# ------------------------------------------------------------ F. settings
BASE = dict(firmware="4.2.1", s_max_kva=5500, p_max_kw=5000, q_mode="Q(V)",
            q_v_droop_pct=4.0, ramp_pct_s=10.0, frt="on", island_detect="on",
            f_trip_hz=[47.5, 51.5], v_trip_pu=[0.85, 1.15], dc_window_v=[933, 1300])


def machines() -> dict[str, dict]:
    out = {f"INV-{k:02d}": dict(BASE) for k in range(1, UNITS + 1)}
    out["INV-04"]["island_detect"] = "off"
    out["INV-09"]["firmware"] = "4.2.0"
    return out


def params(c: dict) -> dict:
    return {k: v for k, v in c.items() if k != "firmware"}


def rollout(rate=0.1, back=2.0, normal=0.49 / 365) -> dict:
    """One, three, six machines. A hidden fault trips an updated machine `rate`
    times a day; the rule stops the release at the first unexplained trip."""
    def seen(n, d):
        return 1 - math.exp(-rate * n * d)
    all_at_once = UNITS * rate * (1 / (UNITS * rate) + back)
    p1, p2 = seen(1, 14), seen(3, 14)
    one = 1 + rate * back                              # trips until rolled back
    three = 1 + 3 * rate * back
    staged = p1 * one + (1 - p1) * p2 * three + (1 - p1) * (1 - p2) * all_at_once
    return dict(all=all_at_once, p1=p1, p2=p2, both=1 - (1 - p1) * (1 - p2), staged=staged,
                p30=seen(1, 30), false14=1 - math.exp(-normal * 14),
                false_total=1 - math.exp(-normal * (14 + 3 * 14)),
                no_dip=math.exp(-6 / 365 * 14))


# ------------------------------------------------------------ G. simulated sequence
class Release11(cm.ConverterSim):
    """Teaching sequence 1.1. The array may reach 1500 V while the bridge blocks; the
    bridge may switch (SYNC, RUN) only inside 933 to 1300 V. A reset needs a voltage
    measured after the fault. Not software for a real machine."""
    VDC_MIN, VDC_MAX, VDC_RUN = 933.0, 1500.0, 1300.0
    measured = False                                   # a tick since the last fault?

    def event(self, ev: str, **kw) -> str:
        v = kw.get("v_dc", self.v_dc)
        if ev == "tick":
            self.v_dc, self.measured = v, True         # also in OFF and FAULT
            if self.state in ("SYNC", "RUN") and v > self.VDC_RUN:
                return self.event("fault", kind="DC overvoltage")
            if self.state in ("READY", "SYNC", "RUN") and v < self.VDC_MIN:
                return self._go("OFF", "DC link low")
        if ev == "fault":
            self.measured = False
        if ev == "reset" and not (self.measured and v <= self.VDC_MAX):
            return self.state                          # no fresh, safe measurement
        if ev == "grid_ok" and self.state == "READY" and self.v_dc > self.VDC_RUN:
            return self.state                          # wait: the array is still cold
        return super().event(ev, **kw)


class NoTimeout(Release11):
    PRECHARGE_MAX_S = float("inf")


class DeafStop(Release11):
    def event(self, ev, **kw):
        return self.state if ev == "stop" and self.state == "RUN" else super().event(ev, **kw)


class OneLimit(Release11):
    VDC_RUN = 1500.0


class EasyReset(Release11):
    def event(self, ev, **kw):
        return super().event(ev, **(dict(kw, cause_cleared=True) if ev == "reset" else kw))


class BlindSync(Release11):
    def event(self, ev, **kw):
        return self.state if ev == "fault" and self.state == "SYNC" else super().event(ev, **kw)


def tick(v, k=1):
    return [("tick", dict(v_dc=v))] * k


START = [("start", {})]
READY = START + tick(1000)
SYNC = READY + [("grid_ok", {})]
RUN = SYNC + [("synced", {})]
HOT = [("fault", dict(kind="overtemp"))]
STOP = [("stop", {})]
CASES = [
    ("normal start", RUN, "RUN"),
    ("precharge too slow", START + tick(300, 12), "FAULT"),
    ("precharge exactly 10 s", START + tick(300, 10), "PRECHARGE"),
    ("link exactly 933 V", START + tick(933), "READY"),
    ("link 932.9 V", START + tick(932.9), "PRECHARGE"),
    ("grid lost while running", RUN + [("grid_lost", {})], "FAULT"),
    ("no run before synchronism", READY + [("synced", {})], "READY"),
    ("reset, cause still there", HOT + tick(1000) + [("reset", {})], "FAULT"),
    ("reset, cause cleared", HOT + tick(1000) + [("reset", dict(cause_cleared=True))], "OFF"),
    ("above 1300 V while running", RUN + tick(1301), "FAULT"),
]
COLD = [
    ("cold morning, 1380 V, grid present", START + tick(1380) + [("grid_ok", {})], "READY"),
    ("same, array warmed to 1290 V",
     START + tick(1380) + tick(1290) + [("grid_ok", {}), ("synced", {})], "RUN"),
    ("above 1500 V before the start", START + tick(1501), "FAULT"),
]
MORE = [                                               # one for each pair not yet visited
    ("stop during precharge", START + tick(300) + STOP, "OFF"),
    ("stop when ready", READY + STOP, "OFF"), ("stop while synchronising", SYNC + STOP, "OFF"),
    ("stop while running", RUN + STOP, "OFF"),
    ("fault during precharge", START + tick(300) + HOT, "FAULT"),
    ("fault when ready", READY + HOT, "FAULT"),
    ("fault while synchronising", SYNC + HOT, "FAULT"),
    ("fault while running", RUN + HOT, "FAULT"),
    ("above 1500 V when ready", READY + tick(1501), "FAULT"),
    ("1400 V while synchronising", SYNC + tick(1400), "FAULT"),
    ("link lost when ready", READY + tick(900), "OFF"),
    ("link lost while synchronising", SYNC + tick(900), "OFF"),
    ("link lost while running", RUN + tick(0), "OFF"),
]
EDGE = [
    ("running at exactly 1300 V", RUN + tick(1300), "RUN"),
    ("running at exactly 933 V", RUN + tick(933), "RUN"),
    ("reset without a measurement", HOT + [("reset", dict(cause_cleared=True))], "FAULT"),
    ("reset with 1501 V on the link", HOT + tick(1501) + [("reset", dict(cause_cleared=True))], "FAULT"),
]


def play(cls, events) -> str:
    sim = cls()
    for ev, kw in events:
        sim.event(ev, **kw)
    return sim.state


def failing(cls, cases) -> list[str]:
    return [n for n, ev, want in cases if play(cls, ev) != want]


def pairs(sim) -> set:
    """(state, event) pairs a run went through; every device fault is one event."""
    named = {"start", "DC link charged", "DC overvoltage", "precharge timeout", "grid present",
             "in phase", "grid lost", "DC link low", "stop", "reset"}
    return {(a, why if why in named else "fault") for a, b, why in sim.log if a != b}


def transitions(cls=Release11) -> set:
    """Every (state, event) pair that changes the state, found by trying all events."""
    out = set()
    for st in ("OFF", "PRECHARGE", "READY", "SYNC", "RUN", "FAULT"):
        for ev in tick(300) + tick(1000) + tick(1501) + [("grid_ok", {}), ("synced", {}), ("grid_lost", {})] \
                + START + STOP + HOT + [("reset", dict(cause_cleared=True)), ("late", {})]:
            sim = cls(state=st, v_dc=1000.0)
            sim.measured = True
            if ev[0] == "late":
                sim.t_pre, ev = 99.0, tick(300)[0]
            sim.event(ev[0], **ev[1])
            out |= pairs(sim)
    return out


def visited(cases) -> set:
    seen = set()
    for _, events, _ in cases:
        sim = Release11()
        for ev, kw in events:
            sim.event(ev, **kw)
        seen |= pairs(sim)
    return seen


def ramp_test(step=4.0, starts=(900.0, 902.0, 1000.0, 1002.0)) -> dict:
    """Share of the available energy taken while the sun rises from 300 to 1000 W/m2
    in 100 s, one move a second, from several starting voltages and directions."""
    g = np.r_[np.full(60, 300.0), 300 + 7.0 * np.arange(1, 101)]
    curves = [mppt.PVM_550.at(float(x), 45.0, 26) for x in g]
    avail = np.array([c.mpp()[1] for c in curves])
    out = {}
    for name in ("perturb and observe", "perturb, hold, compare"):
        res = []
        for v0 in starts:
            for sgn in (1.0, -1.0):
                tr = (mppt.PerturbObserve if name.endswith("observe") else lab_d.DriftFreePO)(v0, step)
                tr.direction = sgn
                v, got = v0, []
                for c in curves:
                    v = min(max(v, 0.0), c.voc)
                    i = float(c.i(v))
                    got.append(v * i)
                    v = tr.update(v, i)
                res.append(sum(got[60:]) / avail[60:].sum())
        out[name] = res
    return out


# ------------------------------------------------------------ H. money and spares
def bad_print_cost(years: float, fault_days=5.0, crew=5.0, module=0.9) -> dict:
    field = module + crew + fault_days * STACK_DAY
    return dict(field=field, pv=field / (1 + RATE) ** years)


def expected_cost(life_years: float, shape=4.0) -> float:
    """Present value of not repairing when the failure year is uncertain: Weibull with
    63 % failed at life_years; no cost if the module outlives the plant."""
    y = (np.arange(YEARS * 100) + .5) / 100
    pdf = stats.weibull_min.pdf(y, shape, scale=life_years)
    return float((pdf * bad_print_cost(1)["field"] / (1 + RATE) ** y).sum() / 100)


def poisson_le(k: int, mu: float) -> float:
    return float(stats.poisson.cdf(k, mu))


def fan_case(fans: int, t_air: float, derate: bool = True) -> dict:
    s = float(pe.derating(np.array([t_air]), 1200.0)[0]) if derate else 1.0
    loss = l9.budget(s=5.5e6 * s, p=5.0e6 * s)
    ua = l9.budget()["total"] / 1e4 * (fans / 4) ** 0.6           # 10 K at full load
    cool = t_air + loss["total"] / 1e3 / ua
    return dict(s=s, loss=loss["total"] / 1e3, cool=cool, tj=cool + loss["t1"] / 2 * .060)


def main() -> None:
    OUT.append("A. the box")
    t = tree()
    say("tree", cost=t["c"], fit=t["f"], rate=t["f"] * 8760e-9)
    for n in t["cost"]:
        say("  " + n, cost=t["cost"][n], cost_pct=100 * t["cost"][n] / t["c"],
            fit=t["fit"][n], fit_pct=100 * t["fit"][n] / t["f"])
    ph = math.degrees(math.acos(0.909))
    a = leg(ph)
    say("leg solar", **a)
    tot = sum(a.values())
    say("leg totals", leg=tot, stack=3 * tot, mean6=tot / 6, t1=a["T1"], ratio=a["T1"] / (tot / 6))
    i5 = 5e6 / 4 / (math.sqrt(3) * 600) * math.sqrt(2)
    for nm, deg in (("battery out", 0.0), ("battery in", 180.0)):
        x = pe.npc_leg_losses(i5, 0.95, deg, 1000.0, 3000.0, l9.DEV_NPC)
        say(nm, i_pk=i5, outer=x["T1"] + x["D1"], inner=x["T2"] + x["D2"], clamp=x["D5"], leg=sum(x.values()),
            t1=x["T1"], d1=x["D1"], t2=x["T2"], d2=x["D2"])
    for v in (1331., 1450.):
        for nm, deg in (("out", 0.0), ("in", 180.0)):
            x = pe.npc_leg_losses(i5, 0.95 * 1000 / v, deg, v, 3000.0, l9.DEV_NPC)
            say(f"battery {nm} at {v:.0f} V", outer=x["T1"] + x["D1"], inner=x["T2"] + x["D2"], clamp=x["D5"])
        say(f"battery switching voltage {v:.0f}", v=v / 2 + 300)
    say("cycles a year", solar=365, battery=730)
    say("one stack out", **stack_out(), ku_day=STACK_DAY, mwh_day=STACK_DAY * 1e3 / PRICE)
    OUT.append("B. heat")
    say("print", formula=cm.tim_r(100, .8, 78), share=R_TIM / .060, layers=[P_MOD * r for r in (R_JC, R_TIM, R_HS)])
    for name, r in (("sound", R_TIM), ("double", 2 * R_TIM), ("25 % bare", R_TIM / .75),
                    ("55 % bare", R_TIM / .45), ("half", R_TIM / 2)):
        say("print " + name, r=r, **life(R_JC + R_HS + r))
    for s in (0.03, 0.06, 0.09):
        sh = cm.shares([1 - s / 2, 1 + s / 2])
        c = leg(ph)["T1"]
        k = a["T1"] - pe.npc_leg_losses(l9.I_PK, .95, ph, 1000., 3000., dict(l9.DEV_NPC, e_on_off=0, e_rr=0))["T1"]
        hot = (c - k) / 2 * (2 * sh[0]) + k / 2 * (2 * sh[0])
        say(f"pair {s:.0%}", share=sh[0], w=hot, dt=(hot - P_MOD) * .060, cond=c - k, sw=k)
    for k in (1.0, 2.0, 4.0):
        say(f"plate {k:.0f}", **plate(k))
    csv("ch44-r-life.csv", "bare,years", [(b, round(life(R_JC + R_HS + R_TIM / (1 - b / 100))["years"], 2))
                                          for b in range(0, 61, 5)])
    say("swapped hoses", rise=Q_STACK / 3600 / .975, d=Q_STACK / 3600 / .975 / 2)
    sw = life(.060 + (Q_STACK / 3600 / .975 / 2) / P_MOD)
    say("swapped life", **sw)
    say("ageing paste", **ageing(.03))
    say("ageing pad", **ageing(.005))
    OUT.append("C. margins")
    cp = examples_b.caps()
    say("caps", per_half=12, each_mf=2.0, even=711 / 12, worst=801 / 12, **cp)
    say("cap voltage", at1500=750 / 900, at1151=575.5 / 900, old=1300 / 1300,
        life_ratio=(575.5 / 750) ** -7)
    say("cap energy", stack15=.5 * .012 * 1500 ** 2, half=.5 * .024 * 750 ** 2,
        inv=.5 * .048 * 1500 ** 2, one=.5 * .002 * 750 ** 2)
    ov = examples_t.overshoot()
    say("overshoot", **ov, l_cross=(960 - 650) / 5e9 * 1e9, normal=float(stats.norm.sf((62 - 60) / 3)))
    for g in (1.0, .9, .8):
        l = 35 + 25 * g
        say(f"gap {g}", loop=l, v=650 + l * 5, over=float(stats.norm.sf((62 - l) / 3)))
    for nm, mm, coated in (("DC+ to DC-", 9., False), ("DC+ to DC- coated", 9., True),
                           ("gate to control", 14., True), ("DC+ to plate", 6., True)):
        need = 1.3 * (5. if coated else 12.5)
        say("creepage " + nm, need=need, has=mm, ok=mm >= need)
    say("coating", board=1 - .998 ** 40, s5=1 - (.998 ** 40) ** 5, s20=1 - (.998 ** 40) ** 20,
        boards=480, bare=480 * (1 - .998 ** 40))
    for nm, d, ct in src.PARTS:
        e20, e40 = (cm.solder_strain(d, ct, x, .1) for x in (20, 40))
        say("solder " + nm, strain20=100 * e20, n20=cm.cycles_to_failure(e20), n40=cm.cycles_to_failure(e40))
    say("solder need", cycles=25 * 365, exponent=1 / .442, factor=2 ** (1 / .442))
    say("solder test", accel=5 ** (1 / .442), cycles=9125 / 5 ** (1 / .442))
    st = [(3., .15), (.3, .33), (.5, .2), (2., .2)]
    n0, wc = sum(x for x, _ in st), sum(x * (1 + y) for x, y in st)
    rss = n0 + math.sqrt(sum((x * y) ** 2 for x, y in st))
    say("desat", nominal=n0, worst=wc, rss=rss, terms=[x * y for x, y in st])
    say("heater", w=120 * 1.74, warm=1.74)
    say("joint", w100=1323 ** 2 * 5e-6, w25=1323 ** 2 * 10e-6)
    OUT.append("D. factory")
    esc = cm.escapes(src.LINE["defects_ppm"], src.LINE["detect"])
    say("line", into=sum(src.LINE["defects_ppm"].values()), out=sum(esc.values()), boards=500,
        per_plant=500e-6 * sum(esc.values()), **{k.replace(" ", "_"): v for k, v in esc.items()})
    say("line in", per_plant=500e-6 * 1750)
    noict = {k: v for k, v in src.LINE["detect"].items() if k != "in-circuit test"}
    say("line without in-circuit", out=sum(cm.escapes(src.LINE["defects_ppm"], noict).values()))
    noopt = {k: v for k, v in src.LINE["detect"].items() if k != "optical inspection"}
    say("line without optical", out=sum(cm.escapes(src.LINE["defects_ppm"], noopt).values()))
    say("access 60 %", ict=.6 * .97, opens=500 * .5 * .5 * .3 * .4 * (1 - .6 * .97))
    say("access 100 %", ict=.97, opens=500 * .5 * .5 * .3 * .4 * .03)
    area, um, rho = 266.0, 100.0, 2.5
    g0 = area * um * 1e-4 * rho
    say("paste", target=g0, lo=.9 * g0, hi=1.1 * g0, readings=(6.6, 6.8, 6.4, 7.9, 6.7, 5.5))
    say("lot", inverters=[k for k, v in src.GENEALOGY.items() if "L2212" in v], modules=3 * 96)
    say("torque", n40=1 - math.comb(398, 40) / math.comb(400, 40), n100=1 - math.comb(398, 100) / math.comb(400, 100),
        n90=next(n for n in range(1, 400) if 1 - math.comb(398, n) / math.comb(400, n) >= .9), marks=.95 ** 2)
    OUT.append("E. tests")
    f = family()
    say("family", median=f["med"], s=f["s"], hot=f["hot"], next=f["next"], z=float(f["z"][37]),
        z_next=float(np.sort(f["z"])[-2]), accept=T_LIMIT - U_T, limit_z=f["med"] + 4 * f["s"])
    csv("ch44-r-family.csv", "pos,t", [(k + 1, round(float(x), 2)) for k, x in enumerate(f["t"])])
    say("sound machines", **false_alarms(), ten=1 - (1 - false_alarms()["over4"]) ** 10,
        heavy=rule_power(0, heavy=True))
    for x in (.25, .30, .40, .50, .55):
        say(f"rule catches {x:.0%} bare", p=rule_power(x))
    say("cool day", hot=f["hot"] - 15, med=f["med"] - 15)
    exc, tau, noise = f["hot"] - f["med"], 12.0, 0.5
    rows = []
    for m in (1, 2, 3, 5, 10, 20, 30, 60):
        s = 1 - math.exp(-m / tau)
        z = exc * s / math.hypot(f["s"] * s, noise)
        rows.append((m, round(z, 2)))
        say(f"run {m} min", share=s, z=z, left=(1 - s) * 29.6)
    fine = [(m / 4, exc * (1 - math.exp(-m / 48)) / math.hypot(f["s"] * (1 - math.exp(-m / 48)), noise),
             29.6 * math.exp(-m / 48)) for m in range(1, 241)]
    csv("ch44-r-run.csv", "min,z,left", [(x, round(y, 3), round(w_, 3)) for x, y, w_ in fine])
    say("run crossing", z4=next(x for x, y, _ in fine if y >= 4))
    say("bench", pairs=5, h=12, days=60 / 16, rerun=12 / 16)
    say("holdup", ms=1e3 * 1.5e-3 * (380 ** 2 - 250 ** 2) / 1200, need_mf=1e3 * 1200 * .15 / (380 ** 2 - 250 ** 2))
    for nm, tc, eps in (("good painted", 55, .9), ("hot bare", 90, .1), ("hot painted", 90, .9), ("good bare", 55, .1)):
        say("camera " + nm, shows=examples_t.apparent(tc, eps))
    pts = [.97, .98, 1., 1.02, 1.03]
    qv = lambda v, d=.04, g=1.: float(np.clip(-(v * g - 1) / d, -1, 1))
    for nm, kw in (("released", {}), ("droop 5 %", dict(d=.05)), ("reading +1 %", dict(g=1.01))):
        q = [qv(v, **kw) for v in pts]
        say("qv " + nm, q=[round(x, 3) for x in q], fails=sum(abs(x - qv(v)) > .05 for x, v in zip(q, pts)))
    csv("ch44-r-qv.csv", "v,rel,slope,shift", [(v, round(qv(v), 4), round(qv(v, d=.05), 4), round(qv(v, g=1.01), 4))
                                               for v in np.round(np.arange(.94, 1.0601, .0025), 4)])
    for sd in (.1, .3):
        dc = 2 * sd / 100 * 3000
        say(f"offset {sd} %", dc=dc, over=float(2 * stats.norm.sf(26.46 / dc)), limit=.005 * 5292)
    for k in (4, 3, 2):
        for ta, der in ((35., False), (45., False), (45., True)):
            say(f"fans {k} air {ta:.0f} derate {der}", **fan_case(k, ta, der))
    say("efficiency", direct=math.sqrt(2) * .001 * 5000, pair=math.hypot(.005, .03) * l9.budget()["total"] / 1e3, loss=l9.budget()["total"] / 1e3,
        eta=l9.budget()["eta"], flow=l9.budget()["flow"])
    OUT.append("F. versions")
    can = examples_t.canonical

    def mark(c):
        return cm.fingerprint(can(params(c)))
    ms = machines()
    for k, c in ms.items():
        say(k, firmware=c["firmware"], params=mark(c), same=mark(c) == mark(BASE))
    say("same value written 4 and 4.0", raw=(cm.fingerprint(params(BASE)), cm.fingerprint(dict(params(BASE), q_v_droop_pct=4))),
        canon=(mark(BASE), mark(dict(BASE, q_v_droop_pct=4))))
    auth = dict(BASE, q_v_droop_pct=5.0, ramp_pct_s=8.0)
    say("site", authorised=mark(auth), read=mark(dict(auth, island_detect="off")), one_digit=mark(dict(BASE, q_v_droop_pct=4.1)))
    say("chance same", hex4=1 / 16 ** 4, hex16=1 / 2 ** 64)
    say("rollout", **rollout())
    say("demonstration", n=math.ceil(math.log(.1) / math.log(.9)))
    OUT.append("G. simulations")
    say("old limits", first=play(cm.ConverterSim, COLD[1][1]), new=play(Release11, COLD[1][1]),
        old_cases=all(r[3] for r in lab_d.run_cases(cm.ConverterSim)))
    say("array", voc25=26 * 49.9, voc_m15=26 * 49.9 * (1 + .0027 * 40), warm=(1 - 1300 / 1380) / .0027)
    say("release 1.1", ten=failing(Release11, CASES), cold=failing(Release11, COLD), more=failing(Release11, MORE + EDGE),
        old=failing(cm.ConverterSim, CASES + COLD + MORE + EDGE))
    for c in (NoTimeout, DeafStop, OneLimit, EasyReset, BlindSync):
        say("planted " + c.__name__, ten=failing(c, CASES), cold=failing(c, COLD), more=failing(c, MORE), edge=failing(c, EDGE))
    tr = transitions()
    say("transitions", all=len(tr), ten=len(tr & visited(CASES)), cold=len(tr & visited(CASES + COLD)),
        full=len(tr & visited(CASES + COLD + MORE)), missing=sorted(tr - visited(CASES + COLD)))
    r = ramp_test()
    for k, v in r.items():
        say("ramp " + k, lo=min(v), hi=max(v), all=[round(float(x), 4) for x in v])
    for st in (1.0, 4.0, 16.0):
        g = mppt.PVM_550.at(1000.0, 45.0, 26)
        for nm, tr in (("po", mppt.PerturbObserve), ("hc", lab_d.DriftFreePO)):
            v0 = g.mpp()[0]
            t_, v_, e_ = tr(v0, st), v0, []
            for _ in range(240):
                i_ = float(g.i(v_))
                e_.append(v_ * i_)
                v_ = t_.update(v_, i_)
            rr = ramp_test(st)["perturb and observe" if nm == "po" else "perturb, hold, compare"]
            say(f"step {st:.0f} V {nm}", steady=float(np.mean(e_[60:]) / g.mpp()[1]), lo=min(rr), hi=max(rr))
    csv("ch44-r-ramp.csv", "k,po,hc", [(i + 1, round(100 * x, 2), round(100 * y, 2)) for i, (x, y) in enumerate(zip(*r.values()))])
    OUT.append("H. shipping")
    left, step = dict(src.LINE["defects_ppm"]), []
    for nm, finds in src.LINE["detect"].items():
        left = {k: v * (1 - finds.get(k, 0)) for k, v in left.items()}
        step.append((nm, round(sum(left.values()), 1)))
    say("line after each station", steps=step)
    bad = life(R_JC + R_HS + R_TIM / .45)
    c = bad_print_cost(bad["years"])
    say("bad print", years=bad["years"], rework=0.4 + 0.9, **c)
    say("if the year is uncertain", **{f"y{y:.4g}": expected_cost(y) for y in (17.3, 21., 30., 37.)},
        breakeven=next(y / 10 for y in range(170, 500) if expected_cost(y / 10) < 1.3),
        last_year=max(y for y in range(1, 60) if bad_print_cost(y)["pv"] > 1.3))
    say("four alike", field=4 * c["field"], pv=4 * c["pv"])
    lam = {k: UNITS * v * 8760e-9 for k, v in t["fit"].items() if v}
    for k, v in lam.items():
        say("fleet " + k, a_year=v)
    mu = lam["power modules"] * 12 / 52
    say("module stock", mu=mu, k0=poisson_le(0, mu), k1=poisson_le(1, mu), k2=poisson_le(2, mu),
        wait0=lam["power modules"] * 84 * STACK_DAY, ch39_rate=60 * .08)
    for nm, key, days, mwh in (("module", "power modules", 84, STACK_DAY), ("gate driver", "gate-driver boards", 42, STACK_DAY),
                               ("supply", "auxiliary supplies", 42, BLOCK_DAY)):
        say("no spare " + nm, mwh_a_year=lam[key] * days * mwh * 1e3 / PRICE, ku=lam[key] * days * mwh)
    say("lot arrives weak", modules=int(.03 * 288))
    swap = 72 / 24 - 8 / 24
    n_mod, n_all = lam["power modules"], sum(lam[k] for k in ("power modules", "gate-driver boards", "link capacitors"))
    stack = 24 * .9 + 12 * .25 + 24 * .06 + .8 + .6
    say("spare stack", cost=stack, saved_each=swap * STACK_DAY, pv_modules=n_mod * swap * STACK_DAY * annuity(),
        pv_all=n_all * swap * STACK_DAY * annuity(), n_all=n_all, annuity=annuity())
    exp = 56400e-9 * 8760 * UNITS * 2
    say("claim", expected=exp, seen=14, lo=stats.chi2.ppf(.05, 28) / 2 / 175200 * 1e9,
        hi=stats.chi2.ppf(.95, 30) / 2 / 175200 * 1e9, p=float(stats.poisson.sf(13, exp)))
    tau_s = 50e3 * .012
    say("stored", t50=tau_s * math.log(1500 / 50), v5min=1500 * math.exp(-300 / tau_s),
        e5min=.5 * .012 * (1500 * math.exp(-300 / tau_s)) ** 2)
    EXPECTED.joinpath("lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
    print("\n".join(OUT))
