"""Chapter 40 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import itertools
import math
import pathlib
import random
import statistics as st

import pytest
from scipy import stats

from companion.ch40 import lessons, sources as src

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/40-manufacturing-quality.qmd", *sorted((ROOT / "chapters/40").glob("_40-*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")
OUT = ROOT / "companion/ch40/expected/lessons.txt"
LINES = {}
for ln in OUT.read_text(encoding="utf-8").splitlines():
    if ": " in ln and not ln.startswith("#"):
        k, v = ln.split(": ", 1)
        LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


# ---------------------------------------------------------------- the line
def test_rolled_yield_by_drawing_skids():
    """Send skids down the line and count those never touched twice."""
    rng = random.Random(40)
    y = [val(f"rty OP{k}0", "y") for k in range(1, 10)]
    n = 60_000
    clean = sum(all(rng.random() < p for p in y) for _ in range(n)) / n
    assert clean == pytest.approx(val("rty", "rty"), abs=4 * math.sqrt(.2 / n))


def test_line_rate_and_little():
    t = [val("stations bought", f"S{k}") for k in range(2, 7)]
    assert max(t) == val("stations bought", "cycle") == val("flow", "step")
    assert val("little", "simple") == pytest.approx(val("flow", "first") + 9 * max(t), abs=.01)
    assert val("little", "wip") == pytest.approx(val("flow", "first") / max(t), rel=1e-4)
    assert val("flow", "last") <= val("little", "simple") + .01


def test_joint_heat_from_the_inverter_current():
    amp = 5.5e6 / (math.sqrt(3) * 600) / 4
    assert amp == pytest.approx(1323, abs=.5)
    for r in (12.4, 20, 62):
        assert val(f"joint rise {r:g}", "kelvin") == pytest.approx(amp ** 2 * r * 1e-6 / 1.5, rel=2e-3)
    printed("[62 µΩ]", "109\\ \\text{W}", "۷۲ کلوین")


def test_release_state_is_that_of_chapter_38():
    t = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters/38").glob("_38-s8*.qmd"))
    assert "سه شرط از هشت شرط برآورده است" in t
    printed("هشت شرط داشت و در هفته ۴۰ فقط سه شرط برآورده بود")


# ---------------------------------------------------------------- the process
def test_control_limits_from_random_groups():
    """d2 for groups of five: mean range of five standard normal numbers."""
    rng = random.Random(5)
    n = 60_000
    d2 = st.fmean(max(g) - min(g) for g in ([rng.gauss(0, 1) for _ in range(5)] for _ in range(n)))
    assert d2 == pytest.approx(val("chart", "d2"), abs=.015)
    half = 3 * val("chart", "rbar") / d2 / math.sqrt(5)
    assert val("chart", "centre") + half == pytest.approx(val("chart", "ucl"), abs=.02)


def test_shares_outside_with_another_library():
    z = (20 - val("capability suspect", "mean")) / val("capability suspect", "sd")
    assert stats.norm.sf(z) * 1e6 == pytest.approx(val("capability suspect", "ppm"), rel=1e-3)
    assert stats.norm.sf((20 - 19.5) / .235) * 100 == pytest.approx(val("reading 19.5 u 0.235", "p_over"), rel=1e-2)
    assert 2 * stats.norm.sf(3) == pytest.approx(val("false alarm", "p"), rel=1e-4)
    assert 1 / (2 * stats.norm.sf(3)) == pytest.approx(val("false alarm", "arl"), rel=1e-4)


def test_plan_with_scipy():
    assert stats.binom.cdf(3, 132, .05) == pytest.approx(val("plan", "bad"), rel=1e-4)
    assert stats.binom.cdf(3, 132, .01) == pytest.approx(val("plan", "good"), rel=1e-4)
    assert stats.binom.cdf(3, 131, .05) > .10     # no smaller sample with c = 3 keeps the buyer's risk
    assert stats.hypergeom.cdf(3, 600, 30, 125) == pytest.approx(val("plan lot 600", "bad"), rel=1e-4)


def test_missing_a_bad_joint_by_listing_every_sample():
    every = list(itertools.combinations(range(24), 5))
    for bad in (1, 2, 3):
        miss = sum(min(s) >= bad for s in every) / len(every)
        assert miss == pytest.approx(val(f"five of 24 with {bad} bad", "miss"), rel=1e-4)
    printed("۷۹ درصد")


def test_all_or_none_from_the_three_costs():
    """The threshold must separate the cheaper of 'all' and 'none'."""
    for p in ("0.0002", "0.001", "0.02"):
        row = f"joint policy p={p}"
        assert (val(row, "all") < val(row, "none")) == (float(p) > val("all or none joints", "ratio"))
        assert val(row, "sample") > min(val(row, "all"), val(row, "none"))


# ---------------------------------------------------------------- the hot joint
def test_forward_search_and_chance_of_missing():
    assert {k for k, g in src.GENEALOGY.items() if g["lugs"] == "L-2208"} == set(LINES["forward lugs"]["skids"].split())
    assert {k for k, g in src.GENEALOGY.items() if g["tool"] == "TW-14" and g["op40"][0] > 11} \
        == set(LINES["forward wrench"]["skids"].split())
    union = set()
    for q in ("cleaned", "wrench", "lugs", "links", "fitter"):
        union |= set(LINES[f"forward {q}"]["skids"].split())
    assert union == {"S-04", "S-05", "S-06", "S-07", "S-08"} == set(LINES["contain"]["union"].split())
    rng = random.Random(3)
    n = 60_000
    none = sum(all(min(rng.sample(range(24), 5)) >= b for b in (3, 1, 1)) for _ in range(n)) / n
    assert none == pytest.approx(val("found on site", "none_in_three"), abs=.008)


def test_trial_effects_by_least_squares():
    rows = [(2 * t - 1, 2 * b - 1, float(v)) for t, b in itertools.product((0, 1), (0, 1))
            for v in LINES[f"trial torque_low={t} not_brushed={b}"]["values"].split()]
    n = len(rows)
    assert n == 20
    fit = {"torque": 2 * sum(t * y for t, b, y in rows) / n, "brush": 2 * sum(b * y for t, b, y in rows) / n,
           "both": 2 * sum(t * b * y for t, b, y in rows) / n}
    mean = sum(y for *_, y in rows) / n
    res = sum((y - mean - fit["torque"] / 2 * t - fit["brush"] / 2 * b - fit["both"] / 2 * t * b) ** 2
              for t, b, y in rows)
    s = math.sqrt(res / (n - 4))
    for k, v in fit.items():
        assert v == pytest.approx(val("trial effects", k), abs=1e-6)
    assert s == pytest.approx(val("trial effects", "s"), rel=1e-4)
    printed("[2.54 µΩ]", "[0.96 µΩ]", "[0.22 µΩ]", "0.34\\ \\mu\\Omega")


def test_good_joints_needed():
    assert next(k for k in range(1, 1000) if .98 ** k <= .05) == 149 == val("no weak joint p=0.02 c=0.95", "n")
    assert next(k for k in range(1, 1000) if .95 ** k <= .05) == 59
    printed("۱۴۹ اتصال", "۲۳ درصد")


# ---------------------------------------------------------------- later failures
def test_growth_by_maximum_likelihood():
    times, T = [35, 90, 160, 300, 420, 650, 900, 1300, 1800], 2000

    def loglik(b):
        lam = len(times) / T ** b
        return sum(math.log(lam * b) + (b - 1) * math.log(t) for t in times) - len(times)
    best = max((k / 10000 for k in range(1000, 20000)), key=loglik)
    assert best == pytest.approx(val("growth", "beta"), abs=2e-4)
    lam = 9 / T ** best
    slope = lam * ((T + 1) ** best - (T - 1) ** best) / 2
    assert 1 / slope == pytest.approx(val("growth", "now"), rel=1e-3)
    printed("385\\ \\text{h}")


def test_demonstration_and_bound():
    assert stats.chi2.ppf(.90, 2) / 2 * 1000 == pytest.approx(val("zero failures C=0.9", "hours"), rel=1e-4)
    assert 2 * 43800 / stats.chi2.ppf(.95, 10) == pytest.approx(val("returns bound", "low95"), rel=1e-4)
    printed("[2303]", "[4785]")


def test_burn_in_minimum_by_search():
    for loss in (6, 40):
        def cost(t):
            return 60 * .001 * t + 1.2 * math.exp(-(t / 300) ** .7) * loss
        best = min(range(1000), key=cost)
        assert best == pytest.approx(val(f"burn-in cost {loss}", "best_h"), abs=4)
        assert cost(best) == pytest.approx(val(f"burn-in cost {loss}", "best"), abs=.01)


def test_strength_by_drawing():
    rng = random.Random(8)
    n = 400_000
    bad = sum(rng.gauss(300, 50) < rng.gauss(148, 15) for _ in range(n)) / n
    assert bad == pytest.approx(val("strength 300/50", "p"), rel=.15)


def test_capacitor_by_small_steps():
    v, t, dt = 1500.0, 0.0, .05
    while v > 50:
        v -= v / (50e3 * .012) * dt
        t += dt
    assert t == pytest.approx(val("dc link", "t50"), rel=1e-3)
    printed("2040\\ \\text{s}", "[910 V]")


# ---------------------------------------------------------------- the sheet
def test_project_sheet_from_the_printed_readings():
    good = [[24.1, 25.3, 24.6], [25.0, 24.2, 25.7], [24.8, 25.9, 24.4], [25.5, 24.7, 24.9]]
    new = [28.2, 27.6, 28.9]
    for g in good + [new]:
        printed("[" + "، ".join(map(str, g)) + "]")
    ucl = st.fmean(map(st.fmean, good)) + 3 * st.fmean(max(g) - min(g) for g in good) / 1.693 / math.sqrt(3)
    assert ucl == pytest.approx(val("project chart", "ucl"), abs=.01)
    assert st.fmean(new) > ucl and max(new) < 35
    printed("[26.20 µΩ]", "[23.65]", "[24.93]", "[28.23]")


def test_worked_chart_from_the_printed_table():
    g = [[52, 49, 55, 51], [50, 53, 54, 48], [51, 56, 50, 52], [49, 52, 53, 54], [55, 50, 51, 53]]
    for row in g:
        printed("[" + "، ".join(map(str, row)) + "]")
    allv = sum(g, [])
    assert st.fmean(allv) == pytest.approx(51.9)
    assert st.fmean(max(r) - min(r) for r in g) == pytest.approx(5.6)
    assert (70 - 51.9) / 3 / st.stdev(allv) == pytest.approx(val("worked chart", "cpk"), abs=1e-4)


def test_exercise_answers():
    assert .9 ** .2 == pytest.approx(.979, abs=5e-4)
    assert .95 ** 80 + 80 * .05 * .95 ** 79 == pytest.approx(.086, abs=5e-4)
    assert .99 ** 80 + 80 * .01 * .99 ** 79 == pytest.approx(.81, abs=.005)   # rejects about one in five
    assert 1764 ** 2 * 18e-6 == pytest.approx(56, abs=.1)
    assert 3 * (1 - math.exp(-(100 / 400) ** .6)) == pytest.approx(1.06, abs=.005)
    assert 180 / 2 / math.sin(math.radians(50)) == pytest.approx(117, abs=.6)


# ---------------------------------------------------------------- second round: where the errors were
def finish(extra, learning, rng=None, n=10):
    """Own schedule of the bought-frame line: event by event, one queue a station."""
    route = [("S2", 4, .01, 8), ("S2", 10, .01, 4), ("S3", 15.35 + extra, .05, 5), ("S4", 6, .02, 6),
             ("S5", 12, .06, 4), ("S4", 4, .01, 2), ("S6", 8, .08, 6), ("S6", 5, 0, 0)]
    ready = {k: 0.0 for k in range(n)}
    step = dict.fromkeys(range(n), 0)
    idle = {}
    done = {}
    while len(done) < n:
        start, k = min((max(ready[k], idle.get(route[step[k]][0], 0.0)), k) for k in range(n) if k not in done)
        station, hours, share, redo = route[step[k]]
        hours += share * redo if rng is None else redo * (rng.random() < share)
        if learning:
            hours *= max(1.0, 125 / 79 * .85 ** math.log2(k + 1))
        idle[station] = ready[k] = start + hours
        step[k] += 1
        if step[k] == len(route):
            done[k] = ready[k]
    return done


def test_line_with_every_joint_measured():
    for name, extra in (("no measuring", 0), ("two people", 8 / 60), ("one person", 1.6)):
        row = f"line {name}"
        assert finish(extra, False)[9] == pytest.approx(val(row, "no_learning"), abs=.02)
        slow = finish(extra, True)
        assert slow[0] == pytest.approx(val(row, "first"), abs=.05)
        assert slow[9] == pytest.approx(val(row, "last"), abs=.05)
        rng = random.Random(77)
        ends = sorted(finish(extra, True, rng)[9] for _ in range(4000))
        assert ends[2000] == pytest.approx(val(row, "p50"), abs=1.0)
        assert ends[3600] == pytest.approx(val(row, "p90"), abs=1.2)
    assert val("line two people", "s3") < 16 < val("line one person", "s3")
    printed("[241 h]", "[250 h]", "[257 h]", "[263 h]")


def test_weeks_agree_with_chapter_39():
    t39 = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters/39").glob("_39-*.qmd"))
    assert "۳۴ هفته پس از سفارش باید در کارگاه یکپارچه‌ساز باشند" in t39
    assert "سی هفته، از سفارش" in t39
    for row, lead in (("weeks promise", 30), ("weeks latest planned", 34)):
        start = 44 + lead + 1
        assert start == val(row, "start")
        two = finish(8 / 60, True)
        assert start + two[9] / 40 == pytest.approx(val(row, "tenth"), abs=.01)
    printed("| هفته ۷۴، طبق وعده | ۷۵ | ۷۸ | ۸۱ |", "| هفته ۷۸، دیرترین برنامه | ۷۹ | ۸۲ | ۸۵ |")
    assert math.ceil(val("weeks with late transformers", "tenth90")) == 88
    assert "دو هفته زودتر آغاز می‌شود" not in TEXT


def test_failure_order_severity_group_first():
    def group(s):
        return 0 if s >= 9 else 1 if s >= 7 else 2
    want = sorted(src.FMEA, key=lambda r: (group(r["s"]), -r["s"] * r["o"] * r["d"]))
    line = next(ln for ln in OUT.read_text(encoding="utf-8").splitlines() if ln.startswith("fmea by severity"))
    names = [x.rsplit("=", 1)[0] for x in line.split("order=")[1].split(" > ")]
    assert names == [r["mode"] for r in want]


def test_variables_plan_by_drawing():
    import numpy as np
    rng = np.random.default_rng(12)
    n, k = 55, 1.95
    for share, key in ((.01, "good"), (.05, "bad")):
        x = rng.standard_normal((40000, n)) + stats.norm.isf(share)      # lower limit at zero, sigma 1
        ok = float(np.mean(x.mean(1) >= k * x.std(1, ddof=1)))
        assert ok == pytest.approx(val("variables plan 55", key), abs=.006)
    assert val("variables plan 55", "good") >= .95 and val("variables plan 55", "bad") <= .10


def test_capability_intervals_by_drawing():
    """At the low end of the interval a sample as good as ours is seen in 5 % of the cases."""
    import numpy as np
    rng = np.random.default_rng(21)
    for row in ("capability good", "capability suspect", "crimp"):
        n, seen = int(val(row, "n")), val(row, "cpk")
        for end, above in (("low", .05), ("high", .95)):
            x = rng.standard_normal((60000, n))
            cpk = (3 * val(row, end) - x.mean(1)) / (3 * x.std(1, ddof=1))
            assert float(np.mean(cpk > seen)) == pytest.approx(above, abs=.006)


def test_one_failure_factor():
    f = val("one failure", "factor")
    assert math.exp(-f) * (1 + f) == pytest.approx(.10, abs=1e-5)
    printed("حدود [3.9]{.ltr} برابر هدف")


def test_inspectors_share_by_hand():
    for name, data in (("hand", src.GRR), ("fixture", src.GRR_FIXTURE)):
        means = [st.fmean(v for joint in data for v in joint[p]) for p in range(3)]
        repeat = st.fmean((a - b) ** 2 / 2 for joint in data for a, b in joint)
        assert math.sqrt(st.variance(means) - repeat / 20) == pytest.approx(val(f"inspectors {name}", "sd"), rel=1e-4)


def test_outputs_current(monkeypatch, tmp_path):
    """Run the script into a scratch folder; the stored file must equal it."""
    monkeypatch.setattr(lessons, "EXPECTED", tmp_path)
    monkeypatch.setattr(lessons, "csv", lambda *a, **k: None)
    lessons.main()
    assert (tmp_path / "lessons.txt").read_text(encoding="utf-8") == OUT.read_text(encoding="utf-8")
