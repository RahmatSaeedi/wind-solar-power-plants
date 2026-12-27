"""Chapter 59 (rewrite): every number of the capstone that needs more than one
chapter, plus the data of its figures.

Nothing is typed twice: energy comes from chapter 15's hourly model, money from
chapter 21's model, washing from chapter 52, permit water from chapter 29's
sheet, the calendar from chapters 22, 31, 33 and 54. Durations marked "assumed"
belong to this chapter (A-571 to A-575). The other scripts of this folder print
the first draft and are kept only for the mastery tests.

Run from the project root:   python -m companion.ch59.lessons
Writes companion/ch59/expected/lessons.txt and diagrams/data/ch59-r-*.csv.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch59.common import EXPECTED, csv
from companion.ch15 import forecast as fc, lessons as l15, sources as s15
from companion.ch20 import sources as s20
from companion.ch21 import model, sources as s21
from companion.ch22 import lessons as l22
from companion.ch52 import lessons as l52
from plantp import appraisal as ap, finance as fn, yieldmodel as ym

OUT: list[str] = []
PRICE = s21.TERMS["tariff"]
P50, SIGMA = 295.14, 14.81                      # chapters 15 and 16
MONTH_LOSS, MONTH_CASH = 1527.0, 783.0          # chapter 21, one month late


def say(key: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{key}: " + ", ".join(parts))


# ------------------------------------------------------- lesson 2: one hour
def pick_hour() -> int:
    return 6229                                  # 17 September, 13 to 14 h


# [start: hour]
def one_hour(k: int) -> list[tuple[str, float]]:
    """Power (MW) of one hour after each handover, from wind and sun to the
    connection. The hourly series are chapter 15's, built on 10 to 14."""
    y = l15.year()
    w, s = ("w_gross", "w_dens", "w_terr", "w_wake", "w_lt", "w_av"), ("pv_stc", "pv_dc", "pv_clip", "pv_soil", "pv_av")
    rows = [(name, float(y[name][k])) for name in w + s]
    both = float(y["w_av"][k] + y["pv_av"][k])
    rows += [("both", both), ("losses", -float(y["el_loss"][k])), ("own use", -float(y["aux"][k])),
             ("connection", float(y["net"][k]))]
    return rows
# [end: hour]


def hour() -> None:
    k = pick_hour()
    h, v, wd, p, t, _ = s15.hourly_inputs()
    from companion.ch10 import pvyear10
    say("hour", k=k, stamp=str(h.index[k]), v=float(v[k]), wd=float(wd[k]), t=float(t[k]), p=float(p[k]),
        poa=float(np.asarray(pvyear10.poa()["poa"])[k]))
    rows = dict(one_hour(k))
    say("hour chain", **{a.replace(" ", "_"): b for a, b in rows.items()})
    net = rows["connection"]
    amp = net / .95 / (math.sqrt(3) * 132) * 1000
    say("hour money", mwh=net, u=net * PRICE, amps=amp, amps_pf1=net / (math.sqrt(3) * 132) * 1000,
        trafo=(net / .95) / 2, tan=net * math.tan(math.acos(.95)))
    f24, f1 = (float(np.minimum(s20.poc_forecast(x), 100)[k]) for x in (24, 1))
    say("hour forecast", day=f24, one=f1, miss=net - f24)
    say("hour share", installed=net / 110, of_free=net / (rows["w_gross"] + rows["pv_stc"]))


# ------------------------------------------- lesson 3: numbers of energy
def energies() -> None:
    e = s21.energy_series(25, 1.0)
    say("life mean", ch15=float(e.mean()), ch21=float(e.mean() * .99), last=float(e[-1]))
    z = 1.2816
    say("p90", one=P50 - z * SIGMA, p99=P50 - 2.3263 * SIGMA)
    y = l15.year()
    o = float(np.minimum(y["poc"], 100).sum() / 1e3)
    say("without grid outage", gwh=o, net=float(y["net"].sum() / 1e3))
    say("terminals", mv=float(y["mv"].sum() / 1e3), loss=float(y["el_loss"].sum() / 1e3), own=float(y["aux"].sum() / 1e3),
        cut=float(y["curtailed"].sum() / 1e3))


# ------------------------------------- lesson 5: the smallest limit of an hour
LIMITS = {                       # MW at the connection
    "contract": 100.0,
    "voltage help, no banks": 83.0,              # chapter 54
    "one transformer out": 57.0,                 # chapter 18
}


