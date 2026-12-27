"""Chapter 22 (rewrite): every number of the lessons that the older scripts
do not print, plus the plot data of the new figures.

Money in k u (thousand units). Sites, weights, probabilities, durations and
costs are teaching values (A-311 to A-315); the extra ones of this file are
listed in the data section of the chapter.

Run from the project root:   python -m companion.ch22.lessons
Writes companion/ch22/expected/lessons.txt and diagrams/data/ch22-r-*.csv.
"""
from __future__ import annotations

import numpy as np

from companion.ch21 import model, sources as s21
from companion.ch18 import sources as s18
from companion.ch22 import (examples_c, examples_h, lab_b, lab_d, sources as src)
from companion.ch22.common import DATA, EXPECTED
from plantp import appraisal as ap, finance as fn

N, C, S = "P-North", "P-Central", "P-South"
OUT: list[str] = []

# P-Central's sheet as corrected with chapter 14 (the five herding families
# are a teaching value). sources.py keeps the old sheet for the older scripts;
# the data release 1.2.0 takes the new values (A-311).
CORRECTED = {"grid_km": 7.06, "grazing_ha": 780.0, "seasonal": 5, "heritage": 2}
DEVELOPMENT = 3_000 * 1.05       # the model's development line with its contingency


def fact(name: str) -> dict:
    """The sheet of one site, P-Central with the corrected values."""
    return {**src.SITES[name], **(CORRECTED if name == C else {})}


# the seven criteria; a herding family counts as ONE household
CRITERIA = [(lab, f, hib) for lab, f, hib, _ in lab_b.CRITERIA]
CRITERIA[5] = ("social", lambda f: -(f["households"] + 5 * f["displaced"] + f["seasonal"]), True)


def matrix(sites=None, seasonal: float = 1.0, central: dict | None = None) -> np.ndarray:
    """Scores 0..1, sites x criteria."""
    rows = []
    for n in sites or lab_b.NAMES:
        f = fact(n)
        if n == C and central:
            f.update(central)
        f["seasonal"] = f["seasonal"] * seasonal
        rows.append(f)
    return np.array([ap.normalise([g(f) for f in rows], hib) for _, g, hib in CRITERIA]).T


def today(value: float, name: str) -> float:
    """The chapter 21 model puts the building money at years -1 and 0 and the
    first income at year 1: its NPV stands at the START OF OPERATION."""
    return value / 1.075 ** (src.SITES[name]["schedule"] / 12)


def say(text: str) -> None:
    OUT.append(text)


def csv(name: str, header: str, rows) -> None:
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for row in rows:
            fh.write(",".join(str(x) for x in row) + "\n")


# ----------------------------------------------------------- A screening
QUESTIONS = [   # (question at P-North, cost k u, chance that it stops the site)
    ("grid letter", 10, 0.20), ("social walk", 60, 0.40),
    ("bird survey", 120, 0.50), ("mast year", 600, 0.10)]


def expected_spend(order) -> float:
    """Expected cost when a stop ends the spending (independent chances)."""
    left, total = 1.0, 0.0
    for _, c, p in order:
        total += left * c
        left *= 1 - p
    return total


def screening() -> None:
    say("-- A: order of the questions")
    for q, c, p in QUESTIONS:
        say(f"  {q:12s} cost {c:4d}, stop {p:.2f}, cost per stop {c / p:6.0f}")
    good = sorted(QUESTIONS, key=lambda r: r[1] / r[2])
    say(f"  expected spend: by cost per stop {expected_spend(good):.0f} ({[r[0] for r in good]});"
        f" reverse {expected_spend(good[::-1]):.0f}; all paid {sum(r[1] for r in QUESTIONS)}")
    a, b = QUESTIONS[2], QUESTIONS[3]
    say(f"  two questions: survey first {expected_spend([a, b]):.0f}, mast first {expected_spend([b, a]):.0f}")
    say(f"  P-South: energy lost by the limit {275 - 262} GWh = {(1 - 262 / 275) * 100:.1f} %")


def tri_mean(a, m, b):
    return (a + m + b) / 3


def tri_sd(a, m, b):
    return ((a * a + m * m + b * b - a * m - a * b - m * b) / 18) ** 0.5


def tri_q(a, m, b, p):
    f = (m - a) / (b - a)
    return a + (p * (b - a) * (m - a)) ** 0.5 if p < f else b - ((1 - p) * (b - a) * (b - m)) ** 0.5


