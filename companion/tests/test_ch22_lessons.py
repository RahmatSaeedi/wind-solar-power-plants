"""Chapter 22 (rewrite): printed numbers checked by a second route."""
import itertools
import math
import pathlib

import pytest

from companion.ch21 import model
from companion.ch22 import lessons
from companion.ch22.examples_h import rollback

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters/22").glob("_22-*.qmd")))


def af(r, n):
    return (1 - (1 + r) ** -n) / r


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


def test_site_results_are_the_fixed_ones():
    got = {n: lessons.finance(n) for n in ("P-North", "P-Central", "P-South")}
    irr = [round(100 * got[n]["equity_irr"], 2) for n in got]
    assert irr == [9.85, 10.21, 8.03]
    today = [got[n]["today"] for n in got]
    assert today == pytest.approx([4_169, 4_253, -5_908], abs=1)
    printed("4,169", "4,253", "−5,908", "[84]")
    printed("9.85 %", "10.21 %", "8.03 %")


def test_today_again_from_dated_cash_flows():
    """Every payment at its own month from today, without the model's NPV."""
    for n in ("P-North", "P-Central", "P-South"):
        assert lessons.dated(n) == pytest.approx(lessons.finance(n)["today"], abs=2)


def test_question_order_by_all_permutations():
    q = {"A": (40, .25), "B": (15, .05), "C": (200, .5)}

    def spend(order):
        total, alive = 0.0, 1.0
        for k in order:
            total += alive * q[k][0]
            alive *= 1 - q[k][1]
        return total
    best = min(itertools.permutations(q), key=spend)
    assert best == ("A", "B", "C")
    assert spend(best) == pytest.approx(193.7, abs=.1)
    assert spend("CBA") == pytest.approx(226.5, abs=.1)


def by_paths(stages, value):
    direct, p = 0.0, 1.0
    for cost, chance in stages:
        direct -= p * cost
        p *= chance
    return direct + p * value


def test_tree_by_path_probabilities():
    # P-Central, two stages left, end value from a run without development
    stages = [(2_200, .75), (2_500, .80)]
    for battery, end, today in ((True, 6_598, -116), (False, 18_497, 7_023)):
        assert lessons.end_value("P-Central", battery) == pytest.approx(end, abs=1)
        assert by_paths(stages, end) == pytest.approx(today, abs=2)
    # stop when a stage is negative: the tree itself never goes below zero
    assert rollback(stages, 18_497) == pytest.approx(7_023, abs=2)
    printed("−116", "7,023", "12\\,298", "18,497", "2,033")


def test_exchange_rates_against_the_full_model():
    base = model.run()["npv"]
    assert base == pytest.approx(5_158, abs=2)
    up = model.run(energy_scale=1.01, size_on_case=True)["npv"] - base
    dear = model.run(capex_scale=1.01, size_on_case=True)["npv"] - base
    assert up / 2.9514 == pytest.approx(656, abs=2)
    assert dear / 1.5645 == pytest.approx(-903, abs=2)


@pytest.mark.parametrize("battery", [True, False])
@pytest.mark.parametrize("site", ["P-North", "P-Central", "P-South"])
def test_each_loan_follows_its_own_site(site, battery):
    loan, why = lessons.own_loan(site, battery)
    assert lessons.finance(site, battery=battery)["debt"] == pytest.approx(loan, rel=1e-6)
    assert why == ("cap" if (site, battery) == ("P-Central", False) else "P90")


def test_known_corrections():
    north, central = lessons.corrected("P-North"), lessons.corrected("P-Central")
    assert [round(x["today"]) for x in (north, central)] == [2_857, 2_828]
    assert round(100 * central["equity_irr"], 2) == 9.92
    printed("2,857", "2,828", "9.92 %")


def test_project_sheet():
    extra = 1_800 + 1_203 + 1_700
    assert extra == 4_703
    change = -1.5 * 656 - extra * .903
    assert change == pytest.approx(-5_230, abs=2)
    back = 1.075 ** (31 / 12)
    for start, today, g3, now in ((8_001, 2_300, -660, None), (22_432, 14_272, 8_918, 6_080)):
        value = (start + change) / back
        assert value == pytest.approx(today, abs=3)
        assert .80 * value - 2_500 == pytest.approx(g3, abs=3)
        if now:
            assert .85 * g3 - 1_500 == pytest.approx(now, abs=3)
            assert now - 400 == 5_680
    assert max(17 + 6, 21 + 3, 22) + 6 == 30
    assert 30 + 12 - 24 == 18 and 24 + 24 - 30 == 18 and 30 + 18 - 17 == 31


def test_two_plots():
    k, l = 2_400, 2_400 + 4 * 600 - 1.5 * 900
    today = [k / 1.075 ** 2.5, l / 1.075 ** 4, (l - 1_800) / 1.075 ** 4]
    assert today == pytest.approx([2_003, 2_583, 1_236], abs=1)
    assert 6.6 * 600 / 1.075 ** 4 == pytest.approx(2_965, abs=1)


def test_east_site():
    value = 3_736 + 14.86 * 656 - 3.474 * 903
    assert value == pytest.approx(10_350, abs=10)
    assert value / 1.075 ** (44 / 12) == pytest.approx(7_934, abs=10)


def test_one_transformer_of_q():
    lost = 175 * 70 * 8 / 12
    assert lost == pytest.approx(8_167, abs=1)
    assert 9_850 - lost < 69_553 / af(.06, 15) < 75_600 / af(.06, 15)
    assert .3 * 1 + .3 * .6 + .2 * .7 + .2 * .8 == pytest.approx(.78)


def test_studio():
    sigma = math.hypot(6, 5.3)
    assert sigma == pytest.approx(8.0, abs=.01)
    p90 = 175 * (1 - 1.282 * .08)
    loans = [af(.06, 15) * (175 * 70 - 2_400) / 1.30,
             af(.06, 15) * (p90 * 70 - 2_400) / 1.20]
    assert loans == pytest.approx([73_589, 69_553], abs=5)
    assert 88_000 * 1.09 - loans[1] == pytest.approx(26_367, abs=5)
    service = 75_600 / af(.06, 15)
    assert 9_850 / service == pytest.approx(1.27, abs=.006)
    assert (p90 * 70 - 2_400) / service == pytest.approx(1.10, abs=.006)
    late = .75 * 5_000 - 1_800
    assert .6 * late - 1_200 == pytest.approx(-30)
    assert .6 * (late - 1_200) - 150 == pytest.approx(300)
    printed("69,553", "26,367", "73\\,589")


def test_exercise_answers():
    flip = .7 / 1.3
    assert flip * 1 + .2 * (1 - flip) == pytest.approx(.4 * flip + .9 * (1 - flip))
    assert 12 * math.log(8 / 7) / math.log(1.075) == pytest.approx(22.2, abs=.05)
    a, m, b = 18_000, 20_000, 28_000
    sd = math.sqrt((a * a + m * m + b * b - a * m - a * b - m * b) / 18)
    assert sd == pytest.approx(2_160, abs=1)
    assert (a + m + b) / 3 + .842 * sd == pytest.approx(23_819, abs=2)
    x = math.sqrt(300 ** 2 + 400 ** 2 + 500 ** 2 + 1_200 ** 2)
    assert x == pytest.approx(1_393, abs=1)
