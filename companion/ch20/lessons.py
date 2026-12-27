"""Chapter 20 (rewrite of 2026-12): the numbers of the lessons that the
first-draft programs do not give, and the data of the new figures.

    python -m companion.ch20.lessons

Writes expected/lessons.txt and diagrams/data/ch20-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch20 import (examples_a as ea, examples_b as eb, examples_e as ee,
                            examples_g as eg, examples_h as eh, examples_k as ek,
                            lab_d, lab_e, sources as src)
from companion.ch20.common import csv, emit
from plantp import control as ct

L = src.LIMITS
ETA = L["eta"]
OUT: list[str] = []


def say(name: str, **kw) -> None:
    line = f"{name}:"
    for k, v in kw.items():
        item = f" {k}={v:.4g}" if isinstance(v, float) else f" {k}={v}"
        if len(line) + len(item) > 76:
            OUT.append(line)
            line = "   "
        line += item
    OUT.append(line)


def base():
    act = np.clip(src.poc_actual(), 0, None)
    fc = np.clip(src.poc_forecast(24), 0, None)
    return act, fc, eb.caps(), src.prices()


# ------------------------------------------------------------ loop
def zeta(kp, ki, tau):
    return math.sqrt(ki / tau), (1 + kp) / (2 * math.sqrt(tau * ki))


def delay_limit(kp, ki, tau):
    """Delay (s) at which the loop just stops being stable: phase margin
    over crossover frequency of (kp s + ki) / (s (tau s + 1))."""
    b = 1 - kp * kp
    w2 = (-b + math.sqrt(b * b + 4 * tau * tau * ki * ki)) / (2 * tau * tau)
    w = math.sqrt(w2)
    phase = -math.pi / 2 + math.atan(kp * w / ki) - math.atan(tau * w)
    return w, (math.pi + phase) / w


# [start: cloud]
def cloud_loop(anti_windup: bool, t_cloud=30.0, dt=0.01, t_end=300.0,
               kp=1.5, ki=0.8, tau=2.0):
    """Set point 100 MW; until t_cloud only 60 MW are available, then
    106 MW. The command cannot make the plant pass what is available."""
    y, integ = 60.0, 100.0 / ki
    ys = []
    for k in range(int(t_end / dt)):
        avail = 60.0 if k * dt < t_cloud else 106.0
        e = 100.0 - y
        u = kp * e + ki * integ
        held = u > avail
        if not (anti_windup and held and e > 0):
            integ += e * dt
        y += dt * (min(u, avail) - y) / tau
        ys.append(y)
    return np.array(ys)
# [end: cloud]


def loop_part() -> None:
    for n, (kp, ki) in {"slow": (.5, .2), "tuned": (1.5, .8), "strong": (6., 8.)}.items():
        w, z = zeta(kp, ki, 2.0)
        wc, dmax = delay_limit(kp, ki, 2.0)
        say(f"loop {n}", wn=w, zeta=z, crossover=wc, delay_limit_s=dmax)
    say("tuned gains on the slower plant 2.6 s", zeta=zeta(1.5, .8, 2.6)[1])
    for tau, d in ((2.0, 0.35), (2.6, 0.35), (2.6, 0.5), (2.0, 0.3), (2.0, 0.5)):
        y = ea.delayed_loop(1.5, .8, tau, d)
        say(f"tuned loop, tau {tau} delay {d}", over_pct=max(0., (y.max() - 1) * 100))
    a, b = cloud_loop(False), cloud_loop(True)
    t = np.arange(a.size) * .01
    for n, y in (("no anti-windup", a), ("anti-windup", b)):
        say(f"cloud passes, {n}", peak=float(y.max()),
            s_above_100p5=float((y > 100.5).sum() * .01),
            mwh_above_100=float(np.clip(y - 100, 0, None).sum() * .01 / 3600))
    csv("ch20-r-cloud.csv", "t,none,aw",
        [(f"{t[i]:.1f}", f"{a[i]:.3f}", f"{b[i]:.3f}") for i in range(0, a.size, 50)])
    ys = {n: ct.pi_response(kp, ki, 2., .01, 2500)[0]
          for n, (kp, ki) in {"s": (.5, .2), "t": (1.5, .8), "a": (6., 8.)}.items()}
    csv("ch20-r-pi.csv", "t,slow,tuned,strong",
        [(f"{(i + 1) * .01:.2f}", *(f"{ys[n][i]:.4f}" for n in "sta"))
         for i in range(0, 2000, 10)])
    ds = {d: ea.delayed_loop(1.5, .8, 2., d) for d in (0., .5, 1.)}
    csv("ch20-r-delay.csv", "t,d0,d5,d10",
        [(f"{(i + 1) * .05:.2f}", *(f"{ds[d][i]:.4f}" for d in ds)) for i in range(0, 500, 2)])


# ------------------------------------------------------------ ramp
# [start: edge]
def edge(dp_mw: float, seconds: float, limit: float):
    """Straight cloud edge: power falls dp_mw in `seconds`; export may
    fall only `limit` MW a minute. Battery power (MW) and energy (MWh)."""
    rate = dp_mw / (seconds / 60)
    if limit >= rate:
        return rate, 0.0, 0.0
    return (rate, dp_mw * (1 - limit / rate),
            0.5 * dp_mw ** 2 * (1 / limit - 1 / rate) / 60)
# [end: edge]


def ramp_part() -> None:
    for lim in (10., 5., 2.):
        r, p, e = edge(30., 84., lim)
        say(f"cloud edge 30 MW in 84 s, limit {lim:.0f}", rate=r, bat_mw=p, bat_mwh=e)
    r, p, e = edge(40., 84., 10.)
    say("edge 40 MW, limit 10", rate=r, bat_mw=p, bat_mwh=e)
    say("limit that a 20 MW battery can hold, 30 MW edge",
        limit=30 / 1.4 * (1 - 20 / 30))
    rows = []
    for k in range(0, 421, 6):
        m = k / 60
        pv = 45 - 30 * min(max(m - 1, 0) / 1.4, 1)
        ex = 45 - min(10 * max(m - 1, 0), 30)
        rows.append((f"{m:.2f}", f"{pv:.2f}", f"{ex:.2f}"))
    csv("ch20-r-ramp.csv", "m,pv,ex", rows)


# ------------------------------------------------------------ reactive
def q_loss(p, q):
    """Reactive power used inside the plant (story values: 10.9 in the main
    transformers and 5.1 below them at 100 MW, pf 0.95)."""
    s2 = p * p + q * q
    return .12 * s2 / 126 + .38, .06 * s2 / 121 - .35


def q_poc(p, unit_q, s=5.5, n=22, extra=0.0):
    """Largest Q at the POC: units' Q less what the plant uses."""
    total = n * unit_q + extra
    lo, hi = -60., 120.
    for _ in range(60):
        q = (lo + hi) / 2
        if q + sum(q_loss(p, q)) < total:
            lo = q
        else:
            hi = q
    return lo