def costs() -> None:
    say("-- A: cost of P-Central as a range")
    base = src.SITES[C]["capex"] / 1.05
    cls = examples_h.CLASS["feasibility"]
    mean = var = 0.0
    q80 = q50 = 0.0
    for item, share in examples_h.SHARES.items():
        b = base * share
        lo, hi = cls[item]
        t = (b * (1 + lo), b, b * (1 + hi))
        mean += tri_mean(*t)
        var += tri_sd(*t) ** 2
        q80 += tri_q(*t, 0.8)
        q50 += tri_q(*t, 0.5)
        say(f"  {item:12s} base {b:8,.0f}  {lo * 100:+.0f}/{hi * 100:+.0f} %  mean {tri_mean(*t):8,.0f}  sd {tri_sd(*t):6,.0f}")
    say(f"  base {base:,.0f}; mean {mean:,.0f} ({(mean / base - 1) * 100:+.1f} %); sd {var ** 0.5:,.0f};"
        f" normal P80 {mean + 0.8416 * var ** 0.5:,.0f}")
    rng = np.random.default_rng(22)
    n = 200_000
    ind = np.zeros(n)
    com = np.zeros(n)
    half = np.zeros(n)
    u0 = rng.random(n)
    for item, share in examples_h.SHARES.items():
        b = base * share
        lo, hi = cls[item]
        a, m, c = b * (1 + lo), b, b * (1 + hi)
        qf = np.vectorize(lambda p, a=a, m=m, c=c: tri_q(a, m, c, p))
        grid = np.linspace(0, 1, 2001)
        tab = qf(grid)
        u1 = rng.random(n)
        ind += np.interp(u1, grid, tab)
        com += np.interp(u0, grid, tab)
        mix = np.where(rng.random(n) < 0.5, u0, u1)
        half += np.interp(mix, grid, tab)
    held = base * 1.05
    for nm, x in (("independent", ind), ("moving together", com)):
        p50, p80, p90 = np.percentile(x, [50, 80, 90])
        say(f"  {nm:16s} P50 {p50:,.0f} P80 {p80:,.0f} ({(p80 / base - 1) * 100:.1f} %) P90 {p90:,.0f};"
            f" chance that {held:,.0f} is enough {np.mean(x <= held) * 100:.0f} %, that the base is {np.mean(x <= base) * 100:.0f} %")
    h, _ = np.histogram(ind, bins=np.arange(136, 178, 1) * 1000.0, density=True)
    h2, _ = np.histogram(com, bins=np.arange(136, 178, 1) * 1000.0, density=True)
    csv("ch22-r-cost.csv", "c,ind,com", [(136.5 + i, f"{a * 1e5:.3f}", f"{b * 1e5:.3f}") for i, (a, b) in enumerate(zip(h, h2))])
    r80 = model.run(capex_scale=158_443 / held, size_on_case=True)
    say(f"  model with the P80 cost 158,443: NPV {r80['npv']:,.0f}, equity IRR {r80['equity_irr'] * 100:.2f} %")
    r80 = model.run(capex_scale=(base * (q80 / base)) / held, size_on_case=True)
    say(f"  model with the P80 'together' {q80:,.0f}: NPV {r80['npv']:,.0f}, equity IRR {r80['equity_irr'] * 100:.2f} %")


# ----------------------------------------------------------- B scores
def score_table() -> None:
    say("-- B: scores, corrected sheet, a herding family = one household")
    s = matrix()
    for k, (lab, f, hib) in enumerate(CRITERIA):
        say(f"  {lab:17s} raw " + " ".join(f"{f(fact(n)):10.2f}" for n in lab_b.NAMES)
            + "   score " + " ".join(f"{s[i, k]:.3f}" for i in range(3)))
    for who, w in lab_b.WEIGHTS.items():
        say(f"  {who}: " + " ".join(f"{x:.3f}" for x in ap.weighted(s, w))
            + "   first in " + " ".join(f"{x * 100:.1f} %" for x in ap.rank_stability(s, w)))
    say(f"  dominated: {ap.dominated(s)}")
    for i, n in enumerate(lab_b.NAMES):
        say(f"  {n} terms developer: " + " + ".join(f"{a * b:.3f}" for a, b in zip(lab_b.WEIGHTS["developer"], s[i])))
        say(f"  {n} terms lender: " + " + ".join(f"{a * b:.3f}" for a, b in zip(lab_b.WEIGHTS["lender"], s[i])))
    csv("ch22-r-scores.csv", "who,north,central,south",
        [(who, *[f"{x:.4f}" for x in ap.weighted(s, w)]) for who, w in lab_b.WEIGHTS.items()])

    def show(lab: str, m) -> None:
        say(f"  {lab}: " + "; ".join(f"{who} " + " ".join(f"{x:.2f}" for x in ap.weighted(m, w))
                                     for who, w in lab_b.WEIGHTS.items()))
    h = matrix(seasonal=0.5)
    show(f"herding family = half a household (social {h[0, 5]:.2f} {h[1, 5]:.2f} {h[2, 5]:.2f})", h)
    show("nest counted like 20 % overlap", matrix(central={"bird_overlap": 0.20}))
    keep = [0, 1, 2, 3, 6]
    for who, w in lab_b.WEIGHTS.items():
        t = ap.weighted(s[:, keep], np.array(w)[keep])
        say(f"  without environment and social, {who}: " + " ".join(f"{x:.2f}" for x in t))
    m = matrix((C, S))
    for who in ("developer", "lender"):
        t = ap.weighted(m, lab_b.WEIGHTS[who])
        say(f"  set of two, {who}: central {t[0]:.2f}, south {t[1]:.2f}")
    sw = np.array([100, 80, 50, 35, 20, 20, 30.0])
    say(f"  swing weights {np.round(sw / sw.sum(), 3)}: " + " ".join(f"{x:.2f}" for x in ap.weighted(s, sw / sw.sum())))
    q = np.array([src.SITES[n]["energy_q"] for n in lab_b.NAMES])
    w = lab_b.WEIGHTS["developer"]
    for lab, col in (("times quality", q * s[:, 0]), ("towards 0.5", 0.5 + q * (s[:, 0] - 0.5))):
        s4 = s.copy()
        s4[:, 0] = col
        say(f"  energy score {lab} ({col[0]:.2f} {col[1]:.2f} {col[2]:.2f}): " + " ".join(f"{x:.2f}" for x in ap.weighted(s4, w)))
    w0 = np.array(w)
    rows = []
    for we in np.arange(0.0, 1.0001, 0.05):
        ww = w0.copy()
        ww[1:] = w0[1:] / w0[1:].sum() * (1 - we)
        ww[0] = we
        rows.append((f"{we * 100:.0f}", *[f"{x:.3f}" for x in ap.weighted(s, ww)]))
    csv("ch22-r-flip.csv", "w,north,central,south", rows)
    rest = [(t - w0[0] * s[i, 0]) / 0.7 for i, t in enumerate(ap.weighted(s, w))]
    x = (rest[1] - rest[0]) / ((1 - s[1, 0]) + rest[1] - rest[0])
    say(f"  other criteria together: north {rest[0]:.3f}, central {rest[1]:.3f}, south {rest[2]:.3f}; flip weight {x * 100:.1f} %")
    d = np.random.default_rng(22).dirichlet(w0 * 20, 5000)[:, 0]
    say(f"  random energy weights of the developer: middle two thirds {np.percentile(d, 16):.2f} to {np.percentile(d, 84):.2f}")


