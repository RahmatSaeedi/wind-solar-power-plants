"""Chapter 55, all numbers of the rewritten lessons in one run.

    python -m companion.ch55.lessons

Writes companion/ch55/expected/lessons.txt, desk.txt and diagrams/data/ch55-r-voltage.csv.
Dates and limits come from the texts named in register.py. Durations,
prices, the certificate and the site conditions are TEACHING values.
Functions with arguments may be imported by chapters 56 and 57.
"""
from __future__ import annotations

import math
from datetime import date

import numpy as np
from scipy.stats import chi2, norm

from companion.ch21 import model
from companion.ch24.lessons import line_amps
from companion.ch55 import register
from companion.ch55.common import EXPECTED, csv
from plantp import appraisal, pe
from plantp import compliance as cp

OUT: list[str] = []


def say(name: str, /, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}" for k, v in kw.items()))


# ------------------------------------------------------ the life of one text
TEXTS = [  # (Iranian date, Gregorian date, changed the text or its effect)
    ((1402, 12, 23), date(2024, 3, 13), False), ((1403, 2, 23), date(2024, 5, 12), True),
    ((1403, 3, 12), date(2024, 6, 1), True), ((1403, 5, 6), date(2024, 7, 27), True),
    ((1403, 9, 4), date(2024, 11, 24), True), ((1403, 10, 3), date(2024, 12, 23), True),
    ((1403, 11, 10), date(2025, 1, 29), True), ((1403, 11, 23), date(2025, 2, 11), True),
    ((1404, 1, 18), date(2025, 4, 7), False), ((1405, 3, 23), date(2026, 6, 13), True)]
TODAY = date(2026, 12, 24)


def texts() -> None:
    first, last = TEXTS[0][1], TEXTS[-1][1]
    n = sum(t[2] for t in TEXTS)
    years = (TODAY - first).days / 365.25
    rate = n / years
    lo, hi = chi2.ppf(.05, 2 * n) / 2 / years, chi2.ppf(.95, 2 * n + 2) / 2 / years
    t = 11.5 / 12
    say("texts", n=len(TEXTS), months=(last - first).days / 30.44, changes=n, years=years, rate=rate,
        chance=cp.change_chance(rate, t), lo=lo, hi=hi, c_lo=cp.change_chance(lo, t), c_hi=cp.change_chance(hi, t),
        gap=rate * t)
    say("phrase had effect", days=(date(2024, 5, 19) - first).days + (date(2024, 8, 3) - date(2024, 6, 1)).days,
        printed=(last - first).days)
    say("quiet since", months=(TODAY - last).days / 30.44)


# ------------------------------------------------- one limit, several counts
# [start: count]
def count_readings(limits: list[tuple], sizes: dict) -> dict:
    """limits: (name, value, "over" or "from"); sizes: name of the way of
    counting -> list of MW, one entry per plant. True where a limit is met
    by at least one plant."""
    out = {}
    for name, value, kind in limits:
        out[name] = {k: any(x > value if kind == "over" else x >= value for x in v)
                     for k, v in sizes.items()}
    return out
# [end: count]


SIZES = {"installed": [110], "export": [100], "two": [60, 50]}


def service_class(mw: float) -> int:
    """Class in the letter of 1403/12/27 (copy on a private site)."""
    return 1 + sum(mw > x for x in (10, 25, 50, 100))


def counting() -> None:
    lim = [("study from 300", 300, "from"), ("over 100", 100, "over"), ("not below 100", 100, "from")]
    for k, v in count_readings(lim, SIZES).items():
        say(k, **v)
    say("class", **{k: "/".join(str(service_class(x)) for x in v) for k, v in SIZES.items()})
    say("room", before_study=300 - 110)


