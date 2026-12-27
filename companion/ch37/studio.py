"""Design studio of Part VII: one night, one wrong number, one lost link.

Night of 20 to 21 October of the practice year (18:00 to 06:00).  Export and
expected power come from lessons.year(); the wrong scale, the missing hour, the
lost link, the limits and the prices are teaching assumptions set below.
Run from the book folder:  python -m companion.ch37.studio
"""
from __future__ import annotations

import math
from itertools import combinations

import numpy as np

from companion.ch37 import lessons
from companion.ch37.common import DATA, EXPECTED

FIRST = 24 * 292 + 18                      # 20 October, 18:00
MONTH_END = 24 * 304                       # first hour of November
LOW, HIGH, TYPED = -10.0, 120.0, 110.0     # MW at 4 and 20 mA; upper end typed in
GAP = 8                                    # 02:00 to 03:00 was not stored
CAP = 60.0                                 # MW, last cap before the link was lost
ALARM = 1.0                                # MW between the two readings
MODEL_SHARE = 3.45 / 295.14                # what model 15.1 leaves out
ALLOWANCE = .019                           # stops already inside the model
PRICE = 70.0
LINE = .847 / 132 ** 2                     # MW of line loss for each MW squared

# measure: (thousand u in the first year, needs it answers)
MEASURES = {
    "A alarm: two readings differ": (6, "a"),
    "B limit on the larger, with alarm": (9, "ab"),
    "C nightly comparison, change sheet": (4, "ce"),
    "D daily balance with the counter": (5, "cd"),
    "E named accounts": (3, "f"),
    "F raw data and copy elsewhere": (6, "g"),
    "G stop log and neighbours": (4, "h"),
    "H second transducer, same card": (18, ""),
    "I readings by hand every hour": (12, "cd"),
}
NEEDS = "abcdefgh"
THIRD = 3                                  # thousand u: sum of the units as a third number
UNIT_ERROR = .01                           # of the sum of the units
OUT: list[str] = []


def put(name: str, *values) -> None:
    OUT.append(name + ": " + ", ".join(f"{v:.6g}" if isinstance(v, (float, np.floating)) else str(v) for v in values))


def current(p):
    """Loop current, mA, for a true power p, MW."""
    return 4 + 16 * (p - LOW) / (HIGH - LOW)


def screen(p, top: float = TYPED):
    """Number on the screen when `top` is typed in as the upper end."""
    return LOW + (current(p) - 4) / 16 * (top - LOW)


def true_power(x):
    """Power at the substation when the screen shows x."""
    return LOW + (x - LOW) * (HIGH - LOW) / (TYPED - LOW)


def at_poc(p):
    return p - LINE * p ** 2


def night() -> dict:
    y = lessons.year()
    s = slice(FIRST, FIRST + 12)
    meter = y["net"][s]
    station = meter + y["line"][s]
    others = np.median(np.delete(y["per"][:, s], [6, 11], axis=0), axis=0)
    return dict(y=y, s=s, hour=[(18 + i) % 24 for i in range(12)], meter=meter, station=station,
                shown=screen(station), expected=y["exp_net"][s], wind=y["exp_w"][s],
                t07=y["per"][6, s], t12=y["per"][11, s], others=others)


def cheapest():
    """All sets of measures that answer every need, cheapest first."""
    names, good = list(MEASURES), []
    for n in range(1, len(names) + 1):
        for c in combinations(names, n):
            if set(NEEDS) <= set("".join(MEASURES[k][1] for k in c)):
                good.append((sum(MEASURES[k][0] for k in c), n, "".join(k[0] for k in c)))
    return sorted(good)


