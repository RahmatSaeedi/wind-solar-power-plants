"""Chapter 57, all numbers of the rewritten lessons in one run.

    python -m companion.ch57.lessons

Writes companion/ch57/expected/lessons.txt and diagrams/data/ch57-r-*.csv.
Clauses come from the texts named in register.py. Durations, the permitted
share, the price in dollars, the exchange path, distances and the measured
week are TEACHING values. The older scripts of this folder are kept.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch21 import model
from companion.ch55 import lessons as c55
from companion.ch57 import register
from companion.ch57.common import DATA, EXPECTED, csv
from companion.ch57.sources import APPROVALS

OUT: list[str] = []


def say(name: str, /, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}" for k, v in kw.items()))


# ------------------------------------------------------------- the season
MONTHS = [tuple(float(x) for x in s.split(",")) for s in
          (DATA / "ch15-monthly.csv").read_text(encoding="utf-8").split("\n")[1:] if s]
SUMMER, WINTER = (5, 6, 7, 8, 9), (10, 11, 12, 1, 2, 3)      # high water: teaching
NET = sum(m[3] for m in MONTHS)


def share(months) -> float:
    return sum(m[3] for m in MONTHS if m[0] in months) / NET


def kept_water(mwh: float, head: float = 200, eta: float = .9) -> float:
    """m3 that stay behind the dam when mwh come from somewhere else."""
    return mwh * 3.6e9 / (1000 * 9.81 * head * eta)


def season() -> None:
    say("year", net=NET, summer=share(SUMMER), winter=share(WINTER), gwh_summer=share(SUMMER) * NET,
        gwh_winter=share(WINTER) * NET)
    say("water kept", per_100mwh=kept_water(100), per_mwh=kept_water(1), at100m=kept_water(100, 100))
    csv("ch57-r-season.csv", "month,net", [(int(m[0]), round(m[3], 2)) for m in MONTHS])


# --------------------------------------------------------- who pays for stop
BASE = model.run(battery=False)
PERMITTED = .02                                   # teaching; the text has no number


# [start: stop]
def stopped(cut: float, paid_above: float | None, grid: float = 0.0) -> dict:
    """cut: share of the May-Sep energy the dispatcher refuses.
    paid_above: share of the year without pay (None: nothing is ever paid).
    grid: part of the cut that comes from the transmission network."""
    year = cut * share(SUMMER)
    if paid_above is None:
        lost = year
    else:                                         # network cuts are never paid
        lost = grid * year + min((1 - grid) * year, paid_above)
    r = model.run(battery=False, debt=BASE["debt"], curtail_extra=lost)
    return dict(year=year, lost=lost, dscr=r["min_dscr"], irr=r["equity_irr"])
# [end: stop]


def curtail() -> None:
    say("base", debt=BASE["debt"], irr=BASE["equity_irr"], dscr=BASE["min_dscr"], revenue1=BASE["revenue"][0])
    rows = []
    for c in (0, .1, .2, .3, .4):
        a, b, g = stopped(c, None), stopped(c, PERMITTED), stopped(c, PERMITTED, .5)
        say(f"cut {c:.0%}", year=a["year"], gwh=a["year"] * NET, money=a["year"] * NET * 70, a_dscr=a["dscr"],
            a_irr=a["irr"], b_dscr=b["dscr"], b_irr=b["irr"], half_dscr=g["dscr"], half_irr=g["irr"], half_lost=g["lost"])
    for c in np.arange(0, .61, .05):
        rows.append((round(100 * c), *(round(stopped(c, *a)["dscr"], 4) for a in ((None,), (PERMITTED,), (PERMITTED, .5)))))
    csv("ch57-r-stop.csv", "cut,rules,contract,half", rows)
    for limit in (1.10, 1.05):
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if stopped(mid, None)["dscr"] > limit else (lo, mid)
        say(f"summer cut for {limit}", cut=lo, year=lo * share(SUMMER))
    say("permitted hours", at2=PERMITTED * NET, hours=PERMITTED * NET * 10)
    for p in (0, .02, .05):
        say(f"permitted {p}", **stopped(.2, p))


# ------------------------------------------------------------ dollar price
RATE, USD, HOME, INDUSTRY = 9.2027, 40.0, .4137, .9465


def cost(year: float, weaker: float) -> float:
    """TJS/kWh the buyer pays in a later year."""
    return USD / 1000 * RATE * (1 + weaker) ** year


def crossing(weaker: float, tariff: float = HOME) -> float:
    return math.log(tariff / cost(0, 0)) / math.log(1 + weaker)


def buyer() -> None:
    say("our share of the country", energy=NET / 24000, spread=(cost(10, .06) - HOME) * NET / 24000, one_unit=NET)
    say("today", cost=cost(0, 0), share=cost(0, 0) / HOME, industry=cost(0, 0) / INDUSTRY, left=HOME - cost(0, 0))
    for w in (.03, .06):
        say(f"weaker {w}", cross=crossing(w), y5=cost(5, w), y10=cost(10, w), y15=cost(15, w), y25=cost(25, w),
            industry=crossing(w, INDUSTRY))
    say("tariff growth needed", y15=(cost(15, .06) / cost(0, 0)) ** (1 / 15) - 1, gap10=cost(10, .06) - HOME)
    csv("ch57-r-buyer.csv", "year,flat,three,six", [(y, *(round(cost(y, w), 4) for w in (0, .03, .06))) for y in range(11)])


# --------------------------------------------------------------- approvals
TASKS = {k: (v["months"], v["after"]) for k, v in APPROVALS.items()}
LATE_LAND = {**TASKS, "S7": (TASKS["S7"][0], ["S2", "S6"])}      # reading of Code 2299, article 85(4)
LOAN, CREW, BUILD, OPINION = 4.0, 1.0, 18.0, 12.0                # months, as in chapters 55 and 56


# [start: months]
def many_plans(tasks: dict, runs: int = 20000, seed: int = 57, margin: bool = False) -> tuple:
    """Every duration between 0.8 and 2 times the plan, most likely the plan.
    Returns the total length of every run and how often a step was critical."""
    rng = np.random.default_rng(seed)
    d = {k: rng.triangular(.8 * m, m, 2 * m, runs) for k, (m, _) in tasks.items()}
    end: dict = {}
    for k in sorted(tasks, key=lambda s: int(s[1:])):
        end[k] = d[k] + np.max([end[p] for p in tasks[k][1]] or [np.zeros(runs)], axis=0)
    total = np.max(list(end.values()), axis=0)
    must = {k: total.copy() for k in tasks}       # latest finish, backwards
    for k in reversed(list(end)):
        for p in tasks[k][1]:
            must[p] = np.minimum(must[p], must[k] - d[k])
    if margin:                                    # months left when the plant is built
        return total, end["S6"] + BUILD + OPINION - (total + LOAN + CREW + BUILD)
    return total, {k: float(np.mean(must[k] - end[k] < 1e-9)) for k in tasks}
# [end: months]


def approvals() -> None:
    total, crit, slack = c55.network(TASKS)
    say("network", total=total, crit=">".join(crit), **slack)
    for late in ({"S1": 3}, {"S6": 4}, {"S8": 3}, {"S7": 3}, {"S3": 3}, {"S6": -2}, {"S6": -3}):
        t = c55.network(TASKS, late)
        say(f"change {late}", total=t[0], crit=">".join(t[1]))
    m, often = many_plans(TASKS)
    say("runs", p10=np.percentile(m, 10), p50=np.percentile(m, 50), p80=np.percentile(m, 80), p90=np.percentile(m, 90),
        mean=m.mean(), within=float(np.mean(m <= 16)), mean_factor=(.8 + 1 + 2) / 3)
    say("mean durations", total=c55.network({k: (d * 3.8 / 3, p) for k, (d, p) in TASKS.items()})[0])
    say("critical", **often)
    say("branches", expertise=often["S8"], ecology=often["S6"], grid=often["S5"], land=often["S11"], contract=often["S3"],
        permit=often["S10"])
    h, edges = np.histogram(m, bins=np.arange(14, 34, 1))
    csv("ch57-r-months.csv", "month,share", [(a + .5, round(100 * x / len(m), 3)) for a, x in zip(edges, h)])
    total2, crit2, slack2 = c55.network(LATE_LAND)
    say("land after the conclusion", total=total2, crit=">".join(crit2), **slack2)
    m2, _ = many_plans(LATE_LAND)
    say("runs, land after", p50=np.percentile(m2, 50), p90=np.percentile(m2, 90))
    h2, _ = np.histogram(m2, bins=edges)
    csv("ch57-r-months2.csv", "month,share", [(a + .5, round(100 * x / len(m2), 3)) for a, x in zip(edges, h2)])
    for name, tasks, t0 in (("parallel", TASKS, total), ("after", LATE_LAND, total2)):
        left = many_plans(tasks, margin=True)[1]
        start = t0 + LOAN + CREW
        say(f"calendar {name}", start=start, cod=start + BUILD, left=12 + BUILD + OPINION - start - BUILD,
            median=np.median(left), negative=float(np.mean(left < 0)))
    # the environmental report begun at month 3, during the auction
    early = {**TASKS, "S0": (3.0, []), "S6": (6.0, ["S0"])}
    say("report early", total=c55.network(early)[0], crit=">".join(c55.network(early)[1]))


# ------------------------------------------------------------------- land
def clocks(lease: float, sign: float = 13.0, build: float = BUILD, contract: float = 25.0, start: float = 21.0) -> dict:
    """Months and years. The lease starts at `sign`; work starts at `start` and takes `build` months."""
    cod = start + build
    end = sign + 12 * lease
    return dict(cod=cod, run=(end - cod) / 12, missing=contract - (end - cod) / 12, after_loan=(end - cod) / 12 - 15)


def terms(**new) -> dict:
    old = {k: model.T[k] for k in new}
    model.T.update(new)
    try:
        return model.run(battery=False, debt=BASE["debt"])
    finally:
        model.T.update(old)


def land() -> None:
    say("lease 20", **clocks(20))
    say("lease 50", **clocks(50))
    say("lease 20, land after", **clocks(20, sign=16, start=23))
    r = terms(ppa_years=25)
    cash = r["eq_cash"]
    keep = np.array(cash, dtype=float)
    run = clocks(20)["run"]
    last = int(run)
    cut = keep[: last + 1 + (len(keep) - 25)].copy()
    cut[-1] *= run - last                         # the lease ends inside a year
    from scipy.optimize import brentq
    irr = lambda c: brentq(lambda x: sum(v / (1 + x) ** i for i, v in enumerate(c)), -.5, 1)
    say("owner", full=irr(keep), short=irr(cut), years=last, n=len(keep), lost=float(keep.sum() - cut.sum()))
    for y in (15, 20, 25):
        t = terms(ppa_years=y)
        say(f"contract {y}", irr=t["equity_irr"], dscr=t["min_dscr"])
    for d in (45, 90, 180):
        t = terms(receivable_days=d)
        say(f"paid after {d}", irr=t["equity_irr"], dscr=t["min_dscr"])
    v = model.run(battery=False, debt=BASE["debt"], capex_scale=1.10)
    say("ten per cent on the purchase", irr=v["equity_irr"], dscr=v["min_dscr"], equity=v["equity"] - BASE["equity"])


# ------------------------------------------------------------------- route
KM = 7.06


def far(kv: float, km: float, p: float = 100.0) -> dict:
    x = c55.line_case(kv, p=p)
    return dict(amps=x["amps"], loading=x["loading"], drop=x["drop"] * km / KM, year=x["year"] * km / KM)


def price_for(extra: float, irr: float = .10, lost: float = 0) -> float:
    """Lowest first-year price for the owner's return: extra k u on the purchase, share of the year lost."""
    base = float(BASE["capex"]) if np.ndim(BASE["capex"]) == 0 else float(np.sum(BASE["capex"]))
    lo, hi = 50.0, 90.0
    for _ in range(40):
        mid = (lo + hi) / 2
        r = model.run(battery=False, tariff=mid, size_on_case=True, capex_scale=1 + extra / base,
                      curtail_extra=lost)
        lo, hi = (mid, hi) if r["equity_irr"] < irr else (lo, mid)
    return lo


