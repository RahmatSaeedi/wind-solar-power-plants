"""Chapter 52 (rewrite): every number of the lessons, the project sheet and the
exercises, plus the data of the figures.

The combiner case, the tests, the work orders and the vibration readings are
synthetic with planted faults (A-530 to A-537). Rates, times and prices come
from chapters 10, 11, 18, 25, 28, 29, 37, 39 and 44 and are teaching values.
The older scripts of this folder print the first draft and are kept only
because chapters 56 and 59 import them.

Run from the project root:   python -m companion.ch52.lessons
Writes companion/ch52/expected/lessons.txt and diagrams/data/ch52-r-*.csv.
"""
from __future__ import annotations

import datetime as dt
import math
from functools import lru_cache

import numpy as np
from scipy.stats import chi2

from companion.ch10 import lab_d as s10
from companion.ch15 import sources as s15
from companion.ch37.lessons import SERVICE_H, SYSTEMS
from companion.ch52.common import EXPECTED, csv
from plantp import ram

OUT: list[str] = []
PRICE = 70.0                                    # u/MWh
ANNUITY = 0.07 / (1 - 1.07 ** -25)              # chapter 21


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.6g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


def date(d: int) -> str:
    return (dt.date(2023, 1, 1) + dt.timedelta(days=int(d))).strftime("%d %b")


@lru_cache(maxsize=1)
def hours() -> dict:
    y = s15.plant_year()
    return {k: np.asarray(y[k], float) for k in ("w_lt", "w_av", "pv_deg", "pv_av", "poc", "net")}


# ------------------------------------------------------------ the combiner case
# [start: case]
DAY = dict(sensor=150, four=152, seen=172, cleaned=174, washed=180, nine=190,
           others=196, box=214, read=221, fixed=224)
STRINGS = 420                                   # in a block; 20 in a combiner
WASH_GAIN = .010                                # one washed block against nine dusty ones
SENSOR_SLOPE = .0012                            # the dome gets dirtier, a day


def strings_out(d: int) -> int:
    """Strings of CB14 that give nothing on day d."""
    if d < DAY["four"] or d >= DAY["fixed"]:
        return 0
    return 4 if d < DAY["nine"] else 9 if d < DAY["box"] else 20


def sensor_low(d: int) -> float:
    return SENSOR_SLOPE * (d - DAY["sensor"]) if DAY["sensor"] <= d < DAY["cleaned"] else 0.0


def cleaner(d: int) -> float:
    return WASH_GAIN if DAY["washed"] <= d < DAY["others"] else 0.0
# [end: case]


@lru_cache(maxsize=1)
def case() -> dict:
    """Two daily ratios of block =PVF2-3, days 120 to 243: against its own
    sensor and against the median of the nine other blocks."""
    rng = np.random.default_rng(53)
    days = np.arange(120, 244)
    clean = hours()["pv_av"].reshape(365, 24).sum(1)[days] / 10
    peers = clean * (1 + rng.normal(0, .006, (9, len(days))))
    noise = rng.normal(0, .005, len(days))
    block = clean * (1 + noise)
    out = np.array([strings_out(d) for d in days])
    lost = clean * out / STRINGS
    block = (block - lost) * (1 + np.array([cleaner(d) for d in days]))
    own = block / clean / (1 - np.array([sensor_low(d) for d in days])) * (1 + rng.normal(0, .006, len(days)))
    peer = block / np.median(peers, axis=0)
    base = days < 150
    return dict(days=days, clean=clean, own=own / np.median(own[base]), peer=peer / np.median(peer[base]),
                lost=lost, out=out)


def above(z: float) -> float:
    """Chance that a normal value lies more than z deviations above its mean."""
    return .5 * math.erfc(z / math.sqrt(2))


def cusum(ratio, days, start: int, k: float = .5, h: float = 3.0) -> int:
    s = 0.0
    for d, r in zip(days, ratio):
        if d < start:
            continue
        s = max(0.0, s - 100 * (r - 1) - k)
        if s > h:
            return int(d)
    return -1


