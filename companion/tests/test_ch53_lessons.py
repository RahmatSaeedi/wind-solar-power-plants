"""Chapter 53: the chapter's results by a second route."""
from __future__ import annotations

import csv
import itertools
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch53 import lessons as L

RNG = np.random.default_rng(53)
ROOT = Path(__file__).resolve().parents[1]


def old_boxes(age, n=200_000):
    """Lives of gearboxes that reached the given age."""
    u = RNG.random(n)
    return 20 * ((age / 20) ** 2.5 - np.log(u)) ** (1 / 2.5) - age


def test_remaining_life_by_drawing_lives():
    left = old_boxes(18)
    assert (left > 7).mean() == pytest.approx(L.survive(18, 7), abs=.005)
    assert (left < 1).mean() == pytest.approx(.105, abs=.004)
    assert np.median(left) == pytest.approx(L.remaining(18, .5), abs=.05) == pytest.approx(5.3, abs=.06)


def test_losses_against_the_first_year():
    out = (ROOT / "ch53" / "expected" / "lessons.txt").read_text(encoding="utf-8")
    row = next(x for x in out.splitlines() if x.startswith("short:"))
    v = {k: float(x) for k, x in re.findall(r"(\w+)=([-\d.]+)", row)}
    assert v["total"] == pytest.approx(sum(v[k] for k in ("rest", "age", "down", "cap", "dirt", "inverters", "sensor")), abs=1e-3)
    # 23.1 is measured against year 1 in this year's weather, 21.6 against model 15.1 itself
    assert 295.14 - L.SHOWN["measured"] == pytest.approx(21.6, abs=.05)
    assert v["total"] - 1.5 == pytest.approx(21.6, abs=.05)


def test_trend_half_width_by_many_plants():
    x = np.arange(18.)
    slopes = [np.polyfit(x, RNG.normal(0, .53, 18), 1)[0] for _ in range(4000)]
    assert 1.645 * np.std(slopes) == pytest.approx(L.half_width(18), rel=.06)


def test_a_step_hides_in_a_slope():
    x = np.arange(18.)
    y = -.4 * x + 1.4 * (x >= 9)
    assert -np.polyfit(x, y, 1)[0] == pytest.approx(.283, abs=.001)


def test_the_eighteen_points_fitted_again():
    rows = list(csv.DictReader(open(ROOT.parent / "diagrams" / "data" / "ch53-r-trend.csv", encoding="utf-8")))
    x, y = np.array([float(r["year"]) for r in rows]), np.array([float(r["ratio"]) for r in rows])
    a = np.column_stack([np.ones(18), -(x - 1), (x > 9).astype(float)])
    _, b, step = np.linalg.lstsq(a, y, rcond=None)[0]
    assert b == pytest.approx(.40, abs=.01) and step == pytest.approx(1.4, abs=.05)
    assert -np.polyfit(x, y, 1)[0] == pytest.approx(.29, abs=.01)


def test_control_sets_by_counting():
    need = RNG.poisson(.35 * 4 * 10, 200_000)
    assert (need <= 10).mean() == pytest.approx(.18, abs=.01)


def test_number_of_inverters_with_dated_failures():
    runs = [L.fleet_draw(n, 30_000) for n in range(5)]
    for n, x in enumerate(runs):
        assert x.mean() == pytest.approx(L.fleet_plan(n), rel=.025)
    mean, bad = [x.mean() for x in runs], [np.quantile(x, .9) for x in runs]
    assert sorted(range(5), key=mean.__getitem__)[:2] in ([1, 2], [2, 1]) and mean[3] > mean[2] + 150
    assert bad[2] < bad[1] - 500                       # one and two alike on average; two far better in a bad case
    assert L.fleet_plan(10) == pytest.approx(4200)


def test_value_of_the_last_card_sets():
    free = min(L.fleet_plan(n) for n in range(11))
    without = min(L.fleet_plan(n, sets=0) for n in range(11))
    assert (without - free) / 10 == pytest.approx(169, abs=1)


def test_annuity_by_adding_the_years():
    a = 420 * L.crf(.07, 10)
    assert sum(a / 1.07 ** t for t in range(1, 11)) == pytest.approx(420)


def test_fund_year_by_year():
    pot = 0.
    for _ in range(25):
        pot = pot * 1.03 + L.fund(4521.81, 25)
    assert pot == pytest.approx(4521.81) and L.fund(4521.81, 25) == pytest.approx(124, abs=.1)
    assert L.fund(4521.81, 7) == pytest.approx(590, abs=.3)


def test_fund_when_the_firm_fails():
    early = late = 0.
    share = {}
    for y in range(1, 26):
        early = early * 1.03 + 124.03
        late = late * 1.03 + (590.13 if y >= 19 else 0)
        share[y] = (early / 4521.81, late / 4521.81)
    assert share[21] == pytest.approx((.79, .40), abs=.006) and share[22] == pytest.approx((.84, .55), abs=.007)


def test_fund_target_with_the_months_after():
    extra = 27 / 12 * (450 + 150)
    assert (2500 + extra) * 1.025 ** 24 == pytest.approx(6964, abs=2)
    assert L.fund((2500 + extra) * 1.025 ** 24, 7) == pytest.approx(909, abs=1)


