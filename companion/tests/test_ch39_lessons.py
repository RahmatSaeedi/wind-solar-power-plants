"""Chapter 39, rewritten lessons: results by a second route and printed numbers."""
import itertools
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch39 import exercises as ex
from companion.ch39 import lessons as ls

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in
                 [*sorted((ROOT / "chapters").glob("39-*.qmd")), *sorted((ROOT / "chapters" / "39").glob("*.qmd"))])


def test_loss_factors_from_yearly_money():
    # a kilowatt that is always lost: 25 yearly amounts discounted one by one
    a = sum(8.76 * 0.070 / 1.075 ** t for t in range(1, 26))
    assert a == pytest.approx(ls.A, abs=0.01)
    # PV part of the plant's yearly income, spread over 52 weeks
    assert ls.WEEK_KU == pytest.approx(108.36 * 70 / 52)


def test_evaluated_prices_and_tie():
    total = {o: ls.evaluated(d)["total"] for o, d in ls.OFFERS.items()}
    by_hand_a = 1160 + 6 + 10 * (4.1 * 6.84 + 41 * 1.00) + 1160 * 0.7 * 0.08
    by_hand_c = 1040 + 60 + 12 + 10 * (4.5 * 6.84 + 45 * (5.5 / 5.6) ** 2 * 1.00) + 1100 * 0.9 * 0.08
    assert total["U-A"] == pytest.approx(by_hand_a)
    assert total["U-C"] == pytest.approx(by_hand_c)
    assert round(total["U-A"]) == 1921 and round(total["U-C"]) == 1933 and round(total["U-B"]) == 2513
    assert abs(total["U-A"] - total["U-C"]) / total["U-A"] < 0.02          # inside the announced band


def test_flip_points_by_scanning():
    prices = np.arange(20, 120, 0.01)
    signs = np.array([ls.gap(p) for p in prices])
    assert prices[np.argmax(signs > 0)] == pytest.approx(54.15, abs=0.05)
    assert ls.gap(54.0) < 0 < ls.gap(55.0)
    assert ls.gap(fx=0.014) < 0 < ls.gap(fx=0.015)
    assert ls.gap(b=0.51) < 0 < ls.gap(b=0.52)


def test_lead_time_by_integration():
    t = np.linspace(1e-3, 200, 2_000_001)
    for quoted, p, late in ((30, 0.798, 0.62), (33, 0.579, 1.72), (38, 0.229, 5.06)):
        pdf = np.exp(-0.5 * (np.log(t / quoted) / 0.15) ** 2) / (t * 0.15 * math.sqrt(2 * math.pi))
        dt = t[1] - t[0]
        assert pdf[t <= 34].sum() * dt == pytest.approx(p, abs=1e-3)
        assert (pdf * np.maximum(t - 34, 0)).sum() * dt == pytest.approx(late, abs=0.01)


def test_two_suppliers_by_enumeration():
    mill, own = 0.06, 0.04 / 0.94
    both = 0.0
    for m, x, y in itertools.product((0, 1), repeat=3):
        pr = (mill if m else 1 - mill) * (own if x else 1 - own) * (own if y else 1 - own)
        both += pr * ((m or x) and (m or y))
    assert both == pytest.approx(0.0617, abs=1e-4)


def test_witness_by_enumeration():
    hits = sum(1 for s in itertools.combinations(range(10), 3) if set(s) & {0, 1})
    assert hits / 120 == pytest.approx(0.5333, abs=1e-4)
    hits = sum(1 for s in itertools.combinations(range(12), 4) if set(s) & {0, 1, 2})
    assert hits / 495 == pytest.approx(0.745, abs=1e-3)


def test_damages_week_by_week():
    paid = 0.0
    for _ in range(30):
        paid = min(116.0, paid + 5.8)
    assert paid == 116.0
    assert 5.8 / ls.WEEK_KU == pytest.approx(0.04, abs=0.001)
    assert sum(0.0005 * 132_982 for _ in range(56)) == pytest.approx(3723, abs=1)