def weak_combiner() -> None:
    c = case()
    d = c["days"]
    csv("ch52-r-ratio.csv", "d,own,peer", [(int(a), f"{100 * b:.2f}", f"{100 * p:.2f}")
                                         for a, b, p in zip(d, c["own"], c["peer"])])

    def mean(key, a, b):
        return float(100 * np.mean(c[key][(d >= a) & (d < b)]))
    say("dates", **{k: date(v) for k, v in DAY.items()})
    for name, a, b in (("before", 130, 150), ("june", 163, 172), ("clean sensor", 174, 180), ("washed", 180, 190),
                       ("washed, nine", 190, 196), ("others washed", 196, 214), ("box off", 214, 224), ("fixed", 224, 234)):
        say(f"ratio {name}", own=mean("own", a, b), peer=mean("peer", a, b))
    say("sensor", on22june=100 * sensor_low(172), four=100 * 4 / 420, nine=100 * 9 / 420, all=100 * 20 / 420,
        own_expected=100 * (1 - 4 / 420) / (1 - sensor_low(172)))
    say("cusum", peers=date(cusum(c["peer"], d, 150)), own=date(cusum(c["own"], d, 150)),
        combiner=date(DAY["four"] + math.floor(20 / (20 - 2.5))))
    by = {n: float(c["lost"][c["out"] == n].sum()) for n in (4, 9, 20)}
    days_ = {n: int((c["out"] == n).sum()) for n in (4, 9, 20)}
    total = sum(by.values())
    early = float(c["lost"][(d >= DAY["four"]) & (d < DAY["four"] + 6)].sum())
    say("waiting", d4=days_[4], d9=days_[9], d20=days_[20], string_days=sum(n * k for n, k in days_.items()),
        mwh4=by[4], mwh9=by[9], mwh20=by[20], total=total, ku=total * PRICE / 1000,
        per_string_day=total / sum(n * k for n, k in days_.items()),
        early=early, avoidable=total - early, share=1 - early / total, june_string=early / 24)
    say("stages", undetected=DAY["read"] - DAY["four"], repair=DAY["fixed"] - DAY["read"],
        share=(DAY["read"] - DAY["four"]) / (DAY["fixed"] - DAY["four"]),
        late_share=by[20] / total)
    rng = np.random.default_rng(14)
    amps = 193 * (1 + rng.normal(0, .012, 21))
    amps[13] = 193 * 16 / 20                    # four of twenty strings out
    amps[6] *= .97
    csv("ch52-r-currents.csv", "n,a", [(i + 1, f"{a:.1f}") for i, a in enumerate(amps)])
    med = float(np.median(amps))
    say("currents 22 june", median=med, cb14=float(amps[13]), ratio=float(amps[13]) / med, cb07=float(amps[6]) / med,
        block=float(amps.sum() / (21 * med)))
    csv("ch52-r-lost.csv", "d,sum", [(int(a), f"{b:.2f}") for a, b in zip(d, np.cumsum(c["lost"])) if 150 <= a <= 226])
    noise = .6
    say("accept", one_box_days=math.ceil((1.645 * noise / (100 * 4 / 420 / 2)) ** 2),
        full_z=(100 * 20 / 420 / 2) / noise, mid=100 * 4 / 420 / 2, box_z=10 / 1.2, one_day_wrong=above(100 * 4 / 420 / 2 / noise))
    say("accept box", **{f"dead_passes_{k}": above((lim / .95 - 1) / .012) for k, lim in (("95", .95), ("975", .975))},
        sound_fails_975=above(.025 / .012))
    say("survey", quarter=60 * .25 ** 2, full=60.)
    say("sampling", miss=math.comb(209, 24) / math.comb(210, 24), blank=11, of=210)


# ------------------------------------------------------------ when to act
def strategy() -> None:
    """Three rules for two parts: k u a year for the whole group."""
    rows = {                       # n, failures a year, failure cost, planned cost, times a year planned, share left, check
        "cabinet fan": (22, .10, .6, .25, .5, .35, 0.), "gearbox bearing": (12, .05, 175., 60., .2, .5, 1.2)}
    for name, (n, f, cf, cp, times, left, check) in rows.items():
        say(f"strategy {name}", wait=n * f * cf, calendar=n * (times * cp + f * left * cf),
            condition=n * (check + f * (.4 * cf + .6 * cp)) if check else float("nan"))
    say("gearbox energy", hours=1440, ku=1440 * MW_T * PRICE / 1000)
    say("three marks", fire=10 * 2 * 3, fan=3 * 6 * 4)


PITCH = dict(k=3.0, c=6.0, plan=1.0, fail=4.0)


