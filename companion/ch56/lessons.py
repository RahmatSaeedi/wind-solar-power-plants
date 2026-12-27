"""Chapter 56, all numbers of the rewritten lessons in one run.

    python -m companion.ch56.lessons

Writes companion/ch56/expected/lessons.txt and diagrams/data/ch56-r-*.csv.
Limits and dates come from the texts named in register.py. Durations, the
sizes of grid islands, sites, lead times and money are TEACHING values.
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch21 import model
from companion.ch54.examples_e import fx_case
from companion.ch55.lessons import line_case, network
from companion.ch56 import register
from companion.ch56.common import EXPECTED, csv
from plantp import gridstudy as gs
from plantp import pe, ram

OUT: list[str] = []


def say(name: str, /, **kw) -> None:
    OUT.append(f"{name}: " + ", ".join(
        f"{k}={v:.5g}" if isinstance(v, (int, float, np.number)) else f"{k}={v}" for k, v in kw.items()))


def bisect(f, lo: float, hi: float) -> float:
    """Point where f turns from False to True."""
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(mid) else (mid, hi)
    return hi


# ------------------------------------------------ loss of the plant in an island
T = np.arange(0, 40, .01)


# [start: nadir]
def nadir(size_mw: float, loss_mw: float, h: float = 3.0) -> dict:
    """Lowest frequency after a loss, model of chapter 28. size_mw is the
    capacity RUNNING in the island, not the installed one."""
    return gs.freq_event(T, size_mw, h, loss_mw, gov=(.05, 6.0, .2))
# [end: nadir]


def islands() -> None:
    share = bisect(lambda x: nadir(1000, 1000 * x)["nadir"] <= 49.0, .001, .5)
    say("share for 49 Hz", share=share, per_percent=(50 - nadir(1000, 10)["nadir"]))
    rows = []
    for s in (300, 600, 1000, 1200, 1500, 2000, 4000):
        for loss in (100, 55, 50):
            o = nadir(s, loss)
            say(f"island {s} loses {loss}", share=loss / s, nadir=o["nadir"], rate=loss * 50 / (2 * 3 * s))
        say(f"island {s}", largest=share * s)
        rows.append((s, round(share * s, 1)))
    csv("ch56-r-island.csv", "s,largest", rows)
    for loss in (100, 55, 50, 25, 20):
        say(f"size needed for {loss}", mw=loss / share)
    say("joined to 20 GVA", nadir=gs.freq_event(T, 20000, 4.0, 100, gov=(.05, 6.0, .2))["nadir"])
    say("half inertia", nadir=nadir(2000, 100, 1.5)["nadir"], full=nadir(2000, 100)["nadir"])
    say("no load damping", nadir=gs.freq_event(T, 2000, 3.0, 100, d_load=0.0, gov=(.05, 6.0, .2))["nadir"])
    say("country", now=250 + 800, needed=100 / share, largest=share * 1050)
    curves = {600: nadir(600, 100)["f"], 1000: nadir(1000, 100)["f"],
              20000: gs.freq_event(T, 20000, 4.0, 100, gov=(.05, 6.0, .2))["f"]}
    csv("ch56-r-freq.csv", "t,a,b,c", [(round(float(T[i]), 2), *(round(float(c[i]), 3) for c in curves.values()))
                                       for i in range(0, 2500, 25)])


# --------------------------------------------------------- how far is the station
KM = 7.06


# [start: far]
def far(kv: float, km: float, p: float = 100.0) -> dict:
    """Conductor of chapter 24, one circuit, at another length."""
    c = line_case(kv, 1, p)
    return dict(amps=c["amps"], loading=c["loading"], drop=c["drop"] * km / KM,
                year=c["year"] * km / KM * (p / 100) ** 2)
# [end: far]


def distance() -> None:
    for kv in (110, 220):
        one = far(kv, 1)
        say(f"line {kv}", **one, reach5=5 / one["drop"])
        for km in (KM, 20, 26, 40, 60, 100):
            say(f"line {kv} {km} km", **far(kv, km), money=far(kv, km)["year"] * 70 / 1000)
    rows = [(k, round(far(110, k)["drop"], 2), round(far(220, k)["drop"], 2)) for k in range(0, 121, 5)]
    csv("ch56-r-distance.csv", "km,a,b", rows)
    say("reach 50 MW at 110", reach=5 / far(110, 1, 50)["drop"])


# --------------------------------------------------------------------- approvals
# S0, candidate site and probable voltage, runs beside the committee; the study of S5 waits for both.
TASKS = {"S0": (2.0, []), "S1": (2.0, []), "S2": (2.0, ["S1"]), "S3": (3.0, ["S2"]), "S4": (2.0, ["S2"]),
         "S5": (4.0, ["S0", "S1"]),
         "S6": (4.0, ["S2"]), "S7": (2.0, ["S6"]), "S8": (3.0, ["S3"]), "S9": (2.0, ["S3"])}
FULL = 9.0                       # months of a full assessment (teaching)
FINANCE, MOBILISE, BUILD = 4.0, 1.0, 18.0


def finish(k: str) -> float:
    return TASKS[k][0] + max((finish(p) for p in TASKS[k][1]), default=0.0)


def approvals() -> None:
    total, crit, slack = network(TASKS)
    say("network", total=total, crit=">".join(crit), **slack)
    for late in ({"S8": -2}, {"S6": -2}, {"S8": -1, "S6": -1}, {"S2": -1}, {"S1": -1}, {"S5": 3}, {"S5": 5}, {"S8": 2}, {"S4": 3}):
        t, c, s = network(TASKS, late)
        say(f"change {late}", total=t, s5=s["S5"])
    waits = dict(TASKS, S5=(4.0, ["S0", "S2"]))
    t, _, s = network(waits)
    say("study waits for the commission", total=t, s5=s["S5"], full=network(dict(waits, S5=(FULL, ["S0", "S2"])))[0])
    for k, (d, prev) in TASKS.items():
        first = finish(k) - d
        say(f"month {k}", start=first, end=first + d)


def permit() -> None:
    """The environmental authorisation: 36 months from its issue."""
    for name, study, finance, border in (("plan", 4, 4, 0), ("full", FULL, 4, 0), ("finance 12", 4, 12, 0),
                                         ("finance 12, border 3", 4, 12, 3)):
        t = dict(TASKS, S5=(study, ["S1"]))
        ready = network(t)[0]
        issue, start = 2 + study, ready + finance + MOBILISE
        end = start + BUILD + border
        say(f"permit {name}", ready=ready, issue=issue, last=issue + 36, start=start, end=end, spare=issue + 36 - end)


# ------------------------------------------------------------- heat with altitude
def derate() -> None:
    lapse = 6.5
    for name, t, z in (("low site", 48.0, 900), ("high site", 48 - lapse * .9, 1800), ("both worst", 48.0, 1800),
                       ("plant P", 45.0, 1200)):
        k = float(pe.derating(t, z))
        say(name, temp=t, k_t=float(pe.derating(t, 0)), k_z=float(pe.derating(20.0, z)), k=k, ten=55 * k,
            need=math.ceil(50 / (5.5 * k)), air=math.exp(-z / 8150))
    for name, z in (("low", 900), ("high", 1800)):          # standard atmosphere: thinner AND cooler
        say(f"air against 1200 m, {name}", ratio=((288.15 - .0065 * z) / (288.15 - .0065 * 1200)) ** 4.256)
    say("transformer", height_k=(1800 - 1000) / 200, low_k=48 - 40, high_k=48 - lapse * .9 - 40)
    for t, z in ((46.0, 1500), (43.0, 1700)):
        say(f"exercise {t} {z}", k=float(pe.derating(t, z)))


# ------------------------------------------------------------------------ spares
PARTS = {"control supply": (.53, .6, 656 / .53 / 42), "power module": (.84, .9, 2.98), "gate driver": (.79, .25, 99 / .79 / 42)}


# [start: stock]
def stock(rate: float, weeks: float, target: float = .98) -> int:
    """Failures the shelf must cover while the next order travels."""
    return ram.spares_needed(rate / 8760, weeks * 168, target)
# [end: stock]


def spares() -> None:
    for name, (rate, price, mwh_day) in PARTS.items():
        for w in (6, 12, 26, 40):
            s = stock(rate, w)
            say(f"{name} {w} weeks", mean=rate * w / 52, stock=s, cost=s * price, loss_one=mwh_day * 7 * w * 70 / 1000)
    m = .84 * 40 / 52
    say("module, 40 weeks", p0=math.exp(-m), p1=math.exp(-m) * (1 + m), p2=math.exp(-m) * (1 + m + m * m / 2))
    rows = [(w, *(stock(r, w) for r, _, _ in PARTS.values())) for w in (6, 12, 26, 40)]
    csv("ch56-r-spares.csv", "weeks,supply,module,driver", rows)


# ------------------------------------------------------------------------- money
def lasting(paid: int) -> float:
    """Months the cash lasts when the buyer stops after `paid` good months of year 3
    and the surplus of those months is kept. Running cost, tax and service go out."""
    b = model.run(battery=False)
    rev, opex, ds = (float(b[k][2]) / 12 for k in ("revenue", "opex", "ds"))
    tax = rev - opex - float(b["cfads"][2]) / 12
    out = opex + ds + tax
    return (float(b["dsra"]) + paid * (rev - out)) / out


def late_payment() -> None:
    b = model.run(battery=False)
    y = 2
    rev, opex, ds, dsra = (float(b["revenue"][y]), float(b["opex"][y]), float(b["ds"][y]), float(b["dsra"]))
    cfads = float(b["cfads"][y])
    tax = rev - opex - cfads
    say("year 3", revenue=rev, opex=opex, tax=tax, service=ds, cfads=cfads, reserve=dsra, dscr=b["min_dscr"], irr=100 * b["equity_irr"])
    out = (opex + tax + ds) / 12
    say("months", revenue=rev / 12, opex=opex / 12, tax=tax / 12, service=ds / 12, need=out, surplus=rev / 12 - out,
        without_tax=dsra / ((opex + ds) / 12), empty=dsra / out, six=6 * out, extra=6 * out - dsra)
    say("cash lasts", **{f"paid_{m}": lasting(m) for m in (0, 3, 6, 9)})
    say("cover crosses", default=(cfads - 1.05 * ds) / (rev / 12), one=(cfads - ds) / (rev / 12))
    for m in (0, 2, 3, 4, 6):
        r = model.run(battery=False, default_months=m, debt=b["debt"])
        say(f"late {m}", dscr=r["min_dscr"], irr=100 * r["equity_irr"])
    rows = [(m, *(round(dsra + p * (rev / 12 - out) - m * out) for p in (0, 6))) for m in range(0, 9)]
    csv("ch56-r-late.csv", "m,first,mid", rows)


# [start: index]
def cover(weaken: float, share: float, b: dict | None = None) -> float:
    """Lowest cover ratio when `share` of the price follows the exchange rate
    and the rest loses `weaken` of its value every year (tax as in chapter 54)."""
    b = b or model.run(battery=False)
    kept = share + (1 - share) * (1 - weaken) ** np.arange(len(b["year"]))
    cfads = b["cfads"] - b["revenue"] * (1 - kept) * (1 - .25)
    return float((cfads[:len(b["ds"])] / b["ds"])[:len(b["dscr"])].min())


def share_needed(weaken: float, floor: float = 1.05, b: dict | None = None) -> float:
    b = b or model.run(battery=False)
    if cover(weaken, 0.0, b) >= floor:
        return 0.0
    return bisect(lambda a: cover(weaken, a, b) >= floor, 0.0, 1.0)
# [end: index]


def indexing() -> None:
    b = model.run(battery=False)
    for w in (0, .01, .02, .03, .05, .08, .20, 1.0):
        say(f"weaker {w}", dscr=cover(w, 0, b), half=cover(w, .5, b), share=share_needed(w, b=b), share_110=share_needed(w, 1.10, b))
        assert w == 1 or abs(cover(w, 0, b) - fx_case(b, w)["min"]) < 1e-9
    for f in (1.05, 1.10):
        say(f"allowed at {f}", w=100 * bisect(lambda w: cover(w, 0, b) < f, 0, .1))
    for a in (0, .2, .4, .6, .7, .8):
        say(f"share {a} carries", w=100 * bisect(lambda w: cover(w, a, b) < 1.05, 0, 1.0))
    say("one price", kept10=.6 + .4 * .97 ** 10, half5=.5 + .5 * .95 ** 10, ex11=.7 + .3 * .96 ** 10)
    csv("ch56-r-index.csv", "w,share,lock", [(round(100 * w, 2), round(100 * share_needed(w, b=b), 1), round(100 * share_needed(w, 1.10, b), 1))
                                             for w in np.arange(0, .1201, .0025)])


# ------------------------------------------------------------- water and register
def water() -> None:
    """Chapter 29 decides the threshold; here only what the form asks."""
    wash = 109.2 / .7
    say("form", year4=3279, mean4=3279 / 12, peak4=558, works=93346, year8=2031, mean8=2031 / 12, peak8=249)
    say("tank", washes=1600 / 109.2, raw_per_wash=wash, washes_at_274=(274 * 12 - 1095) / wash)


def count() -> None:
    n = register.counts(register.FACTS)
    by = register.by_addressee(register.FACTS)
    say("register", rows=len(register.FACTS), **dict(zip(("ok", "dep", "ask", "void"), n.values())))
    say("letters", n=len(by), open=sum(map(len, by.values())), largest=[len(v) for v in by.values()])
    say("days", dec=sum(f["read"] == register.D for f in register.FACTS), nov=sum(f["read"] == register.N for f in register.FACTS))


# ------------------------------------------------------ worked examples, sheet
def project() -> None:
    share = bisect(lambda x: nadir(1000, 1000 * x)["nadir"] <= 49.0, .001, .5)
    say("example 20 MW", size=20 / share, share_400=20 / 400, nadir=nadir(400, 20)["nadir"], **far(110, 18, 20))
    k = float(pe.derating(43.0, 1700))
    say("sheet", nadir=nadir(450, 25)["nadir"], share=25 / 450, largest=share * 450, half=nadir(450, 12.5)["nadir"],
        **far(110, 32, 25), k=k, mva=5.5 * k, need=math.ceil(26.3 / (5.5 * k)))
    t = {"S1": (2.0, []), "S2": (2.0, ["S1"]), "S3": (3.0, ["S2"]), "S8": (2.0, ["S3"]), "S6": (3.0, ["S2"]),
         "S7": (2.0, ["S6"]), "S5": (4.0, ["S1"])}
    total, crit, slack = network(t)
    say("sheet network", total=total, crit=">".join(crit), **slack, start=total + 5, end=total + 5 + 12, last=6 + 36)
    say("reply 600 MW", largest=share * 600, full=nadir(600, 100)["nadir"], half=nadir(600, 30)["nadir"], **far(110, 30, 30))
    say("exercise island 500", nadir30=nadir(500, 30)["nadir"], largest=share * 500, night=share * 350)
    say("exercise line 110 30 km 80 MW", **far(110, 30, 80))
    say("exercise reserve", months=4.0 / (.3 + .7), kept=(4 + 6 * .5) / 1.0)
    r = 1.2 * 26 / 52
    say("exercise spare", mean=r, p1=math.exp(-r) * (1 + r), p2=math.exp(-r) * (1 + r + r * r / 2), n=stock(1.2, 26, .95))


def main() -> None:
    OUT.clear()
    for f in (islands, distance, approvals, permit, derate, spares, late_payment, indexing, water, count, project):
        OUT.append(f"-- {f.__name__}")
        f()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