def line_mw(amps: float, pf: float = .95) -> float:
    return math.sqrt(3) * 132 * amps * pf / 1000


def limits() -> None:
    p = l15.year()["net"]
    lim = dict(LIMITS, **{"line, still air at 45 C": line_mw(321.3), "line, worst hour of the year": line_mw(499.5)})
    for n, x in lim.items():
        say(f"limit {n}", mw=x, hours=int((p > x + 1e-9).sum()), gwh=float(np.clip(p - x, 0, None).sum() / 1e3))
    lost = np.clip(p - 83, 0, None).sum() / 1e3
    b = base()
    cap = run(energy_scale=1 - lost / P50)
    bank = run(capex_scale=1 + 560 / CAPEX)
    say("83 or banks", lost=float(lost), money=float(lost * PRICE), npv_cap=cap["npv"] - b["npv"], npv_bank=bank["npv"] - b["npv"],
        irr_cap=100 * cap["equity_irr"], irr_bank=100 * bank["equity_irr"])
    d = np.sort(p)[::-1]
    csv("ch59-r-duration.csv", "h,p", [(i, f"{d[i]:.2f}") for i in list(range(0, 3000, 20)) + list(range(3000, 8760, 80))])


# ---------------------------------------------------- the money model
CAPEX = s21.capex_total(False)
OPEX = sum(s21.OPEX.values()) - 160.0


def run(**over) -> dict:
    """Chapter 21's model, plan without battery, loan sized on this case."""
    return model.run(**{"battery": False, "size_on_case": True, **over})


@lru_cache(maxsize=1)
def base() -> dict:
    return run()


def show(name: str, r: dict, **more) -> None:
    say(name, irr=100 * r["equity_irr"], npv=r["npv"], cover=r["min_dscr"], debt=r["debt"], **more)


# --------------------------------------------- lesson 12: all corrections
# [start: stack]
def corrections() -> dict[str, dict[str, float]]:
    """GWh a year that model 15.1 leaves out, in three cases. Dust, failures
    and night programme change with the case; the others are one-sided facts."""
    clean = l52.hours()["pv_deg"].sum() / (1 - .0143) / 1e3
    dust = {n: clean * (l52.soiling(t)[1] - .0143) for n, t in (("mild", .04), ("middle", .08), ("severe", .12))}
    allow = sum(float(l52.hours()[a].sum() - l52.hours()[b].sum()) for a, b in (("w_lt", "w_av"), ("pv_deg", "pv_av")))
    fail = {n: (sum(l52.budget(spare).values()) - allow) / 1e3 for n, spare in (("mild", True), ("middle", True), ("severe", False))}
    light = light_loss()
    return {n: {"own use": 1.14, "sky masking": .35, "electrical losses": e, "failures and service": fail[n],
                "dust": dust[n], "first light": light * f, "quiet nights": q}
            for n, e, f, q in (("mild", .45, 0, .79), ("middle", 2.3, 1, .79), ("severe", 3.5, 1, 4.34))}
# [end: stack]


def light_loss(share: float = .011) -> float:
    y = l15.year()
    after = ym.plant_end(y["w_av"], y["pv_av"] * (1 - share), l15.CFG, y["outage"])[1]
    return float(y["net"].sum() - after.sum()) / 1e3


COSTS = dict(civil=1040.0, banks=560.0, livelihood=1576.0)   # once: chapters 29, 54, 22
NEIGHBOURS, WASH, WASH_BUDGET = 270.0, 16.38, 140.0          # a year: chapters 33, 52, 21
WASHES = dict(mild=14, middle=6, severe=4)                   # triggers of 4, 8 and 12 %


def yearly(washes: int) -> float:
    """k u a year beside chapter 21's budget, which already holds 140 for washing."""
    return NEIGHBOURS + WASH * washes - WASH_BUDGET


def case(name: str, p80: bool = False, gwh: float = 0.0, once: float = 0.0, each: float = 0.0,
         washes: int | None = None, cost: float = 0.0, **over) -> dict:
    """One run after the corrections of `name`. More news: gwh lost a year,
    k u once, k u each year, a share on the whole building cost."""
    if name:
        gwh, once = gwh + sum(corrections()[name].values()), once + sum(COSTS.values())
        each += yearly(WASHES[name] if washes is None else washes)
    up = (158_443 / 156_450 - 1 if p80 else 0.0) + cost      # chapter 22, spread of the building cost
    return run(**{"energy_scale": 1 - gwh / P50, "capex_scale": 1 + once / CAPEX + up, "opex_scale": 1 + each / OPEX, **over})