# ----------------------------------------------------------- D money
def restoration(n: str) -> float:
    f = fact(n)
    return f["households"] * 60.0 + f["displaced"] * 400 + f["grazing_ha"] * 1.2 + f["seasonal"] * 20


def finance(name: str, extra: float = 0.0, battery: bool = True, base_energy: bool = False) -> dict:
    """lab_d.site_finance with an extra cost, without the battery, or with
    the first draft's hidden error (debt sized on P-Central's energy)."""
    f = src.SITES[name]
    keep = s21.P90_1Y
    s21.P90_1Y = 1 - 1.282 * lab_d.U_SITE[name]
    e = f["energy"] / 295.14
    cap = f["capex"] + f["reinforce"] + extra
    if not battery:
        cap -= s21.capex_total(True) - s21.capex_total(False)
    r = model.run(energy_scale=e, size_on_case=not base_energy, battery=battery,
                  capex_scale=cap / s21.capex_total(battery))
    s21.P90_1Y = keep
    r["months"] = f["schedule"]
    r["today"] = today(r["npv"], name)
    return r


def dated(name: str, battery: bool = True) -> float:
    """Value today as a sum of dated project cash flows: the building money
    12 months before and on the first day of operation, then year ends."""
    r = finance(name, battery=battery)
    m = src.SITES[name]["schedule"]
    ph = np.array(s21.TERMS["construction"])
    flow = [(m - 12, -r["capex"] * ph[0]), (m, -r["capex"] * ph[1])]
    base = r["ebitda"] - r["repl"] - r["dwc"] - r["decom"]
    tax = fn.tax_schedule(r["ebitda"] - r["repl"], r["dep"], np.zeros(len(base)), s21.TERMS["tax"])
    flow += [(m + 12 * (y + 1), base[y] - tax[y]) for y in range(len(base))]
    return sum(c / 1.075 ** (t / 12) for t, c in flow)