def main() -> None:
    q = night()
    y = q["y"]
    m, st, sh, ex = (q[k] for k in ("meter", "station", "shown", "expected"))
    keep = np.arange(12) != GAP
    for i, h in enumerate(q["hour"]):
        put(f"hour {h:02d}", round(ex[i], 2), round(m[i], 2), round(sh[i], 2) if keep[i] else "no data")
    put("sums expected, meter, station, shown 11 h, shown 12 h", ex.sum(), m.sum(), st.sum(), sh[keep].sum(), sh.sum())
    put("apparent and real shortage", ex.sum() - sh[keep].sum(), ex.sum() - m.sum())
    put("parts of the apparent shortage: scale 11 h, hour, line", (st - sh)[keep].sum(), st[GAP], (st - m).sum())
    put("scale 12 h", (st - sh).sum())
    put("line through hours 18 and 05: slope, zero", *(lambda k: (k, st[0] - (st[0] - sh[0]) / k))(((st - sh)[11] - (st - sh)[0]) / (st[11] - st[0])))
    put("current, right number, wrong number at 05", current(st[11]), screen(current(st[11]) * 0 + st[11], HIGH), sh[11])
    put("hour 02: line between neighbours, counter", (m[GAP - 1] + m[GAP + 1]) / 2, m[GAP])
    put("completeness", 11 / 12)
    put("clock 95 s", 95 / 3600 * (m[-1] - m[0]))
    # --- the month, if nobody sees it
    rest = slice(FIRST - 1, MONTH_END)
    p = y["net"][rest] + y["line"][rest]
    err = (p - screen(p)).sum()
    oct_ = y["month"] == 9
    e, g = y["net"][oct_].sum(), y["exp_net"][oct_].sum()
    put("month: hours, error, meter, share, ratio right, ratio wrong", len(p), err, e, err / e, e / g, (e - err) / g)
    # --- the real loss by cause
    t12, t07 = q["others"].sum(), (q["others"] - q["t07"]).sum()
    allow = ALLOWANCE * q["wind"].sum()
    model = MODEL_SHARE * ex.sum()
    gap = ex.sum() - m.sum()
    left = gap - (t12 - allow) - t07 - model
    put("neighbours, T07, T12", t12, q["t07"].sum(), q["t12"].sum())
    put("T12, allowance, T12 beyond it, T07, model, rest, rest share", t12, allow, t12 - allow, t07, model, left, left / ex.sum())
    put("money: real loss, T12, wrong number", gap * PRICE / 1e3, t12 * PRICE / 1e3, 0)
    rng = np.random.default_rng(37)
    x = np.array([lessons.ar1(12, 30.0, .05, rng).mean() for _ in range(4000)])
    put("night scatter of the model, sd", float(x.std()))
    # --- the alarm
    put("uncertainty at 100 MW, lag, together", math.hypot(.40, .20), .36, math.hypot(.40, .20) + .36)
    put("alarm sees the wrong scale above, MW", (HIGH - LOW) / 10 * ALARM + LOW)
    pa = y["net"] + y["line"]
    put("share of the year below that", float((pa < 3).mean()))
    # --- the morning, if the link had stayed away
    a = slice(FIRST + 12, FIRST + 24)
    avail = y["poc"][a] + y["line"][a]
    wrong = true_power(CAP)
    put("cap 60: station, connection point, over", wrong, at_poc(wrong), at_poc(wrong) - CAP)
    over = [(h, av, min(av, wrong), min(av, CAP)) for h, av in zip(range(6, 18), avail)]
    for h, av, w, r in over:
        put(f"morning {h:02d}: available, on the screen's number, on the larger", av, w, r)
    put("hours over the cap, MWh over", sum(w > CAP for _, _, w, _ in over), sum(at_poc(w) - CAP for _, _, w, _ in over if at_poc(w) > CAP))
    put("larger reading 5 % too high: export, MWh lost in an hour, u", CAP / 1.05, CAP - CAP / 1.05, (CAP - CAP / 1.05) * PRICE)
    # --- both readings low: one phase of the shared voltage transformer
    both = CAP * 3 / 2
    put("one phase lost: power for 60 shown; with the wrong scale too", both, true_power(CAP) * 3 / 2)
    unit = y["w_term"] + y["pv_term"]
    k = (pa > 55) & (pa < 65)
    put("losses units to station at 55 to 65 MW: least, mean, most", *(float(f((unit - pa)[k])) for f in (np.min, np.mean, np.max)))
    put("largest over the year, least", float((unit - pa)[~y["outage"] & (y["cap"] == 100) & (y["net"] < 99.999)].max()), float((unit - pa)[~y["outage"]].min()))
    put("largest of three with one phase lost: at most", CAP * (1 + UNIT_ERROR))
    put("local limits", 27.3 + 22.7)
    # --- the choice
    sets = cheapest()
    for cost, n, name in sets[:3]:
        put("set", name, cost)
    put("next cheapest without B", *[x for x in sets if "B" not in x[2]][:1] or ["none"])
    put("answer with the third number", sets[0][0] + THIRD)
    put("rival CDEFG", sum(MEASURES[k][0] for k in MEASURES if k[0] in "CDEFG"))
    with open(DATA / "ch37-r-studio-morning.csv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("t,available,wrong,right\n")
        for h, av, w, r in over:
            fh.write(f"{h + .5},{av:.2f},{w:.2f},{r:.2f}\n")
    text = "\n".join(OUT) + "\n"
    (EXPECTED / "studio.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
