"""Chapter 53 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

Plant P in operating year 18 is a rehearsal on paper: its records, rates and
prices are teaching values (A-538 to A-545). Design numbers come from chapters
11, 15, 21, 30, 31, 33, 37, 42 and 44. The older scripts of this folder print
the first draft; they are kept because other parts of the book include their
output.

Run from the project root:   python -m companion.ch53.lessons
Writes companion/ch53/expected/lessons.txt and diagrams/data/ch53-r-*.csv.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from companion.ch15 import sources as s15
from companion.ch53.common import EXPECTED, csv
from plantp import lifecycle as lc

OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------ shared basis
NOW, END = 18, 25                 # end of operating year 18; planned last year
RATE = 0.07                       # real, a year
HOURS = 8760.0
Z90 = 1.645


def price(year: int) -> float:
    """u/MWh in money of year 1: contract to year 20 (chapter 21), then 45."""
    return 70 * (1.02 / 1.025) ** (year - 1) if year <= 20 else 45.0


def crf(r: float, n: float) -> float:
    return r / (1 - (1 + r) ** -n)


def pois(k: int, m: float) -> float:
    return math.exp(-m) * m ** k / math.factorial(k)


@lru_cache(maxsize=1)
def year() -> dict:
    y = s15.plant_year()
    return {k: np.asarray(y[k], float) for k in ("w_av", "pv_av", "net")}


WIND, PV = float(year()["w_av"].sum()) / 1000, float(year()["pv_av"].sum()) / 1000
MW_T = WIND * 1000 / 12 / HOURS               # mean power of one turbine
INV_YEAR = PV * 1000 / 10                     # MWh a year of one inverter


# ------------------------------------------------------------ A. what is lost, and why
SHOWN = dict(expected=296.6, measured=273.5)   # GWh, year 18, weather corrected
DOWN = {"T03": 1420, "T07": 760, "T11": 690, "T01": 190, "T02": 175, "T04": 230, "T05": 210,
        "T06": 240, "T08": 205, "T09": 180, "T10": 220, "T12": 208}      # hours in year 18
DOWN1 = 166.0                                  # hours a turbine in the model of chapter 15


def aged(n: int = 18, rate: float = 0.40, s_year: float = 0.4, step: float = 1.2,
         at: int = 9, seed: int = 387) -> np.ndarray:
    """Yearly performance ratio of the PV field, per cent of year 1. After year
    `at` a new pyranometer reads `step` per cent lower, so the ratio jumps up."""
    s = math.sqrt(s_year ** 2 + 1.2 ** 2 / 12)
    t = np.arange(1, n + 1)
    return 100 - rate * (t - 1) + np.random.default_rng(seed).normal(0, s, n) + step * (t > at)


def fit(y: np.ndarray, at: int | None) -> tuple[float, float, float]:
    """slope (per year), step, 90 % half-width of the slope from the known yearly noise."""
    t = np.arange(1, len(y) + 1, dtype=float)
    cols = [np.ones_like(t), t - 1] + ([(t > at).astype(float)] if at else [])
    a = np.column_stack(cols)
    c, *_ = np.linalg.lstsq(a, y, rcond=None)
    s = math.sqrt(0.4 ** 2 + 1.2 ** 2 / 12)
    cov = np.linalg.inv(a.T @ a) * s ** 2
    return float(c[1]), float(c[2]) if at else 0.0, Z90 * math.sqrt(cov[1, 1])


def half_width(n: int) -> float:
    return Z90 * math.sqrt(0.4 ** 2 + 0.12) * math.sqrt(12 / (n * (n * n - 1)))


AVAIL = [97.4, 97.7, 97.1, 97.5, 96.9, 97.2, 96.6, 96.7, 95.5]     # wind, per cent of the hours, years 10 to 18


def slope_with_band(y: list[float]) -> tuple[float, float]:
    """Slope a year and its 90 % half-width from the scatter about the line."""
    x = np.arange(len(y), dtype=float)
    b, a = np.polyfit(x, y, 1)
    s = math.sqrt(((np.asarray(y) - a - b * x) ** 2).sum() / (len(y) - 2))
    return float(b), {7: 1.895}[len(y) - 2] * s / math.sqrt(((x - x.mean()) ** 2).sum())


def payback(cost: float, mwh: float) -> float:
    """Years until an action has earned its cost, with the price falling in year 21."""
    left, y = cost, 19
    while left > mwh * price(y) / 1000:
        left -= mwh * price(y) / 1000
        y += 1
    return y - 19 + left / (mwh * price(y) / 1000)


def losses() -> None:
    short = SHOWN["expected"] - SHOWN["measured"]
    y = aged()
    rate, step, hw = fit(y, 9)
    naive, _, hwn = fit(y, None)
    say("trend", naive=-naive, naive_hw=hwn, rate=-rate, step=step, hw=hw,
        first5=-fit(y[:5], None)[0], hw5=half_width(5), first9=-fit(y[:9], None)[0], hw9=half_width(9))
    say("half widths", **{f"n{n}": half_width(n) for n in (3, 5, 8, 9, 10, 18)})
    age = round(-rate, 2) / 100 * 17 * PV
    down = (sum(DOWN.values()) - 12 * DOWN1) * MW_T / 1000
    parts = dict(age=age, down=down, cap=4.6, dirt=2.1, inverters=1.2, sensor=1.5)
    rest = short - sum(parts.values())
    say("short", total=short, percent=100 * short / SHOWN["expected"], per_year=100 * short / SHOWN["expected"] / 17,
        rest=rest, **parts)
    say("ageing", share=100 * age / short, half_percent=0.005 * 17 * PV, pv_share=100 * PV / (PV + WIND))
    back = parts["down"] + parts["dirt"] + parts["inverters"]
    say("can come back", gwh=back, now=back * price(19), later=back * 45, share=100 * back / short)
    top = sorted(DOWN.values(), reverse=True)
    say("downtime", total=sum(top), mean=sum(top) / 12, top3=sum(top[:3]), share=100 * sum(top[:3]) / sum(top),
        others=sum(top[3:]) / 9, avail=100 * (1 - sum(top) / 12 / HOURS),
        availability_without=100 * (1 - (sum(top[3:]) / 9) / HOURS))
    say("against year 1", first=295.14, lost=295.14 - SHOWN["measured"], percent=100 * (1 - SHOWN["measured"] / 295.14),
        ageing_half_width=.08 / 100 * 17 * PV, to_25=(.5 - .4) * 7)
    for nm, cost, gain, yearly in (("yaw check", 45.0, 600.0, 0.0), ("one more wash", 16.4, 800.0, 16.4), ("blade edges", 110.0, 480.0, 0.0)):
        say(f"action {nm}", gain19=gain * price(19) / 1000, payback=payback(cost, gain))
    slope, hw_a = slope_with_band(AVAIL)
    mended = AVAIL[:-1] + [AVAIL[-1] + 100 * (DOWN["T03"] - sum(top[3:]) / 9) / 12 / HOURS]
    slope2, hw2 = slope_with_band(mended)
    say("availability trend", slope=slope, hw=hw_a, without_T03=mended[-1], slope2=slope2, hw2=hw2)
    say("neighbour", like_for_like=100 * (1 - (sum(top) / 12 - 60) / HOURS))
    say("luck", one=0.25 ** 4, any_of_12=1 - (1 - 0.25 ** 4) ** 12, two_years=1 - (1 - 0.25 ** 2) ** 12)
    line = np.polyfit(np.arange(1, 19), y, 1)
    csv("ch53-r-trend.csv", "year,ratio,one", [(t, f"{v:.3f}", f"{np.polyval(line, t):.3f}") for t, v in enumerate(y, 1)])
    a = np.column_stack([np.ones(18), np.arange(18), np.arange(1, 19) > 9])
    c, *_ = np.linalg.lstsq(a.astype(float), y, rcond=None)
    csv("ch53-r-trend2.csv", "year,two", [(t, f"{c[0] + c[1] * (t - 1) + c[2] * (t > 9):.3f}") for t in range(1, 19)])
    say("ratios", values=" ".join(f"{v:.1f}" for v in y))


# ------------------------------------------------------------ B. the inverter letter
FAIL_YEAR = {13: 5, 14: 5, 15: 6, 16: 8, 17: 9, 18: 11}      # ten inverters
MAKER_ONLY = 0.35              # failures a year of one inverter that need the maker's control set
SETS = 10                      # the maker's last offer, for the whole fleet
NEW_INV, LATE_WEEKS = 420.0, 30
SUPPORT = 21                   # last year of support


def unmet(n: int, sets: int = SETS, last: int = END, rate: float = MAKER_ONLY) -> float:
    """Expected control failures without a part, when n inverters are replaced
    at the end of support and their control sets are kept as spares."""
    m = rate * (last - SUPPORT) * (10 - n)
    stock = sets + n
    return m - sum(min(k, stock) * pois(k, m) for k in range(120)) - stock * (1 - sum(pois(k, m) for k in range(120)))


def fleet_cost(n: int, sets: int = SETS, last: int = END, rate: float = MAKER_ONLY, stop_price: float = 45.0) -> tuple:
    late = LATE_WEEKS / 52 * INV_YEAR * stop_price / 1000 + NEW_INV
    return NEW_INV * n, unmet(n, sets, last, rate) * late, late


def fleet_plan(n: int, sets: int = SETS, last: int = END, rate: float = MAKER_ONLY, good: float = 1.0,
               real: float = 0.0, steps: int = 200) -> float:
    """Expected cost when n of ten inverters are replaced at the end of support.
    A failure without a control set takes the cheaper way: a new inverter after
    30 weeks, or standing still to the last day. good: share of the old sets that work."""
    dt, wait, yearly = 1 / steps, LATE_WEEKS / 52, INV_YEAR * 45 / 1000
    stock = sets + round(n * good)
    old = np.arange(10 - n + 1)
    v = np.zeros((10 - n + 1, stock + 1))               # old inverters left, control sets left
    for i in range((last - SUPPORT) * steps - 1, -1, -1):
        left = last - SUPPORT - (i + .5) * dt
        late = min(left * yearly, NEW_INV + min(wait, left) * yearly) * (1 + real) ** -((i + .5) * dt)
        after = np.zeros_like(v)
        after[:, 1:] = v[:, :-1]                        # a set is used
        after[1:, 0] = late + v[:-1, 0]                 # none left: one old inverter fewer
        p = (old * rate * dt)[:, None]
        v = (1 - p) * v + p * after
    return NEW_INV * n + float(v[-1, stock])


def fleet_draw(n: int, runs: int = 40_000, seed: int = 1) -> np.ndarray:
    """The same plan with dated random failures: one cost for each run."""
    rng, wait, yearly = np.random.default_rng(seed), LATE_WEEKS / 52, INV_YEAR * 45 / 1000
    out = np.empty(runs)
    for j in range(runs):
        t, old, stock, cost = 0.0, 10 - n, SETS + n, NEW_INV * n
        while old:
            t += rng.exponential(1 / (old * MAKER_ONLY))
            if t >= END - SUPPORT:
                break
            if stock:
                stock -= 1
            else:
                cost += min((4 - t) * yearly, NEW_INV + min(wait, 4 - t) * yearly)
                old -= 1
        out[j] = cost
    return out


def best(**kw) -> tuple[int, float, list[float]]:
    c = [fleet_plan(n, **kw) for n in range(11)]
    return c.index(min(c)), min(c), c


def inverters() -> None:
    per_h = INV_YEAR / HOURS
    say("one inverter", mwh_year=INV_YEAR, mwh_hour=per_h, four_days=96 * per_h, four_days_ku=96 * per_h * price(19) / 1000,
        late_mwh=LATE_WEEKS / 52 * INV_YEAR, late_ku=LATE_WEEKS / 52 * INV_YEAR * 45 / 1000,
        ratio=LATE_WEEKS * 168 / 96)
    say("failures", total=sum(FAIL_YEAR.values()), first=FAIL_YEAR[13] / 10, now=FAIL_YEAR[18] / 10)
    say("need after support", all_ten=MAKER_ONLY * 4 * 10, p_within_10=sum(pois(k, 14.0) for k in range(11)),
        one=1 - math.exp(-MAKER_ONLY * 4))
    for n in (0, 1, 2, 3, 4, 5, 6, 10):
        a, b, late = fleet_cost(n)
        say(f"replace {n}", need=MAKER_ONLY * 4 * (10 - n), stock=SETS + n, unmet=unmet(n), buy=a, late=b, total=a + b)
    say("late failure", cost=late)
    for name, kw in {"base": {}, "rate 0.12": dict(rate=.12), "rate 0.15": dict(rate=.15), "rate 0.25": dict(rate=.25), "rate 0.50": dict(rate=.5),
                     "half of the old sets good": dict(good=.5), "to year 30": dict(last=30), "to year 35": dict(last=35),
                     "no last order": dict(sets=0), "discounted": dict(real=RATE)}.items():
        n, c, all_n = best(**kw)
        say(f"plan {name}", best=n, cost=c, row=" ".join(f"{x:.0f}" for x in all_n))
    base, bare = best()[1], best(sets=0)[1]
    say("ten sets are worth", total=bare - base, each=(bare - base) / 10)
    for n in range(5):
        d = fleet_draw(n)
        say(f"draws {n}", mean=float(d.mean()), bad=float(np.percentile(d, 90)))
    say("leave it off", yearly=INV_YEAR * 45 / 1000, cheaper_below_years=NEW_INV / (INV_YEAR * 45 / 1000) + LATE_WEEKS / 52)
    csv("ch53-r-fleet.csv", "n,buy,late,total,full", [(n, *(f"{x:.0f}" for x in (NEW_INV * n, c - NEW_INV * n, c, sum(fleet_cost(n)[:2])))) for n, c in enumerate(best()[2])])
    for n in (4, 7, 12, 15):
        say(f"yearly cost over {n}", crf=crf(RATE, n), eac=NEW_INV * crf(RATE, n))
    left = NEW_INV * crf(RATE, 15) * (1 - 1.07 ** -11) / 0.07
    say("four years of fifteen", used=4 / 15, value_left_year_4=left, pv=left * 1.07 ** -4,
        true_yearly=(NEW_INV - left * 1.07 ** -4) * crf(RATE, 4))


# ------------------------------------------------------------ C. the insurer's letter
K_G, C_G = 2.5, 20.0               # Weibull, years; one failure in 20 years on average = 0.05 (chapter 11)
BOXES = {"T01": 18, "T02": 18, "T03": 7.2, "T04": 11, "T05": 18, "T06": 18, "T07": 13, "T08": 18, "T09": 5, "T10": 18,
         "T11": 18, "T12": 2}      # age of the gearbox; T03 was mended this year (0.4 of 18)
AGES = list(BOXES.values())
REPAIR, EXCHANGE = 380.0, 620.0    # thousand u, crane included
LONG, SHORT = 1440.0, 240.0        # hours: waiting for part and crane; planned in calm months
REPAIR_AGE = 0.4                   # a repaired gearbox behaves like one of 40 % of its age


def cumulative(t: float) -> float:
    return (t / C_G) ** K_G


def survive(age: float, more: float) -> float:
    return math.exp(cumulative(age) - cumulative(age + more))


def remaining(age: float, q: float) -> float:
    """Years after which a share q of the machines alive at `age` has failed."""
    return C_G * (cumulative(age) - math.log(1 - q)) ** (1 / K_G) - age


def stop_cost(hours: float, y: int, calm: float = 1.0) -> float:
    return hours * MW_T * calm * price(y) / 1000


def run_cost(age: float, years: int, fix: float, new_age: float, damage: float = 0.0,
             step: float = 0.25) -> tuple[float, float]:
    """Expected present cost and failures of 'run on; mend at failure'.
    A repaired gearbox has new_age times its age; it may fail again."""
    n = round(years / step)

    @lru_cache(maxsize=None)
    def value(i: int, own: float) -> tuple[float, float]:   # own: age at step i
        cost, fails, alive = 0.0, 0.0, 1.0
        for s in range(i, n):
            a = own + (s - i) * step
            p = alive * (1 - survive(a, step))
            t = (s + 0.5) * step
            c2, f2 = value(s + 1, round(new_age * (a + step), 1))
            now = fix + damage + stop_cost(LONG, NOW + 1 + math.floor(t))
            cost += p * (now * 1.07 ** -t + c2)
            fails += p * (1 + f2)
            alive -= p
        return cost, fails

    return value(0, float(age))


def gearbox() -> None:
    say("survivors of 100", y18=100 * math.exp(-cumulative(18)), y19=100 * math.exp(-cumulative(19)),
        y25=100 * math.exp(-cumulative(25)), average_rate=cumulative(20) / 20)
    say("old one", h18=cumulative(18), h25=cumulative(25), seven=survive(18, 7), fail7=1 - survive(18, 7),
        next_year=1 - survive(18, 1), new7=1 - survive(0, 7), new1=1 - survive(0, 1))
    say("life left at 18", q05=remaining(18, .05), q25=remaining(18, .25), median=remaining(18, .5),
        q75=remaining(18, .75), q95=remaining(18, .95), new_median=remaining(0, .5), mean_new=C_G * math.gamma(1 + 1 / K_G))
    p = [1 - survive(a, 1) for a in AGES]
    q = [1 - survive(a, 7) for a in AGES]
    say("twelve", next_year=sum(p), seven=sum(q), all_old=12 * (1 - survive(18, 1)), none_next=math.prod(1 - x for x in p),
        three_or_more=1 - sum(count(p)[:3]))
    csv("ch53-r-survive.csv", "t,all,old", [(f"{t:.1f}", f"{100 * math.exp(-cumulative(t)):.2f}",
        f"{100 * survive(18, t - 18) if t >= 18 else float('nan'):.2f}") for t in np.arange(0, 35.1, .5)])
    say("stops", long_mwh=LONG * MW_T, long_ku=stop_cost(LONG, 19), long_45=stop_cost(LONG, 21), short_ku=stop_cost(SHORT, 19, .6))
    for years in (7, 12, 17):
        a = run_cost(18, years, REPAIR, REPAIR_AGE)
        b = run_cost(18, years, EXCHANGE, 0)
        c = run_cost(0, years, EXCHANGE, 0)
        c0 = EXCHANGE + stop_cost(SHORT, 19, .6)
        say(f"years {years}", repair=a[0], fails_a=a[1], new_at_failure=b[0], now=c0 + c[0], fails_c=c[1])
    # what must one failure cost before 'replace now' wins with 7 years left?
    base = run_cost(18, 7, REPAIR, REPAIR_AGE)[0]
    unit = run_cost(18, 7, REPAIR, REPAIR_AGE, 100.0)[0] - base
    unit_c = run_cost(0, 7, EXCHANGE, 0, 100.0)[0] - run_cost(0, 7, EXCHANGE, 0)[0]
    now = EXCHANGE + stop_cost(SHORT, 19, .6) + run_cost(0, 7, EXCHANGE, 0)[0]
    say("turning point", extra=100 * (now - base) / (unit - unit_c), one_failure=REPAIR + stop_cost(LONG, 21))
    simple = sum((survive(18, t - 1) - survive(18, t)) * (REPAIR + stop_cost(LONG, 18 + t)) * 1.07 ** -t for t in range(1, 8))
    say("by hand", simple=simple, rows=" ".join(f"{survive(18, t - 1) - survive(18, t):.3f}" for t in range(1, 8)))
    # the value of a look
    bad = 1 - survive(18, 1)
    late = REPAIR + stop_cost(LONG, 19)
    early = 120 + 180 + stop_cost(SHORT, 19, .6)       # bearing and work, one crane visit, energy
    say("where a look pays", three_crane_days=bad * .7 * (late - early - 87) - (1 - bad) * 1.2 - 4,
        equal=(4 + 1.2) / (.7 * (late - early) + 1.2), **{f"age{a}": 1 - survive(a, 1) for a in (5, 7, 8, 11, 13)})
    for f_ in (.4, .8, 1.0):
        say(f"age left after repair {f_}", y7=run_cost(18, 7, REPAIR, f_)[0], y17=run_cost(18, 17, REPAIR, f_)[0])
    for nm, a_, fix, left, add in (("repair", 18, REPAIR, REPAIR_AGE, 0.0), ("new at failure", 18, EXCHANGE, 0.0, 0.0),
                                   ("new now", 0, EXCHANGE, 0.0, EXCHANGE + stop_cost(SHORT, 19, .6))):
        d = draw_cost(a_, fix, left) + add
        say(f"draws {nm}", mean=float(d.mean()), p90=float(np.percentile(d, 90)), none=float((d == add).mean()))
    csv("ch53-r-seven.csv", "t,v", [(t, f"{(survive(18, t - 1) - survive(18, t)) * (REPAIR + stop_cost(LONG, 18 + t)) * 1.07 ** -t:.1f}") for t in range(1, 8)])
    say("look", bad=bad, late=late, early=early, saves=late - early, gain=bad * .7 * (late - early), false=(1 - bad) * .1 * 12,
        net=bad * .7 * (late - early) - (1 - bad) * .1 * 12 - 4, after_clean=bad * .3 / (bad * .3 + (1 - bad) * .9),
        after_alarm=bad * .7 / (bad * .7 + (1 - bad) * .1), new_bad=1 - survive(2, 1),
        net_new=(1 - survive(2, 1)) * .7 * (late - early) - survive(2, 1) * 1.2 - 4)


def draw_cost(age: float, fix: float, left: float, years: int = 7, runs: int = 40_000, seed: int = 4) -> np.ndarray:
    """Present cost of one gearbox, mended whenever it fails, drawn many times."""
    rng, out = np.random.default_rng(seed), np.zeros(runs)
    for j in range(runs):
        t, a, cost = 0.0, age, 0.0
        while True:
            own = C_G * (cumulative(a) - math.log(rng.random())) ** (1 / K_G)
            t += own - a
            if t >= years:
                break
            cost += (fix + stop_cost(LONG, NOW + 1 + int(t))) / 1.07 ** t
            a = left * own
        out[j] = cost
    return out


def count(p: list[float]) -> list[float]:
    """Chance of 0, 1, 2 ... failures among independent machines."""
    d = [1.0]
    for x in p:
        d = [a * (1 - x) + b * x for a, b in zip(d + [0.0], [0.0] + d)]
    return d


# ------------------------------------------------------------ D. after year 25
DAMAGE25 = 0.93                     # tower foot, 25 years at the design load (chapter 30)


def life(ratio: float) -> tuple[float, float]:
    """Years until damage 1: with the two-slope curve (slope 5 at these stresses,
    damage 0.93), and with one slope of 3, which has its own damage 1.26."""
    return 25 / DAMAGE25 / ratio ** 5, 25 / 1.26 / ratio ** 3


def new_farm(n: int) -> dict:
    """n turbines of 6.2 MW and 170 m in place of the twelve; below rating the
    power follows the swept area, above it the rating."""
    w, pv = year()["w_av"], year()["pv_av"]
    each = np.minimum(np.minimum(w / 12, 5.0) * (170 / 150) ** 2, 6.2)
    tot = n * each
    return dict(wind=tot.sum() / 1000, cut=np.clip(tot + pv - 100 - 1.9, 0, None).sum() / 1000, mw=n * 6.2,
                together=float((tot + pv).max()))


def base_radius(m: float) -> float:
    """Radius of a wider base of the same shape (weights of chapter 30 at 10 and
    12 m, uplift with the area) for which the daily force stays in the kern."""
    r = 12.0
    grow = (48.2 - 35.3) / (12 ** 2 - 10 ** 2)
    while m / (48.2 + grow * (r * r - 144) + 1.2 - 15.5 * (r / 12) ** 2) > r / 4:
        r += .01
    return r


def later() -> None:
    say("account at 18", used=DAMAGE25 * NOW / 25)
    for nm, r in (("T02", .90), ("T05", .94), ("T07", 1.04), ("T11", 1.01)):
        say(f"tower {nm}", ratio=r, life=life(r)[0], load5up=life(r * 1.05)[0], load5down=life(r * .95)[0], used=DAMAGE25 * NOW / 25 * r ** 5,
            used5up=DAMAGE25 * NOW / 25 * (r * 1.05) ** 5, one_slope=life(r)[1])
    say("T07 at the edge", load_error=(25 / DAMAGE25 / NOW) ** .2 / 1.04 - 1)
    csv("ch53-r-fatigue.csv", "year,design,t02,t07,low,high", [(t, *(f"{DAMAGE25 * t / 25 * f ** 5:.4f}" for f in (1, .9, 1.04, 1.04 * .95, 1.04 * 1.05))) for t in range(0, 41)])
    old = dict(wind=WIND)
    for n in (12, 11, 10, 9, 8):
        f = new_farm(n)
        say(f"new {n}", **f, against_old=f["wind"] - old["wind"], per_turbine=f["wind"] / n)
    say("old turbine", gwh=WIND / 12, area_ratio=(170 / 150) ** 2, rating_ratio=6.2 / 5)
    # old base, new turbine
    scale, arm = (170 / 150) ** 2, 115 / 100
    prod = 92.3 * scale * arm + 0.92 * scale * 3.5
    storm = 184.6 * scale * arm + 1.60 * scale * 3.5
    v = 48.2 + 1.2
    say("old base", scale=scale * arm, prod=prod, storm=storm, e_dry=prod / v, e_wet=prod / (v - 15.5), e_old_wet=95.5 / (48.2 - 15.5),
        resist_dry=(0.9 * v) * 12 / storm, resist_wet=(0.9 * v - 15.5) * 12 / storm, needs_radius=base_radius(prod),
        clearance_100=100 - 85, clearance_115=115 - 85)
    # the clock
    steps = dict(talk=(3, []), survey=(12, ["talk"]), review=(8, ["survey"]), apply=(3, []), study=(9, ["apply"]),
                 agree=(4, ["study"]), order=(14, ["review", "agree"]), bases=(6, ["review"]), erect=(5, ["order", "bases"]), test=(2, ["erect"]))
    done: dict[str, int] = {}
    for k, (d, b) in steps.items():
        done[k] = d + max([done[x] for x in b], default=0)
    say("clock", **done, before_first_stop=done["order"], total=done["test"], years=done["test"] / 12)
    say("clock dates", to_end_20=24, latest_start_for_25=84 - done["test"], grid_float=done["review"] - done["agree"])
    # old alive or new
    e_old = WIND - 5.0
    keep = e_old * 45 - 2520 - 550
    f9 = new_farm(9)
    cap = f9["mw"] * 1300
    net = (f9["wind"] - f9["cut"]) * 45 - f9["mw"] * 30
    say("alive", revenue=e_old * 45, keep=keep)
    say("new nine", capital=cap, yearly=cap * crf(RATE, 25), gross=net, net=net - cap * crf(RATE, 25), crf=crf(RATE, 25),
        price_equal=(keep + cap * crf(RATE, 25) + f9["mw"] * 30 ) / (f9["wind"] - f9["cut"]))
    two = WIND / 12 * 45 - 2520 / 12                        # one old turbine, a year
    say("without T07 and T11", keep=keep - 2 * two, one=two)
    ten = 10 * two - 550 * 10 / 12
    say("to year 30", yearly=ten, at_25=ten * (1 - 1.07 ** -5) / .07, today=ten * (1 - 1.07 ** -5) / .07 / 1.07 ** 7)
    gone = sum((HOURS - DOWN[t]) / (HOURS - DOWN1) for t in ("T03", "T07", "T11")) * WIND / 12
    pair = 2 * 6.2 * (1300 * crf(RATE, 25) + 30)
    say("two new for three", mw=9 * 5 + 2 * 6.2, gwh_out=gone, gwh_in=2 * 20.45, new_keeps=2 * 20.45 * 45 - pair, old_kept=gone * 45 - 630)
    d_e = f9["wind"] - f9["cut"] - e_old
    say("switch", old_may_fall=keep - (net - cap * crf(RATE, 25)), gwh=(keep - (net - cap * crf(RATE, 25))) / 45,
        percent=100 * (keep - (net - cap * crf(RATE, 25))) / 45 / e_old, energy_gain=d_e)


# ------------------------------------------------------------ E. the landowner's letter
MASS = {      # tonnes; route
    "tower steel": 12 * 417.0, "nacelles and hubs": 12 * (160.0 + 45.0), "blades": 12 * 66.0,
    "turbine transformers": 12 * 8.0, "PV modules": 109_200 * 28.1 / 1000, "PV steel": 2_900.0,
    "cables": 510.0, "main transformers without oil": 2 * (86.0 - 19.4), "unit transformers and inverters": 10 * 28.0,
    "oil": 2 * 19.4 + 10 * 2.3 + 12 * 1.2, "concrete, top metre": 12 * 24 * 2.4}
ALL_CONCRETE = 12 * 893 * 2.4
ROUTES = {"steel mill": ("tower steel", "PV steel"), "dismantler": ("nacelles and hubs", "turbine transformers", "main transformers without oil",
          "unit transformers and inverters", "cables"), "module recycler": ("PV modules",), "crusher": ("concrete, top metre",),
          "blade route": ("blades",), "oil": ("oil",)}


def fund(f: float, n: int, i: float = 0.03) -> float:
    return lc.sinking_fund(f, n, i)


def land() -> None:
    tot = sum(MASS.values())
    say("masses", total=tot, trucks=tot / 25, **{k.replace(" ", "_").replace(",", ""): v for k, v in MASS.items()})
    say("routes", **{k.replace(" ", "_"): sum(MASS[m] for m in v) for k, v in ROUTES.items()})
    say("shares", blades=100 * MASS["blades"] / tot, blades_and_modules=100 * (MASS["blades"] + MASS["PV modules"]) / tot,
        full_total=tot - MASS["concrete, top metre"] + ALL_CONCRETE, concrete_share=100 * ALL_CONCRETE / (tot - MASS["concrete, top metre"] + ALL_CONCRETE),
        blades_in_full=100 * MASS["blades"] / (tot - MASS["concrete, top metre"] + ALL_CONCRETE), carbon=36 * 1.45)
    say("concrete", top=MASS["concrete, top metre"], full=ALL_CONCRETE, trucks_top=MASS["concrete, top metre"] / 25,
        trucks_full=ALL_CONCRETE / 25, extra_ku=(ALL_CONCRETE - MASS["concrete, top metre"]) * 40 / 1000)
    say("oil paper", total=MASS["oil"], received=MASS["oil"] - 3.2, gap=100 * 3.2 / MASS["oil"], scale=0.01 * MASS["oil"])
    f = 2500 * 1.025 ** 24
    say("fund", target=f, from1=fund(f, 25), from8=fund(f, 18), from19=fund(f, 7), from16=fund(f, 10), ratio=fund(f, 7) / fund(f, 25),
        sum1=25 * fund(f, 25), sum19=7 * fund(f, 7), rate0_1=f / 25, rate0_19=f / 7)
    say("fund when the firm fails", early=100 * fund(f, 25) * (1.03 ** 21 - 1) / .03 / f, late=100 * fund(f, 7) * (1.03 ** 3 - 1) / .03 / f,
        early22=100 * fund(f, 25) * (1.03 ** 22 - 1) / .03 / f, late22=100 * fund(f, 7) * (1.03 ** 4 - 1) / .03 / f)
    grow = 1.025 ** 24
    lease = 27 / 12 * (450 + 150)                           # rent of chapter 21; guard and one person, assumed
    dig = (ALL_CONCRETE - MASS["concrete, top metre"]) * 40 / 1000
    for nm, x in (("closing", 2500.0), ("closing, 27 months", 2500 + lease), ("closing, 27 months, all concrete", 2500 + lease + dig)):
        say(f"target {nm}", today=x, target=x * grow, from19=fund(x * grow, 7), from1=fund(x * grow, 25))
    gross, scrap = 4000.0, 1500.0
    half = (gross - scrap / 2) * 1.025 ** 24
    full = (gross - scrap + (ALL_CONCRETE - MASS["concrete, top metre"]) * 40 / 1000) * 1.025 ** 24
    say("fund shocks", half_scrap=half, yearly=fund(half, 7), up=100 * (half / f - 1), full_concrete=full, yearly_full=fund(full, 7),
        no_scrap=gross * 1.025 ** 24)
    for n in (25, 20, 15, 10, 7, 5):
        OUT.append(f"fund with {n} payments: {fund(f, n):.1f}")
    csv("ch53-r-fund.csv", "year,early,late", [(t, f"{fund(f, 25) * (1.03 ** t - 1) / .03:.0f}",
        f"{fund(f, 7) * (1.03 ** max(t - 18, 0) - 1) / .03:.0f}") for t in range(0, 26)])
    footprint()


FOOT = {      # quantity, factor, unit: kg CO2e
    "machines and cranes, diesel (m3)": (420.0, 2700.0, .20), "road transport (thousand t km)": (0.0, 100.0, .30),
    "crushing and cutting (t)": (0.0, 15.0, .40), "blades and waste to kiln or tip (t)": (792.0, 600.0, .50),
    "SF6 lost in recovery (kg)": (0.02 * 93, 24_000.0, .50), "works on the land (m3 diesel)": (110.0, 2700.0, .30)}
DISTANCE = {"steel mill": 450.0, "dismantler": 450.0, "module recycler": 900.0, "crusher": 30.0, "blade route": 700.0, "oil": 300.0}


def footprint(concrete: float | None = None) -> float:
    kwh = 25 * 288.89
    masses = {k: sum(MASS[m] for m in v) for k, v in ROUTES.items()}
    out = []
    for conc in (MASS["concrete, top metre"], ALL_CONCRETE):
        masses["crusher"] = conc
        tkm = sum(masses[k] * DISTANCE[k] for k in ROUTES) / 1000
        q = {k: v[0] for k, v in FOOT.items()}
        q["road transport (thousand t km)"] = tkm * 2      # empty way back counted at the same factor
        q["crushing and cutting (t)"] = sum(masses.values()) - masses["oil"] - masses["blade route"]
        if conc == ALL_CONCRETE:
            q["machines and cranes, diesel (m3)"] += 330.0
        rows = {k: q[k] * FOOT[k][1] / 1000 for k in FOOT}
        tot = sum(rows.values())
        sd = math.sqrt(sum((rows[k] * FOOT[k][2]) ** 2 for k in FOOT))
        say("footprint " + ("top metre" if conc < 1000 else "all concrete"), tkm=tkm, total=tot, g=tot / kwh, sd=sd,
            low=tot - Z90 * sd, high=tot + Z90 * sd, book=83590 + tot, book_g=(83590 + tot) / kwh,
            **{k.split(" ")[0].strip(",").lower(): v for k, v in rows.items()})
        out.append(tot)
    say("other footprints", sf6_all=93 * 24.0, avoided_year18=273.5 * .2 * 1000, avoided_old=147570.0, credit_ch33=3747.0,
        gearbox_new=45 * 5.0, nine_new=9 * 6.2 * 300 + 9 * 450 * 2.0)
    csv("ch53-r-foot.csv", "i,t", [(i, f"{v:.0f}") for i, v in enumerate(rows.values(), 1)])
    return out[0]


# ------------------------------------------------------------ F. people, records, one calendar
def closing() -> None:
    say("traffic", loads=sum(MASS.values()) / 25, over_months=sum(MASS.values()) / 25 / (8 * 25), with_full=(sum(MASS.values()) + ALL_CONCRETE) / 25 / (8 * 25))
    n, bad = 18_000, 120
    for k in (50, 200, 450):
        say(f"sample {k}", none=math.prod((n - bad - i) / (n - i) for i in range(k)))
    say("modules at year 25", left=100 - .4 * 24)
    say("records", bad=bad, share=100 * bad / n, need=math.log(.05) / math.log(1 - bad / n))
    say("staff", start=28, left=28 * .88 ** 7, needed=18, year_short=math.log(18 / 28) / math.log(.88))
    say("calendar", stop=84, dismantle=84 + 9, land_ready=84 + 12, two_springs=84 + 12 + 15, years=(84 + 27) / 12 + 18)


# ------------------------------------------------------------ project sheet END-001: turbine T11
def sheet() -> None:
    lam = 1.01
    say("T11 tower", life=life(lam)[0], load5up=life(lam * 1.05)[0], load5down=life(lam * .95)[0], one_slope=life(lam)[1])
    say("T11 gearbox", to22=survive(18, 4), to25=survive(18, 7), next_year=1 - survive(18, 1))
    each = (WIND / 12) * 45 - 2520 / 12                    # thousand u a year after year 20
    wait = stop_cost(LONG, 22)
    say("T11 year", energy=WIND / 12, revenue=WIND / 12 * 45, running=2520 / 12, keeps=each, wait=wait)
    say("T11 to 23 at the start", y23=survive(18, 5))
    for n in (1, 2, 3):
        pv = sum(each * 1.07 ** -t for t in range(1, n + 1)) - wait / 1.07
        say(f"repair with {n} years left", pv=pv, net=pv - REPAIR)
    parts = dict(tower=417.0, nacelle=205.0, blades=66.0, transformer=8.0, oil=1.2, concrete=24 * 2.4)
    say("T11 masses", total=sum(parts.values()), trucks=sum(parts.values()) / 25, all_concrete=893 * 2.4 / 25,
        weigh_gap=205 - 201.0, scale=.01 * 205)


# ------------------------------------------------------------ exercises
def exercises() -> None:
    say("ex luck", one=.1 ** 3, any20=1 - (1 - .1 ** 3) ** 20)
    say("ex half", n12=half_width(12))
    say("ex eac", a=300 * crf(RATE, 4), b=420 * crf(RATE, 4), three=180 * crf(RATE, 3), ten=400 * crf(RATE, 10))
    say("ex poisson", mean=.2 * 3 * 6, within4=sum(pois(k, 3.6) for k in range(5)))
    k, c = 3.0, 12.0
    say("ex survive", cond=math.exp((8 / c) ** k - (11 / c) ** k), new=math.exp(-(3 / c) ** k),
        median=c * ((8 / c) ** k + math.log(2)) ** (1 / k) - 8)
    say("ex exponential", old=math.exp(-7 / 20))
    say("ex life", l97=life(.97)[0], l102=life(1.02)[0], t07_reduced=(1 - .815) / (DAMAGE25 / 25 * .95 ** 5), yearly=DAMAGE25 / 25 * .95 ** 5,
        same=(1 - .815) / (DAMAGE25 / 25 * 1.04 ** 5))
    say("ex T07 at 100 m", e=(92.3 * 1.2844 + .92 * 1.2844 * 3.5) / 33.9)
    say("ex rotor", area=(160 / 150) ** 2, need=188.1 / (16.09 * 1.1378))
    say("ex fund", s=fund(1200, 12), late=fund(1200, 4), zero=1200 / 12, ten=fund(4521.81, 10))
    say("ex trucks", tkm=500 * 200 / 1000 * 2, t=500 * 200 / 1000 * 2 * .1)
    say("ex sample", p30=(1 - 30 / 18000) ** 450, need30=math.log(.05) / math.log(1 - 30 / 18000))
    say("ex staff", left6=28 * .94 ** 7, left20=28 * .8 ** 2)
    say("ex look", net=.04 * .7 * 233 - .96 * 1.2 - 4, equal=(4 + 1.2) / (.7 * 233 + 1.2))
    say("ex cards", five=MAKER_ONLY * 4 * 5, k1=math.exp(-7 / 20))
    say("ex step", biased=.4 - 1.4 * 6 * 9 * 9 / (18 * (18 * 18 - 1)))
    say("ex concrete", extra=(5291 - 3874) / 7222)
    say("ex worth", old3000=8466 - 2520 - 3000, at75=184.05 * 75 - 1674 - 6225)


# ------------------------------------------------------------ studio of Part IX: one week in July
FIRST = 204                                            # day of the sample year: Monday 24 July
LIFT, OPEN_LIMIT = 10.0, 15.0                          # m/s, hourly mean at the hub
CAP_ONE = 57.0                                         # MW with one main transformer (chapter 52)
CRANE_DAY, MOBILISE = 29.0, 180.0                      # chapter 31
BELIEVED = [9.5, 14.5, 10.5, 8.5, 6.0, 4.0, 8.0]       # forecast, highest hourly wind 06-18, m/s


@lru_cache(maxsize=1)
def july() -> dict:
    from companion.ch20 import sources as s20
    from companion.ch31 import lessons as l31
    a, b = FIRST * 24, (FIRST + 8) * 24
    fc = np.concatenate([np.asarray(s20.poc_forecast(24 * (j + 1)), float)[(FIRST + j) * 24:(FIRST + j + 1) * 24] for j in range(8)])
    return dict(p=np.asarray(s20.poc_actual(), float)[a:b], one=year()["w_av"][a:b] / 12, v=l31.wind()[a:b], fc=fc)


def six_hours(v: np.ndarray, day: int, limit: float) -> bool:
    """Is there a run of six hours below the limit between 06 and 18?"""
    run = 0
    for h in range(day * 24 + 6, day * 24 + 18):
        run = run + 1 if v[h] < limit else 0
        if run == 6:
            return True
    return False


def replay(down: int, up: int, t1: int | None, parked: int | None = None) -> dict:
    """Play a plan against the weather that came. down, up: days of the two lifts
    (0 = Monday); t1: hour at which T1 is taken out for 120 h; parked: hour from
    which T07 stands still before the first lift."""
    d = july()
    stop, go = down * 24 + 6, (up + 1) * 24
    off = np.zeros(192, bool)
    off[(stop if parked is None else parked):go] = True
    left = d["p"] - np.where(off, d["one"], 0)
    if t1 is not None:
        left[t1:t1 + 120] = np.minimum(left[t1:t1 + 120], CAP_ONE)
    lost = float((d["p"] - left).sum())
    opened = d["v"][down * 24 + 18:up * 24 + 6]
    turning = ~off[:stop]
    sick = int(((d["one"][:stop] > 4.0) & turning).sum())
    days = up + 1
    return dict(lost=lost, energy=lost * price(19) / 1000, crane=days * CRANE_DAY, cost=days * CRANE_DAY + lost * price(19) / 1000,
                first=six_hours(d["v"], down, LIFT), second=six_hours(d["v"], up, LIFT), open_max=float(opened.max()),
                open_ok=bool(opened.max() < OPEN_LIMIT), sick_hours=sick)


def studio() -> None:
    d = july()
    for n in range(7):
        s = slice(n * 24, n * 24 + 24)
        w = slice(n * 24 + 6, n * 24 + 18)
        say(f"day {n}", poc=float(d["p"][s].sum()), t07=float(d["one"][s].sum()), v_day=float(d["v"][w].max()), v_all=float(d["v"][s].max()),
            window=six_hours(d["v"], n, LIFT))
    for h in (6, 18, 30, 42, 54, 66):
        say(f"T1 out at hour {h}", forecast=float(np.clip(d["fc"][h:h + 120] - CAP_ONE, 0, None).sum()),
            real=float(np.clip(d["p"][h:h + 120] - CAP_ONE, 0, None).sum()))
    plans = {"kaveh": (0, 3, 66, None), "wait": (3, 5, 66, None), "wait, parked": (3, 5, 66, 18), "all on monday": (0, 3, 6, None),
             "one day later": (4, 6, 66, 18)}
    for k, v in plans.items():
        say(f"plan {k}", **replay(*v))
    a, b = replay(3, 5, None, 18)["lost"], replay(3, 5, 66, 18)["lost"]
    say("overlap", apart=a + float(np.clip(d["p"][66:186] - CAP_ONE, 0, None).sum()), together=b)
    say("monday night above 15", chance=.5 * math.erfc((15 - 14.0) / (2 / 1.2816) / math.sqrt(2)))
    say("monday lift", chance=1 - .5 * math.erfc((10 - 9.5) / (2 / 1.2816) / math.sqrt(2)))
    say("tuesday above 15", chance=.5 * math.erfc((15 - 14.5) / (2 / 1.2816) / math.sqrt(2)))
    say("thursday lift", chance=1 - .5 * math.erfc((10 - 8.5) / (2 / 1.2816) / math.sqrt(2)))
    say("T07 money", exchange=EXCHANGE * crf(RATE, 4), repair=120 * crf(RATE, 4), more=EXCHANGE - 120, one_failure=REPAIR + stop_cost(LONG, 21),
        t11=674.43 - MOBILISE, to_20=EXCHANGE * crf(RATE, 2), to_20b=120 * crf(RATE, 2), weeks=math.log(4.5 / 3.52) / .037, years=life(1.04)[0] - 18.5)
    csv("ch53-r-week.csv", "h,p,v", [(f"{i / 24:.3f}", f"{a:.1f}", f"{b:.1f}") for i, (a, b) in enumerate(zip(d["p"], d["v"]))][:169])


def main() -> None:
    for f in (losses, inverters, gearbox, later, land, closing, sheet, exercises, studio):
        OUT.append(f"-- {f.__name__}")
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
