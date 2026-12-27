"""Chapter 51 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

The sample day is 4 February of the sample year (index 34). Possible power comes
from model 15.1; the forecasts from chapter 15 through the plant end of
chapter 20. Every forecast is one path per issue time: its error grows with the
hours since the issue, and nothing issued later than a decision is used in it.
Records, rosters and calls are synthetic (A-522 to A-529).

Run from the project root:   python -m companion.ch51.lessons
Writes companion/ch51/expected/lessons.txt and diagrams/data/ch51-r-*.csv.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch13 import sources as s13
from companion.ch15 import forecast as f15
from companion.ch15 import sources as s15
from companion.ch20 import sources as s20
from companion.ch51.common import EXPECTED, csv
from plantp import control
from plantp import yieldmodel as ym

OUT: list[str] = []
PRICE = 70.0                       # u/MWh, contract of chapter 21
DAY = 34                           # 4 February
CAP, START, END, NOTICE = 80.0, 11, 15, 10
LIMIT = 100.0
ETA = math.sqrt(0.86)              # one way, chapter 19
E_MIN, E_MAX, P_BESS = 4.0, 36.0, 20.0
E_SCREEN = 33.0                    # MWh in the cells at 10:00 (S1)
FLOOR = E_MIN + 5.0 / ETA          # evening commitment, chapter 20


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, (float, np.floating)) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def grid(x) -> np.ndarray:
    return np.asarray(x, float).reshape(365, 24)


HOUR = np.tile(np.arange(24), 365)
DEADLINE = 10                      # the programme of a day is sent at 10:00 of the day before (A-525)


@lru_cache(maxsize=None)
def path(seed: int, leads: tuple) -> np.ndarray:
    """Forecast of the POC power with the error model of chapter 15 (A-267), but with the
    lead of each hour counted from one issue time. The error of an hour is one smooth path
    (one random draw for all hours) times the standard deviation of that lead. With a
    constant lead of L and the seed 160 + L it is the archive of chapter 15."""
    lead = np.asarray(leads, float)
    _, pv, clear, v, _ = f15.truth()
    rng = np.random.default_rng(seed)
    season = 1 + 0.45 * np.cos(2 * np.pi * (np.arange(8760) / 24 - 15) / 365)
    e_v = (0.7 + 0.03 * lead) * season * s13.ar1(8760, 6.0, rng)
    shift = rng.choice([-1, 0, 0, 1], 365)
    idx = np.clip(np.arange(8760) + np.repeat(shift, 24), 0, 8759)
    w_f = f15.farm_curve(np.clip(v[idx] + e_v, 0, None))
    k = np.where(clear > 0.5, pv / np.maximum(clear, 1e-6), 0.0)
    e_k = (0.08 + 0.003 * lead) * s13.ar1(8760, 4.0, rng)
    pv_f = clear * np.clip(k + e_k, 0.0, 1.05)
    return ym.plant_end(w_f, pv_f, s15.ModelConfig(), np.zeros(8760, bool))[0]


def day_ahead() -> np.ndarray:
    """Issued at 10:00 of the day before: leads 14 to 37 hours."""
    return path(184, tuple(HOUR + 24 - DEADLINE))


def update(issue: int) -> np.ndarray:
    """Issued at the hour `issue` of the same day; earlier hours have no forecast (nan)."""
    f = path(163, tuple(np.maximum(HOUR - issue, 0))).copy()
    f[HOUR < issue] = np.nan
    return f


def data() -> dict:
    y = s15.plant_year()
    return dict(p=grid(s20.poc_actual()), da=grid(day_ahead()), up=grid(update(NOTICE)), up8=grid(update(8)),
                pv=grid(y["pv_av"]), w=grid(y["w_av"]))


# ------------------------------------------------------------ A. the shift
HOURS_PERSON = 2184 - 200 - 120 - 60      # contract hours, leave, training, sickness (A-522)


def staffing() -> dict:
    per = 8760 / HOURS_PERSON
    need = 4 * per
    have = 15
    load = 4 * 8760 / have
    say("staffing", person=HOURS_PERSON, per_chair=per, shifts_only=8760 / 2184, four=need, have=have,
        load=load, over=load - HOURS_PERSON, over_pct=100 * (load / HOURS_PERSON - 1),
        weeks=(HOURS_PERSON / 42), extra_week=(load - HOURS_PERSON) / (HOURS_PERSON / 42))
    say("staffing sick", chance_all=0.97 ** 4, short_nights=365 * (1 - 0.97 ** 4))
    return dict(per=per, need=need, load=load)


def missing_line(d) -> dict:
    """PV block 4 left at a local limit of 2 MW from the afternoon of 4 February."""
    block = d["pv"][DAY + 1] / 10
    lost = np.maximum(block - 2.0, 0)
    found = lost[:14].sum()
    say("missing line", whole=lost.sum(), found14=found, u=found * PRICE, u_whole=lost.sum() * PRICE,
        peak=block.max(), hours=int((lost > 0).sum()), after9=lost[:9].sum())
    return dict(found=found, whole=lost.sum())


# ---------------------------------------------------------- B. the cap day
def day(d) -> dict:
    p, da, up = d["p"][DAY], d["da"][DAY], d["up"][DAY]
    for h in range(6, 22):
        say(f"hour {h}", da=da[h], up=up[h], p=p[h], pv=d["pv"][DAY, h], w=d["w"][DAY, h])
    say("commitment 24 h", **{f"h{h}": round(float(p[h]), 1) for h in (18, 19, 20, 21)})
    csv("ch51-r-day.csv", "h,da,up,p,n",
        [(h, round(da[h], 1), round(up[h], 1), round(p[h], 1),
          round(min(p[h], CAP if START <= h < END else LIMIT), 1)) for h in range(24)])
    return dict(p=p, da=da, up=up)


def band(d) -> dict:
    """Spread of the real power around a forecast near 73 MW (day ahead) or 92 MW (three hours)."""
    hrs = np.arange(24)
    noon = (hrs >= 9) & (hrs <= 16)
    out = {}
    for name, f, lo, hi in (("da", d["da"], 66, 78), ("up", d["up"], 87, 101)):
        m = noon[None, :] & (f >= lo) & (f <= hi)
        m[DAY] = False
        e = (d["p"] - f)[m]
        q = np.quantile(e, [0.1, 0.5, 0.9])
        out[name] = (q, float((d["p"][m] > CAP).mean()), int(m.sum()))
        say(f"band {name}", n=int(m.sum()), q10=q[0], q50=q[1], q90=q[2], above80=float((d["p"][m] > CAP).mean()))
    csv("ch51-r-band.csv", "h,da,dalo,dahi,up,uplo,uphi",
        [(h, *(round(float(x), 1) for x in (d["da"][DAY, h], d["da"][DAY, h] + out["da"][0][0],
          min(d["da"][DAY, h] + out["da"][0][2], 105), d["up"][DAY, h], d["up"][DAY, h] + out["up"][0][0],
          min(d["up"][DAY, h] + out["up"][0][2], 105)))) for h in range(START, END)])
    return out


def cost_of_cap(d) -> dict:
    p = np.minimum(d["p"][DAY, START:END], LIMIT)
    spill = np.maximum(p - CAP, 0)
    wrong = np.maximum(p - 70, 0).sum() - spill.sum()
    f = np.maximum(np.minimum(d["up"][DAY, START:END], LIMIT) - CAP, 0)
    say("cap", possible=p.sum(), spill=spill.sum(), u=spill.sum() * PRICE, forecast=f.sum(),
        **{f"h{START + i}": x for i, x in enumerate(spill)}, heard70=wrong, u70=wrong * PRICE, share=spill.sum() / p.sum())
    # average trick: a mean below the cap still loses energy
    r = np.array([60.0, 70.0, 80.0, 90.0, 100.0])
    say("average trick", mean=r.mean(), mean_loss=np.maximum(r - 80, 0).mean())
    return dict(spill=spill, possible=p)


def battery(d, discharge10: float, p=None, cap=CAP, e0=E_SCREEN) -> dict:
    """Energy balance of the battery (S1): discharge in the hour 10, absorb the spill 11-15."""
    p = np.minimum(d["p"][DAY], LIMIT) if p is None else p
    dis = min(discharge10, P_BESS, LIMIT - p[10], max(e0 - FLOOR, 0) * ETA)
    e = [e0, e0 - dis / ETA]
    absorbed, cut = [], []
    for h in range(START, END):
        s = max(p[h] - cap, 0.0)
        a = min(s, P_BESS, (E_MAX - e[-1]) / ETA)
        absorbed.append(a)
        cut.append(s - a)
        e.append(e[-1] + a * ETA)
    return dict(dis=dis, e=e, absorbed=sum(absorbed), cut=sum(cut), each=cut)


def two_shifts(d) -> dict:
    a, b, low = battery(d, 0.0), battery(d, 20.0), battery(d, 0.0, e0=FLOOR)
    say("shift K", absorbed=a["absorbed"], cut=a["cut"], u=a["cut"] * PRICE, e15=a["e"][-1])
    say("shift L", dis=b["dis"], e11=b["e"][1], room=E_MAX - b["e"][1], absorb_max=(E_MAX - b["e"][1]) / ETA,
        absorbed=b["absorbed"], cut=b["cut"], u=b["cut"] * PRICE, e15=b["e"][-1])
    say("shift L gain", less_cut=a["cut"] - b["cut"], sold=b["dis"], u=b["dis"] * PRICE)
    say("empty at ten", room=E_MAX - FLOOR, absorbed=low["absorbed"], cut=low["cut"], floor=FLOOR)
    csv("ch51-r-room.csv", "h,k,l", [(10 + i, round(x, 2), round(y, 2)) for i, (x, y) in enumerate(zip(a["e"], b["e"]))])
    say("room before", now=E_MAX - E_SCREEN, takes=(E_MAX - E_SCREEN) / ETA, delivered_out=20 / ETA, headroom=LIMIT - d["p"][DAY, 10])
    return dict(a=a, b=b)


def similar(d) -> np.ndarray:
    """Four-hour error blocks (11-15) of days with a similar three-hour forecast, laid on 4 February."""
    f = d["up"][:, START:END]
    keep = [k for k in range(365) if k != DAY and 75 <= f[k].mean() <= 105 and f[k].min() > 65]
    err = d["p"][keep, START:END] - f[keep]
    return np.clip(d["up"][DAY, START:END] + err, 0, 105.3)


CU, CO = PRICE * ETA, PRICE * (1 / ETA - ETA)     # worth of 1 MWh of room used, cost of 1 MWh unused


def how_much_room(d) -> dict:
    x = np.minimum(similar(d), LIMIT)
    f = d["up"][DAY, START:END]
    keep = [k for k in range(365) if k != DAY and 75 <= d["up"][k, START:END].mean() <= 105 and d["up"][k, START:END].min() > 65]
    for n in range(0, len(x), 6):                                    # candidates for the one worked day of the text
        e = d["p"][keep[n], START:END] - d["up"][keep[n], START:END]
        say(f"one day {keep[n]}", **{f"e{i}": float(e[i]) for i in range(4)}, **{f"x{i}": float(x[n, i]) for i in range(4)},
            over90=float(np.maximum(x[n] - 90, 0).sum()))
    say("today moved", **{f"f{i}": float(f[i]) for i in range(4)})
    ratio = CU / (CU + CO)
    out = {"ratio": ratio}
    say("ratio", used=CU, unused=CO, ratio=ratio, days=len(x))
    for cap in (80, 90, 95):
        s = np.maximum(x - cap, 0).sum(1)
        q = float(np.quantile(s, ratio))
        out[cap] = s
        say(f"room {cap}", mean=s.mean(), q10=np.quantile(s, .1), median=np.median(s), q=q, q90=np.quantile(s, .9),
            cells=q * ETA, none=(s <= 0.05).mean(), fc=np.maximum(np.minimum(d["up"][DAY, START:END], LIMIT) - cap, 0).sum(),
            real=np.maximum(np.minimum(d["p"][DAY, START:END], LIMIT) - cap, 0).sum(),
            more=q * ETA - (E_MAX - E_SCREEN), dis=(q * ETA - (E_MAX - E_SCREEN)) * ETA)
    rooms = np.arange(0, 27.0, 0.5)
    s90 = out[90] * ETA
    cost = [float(np.mean(CU * np.maximum(s90 - r, 0) + CO * np.maximum(r - s90, 0))) for r in rooms]
    csv("ch51-r-cost.csv", "room,cost", [(r, round(c, 1)) for r, c in zip(rooms, cost)])
    k = int(np.argmin(cost))
    say("room cost 90", best=rooms[k], cost=cost[k], at_mean=float(np.interp(s90.mean(), rooms, cost)), at3=cost[6], mean_cells=s90.mean())
    return out


def judge(d) -> dict:
    """Cap 90: Kaveh keeps the battery at 33 MWh, Leila makes the room of the ratio; value against a day
    without spill, for each similar day (all with the same information at 10:00)."""
    x = np.minimum(similar(d), LIMIT)
    s = np.maximum(x - 90, 0).sum(1) * ETA
    halves = (np.quantile(s[1::2], CU / (CU + CO)), np.quantile(s[0::2], CU / (CU + CO)))
    r_k = E_MAX - E_SCREEN
    # the room for a day comes from the other half of the list, never from the day itself
    gain = np.array([(CU * min(z, r) - CO * max(r - z, 0)) - (CU * min(z, r_k) - CO * max(r_k - z, 0))
                     for z, r in zip(s, np.resize(halves, len(s)))])
    room = float(np.quantile(s, CU / (CU + CO)))
    say("second game", room=room, lost=CO * (room - r_k))            # no energy above 90 at all
    say("judge", days=len(s), mean=gain.mean(), worse=int((gain < 0).sum()), worse_pct=100 * (gain < 0).mean(),
        worst=gain.min(), best=gain.max(), room_even=halves[0], room_odd=halves[1], room_k=r_k, real=float(np.maximum(np.minimum(d["p"][DAY, START:END], 100) - 90, 0).sum() * ETA))
    csv("ch51-r-judge.csv", "n,gain", [(i + 1, round(float(g), 0)) for i, g in enumerate(np.sort(gain))])
    return dict(gain=gain)


def programme(d) -> dict:
    p = np.minimum(d["p"][DAY], LIMIT).copy()
    p[START:END] = np.minimum(p[START:END], CAP)
    old = np.minimum(d["da"][DAY], LIMIT)
    new = old.copy()
    new[12:22] = np.minimum(d["up"][DAY, 12:22], LIMIT)      # correction three hours ahead, from 12:00
    new[START:END] = np.minimum(new[START:END], CAP)
    out = {}
    for name, s in (("old", old), ("new", new)):
        e = (p - s)[12:22]
        pen = control.imbalance(s[12:22], p[12:22], 30.0, 10.0)
        out[name] = (float(np.maximum(e, 0).sum()), float(np.maximum(-e, 0).sum()), float(pen))
        say(f"programme {name}", surplus=out[name][0], short=out[name][1], penalty=out[name][2], net=float(e.sum()))
    csv("ch51-r-prog.csv", "h,old,new,p", [(h, round(old[h], 1), round(new[h], 1), round(p[h], 1)) for h in range(10, 22)])
    say("programme at 15", old=old[15], new=new[15], real=p[15])
    return out


def after_cap(d) -> None:
    p15 = d["p"][DAY, 15]
    for m in (10, 20, 45):
        say(f"wait {m} min", mwh=(p15 - CAP) * m / 60, u=(p15 - CAP) * m / 60 * PRICE)
    say("rise", step=p15 - CAP, from60=min(98, 100) - 60, minutes_10=(98 - 60) / 10, over_4min=3.5 * 4 / 60)


def screen() -> None:
    """Error of the state of charge after d days without a correction (chapter 45: 0.24 + 0.38 a day)."""
    for days in (7, 11, 20):
        e = 0.24 + 0.382 * days
        say(f"screen {days}", points=e, mwh=e * 0.4, low=E_SCREEN - e * 0.4, high=E_SCREEN + e * 0.4)


# -------------------------------------------------- C. silent things
def silence() -> dict:
    """Station battery: hours to the lowest voltage when the charger is off (chapter 34 loads)."""
    load, cap_ah = 44.7, 300.0
    usable = cap_ah / 1.526 - 4.2                       # factors and two minutes of peaks, chapter 34
    t = usable / load + 2 / 60
    say("silent charger", usable=usable, hours=t, new=cap_ah / load, half=t / 2, end=22 + t - 24)
    for out in (30.0, 40.7, 44.0):                      # control room without cooling: 9 kW, 0.45 kW/K, 5.6 h (A-528)
        end = out + 9 / 0.45
        say(f"room {out:g} C outside", minutes=60 * 5.6 * math.log((end - 24) / (end - 35)) if end > 35 else float("inf"), end=end)
    end = 40.7 + 6 / 0.45                               # 3 kW of servers switched off
    say("room 40.7 C, 6 kW", hours=5.6 * math.log((end - 24) / (end - 35)), end=end)
    say("cable pit", harm=2.4 / 0.2, silence=2.4 / 0.2 - 4, rain=2.4 / 0.4 - 4)
    say("inhibits", n=6, no_end=2, past=2)
    return dict(t=t)


def reset(d) -> None:
    block = d["pv"][DAY] / 10
    say("block stop", mwh=block[10:12].sum(), u=block[10:12].sum() * PRICE, a_day=block.sum(), a_day_u=block.sum() * PRICE)


# ------------------------------------------------- D. a week later
WEEK = range(DAY, DAY + 7)


def week(d) -> dict:
    p = np.concatenate([np.minimum(d["p"][k], LIMIT) for k in WEEK])
    pv = np.concatenate([d["pv"][k] for k in WEEK]) / 10
    w = np.concatenate([d["w"][k] for k in WEEK]) / 12
    n = len(p)
    loss = {k: np.zeros(n) for k in ("cap", "T09", "block4", "T02", "gap")}
    loss["cap"][11:15] = np.maximum(p[11:15] - CAP, 0)               # block 4 is inside it at 13 and 14
    loss["block4"][15:38] = np.maximum(pv[15:38] - 2, 0)             # limit from 13:00; found on the second day at 14:00
    loss["cap"][15] = max(p[15] - loss["block4"][15] - CAP, 0) / 3   # the message came at 15:20
    loss["T09"][58:81] = w[58:81]
    loss["T02"][74:85] = w[74:85]
    real = p - loss["cap"] - loss["block4"] - loss["T09"] - loss["T02"]
    meter = real.copy()
    loss["gap"][130:134] = real[130:134]                             # day 39, 10-14: no data
    meter[130:134] = 0.0
    rng = np.random.default_rng(51)
    est = p * (1 + rng.normal(0, 0.03, n))                           # error of the estimated possible power (A-524)
    diff = est - meter
    say("week", possible=p.sum(), est=est.sum(), meter=meter.sum(), real=real.sum(), net=diff.sum(),
        plus=np.maximum(diff, 0).sum(), minus=np.minimum(diff, 0).sum(), **{k: v.sum() for k, v in loss.items()},
        known=sum(v.sum() for v in loss.values()), noise=(est - p).sum())
    good = np.ones(n, bool)
    good[130:134] = False
    say("week error", good=p[good].sum(), random=0.03 * math.sqrt((p[good] ** 2).sum()), one_pct=0.01 * p[good].sum(), three_pct=0.03 * p[good].sum())
    say("week block4", first_day=loss["block4"][15:24].sum(), second=loss["block4"][24:].sum())
    clean = est - real - (loss["cap"] + loss["block4"] + loss["T09"] + loss["T02"])
    say("week noise", plus=np.maximum(clean, 0).sum(), minus=np.minimum(clean, 0).sum(), year_plus=np.maximum(clean, 0).sum() * 52)
    told = loss["cap"].sum() + loss["T09"].sum()
    say("week causes", logged=told, after_gap=diff.sum() - loss["gap"].sum(), silent=diff.sum() - loss["gap"].sum() - told,
        found=loss["block4"].sum() + loss["T02"].sum(), rest=diff.sum() - sum(v.sum() for v in loss.values()))
    csv("ch51-r-week.csv", "h,diff,block,tur", [(i, round(diff[i], 2), round(loss["block4"][i], 2), round(loss["T02"][i], 2)) for i in range(n)])
    for i in range(24, 38):
        if loss["block4"][i] > 0:
            say(f"block4 hour {i - 24}", could=pv[i], got=pv[i] - loss["block4"][i])
    say("T02 hours", w_min=w[74:85].min(), w_max=w[74:85].max(), other=float(np.mean(w[74:85])))
    csv("ch51-r-finger.csv", "h,b4,b5,t2,t3",
        [(i - 24, round(min(pv[i], 2.0) if 16 <= i < 38 else pv[i], 2), round(pv[i], 2), 0, 0) for i in range(24, 48)])
    csv("ch51-r-finger2.csv", "h,t2,t3", [(i - 72, round(0.0 if 74 <= i < 85 else w[i], 2), round(w[i], 2)) for i in range(72, 96)])
    return dict(loss=loss, diff=diff, p=p, est=est, meter=meter)


def claim(d) -> dict:
    p = np.minimum(d["p"][DAY, START:END], LIMIT)
    spill = float(np.maximum(p - CAP, 0).sum())
    one = np.minimum(d["w"][DAY, START:END] / 12, np.maximum(p - CAP, 0)).sum()
    b4 = np.maximum(d["pv"][DAY, 13:16] / 10 - 2, 0)                 # what the limit of 2 MW took at 13, 14 and 15
    late = max(d["p"][DAY, 15] - b4[2] - CAP, 0) / 3                 # 15:00 to 15:20, without block 4
    right = spill - b4[:2].sum() + late
    could = p.sum() - b4[:2].sum() + (d["p"][DAY, 15] - b4[2]) / 3
    say("claim corrected", block4=b4[:2].sum(), b13=b4[0], b14=b4[1], b15=b4[2], late=late, late_naive=(d["p"][DAY, 15] - CAP) / 3,
        mwh=right, u=right * PRICE, could=could, err=0.03 * could, pct=3 * could / right)
    common = 0.03 * p.sum()
    indep = 0.03 * math.sqrt((p ** 2).sum())
    say("claim", mwh=spill, u=spill * PRICE, common=common, common_pct=100 * common / spill, indep=indep, turbine=one,
        left=spill - one, u_left=(spill - one) * PRICE, hours4=(d["w"][DAY, START:END] / 12).sum())
    return dict(spill=spill, one=one, right=right)


def invoice(d, lost: dict) -> dict:
    p = np.minimum(d["p"], LIMIT)
    feb = p[31:59].copy()
    feb[DAY - 31, START:END] = np.minimum(feb[DAY - 31, START:END], CAP)
    gap = float(p[DAY + 5, 10:14].sum())
    ours = float(feb.sum()) - lost["cap"][15] - sum(float(lost[k].sum()) for k in ("T09", "block4", "T02"))
    say("invoice", ours=ours, gap=gap, bill=ours - gap, pct=100 * gap / ours, u=gap * PRICE, hours=28 * 24, got=28 * 24 - 4,
        meter=0.005 * ours, gap_mean=gap / 4)
    return dict(ours=ours, gap=gap)


def service() -> dict:
    a = 113 / 120
    f = min(1.0, max(0.0, (a - 0.85) / 0.10))
    say("service", avail=100 * a, need_h=0.95 * 120, factor=f, full=5 * 120 * 8, pay=5 * 120 * 8 * f, less=5 * 120 * 8 * (1 - f),
        per_hour=5 * 120 * 8 / 0.10 / 120, plain_hour=40, told=113 / 117)
    e = 5 * 0.25 / ETA
    say("activation", drawn=e, minutes=e / (4 * ETA) * 60, three=FLOOR - 3 * e, left_h=(FLOOR - 3 * e - E_MIN) * ETA / 5)
    return dict(f=f)


def sellers(d) -> dict:
    a = d["p"].ravel()
    fa = day_ahead()
    fb = np.clip(path(172, tuple(np.full(8760, 12))) + 6.0, 0, None)  # synthetic seller B: smaller scatter, too high (A-524)
    test = np.arange(8760) >= 243 * 24
    out = {}
    shift_b = float((fb - a)[~test].mean())
    shift_a = float((fa - a)[~test].mean())
    for name, f in (("A", fa), ("B", fb), ("A corrected", fa - shift_a), ("B corrected", fb - shift_b)):
        e = (f - a)[test]
        pen = control.imbalance(f[test], a[test], 30.0, 10.0)
        out[name] = (float(np.sqrt((e ** 2).mean())), float(e.mean()), float(e.std()), float(pen) / 1000)
        say(f"seller {name}", rmse=out[name][0], bias=out[name][1], sd=out[name][2], ku=out[name][3])
    say("seller shift", a=shift_a, b=shift_b)
    daily = (fa - a).reshape(365, 24).mean(1)
    sd = float(daily.std())
    say("equal rmse", high=5 * 24 * 30, low=5 * 24 * 10)
    say("see a bias", sd_day=sd, days2=(2 * sd / 2.0) ** 2, days4=(2 * sd / 4.0) ** 2, r1=float(np.corrcoef(daily[1:], daily[:-1])[0, 1]))
    return out


def offers(d) -> None:
    """Penalty of the year when the day-ahead programme is lowered to a quantile of the error."""
    a, f = d["p"].ravel(), d["da"].ravel()
    e = a - f
    for q in (0.5, 0.25, 0.10, 0.02):
        o = float(np.quantile(e, q))
        s = np.clip(f + o, 0, None)
        say(f"offer q{q}", offset=o, ku=float(control.imbalance(s, a, 30.0, 10.0)) / 1000)
    say("offer mean", ku=float(control.imbalance(f, a, 30.0, 10.0)) / 1000)


def fallback(d) -> None:
    """Programme without a new forecast: at 10:00 the newest full 24 hours are copied (10-24 of
    the day before, 0-10 of today). Extra penalty of three days in a row, all windows of the year."""
    a = np.minimum(d["p"], LIMIT)
    f = np.minimum(d["da"], LIMIT)
    days = np.arange(2, 365)
    old = np.concatenate([a[days - 1][:, :DEADLINE], a[days - 2][:, DEADLINE:]], axis=1)
    pen = np.array([control.imbalance(old[i], a[k], 30.0, 10.0) - control.imbalance(f[k], a[k], 30.0, 10.0)
                    for i, k in enumerate(days)], float)
    three = np.convolve(pen, np.ones(3), "valid")
    say("fallback", mean=three.mean(), median=float(np.median(three)), q90=float(np.quantile(three, 0.9)), cheaper=float((three < 0).mean()))


def skill() -> None:
    """RMSE by lead over the year (archive of chapter 15, power at the POC)."""
    for lead in (1, 3, 24):
        e = s20.poc_forecast(lead) - s20.poc_actual()
        say(f"skill {lead} h", rmse=float(np.sqrt((e ** 2).mean())))


def reserve(d) -> None:
    """Fall below the forecast of 10:00 that is exceeded in one hour of twenty (hours 11 to 15)."""
    e = (np.minimum(d["p"], LIMIT) - np.minimum(d["up"], LIMIT))[:, START:END].ravel()
    say("reserve", q05=float(-np.quantile(e, 0.05)))


def without_battery(d) -> None:
    """Base plan S0 on 4 February: worth of the free window and of the corrected programme."""
    say("reactive", q83=83 * math.tan(math.acos(0.95)), q57=57 * math.tan(math.acos(0.95)), q51=51 * math.tan(math.acos(0.95)))


def night_import(d) -> None:
    y = s15.plant_year()
    x = np.asarray(y["poc"], float)
    say("import", hours=int((x < 0).sum()), mwh=float(-x[x < 0].sum()))


# ------------------------------------------------------ E. planned stops
def stops(d) -> dict:
    p = np.minimum(d["p"], LIMIT)
    lost = p[:, 8:14].sum(1)
    # a range of five days, chosen at 10:00 of the day before it: one forecast path of up to 124 hours
    lead = 24 * (np.arange(8760) // 24 % 5) + HOUR + 24 - DEADLINE
    fc = np.minimum(grid(path(184, tuple(lead))), LIMIT)[:, 8:14].sum(1)
    rnd, pick, best = [], [], []
    for k in range(0, 360, 5):
        w = slice(k, k + 5)
        rnd.append(lost[w].mean())
        pick.append(lost[k + int(np.argmin(fc[w]))])
        best.append(lost[w].min())
    say("stop choice", mean=np.mean(rnd), pick=np.mean(pick), best=np.mean(best), saved=np.mean(rnd) - np.mean(pick),
        u=(np.mean(rnd) - np.mean(pick)) * PRICE, weeks=len(rnd), right=int(sum(abs(a - b) < 1e-9 for a, b in zip(pick, best))))
    mon = np.repeat(np.arange(12), [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    by = [float(lost[mon == m].mean()) for m in range(12)]
    say("stop by month", **{f"m{m + 1}": x for m, x in enumerate(by)}, low=int(np.argmin(by)) + 1, high=int(np.argmax(by)) + 1)
    night = np.array([p[k, 0:6].sum() for k in range(365)])
    say("stop at night", mean=night.mean(), day=lost.mean())
    k = 330                                                          # 27 November to 1 December
    csv("ch51-r-dates.csv", "d,fc,real", [(i + 1, round(fc[k + i], 0), round(lost[k + i], 0)) for i in range(5)])
    say("five days", **{f"d{i + 1}": f"{fc[k + i]:.0f}/{lost[k + i]:.0f}" for i in range(5)})
    m = p[:, 8:17].mean()
    tap = float(np.maximum(p[:, 8:13] - 57, 0).sum(1).mean())        # one transformer in service, chapter 28
    say("joined", mw=m, two_jobs=4 * m, tap=tap, saved=4 * m + tap, u=(4 * m + tap) * PRICE, tap_free=float((np.maximum(p[:, 8:13] - 57, 0).sum(1) < 0.5).mean()))
    w = d["w"][DAY, START:END] / 12
    say("job under the cap", mwh=w.sum(), u=w.sum() * PRICE, normal=float((d["w"][:, 11:15] / 12).sum(1).mean()))
    return dict(rnd=np.mean(rnd), pick=np.mean(pick), best=np.mean(best))


OUTAGES = [("T03 converter", 46, 30), ("T07 pitch", 18, 6), ("block 11 inverter", 70, 52), ("T11 yaw", 9, 2),
           ("WS2 feeder", 4, 1), ("combiner box", 26, 20), ("T05 gearbox oil", 31, 12), ("T08 brake", 22, 15)]


def waiting() -> None:
    h, w = sum(x[1] for x in OUTAGES), sum(x[2] for x in OUTAGES)
    say("eight stops", hours=h, wait=w, pct=100 * w / h, mean=h / 8, faster=0.5 * (h - w), stock=52 + 20)


# --------------------------------------------------------- F. readiness
def calls() -> None:
    p = 0.7
    say("three names", none=(1 - p) ** 3, some=1 - (1 - p) ** 3)
    say("one mast", none=0.05 + 0.95 * (1 - p) ** 3)
    say("two roads", none=(0.05 + 0.95 * (1 - p) ** 3) * 0.02)
    t = [3, 8, 13]                                                    # minutes until the first, second, third is reached
    say("call time", expected=(p * 3 + 0.3 * p * 8 + 0.09 * p * 13) / (1 - 0.027), worst=t[-1] + 5)
    say("drills", first=68, last=52, plan=57, gain=16)


def heat() -> None:
    t = temperature()
    g = t.reshape(365, 24)
    hot = (g >= 35)
    per = hot.sum(1)
    say("heat", hours=int(hot.sum()), days=int((per > 0).sum()), days4=int((per >= 4).sum()), max=float(g.max()),
        morning=int(hot[:, 5:13].sum()), afternoon=int(hot[:, 11:19].sum()), before11=int(hot[:, 5:11].sum()))
    k = int(np.argmax(g.max(1)))
    say("hottest day", day=k, **{f"h{h}": round(float(g[k, h]), 1) for h in range(5, 20)})


def temperature() -> np.ndarray:
    from plantp import datapack
    return datapack.load_hourly()["t_air_c"].to_numpy()


# ------------------------------------------------- supplementary, books
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    ph = k / n
    c = (ph + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def books(d) -> None:
    for k, n in ((17, 24), (68, 96), (24, 24)):
        lo, hi = wilson(k, n)
        say(f"audit {k}/{n}", share=100 * k / n, lo=100 * lo, hi=100 * hi)
    lost = [0, 0, 120, 0, 36, 0, 410, 0]
    say("containers", hours=sum(lost), avail=100 * (1 - sum(lost) / (8 * 8760)), worst=100 * 410 / sum(lost))
    say("diesel", low_pct=100 * 14 / 100, loaded=65, litre24=0.216 * 80 * 24 / 0.8, tank=622)
    say("filters", per_week=(201 - 175) / 5, weeks=(250 - 201) / ((201 - 175) / 5))
    say("room battery", years=10 / 2 ** ((30 - 20) / 10))
    say("wash", mwh=300, value=300 * PRICE, cost=16400, net=300 * PRICE - 16400, need=16400 / PRICE, raw=156, year=14 * 156)
    say("ro", drop=100 * (1 - 8.9 / 10.0), trigger=9.0, recovery=156 * 0.7)
    say("well", a_month=(54.5 - 48.2) / 11, months=(62 - 54.5) / ((54.5 - 48.2) / 11), last3=(54.5 - 53.4) / 3)
    say("line faults", hours=(410 + 95) / 60, mean=(410 + 95) / 120)
    say("speeds", over=53, passes=160, pct=100 * 53 / 160, new=18, new_all=20, rest=35, rest_pct=100 * 35 / 140)
    say("orders", n=8, bad=4)
    say("protection", right=14, faults=15, dep=100 * 14 / 15, sec=3)
    say("local", all=100 * 2000 / 6050, no_spares=100 * 1880 / 2950)
    say("hours silent", overall=100 * 1873 / (12 * 8760))


def project(d) -> dict:
    """Sheet OP-001: 21 October (index 293), cap 75 MW from 10:00 to 15:00, base case S0."""
    k = 293
    p, f, w = (np.minimum(d["p"][k, 10:15], LIMIT), np.minimum(d["up8"][k, 10:15], LIMIT), d["w"][k, 10:15] / 12)
    for h in range(5):
        say(f"project h{10 + h}", up=f[h], p=p[h], w1=w[h], f_cut=max(f[h] - 75, 0), cut=max(p[h] - 75, 0))
    fc, cut = np.maximum(f - 75, 0), np.maximum(p - 75, 0)
    one = float(w[:3].sum())
    hot = cut > 0
    say("project", f_cut=fc.sum(), cut=cut.sum(), u=cut.sum() * PRICE, one=one, left=cut.sum() - one, u_left=(cut.sum() - one) * PRICE,
        err=0.03 * p[hot].sum(), pct=100 * 0.03 * p[hot].sum() / (cut.sum() - one), late=float(np.minimum(w, np.maximum(w - cut, 0))[3]))
    return dict(fc=fc, cut=cut, one=one)


def restore() -> None:
    say("restore", total=23 + 15 + 15 + 10 + 20 + 15 + 30, parallel=23 + 15 + 15 + 10 + 20 + 30)


def main() -> None:
    d = data()
    staffing(); missing_line(d); day(d); band(d); cost_of_cap(d); two_shifts(d); how_much_room(d); judge(d)
    programme(d); after_cap(d); screen(); silence(); reset(d); w = week(d); claim(d); invoice(d, w["loss"]); service(); sellers(d)
    offers(d); fallback(d); skill(); reserve(d); without_battery(d); night_import(d); stops(d); waiting(); calls(); heat(); books(d); project(d); restore()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