def money() -> None:
    say("-- D: money")
    for n in src.SITES:
        r = finance(n)
        say(f"  {n}: energy {src.SITES[n]['energy']}, cost {r['capex']:,.0f}, debt {r['debt']:,.0f}, equity {r['equity']:,.0f},"
            f" equity IRR {r['equity_irr'] * 100:.2f}, NPV at operation {r['npv']:,.0f}, months {r['months']},"
            f" factor {1.075 ** (-r['months'] / 12):.4f}, today {r['today']:,.0f}, min DSCR {r['min_dscr']:.2f}")
    d = finance(C)["today"] - finance(N)["today"]
    say(f"  difference today {d:,.0f} = {d / 156450 * 100:.3f} % of the building cost; in energy {d / 1935 * 2.9514 * 1.075 ** (32 / 12):.2f} GWh a year")
    for n in src.SITES:
        r = finance(n, base_energy=True)
        say(f"  hidden error, debt on 295 GWh: {n} debt {r['debt']:,.0f}, min DSCR {r['min_dscr']:.2f}, equity IRR {r['equity_irr'] * 100:.2f}")
    say(f"  restoration budgets: " + ", ".join(f"{n} {restoration(n):,.0f}" for n in src.SITES))
    for n in src.SITES:
        r = finance(n, extra=restoration(n))
        say(f"  with the restoration budget: {n} NPV at operation {r['npv']:,.0f}, today {r['today']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}")
    p = {N: (187_039, 199_335), C: (153_249, 158_443), S: (None, None)}
    base_s = src.SITES[S]["capex"] / 1.05
    p[S] = (base_s * 153_249 / 149_000, base_s * 1.063)
    for q, lab in ((0, "P50"), (1, "P80")):
        for n in src.SITES:
            r = finance(n, extra=p[n][q] - src.SITES[n]["capex"] - src.SITES[n]["reinforce"])
            say(f"  cost at its own {lab} ({p[n][q]:,.0f}): {n} NPV at operation {r['npv']:,.0f}, today {r['today']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}")
    for n in src.SITES:
        r = finance(n, battery=False)
        say(f"  without battery: {n} cost {r['capex']:,.0f}, NPV at operation {r['npv']:,.0f}, today {r['today']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}")
    for t in (62.5, 65, 70, 75, 80):
        vals = []
        for n in src.SITES:
            f = src.SITES[n]
            keep = s21.P90_1Y
            s21.P90_1Y = 1 - 1.282 * lab_d.U_SITE[n]
            e = f["energy"] / 295.14
            r = model.run(energy_scale=e, size_on_case=True, tariff=float(t),
                          capex_scale=(f["capex"] + f["reinforce"]) / s21.capex_total())
            s21.P90_1Y = keep
            vals.append(today(r["npv"], n))
        say(f"  tariff {t}: NPV today " + ", ".join(f"{x:,.0f}" for x in vals))
    b = model.run()
    e1 = model.run(energy_scale=1.01, size_on_case=True)["npv"] - b["npv"]
    c1 = model.run(capex_scale=1.01, size_on_case=True)["npv"] - b["npv"]
    say(f"  +1 % energy {e1:+,.0f}; +1 % cost {c1:+,.0f}; per GWh {e1 / 2.9514:,.0f}; per 1,000 of cost {c1 / 1.5645:,.0f}")
    say(f"  North minus Central by rates: {34.86 * e1 / 2.9514:,.0f} {24.55 / 1.5645 * c1:,.0f}; sum {34.86 * e1 / 2.9514 + 24.55 / 1.5645 * c1:,.0f}; model {finance(N)['npv'] - finance(C)['npv']:,.0f}")
    t0 = today(b["npv"], C)
    say(f"  waiting, central today {t0:,.0f}: one month {t0 * (1 - 1.075 ** (-1 / 12)):.0f}, two {t0 * (1 - 1.075 ** (-2 / 12)):.0f}; 22 months on North's {finance(N)['npv'] * (1 - 1.075 ** (-22 / 12)):,.0f}")
    for q, u in (("P-North with sigma 5.1 %", 0.051),):
        keep = lab_d.U_SITE[N]
        lab_d.U_SITE[N] = u
        say(f"  {q}: equity IRR {finance(N)['equity_irr'] * 100:.2f}")
        lab_d.U_SITE[N] = keep
    # chapter 22's own second route: dated cash flow seen from today
    say(f"  dated cash flow from today: " + ", ".join(f"{n} {dated(n):,.0f}" for n in src.SITES))


# ----------------------------------------------------------- C plan
NOW3 = {   # three-point months left at the month-14 review (teaching, A-314)
    "grid study and offer": (1, 2, 5), "land agreements": (2, 3, 8),
    "permits": (6, 8, 14), "front-end design": (5, 6, 8),
    "PPA negotiation": (6, 8, 14), "financing and close": (4, 6, 9)}