def bid() -> None:
    say("capex", total=np.sum(BASE["capex"]))
    p0 = price_for(0)
    for km in (3, KM, 20.6):
        x = (km - KM) * 450
        say(f"price with {km} km", extra=x, price=price_for(x), more=price_for(x) - p0)
    for name, lost in (("full", 0.0), ("with pay", PERMITTED), ("no pay", .2 * share(SUMMER))):
        p = price_for(0, lost=lost)
        r = model.run(battery=False, size_on_case=True, curtail_extra=lost)
        say(f"reading {name}", lost=lost, price=p, more=p - p0, loan70=r["debt"], irr70=r["equity_irr"], dscr70=r["min_dscr"])


def route() -> None:
    say("fields", keys="/".join(c55.line_case(132)))
    for kv in (110, 132, 220):
        for km in (3, KM, 18, 20.6):
            say(f"line {kv} {km}", **far(kv, km))
    for half in (3, 5, 8):
        say(f"detour {half}", km=2 * math.hypot(9, half), more=2 * math.hypot(9, half) - 18)
    d = 2 * math.hypot(9, 5) - 18
    say("detour 5 at 220", mwh=far(220, 1)["year"] * d, money=far(220, 1)["year"] * d * 70 / 1000, build=450 * d)


# ------------------------------------------------------------------- quake
W, HALF, HEIGHT, MU = 95 * 9.81, 2.25, 2.0, .3        # chapter 30, transformer
ZONES = {"7": .1, "8": .2, "9": .4, "over 9": .6}      # SNiP RT 22-07-2018, item 21


