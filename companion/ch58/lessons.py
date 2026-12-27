"""Chapter 58 (rewrite of 2026-12): the numbers of the lessons, worked
examples, project sheet and exercises, and the data of the new figures.

    python -m companion.ch58.lessons

Writes expected/lessons.txt and diagrams/data/ch58-r-*.csv. The counts of
the register are counts of one day: a copy of the file as it stood on the
evening of 2026-12-24, and the list of the cells changed that day.
Dates of editions were read that day on the public catalogue pages of the
IEC store (iec_pages_2026_12_24.csv). Certificates, laboratories and
products are synthetic. No clause of any standard is quoted or used.
"""
from __future__ import annotations

import csv as _csv
import math
import re
from statistics import NormalDist

from companion.ch43 import sources as s43
from companion.ch58.common import EXPECTED, HERE, csv
from plantp import stdreg
from plantp import xfmrdesign as xd

DAY = "2026-12-24"
FIVE_YEARS_AGO = "2021-12-24"
REGISTER = HERE / "register_2026_12_24.csv"
CHANGES = HERE / "register_changes_2026_12_24.csv"
PAGES = HERE / "iec_pages_2026_12_24.csv"
LIMIT, U = 65.0, 1.6             # K, chapter 43 (U with k = 2)
OPEN = ("confirm", "check")      # words that mark an open question
ADDED = {"STD-198"}              # row added that day
OUT: list[str] = []


def say(name: str, **kw) -> None:
    parts = [f"{k}={v:.5g}" if isinstance(v, float) else f"{k}={v}" for k, v in kw.items()]
    OUT.append(f"{name}: " + ", ".join(parts))


# ------------------------------------------------------------ B register
def asks(row: dict, whole_word: bool) -> bool:
    text = " ".join(row[k] for k in ("edition", "adoption_or_legal_status", "note")).lower()
    return bool(re.search(r"\bconfirm\b", text)) if whole_word else "confirm" in text


def morning() -> list[dict]:
    """The register as it was before the check of that day."""
    rows = [r for r in stdreg.load(REGISTER) if r["id"] not in ADDED]
    by = {r["id"]: r for r in rows}
    for c in stdreg.load(CHANGES):
        by[c["id"]][c["field"]] = c["old"]
    return rows


def register() -> None:
    before = morning()
    say("morning", rows=len(before), letters=sum(asks(r, False) for r in before),
        whole_word=len(stdreg.open_items(before)), both_words=len(stdreg.open_items(before, OPEN)),
        changed_rows=len({c["id"] for c in stdreg.load(CHANGES)}))
    rows = stdreg.load(REGISTER)
    twins = stdreg.duplicates(rows)
    say("register", rows=len(rows), twins=len(twins), documents=len(rows) - len(twins),
        incomplete=len(stdreg.completeness(rows)["incomplete"]),
        open=len(stdreg.open_items(rows, OPEN)), one_word=len(stdreg.open_items(rows)),
        no_text=sum(any(w in r["note"].lower() for w in ("not reviewed", "no clause", "not quoted")) for r in rows))


def pages() -> list[dict]:
    with open(PAGES, encoding="utf-8", newline="") as fh:
        return list(_csv.DictReader(fh))