# --------------------------------------------------------- approvals network
# S1 eligibility, S2 land inquiries, S3 state land, S4 construction permit, S5 connection
# study, S6 connection agreement, S7 water permit, S8 sales contract, S9 import order.
# Inquiries before the hand-over: Article 5 names them with the land file (our reading).
TASKS = {"S1": (2.0, []), "S2": (.5, ["S1"]), "S3": (4.0, ["S2"]), "S4": (2.0, ["S3"]),
         "S5": (6.0, ["S1"]), "S6": (2.0, ["S5"]), "S7": (3.0, ["S3"]), "S8": (3.0, ["S4"]), "S9": (2.0, ["S4"])}


# [start: network]
def network(tasks: dict, late: dict | None = None) -> tuple:
    """Length, critical steps and float; late: step -> extra months."""
    t = {k: (d + (late or {}).get(k, 0), p) for k, (d, p) in tasks.items()}
    return appraisal.critical_path(t)
# [end: network]


def approvals() -> None:
    total, crit, slack = network(TASKS)
    say("network", total=total, crit=">".join(crit), **slack)
    for late in ({"S4": 3}, {"S5": 3}, {"S4": 3, "S5": 3}, {"S7": 3}, {"S5": 1.5}, {"S8": 1}, {"S9": 1}):
        say(f"late {late}", total=network(TASKS, late)[0], add=network(TASKS, late)[0] - total)


FINANCE, MOBILISE = 4.0, 1.0          # teaching: close of finance, first work


def land(late: dict, wait: float = 0) -> dict:
    """Clock of one year from the hand-over of the land."""
    t = dict(TASKS)
    t["S3"] = (4.0 + wait, ["S2"])
    total = network(t, late)[0]
    given = 2 + .5 + 4 + wait
    work = total + FINANCE + MOBILISE
    return dict(given=given, last=given + 12, work=work, spare=given + 12 - work)


def clock() -> None:
    for name, late, wait in (("plan", {}, 0), ("study +3", {"S5": 3}, 0), ("permit +3", {"S4": 3}, 0), ("study and permit +3", {"S5": 3, "S4": 3}, 0),
                             ("permit +3, land 2 later", {"S4": 3}, 2),
                             ("study +3, land 2 later", {"S5": 3}, 2), ("plan, land 2 later", {}, 2),
                             ("both, land 2 later", {"S5": 3, "S4": 3}, 2), ("study +5", {"S5": 5}, 0)):
        say(f"land {name}", **land(late, wait))


# --------------------------------------------------------- another voltage
R, X, P_MW, PF = .847, 2.824, 100.0, .95        # chapter 24, one circuit of 7.06 km
AMPS = 612.0                    # 140 MVA of chapter 17, for one stated weather
HOT = dict(t_air=50.0, p_hpa=845.0)              # teaching site of this chapter, 1500 m


# [start: line]
def line_case(kv, circuits=1, p=P_MW, pf=PF) -> dict:
    """The teaching line with the same conductor at another voltage."""
    q = p * math.tan(math.acos(pf))
    amps = p / (math.sqrt(3) * kv * pf) * 1000 / circuits
    r, x = R / circuits, X / circuits
    return dict(
        amps=amps, loading=amps / AMPS,
        loss_mw=3 * amps ** 2 * R / 1e6 * circuits,
        drop=100 * (p * r + q * x) / kv ** 2,
        year=754 * (132 / kv) ** 2 / circuits)
# [end: line]


def twin_x(spacing: float = .30, radius: float = .01225) -> float:
    """Reactance (ohm/km) of two such wires per phase, from the 0.40 of one."""
    g = math.exp(-.25) * radius
    return .40 - 2 * math.pi * 50 * 2e-4 * math.log(math.sqrt(g * spacing) / g)