def plan() -> None:
    say("-- C: network by hand")
    ef = {}
    for t, (d, pre) in examples_c.TASKS.items():
        st = max((ef[q] for q in pre), default=0.0)
        ef[t] = st + d
    total, _, slack = ap.critical_path(examples_c.TASKS)
    for t, (d, _) in examples_c.TASKS.items():
        say(f"  {t:28s} start {ef[t] - d:4.0f} end {ef[t]:4.0f} latest end {ef[t] + slack[t]:4.0f} float {slack[t]:3.0f}")
    csv("ch22-r-gantt.csv", "k,start,dcrit,dnon,slack",
        [(i + 1, f"{ef[t] - examples_c.TASKS[t][0]:.0f}",
          f"{examples_c.TASKS[t][0] if slack[t] < 1e-9 else 0:.0f}",
          f"{0 if slack[t] < 1e-9 else examples_c.TASKS[t][0]:.0f}", f"{slack[t]:.0f}")
         for i, t in enumerate(examples_c.TASKS)])
    say("-- C: dates")
    for t, (a, m, b) in examples_h.THREE.items():
        say(f"  {t:28s} mean {tri_mean(a, m, b):5.2f} (plan {m})")
    say(f"  two chains, each on time in half of the cases: both {0.5 * 0.5:.2f}; three {0.5 ** 3:.3f}")
    rng = np.random.default_rng(22)
    n = 40_000
    d = {t: rng.triangular(*v, n) for t, v in examples_h.THREE.items()}
    w = d["wind campaign (12 mo)"] + d["energy yield report"] + d["PPA negotiation"]
    e = np.maximum(d["ESIA baseline and report"], d["land options and access"]) + d["permits"]
    g = np.maximum(d["wind campaign (12 mo)"] + d["energy yield report"],
                   np.maximum(d["grid study and offer"], d["land options and access"] + d["geotechnical survey"])) + d["front-end design"]
    la = d["land options and access"] + d["land agreements"]
    tot = np.maximum.reduce([w, e, g, la]) + d["financing and close"]
    say(f"  month 0, {n} draws: P50 {np.percentile(tot, 50):.1f} P80 {np.percentile(tot, 80):.1f}, <= 28: {np.mean(tot <= 28) * 100:.1f} %")
    say(f"    chance that each chain alone meets month 22: wind/PPA {np.mean(w <= 22) * 100:.0f} %, ESIA/permits {np.mean(e <= 22) * 100:.0f} %, both {np.mean((w <= 22) & (e <= 22)) * 100:.0f} %, financing within 6: {np.mean(d['financing and close'] <= 6) * 100:.0f} %")
    x = {t: rng.triangular(*v, n) for t, v in NOW3.items()}
    a = x["grid study and offer"] + x["front-end design"]
    m = np.maximum.reduce([a, x["permits"], x["PPA negotiation"], x["land agreements"]])
    now = 14 + m + x["financing and close"]
    say(f"  month 14: P50 {np.percentile(now, 50):.1f} P80 {np.percentile(now, 80):.1f}, <= 28: {np.mean(now <= 28) * 100:.1f} %")
    say(f"    last to arrive: grid+design {np.mean(m == a) * 100:.0f} %, permits {np.mean(m == x['permits']) * 100:.0f} %, PPA {np.mean(m == x['PPA negotiation']) * 100:.0f} %, land {np.mean(m == x['land agreements']) * 100:.1f} %")
    csv("ch22-r-dates.csv", "m,zero,now", [(k, f"{np.mean(tot <= k) * 100:.1f}", f"{np.mean(now <= k) * 100:.1f}") for k in range(22, 42)])
    # the grid offer two more months late
    say(f"  grid offer four months from the review: licence month {14 + 4 + 2 + 3}, close month {14 + 4 + 6 + 6}")
    say("-- C: budget, risks, information")
    say(f"  register {ap.risk_cost([(0.4, 2500), (0.15, 8000), (0.2, 3000), (0.3, 4500), (0.25, 6200)]):,.0f}"
        f" = {5700 / 149000 * 100:.1f} % of the base cost")
    p = np.array([0.4, 0.15, 0.2, 0.3, 0.25])
    c = np.array([2500, 8000, 3000, 4500, 6200])
    say(f"  chance that none happens {np.prod(1 - p) * 100:.0f} %; all happen {c.sum():,}")
    hit = rng.random((n, 5)) < p
    tot_r = hit @ c
    say(f"  register P50 {np.percentile(tot_r, 50):,.0f}, P80 {np.percentile(tot_r, 80):,.0f}, P90 {np.percentile(tot_r, 90):,.0f}")
    say(f"  survey that finds 80 % of the stops: {0.5 * 0.8 * 1500 - 120:,.0f}; break-even chance {120 / 1500:.2f}")
    tree()


STAGES = {N: [(120, .50), (1_800, .60), (2_600, .60), (2_500, .75)],
          C: [(2_200, .75), (2_500, .80)],
          S: [(950, .75), (2_200, .70), (2_500, .80)]}


def end_value(name: str, battery: bool, fixed: bool = False, extra: float = 0.0) -> float:
    """Value today at the end of the tree: the model without its development
    line, because the tree counts the development money itself."""
    run = corrected if fixed else finance
    return run(name, battery=battery, extra=extra - DEVELOPMENT)["today"]