def bisect(f, lo: float, hi: float, n: int = 40) -> float:
    """f(lo) and f(hi) have different signs."""
    a = f(lo) > 0
    for _ in range(n):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if (f(m) > 0) == a else (lo, m)
    return (lo + hi) / 2


def least_price(name: str, p80: bool = False, goal: float = .10) -> float:
    return bisect(lambda x: case(name, p80, tariff=x)["equity_irr"] - goal, 55, 85)


def full_loan_price(name: str) -> float:
    full = s21.TERMS["max_gearing"] * 1.06 * CAPEX
    return bisect(lambda x: case(name, tariff=x)["debt"] - .9999 * full, 55, 85)


def delayed(eq, m: float) -> float:
    """Owner's return when every payment after the building moves m months and
    the owner carries the cash of the gap (chapter 21, one month: 783)."""
    t = np.arange(len(eq), dtype=float)
    t[2:] += m / 12
    gap = MONTH_CASH * m
    return bisect(lambda x: float((eq / (1 + x) ** t).sum() - gap / (1 + x) ** (1 + m / 12)), -.05, .5, 60)


# [start: committee]
PERMIT_GWH = .865                                # lesson 9: four washes instead of six


def committee(wait: float | None = None, name: str = "middle", **news) -> dict:
    """The case that goes to the committee: all corrections, the permit of
    150 m3 a month (four washes) and the wait for the bird survey."""
    m = -turbines(0)["float"] if wait is None else wait
    if name == "middle":
        news = {"washes": 4, **news, "gwh": news.get("gwh", 0.0) + PERMIT_GWH}
    r = case(name, **news)
    return dict(irr=100 * delayed(r["eq_cash"], m), npv=r["npv"] - m * MONTH_LOSS, cover=r["min_dscr"], debt=r["debt"])


def least(goal: float = 10.0, **news) -> float:
    return bisect(lambda x: committee(**{**news, "tariff": x})["irr"] - goal, 50, 110)
# [end: committee]


def put(label: str, /, price: bool = True, **news) -> dict:
    r = committee(**news)
    say(label, **r, **({"least": least(**news)} if price else {}))
    return r


def stack() -> None:
    show("base", base(), equity=base()["equity"])
    for n, t in (("mild", .04), ("middle", .08), ("severe", .12)):
        assert l52.soiling(t)[0] == WASHES[n]
    for n, c in corrections().items():
        say(f"gone {n}", total=sum(c.values()), left=P50 - sum(c.values()), share=100 * sum(c.values()) / P50,
            **{k.replace(" ", "_"): float(v) for k, v in c.items()})
        show(f"all {n}", case(n), yearly=yearly(WASHES[n]))
        say(f"least price {n}", ten=least_price(n), ten_p80=least_price(n, True))
    say("least price base", ten=least_price(""), full=full_loan_price(""), margin=PRICE - least_price(""))
    say("extras", capex=sum(COSTS.values()), share=100 * sum(COSTS.values()) / CAPEX, yearly=yearly(6), yearly4=yearly(4))
    b = base()["npv"]
    r1, r2, r3 = (b - run(**k)["npv"] for k in (dict(energy_scale=1 - 1 / P50), dict(capex_scale=1 + 1000 / CAPEX), dict(opex_scale=1 + 100 / OPEX)))
    say("rates", gwh=r1, thousand=r2, opex100=r3, income=r1 / 70)
    steps = [("base", b)]
    e = 0.0
    for k, v in corrections()["middle"].items():
        e += v
        steps.append((k, case("", gwh=e)["npv"]))
    steps.append(("cost", case("", gwh=e, once=sum(COSTS.values()))["npv"]))
    steps.append(("yearly", case("middle")["npv"]))
    steps.append(("permit", committee(0)["npv"]))
    steps.append(("wait", committee()["npv"]))
    say("steps", **{k.replace(" ", "_"): float(v) for k, v in steps})
    rows, last = [], 0.0
    for _, v in steps:
        rows.append((f"{v / 1e3:.3f}", f"{(last - v) / 1e3 if last else 0:.3f}"))
        last = v
    csv("ch59-r-stack.csv", "left,gone", rows)
    # with the battery, the same middle case
    gone = sum(corrections()["middle"].values())

    def battery(gwh, each):
        return model.run(battery=True, size_on_case=True, energy_scale=1 - gwh / P50, opex_scale=1 + each / (OPEX + 160),
                         capex_scale=1 + sum(COSTS.values()) / s21.capex_total(True))
    show("all middle, with battery", battery(gone, yearly(6)))
    say("committee, with battery", irr=100 * delayed(battery(gone + PERMIT_GWH, yearly(4))["eq_cash"], -turbines(0)["float"]))