def test_block_hours():
    # availability as a product of four parts is the sum of the small losses
    p = (1 - 36 / 8760) * (1 - 50.4 / 8760) * (1 - 2.4 / 8760) * (1 - 12 / 8760)
    assert p == pytest.approx(1 - 100.8 / 8760, abs=1e-4)
    assert 100.8 > 87.6 > 53.8


def test_spare_year_by_year():
    d = ls.BLOCK_DAY
    pv = sum(1 / 1.075 ** t for t in range(1, 26))
    nothing = 0.1 * 210 * d * pv
    spare = 136 + 0.1 * 14 * d * pv
    policy = 0.1 * (60 + 1.3 * 150) * d * pv
    both = 136 + 0.1 * (14 + 1.3 * 150) * d * pv
    assert [round(x) for x in (nothing, policy, spare, both)] == [486, 591, 168, 620]
    assert 0.1 * (60 - 14) * d * pv < 136 < 0.1 * (210 - 14) * d * pv


def test_last_buy_by_simulation():
    rng = np.random.default_rng(5)
    x = rng.poisson(24, 400_000)
    assert (x <= 32).mean() > 0.95 > (x <= 31).mean()
    assert (x > 24).mean() == pytest.approx(0.446, abs=0.005)


def test_footprint_by_simulation():
    rng = np.random.default_rng(6)
    n = 400_000
    g = rng.standard_normal
    a = 41 * (1 + .1 * g(n)) + 1.995 * (1 + .3 * g(n))
    b = 8 * (1 + .25 * g(n)) + 37.86 * (1 + .25 * g(n)) + 1.49 * (1 + .3 * g(n))
    c = 8.8 * (1 + .4 * g(n)) + 35.51 * (1 + .25 * g(n)) + 2.595 * (1 + .3 * g(n))
    assert (a.mean(), b.mean(), c.mean()) == pytest.approx((43.0, 47.35, 46.9), abs=0.1)
    assert (a.std(), b.std(), c.std()) == pytest.approx((4.14, 9.68, 9.58), abs=0.05)
    assert abs(a.mean() - b.mean()) < (a - b).std()


def test_project_battery():
    t = {k: ex.battery_price(o)["total"] for k, o in ex.BATTERY.items()}
    assert t["B1"] == pytest.approx(21 * (1 + 1.075 ** -12 + 1.075 ** -24))
    assert t["B2"] == pytest.approx(24 * (1 + 1.075 ** -15) + 24 * .3 * .08)
    assert t["B3"] == pytest.approx(17 * (1 + 1.075 ** -8 + 1.075 ** -16 + 1.075 ** -24) + 2.4)
    assert t["B2"] < t["B1"] < t["B3"]
    assert ex.battery_price(ex.BATTERY["B2"], 12)["total"] > t["B1"]


@pytest.mark.parametrize("number", ["1,921", "1,933", "2,513", "1,950", "1998", "1,852", "486", "591", "168", "620", "54", "67.9", "80.8", "3,723",
                                    "2,813", "50.4", "1,105", "2,211"])
def test_printed(number):
    assert re.search(rf"(?<![\d.,]){re.escape(number)}(?![\d])", TEXT), number