def quake() -> None:
    say("weight", kn=W, friction=MU * W, resist=W * HALF, tips=HALF / HEIGHT, slides=MU)
    rows = []
    for z, a in ZONES.items():
        v = 2.5 * a * W
        say(f"zone {z}", sa=2.5 * a, shear=v, moment=v * HEIGHT, slides=v > MU * W, tips=v * HEIGHT > W * HALF, to_ch30=a / .25,
            anchor=v / 8)
        rows.append((z.replace("over ", ">"), round(2.5 * a, 3)))
    csv("ch57-r-quake.csv", "zone,sa", rows)
    say("smallest A that tips", a=HALF / HEIGHT / 2.5)
    for z, a in ZONES.items():                    # items 21 and 29: importance 0.35, factor 5, others 1
        say(f"code zone {z}", accel=2.5 * a * .35 * 5, force=2.5 * a * .35 * 5 * W)
    say("project 40 t", **{z: 2.5 * a * 40 * 9.81 for z, a in ZONES.items()}, tips=1.1 / 1.5)


# ----------------------------------------------------------- power quality
def week() -> np.ndarray:
    """1008 ten-minute voltages in per cent of nominal; teaching week."""
    rng = np.random.default_rng(449)
    t = np.arange(1008)
    v = 1.6 + 1.4 * np.sin(2 * np.pi * (t % 144) / 144 - .8) + rng.normal(0, .75, 1008)
    v[708:756] += 4.0                              # one light-load night
    return v