# --------------------------------------------------- lesson 13: two together
def pairs() -> None:
    e0 = P50 - sum(corrections()["middle"].values()) - PERMIT_GWH
    say("committee energy", gwh=e0, income10=e0 * least() / 1000, spare=100 * (1 - least() / PRICE), over=100 * (PRICE / least() - 1))
    for d, p in ((.01, 70.), (0, 69.3), (.01, 69.3)):
        put(f"energy -{100 * d:.0f} %, price {p}", price=False, gwh=d * e0, tariff=p)
    rows = []
    for e in np.arange(255, 301, 5):
        rows.append((int(e), f"{least(gwh=e0 - e):.2f}"))
        say(f"turning price at {e} GWh", ten=float(rows[-1][1]))
    csv("ch59-r-line.csv", "e,ten", rows)
    for m in (0, 2, 3, 6, 12):
        put(f"wait of {m} months", price=False, wait=m)
    put("two more months", price=False, wait=-turbines(0)["float"] + 2)
    put("two more months, price 69.3", price=False, wait=-turbines(0)["float"] + 2, tariff=69.3)


# --------------------------------------------- lesson 14: how far, how far can
def distances() -> None:
    """For each input: how far to a return of 10 %, everything else as in the
    committee case; and the one-sided 90 % distance that it can move."""
    e0 = P50 - sum(corrections()["middle"].values()) - PERMIT_GWH
    o0 = OPEX + yearly(4)
    more = 1 + sum(COSTS.values()) / CAPEX
    w = -turbines(0)["float"]
    turn = {"price": 1 - least() / PRICE,
            "energy": bisect(lambda x: committee(gwh=x * e0)["irr"] - 10, 0, .3),
            "cost": bisect(lambda x: committee(cost=x * more)["irr"] - 10, 0, .5),
            "running cost": bisect(lambda x: committee(each=x * o0)["irr"] - 10, 0, 1.5),
            "interest": bisect(lambda x: committee(rate=.06 + x)["irr"] - 10, 0, .05),
            "delay": bisect(lambda m: committee(w + m)["irr"] - 10, 0, 24)}
    reach = {"energy": 1.2816 * .036, "cost": 161_149 / 156_450 - 1, "running cost": .10, "interest": .01, "delay": 7943 / MONTH_LOSS}
    say("chance energy alone", p=chance(turn["energy"]))
    for n, x in turn.items():
        r = reach.get(n)
        say(f"distance {n}", turn=float(x), can=r if r else "nobody knows", ratio=float(x / r) if r else "-")


def chance(x: float) -> float:
    """That the long-term mean energy is more than the share x below the median."""
    return .5 * math.erfc(x / .036 / math.sqrt(2))


# ------------------------------------------------ lessons 6 and 7: calendar
NOW = 30                                         # month of chapter 22; 1 March 2027
GOAL = 18                                        # operation on 1 September 2028; the building permit ends the same month (48)
CAMPAIGN = 174 / 30.4                            # chapter 31, median, one crane
FOUND, TEST = 2.0, 1.0                           # assumed: first foundations; last turbine tested


SUPPLY = 22 + 18 - NOW                           # slot reserved in month 22, 18 months to deliver


def turbines(n_free: int, survey: float = 12.0, supply: float = SUPPLY) -> dict:
    """Months from now to the last tested turbine when n_free of the twelve
    may be built before the bird count ends. One crane."""
    per = CAMPAIGN / 12
    if n_free == 0:
        start = max(survey + FOUND, supply)
        end = start + 12 * per
        return dict(start=start, end=end, ready=end + TEST, float=GOAL - end - TEST)
    first = max(FOUND, supply)
    done = first + n_free * per
    start = max(done, survey + FOUND) if n_free < 12 else done
    end = start + (12 - n_free) * per
    return dict(start=first, first_done=done, second=start, end=end, ready=end + TEST, float=GOAL - end - TEST)


