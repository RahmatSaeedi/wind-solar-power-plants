"""Chapter 20 (rewrite, second round): a planner that starts from the real
content of the battery, and the tests of the lessons that need it: where
the alarms come from, what 24 hours of island cost, what makes a promise
fail, surplus above the cap taken as free, and the two main transformers.

    python -m companion.ch20.planner        -> expected/planner.txt

The planner of the first draft (control.dp_schedule) works on whole
megawatt-hours. It stays as it is; this one is its yardstick.
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

from companion.ch15 import sources as s15
from companion.ch19 import lessons as l19
from companion.ch20 import lab_d, lab_e, lessons as le, sources as src
from companion.ch20.common import csv, emit
from plantp import control as ct

ETA, OUT = le.ETA, []
WEAR, BIG = 10.0, 1e4                 # u/MWh of discharge; penalty, u/MWh missing
WIN = np.array([18 <= t % 24 < 22 for t in range(8760)])


def say(name: str, **kw) -> None:
    OUT.append(f"{name}: " + " ".join(f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}"
                                      for k, v in kw.items()))


# [start: exact]
def plan_day(price, given, room, e0, floor, e_end, free=None, exact=True,
             late=False):
    """Best plan of a day. States: whole MWh from 4 to 36 and, if exact,
    also the real start and the floors. free: energy (MW) that would be
    thrown away in each hour; charging from it costs nothing. late: of
    equally good plans take the one that keeps the energy longer."""
    grid = np.arange(4.0, 36.5)
    if exact:
        grid = np.unique(np.round(np.concatenate([grid, [e0, e_end], floor]), 6))
    i0 = int(np.argmin(abs(grid - e0)))
    d = grid[None] - grid[:, None]
    p = np.where(d > 0, -d / ETA, -d * ETA)          # + discharge, - charge
    value = -BIG * np.clip(e_end - grid, 0, None)
    choice = []
    for t in range(23, -1, -1):
        ok = (p <= min(20.0, room[t]) + 1e-9) & (-p <= min(20.0, given[t]) + 1e-9)
        paid = np.where(p < 0, np.minimum(p + (0 if free is None else free[t]), 0), p)
        gain = (price[t] * paid - WEAR * np.maximum(p, 0) + value[None]
                - BIG * np.clip(floor[t] - np.minimum(grid[:, None], grid[None]), 0, None))
        gain = np.where(ok, gain, -np.inf)
        k = gain.shape[1] - 1 - gain[:, ::-1].argmax(axis=1)
        choice.append(k if late else gain.argmax(axis=1))
        value = gain.max(axis=1)
    path = [i0]
    for c in choice[::-1]:
        path.append(int(c[path[-1]]))
    return p[path[:-1], path[1:]]
# [end: exact]


def year(service=None, exact=True, base=None, forecast="day", free=False,
         told=True, late=False):
    """One year. service: None, 'controller' or 'plan'; base: hourly floor
    (MWh) kept for the island; forecast 'day' or 'true'; free: surplus
    above the cap costs the plan nothing; told: the plan knows the caps."""
    act, fc, cap, price = le.base()
    fc = act if forecast == "true" else fc
    seen = cap if told else np.full(8760, 100.0)
    base = np.full(8761, 4.0) if base is None else np.append(base, base[-1])
    c = ct.Controller(e=float(base[0]))
    r = {"rev": 0.0, "dis": 0.0, "curt": 0.0, "soc": np.zeros(8761)}
    for d in range(365):
        h = slice(24 * d, 24 * d + 24)
        floor, room = base[h].copy(), np.clip(seen[h] - fc[h], 0, None)
        if service == "plan":
            floor[18:22] += 5 / ETA
            room[18:22] = np.minimum(room[18:22], 15.0)
        plan = plan_day(price[h], fc[h], room, c.e if exact else float(round(c.e)),
                        floor, base[24 * d + 24],
                        np.clip(fc[h] - seen[h], 0, None) if free else None, exact, late)
        for k in range(24):
            t = 24 * d + k
            r["soc"][t] = c.e
            c.e_min = min(float(base[t + 1]), c.e) if base.max() > 4 else 4.0
            c.reserve_up = 5.0 if service and 18 <= k < 22 else 0.0
            s = c.step(t, act[t], plan[k], cap[t], True)
            r["rev"] += s["export"] * price[t] / 1e3
            r["dis"] += s["discharge"]
            r["curt"] += s["curtailed"]
    r["soc"][-1] = c.e
    r["alarms"] = c.alarms
    return r


def count(alarms, word, hour=None):
    return sum(word in a and (hour is None or t % 24 == hour) for t, a in alarms)


def rounding() -> None:
    for exact, late in ((False, False), (True, False), (True, True)):
        b = year(None, exact, late=late)
        for s in (None, "controller", "plan"):
            r = b if s is None else year(s, exact, late=late)
            a = r["alarms"]
            say(f"exact start {exact}, late {late}, promise in {s}", alarms=len(a),
                charge=count(a, "charge limited") - count(a, "discharge"),
                charge_at_14=count(a, "charge limited", 14) - count(a, "discharge", 14),
                discharge=count(a, "discharge"), rev=r["rev"], lost=b["rev"] - r["rev"],
                per_mwh=(b["rev"] - r["rev"]) / 7.3)
    say("missing room", mwh=4 + 5 / ETA - 9, mw=(4 + 5 / ETA - 9) / ETA)
    t = year(None, False, forecast="true")["alarms"]
    say("alarms with the true production in the plan", all=len(t),
        discharge=count(t, "discharge"))
    d = lab_d.the_day()
    h = slice(24 * d, 24 * d + 24)
    act, fc, cap, price = le.base()
    for n, f in (("forecast", fc), ("true", act)):
        for fr in (None, np.clip(f[h] - cap[h], 0, None)):
            p = plan_day(price[h], f[h], np.clip(cap[h] - f[h], 0, None), 4.0,
                         np.full(24, 4.0), 4.0, fr)
            say(f"day 73, plan from {n}, surplus free {fr is not None}",
                h10_14=" ".join(f"{x:.1f}" for x in p[10:15]))


def surplus() -> None:
    none = float((np.minimum(le.base()[0], le.base()[2]) * le.base()[3]).sum() / 1e3)
    for fr in (False, True):
        for f in ("day", "true"):
            a, b = (year(None, False, None, f, fr, told) for told in (True, False))
            say(f"surplus free {fr}, forecast {f}", added=a["rev"] - none,
                notice_worth=a["rev"] - b["rev"], curt_told=a["curt"], curt_not=b["curt"])


# [start: evidence]
def ready_hours(calls=(), outages=()) -> dict:
    """Hours of the 1,460 in which the promise stands (lab_e, declared)."""
    r = lab_e.run_year("declared", set(calls), outages)
    return {"ready": r["held"], "of": r["window"], "answered": r["calls_ok"]}
# [end: evidence]


def drawn():
    """The calls and the outages of lab_e.cases (same random draw)."""
    rng = np.random.default_rng(2020)
    days = rng.choice(365, 15, replace=False)
    calls = [int(d * 24 + rng.integers(18, 22)) for d in days]
    return calls, [(int(t), 3) for t in rng.choice(8700, 6, replace=False)]


def evidence() -> None:
    calls, outs = drawn()
    say("outages start at", hours=" ".join(str(t % 24) for t, _ in outs))
    say("calls start at", hours=" ".join(str(t % 24) for t in calls))
    for n, a in (("calls only", (calls,)), ("outages only", ((), outs)),
                 ("both", (calls, outs)),
                 ("all six at 18 h", ((), [(t // 24 * 24 + 18, 3) for t, _ in outs]))):
        say(n, **ready_hours(*a))


def delta() -> None:
    act, _, cap, price = le.base()
    w = WIN & (act >= 5.0)
    room = np.clip(act - cap, 0, None)
    cost = np.clip(np.minimum(act, 5.0) - room, 0, None) * price / 1e3
    say("delta", lost_ku=float(cost[WIN].sum()), hours=int(w.sum()),
        lost_ku_ready=float(cost[w].sum()), mwh=float(np.minimum(act, 5)[WIN].sum()),
        per_mwh=float(cost[w].sum() * 1e3 / (5 * w.sum())),
        per_mwh_all=float(cost[WIN].sum() * 1e3 / (5 * w.sum())))


def deviations() -> None:
    act, _, cap, price = le.base()
    lim = np.minimum(act, cap)
    sch = np.minimum(np.clip(src.poc_forecast(4), 0, None), cap)
    e, out, dis = 20.0, lim.copy(), 0.0
    for t in range(8760):
        dev = lim[t] - sch[t]
        if dev < 0:
            q = min(-dev, 20., (e - 4) * ETA)
            e, dis = e - q / ETA, dis + q
            out[t] += q
        else:
            q = min(dev, 20., (36 - e) / ETA)
            e += q * ETA
            out[t] -= q
    pen = [ct.imbalance(sch, x, 30., 10.) / 1e3 for x in (lim, out)]
    val, wear = float(((out - lim) * price).sum() / 1e3), WEAR * dis / 1e3
    say("deviations, same caps and wear", saved=pen[0] - pen[1], value=val, wear=wear,
        net=pen[0] - pen[1] + val - wear)
    r = lab_e.run_year("none")
    add = r["rev"] / 1e3 - float((lim * price).sum() / 1e3)
    say("shifting", added=add, wear=WEAR * r["dis"] / 1e3, net=add - WEAR * r["dis"] / 1e3)


# [start: island]
MONTH = np.repeat(np.arange(12), np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) * 24)


def floors(load_kw):
    """Hourly floor (MWh): every month keeps the worst 24 h that begin in
    it. Returns the floors, the 12 values and the 24 h sums (MWh)."""
    run = np.convolve(np.append(load_kw, load_kw[:23]), np.ones(24), "valid") / 1e3
    m = np.array([4 + run[MONTH == k].max() / ETA for k in range(12)])
    return m[MONTH], m, run
# [end: island]


def island() -> None:
    own = l19.idle()
    both = own + 80
    say("battery's own load, kW", mild=float(np.median(own)), peak=float(own.max()),
        july=float(own[MONTH == 6].max()))
    free = year()
    cold = np.isin(MONTH, (11, 0, 1))
    for name, load in (("80 kW and battery", both), ("battery only", own)):
        f, m, run = floors(load)
        say(name, worst24_mwh=float(run.max()), mean_kw=float(run.max() / .024),
            floors=" ".join(f"{x:.1f}" for x in m))
        full = 4 + 7.2 / ETA
        cases = {"none": None, "11.8 all year": np.full(8760, full),
                 "11.8 in winter": np.where(cold, full, 4.0), "by month": f}
        safe = 4 + (f - 4) * 1.2 + .03 * 24 / ETA
        cases["by month, +20 % and 30 kW"] = safe
        for c, b in cases.items():
            r = free if b is None else year(base=b)
            s = ((r["soc"][:8760] - 4) * ETA >= run - 1e-6).mean()
            say(f"  {c}", lost=free["rev"] - r["rev"], meets_pct=float(100 * s),
                least=float(4 if b is None else b.min()),
                most=float(4 if b is None else b.max()))
    a, _, run = floors(own)
    say("mix with REQ-S01", lost=free["rev"] - year("plan", base=a)["rev"])
    s = free["soc"][:8760]
    for kw in (87, 300):
        say(f"no floor, {kw} kW", h24=float(((s - 4) * ETA >= kw * .024).mean()),
            empty=float(((s - 4) * ETA < .15).mean()))
    for kw in (87, 123, 200, 220, 300, 765):
        say(f"{kw} kW for 24 h", load=kw * .024, battery=kw * .024 / ETA,
            floor=4 + kw * .024 / ETA, h_from_floor=(5 / (kw / 1e3)),
            h_full=32 * ETA / kw * 1e3)
    t = l19.weather()[0]
    k = int(np.argmax(t))
    week = int(np.argmax(np.convolve(t, np.ones(168), "valid")))
    say("critical load in the heat, kW", hour=80 + float(own[k]),
        week=80 + float(own[week:week + 168].mean()))
    say("170 kW from the service floor", h=5 / .17, h765=5 / .765, h123=5 / .123)


# [start: transformers]
SHARE = ((2 / 3, .3), (1 / 3, .7))      # wind, sun on the halves A and B (ch 18)


def halves(wind, sun, dis_a, dis_b, q_poc):
    """MW and MVA of each main transformer at 33 kV; Q split evenly."""
    ps = [w * wind + s * sun + b for (w, s), b in zip(SHARE, (dis_a, dis_b))]
    p = sum(ps)
    q = q_poc + le.q_loss(p, q_poc)[0]
    return ps, [math.hypot(x, q / 2) for x in ps]
# [end: transformers]


def transformers() -> None:
    p33 = 101.4                          # MW at 33 kV for 100 MW at the POC
    q = 32.87
    for n, a in (("even", 10.), ("all on one half", 20.)):
        best = max((max(s), max(p), w) for w in np.arange(0, 60.1, .5)
                   for sun in (p33 - 20 - w,) if 0 <= sun <= 50
                   for p, s in (halves(w, sun, a, 20 - a, q),))
        say(f"worst mix, battery {n}", mva=best[0], mw=best[1], wind=best[2])
    r, cap = s15.plant_year(), le.base()[2]
    w, sun, act = r["w_av"], r["pv_av"], le.base()[0]
    c, top = ct.Controller(), 0.0
    price, fc = le.base()[3], le.base()[1]
    for d in range(365):
        h = slice(24 * d, 24 * d + 24)
        pl = plan_day(price[h], fc[h], np.clip(cap[h] - fc[h], 0, None), float(round(c.e)),
                      np.full(24, 4.), 4., None, False)
        for k in range(24):
            t = 24 * d + k
            s = c.step(t, act[t], pl[k], cap[t], True)
            left = 1 - s["curtailed"] / max(act[t], 1e-9)
            b = (s["discharge"] - s["charge"]) / 2
            top = max(top, max(halves(w[t] * left, sun[t] * left, b, b,
                                      .3287 * s["export"])[1]))
    say("this year, even split", worst_mva=float(top))
    p = np.arange(40, 70, .01)
    s = np.array([math.hypot(x + .3, .3287 * x + .12 * 63 ** 2 / 63 + .19) for x in p])
    say("one transformer at 63 MVA, pf 0.95 at the POC", mw=float(p[np.argmax(s > 63)]))


def voltage() -> None:
    x = 1 / 9 * 6 / math.hypot(1, 6)
    for dv in (.02, .03):
        v = dv / (1 + x * .33 / .04)
        say(f"900 MVA, X/R 6, {dv}", x=x, v=v, q=33 * v / .04)
    z = 100 / 300                              # weak, resistive grid, X/R 2
    r, x = z / math.hypot(1, 2), 2 * z / math.hypot(1, 2)
    say("300 MVA, X/R 2, 100 MW", r=r, x=x, rise=100 * r, q33=33 * x,
        factor=x / z, q_to_cancel=100 * r / x, p_at_3pc=(3 + 33 * x) / r)


def recovery() -> None:
    """Refill after the flat frequency event, and the store after a call at 19 h."""
    say("refill at 5 MW, minutes", full=1.68 / ETA ** 2 / 5 * 60, flat=1.192 / ETA ** 2 / 5 * 60)
    fl = 4 + 5 / ETA
    back = 20 + (fl - 4) / (5 * ETA)
    say("after a call at 19 h", floor=fl, back=back, minutes=60 * (back - 20))
    csv("ch20-r-recovery.csv", "h,wind,none",
        [(f"{h:.3f}", f"{a:.3f}", f"{b:.3f}") for h, a, b in
         ((18, fl, fl), (19, fl, fl), (20, 4, 4), (back, fl, 4), (22, fl, 4))])


def promise_day() -> None:
    """Day 73 of the lesson, without and with REQ-S01 in the plan."""
    d = lab_d.the_day()
    act, fc, cap, price = le.base()
    h = slice(24 * d, 24 * d + 24)
    for n in (False, True):
        fl, room = np.full(24, 4.), np.clip(cap[h] - fc[h], 0, None)
        if n:
            fl[18:22] = 4 + 5 / ETA
            room[18:22] = np.minimum(room[18:22], 15.)
        pl = ct.dp_schedule(price[h], np.minimum(fc[h], 20.), room, 20., 4., 36., 4., ETA,
                            wear=10., floor=fl, e_end=4.)[2]
        c = ct.Controller(e=4.)
        dis, val, end = [], 0., []
        for k in range(24):
            c.reserve_up = 5. if n and 18 <= k < 22 else 0.
            s = c.step(k, act[h][k], pl[k], cap[h][k], True)
            dis.append(s["discharge"])
            end.append(c.e)
            val += s["export"] * price[h][k] / 1e3
        say(f"day 73, promise {n}", h18_23=" ".join(f"{x:.1f}" for x in dis[18:]),
            evening=float(sum(dis[18:22])), later=float(sum(dis[22:])), value=val,
            left_at_22=float(end[21]), alarms=len(c.alarms))


def evening() -> None:
    """Hours 17 to 23 of an evening of the 'controller' year: what the plan
    asked, what the controller did, and the energy left."""
    step, log = ct.Controller.step, {}

    def spy(self, hour, plant, req, cap, ok):
        n = len(self.alarms)
        r = step(self, hour, plant, req, cap, ok)
        log[hour] = (req, r["discharge"], r["soc"], len(self.alarms) - n)
        return r
    ct.Controller.step = spy
    try:
        lab_e.run_year("controller")
    finally:
        ct.Controller.step = step
    kinds = Counter(tuple(k for k in range(24) if log[24 * d + k][3]) for d in range(365))
    say("alarm hours of a day", most=str(kinds.most_common(5)))
    d = next(d for d in range(365) if 18.3 < log[24 * d + 18][0] < 18.7
             and log[24 * d + 18][3] and log[24 * d + 19][3] and log[24 * d + 17][2] > 35)
    say("evening of the figure", day=d + 1)
    rows = []
    for k in range(17, 24):
        a = log[24 * d + k]
        rows.append((k, f"{a[0]:.2f}", f"{a[1]:.2f}", f"{a[2]:.2f}", a[3]))
        say(f"  hour {k}", plan=float(a[0]), done=float(a[1]), left=float(a[2]), alarm=a[3])
    csv("ch20-r-evening.csv", "h,plan,done,soc,alarm", rows)


def main() -> None:
    OUT.clear()
    for f in (rounding, surplus, evidence, delta, deviations, island, transformers,
              voltage, recovery, promise_day, evening):
        OUT.append(f"[{f.__name__}]")
        f()
    emit("planner", OUT)


if __name__ == "__main__":
    main()