def tree() -> None:
    say("-- C: tree; end value from a run without the development line")
    roll = examples_h.rollback
    for bat in (True, False):
        for fx in (False, True):
            v = end_value(C, bat, fx)
            g3 = max(0, .80 * v - 2_500)
            say(f"  P-Central battery {bat}, corrected {fx}: end value {v:,.0f}; gate 3 (money of stage 4) {.80 * v - 2_500:,.0f};"
                f" today (money of stage 3) {.75 * g3 - 2_200:,.0f}; break-even chance of stage 3 {2_200 / g3:.2f}")
    v = end_value(C, False)
    say(f"  spend expected {2_200 + .75 * 2_500:,.0f}, receipts {.6 * v:,.0f}; model at operation {finance(C)['npv']:,.0f} -> {finance(C, extra=-DEVELOPMENT)['npv']:,.0f};"
        f" without battery {finance(C, battery=False)['npv']:,.0f} -> {finance(C, extra=-DEVELOPMENT, battery=False)['npv']:,.0f}")
    vx = end_value(C, False, True, restoration(C))
    tx = roll(STAGES[C], vx)
    say(f"  without battery, corrected and with the livelihood budget: end value {vx:,.0f}, tree {tx:,.0f}")
    dear = 158_443 - 156_450
    say(f"  the same with the P80 cost: tree {roll(STAGES[C], end_value(C, False, True, restoration(C) + dear)):,.0f}")
    need = (2_200 / .75 + 2_500) / .80
    drop = (vx - need) * 1.075 ** (32 / 12) / .9026
    say(f"  end value that stops: {need:,.0f}; extra building cost that stops {drop:,.0f} = {drop / 142_800 * 100:.0f} % of 142,800")
    t = roll(STAGES[C], end_value(C, False, True))
    say(f"  partner on the plan without battery, corrected {t:,.0f}: partner {.49 * t - 600:,.0f}, developer {.51 * t + 600:,.0f}, fair premium {.49 * t:,.0f}; own spend {.51 * 4_075:,.0f}")
    for bat in (True, False):
        say(f"  P-North battery {bat}: tree {roll(STAGES[N], end_value(N, bat)):,.0f}; with its livelihood budget {roll(STAGES[N], end_value(N, bat, extra=restoration(N))):,.0f}; end value {end_value(N, bat):,.0f}")
        keep = src.SITES[S]["energy"]
        src.SITES[S]["energy"] = 275.0
        t = roll(STAGES[S], end_value(S, bat))
        r = finance(S, battery=bat)
        src.SITES[S]["energy"] = keep
        say(f"  P-South lifted, battery {bat}: at operation {r['npv']:,.0f}, today {r['today']:,.0f}, tree {t:,.0f}; study first {.4 * t - 250:,.0f}")


# ----------------------------------------------------------- G people
def people() -> None:
    say("-- G: people")
    for n in src.SITES:
        f = fact(n)
        say(f"  {n}: households {f['households'] * 60:,} + displaced {f['displaced'] * 400:,} + grazing {f['grazing_ha'] * 1.2:,.0f} + seasonal {f['seasonal'] * 20:,} = {restoration(n):,.0f}")
    say(f"  P-South influx with 60 % local: {450 * 0.4 / 1500 * 100:.0f} %; central {450 * .6 / 3500 * 100:.1f} %")
    months = np.arange(1, 19)
    curve = np.sin(np.pi * (months - 0.5) / 18) ** 1.5
    wk = 450 * curve / curve.max()
    csv("ch22-r-workers.csv", "m,all,out", [(m, f"{a:.0f}", f"{0.6 * a:.0f}") for m, a in zip(months, wk)])
    camp = wk.sum() * 0.6 * 30 * 0.1
    say(f"  workers mean {wk.mean():.0f}; camp water with the curve {camp:,.0f} m3 (peak all the time {270 * .1 * 540:,.0f})")
    fixed = 12 * 650 * 0.2 + 900 + 600
    for lab, dust in (("dust 2 m3/km a day", 25 * 2 * 300), ("dust 5 m3/km a day", 25 * 5 * 300), ("dust 8 m3/km a day", 25 * 8 * 300)):
        for l2, cw in (("camp peak", 14_580), ("camp curve", camp)):
            t = fixed + dust + cw
            say(f"  water: {lab}, {l2}: demand {t:,.0f}, short {t - 21_600:,.0f}")


# ----------------------------------------------------------- E, F
CABLE_KM = s18.EXPORT["underground cable"]["cost_per_km"]
ROUTES = [   # km, k u per km (chapter 18), parcels, crossings, months of land and permits
    ("A chapter 14 route", 7.06, 450.0, 2, 3, 10),
    ("B along the road", 10.0, 450.0, 0, 1, 6),
    ("C cable on route A", 7.06, CABLE_KM, 2, 3, 8)]


def breakevens(name: str) -> tuple[float, float]:
    """Energy share at which the least cover is 1, and at which the NPV is 0.
    Unlike examples_k, the site's own P90 also shapes the instalments here."""
    f, keep = src.SITES[name], s21.P90_1Y
    s21.P90_1Y = 1 - 1.282 * lab_d.U_SITE[name]
    e, k = f["energy"] / 295.14, (f["capex"] + f["reinforce"]) / s21.capex_total()
    # the loan is fixed at close on the site's P50; a poor year comes later,
    # so this is the one place that does NOT size the loan on the case
    debt = model.run(energy_scale=e, size_on_case=True, capex_scale=k)["debt"]

    def at(x: float) -> dict:
        return model.run(energy_scale=e * x, sizing_energy=e, capex_scale=k, debt=debt)
    out = (fn.breakeven(lambda x: at(x)["min_dscr"], 0.5, 1.2, 1.0),
           fn.breakeven(lambda x: at(x)["npv"], 0.5, 1.5, 0.0))
    s21.P90_1Y = keep
    return out