def age() -> None:
    p = PITCH
    grid = np.round(np.arange(.5, 12.01, .05), 2)
    rate = [ram.age_replacement_rate(t, p["k"], p["c"], p["plan"], p["fail"]) for t in grid]
    mean = ram.w_mean(p["k"], p["c"])
    flat = [ram.age_replacement_rate(t, 1.0, mean, p["plan"], p["fail"]) for t in grid]
    best = int(np.argmin(rate))
    r3 = float(ram.w_reliability(3, 3, 6))
    cyc = float(np.mean([math.exp(-((x + .5) / 1000 * 3 / 6) ** 3) for x in range(1000)]) * 3)
    say("age by hand", survive=r3, cost=r3 * 1 + (1 - r3) * 4, cycle=cyc, rate=(r3 + 4 * (1 - r3)) / cyc)
    say("age", mean=mean, best=float(grid[best]), rate=rate[best], wait=p["fail"] / mean,
        at2=rate[int(np.where(grid == 2)[0][0])], at4=rate[int(np.where(grid == 4)[0][0])],
        flat3=flat[int(np.where(grid == 3)[0][0])], flat12=flat[-1], fleet=36 * (p["fail"] / mean - rate[best]))
    same = [ram.age_replacement_rate(t, 3, 6, 1, 1) for t in grid]
    say("age equal cost", at3=same[int(np.where(grid == 3)[0][0])], wait=1 / mean)
    csv("ch52-r-age.csv", "t,wear,flat", [(f"{t:.2f}", f"{a:.4f}", f"{b:.4f}") for t, a, b in zip(grid, rate, flat) if t >= 1])


