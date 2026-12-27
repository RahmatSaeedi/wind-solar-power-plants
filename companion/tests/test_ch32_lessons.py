"""Chapter 32 (rewrite): the printed numbers, checked by a second route."""
import itertools
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch14 import lessons as l14
from companion.ch32 import exercises as ex
from companion.ch32 import lab_i
from companion.ch32 import lessons as le

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "32").glob("_32-*.qmd"))).replace("\u00a0", " ")


def poisson_cdf(n, mu):
    return sum(math.exp(-mu) * mu ** k / math.factorial(k)
               for k in range(n + 1))


def bisect(f, lo, hi):
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(lo) > 0) == (f(mid) > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@pytest.mark.parametrize("n, hours, low, high", [
    (3, 1_050_000, 0.16, 1.48), (11, 1_050_000, 1.18, 3.47),
    (1, 52_000, 0.20, 18.25)])
def test_rate_interval_by_summing_poisson(n, hours, low, high):
    top = bisect(lambda m: poisson_cdf(n, m) - 0.05, 0, 60)
    bot = bisect(lambda m: 1 - poisson_cdf(n - 1, m) - 0.05, 0, 60)
    assert top / hours * 2e5 == pytest.approx(high, abs=0.02)
    assert bot / hours * 2e5 == pytest.approx(low, abs=0.01)


def test_zero_events():
    assert math.exp(-3 * 52 / 1050) == pytest.approx(0.86, abs=0.005)
    assert -math.log(0.05) / 52_000 * 2e5 == pytest.approx(11.5, abs=0.05)


def test_stopping_by_time_steps():
    for kmh, want in ((30, 20.4), (60, 56.5)):
        v, x, dt = kmh / 3.6, kmh / 3.6 * 1.5, 1e-4
        while v > 0:
            x += v * dt
            v -= 0.45 * 9.81 * dt
        assert x == pytest.approx(want, abs=0.06)
        assert sum(le.stopping(kmh)) == pytest.approx(x, abs=0.02) or \
            le.stopping(kmh)[-1] == pytest.approx(x, abs=0.02)


def test_flux_distance_by_bisection():
    for area, want in ((60, 14.3), (140, 21.9), (90, 17.6)):
        q = 0.3 * 0.039 * 46_000 * area
        r = bisect(lambda x: q / (4 * math.pi * x * x) - 12.5, 1, 200)
        assert r == pytest.approx(want, abs=0.06)


def test_smoke_layer_by_closed_form():
    assert le.smoke_time(300) == pytest.approx(le.smoke_closed(300), rel=0.01)
    assert le.smoke_time(300) == pytest.approx(137, abs=1)


def test_hidden_failure_by_simulation():
    rng = np.random.default_rng(32)
    fail = rng.exponential(1 / 0.02, 4_000_000)
    ask = rng.uniform(0, 0.5, fail.size)
    assert np.mean(fail < ask) == pytest.approx(0.005, rel=0.05)


def test_rset_table_by_hand():
    now = 30 + 30 + 60 + 25 / 1.2 + 30 / 1.3
    assert now == pytest.approx(164, abs=0.5)
    assert now - 30 == pytest.approx(134, abs=0.5)
    assert now - 15 / 1.3 - 30 == pytest.approx(122, abs=0.5)
    assert le.rset() == pytest.approx(now)
    assert 137 < now          # the honest negative result stays


def test_rescue_budget():
    fixed = 2 + 1 + 12 + 15 + 10
    t07 = le.turbine_roads()["T07"]
    assert fixed + le.drive(t07) == pytest.approx(59, abs=0.5)
    assert fixed + le.HOME_TEAM == 95       # the ambulance's road: 10 + 35 + 10
    assert le.HOME_TEAM == 10 + 35 + 10
    assert fixed - 12 == 28
    assert le.drive(10) == pytest.approx(30)


def test_road_order_and_straight_lines():
    """No road is shorter than the straight line; the order follows the map."""
    d = le.turbine_roads()
    xy = l14.lay()["W2b"]
    for k, (x, y) in enumerate(xy, 1):
        assert d[f"T{k:02d}"] >= math.dist(le.MEDICAL, (x, y)) / 1000
    assert min(d, key=d.get) == "T07"
    assert d["T07"] < d["T02"] < d["T01"] < d["T12"]
    assert d["T12"] == pytest.approx(max(d.values()))
    assert all(le.drive(v) < 30 for v in d.values())


def test_tower_18_by_both_roads():
    x, y = le.towers()[17]
    straight = math.dist(le.MEDICAL, (x, y)) / 1000
    line, road = le.tower_by_line(18), le.tower_by_road(18)
    assert straight <= line < road
    assert line <= max(p[0] for p in le.towers()) / 1000 + 0.6
    assert le.drive(line) < 30 < le.drive(road) < 31


def test_fewer_people_do_not_close_the_gap():
    assert ex.rset(1) > 137 and ex.rset(8) == pytest.approx(147, abs=0.5)
    assert ex.rset(8, decide=30) == pytest.approx(117, abs=0.5)
    assert le.smoke_closed(100) - ex.rset(30) == pytest.approx(33, abs=1)


def test_job_hazard_sums():
    table = TEXT[TEXT.index("| ۱. برنامه، مجوز، هوا"):TEXT.index("#tbl-ch32-jha")]
    fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    pairs = re.findall(r"\| ([۰-۹]+) \| ([۰-۹]+) \|\n", table)
    assert len(pairs) == 9
    assert [sum(int(p[i].translate(fa)) for p in pairs) for i in (0, 1)] == [94, 40]


def test_twelve_scenarios_and_seven_areas():
    t = TEXT[TEXT.index("| سناریو | سطح"):TEXT.index("#tbl-ch32-levels")]
    assert sum(r.startswith("| ") for r in t.split("\n")) - 1 == 12
    heads = [r for r in TEXT.split("\n") if r.startswith("| پرسش |")]
    assert sum(r.count("|") - 2 for r in heads) == 7


def test_plume_mass_balance():
    """The flux through a plane 500 m downwind returns the source."""
    x, q, u, h = 500.0, 50.0, 4.0, 20.0
    sy = 0.08 * x / math.sqrt(1 + 0.0001 * x)
    sz = 0.06 * x / math.sqrt(1 + 0.0015 * x)
    ys = np.linspace(-6 * sy, 6 * sy, 801)
    zs = np.linspace(0, h + 8 * sz, 1601)
    g = np.exp(-ys ** 2 / 2 / sy ** 2)
    v = np.exp(-(zs - h) ** 2 / 2 / sz ** 2) + np.exp(-(zs + h) ** 2 / 2 / sz ** 2)
    c0 = q / (2 * math.pi * u * sy * sz)
    total = u * c0 * np.trapezoid(g, ys) * np.trapezoid(v, zs)
    assert total == pytest.approx(q, rel=1e-3)
    ground = c0 * 2 * math.exp(-h * h / 2 / sz ** 2) * 1000
    assert le.plume(x) == pytest.approx(ground, rel=1e-3)


def test_best_security_set_by_enumeration():
    ev = {"earth": 3.0, "store": 12.5, "pad": 2.55}
    m = {"mark": (4, .7, .7, .7), "store": (6, 1, .2, 1),
         "people": (3, .8, .8, .8), "fence": (20, .5, 1, 1)}
    best = {}
    for k in range(1, 5):
        for names in itertools.combinations(m, k):
            loss = sum(v * math.prod(m[n][i + 1] for n in names)
                       for i, v in enumerate(ev.values()))
            best[names] = sum(ev.values()) - loss - sum(m[n][0] for n in names)
    assert max(best, key=best.get) == ("store",)
    assert best[("store",)] == pytest.approx(4.0)
    assert best[("mark", "store")] == pytest.approx(2.42, abs=0.01)
    assert best[("store", "people")] == pytest.approx(2.61, abs=0.01)
    assert lab_i.eal() == pytest.approx(18.05)


def test_exercise_helpers():
    assert ex.fall(1.8, 1.75) == pytest.approx(6.35)
    assert ex.leq8([(1, 98), (2, 90), (4, 80), (1, 65)]) == \
        pytest.approx(90.4, abs=0.05)
    c, dt, t = 1.0, 1e-3, 0.0   # well-mixed room in small steps
    while c > 0.01:
        c -= c * 300 / 30 * dt / 60
        t += dt
    assert ex.purge_min(30, 300, 0.01) == pytest.approx(t, abs=0.05)


@pytest.mark.parametrize("piece", [
    "**۵۹**", "**۹۵**", "**۲۸**", "[10.05 km]{.ltr}", "[18.05]{.ltr}"
    if "[18.05]{.ltr}" in TEXT else "18.05", "۳۱ درصد", "[11.5]{.ltr}",
    "h = 1.8+1.75+0.3+1.5+1.0=6.35", "[0.61 mg/m³]{.ltr}"])
def test_numbers_are_printed(piece):
    assert piece in TEXT


def test_tables_agree_with_the_answers():
    rows = re.findall(r"^\| (?:حادثه|خسارت|بررسی)[^\n]*\| (\d+|[۰-۹]+) \|$",
                      TEXT, re.M)
    fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    assert sum(int(r.translate(fa)) for r in rows) == 1125