def calendar() -> None:
    a, b, c = turbines(0), turbines(8), turbines(12)
    for n, x in (("all wait", a), ("eight first", b), ("none waits", c)):
        say(f"calendar {n}", **x)
    say("calendar no slot", **turbines(0, supply=18.0))
    put("no slot", wait=-turbines(0, supply=18.0)["float"])
    m = case("middle")["eq_cash"]
    say("wait costs", months=-a["float"], ku=-a["float"] * MONTH_LOSS, cash=-a["float"] * MONTH_CASH,
        irr=100 * delayed(m, -a["float"]), before=100 * delayed(m, 0), idle=b["second"] - b["first_done"], idle_days=30.4 * (b["second"] - b["first_done"]))
    say("transformer", order=18, ready=18 + 24, now=NOW, months=18 + 24 - NOW, first_power=12)
    say("net now", close=NOW, operation=NOW + GOAL)
    net = {"answer zero voltage": (2, []), "grid study": (2, ["answer zero voltage"]), "bird count": (12, []),
           "foundations": (FOUND, ["bird count"]), "erection": (CAMPAIGN, ["foundations"]), "tests": (TEST, ["erection"])}
    total, crit, slack = ap.critical_path(net)
    say("net", months=float(total), crit="+".join(crit).replace(" ", "_"))


# ------------------------------------------------ lesson 9: the permit
WASH_M3, OTHER_M3 = 156.0, 1095.0                # chapter 29: one wash; everything else, a year


def soiling_median(washes: int, years: int = 300) -> float:
    """Median share lost to dust in years where the best trigger gives that
    many washes (chapter 52's rule, other years of rain)."""
    out = []
    for seed in range(years):
        runs = [e for k, e in (l52.soiling(t, seed) for t in np.arange(.05, .20, .01)) if k == washes]
        if runs:
            out.append(min(runs))
    return float(np.median(out))


def permit() -> None:
    for m in (200, 180, 150, 120):
        say(f"permit {m}", year=12 * m, left=12 * m - OTHER_M3, washes=(12 * m - OTHER_M3) / WASH_M3)
    clean = l52.hours()["pv_deg"].sum() / (1 - .0143) / 1e3
    med = {n: soiling_median(n) for n in (4, 5, 6)}
    say("dust share", **{f"w{n}": 100 * x for n, x in med.items()}, clean=float(clean))
    g = clean * (med[4] - med[6])
    say("six to four", gwh=float(g), money=float(g * PRICE), saved=2 * 16.38, water=2 * WASH_M3,
        per_m3=float((g * PRICE - 2 * 16.38) * 1000 / (2 * WASH_M3)))
    assert abs(g - PERMIT_GWH) < 1e-3
    r0, r1, r2 = case("middle"), case("middle", gwh=g), case("middle", gwh=g, washes=4)
    show("before permit", r0)
    show("energy only", r1, d_npv=r1["npv"] - r0["npv"])
    show("after permit", r2, d_npv=r2["npv"] - r0["npv"], d_irr=100 * (r2["equity_irr"] - r0["equity_irr"]))


# --------------------------------------------- lesson 10: a year of records
def update(a: float, b: float, failures: int, exposure: float) -> tuple[float, float]:
    """Belief a/b (a failures in b unit-years) after new records."""
    return a + failures, b + exposure


def records() -> None:
    from scipy.stats import gamma
    a, b = 2.0, 4.0                              # 0.5 a year, worth four unit-years (assumed)
    say("belief", mean=a / b, low=float(gamma.ppf(.05, a, scale=1 / b)), high=float(gamma.ppf(.95, a, scale=1 / b)))
    for n, (f, x) in {"nine in ten": (9, 10.), "one in ten": (1, 10.), "two in one": (2, 1.), "one hundred": (90, 100.)}.items():
        a1, b1 = update(a, b, f, x)
        say(f"records {n}", mean=a1 / b1, low=float(gamma.ppf(.05, a1, scale=1 / b1)), high=float(gamma.ppf(.95, a1, scale=1 / b1)),
            alone=f / x)
    sun = float(l52.hours()["pv_deg"].sum())
    a1, b1 = update(a, b, 9, 10.)
    extra = (a1 / b1 - .5) * 72 / 8760 * sun
    say("energy of the rate", mwh=extra, ku=extra * PRICE / 1000, npv=extra / 1000 * 656, share=100 * extra / 295140)
    grid = np.linspace(.01, 1.8, 90)
    csv("ch59-r-belief.csv", "x,old,new,alone", [(f"{x:.3f}", f"{gamma.pdf(x, a, scale=1 / b):.4f}", f"{gamma.pdf(x, a1, scale=1 / b1):.4f}",
                                                 f"{gamma.pdf(x, 10, scale=1 / 10):.4f}") for x in grid])