def window() -> None:
    pf, act = 26, 14
    for every in (13, 6, 4, 2):
        n = (pf - act) // every
        say(f"look every {every} weeks", chances=n, miss=.4 ** n, naive=.4 ** (pf // every))
    say("window need", n=ram.inspections_needed(.6, .95), weeks=(pf - act) / ram.inspections_needed(.6, .95),
        with_part=(pf - 4) / 4, n_part=(pf - 4) // 4, miss_part=.4 ** ((pf - 4) // 4))


def vibration() -> None:
    """Fortnightly readings of one gearbox bearing; synthetic."""
    rng = np.random.default_rng(9)
    w = np.arange(0, 41, 2)
    v = np.where(w < 20, 1.6, 1.6 * np.exp(.040 * (w - 20))) * (1 + rng.normal(0, .03, len(w)))
    v = np.round(v, 2)
    csv("ch52-r-vibration.csv", "w,v", [(int(a), f"{b:.2f}") for a, b in zip(w, v)])
    base = v[w < 20]
    x, y = w[-8:].astype(float), v[-8:]
    b1, a1 = np.polyfit(x, y, 1)
    b2, a2 = np.polyfit(x, np.log(y), 1)
    stop = 4.5
    res = np.log(y) - (a2 + b2 * x)
    sb = math.sqrt(res @ res / 6 / ((x - x.mean()) ** 2).sum())
    say("vibration", base=float(base.mean()), sd=float(base.std(ddof=1)), last=float(v[-1]), slope=float(b1),
        growth=float(100 * b2), line=float((stop - a1) / b1 - 40), curve=float((math.log(stop) - a2) / b2 - 40),
        soon=float((math.log(stop) - math.log(v[-1])) / (b2 + 1.943 * sb)), first=int(w[np.argmax(v > base.mean() + 3 * base.std(ddof=1))]),
        warn=int(w[np.argmax(v > 2.8)]))
    say("vibration readings", v=" ".join(f"{q:.2f}" for q in v))
    csv("ch52-r-vibfit.csv", "w,line,curve", [(q, f"{a1 + b1 * q:.3f}", f"{math.exp(a2 + b2 * q):.3f}") for q in range(26, 67, 2)])


def hidden() -> None:
    for name, lam, u in (("detector", .02, .005), ("relay", .02, .01), ("diesel", .5, .02)):
        say(f"hidden {name}", years=2 * u / lam, weeks=52 * 2 * u / lam)
    lam, short, long_, seen = .5, 1 / 12, 1.0, .7
    a, b = seen * lam * short / 2, (1 - seen) * lam * long_ / 2
    say("diesel", monthly=lam * short / 2, seen=a, unseen=b, true=a + b, quarter=a + (1 - seen) * lam * .25 / 2,
        weekly=seen * lam / 52 / 2 + b)
    rest = (1 - seen) * lam / 2
    say("diesel load test", unseen_quarter=rest / 4, needed_years=(.02 - a) / rest, needed_weeks=52 * (.02 - a) / rest,
        only_load_4_weeks=lam * 4 / 52 / 2)
    csv("ch52-r-hidden.csv", "x,seen,unseen", [(i, f"{100 * u:.2f}", f"{100 * v:.2f}") for i, (u, v) in enumerate(
        ((a, b), (seen * lam / 52 / 2, b), (a, rest / 4), (a, rest * 4 / 52)), 1)])


# [start: soiling]
def soiling(trigger: float, seed: int = 41) -> tuple[int, float]:
    """Washes in chapter 10's year of rain and dust when the truck comes at one
    trigger, and the share of the year's solar energy that dust takes."""
    _, _, _, rain, heavy, rate = s10.station_year(seed)
    day = hours()["pv_deg"].reshape(365, 24).sum(1)
    x, n, lost = 0.0, 0, 0.0
    for k in range(365):
        x += rate[k]
        if heavy[k]:
            x = 0.0
        elif rain[k]:
            x *= .5
        if x > trigger:
            x *= 1 - s10.METHODS["truck wet"]["removal"]
            n += 1
        lost += x * day[k]
    return n, lost / day.sum()
# [end: soiling]


def few_washes() -> None:
    clean = hours()["pv_deg"].sum() / (1 - .0143)       # model 15.1 has already lost 1.43 %
    for trig in (.04, .08, .10, .12):
        n, share = soiling(trig)
        say(f"soiling, trigger {100 * trig:.0f} %", washes=n, share=100 * share, over_model=clean * (share - .0143))
    many = {4: [], 5: []}
    for seed in range(300):
        runs = [soiling(t, seed) for t in np.arange(.05, .20, .01)]
        for n in many:
            best = [e for k, e in runs if k == n]
            if best:
                many[n].append(min(best))
    for n, e in many.items():
        q = clean * (np.quantile(e, [.1, .5, .9]) - .0143)
        say(f"soiling, {n} washes, 300 years", found=len(e), share=100 * float(np.mean(e)), low=float(q[0]), mid=float(q[1]), high=float(q[2]))


def washing() -> None:
    def best(c, p, e, r, eta=.95):
        return math.sqrt(2 * c / (p * e * r * (2 / eta - 1)))
    for p in (50, 70):
        t = best(16380, p, 350, .003)
        say(f"wash at {p}", days=t, loss=.3 * t / .95)
    other = (3279 - 2184) / 12
    left = 150 - other
    say("wash water", wash=2184 / 14, other=other, left=left, washes=12 * left / 156, months=156 / left)
    say("one wash", dust=8.0, gain_day=.95 * .08 * 350 * PRICE / 1000, pays=16.38 / (.95 * .08 * 350 * PRICE / 1000))


# ------------------------------------------------------------ hours out of service
def mtbf() -> None:
    say("mtbf claim", hours=500 * 1000, years=500 * 1000 / 8760, unit_hours=1000 / 8760)
    say("mtbf fans", catalogue=22 * 8760 / 500000, ours=22 * .1)
    say("mtbf survive", twenty=math.exp(-1), one=math.exp(-1 / 20), first_fail_22=20 / 22)
    say("mtbf zero", upper=-math.log(.05), inverter=-math.log(.05) / .5, inverter_ten=-math.log(.05) / .5 / 10,
        trafo=-math.log(.05) / .01, trafo_ten=-math.log(.05) / .01 / 10)
    say("three failures", low=float(chi2.ppf(.05, 6) / 2 / 3), high=float(chi2.ppf(.95, 8) / 2 / 3))
    say("mtbf young", year3=1 - math.exp(-(3 / 6) ** 3), year8=1 - math.exp(-(8 / 6) ** 3),
        flat3=1 - math.exp(-3 / ram.w_mean(3, 6)), flat8=1 - math.exp(-8 / ram.w_mean(3, 6)))


def three() -> None:
    """One inverter, one year: two failures of 12 + 48 + 12 h, one service of 16 h
    after 8 h of waiting for the people."""
    repair, wait, service, late = 24., 120., 16., 8.
    down = repair + wait + service + late
    up = 8760 - down
    say("three", up=up, down=down, inherent=up / (up + repair), achieved=up / (up + repair + service),
        operational=up / (up + down), mtbf=up / 2, mttr=repair / 2,
        half_repair=1 - (down - 12) / 8760, half_wait=1 - (down - 60) / 8760)


def blocks() -> None:
    q = .01 * 4380 / 8760
    say("two transformers", q=q, need_one=q * q, need_one_h=q * q * 8760, need_two=1 - (1 - q) ** 2,
        need_two_h=(1 - (1 - q) ** 2) * 8760)
    a = 1 - 36 / 8760
    say("ten inverters", one=a, all=ram.k_of_n(10, 10, a), nine=ram.k_of_n(9, 10, a), eight=ram.k_of_n(8, 10, a),
        days_one_out=365 * (1 - ram.k_of_n(10, 10, a)))
    say("share a target", hours=.01 * 8760, wind=40., rest=(.01 * 8760 - 40) / 9)
    rho = 2 * 100 / 8760                        # two failures a year, 100 h of repair
    say("pair and crew", two=8760 * (rho / (1 + rho)) ** 2, one=8760 * 2 * rho ** 2 / (1 + 2 * rho + 2 * rho ** 2),
        cold=8760 * rho ** 2 / (1 + rho + rho ** 2), start_fails=.02 * 2 * 100)
    t = 1 - 168 / 8760
    say("twelve turbines", all=ram.k_of_n(12, 12, t), eleven=ram.k_of_n(11, 12, t), ten=ram.k_of_n(10, 12, t))


def pumps() -> None:
    lam, t, beta = .1, .25, .1
    q = lam * t / 2
    ind, com = ((1 - beta) * lam * t) ** 2 / 3, beta * q
    ind2, com2 = ((1 - beta) * lam * t) ** 2 * 5 / 24, beta * lam * t / 4
    say("pumps", one=q, manager=1 / q, square=(lam * t) ** 2 / 3, independent=ind, common=com, pair=ind + com,
        ratio=(ind + com) / ((lam * t) ** 2 / 3), against_one=q / (ind + com), share=com / (ind + com))
    say("pumps staggered", independent=ind2, common=com2, pair=ind2 + com2, better=(ind + com) / (ind2 + com2))
    say("pumps better", half_rate=((1 - beta) * lam / 2 * t) ** 2 / 3 + com / 2, half_beta=(.95 * lam * t) ** 2 / 3 + com / 2)


EXPORT = {                          # hours a year without any export
    "line": .0424 * 12 + .00424 * 168, "bay": .01 * 48, "dc": .01 * 24,
    "both": (.01 * .5) ** 2 * 8760, "common": .05 * .01 * 4380}


def cuts() -> None:
    tree = ("or", ["line", "bay", "dc", "common", ("and", ["T1", "T2"])])
    say("cut sets", n=len(ram.cut_sets(tree)), sets=" | ".join("+".join(sorted(c)) for c in ram.cut_sets(tree)))
    tot = sum(EXPORT.values())
    say("export", **EXPORT, total=tot, common_share=EXPORT["common"] / tot, line_share=EXPORT["line"] / tot)
    rest = tot - EXPORT["common"]
    for beta in (.01, .02, .05, .10):
        c = beta * .01 * 4380
        say(f"common share {100 * beta:.0f} %", common=c, total=rest + c, largest="common" if c > EXPORT["line"] else "line")
    say("common turning point", beta=100 * EXPORT["line"] / (.01 * 4380), with_pool=.05 * .01 * 720)
    q = {"line": EXPORT["line"] / 8760, "bay": EXPORT["bay"] / 8760, "dc": EXPORT["dc"] / 8760,
         "common": EXPORT["common"] / 8760, "T1": .005, "T2": .005}
    say("export exact", hours=8760 * ram.top_exact(tree, q), one_away=8760 * (.005 + sum(v for k, v in q.items() if k[0] != "T")))
    csv("ch52-r-cuts.csv", "y,h", [(i + 1, f"{v:.3f}") for i, (k, v) in enumerate(sorted(EXPORT.items(), key=lambda x: x[1]))])


# ------------------------------------------------------------ the year of Plant P
@lru_cache(maxsize=1)
def service_energy() -> dict[int, float]:
    """MWh that 48 h of service takes from twelve turbines, by month."""
    w = hours()["w_lt"]
    m = np.asarray(s15.plant_year()["month"]) + 1
    return {k: float(w[m == k].mean() * SERVICE_H) for k in range(1, 13)}


# [start: budget]
def budget(spare: bool = True) -> dict:
    """Expected energy lost in a mean year, MWh; a lower limit. Spare: a unit
    transformer of each size (turbine, solar block) is in the store. PV and wind
    at the medium-voltage terminals, the common path at the point of connection."""
    h = hours()
    wind, sun = h["w_lt"].sum(), h["pv_deg"].sum()
    return {"turbine faults": wind * sum(f * d for _, f, d in SYSTEMS) / 8760,
            "turbine transformers": wind * .01 * (336 if spare else 5040) / 8760,
            "turbine service": service_energy()[6],
            "PV blocks": sun * (53.8 if spare else 100.8) / 8760,
            "combiners": sun * .02 * 48 / 8760,
            "main transformers": 2 * .01 * 11160.,
            "wind cables, line, busbar": 82. + 41. + 16.}
# [end: budget]


def energy() -> None:
    h = hours()
    b, bare = budget(), budget(False)
    allow_w, allow_s = float(h["w_lt"].sum() - h["w_av"].sum()), float(h["pv_deg"].sum() - h["pv_av"].sum())
    a = allow_w + allow_s
    say("allowance", wind=allow_w, sun=allow_s, total=a, wind_share=allow_w / h["w_lt"].sum())
    for name, x in (("spares", b), ("no spares", bare)):
        say(f"budget {name}", **{k.replace(" ", "_").replace(",", ""): float(v) for k, v in x.items()})
        t = sum(x.values())
        say(f"against the model, {name}", total=t, over=t - a, share=(t - a) / 295140, ku=(t - a) * PRICE / 1000)
    say("path of chapter 18", inverters=445, rest=363, total=808)
    say("outside the budget", bay_dc_common=(.48 + .24 + 2.19) * MW_P, service_t1_t2=2 * 311)
    double = {s: 12 * f * d * MW_T for s, f, d in SYSTEMS}
    say("one rate doubled", gearbox=double["gearbox"], control=double["control"], main_transformers=b["main transformers"],
        gearbox_half=double["gearbox"] / 2)
    rows = [("turbine", b["turbine faults"], bare["turbine faults"]), ("tt", b["turbine transformers"], bare["turbine transformers"]),
            ("pv", b["PV blocks"] + b["combiners"], bare["PV blocks"] + b["combiners"]), ("service", b["turbine service"], b["turbine service"]),
            ("path", b["main transformers"] + 139, b["main transformers"] + 139)]
    csv("ch52-r-budget.csv", "part,spare,bare", [(n, f"{u / 1000:.3f}", f"{v / 1000:.3f}") for n, u, v in rows])


MW_T, MW_B, MW_P = 196877 / 12 / 8760, 109453 / 10 / 8760, 33.77
BIG = {"generator", "blade", "gearbox"}


def years(n: int = 20000, seed: int = 52, crews: int = 1, crane: float = 1.0, spare: bool = True) -> np.ndarray:
    """MWh lost in n successive years. Small jobs wait for a crew in the order
    they become ready; big ones have their own contractor and crane."""
    rng = np.random.default_rng(seed)
    jobs = []

    def add(count, mean, mw, small, work):
        k = rng.poisson(count * n)
        t = rng.uniform(0, 8760. * n, k)
        h = mean * np.exp(rng.normal(-.245, .7, k))
        jobs.append(np.column_stack([t, h * (1 - work), h * work, np.full(k, mw), np.full(k, small)]))
    for s, f, d in SYSTEMS:
        add(12 * f, d * (crane if s in BIG else 1), MW_T, s not in BIG, .3)
    add(5, 72, MW_B, 1, 1 / 6)
    add(.1, 336 if spare else 5040, MW_B, 0, .3)
    add(.12, 336 if spare else 5040, MW_T, 0, .3)
    add(.5, 48, MW_B, 1, .3)
    add(10, 12, MW_B, 1, .3)
    add(4.2, 48, MW_B / 21, 1, .1)
    add(.02, 4380, 2.547, 0, .3)
    add(.133, 120, 82 / (.133 * 120), 0, .3)           # cables of the wind strings
    add(.0424, 12, MW_P, 0, .3)
    add(.00424, 168, MW_P, 0, .3)
    a = np.concatenate(jobs)
    a = a[np.argsort(a[:, 0] + a[:, 1])]
    free = [0.0] * crews
    end = np.empty(len(a))
    for i, (t, w, r, _, small) in enumerate(a):
        ready = t + w
        if small:
            j = min(range(crews), key=free.__getitem__)
            ready = max(ready, free[j])
            free[j] = ready + r
        end[i] = ready + r
    out = np.zeros(n + 40)
    yr, t, h, mw = (a[:, 0] // 8760).astype(int), a[:, 0] % 8760, end - a[:, 0], a[:, 3]
    while len(yr):
        now = np.minimum(h, 8760 - t)
        np.add.at(out, yr, now * mw)
        go = h > now
        yr, h, mw, t = yr[go] + 1, (h - now)[go], mw[go], np.zeros(int(go.sum()))
    return out[1:n]


def bad_years() -> None:
    base = years()

    def show(name, x):
        say(f"years {name}", mean=float(x.mean()), p50=float(np.median(x)), p90=float(np.quantile(x, .9)),
            p99=float(np.quantile(x, .99)), above=float((x > base.mean()).mean()))
    show("base", base)
    show("two crews", years(crews=2))
    show("crane", years(crane=.5))
    show("no spare transformers", years(spare=False))
    say("two years above 8 GWh", base=float(((base[1:] > 8000) & (base[:-1] > 8000)).mean()), one=float((base > 8000).mean()))
    five = base[:len(base) // 5 * 5].reshape(-1, 5).mean(1)
    say("years five", p90=float(np.quantile(five, .9)), p50=float(np.median(five)))
    say("years ratio", p90_p50=float(np.quantile(base, .9) / np.median(base)),
        ku=float((np.quantile(base, .9) - np.median(base)) * PRICE / 1000))
    top = np.quantile(base, .995)
    e = np.arange(0, top + 500, 500)
    share = np.histogram(base, e)[0] / len(base) * 100
    csv("ch52-r-years.csv", "e,p", [(f"{(a + 250) / 1000:.2f}", f"{p:.3f}") for a, p in zip(e, share)])


def spares() -> None:
    parts = {                       # price, benefit a year (k u)
        "power supply": (.6, 656 * PRICE / 1000), "power module pair": (1.8, 211 * PRICE / 1000),
        "gate driver": (.25, 99 * PRICE / 1000), "PV transformer": (136., .1 * (210 - 14) * 2.08),
        "turbine transformer": (136., .12 * (5040 - 336) * MW_T * PRICE / 1000),
        "whole stack": (27.4, 13 / 11.65)}
    for k, (price, gain) in parts.items():
        say(f"spare {k}", price=price, year_cost=price * ANNUITY, gain=gain, ratio=gain / (price * ANNUITY))
    say("spare small three", price=.6 + 1.8 + .25, gain=(656 + 211 + 99) * PRICE / 1000)
    say("crane contract", hours=12 * .05 * 720, mwh=12 * .05 * 720 * MW_T, ku=12 * .05 * 720 * MW_T * PRICE / 1000,
        per_turbine=.05 * 720)
    say("pool", saved_h=4380 - 720, mwh=2 * .01 * (4380 - 720) * 2.547, ku=2 * .01 * (4380 - 720) * 2.547 * PRICE / 1000)
    say("annuity", factor=ANNUITY)
    say("power supply", rate=.53, stop=42 * 24, mwh=655.95, each=655.95 / .53, check=.53 * 41.3 * 24 * MW_B)


def month() -> None:
    s = service_energy()
    lo, hi = min(s, key=s.get), max(s, key=s.get)
    say("service month", low=lo, low_mwh=s[lo], high=hi, high_mwh=s[hi], mean=float(np.mean(list(s.values()))),
        june=s[6], per_low=s[lo] / 12, per_high=s[hi] / 12, diff=s[hi] - s[lo], ku=(s[hi] - s[lo]) * PRICE / 1000)
    csv("ch52-r-month.csv", "m,e", [(k, f"{v:.0f}") for k, v in s.items()])
    p = hours()["poc"]
    over = np.clip(p - 57, 0, None)
    five = np.array([over[24 * d:24 * (d + 5)].sum() for d in range(360)])
    m = np.array([dt.date(2023, 1, 1) + dt.timedelta(days=d) for d in range(360)])
    june = five[[x.month == 6 for x in m]]
    say("transformer five days", zero=int((five < 1).sum()), of=360, mean=float(five.mean()), worst=float(five.max()),
        worst_day=date(int(five.argmax())), june_zero=int((june < 1).sum()), june_n=len(june))


# ------------------------------------------------------------ what a job leaves behind
def records() -> None:
    run = 12 * 8760 - 1873.
    say("two mtbf", hours=run, events=30, by_events=run / 30, orders=18 + 3, by_orders=run / 21, better=30 / 21 - 1,
        clean=run / 18)
    p = 1 - math.exp(-.5 * 26 / 365)
    say("repeat", one=p, year=1 - (1 - p) ** 5, third=p * p, year3=1 - (1 - p * p) ** 5)
    say("ratio", p=sum(math.comb(11, k) for k in range(3)) / 2 ** 11, before=9 / 6, after=2 / 6)
    cost = {"fuse": (14, .3), "fan": (11, .6), "module": (9, 6.9), "pitch": (7, 2.2), "bearing": (1, 175.), "other": (16, .5)}
    tot = sum(n * c for n, c in cost.values())
    say("two lists", orders=sum(n for n, _ in cost.values()), total=tot, bearing=175 / tot,
        fuse=14 * .3 / tot, other=16 / sum(n for n, _ in cost.values()))


def crew() -> None:
    small = sum(f * d for s, f, d in SYSTEMS if s not in BIG) * 12 * .3
    corrective = 2 * (small + 5 * 12 + 5 * .1 * 48 * .3 + 10 * 12 * .3 + 4.2 * 48 * .1)
    say("crew", prevent=4683, corrective=corrective, have=10 * 1804 * .65, load=(4683 + corrective) / (10 * 1804 * .65))
    say("crew alone", away=1 - 1804 / 2184, nights=1 - 1804 / 8760)
    say("line repair", plain=8., mean=.8 * 8 + .2 * 28, saved=.2 * 20 * .0424 * MW_P, ku=.2 * 20 * .0424 * MW_P * PRICE / 1000,
        event=12 * MW_P, no_part=28 * MW_P)
    say("cable", feeder_mw=4 * MW_T, saved_h=21, mwh=21 * 4 * MW_T, ku=21 * 4 * MW_T * PRICE / 1000, rate=.133,
        year=.133 * 21 * 4 * MW_T * PRICE / 1000)


def exercises() -> None:
    say("project strings", loss=100 * 6 / 420, own=100 * (1 - 6 / 420) / .975, box=14 / 20)
    say("project energy", string_days=6 * 30 + 12 * 10, mwh=(6 * 30 + 12 * 10) * 37. / 420,
        ku=(6 * 30 + 12 * 10) * 37. / 420 * PRICE / 1000)
    say("project accept", mid=100 * 6 / 420 / 2, days=math.ceil((1.645 * .6 / (100 * 6 / 420 / 2)) ** 2))
    say("project hidden", t=2 * .01 / .1, weeks=52 * 2 * .01 / .1, true=.6 * .1 * .2 / 2 + .4 * .1 * 2 / 2)
    r = math.exp(-(4 / 8) ** 2)
    cyc = float(np.mean([math.exp(-((x + .5) / 1000 * 4 / 8) ** 2) for x in range(1000)]) * 4)
    say("ex age", survive=r, cost=2 * r + 10 * (1 - r), cycle=cyc, rate=(2 * r + 10 * (1 - r)) / cyc, wait=10 / ram.w_mean(2, 8))
    say("ex window", chances=(20 - 8) // 3, miss=.5 ** 4)
    say("ex wash", days=math.sqrt(2 * 12000 / (70 * 300 * .002)))
    say("ex three", up=8760 - 100, i=(8660) / (8660 + 20), a=8660 / (8660 + 30), o=8660 / 8760)
    say("ex kofn", all=.98 ** 5, four=ram.k_of_n(4, 5, .98))
    say("ex pair", q=.02, square=(.04 ** 2) / 3, common=.08 * .02, pair=(.92 * .04) ** 2 / 3 + .08 * .02)
    say("ex zero", years=-math.log(.05) / .05)
    say("ex spare", m=2 * 10 / 52, zero=math.exp(-2 * 10 / 52), one=math.exp(-2 * 10 / 52) * (1 + 2 * 10 / 52), gain=2 * 70 * .5)
    say("ex repeat", p=1 - math.exp(-1 * 30 / 365), year=1 - math.exp(-1 * 30 / 365) ** 12)
    say("ex sample", miss=.95 ** 20)
    say("ex oil", weeks=(60 - 34) / (5.7 / 4.345))


def main() -> None:
    OUT.clear()
    for part in (weak_combiner, strategy, age, window, vibration, hidden, washing, few_washes, mtbf, three, blocks, pumps, cuts,
                 energy, bad_years, spares, month, records, crew, exercises):
        part()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