def test_masses_and_credit():
    routes = [sum(L.MASS[m] for m in v) for v in L.ROUTES.values()]
    assert sum(routes) == pytest.approx(sum(L.MASS.values())) == pytest.approx(16_011, abs=2)
    assert sum(round(x) for x in routes) == pytest.approx(16_011, abs=2)
    assert L.MASS["blades"] / sum(L.MASS.values()) == pytest.approx(.05, abs=.001)
    text = (ROOT / "ch33" / "expected" / "lessons.txt").read_text(encoding="utf-8")
    credit = float(re.search(r"end-of-life credit ([\d,]+) t", text)[1].replace(",", ""))
    assert credit == 3747 and L.footprint() - credit == pytest.approx(127, abs=2)


def test_tower_life_with_the_damage_of_chapter_30():
    text = (ROOT / "ch30" / "expected" / "lessons.txt").read_text(encoding="utf-8")
    two, one = map(float, re.search(r"B7 final s1 t 50:.* damage ([\d.]+) slope3 ([\d.]+)", text).groups())
    assert (two, one) == (.93, 1.26)
    for r in (.9, .94, 1.01, 1.04):
        assert L.life(r) == pytest.approx((25 / two / r ** 5, 25 / one / r ** 3))
    # with the load 5 per cent higher, T07 has used more than its whole life at 18
    used = [two * 18 / 25 * (1.04 * e) ** 5 for e in (.95, 1, 1.05)]
    assert used[1] == pytest.approx(.815, abs=.002) and used[0] < used[1] < 1 < used[2]
    others = [two * 18 / 25 * (r * 1.05) ** 5 for r in (.9, .94, 1.01)]
    assert max(others) < 1


def test_wider_base_for_the_new_turbine():
    r = L.base_radius(140.5)
    assert r == pytest.approx(13.6, abs=.05)
    grow = (48.2 - 35.3) / 44
    net = 48.2 + grow * (r * r - 144) + 1.2 - 15.5 * (r / 12) ** 2
    assert 140.5 / net == pytest.approx(r / 4, rel=.01) and 140.5 / (49.4 - 15.5) > 3


def test_repair_in_the_last_years():
    each, wait = 16.0947 * 45 - 210, 119.057
    value = [sum(each / 1.07 ** t for t in range(1, n + 1)) - wait / 1.07 for n in (1, 2, 3)]
    assert value == pytest.approx([369, 819, 1238], abs=1) and value[0] < L.REPAIR < value[1]


def test_studio_every_pair_of_days():
    """All pairs with a full working day between the lifts, sick bearing stopped from Monday 18:00."""
    good = {}
    for a, b in itertools.combinations(range(7), 2):
        if b - a < 2:
            continue
        p = L.replay(a, b, 66, None if a == 0 else 18)
        if p["first"] and p["second"] and p["open_ok"] and p["sick_hours"] == 0:
            good[a, b] = p["cost"]
    assert min(good, key=good.get) == (3, 5) and good[3, 5] == pytest.approx(195.2, abs=.1)
    assert all(a != 0 for a, _ in good)                # no Monday start survives the wind of the week


def test_studio_the_cheap_plan_fails_and_the_bearing_must_stop():
    one, turning, parked = L.replay(0, 3, 66), L.replay(3, 5, 66), L.replay(3, 5, 66, 18)
    assert one["first"] and one["second"] and one["open_max"] > 15 and not one["open_ok"]
    assert turning["sick_hours"] == 44 and parked["sick_hours"] == 0
    assert one["cost"] < parked["cost"]


def test_studio_lost_energy_hour_by_hour():
    d = L.july()
    lost = 0.
    for h in range(192):
        left = d["p"][h] - (d["one"][h] if 18 <= h < 144 else 0)
        if 66 <= h < 186:
            left = min(left, 57.)
        lost += d["p"][h] - left
    assert lost == pytest.approx(L.replay(3, 5, 66, 18)["lost"])


def test_studio_wind_above_the_open_limit():
    err = RNG.normal(0, 2 / 1.2816, 400_000)
    assert (err > 2).mean() == pytest.approx(.10, abs=.003)
    assert (14.5 + err > 15).mean() == pytest.approx(.37, abs=.01) and (8.5 + err < 10).mean() == pytest.approx(.83, abs=.01)


def test_studio_deadline():
    assert math.log(4.5 / 3.52) / .037 == pytest.approx(6.6, abs=.05)


def one_history(age, fix, factor):
    """Present cost of one gearbox that is mended whenever it fails before year 7."""
    t, cost = 0., 0.
    while True:
        own = 20 * ((age / 20) ** 2.5 - math.log(RNG.random())) ** .4
        t += own - age
        if t >= 7:
            return cost
        cost += (fix + L.stop_cost(L.LONG, 19 + int(t))) / 1.07 ** t
        age = factor * own


@pytest.mark.parametrize("age, fix, factor, extra, printed", [
    (18, 380, .4, 0, 299), (18, 620, 0, 0, 391), (0, 620, 0, 620 + L.stop_cost(L.SHORT, 19, .6), 674)])
def test_three_ways_with_random_gearboxes(age, fix, factor, extra, printed):
    mean = np.mean([one_history(age, fix, factor) for _ in range(40_000)])
    assert extra + mean == pytest.approx(printed, rel=.02)


def test_repowering_by_listing_every_path():
    days = dict(talk=3, survey=12, review=8, apply=3, study=9, agree=4, order=14, bases=6, erect=5, test=2)
    paths = [("talk", "survey", "review", "order", "erect", "test"), ("talk", "survey", "review", "bases", "erect", "test"),
             ("apply", "study", "agree", "order", "erect", "test")]
    length = [sum(days[k] for k in p) for p in paths]
    assert length == [44, 36, 37] and 84 - max(length) == 40 and max(length) - length[2] == 7
