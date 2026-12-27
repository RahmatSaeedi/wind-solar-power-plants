"""Chapter 54, all numbers of the rewritten lessons in one run.

    python -m companion.ch54.lessons

Writes companion/ch54/expected/lessons.txt and diagrams/data/ch54-r-*.csv.
Country Z, its texts, dates and people are fictional. Reactive power comes
from the load flow of chapter 28, money from the model of chapter 21.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import chi2

from companion.ch21 import model
from companion.ch28 import targets as t28
from companion.ch54 import sources as src
from companion.ch54.common import EXPECTED, csv
from companion.ch54.examples_e import fx_case
from plantp import appraisal, finance
from plantp import compliance as cp

OUT: list[str] = []


def say(name: str, /, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}" for k, v in kw.items()))


# ------------------------------------------------- A: what does 0.95 mean
# [start: q]
def q_needed(p_mw: float, pf: float) -> float:
    """Reactive power at the connection point for a power factor."""
    return p_mw * math.tan(math.acos(pf))
# [end: q]


BIG = 10                                # Mvar a bank for a capability of 0.93, see reading()
BANKS = (5.7, 5.7)                      # 2 x 6 Mvar, aged by 5 % (chapter 28)
VOLTS = np.arange(.90, 1.0501, .0025)   # 61 voltages


HOT = (.33, 1.045, .9)                  # unit limit, tap-changer target, derating
NORMAL = (.33, 1.04, 1.0)


def least(mw: float, day: tuple, bank: tuple = (0, 0)) -> float:
    """Least Mvar at the connection point over all voltages."""
    return min(t28.hold(e, *day, bank, mw)[1]["poc"].imag for e in VOLTS)


def absorbed(bank: tuple = (0, 0), mw: float = 100) -> float:
    """Least Mvar the plant can take in, over all voltages, hot day."""
    return min(-t28.hold(e, *HOT, bank, mw, -1)[1]["poc"].imag for e in VOLTS)


def capability(mw: float, banks: bool) -> float:
    """Hot day with two aged banks, or a normal day without banks."""
    return least(mw, HOT, BANKS) if banks else least(mw, NORMAL)


def reading() -> None:
    for pf in (.95, .93, .90):
        say(f"pf {pf}", tan=math.tan(math.acos(pf)), q100=q_needed(100, pf), q20=q_needed(20, pf), q60=q_needed(60, pf))
    say("two forms at 20 MW", pf=q_needed(20, .95), share=33.0, ratio=33 / q_needed(20, .95))
    rows = []
    for mw in range(10, 101, 10):
        rows.append((mw, round(q_needed(mw, .95), 2), 33.0, round(q_needed(mw, .93), 2),
                     round(least(mw, HOT), 2), round(capability(mw, True), 2)))
        say(f"at {mw} MW", pf95=rows[-1][1], pf93=rows[-1][3], hot=rows[-1][4], banks=rows[-1][5], normal=capability(mw, False))
    csv("ch54-r-forms.csv", "p,pf95,share,pf93,none,banks", rows)
    for pf, banks in ((.93, True), (.95, False)):
        lo, hi = 60., 100.
        for _ in range(9):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if capability(m, banks) >= q_needed(m, pf) else (lo, m)
        say(f"largest power for pf {pf}, banks {banks}", mw=lo)
    lo, hi = 40., 100.
    for _ in range(9):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if capability(m, False) >= 33 else (lo, m)
    say("largest power for 33 Mvar, no banks", mw=lo)
    for mw in (82.5, 83.0):
        say(f"cap {mw} MW, no banks", have=capability(mw, False), need=q_needed(mw, .95))
        say(f"cap {mw} MW, no banks, hot day", old_target=least(mw, (.33, 1.04, .9)), new_target=least(mw, HOT))
    say("hot day, no banks, old target", mvar=least(100, (.33, 1.04, .9)))
    for need, name in ((lambda m: q_needed(m, .95), "pf 0.95"), (lambda m: 33., "33 Mvar")):
        lo, hi = 40., 100.
        for _ in range(9):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if least(m, HOT) >= need(m) else (lo, m)
        say(f"largest power, hot day, no banks, {name}", mw=lo)
    say("taken in, hot day, banks out", mvar=absorbed())
    say("one new 5 Mvar bank, normal day", mvar=least(100, NORMAL, (5, 0)))
    for b in (8, 9, 10):
        say(f"two banks of {b}, aged, hot day", mvar=least(100, HOT, (.95 * b, .95 * b)))


# [start: banks]
def bank_order() -> dict:
    """Regret of the order today (k u). A bank costs 100 for its switch and
    30 a Mvar. After 2 x 6 a larger need costs two more switches."""
    price = lambda b: 2 * (100 + 30 * b)
    enough = {"0.95": 6, "share": 6, "0.93": BIG}
    today = {a: price(6) + (price(b - 6) if b > 6 else 0) for a, b in enough.items()}
    asked = {a: price(b) for a, b in enough.items()}
    return cp.regrets({"order 2 x 6 today": today, "settle 0.93, then order": asked})
# [end: banks]


# ------------------------------------------------- A: two rules
def two_rules() -> None:
    say("noise window", w=cp.window([("max", 40), ("max", 45), ("max", 48)]))
    say("fault window", w=cp.window([("min", 150), ("max", 100)]))
    say("fault window, corrected", w=cp.window([("min", 150), ("max", 250)]))
    say("ramp window", w=cp.window([("max", 10), ("max", 8)]))


# ------------------------------------------------- B: applies, edition
CASES = {   # applicability cases: id -> (scope, project facts)
    "Z-001 plant": (dict(v_min=66), dict(voltage_kv=132)),
    "Z-011 plant": (dict(v_max=33), dict(voltage_kv=132)),
    "Z-011 site supply": (dict(v_max=33), dict(voltage_kv=33)),
    "battery later": (dict(v_min=66, technology="?"), dict(voltage_kv=132, technology="battery")),
}


def ours() -> None:
    for name, (scope, facts) in CASES.items():
        say(f"applies {name}", answer=cp.applicability(dict(scope=scope), facts))
    st = {}
    for *_, s in src.AUTHORITIES:
        st[s] = st.get(s, 0) + 1
    say("authorities", n=len(src.AUTHORITIES), **{k.replace("-", "_"): v for k, v in st.items()})
    say("owner of the line", **{k[:2]: len(v) for k, v in src.OWNERSHIP.items()})
    for d, name in ((src.FILED, "filed"), (src.TODAY, "today"), (src.CONNECT, "connect")):
        t = cp.consolidated(src.GCZ_CLAUSES, d)
        say(f"text in force when {name} ({d})", **{f"c{k}": v[0] for k, v in t.items()})
    say("days", today_to_connect=(src.CONNECT - src.TODAY).days, cq04=(src.TODAY - src.CLARIFICATIONS[3][3]).days,
        cq01=(src.TODAY - src.CLARIFICATIONS[0][3]).days)


# ------------------------------------------------- B: a rule may change
CHANGES, WATCHED = 4, 8.0
RECENT = 3 / 2.67                       # texts since 2024-07-01, a year


def watch() -> None:
    r = CHANGES / WATCHED
    lo = chi2.ppf(.05, 2 * CHANGES) / 2 / WATCHED
    hi = chi2.ppf(.95, 2 * CHANGES + 2) / 2 / WATCHED
    say("rate", r=r, lo=lo, hi=hi)
    say("one year by steps", m1=cp.change_chance(r, 1, 1), m12=cp.change_chance(r, 1, 12),
        m365=cp.change_chance(r, 1, 365), limit=cp.change_chance(r, 1))
    for y in (.25, .5, 1., 1.5, 2., 3.):
        say(f"change within {y} y", p=100 * cp.change_chance(r, y), lo=100 * cp.change_chance(lo, y),
            hi=100 * cp.change_chance(hi, y))
    say("recent pace", r=RECENT, p=100 * cp.change_chance(RECENT, 1.0))
    say("in 25 years", n=25 * r)
    csv("ch54-r-watch.csv", "t,p,lo,hi", [(round(t, 2), *(round(100 * cp.change_chance(x, t), 2) for x in (r, lo, hi)))
                                         for t in np.arange(0, 3.01, .1)])


# ------------------------------------------------- C: waiting
BATTERY = 16170 - 4253                  # value today, P-Central, k u (chapter 22)
LATE = 1527                             # k u a month, built but not running (chapter 21)
FIT_LATE = 6                            # months to add a battery after building (teaching)
AT_START = BATTERY * 1.075 ** (32 / 12)  # the same loss in money of the first operating day


def ramp_share(dp: float, cloud: float, r: float) -> tuple[float, float]:
    """MW and MWh that must come from elsewhere (eq-ch20-ramp-p, -e)."""
    return dp * (1 - r / cloud), .5 * dp ** 2 * (1 / r - 1 / cloud) / 60


def waiting() -> None:
    for r in (10., 8.):
        p, e = ramp_share(30, 30 / 1.4, r)
        say(f"cloud, limit {r}", mw=p, mwh=e)
    late = FIT_LATE * LATE
    cost = {"battery now": dict(yes=0, no=AT_START), "find out after building": dict(yes=late, no=0),
            "answer before the order": dict(yes=0, no=0)}
    for act, r in cp.regrets(cost).items():
        say(f"regret {act}", **r)
    for months in (2, 3, 6, 9, 12, 18, 24):
        say(f"break-even chance, {months} months late", p=AT_START / (AT_START + months * LATE))
    say("even chance", months=AT_START / LATE)
    for q in (.1, .3, .5, .7):
        a, b = (1 - q) * AT_START, q * late
        say(f"expected at {q}", now=a, later=b, letter=min(a, b))
    for chance in (.25, .5, .75):
        say(f"letter, answered in time with {chance}", loss=(1 - chance) * .3 * late)
    for act, r in bank_order().items():
        say(f"regret {act}", **{"a" + k.replace(".", ""): v for k, v in r.items()})


# ------------------------------------------------- C: network of approvals
NET = {   # months; teaching durations
    "answer": (2, []), "study": (2, ["answer"]), "review": (3, ["study"]), "agreement": (1, ["review"]),
    "settings": (2, ["agreement"]), "order": (1, []), "build": (8, ["order"]), "tests": (1, ["settings", "build"]),
    "who fire": (1, []), "fire plan": (4, ["who fire"]), "water": (5, []),
    "fire visit": (1, ["fire plan", "water"]), "energise": (1, ["tests", "fire visit"])}


def network() -> None:
    def show(name, net):
        total, crit, slack = appraisal.critical_path(net)
        say(f"network {name}", months=total, critical="-".join(c.replace(" ", "_") for c in crit),
            **{k.replace(" ", "_"): v for k, v in slack.items() if v})
        return total
    show("plan", NET)
    late = show("answer after 5", {**NET, "answer": (5, [])})
    say("cost of three months", ku=(late - 12) * LATE)
    both = {**NET, "study": (3, [])}
    show("both answers studied", {**both, "review": (3, ["study", "answer"])})
    show("both studied, answer after 5", {**both, "answer": (5, []), "review": (3, ["study", "answer"])})
    show("water 9", {**NET, "water": (9, [])})
    show("water 12", {**NET, "water": (12, [])})


# ------------------------------------------------- C: the register
def register() -> None:
    cells = {k: sum(bool(v.get(f)) for f in src.FIELDS) for k, v in src.RECORDS.items()}
    say("cells", filled=sum(cells.values()), total=10 * len(cells), pct=10 * sum(cells.values()) / len(cells),
        **{k.replace("-", ""): v for k, v in cells.items()})
    say("statuses", **{k.replace("-", "_"): v for k, v in cp.summary(src.REQS).items()})
    d = cp.register_diff(src.REV_R2, src.REV_R3)
    say("revision", added="+".join(d["added"]), removed="+".join(d["removed"]), changed=len({c[0] for c in d["changed"]}))
    today = dict(source="GCZ 6.2", design="ch 28")
    done = dict(today, procurement="banks", construction="as built", test="ch 50")
    say("trace", today=7 - len(cp.trace_gaps(today)), later=7 - len(cp.trace_gaps(done)))


# ------------------------------------------------- D: deviation
def ways() -> None:
    say("cap by months", **{f"m{m}": 255 * m / 12 for m in (3, 6, 12, 24)})
    say("banks", ku=2 * 100 + 12 * 30, year=560 * .1058, months=560 / 255 * 12)


# ------------------------------------------------- E: finance items
def money() -> None:
    def show(name, r, irr=None, cover=None):
        say(name, debt=r["debt"], irr=100 * (r["equity_irr"] if irr is None else irr),
            cover=r["min_dscr"] if cover is None else cover, binding=str(r["binding"]).replace(" ", "_"))
    k = 1 + 5 / 70
    for bat in (False, True):
        tag = "with battery" if bat else "plan"
        run = lambda **kw: model.run(battery=bat, **kw)
        b = run()
        show(f"{tag} base", b)
        w = run(price_scale=k, sizing_price=k)
        show(f"{tag} premium counted", w)
        show(f"{tag} premium never paid", run(debt=w["debt"]))
        fast = np.zeros(len(b["year"]))
        fast[:5] = .2
        f = run(dep_shares=fast)
        show(f"{tag} tax written off in 5 y", f)
        say(f"{tag} tax years", base1=b["tax"][0], base8=b["tax"][7], fast1=f["tax"][0], fast8=f["tax"][7],
            worst=int(np.argmin(f["dscr"])) + 1)
        for wk in (.02, .04):
            c = fx_case(b, wk)
            show(f"{tag} local money loses {wk}", b, c["irr"], c["min"])
            say("  first years", below110=c["first"], below100=c["short"])
        c = fx_case(b, 1 - 1 / 1.02)
        say(f"{tag} tariff never rises, money keeps its value", cover=c["min"])
        lost = (b["revenue"] - b["opex"]) * (1 - .98 ** np.arange(len(b["year"]))) * .75
        nd = len(b["dscr"])
        d = (b["cfads"] - lost)[:nd] / b["ds"][:nd]
        eq = b["eq_cash"].copy()
        eq[2:] -= lost
        say(f"{tag} local money loses 0.02, costs local too", irr=100 * finance.irr(eq), cover=d.min(),
            below100=int(np.flatnonzero(d < 1)[0]) + 1 if (d < 1).any() else 0)
        eq = b["eq_cash"]
        held = eq.copy()
        for i in (2, 3, 4):
            held[i + 2] += held[i]
            held[i] = 0.
        show(f"{tag} dividends held", b, finance.irr(held))
        show(f"{tag} tax on interest", run(rate=.06 / .9, debt=b["debt"]))
    say("gross up", r=100 * .06 / .9, net=100 * .06 / .9 * .9, wrong=100 * .06 * 1.1, wrong_net=100 * .06 * 1.1 * .9)
    st = {}
    for _, _, s, _ in src.FINANCE:
        st[s] = st.get(s, 0) + 1
    say("finance items", **{a.replace("-", "_"): n for a, n in st.items()})


# ------------------------------------------------- project sheet, examples
def sheet() -> None:
    for r in (10., 8.):
        p, e = ramp_share(20, 15, r)
        say(f"sheet cloud, limit {r}", mw=p, mwh=e)
    say("small plant", q95=q_needed(20, .95), q90=q_needed(20, .90), short=q_needed(20, .90) - 7.4)
    say("chance sheet", p=100 * cp.change_chance(.4, 1.25))
    net = {"answer": (3, []), "test plan": (1, ["answer"]), "settings": (2, ["test plan"]), "simulator": (5, []),
           "simulator test": (1, ["settings", "simulator"])}
    say("sheet network", total=appraisal.critical_path(net)[0], slack=appraisal.critical_path(net)[2]["simulator"])


def main() -> None:
    OUT.clear()
    for f in (reading, two_rules, ours, watch, waiting, network, register, ways, money, sheet):
        f()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