def reactive_part() -> None:
    q = 100 * math.tan(math.acos(.95))
    m, u = q_loss(100, q)
    say("100 MW pf 0.95", q=q, main=m, below=u, units=q + m + u,
        each=(q + m + u) / 22, limit=float(ct.q_limit(100 / 22, 5.5, 1.)))
    rows = []
    for p in range(0, 111, 5):
        c = float(ct.q_limit(p / 22, 5.5, 1.))
        f = float(ct.q_limit(p / 22, 5.5, .33))
        rows.append((p, f"{q_poc(p, c):.2f}", f"{q_poc(p, f):.2f}",
                     f"{q_poc(p, f, extra=20.):.2f}",
                     f"{min(p, 100) * math.tan(math.acos(.95)):.2f}"))
        if p in (0, 60, 80, 85, 90, 100, 110):
            say(f"Q at POC, {p} MW", circle=q_poc(p, c), share33=q_poc(p, f),
                share33_bat=q_poc(p, f, extra=20.), asked=p * .3287)
    csv("ch20-r-pq.csv", "p,circle,share,bat,asked", rows)
    p = np.arange(60, 100, .1)
    gap = [q_poc(x, float(ct.q_limit(x / 22, 5.5, .33))) - .3287 * x for x in p]
    say("share cap meets the request up to", mw=float(p[np.argmax(np.array(gap) < 0)]))
    for pr, pb, ask in ((100, 0, 30), (100, 20, 30)):
        x = (pr - pb) / 22
        w, v = 12 * float(ct.q_limit(x, 5.5, .33)), 10 * float(ct.q_limit(x, 5.5, .33))
        b = 4 * float(ct.q_limit(pb / 4, 5., 1.))
        k = ask / (w + v + b)
        say(f"share {ask} Mvar at {pr} MW, battery {pb}", capW=w, capPV=v, capB=b,
            use=k, W=k * w, PV=k * v, B=k * b)


def volt_part() -> None:
    for s, xr in ((900, 6), (1000, 10), (1500, 8), (300, 5), (300, 2)):
        z = 100 / s
        x, r = z * xr / math.hypot(1, xr), z / math.hypot(1, xr)
        say(f"grid {s} MVA, X/R {xr}", r=r, x=x, dv_100mw_pct=r * 100,
            dv_33mvar_pct=x * 33, q_cancel=-100 / xr, loop=x * .33 / .04,
            factor=1 / (1 + x * .33 / .04))