def hot_day() -> None:
    """Rating of the same wire in chapter 24's heat balance, 75 C wire, sun."""
    v = np.arange(0, 3, .01)
    a = line_amps(HOT["t_air"], v, HOT["p_hpa"])
    say("wire 50 C 1500 m", still=a[0], wind06=a[60], printed_45=float(line_amps(45, 0)),
        printed_45_06=float(line_amps(45, .6)))
    say("wind needed 50 C", **{f"for{x}": v[np.argmax(a >= x)] for x in (241, 386, 482)})
    full = line_case(63, 1)["amps"]
    say("still, 63 kV one circuit", mw=100 * a[0] / full, sun_two=line_case(63, 2, 50)["amps"])
    x = twin_x()
    q = P_MW * math.tan(math.acos(PF))
    say("twin", x=x, x40=twin_x(.4), wire=full / 2, drop=100 * (P_MW * R / 2 + q * x * 7.06) / 63 ** 2,
        year=line_case(63, 1)["year"] / 2, sun=line_case(63, 1, 50)["amps"] / 2, sun40=line_case(63, 1, 40)["amps"] / 2)


def voltage() -> None:
    rows = []
    for kv, n in ((63, 1), (63, 2), (63, 3), (132, 1), (230, 1), (400, 1)):
        c = line_case(kv, n)
        say(f"line {kv} x{n}", **c, money=c["year"] * 70 / 1000)
        rows.append((kv, n, round(c["amps"]), round(c["loading"], 3), round(c["year"])))
    csv("ch55-r-voltage.csv", "kv,n,amps,loading,mwh", rows)
    say("square", ratio=(132 / 63) ** 2, up=(132 / 230) ** 2)
    say("one of two lost at 63", amps=line_case(63, 1)["amps"], mw=P_MW * AMPS / line_case(63, 1)["amps"])
    say("40 MW", **{f"a{kv}": line_case(kv, 1, 40)["amps"] for kv in (63, 132, 230)},
        load63=line_case(63, 1, 40)["loading"], drop63=line_case(63, 1, 40)["drop"])
    say("estimate chapter 22", substation=15049, all=149000, share=15049 / 149000)


# -------------------------------------------------------------- certificate
def certificate() -> None:
    k = float(pe.derating(50.0, 1500.0))
    say("inverter 50 C 1500 m", temp=float(pe.derating(50.0, 0)), height=float(pe.derating(20.0, 1500.0)), k=k,
        mva=5.5 * k, ten=55 * k, need=math.ceil(55 / (5.5 * k)))
    say("inverter 45 C 1000 m", k=float(pe.derating(45.0, 1000.0)))


# ------------------------------------------------------------------- price
def price_table(scales=(.8, .9, 1.0, 1.1, 1.2)) -> None:
    for k in scales:
        r = model.run(battery=False, tariff=70 * k)
        say(f"price {70 * k:.0f}", debt=r["debt"], gearing=r["gearing"], irr=100 * r["equity_irr"],
            dscr=r["min_dscr"], npv=r["npv"], equity=r["equity"])

    def solve(f, a, b):
        for _ in range(60):
            m = (a + b) / 2
            a, b = (m, b) if f(m) < 0 else (a, m)
        return b
    full = model.run(battery=False)["debt"]
    say("least price for 10 %", u=70 * solve(lambda k: model.run(battery=False, tariff=70 * k)["equity_irr"] - .10, .5, 1.2))
    say("least price for the full loan", u=70 * solve(lambda k: model.run(battery=False, tariff=70 * k)["debt"] - full + 1, .5, 1.2),
        debt=full)
    for k in (.8, .9):
        r = model.run(battery=False, tariff=70 * k, debt=full)          # loan fixed at price 70
        say(f"loan of 70, price {70 * k:.0f}", dscr=r["min_dscr"], irr=100 * r["equity_irr"])


# ----------------------------------------------------------------- pre-sale
# [start: presale]
def presale(mean: float, sd: float, late: float = 1.4, rest: float = .8) -> tuple[float, float]:
    """Energy to sell before the month: chance of a shortfall and quantity.
    late: price paid for a missing unit, rest: price of a surplus unit, both
    against the pre-sale price."""
    chance = (1 - rest) / (late - rest)
    return chance, mean + sd * float(norm.ppf(chance))
# [end: presale]


MONTH, SPREAD = 25.2, 1.3             # GWh of July (chapter 16); spread assumed