# --------------------------------------------- lesson 11: worth of a forecast
def bill(plan, real) -> tuple[float, float, float]:
    """k u a year: short hours cost 30, long hours 10 a MWh (chapter 20)."""
    d = np.asarray(real) - np.asarray(plan)
    s, g = float(np.clip(-d, 0, None).sum()), float(np.clip(d, 0, None).sum())
    return (30 * s + 10 * g) / 1000, s, g


def forecast() -> None:
    real = l15.year()["net"]
    clean = lambda x: np.clip(np.minimum(x, 100), 0, None)
    plans = {"nothing: mean of the hour and month": None, "yesterday": np.roll(real, 24),
             "day ahead": clean(s20.poc_forecast(24)), "six hours": clean(s20.poc_forecast(6)), "one hour": clean(s20.poc_forecast(1))}
    m = np.asarray(l15.year()["month"])
    h = np.arange(8760) % 24
    mean = np.zeros(8760)
    for i in range(12):
        for j in range(24):
            q = (m == i) & (h == j)
            mean[q] = real[q].mean()
    plans["nothing: mean of the hour and month"] = mean
    got = {}
    for n, x in plans.items():
        k, s, g = bill(x, real)
        got[n] = k
        say(f"plan {n}", ku=k, short=s, long=g, rmse=float(np.sqrt(np.mean((real - x) ** 2))), per_mwh=k * 1000 / float(real.sum()))
    day = plans["day ahead"]
    best = min(((bill(np.clip(day + d, 0, 100), real)[0], d) for d in np.arange(-20, 10.1, .5)))
    say("day ahead, offer lower", ku=best[0], shift=float(best[1]))
    say("worth", over_yesterday=got["yesterday"] - got["day ahead"], hour_over_day=got["day ahead"] - got["one hour"],
        price=got["day ahead"] * 1000 / float(real.sum()))
    for n in ("day ahead", "one hour"):
        put(f"we pay the bill, {n}", each=got[n])
        say(f"bill as price, {n}", simple=got[n] / 286.49, worth=got[n] * 10.36 / 9.3 / 286.49)
    w, pv, *_ = fc.truth()
    wf, pf = fc.nwp(24)
    a, b, c = (float(np.sqrt(np.mean(x ** 2))) for x in (w - wf, pv - pf, w + pv - wf - pf))
    say("errors", wind=a, sun=b, both=c, root=math.hypot(a, b), half_sun=math.hypot(a, b / 2), half_wind=math.hypot(a / 2, b))
    csv("ch59-r-plan.csv", "n,ku", [(i, f"{got[n]:.0f}") for i, n in enumerate(plans)])


# ------------------------------------------------ lesson 16: three countries
def countries() -> None:
    from companion.ch55 import register as r5
    from companion.ch56 import register as r6
    from companion.ch57 import register as r7
    for n, r in (("Iran", r5), ("Afghanistan", r6), ("Tajikistan", r7)):
        c = r5.counts(r.FACTS)
        say(f"country {n}", rows=len(r.FACTS), known=c[r5.V], ask=c[r5.T], project=c[r5.P], closed=c[r5.C], share=100 * c[r5.V] / len(r.FACTS))


# --------------------------------------------------------------- exercises
WIND_UNIT = s21.CAPEX["wind 60 MW"] / 12 * 1.05


def exercises() -> None:
    put("eleven turbines", gwh=14.9, once=-WIND_UNIT)
    say("one turbine", saved=WIND_UNIT)
    put("price 67", price=False, tariff=67.0)
    put("price at the limit", price=False, tariff=least())
    put("banks of ten", once=2 * (100 + 30 * 10) - 560)
    put("interest 7", rate=.07)
    put("price up one", price=False, tariff=71.0)
    put("price up two, interest 7", price=False, tariff=72.0, rate=.07)
    put("quiet nights later", gwh=3.55)


# ------------------------------------------------------- lesson 18: verdict
def fund() -> dict:
    """124 k u a year from year 1 instead of one payment in year 25 (chapter 53)."""
    r = case("middle", gwh=PERMIT_GWH, washes=4, each=124.0)
    eq = r["eq_cash"].copy()
    eq[-1] += r["decom"][-1]
    return dict(irr=100 * delayed(eq, -turbines(0)["float"]))