def quality() -> None:
    v = week()
    out = np.abs(v) > 5
    n = int(out.sum())
    say("week", outside=n, inside=1 - n / 1008, max=v.max(), hours=n / 6, allowed95=int(.05 * 1008))
    say("hourly means", outside=int((np.abs(v.reshape(-1, 6).mean(axis=1)) > 5).sum()), max=v.reshape(-1, 6).mean(axis=1).max())
    csv("ch57-r-week.csv", "day,v", [(round(i / 144, 4), round(x, 3)) for i, x in enumerate(v)][::4])


# --------------------------------------------------------- water and counts
def rest() -> None:
    say("meter class", gwh05=NET * .005, money05=NET * .005 * 70, gwh10=NET * .01, money10=NET * .01 * 70)
    for name, parts in (("chain 0.5S", (.5, .2, .2)), ("chain 1.0", (1, .5, .5))):
        e = math.sqrt(sum(x * x for x in parts))
        say(name, percent=e, money=NET * e / 100 * 70)
    say("register", rows=len(register.FACTS), **{f"n{i}": n for i, n in enumerate(register.counts(register.FACTS).values())})
    say("asks", **{f"q{i}": len(v) for i, v in enumerate(register.by_addressee(register.FACTS).values())})
    from companion.ch55.register import FACTS as f55
    from companion.ch56.register import FACTS as f56
    for name, f in (("iran", f55), ("afghanistan", f56), ("tajikistan", register.FACTS)):
        n = register.counts(f)
        say(name, rows=len(f), share=n[register.V] / len(f), **{f"n{i}": v for i, v in enumerate(n.values())})


# ---------------------------------------------------------------- project
def project() -> None:
    """40 MW of sun, 82 GWh a year, 44 % in May-Sep, own small loan."""
    e, s, price = 82.0, .44, 60.0
    say("cut", year=.15 * s, gwh=.15 * s * e, money=.15 * s * e * price, paid=(.15 * s - .02) * e * price,
        unpaid=.02 * e * price)
    inc, cost_, service = e * price, 900.0, 3100.0
    say("cover", full=(inc - cost_) / service, rules=(inc * (1 - .15 * s) - cost_) / service,
        contract=(inc * .98 - cost_) / service)
    say("line 110", **far(110, 12, 40))
    say("line 220", **far(220, 12, 40))
    t = {"S1": (5.0, []), "S6": (5.0, ["S1"]), "S5": (4.0, ["S1"]), "S8": (2.0, ["S5", "S6"]), "S9": (1.0, ["S8"]),
         "S7": (6.0, ["S1"])}
    say("net", total=c55.network(t)[0], crit=">".join(c55.network(t)[1]), **c55.network(t)[2])
    for z in ("8", "9"):
        say(f"trafo 40 t zone {z}", v=2.5 * ZONES[z] * 40 * 9.81, friction=.3 * 40 * 9.81)


def main() -> None:
    OUT.clear()
    for f in (season, curtail, buyer, approvals, land, bid, route, quake, quality, rest, project):
        OUT.append(f"-- {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