# ------------------------------------------------------------ E watch
def changed() -> tuple[int, int]:
    """(documents that existed five years ago, those with a new edition since)."""
    old = [p for p in pages()
           if not (p["edition"] == "1" and p["current_from"] > FIVE_YEARS_AGO)]
    return len(old), sum(p["current_from"] > FIVE_YEARS_AGO for p in old)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95 % range of a share k/n (Wilson, chapter 51)."""
    m, c = k / n + z * z / 2 / n, z * math.sqrt(k / n * (1 - k / n) / n + z * z / 4 / n / n)
    return (m - c) / (1 + z * z / n), (m + c) / (1 + z * z / n)


def at_least_one(p: float, n: int) -> float:
    """Chance that at least one of n documents changes, if independent."""
    return 1 - (1 - p) ** n


def over(p5: float, years: float) -> float:
    """Chance for another period, with a constant yearly rate."""
    return 1 - (1 - p5) ** (years / 5)


def watch() -> None:
    n, k = changed()
    p = k / n
    late = ("CDV", "RVC", "RVD", "FDIS", "DTS", "publi")
    st = [x["stage"] for x in pages()]
    lo, hi = wilson(k, n)
    amended = sum(x["last_amendment"] > FIVE_YEARS_AGO >= x["current_from"] for x in pages())
    soon = sum(x["next"] == "edition" and x["forecast"] <= "2028-12-24" for x in pages())
    gaps = sorted(_months(x) / 12 for x in pages() if x["previous_from"])
    say("watch", pages=len(st), existed=n, changed=k, p=p, five=at_least_one(p, 5), ten=at_least_one(p, 10),
        two=over(p, 2), ten_in_two=at_least_one(over(p, 2), 10), median_gap=gaps[len(gaps) // 2],
        shortest=gaps[0], longest=gaps[-1], intervals=len(gaps))
    say("range", low=lo, high=hi, amended=amended, with_amended=(k + amended) / n,
        ten_low=at_least_one(lo, 10), ten_high=at_least_one(hi, 10), forecast_two_years=soon,
        amendments_next=sum(x["next"] == "amendment" for x in pages()))
    say("stage", working=sum(bool(s) for s in st), late=sum(any(w in s for w in late) for s in st))
    csv("ch58-r-watch.csv", "n,five,two", [(i, round(100 * at_least_one(p, i), 2),
                                           round(100 * at_least_one(over(p, 2), i), 2)) for i in range(0, 21)])


def _months(x: dict) -> int:
    a, b = x["current_from"], x["previous_from"]
    return 12 * (int(a[:4]) - int(b[:4])) + int(a[5:7]) - int(b[5:7])


# ------------------------------------------------------------ C gap
SISTER = dict(oil=42.5, gradient=17.8, loss=300.0, density=3.2)
OURS = dict(loss=332.0, density=3.5)


def gap() -> None:
    s = SISTER
    oil = s["oil"] * (OURS["loss"] / s["loss"]) ** 0.8
    gradient = s["gradient"] * (OURS["density"] / s["density"]) ** 1.6
    span = [s["oil"] * (OURS["loss"] / s["loss"]) ** a + s["gradient"] * (OURS["density"] / s["density"]) ** b
            for a in (0.7, 1.0) for b in (1.3, 2.0)]
    say("gap_range", low=min(span), high=max(span))
    say("gap", sister=s["oil"] + s["gradient"], loss=OURS["loss"] / s["loss"], density=OURS["density"] / s["density"],
        oil=oil, gradient=gradient, ours=oil + gradient)


# ------------------------------------------------------------ D heat run of T1
def heat_run(n: int = 8, constant: float = 235.0) -> tuple[float, float]:
    """(resistance at switch-off, rise over air) from the first n readings of
    chapter 43. One exponential is a teaching choice, not the method of a
    standard. Constant: 235 copper, 225 aluminium."""
    t = s43.TESTS
    r0 = xd.cooling_curve(t["cool_t_min"][:n], t["cool_r_hv"][:n])["r0"]
    return r0, rise(r0, constant)


def rise(r_hot: float, constant: float = 235.0) -> float:
    t = s43.TESTS
    return r_hot / t["r_hv_ohm"] * (constant + t["r_temp_c"]) - constant - t["ambient_c"]


TRUE = round(heat_run()[1], 1)     # K, at switch-off


def method() -> None:
    say("method", r0=heat_run()[0], first=rise(s43.TESTS["cool_r_hv"][0]), eight=heat_run()[1],
        four=heat_run(4)[1], aluminium=heat_run(8, 225.0)[1])


# ------------------------------------------------------------ D decision
def above(x: float, limit: float, u_exp: float) -> float:
    """Chance that the true value is above the limit (normal, k = 2)."""
    return 1 - NormalDist(x, u_exp / 2).cdf(limit)


def decide(x: float, limit: float, u_exp: float, rule: str) -> str:
    edge = dict(simple=limit, buyer_safe=limit - u_exp, seller_safe=limit + u_exp)[rule]
    return "accept" if x <= edge else "reject"


def decision() -> None:
    for rule, edge in (("simple", LIMIT), ("buyer_safe", LIMIT - U), ("seller_safe", LIMIT + U)):
        say(rule, edge=edge, verdict=decide(TRUE, LIMIT, U, rule), at_edge=100 * above(edge, LIMIT, U))
    say("T1", above=100 * above(TRUE, LIMIT, U), over=TRUE - LIMIT, nearly_always=LIMIT - 2 * U)
    csv("ch58-r-rule.csv", "x,y", [(round(62 + .1 * i, 1), round(NormalDist(TRUE, U / 2).pdf(62 + .1 * i), 5))
                                  for i in range(0, 81)])


def bound(n: int, conf: float = 0.95) -> float:
    """Largest fault share that still passes n clean units with 1 - conf."""
    return 1 - (1 - conf) ** (1 / n)


def sample() -> None:
    for n in (1, 3, 10, 59, 299):
        say(f"clean_{n}", bound=100 * bound(n))
    say("one_of_ten", missed=100 * (10 - 3) / 10)


# ------------------------------------------------------------ project, examples, exercises
def project() -> None:
    r = 5.5 / 5.0
    p = changed()[1] / changed()[0]
    say("STN001", ratio2=r * r, rise=52.0 * r * r, edge=60 - 1.5, above=100 * above(58.9, 60, 1.5),
        one_of_six=100 * at_least_one(over(p, 3), 6), other_five=100 * at_least_one(over(p, 3), 5),
        too_high=52.0 * r * r - 58.9)


def exercises() -> None:
    n, k = changed()
    p = k / n
    say("cable", rise=48.0 * (420 / 400) ** 2, limit=55.0)
    say("motor", rise=70.0 * (105 / 100) ** 2, step=74.0 * 1.1 ** 2)
    say("x_rule", simple=decide(79.2, 80, 1.0, "simple"), safe=decide(79.2, 80, 1.0, "buyer_safe"),
        above=100 * above(79.2, 80, 1.0))
    say("x_watch", eight=100 * at_least_one(p, 8), eight_two=100 * at_least_one(over(p, 2), 8))
    say("x_sample", b20=100 * bound(20), n5=math.ceil(math.log(.05) / math.log(.95)))
    say("x_gap", rise=41.0 * (330 / 300) ** .8 + 15.0 * (3.0 / 2.8) ** 1.6)


def main() -> list[str]:
    OUT.clear()
    for fn in (register, watch, gap, method, decision, sample, project, exercises):
        fn()
    (EXPECTED / "lessons.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    return OUT


if __name__ == "__main__":
    print("\n".join(main()))