def test_fleet_guarantee_by_chance():
    from companion.ch39 import lessons as ls
    a = ls.fleet_years()
    mean = 1 - sum(r * h for r, h in ls.TURBINE_STOPS) / 8760     # by hand: 168 h
    assert a.mean() == pytest.approx(mean, abs=0.0005)
    assert (a < 0.985).mean() == pytest.approx(0.51, abs=0.01)
    three = a[: len(a) // 3 * 3].reshape(-1, 3).mean(axis=1)
    assert (three < 0.985).mean() > (a < 0.985).mean()            # above the mean: worse
    assert (three < 0.97).mean() < (a < 0.97).mean()              # below the mean: better


# inputs of other chapters, read from the outputs of those chapters
def output(chapter: str, name: str) -> str:
    return (ROOT / "companion" / chapter / "expected" / name).read_text(encoding="utf-8")


def test_inputs_of_other_chapters():
    from companion.ch21 import sources as s21
    pv = re.search(r"year\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+([\d.]+)", output("ch15", "d_balance.txt"))
    assert float(pv.group(1)) == ls.PV_GWH
    assert s21.TERMS["tariff"] == ls.PRICE
    assert "price 132,982" in output("ch21", "c_wrap.txt")
    assert "loss against the plan 1,527;" in output("ch21", "lessons.txt")
    heat = output("ch25", "lessons.txt")
    q0 = re.search(r"loss year load q0:.*?llf_pv=([\d.]+)", heat)
    a = re.search(r"factors 7\.5: a=([\d.]+)", heat)
    assert float(q0.group(1)) == pytest.approx(ls.LOAD_FACTOR, abs=5e-5)
    assert float(a.group(1)) == pytest.approx(ls.A, abs=0.01)
    assert ls.LOAD_FACTOR * ls.A == pytest.approx(ls.B, abs=0.01)
    c38 = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters" / "38").glob("*.qmd"))
    c38 = c38.replace("\u00a0", " ").replace("\u202f", " ")          # no-break spaces
    for clause in ("5.5 MVA", "45 °C", "277 Ah", "300 Ah"):
        assert clause in c38, clause


def test_service_table_is_the_simulation():
    # the printed table: technician + part + repair, and the means the simulation draws from
    assert [sum(m) for m in ls.SERVICE.values()] == [72, 24]
    assert ls.inverter_budget() == pytest.approx(10 * 87.6 * 36 / 53.8, abs=2)
    rng = np.random.default_rng(77)
    years = 60_000
    out = np.zeros(years)
    for y, k in enumerate(rng.poisson(5, years)):
        for mean in (12, 48, 12):
            out[y] += rng.lognormal(math.log(mean) - .125, .5, k).sum()
    assert out.mean() == pytest.approx(360, abs=3)
    assert (out > 587).mean() == pytest.approx(0.10, abs=0.01)


def test_level_price_by_hand():
    ann = [1.075 ** -t for t in range(1, 26)]
    flat = (70 * sum(ann[:20]) + 45 * sum(ann[20:])) / sum(ann)
    assert ls.level([70] * 20 + [45] * 5) == pytest.approx(flat) == pytest.approx(67.9, abs=0.05)
    path = [70 * 1.02 ** t for t in range(20)] + [45 * 1.025 ** t for t in range(20, 25)]
    assert ls.level(path) == pytest.approx(80.8, abs=0.1)
    assert ls.gap(ls.level(path)) > 0


def test_late_bands():
    # the rough sum of the lesson: four-week bands with the lateness of their middle
    for quoted, rough, exact in ((30, 0.69, 0.62), (33, 1.81, 1.72)):
        p = [ls.p_on_time(quoted, w) for w in (34, 38, 42, 46)] + [1.0]
        total = sum((p[i + 1] - p[i]) * late for i, late in enumerate((2, 6, 10, 14)))
        assert total == pytest.approx(rough, abs=0.01)
        assert ls.mean_late(quoted, 34) == pytest.approx(exact, abs=0.01)


def test_tie_rule_by_life():
    assert [ex.tie_rule(n)[:2] for n in (12, 13, 14, 15)] == ["B1", "B1", "B1", "B2"]
    assert "tie" in ex.tie_rule(14)


def test_allocation_two_rules():
    content, credit = .8 * 4 + .2 * 1, 4 - .7 * 3
    assert (2.7 * content, 2.7 * credit) == pytest.approx((9.18, 5.13))
    assert "9.18" in output("ch39", "lessons.txt")
