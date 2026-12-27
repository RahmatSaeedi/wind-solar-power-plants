"""Chapter 39 - numbers of the rewritten lessons (teaching values).

The case is one purchase: ten 33/0.6 kV unit transformers for the PV
blocks, 5.5 MVA continuous on site (45 C, 1,200 m, in the sun), as change
C-017 of chapter 38 states it (signed before the enquiry went out). The suppliers U-A to U-D are fictional; every
price, rate, duration and factor is an assumption (A-425 to A-433).
Nothing here is legal advice, and no program awards a contract.

Run from the project root:   python -m companion.ch39.lessons
Writes companion/ch39/expected/lessons.txt and diagrams/data/ch39-r-*.csv.

sources.py keeps the first-draft data (5.6 MVA, load factor 0.20) because other
chapters print results made with it; the corrected case is here.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch39.common import csv, emit
from companion.ch39 import sources as src
from plantp import procure as pr

LINES: list[str] = []


def say(title: str, **values) -> None:
    """One line of the output: a title, then name = value pairs."""
    LINES.append(f"{title}: " + ", ".join(
        f"{k} {v:,.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in values.items()))


# ------------------------------------------------------------ fixed values
PRICE = 70.0                       # u/MWh, chapter 21
PV_GWH = 108.36                    # a year at the 33 kV bus, chapter 15
RATE, YEARS = 0.075, 25
A = 6.84                           # k u/kW of no-load loss, chapter 25
LOAD_FACTOR = 0.1455               # mean square of the PV unit's own load, chapter 25
B = 1.00                           # k u/kW of load loss of a PV unit: 0.1455 x 6.84
B_MAIN = 0.88                      # the main transformers' value: wrong for this purchase
UNITS, NEED_WEEK, FLOAT_WEEKS = 10, 34, 2
ANN = pr.annuity(RATE, YEARS)
WEEK_KU = PV_GWH * PRICE / 52      # k u of PV income a week
BLOCK_DAY = PV_GWH * PRICE / 365 / 10   # k u a day of one block

# [start: offers]
OFFERS = {      # k u for ten units; kW of one unit at 5.5 MVA; weeks (A-427)
    "U-A": dict(price=1160.0, dev=6.0, p0=4.1, pk=41.0, week=30, fx=0.70),
    "U-B": dict(price=1010.0, dev=28.0, p0=5.2, pk=52.0, week=38, fx=0.20),
    "U-C": dict(price=1100.0, dev=12.0, p0=4.5, week=33, fx=0.90,
                pk=45.0 * (5.5 / 5.6) ** 2),   # its sheet gives 45 kW at 5.6 MVA
}   # U-C: 1,040 as opened + 6 a unit for the clause of C-017


def evaluated(o: dict, a: float = A, b: float = B, fx: float = 0.08,
              late_week: float = WEEK_KU) -> dict[str, float]:
    """The parts of the evaluated price of one offer, k u."""
    late = max(0, o["week"] - NEED_WEEK) * late_week
    parts = dict(price=o["price"], deviations=o["dev"],
                 no_load=UNITS * o["p0"] * a, load=UNITS * o["pk"] * b,
                 late=late, currency=o["price"] * o["fx"] * fx)
    parts["total"] = sum(parts.values())
    return parts
# [end: offers]


def phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def bisect(f, lo: float, hi: float) -> float:
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(lo) < 0) == (f(mid) < 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def poisson_le(k: int, mu: float) -> float:
    return sum(math.exp(-mu) * mu ** i / math.factorial(i) for i in range(k + 1))


# ----------------------------------------------------------- A. sourcing
def packages() -> None:
    for n in (1, 2, 5, 6):
        say(f"packages {n}", interfaces=n * (n - 1) // 2)
    chain = {"factory": .99, "core steel": .95, "copper wire": .97, "bushings": .96, "taps": .98}
    p = math.prod(chain.values())
    say("chain", on_time=p, late=1 - p, sum_of_misses=sum(1 - v for v in chain.values()))
    for part in chain:
        if part != "factory":
            say(f"chain with {part} at 0.99", on_time=p / chain[part] * .99)
    # two suppliers, one mill
    one, mill = .10, .06
    own = (one - mill) / (1 - mill)
    shared = mill + (1 - mill) * own ** 2
    rng = np.random.default_rng(39)
    m = rng.random(2_000_000) < mill
    x = m | (rng.random(m.size) < own)
    y = m | (rng.random(m.size) < own)
    say("two suppliers", independent=one ** 2, shared_mill=shared, own=own,
        simulated=float((x & y).mean()), ratio=shared / one ** 2)


SIGMA = 0.15


def p_on_time(quoted: float, need: float) -> float:
    return phi(math.log(need / quoted) / SIGMA)


def mean_late(quoted: float, need: float) -> float:
    """Mean weeks late of a lognormal lead time (closed form)."""
    d = math.log(quoted / need) / SIGMA
    return quoted * math.exp(SIGMA ** 2 / 2) * phi(d + SIGMA) - need * phi(d)


def lead_time() -> None:
    rng = np.random.default_rng(3901)
    z = rng.standard_normal(400_000)
    for o, d in OFFERS.items():
        q = d["week"]
        t = q * np.exp(SIGMA * z)
        say(f"lead {o}", quoted=q, on_time=p_on_time(q, NEED_WEEK), sim=float((t <= NEED_WEEK).mean()),
            with_float=p_on_time(q, NEED_WEEK + FLOAT_WEEKS), mean_late=mean_late(q, NEED_WEEK),
            sim_late=float(np.maximum(t - NEED_WEEK, 0).mean()), p90=q * math.exp(SIGMA * 1.2816),
            late_cost=mean_late(q, NEED_WEEK) * WEEK_KU,
            late_cost_float=mean_late(q, NEED_WEEK + FLOAT_WEEKS) * WEEK_KU)
    past = np.log(np.array([26, 27, 29, 30, 31, 32, 35, 40]) / 30)
    sd = float(past.std(ddof=1))
    from scipy import stats
    say("eight past orders", sigma=sd, low=sd * math.sqrt(7 / stats.chi2.ppf(.975, 7)),
        high=sd * math.sqrt(7 / stats.chi2.ppf(.025, 7)))
    za = math.log(34 / 30) / SIGMA
    say("spread at which U-C equals U-A", sigma=math.log(34 / 33) / za)
    for sig in (.05, .10, .15, .30):
        say(f"both spreads {sig}", A=phi(math.log(34 / 30) / sig), C=phi(math.log(34 / 33) / sig))
    # rough sum of the tail: bands of four weeks, each at its middle
    for o in ("U-A", "U-C"):
        q = OFFERS[o]["week"]
        cdf = lambda t: phi(math.log(t / q) / SIGMA)  # noqa: E731
        bands = [cdf(38) - cdf(34), cdf(42) - cdf(38), cdf(46) - cdf(42), 1 - cdf(46)]
        say(f"tail {o}", w34_38=bands[0], w38_42=bands[1], w42_46=bands[2], later=bands[3],
            rough=sum(b * m for b, m in zip(bands, (2, 6, 10, 14))), exact=mean_late(q, 34))
    csv("ch39-r-tail.csv", "w,a,c", [(t + .5, *(round(100 * (phi(math.log((t + 1) / OFFERS[o]["week"]) / SIGMA)
                                                        - phi(math.log(t / OFFERS[o]["week"]) / SIGMA)), 3)
                                               for o in ("U-A", "U-C"))) for t in range(18, 56)])
    say("U-C ordered two weeks later", on_time=p_on_time(33, 32), mean_late=mean_late(33, 32),
        cost=mean_late(33, 32) * WEEK_KU, more=(mean_late(33, 32) - mean_late(33, 34)) * WEEK_KU)
    say("a quarter of the lateness gap", k_u=(mean_late(33, 34) - mean_late(30, 34)) * WEEK_KU / 4)
    for p, zz in ((.5, 0), (.8, .8416), (.9, 1.2816), (.95, 1.6449)):
        say(f"U-A lead P{p:.0%}", weeks=30 * math.exp(SIGMA * zz),
            earlier=30 * math.exp(SIGMA * zz) - NEED_WEEK)
    csv("ch39-r-lead.csv", "t,a,b,c", [(t / 2, *(round(100 * phi(math.log(t / 2 / OFFERS[o]["week"]) / SIGMA), 2)
                                                for o in OFFERS)) for t in range(40, 113)])


def factory_load() -> None:
    order = UNITS * 5.5
    for o, cap, booked in (("U-A", 900, 600), ("U-C", 250, 170)):
        r0, r = booked / cap, (booked + order) / cap
        say(f"factory {o}", before=r0, after=r, wait_before=2 * r0 / (1 - r0), wait=2 * r / (1 - r))
    # second route: a simulated single queue at 90 %
    rng = np.random.default_rng(7)
    rho, n = .9, 1_000_000
    s = rng.exponential(2.0, n)
    gap = rng.exponential(2.0 / rho, n)
    w = tot = 0.0
    for i in range(1, n):
        w = max(0.0, w + s[i - 1] - gap[i])
        tot += w
    say("queue at 0.9", formula=2 * rho / (1 - rho), simulated=tot / n)
    csv("ch39-r-load.csv", "rho,w", [(k, round(2 * k / (100 - k), 3)) for k in range(10, 94)])


def transport() -> None:
    legs = {"to port": (4, 1.9), "sea": (24, 5.1), "port and customs": (9, 10.5), "road": (5, 3.3)}
    rng = np.random.default_rng(31)
    tot = np.zeros(400_000)
    mean = var = 0.0
    for name, (med, extra) in legs.items():
        s = math.log((med + extra) / med) / 1.2816
        tot += med * np.exp(s * rng.standard_normal(tot.size))
        mu = med * math.exp(s * s / 2)
        mean, var = mean + mu, var + mu ** 2 * (math.exp(s * s) - 1)
    med, p90 = np.quantile(tot, [.5, .9])
    say("transport chain", sum_medians=sum(m for m, _ in legs.values()), median=float(med), p90=float(p90),
        extra=float(p90 - med), sum_of_extras=sum(e for _, e in legs.values()),
        mean=mean, sd=math.sqrt(var), sim_mean=float(tot.mean()), sim_sd=float(tot.std()))


# --------------------------------------------------- B. technical review
def review() -> None:
    for o, r in (("U-A", 5.6), ("U-B", 4.0), ("U-C", 6.3)):
        say(f"type report {o}", rating=r, difference=(r - 5.5) / 5.5)
    say("plate 5.6", site=5.17, short=5.5 - 5.17, share=5.17 / 5.5)
    say("U-C load loss at 5.5", kw=OFFERS["U-C"]["pk"])
    n = len(src.REQS)                                      # T06 = routine tests, and a type test of this design
    crit = {k for k, (_, c) in src.REQS.items() if c}
    for o in ("U-A", "U-B", "U-C"):
        ans = dict(src.OFFERS[o]["answers"])
        if o == "U-B":
            ans["T06"] = "no"                              # its type report is of another design
        first = dict(ans)
        if o == "U-C":
            first["T01"] = "deviate"                       # the 40 C plate, before the clarification
        s0, m0 = pr.compliance(first, crit)
        s, m = pr.compliance(ans, crit)
        say(f"matrix {o}", rows=n, critical=len(crit), first=s0, first_missed="/".join(m0) or "none",
            after=s, missed="/".join(m) or "none")


# --------------------------------------------------------- D. evaluation
def prices() -> None:
    say("load factor", own=LOAD_FACTOR, B=LOAD_FACTOR * A, main=B_MAIN / A)
    say("factors", annuity=ANN, A=PRICE * 8.76e-3 * ANN, B_over_A=B / A, week=WEEK_KU, block_day=BLOCK_DAY)
    for o, d in OFFERS.items():
        e = evaluated(d)
        say(f"evaluated {o}", **{k: float(v) for k, v in e.items()})
    b = evaluated(OFFERS["U-B"], late_week=0.005 * 1010)
    say("U-B with lateness at the damages rate", late=b["late"], total=b["total"])
    ea, ec = evaluated(OFFERS["U-A"])["total"], evaluated(OFFERS["U-C"])["total"]
    say("gap C minus A", k_u=ec - ea, share=(ec - ea) / ea)
    # second route: yearly money instead of capitalised kilowatts
    for o in ("U-A", "U-C"):
        d = OFFERS[o]
        mwh = UNITS * (d["p0"] + d["pk"] * B / A) * 8.76
        say(f"losses {o} by the year", mwh=mwh, k_u_year=mwh * PRICE / 1000,
            present=sum(mwh * PRICE / 1000 / (1 + RATE) ** t for t in range(1, YEARS + 1)))


def gap(price: float = PRICE, b: float = B, fx: float = .08) -> float:
    """Evaluated price of U-C minus U-A, k u."""
    a = A * price / PRICE
    bb = b * price / PRICE
    return (evaluated(OFFERS["U-C"], a, bb, fx)["total"] - evaluated(OFFERS["U-A"], a, bb, fx)["total"])


def level(path: list[float]) -> float:
    """The constant price worth as much as a path of yearly prices."""
    return sum(p / (1 + RATE) ** t for t, p in enumerate(path, 1)) / ANN


def thresholds() -> None:
    say("flip", energy_price=bisect(gap, 20, 150), load_factor_B=bisect(lambda x: gap(b=x), .01, 3),
        currency=bisect(lambda x: gap(fx=x), 0, .3))
    a, c = OFFERS["U-A"], OFFERS["U-C"]
    fixed = (a["price"] + a["dev"] + a["price"] * a["fx"] * .08
             - c["price"] - c["dev"] - c["price"] * c["fx"] * .08)
    saved = UNITS * ((c["p0"] - a["p0"]) * A + (c["pk"] - a["pk"]) * B)
    say("equal level price", growing_then_45_real=level([70 * 1.02 ** (t - 1) if t <= 20 else 45 * 1.025 ** (t - 1)
                                                         for t in range(1, 26)]),
        flat_then_45=level([70 if t <= 20 else 45 for t in range(1, 26)]), year_21=45 * 1.025 ** 20)
    say("gap at 80.8", C_minus_A=gap(80.8), share=gap(80.8) / evaluated(OFFERS["U-A"], A * 80.8 / 70, B * 80.8 / 70)["total"])
    rng = np.random.default_rng(2)
    pr_, lf, fx = 70 * (1 + .15 * rng.standard_normal(20_000)), rng.uniform(.129, .180, 20_000), .05 * rng.standard_normal(20_000)
    g = np.array([gap(p, A * k, 0.08 + x) for p, k, x in zip(pr_, lf, fx)])
    say("spread of the gap", sd=float(g.std()), share=float(g.std()) / evaluated(OFFERS["U-A"])["total"])
    say("gap at the main transformers' B", C_minus_A=gap(b=B_MAIN),
        flip=bisect(lambda p: gap(p, b=B_MAIN), 20, 150))
    say("flip by hand", fixed=fixed, saved=saved, price=PRICE * fixed / saved)
    for p in (40, 50, 60, 70, 80, 100):
        say(f"gap at {p} u/MWh", C_minus_A=gap(p))
    for b in (.6, .88, 1.0, 1.23):
        say(f"gap at B {b}", C_minus_A=gap(b=b))
    for f in (0, .04, .08, .128):
        say(f"gap at currency {f}", C_minus_A=gap(fx=f))
    csv("ch39-r-flip.csv", "p,a,c", [(p, round(evaluated(OFFERS["U-A"], A * p / 70, B * p / 70)["total"], 1),
                                      round(evaluated(OFFERS["U-C"], A * p / 70, B * p / 70)["total"], 1))
                                     for p in range(20, 121, 5)])


def currency() -> None:
    rng = np.random.default_rng(9)
    x = rng.standard_normal(400_000) * .10
    for o, d in OFFERS.items():
        s = d["price"] * d["fx"]
        say(f"currency {o}", foreign=s, allowance=.08 * s, p90=.10 * 1.2816 * s,
            sim_p90=float(np.quantile(x, .9) * s))
    say("currency allowance 8 % is enough", chance=phi(.8), simulated=float((x <= .08).mean()))


def audit() -> None:
    w = sum(src.AUDIT_WEIGHTS.values())
    for o, s in src.AUDITS.items():
        score, fails = pr.audit_score(s, src.AUDIT_WEIGHTS, src.AUDIT_FLOORS)
        pts = sum(s[k] * v for k, v in src.AUDIT_WEIGHTS.items())
        say(f"audit {o}", points=pts, weight=w, score=score, below="/".join(fails) or "none")
    best = {k: 5 for k in src.AUDIT_WEIGHTS} | {"process control": 0}
    say("audit, all 5 but process control 0", score=pr.audit_score(best, src.AUDIT_WEIGHTS, src.AUDIT_FLOORS)[0])
    for o in OFFERS:
        share, bad = pr.schedule_completeness(src.DATA_ITEMS, src.DATA_COMMIT[o])
        say(f"data {o}", share=share, missing="/".join(b[:3] for b in bad))


# -------------------------------------------------------- C. the contract
def damages() -> None:
    price = 1160.0
    for w in (1, 4, 8, 20, 30):
        d, cap = pr.ld_amount(w, .005, price, .10)
        say(f"damages {w} weeks", k_u=d, cap=cap, loss=w * WEEK_KU, share=d / (w * WEEK_KU))
    say("cap", k_u=.1 * price, weeks=.1 / .005, equal_rate=WEEK_KU / price)
    epc_day = .0005 * 132_982
    owner = 1527 * 56 / 30.4                         # loss a month against the plan, chapter 21
    say("owner's whole loss, 8 weeks", k_u=owner, epc_covers=56 * epc_day / owner, supplier_covers=46.4 / owner)
    say("chain of damages, 8 weeks", epc_pays=56 * epc_day, supplier_pays=46.4, share=46.4 / (56 * epc_day))


PLANS = {     # share paid at each week; the maker's plan and the buyer's plan
    "maker": {0: .10, 8: .30, 24: .40, 30: .20},
    "buyer": {0: .10, 14: .20, 24: .50, 30: .10, 40: .10},
}
VALUE = [(0, 0.0), (8, .15), (14, .40), (24, .95), (30, 1.0), (40, 1.0)]   # built and owned


def exposure() -> None:
    wk = np.arange(0, 41)
    value = np.interp(wk, *zip(*VALUE))
    rows = []
    paid = {}
    for name, plan in PLANS.items():
        paid[name] = np.array([sum(v for k, v in plan.items() if k <= w) for w in wk])
        e = (paid[name] - value) * 1160
        cover = np.where(wk < 24, .10, 0.0) * 1160
        i = int(np.argmax(e))
        say(f"exposure {name}", peak=float(e[i]), week=int(wk[i]), uncovered=float(np.max(e - cover)),
            uncovered_week=int(wk[np.argmax(e - cover)]))
        cost = sum(v * 1160 * ((1 + RATE) ** ((40 - k) / 52) - 1) for k, v in plan.items())
        say(f"finance cost {name}", k_u=cost)
    for i, w in enumerate(wk):
        rows.append((w, *(round(100 * float(x), 1) for x in (paid["maker"][i], paid["buyer"][i], value[i]))))
    csv("ch39-r-exposure.csv", "w,maker,buyer,value", rows)
    for delay in (0, 10, 20):
        say(f"securities, delay {delay}", performance=78 - (70 + delay), defects=170 - (70 + delay + 104))


def witness() -> None:
    for n in (1, 2, 3, 5, 10):
        p = 1 - math.comb(8, n) / math.comb(10, n)
        say(f"witness {n} of 10, 2 faulty", p=p)
    say("witness 3 step by step", p=1 - (8 / 10) * (7 / 9) * (6 / 8))


def claim() -> None:
    say("claim", prolongation=6 * 9.5, hours=4000 / .8 - 4000, disruption=(4000 / .8 - 4000) * .045,
        total=6 * 9.5 + (4000 / .8 - 4000) * .045)


def warranty() -> None:
    rate, repair = .01, 60.0
    yearly = UNITS * rate * repair
    pv = {o: sum(yearly / (1 + RATE) ** t for t in range(y + 1, 26))
          for o, y in (("U-A", 5), ("U-B", 2), ("U-C", 3))}
    say("warranty", yearly=yearly, **{k.replace("-", ""): v for k, v in pv.items()},
        A_over_B=pv["U-B"] - pv["U-A"], A_over_C=pv["U-C"] - pv["U-A"])
    say("warranty A over C by annuities", k_u=yearly * (pr.annuity(RATE, 5) - pr.annuity(RATE, 3)))
    say("no failure in ten units", three_years=math.exp(-.3), five_years=math.exp(-.5))
    # early failures: ten units, 4 % in the first year each
    say("one early fault in ten units at 3 % each", p=1 - .97 ** 10)


# ------------------------------------------------- E. years of operation
PARTS = {     # failures a year, hours lost at each (A-429; inverter and transformer A-288)
    "inverter": (.5, 72.0), "transformer": (.01, 30 * 168.0),
    "33 kV panel and cable": (.05, 48.0), "auxiliary supply": (1.0, 12.0),
}


def availability() -> None:
    target = .99
    budget = (1 - target) * 8760
    say("block target", target=target, hours=budget, equal_share=pr.allocate_availability(target, 4),
        equal_hours=(1 - pr.allocate_availability(target, 4)) * 8760)
    for name, trafo_h in (("no spare", 5040.0), ("spare on site", 336.0)):
        h = {k: f * (trafo_h if k == "transformer" else t) for k, (f, t) in PARTS.items()}
        tot = sum(h.values())
        product = math.prod(1 - v / 8760 for v in h.values())
        say(f"block {name}", total=tot, availability=1 - tot / 8760, product=product, **{
            k.split()[0]: float(v) for k, v in h.items()})
        for k, v in h.items():
            say(f"  share {name} {k}", budget_h=budget * v / tot, share=v / tot)


SERVICE = {     # mean hours of one stop: technician, part, repair and test (A-429)
    "order": (12.0, 48.0, 12.0), "site": (12.0, 0.0, 12.0),
}


def inverter_budget() -> float:
    """Hours a year of ten inverters: the share allotted in availability()."""
    h = {k: f * (336.0 if k == "transformer" else t) for k, (f, t) in PARTS.items()}
    return 10 * .01 * 8760 * h["inverter"] / sum(h.values())


def service() -> None:
    n = 10 * .5
    for name, h in (("parts by order", 72.0), ("parts on site", 24.0)):
        say(f"inverter service {name}", hours=n * h, energy_ku=n * h / 24 * BLOCK_DAY,
            availability=1 - n * h / 87600)
    limit = inverter_budget()
    rng = np.random.default_rng(3939)
    hist = {}
    for name, means in SERVICE.items():
        med = [m * math.exp(-.125) for m in means]          # lognormal, spread 0.5
        out = np.empty(200_000)
        k = rng.poisson(n, out.size)
        for i, c in enumerate(k):
            t = sum(m * np.exp(.5 * rng.standard_normal(c)).sum() for m in med if m)
            out[i] = t
        mean = n * sum(means)
        say(f"service years {name}", mean=float(out.mean()), formula=mean, p90=float(np.quantile(out, .9)),
            over=float((out > limit).mean()), above_mean=float((out > mean).mean()))
        hist[name], edges = np.histogram(out, bins=np.arange(0, 1001, 50))
    say("service limit", hours=limit)
    csv("ch39-r-service.csv", "h,order,site", [(int(edges[i]) + 25, round(hist["order"][i] / 2000, 3),
                                                round(hist["site"][i] / 2000, 3)) for i in range(20)])


def spare() -> None:
    lam = UNITS * .01
    say("transformer", failures_a_year=lam, in_25_years=lam * 25, block_day=BLOCK_DAY)
    loss_no, loss_sp = 210 * BLOCK_DAY, 14 * BLOCK_DAY
    cost = 116 + 20.0
    ins_no = 60 * BLOCK_DAY
    premium = 1.3 * lam * (210 - 60) * BLOCK_DAY
    say("one failure", no_spare=loss_no, with_spare=loss_sp, waiting_60_days=ins_no)
    ways = {"nothing": lam * loss_no * ANN, "insurance only": (lam * ins_no + premium) * ANN,
            "spare only": cost + lam * loss_sp * ANN, "both": cost + (lam * loss_sp + premium) * ANN}
    say("premium", a_year=premium, present=premium * ANN)
    for k, v in ways.items():
        say(f"way {k}", present=v)
    say("spare saves", without_policy=lam * (loss_no - loss_sp) * ANN,
        policy_kept=lam * (ins_no - loss_sp) * ANN,
        rate_no_policy=cost / ((loss_no - loss_sp) * ANN * 10), rate_policy=cost / ((ins_no - loss_sp) * ANN * 10))
    k = [math.exp(-lam * 25) * (lam * 25) ** i / math.factorial(i) for i in range(5)]
    sim = np.random.default_rng(12).poisson(lam, (200_000, 25)) @ (loss_no / (1 + RATE) ** np.arange(1, 26))
    say("nothing, spread", mean=float(sim.mean()), sd=float(sim.std()), no_failure=k[0], five_or_more=1 - sum(k))
    p2 = 1 - math.exp(-lam * 30 / 52)
    say("premium a fair insurer could ask with a spare", at_most=p2 * premium * ANN)
    say("one stop against the debt service", service=2 * 5757.0, cover=loss_no / (2 * 5757))
    say("longest replacement for 99 %", hours=(87.6 - 50.4) / .01, weeks=(87.6 - 50.4) / .01 / 168)
    say("chance of a second failure in 30 weeks", p=1 - math.exp(-lam * 30 / 52))


def stocks() -> None:
    mu = 60 * .02 * 20
    k = next(k for k in range(99) if poisson_le(k, mu) >= .95)
    say("last-time buy", mean=mu, boards=k, reached=poisson_le(k, mu), short_with_mean=1 - poisson_le(int(mu), mu),
        normal=mu + 1.645 * math.sqrt(mu))
    mu = 960 * 100e-9 * 8760 * 12 / 52                # 960 modules, 100 FIT (chapter 9)
    say("module stock", mean=mu, **{f"k{k}": poisson_le(k, mu) for k in range(6)})
    short = [sum((i - k) * math.exp(-mu) * mu ** i / math.factorial(i) for i in range(k + 1, 40)) for k in range(6)]
    day = .21                                         # one stack out: 10 % of the block (chapter 44)
    say("price of a missing module, k u a year", day=day, **{f"k{k}": x * day * 365 for k, x in enumerate(short)})


# failures a turbine-year and mean hours a stop, table of chapter 11
TURBINE_STOPS = [(.80, 12), (.50, 24), (.40, 36), (.10, 240), (.05, 480), (.05, 1440), (.30, 24), (.20, 24)]


def fleet_years(years: int = 20_000, seed: int = 39) -> np.ndarray:
    """Yearly availability of twelve independent turbines on one long time
    line: a repair that runs past New Year is counted in both years."""
    rng, down = np.random.default_rng(seed), np.zeros(years + 2)
    for rate, hours in TURBINE_STOPS:
        n = rng.poisson(12 * rate * years)
        start = rng.uniform(0, years * 8760, n)
        length = hours * np.exp(rng.normal(-.245, .7, n))
        y = (start // 8760).astype(int)
        first = np.minimum(length, (y + 1) * 8760 - start)
        np.add.at(down, y, first)
        np.add.at(down, y + 1, length - first)
    return 1 - down[1:years] / (12 * 8760)


def guarantees() -> None:
    grid, forced, planned = 300, 120, 90
    say("three guarantees", epc=1 - forced / (8760 - grid), om=1 - (forced + planned) / (8760 - grid),
        ppa=1 - (forced + planned + grid) / 8760)
    a = fleet_years()
    three = a[: len(a) // 3 * 3].reshape(-1, 3).mean(axis=1)
    for g in (.985, .98, .97):
        say(f"fleet guarantee {100 * g:.1f}", mean=float(a.mean()), median=float(np.median(a)), missed=float((a < g).mean()),
            three_years=float((three < g).mean()))


# --------------------------------------------- G, J. labour and footprint
def labour() -> None:
    for p in (.3, .2, .1, .05):
        n = math.ceil(math.log(.1) / math.log(1 - p))
        say(f"audits at {p}", n=n, found=1 - (1 - p) ** n, one_less=1 - (1 - p) ** (n - 1),
            with_two=1 - (1 - p) ** 2)
    k, n, z = 9, 120, 1.645
    p = k / n
    den = 1 + z * z / n
    mid, half = (p + z * z / 2 / n) / den, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / den
    say("timesheets", share=p, low=mid - half, high=mid + half)


FACTORS = dict(core_steel=2.2, copper=3.4, oil=.9, steel=1.8, other=2.5)     # t CO2e per t (A-433)
BOM = {"U-A": dict(core_steel=7.1, copper=2.7, oil=3.6, steel=3.4, other=.7),
       "U-B": dict(core_steel=7.4, copper=2.9, oil=3.8, steel=3.5, other=.8),
       "U-C": dict(core_steel=7.0, copper=2.7, oil=3.6, steel=3.3, other=.7)}
ROUTE = {"U-A": (5000, 600), "U-B": (0, 900), "U-C": (8000, 600)}


def footprint() -> None:
    out = {}
    for o, bom in BOM.items():
        mass = sum(bom.values())
        mat = sum(m * FACTORS[k] for k, m in bom.items())
        sea, road = ROUTE[o]
        tr = mass * (sea * .012 + road * .09) / 1000
        parts = {"U-A": [(41.0, .10), (tr, .3)], "U-B": [(8.0, .25), (mat, .25), (tr, .3)],
                 "U-C": [(1.6 * 5.5, .40), (mat, .25), (tr, .3)]}[o]
        tot = sum(v for v, _ in parts)
        unc = math.sqrt(sum((v * u) ** 2 for v, u in parts))
        out[o] = (tot, unc)
        say(f"footprint {o}", mass=mass, materials=mat, transport=tr, total=tot, plus_minus=unc, upper=tot + unc)
    for a, c in (("U-A", "U-B"), ("U-A", "U-C"), ("U-B", "U-C")):
        say(f"difference {a} {c}", t=out[a][0] - out[c][0], combined=math.hypot(out[a][1], out[c][1]))
    for o, d in OFFERS.items():
        kw = d["p0"] + d["pk"] * B / A
        mwh = kw * 8.76 * 25
        say(f"use phase {o}", kw=kw, mwh=mwh, t_at_05=mwh * .5, t_at_02=mwh * .2, times=mwh * .5 / out[o][0],
            times_02=mwh * .2 / out[o][0])


def allocation() -> None:
    primary, scrap = 4.0, 1.0                        # t CO2e per t of copper, invented (A-433)
    content = .8 * primary + .2 * scrap              # the wire holds 20 % scrap
    credit = primary - .7 * (primary - scrap)        # credit for 70 % recovered at the end
    say("allocation of copper", content=content, credit=credit, unit_content=2.7 * content,
        unit_credit=2.7 * credit, difference=2.7 * (content - credit))


def factory() -> None:
    from scipy import stats
    say("modules", t=float(stats.t.ppf(.95, 49)), low=548.2 - float(stats.t.ppf(.95, 49)) * 2.4 / math.sqrt(50))
    say("sampling 198/4", pass_at_1=float(stats.binom.cdf(4, 198, .01)), pass_at_4=float(stats.binom.cdf(4, 198, .04)))
    say("source inspection", saved=8 * .05 * .6 * 400, cost=27 * 1.2, threshold=27 * 1.2 / (8 * .6 * 400))


def main() -> None:
    LINES.clear()
    for f in (packages, lead_time, factory_load, transport, review, prices, thresholds, currency, audit, damages,
              exposure, witness, claim, warranty, availability, service, spare, stocks, guarantees, labour,
              footprint, allocation, factory):
        f()
    emit("lessons", LINES)


if __name__ == "__main__":
    main()