def governance() -> None:
    say("-- E: route options, line of 7.06 km (teaching)")
    for n, km, u, par, cr, mo in ROUTES:
        say(f"  {n:20s} {km:5.2f} km  {km * u + 60 * cr:7,.0f} k u  {mo} months")
    a, b, c = (km * u + 60 * cr for _, km, u, _, cr, _ in ROUTES)
    say(f"  B - A {b - a:,.0f}; C / A {c / a:.1f}; B - A in NPV about {(b - a) * 902.6 / 1000:,.0f}")
    say(f"  a refusal of six months costs {6 * 1_527:,}; route B pays above a chance of {(b - a) / (6 * 1_527):.3f}; (B - A) is {(b - a) / 1_527 * 30:.0f} days of delay")
    say("-- F: supply")
    for nm, lead, need, val in (("transformers", 24, 12, 4000), ("turbines", 18, 10, 52000), ("switchgear", 15, 10, 2500), ("inverters", 9, 5, 3000)):
        early = lead - need
        say(f"  {nm}: order at month {28 - early}; reservation {0.1 * val:,.0f}")
    say(f"  close at 33.6 and order at month 16: transformer stands ready at month {16 + 24}, needed month {33.6 + 12:.1f}")
    say(f"  start of building 28: site need month 40; order only at close: delivery month 52, 12 months late")
    df_rows = [24, 18, 26, 25, 22, 30, 25, 30, 20, 28, 25, 18]
    csv("ch22-r-weather.csv", "m,d", list(enumerate(df_rows, 1)))
    say(f"  window days in the year {sum(df_rows)}; 36 days: {36 / 30:.1f} to {36 / 18:.1f} months")
    say("-- F: downside")
    for n in src.SITES:
        x_d, x_n = breakevens(n)
        u = lab_d.U_SITE[n]
        say(f"  {n}: DSCR 1 at {x_d * 100:.1f}, NPV 0 at {x_n * 100:.1f}, P90 {100 - 128.2 * u:.1f}, P99 {100 - 232.6 * u:.1f};"
            f" sigmas to DSCR 1: {(1 - x_d) / u:.3f}; exact boundary {x_d * 100:.3f}")
    b = model.run()
    for k in (1.05, 1.10, 1.20, 1.30):
        r = model.run(capex_scale=k, size_on_case=True)
        r2 = model.run(capex_scale=k, debt=b["debt"])
        say(f"  cost x {k:.2f}: NPV {r['npv']:,.0f}, equity IRR {r['equity_irr'] * 100:.2f}, debt {r['debt']:,.0f}, min DSCR {r['min_dscr']:.2f}")
    say(f"  classes of 156,450: -30/+50 {0.7 * 156450:,.0f} {1.5 * 156450:,.0f}; -20/+30 {0.8 * 156450:,.0f} {1.3 * 156450:,.0f}; -10/+15 {0.9 * 156450:,.0f} {1.15 * 156450:,.0f}")
    e = model.run()["npv"]
    say(f"  cost rise that takes all the NPV: {e / 1412 :.1f} %")


# ----------------------------------------------------------- studio
def own_loan(name: str, battery: bool = True) -> tuple[float, str]:
    """Second route to a site's loan: plain sums, no call of the model.
    Cover tests on the site's own energy, cap on its own cost."""
    f, t = src.SITES[name], s21.TERMS
    shape = s21.energy_series(t["years"], 1.0) * (1 - t["curtail_uncomp"])
    cost = f["capex"] + f["reinforce"]
    if not battery:
        cost -= s21.capex_total(True) - s21.capex_total(False)
    opex = sum(s21.OPEX.values()) - (0 if battery else 160.0)
    caps = {"cap": t["max_gearing"] * 1.06 * cost}
    for lab, k, cover in (("P50", 1.0, t["dscr_p50"]),
                          ("P90", 1 - 1.282 * lab_d.U_SITE[name], t["dscr_p90"])):
        total = 0.0
        for y in range(1, t["tenor"] + 1):
            up = (1 + t["inflation"]) ** (y - 1)
            cash = shape[y - 1] * f["energy"] / 295.14 * k * t["tariff"] * (1 + t["tariff_index"]) ** (y - 1)
            cash -= opex * up
            if y in s21.REPLACE and (battery or "battery" not in s21.REPLACE[y][0]):
                cash -= s21.REPLACE[y][1] * up
            total += .93 * cash / cover / (1 + t["rate"]) ** y
        caps[lab] = total
    why = min(caps, key=caps.get)
    return caps[why], why


def corrected(name: str, battery: bool = True, extra: float = 0.0) -> dict:
    """The site with the known corrections: energy 294.0/295.14 and the
    washing cost that the yearly budget leaves out (94); the loan is sized
    on the same corrected energy and cost."""
    f, keep = src.SITES[name], s21.P90_1Y
    s21.P90_1Y = 1 - 1.282 * lab_d.U_SITE[name]
    cap = f["capex"] + f["reinforce"] + extra
    if not battery:
        cap -= s21.capex_total(True) - s21.capex_total(False)
    op = sum(s21.OPEX.values()) - (0 if battery else 160.0)
    r = model.run(energy_scale=f["energy"] / 295.14 * 294.0 / 295.14, battery=battery,
                  opex_scale=(op + 94) / op, size_on_case=True,
                  capex_scale=cap / s21.capex_total(battery))
    s21.P90_1Y = keep
    r["today"] = today(r["npv"], name)
    return r