# ------------------------------------------------------------ energy
def room_part() -> None:
    say("service floor 5 MW 1 h", mwh=lab_e.floor_mwh(5, 1), top=36 - 5 * ETA)
    for e in (4, 10, 20, 30, 36):
        for h in (1., .25):
            u, d = ct.soc_room(e, 4., 36., ETA, h)
            say(f"rooms at {e} MWh, {h} h", up=min(u, 20.), down=min(d, 20.))


def island_part() -> None:
    fl = lab_e.floor_mwh(5, 1)
    for kw in (87, 123, 170, 300, 765):
        for n, e in (("bottom", 4.), ("service floor", fl), ("full", 36.)):
            say(f"island {kw} kW from {n}", h=(e - 4) * ETA / (kw / 1000))
        say(f"energy for 24 h of {kw} kW", mwh=kw * .024 / ETA,
            floor=4 + kw * .024 / ETA)
    hold = 2 * .045 + 22 * .006 + 4 * .005 + .03 + .300
    say("black start hold", mw=hold, mwh4=hold * 4, share_pct=hold * 4 / ETA / 32 * 100)


# [start: floor_year]
def floor_year(floor_all: float, reserve: bool):
    """A year of day-ahead plans with an energy floor kept in every hour
    (island) and, if asked, REQ-S01 on top of it from 18 to 22 h."""
    act, fc, cap, price = base()
    add = 5.0 / ETA if reserve else 0.0
    e0 = float(np.ceil(floor_all))
    c = ct.Controller(e=e0)
    val, soc = 0.0, np.zeros(8760)
    for d in range(365):
        h = slice(24 * d, 24 * d + 24)
        fl = np.full(24, e0)
        room = np.clip(cap[h] - fc[h], 0, None)
        if reserve:
            fl[18:22] = floor_all + add
            room[18:22] = np.minimum(room[18:22], 15.0)
        v, _, plan = ct.dp_schedule(price[h], np.minimum(fc[h], 20.0), room, 20.0,
                                    4.0, 36.0, round(c.e), ETA, wear=10.0,
                                    floor=fl,
                                    e_end=e0)
        if not np.isfinite(v):
            plan = np.zeros(24)
        for k in range(24):
            t = 24 * d + k
            soc[t] = c.e
            c.e_min = floor_all if floor_all > 4 else 4.0
            c.reserve_up = 5.0 if reserve and 18 <= k < 22 else 0.0
            r = c.step(t, act[t], plan[k], cap[t], True)
            val += r["export"] * price[t]
    return val, soc, len(c.alarms)
# [end: floor_year]


def floor_part() -> None:
    v0, s0, _ = floor_year(4.0, False)
    for f, r in ((4.0, True),):
        v, s, n = floor_year(f, r)
        say(f"floor {f:.2f} MWh, reserve {r}", cost_ku=(v0 - v) / 1000,
            min_soc=float(s.min()), alarms=n)
    h = (s0 - 4) * ETA / .3
    say("no island floor: share of hours that carry 300 kW", h24=float((h >= 24).mean()),
        zero=float((h < .5).mean()), h24_87=float(((s0 - 4) * ETA / .087 >= 24).mean()))


# ------------------------------------------------------------ plans
def plan_part() -> None:
    act, fc, cap, price = base()
    say("price levels", low=float(price.min()), high=float(price.max()),
        **{f"h{k}": float(price[k::24].mean()) for k in (3, 12, 19)})
    say("battery value, revenue without", ku=float((np.minimum(act, cap) * price).sum() / 1e3))
    d = lab_d.the_day()
    h = slice(24 * d, 24 * d + 24)
    say("the day", day=d + 1, curt_without=float(np.clip(act[h] - cap[h], 0, None).sum()),
        value_without=float((np.minimum(act[h], cap[h]) * price[h]).sum() / 1e3))
    lim, sch = np.clip(act, 0, 100), np.clip(src.poc_forecast(4), 0, 100)
    e, out = 20.0, lim.copy()
    for t in range(8760):
        dev = lim[t] - sch[t]
        if dev < 0:
            q = min(-dev, 20., (e - 4) * ETA)
            e -= q / ETA
            out[t] += q
        else:
            q = min(dev, 20., (36 - e) / ETA)
            e += q * ETA
            out[t] -= q
    pen = [ct.imbalance(sch, x, 30., 10.) / 1e3 for x in (lim, out)]
    say("battery on deviations", pen0=pen[0], pen1=pen[1], saved=pen[0] - pen[1],
        energy_value=float(((out - lim) * price).sum() / 1e3),
        lost_mwh=float((lim - out).sum()))