def shifted(years: int, lost: float) -> dict:
    """Nothing ordered before all conditions are met: the whole project starts
    later, building and running costs grow 2.5 % a year, the price stays 70 and
    the wait for the birds costs nothing."""
    f = 1.025 ** years
    e = 1 - (sum(corrections()["middle"].values()) + PERMIT_GWH) / P50
    r = run(energy_scale=e, capex_scale=(1 + sum(COSTS.values()) / CAPEX) * f + lost / CAPEX,
            opex_scale=(1 + yearly(4) / OPEX) * f, repl_scale=f, merchant_scale=f)
    return dict(irr=100 * r["equity_irr"], npv=r["npv"], cover=r["min_dscr"])


def verdict() -> None:
    v = put("verdict middle")
    put("verdict cost at P80", p80=True)
    put("verdict severe", name="severe")
    k = bill(np.clip(np.minimum(s20.poc_forecast(24), 100), 0, None), l15.year()["net"])[0]
    put("verdict, imbalance on us", each=k)
    put("verdict, letters of DEV-001", gwh=1.5, once=1800 + 1203 + 1700 - COSTS["livelihood"])
    put("verdict, noise reserve", each=304.0)
    say("verdict, closing fund", **fund())
    put("verdict, 1000 once", once=1000.0)
    more = 1 + sum(COSTS.values()) / CAPEX
    e0 = P50 - sum(corrections()["middle"].values()) - PERMIT_GWH
    put("energy 1 % less", price=False, gwh=.01 * e0)
    put("cost 1.5 % more", price=False, cost=.015 * more)
    put("both", gwh=.01 * e0, cost=.015 * more)
    say("wait for all, slots kept a year", **shifted(1, 0))
    say("wait for all, slots lost", **shifted(2, 5600))
    say("wait, money already spent, 12 months", **committee(12))
    say("value at the limit", npv=committee(tariff=least())["npv"], now=v["npv"])


def project() -> None:
    """Three letters of the reader's sheet DEF-001: price 72.5 with deviations on
    us (corrected an hour ahead), building 1,500 cheaper, one turbine moved."""
    b1 = bill(np.clip(np.minimum(s20.poc_forecast(1), 100), 0, None), l15.year()["net"])[0]
    r = put("project", gwh=.6, once=-1500.0, each=b1, tariff=72.5)
    x = bisect(lambda x: committee(gwh=.6 + x * 285.9, once=-1500.0, each=b1, tariff=72.5)["irr"] - 10, 0, .1)
    say("project margin", energy=x, chance=chance(x), irr=r["irr"])


def studio() -> None:
    """The letter of the studio: 71 u/MWh, deviations on the buyer, five per cent
    of the five wet months not taken and not paid."""
    e0 = P50 - sum(corrections()["middle"].values()) - PERMIT_GWH
    cut = .42 * .05
    more = 1 + sum(COSTS.values()) / CAPEX
    L = dict(gwh=cut * e0)
    put("offer", tariff=71.0, **L)
    put("offer, cost at P80", tariff=71.0, p80=True, **L)
    put("offer, cap of ten per cent", tariff=71.0, gwh=2 * cut * e0)
    put("offer at 70", price=False, tariff=70.0, **L)
    put("offer at 74", price=False, tariff=74.0, **L)
    put("offer at 74, energy at P90", price=False, tariff=74.0, gwh=(1 - (1 - cut) * (1 - 1.2816 * .036)) * e0)
    x = bisect(lambda x: committee(tariff=71.0, gwh=(1 - (1 - cut) * (1 - x)) * e0)["irr"] - 10, 0, .2)
    c = bisect(lambda c: committee(tariff=71.0, cost=c * more, **L)["irr"] - 10, 0, .2)
    q = bisect(lambda q: committee(tariff=71.0, gwh=.42 * q * e0)["irr"] - 10, 0, .5)
    say("offer margins", energy=x, cost=c, cap=q, chance=chance(x), worth=71 * (1 - cut))
    put("energy 2 % less", price=False, gwh=.02 * e0)


def main() -> None:
    for f in (hour, energies, limits, stack, pairs, distances, calendar, permit, records, forecast, countries, exercises, verdict, project, studio):
        OUT.append(f"-- {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