def income(sold: float, late: float = 1.4, rest: float = .8, n: int = 400_001) -> tuple[float, float]:
    """Mean income in GWh at the pre-sale price, and share of short months."""
    u = (np.arange(n) + .5) / n
    e = MONTH + SPREAD * norm.ppf(u)
    v = sold - late * np.clip(sold - e, 0, None) + rest * np.clip(e - sold, 0, None)
    return float(v.mean()), float((e < sold).mean())


def selling() -> None:
    for rest in (.5, .8, .95):
        c, q = presale(MONTH, SPREAD, 1.4, rest)
        say(f"presale rest {rest}", chance=c, q=q, share=q / MONTH)
    best = presale(MONTH, SPREAD)[1]
    for s in (22.0, best, MONTH, 26.5, 27.7):
        v, short = income(s)
        say(f"sell {s:.2f}", income=v, money=v * 70, short=short)
    say("no presale", income=.8 * MONTH, money=.8 * MONTH * 70)
    say("short by 2", net=2 * .4 * 70)
    c, q = presale(4.0, .4, 1.4, .6)
    say("exercise presale", chance=c, q=q)


# -------------------------------------------------------------------- water
def water() -> None:
    need, less, wells = 93_346, 55_546, 30_326
    for name, d, w in (("all, wells", need, wells), ("all, none", need, 0), ("less, wells", less, wells), ("less, none", less, 0)):
        say(f"water {name}", need=d, bring=d - w, loads=(d - w) / 20, day=(d - w) / 20 / 540)
    say("well share", full=wells / need, less=wells / less, saved=need - less)


def count() -> None:
    n = register.counts()
    say("register", rows=len(register.FACTS), **dict(zip(("ok", "dep", "ask", "void"), n.values())))
    say("letters", n=len(register.by_addressee()), open=sum(map(len, register.by_addressee().values())),
        largest=[len(v) for v in register.by_addressee().values()])
    say("late draft 8 months", cut=6 * 1 + 2 * 2, during=16, half=(6 + 4) / 2)


PHASE = {"S1": (2.0, []), "S2": (.5, ["S1"]), "S3": (3.0, ["S2"]), "S4": (2.0, ["S3"]), "S8": (3.0, ["S4"]),
         "S5": (4.0, ["S1"]), "S6": (2.0, ["S5"])}


def project() -> None:
    c = line_case(63, 1, 50)
    say("phase line", **c)
    total, crit, slack = network(PHASE)
    say("phase network", total=total, crit=">".join(crit), slack=slack["S6"], start=total + 4, last=5.5 + 12,
        spare=17.5 - total - 4)
    say("phase presale", q=presale(10, .5)[1])
    say("exercises", e5=cp.change_chance(.75, 1.5), e6a=line_case(63, 1, 80)["amps"], e6b=line_case(132, 1, 80)["amps"],
        e7=500 / (132 / 63) ** 2, e10=presale(12, .8, 1.2, .95)[1], e11=5.5 * .81, e11n=50 / (5.5 * .81),
        calm=cp.change_chance(1, 11.5 / 12), e21=55_546 - 9000)


def desk() -> None:
    """The short table printed in the chapter."""
    out = ["delay of 3 months in   approvals end   land year ends   start of work   left"]
    for name, late in (("nothing", {}), ("connection study", {"S5": 3}), ("construction permit", {"S4": 3})):
        x = land(late)
        out.append(f"{name:<22}{x['work'] - FINANCE - MOBILISE:>14.1f}{x['last']:>17.1f}{x['work']:>16.1f}{x['spare']:>7.1f}")
    out += ["", "line for 100 MW        A per circuit   loss MWh a year"]
    for kv, n in ((63, 1), (63, 2), (132, 1), (230, 1)):
        c = line_case(kv, n)
        out.append(f"{kv:>3} kV, circuits {n}{'':<6}{c['amps']:>13.0f}{c['year']:>18.0f}")
    (EXPECTED / "desk.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    OUT.clear()
    for f in (texts, counting, approvals, clock, voltage, hot_day, certificate, price_table, selling, water, count, project):
        OUT.append(f"-- {f.__name__}")
        f()
    desk()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