def reserve_part() -> None:
    act = np.clip(src.poc_actual(), 0, 100)
    short = np.clip(src.poc_forecast(4), 0, 100) - act
    e4 = np.array([short[k:k + 4].clip(0).sum() for k in range(18, 8760, 24)])
    for n, m in (("train", slice(0, 243)), ("test", slice(243, None))):
        say(f"evening shortfall {n}", p50=float(np.median(e4[m])),
            p95=float(np.percentile(e4[m], 95)),
            cover=float((e4[m] <= 32 * ETA).mean()))


def service_part() -> None:
    act, _, cap, _ = base()
    w = np.array([18 <= t % 24 < 22 for t in range(8760)])
    say("REQ-S01 window: largest output and least export room",
        out=float(act[w].max()), room_after_15=float((cap[w] - act[w]).min() - 15),
        hours=int(w.sum()))
    r = lab_e.run_year("controller")
    p = lab_e.run_year("plan")
    n = lab_e.run_year("none")["alarms"]
    say("alarms", none=n, controller=r["alarms"], plan=p["alarms"],
        per_day=r["alarms"] / 365, plan_per_week=p["alarms"] / 52)
    from collections import Counter
    a, b = (Counter(t % 24 for t, _ in x["alarm_list"]) for x in (r, p))
    csv("ch20-r-alarms.csv", "h,ctrl,plan", [(k, a[k], b[k]) for k in range(24)])


# [start: gaps]
def refused(mode: str) -> np.ndarray:
    """Size (MW) of every refusal: what the plan asked less what the
    controller did, with the hour of the day."""
    step, log = ct.Controller.step, []

    def spy(self, hour, plant, req, cap, ok):
        n = len(self.alarms)
        r = step(self, hour, plant, req, cap, ok)
        if len(self.alarms) > n:
            log.append((hour % 24, req, abs(req) - r["charge"] - r["discharge"]))
        return r
    ct.Controller.step = spy
    try:
        lab_e.run_year(mode)
    finally:
        ct.Controller.step = step
    return np.array(log, float)
# [end: gaps]


def refusal_part() -> None:
    for m in ("none", "controller", "plan"):
        g = refused(m)
        ch, di = g[g[:, 1] < 0], g[g[:, 1] > 0]
        say(f"refusals {m}", all=len(g), charge=len(ch), discharge=len(di),
            charge_median=float(np.median(ch[:, 2])),
            discharge_median=float(np.median(di[:, 2])),
            above_1mw=int((g[:, 2] >= 1).sum()),
            charge_below_1mw=int((ch[:, 2] < 1).sum()))


def event_part() -> None:
    t = np.arange(0, 1200, .1)
    f = ek.freq_profile(t)
    csv("ch20-r-freq.csv", "t,f,p20,p5",
        [(f"{t[k]:.1f}", f"{f[k]:.4f}",
          *(f"{min(float(ct.droop_power(f[k] - 50, 110., .04, .02)), c):.2f}"
            for c in (20., 5.))) for k in range(0, 600, 5)])
    x = np.arange(49.4, 50.61, .02)
    csv("ch20-r-droop.csv", "f,p",
        [(f"{v:.2f}", f"{float(ct.droop_power(v - 50, 110., .04, .02)):.2f}") for v in x])
    say("droop slope", mw_per_hz=110 / (.04 * 50),
        full_at_hz=.02 + 20 / (110 / (.04 * 50)))
    hold = float(ct.droop_power(-.15, 110., .04, .02))
    say("flat part of the event, 49.85 Hz for 10 min", mw=hold, mwh=hold / 6)
    say("inertia H 4 s, 1 Hz/s, 20 MVA", mw=2 * 4 * 20 / 50, mwh=2 * 4 * 20 / 50 * 2 / 3600)


def frt_part() -> None:
    ys = {m: ek.frt_loop(1.5, m) for m in ("none", "freeze", "hold")}
    csv("ch20-r-frt.csv", "t,none,freeze,hold",
        [(f"{k * .01:.2f}", *(f"{ys[m][k] * 100:.2f}" for m in ys))
         for k in range(800, 2200, 5)])
    for m, y in ys.items():
        say(f"dip 1.5 s, {m}", peak=float(y[1150:].max()) * 100)


def sync_part() -> None:
    for df in (.05, .1, .2, .5):
        say(f"slip {df} Hz", cycle_s=1 / df, in_window_s=20 / 360 / df)


PARTS = (loop_part, ramp_part, reactive_part, volt_part, room_part, island_part,
         floor_part, plan_part, reserve_part, service_part, refusal_part,
         event_part, frt_part, sync_part)


def main() -> None:
    OUT.clear()
    for part in PARTS:
        OUT.append(f"[{part.__name__.replace('_part', '')}]")
        part()
    emit("lessons", OUT)


if __name__ == "__main__":
    main()