def loans_and_corrections() -> None:
    """Do the loans follow each site's own energy and cost? What is left
    of the ranking after the known energy and washing corrections?"""
    say("-- loans by a second route, plan without battery, corrected energy")
    for battery in (True, False):
        for n in src.SITES:
            r, (loan, why) = finance(n, battery=battery), own_loan(n, battery)
            say(f"  {n} battery {battery}: own loan {loan:,.0f} ({why}), model {r['debt']:,.0f}; equity IRR"
                f" {r['equity_irr'] * 100:.2f}, at operation {r['npv']:,.0f}, today {r['today']:,.0f}, min DSCR {r['min_dscr']:.2f}")
    for battery in (True, False):
        for n in src.SITES:
            r = corrected(n, battery)
            say(f"  corrected 294.0/295.14 and washing +94, {n} battery {battery}: equity IRR {r['equity_irr'] * 100:.2f},"
                f" at operation {r['npv']:,.0f}, today {r['today']:,.0f}, debt {r['debt']:,.0f}, min DSCR {r['min_dscr']:.3f};"
                f" and with the livelihood budget today {corrected(n, battery, restoration(n))['today']:,.0f}")


def studio() -> None:
    say("-- studio: dossier Q")
    crf15 = 0.06 / (1 - 1.06 ** -15)
    af = 1 / crf15
    say(f"  annuity factor 6 %/15 {af:.3f}")
    cap_claim, cap_ok = 40 + 22, 40 + 8
    say(f"  cap claimed {cap_claim} MW, with the lowest load {cap_ok} MW")
    e0, lost = 180.0, 5.0
    e1 = e0 - lost
    sig1 = (6.0 ** 2 + 5.3 ** 2) ** 0.5
    say(f"  sigma one year {sig1:.2f} %; P90 claimed {e0 * (1 - 1.282 * .06):.1f}; P50 {e1:.1f}; P90 1 yr {e1 * (1 - 1.282 * .08):.1f}")
    p90 = e1 * (1 - 1.282 * 0.08)
    extra, opex = 550.0, 2400.0
    m0 = e0 * 70 + extra - opex
    say(f"  margin claimed {m0:,.0f}; loan claimed {af * m0 / 1.30:,.0f} at 1.30 on P50; share asked 80 % of 94,500 = {0.8 * 94500:,.0f}, service {0.8 * 94500 * crf15:,.0f}, claimed cover {m0 / (0.8 * 94500 * crf15):.2f}")
    m50, m90 = e1 * 70 - opex, p90 * 70 - opex
    l50, l90 = af * m50 / 1.30, af * m90 / 1.20
    say(f"  margin P50 {m50:,.0f}, P90 {m90:,.0f}; loans {l50:,.0f}, {l90:,.0f}")
    sv = 0.8 * 94500 * crf15
    say(f"  the asked loan 75,600 in the true P50 {m50 / sv:.2f}, P90 {m90 / sv:.2f}")
    say(f"  battery: 20 MWh, 10-90 % {0.8 * 20:.0f} MWh, x sqrt eff .93 = {0.8 * 20 * .93:.1f}; after fade 0.8 {0.8 * .8 * 20:.1f}, delivered {0.8 * .8 * 20 * .93:.1f}; at 10 MW {0.8 * 20 * .93 / 10 * 60:.0f} min, {0.8 * .8 * 20 * .93 / 10 * 60:.0f} min")
    lost = e1 * 70 * 8 / 12
    say(f"  one transformer out for 8 months: lost sales {lost:,.0f}; cash of that year {e1 * 70 - opex - lost:,.0f} against the service {l90 / af:,.0f};"
        f" 1 % a year = {.01 * lost:,.0f} a year; two units, 3 % of the energy lost {.03 * lost:,.0f}")
    base, sunk = 90_000.0, 2_000.0
    fut = base - sunk
    say(f"  cost claimed {base * 1.05:,.0f}; future base {fut:,.0f}; with 9 % {fut * 1.09:,.0f}")
    need = fut * 1.09
    say(f"  own money needed: claimed {94500 - 75600:,.0f}; review {need - l90:,.0f}")
    say(f"  dates: claimed {12 + 9 + 5}; from month 10: birds {10 + 6 + 9 + 5}, grid {10 + 4 + 6 + 5}; transformer order month {30 - 12}, permits month {10 + 6 + 9}")
    v = 5000.0
    a = 0.9 * v - 1800
    say(f"  tree claimed: {a:,.0f}, {0.8 * a - 1200:,.0f}")
    b = 0.75 * v - 1800
    say(f"  tree review: {b:,.0f}, {0.6 * b - 1200:,.0f}; with the evidence first {0.6 * (b - 1200) - 150:,.0f}")
    say(f"  score: claimed Q 0.3*1+0.3*.6+0.2*.7+.2*.8 = {0.3 + .18 + .14 + .16:.2f}")


def main() -> None:
    screening()
    costs()
    score_table()
    money()
    plan()
    people()
    governance()
    loans_and_corrections()
    studio()
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
