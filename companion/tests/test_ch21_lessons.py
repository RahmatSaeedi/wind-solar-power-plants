"""Chapter 21 (rewrite): printed numbers checked by a second route."""
import math
import pathlib

import numpy as np
import pytest

from companion.ch21 import model, round2, sources as src
from plantp import finance as fn

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters/21").glob("_21-*.qmd")))


def crf(r, n):
    return r / (1 - (1 + r) ** -n)


@pytest.fixture(scope="module")
def base():
    return model.run()


@pytest.fixture(scope="module")
def s0():
    return model.run(battery=False)


def test_fixed_results_of_the_base_case(base):
    assert base["uses"] == pytest.approx(170_188, abs=1)
    assert base["debt"] == pytest.approx(121_025, abs=1)
    assert base["equity_irr"] == pytest.approx(.1022, abs=5e-5)
    assert base["project_irr"] == pytest.approx(.0784, abs=5e-5)
    assert (round(base["min_dscr"], 2), round(base["min_llcr"], 2)) == (1.20, 1.23)


def test_annuity_table_ends_at_zero():
    bal, pay = 100.0, 100 * crf(.10, 3)
    for _ in range(3):
        bal = bal * 1.10 - pay
    assert bal == pytest.approx(0, abs=1e-9)
    assert pay == pytest.approx(40.21, abs=.005)


def test_debt_is_the_present_value_of_the_service(base):
    ds = base["ds"][:15]
    assert sum(d / 1.06 ** (t + 1) for t, d in enumerate(ds)) == pytest.approx(base["debt"])
    llcr = sum(c / 1.06 ** (t + 1) for t, c in enumerate(base["cfads"][:15])) / base["debt"]
    assert llcr == pytest.approx(1.30, abs=.005)


def test_quick_and_full_purchase():
    q = 1.025 / 1.075
    pv = .75 * 100 * (1 - q ** 25) / .05 + 12.5 / crf(.075, 20)
    assert pv - 1000 == pytest.approx(171, abs=1)
    assert 100 / crf(.07, 25) - 1000 == pytest.approx(165, abs=1)
    assert 100 / crf(.075, 25) - 1000 == pytest.approx(115, abs=1)


def test_battery_shares():
    g = fn.pv(fn.index(.025, 25), .075)
    left = 657 * g - 160 * g - 715
    assert left / 13_650 == pytest.approx(.45, abs=.005)
    assert 657 * g / (13_650 + 160 * g + 715) == pytest.approx(.55, abs=.005)
    assert (469 * g - 160 * g - 715) / 13_650 == pytest.approx(.26, abs=.005)


def test_break_even_energy(base):
    e = fn.breakeven(lambda k: model.run(energy_scale=k, debt=base["debt"])["min_dscr"], .7, 1.0, 1.0)
    assert e == pytest.approx(.861, abs=.0005)


def test_delay_month_counts_each_cost_once():
    rev = 295.14 * .99 * 70 / 12
    assert rev - 4270 / 24 == pytest.approx(1527, abs=1)
    assert .10 / (.0005 * 30) == pytest.approx(6.67, abs=.01)


def test_tree():
    v = 0.0
    v = 8159
    for p, c in ((.65, 1000), (.60, 1200), (.70, 800)):
        v = p * v - c
    assert v == pytest.approx(167, abs=1)


def test_project_sheet(s0):
    a = s0["debt"] * crf(.06, 15)
    rev = 294.0 * .99 * 70
    tax = .25 * (rev - 4110 - (142_800 + 5783 + 1703) / 20 - s0["debt"] * .06)
    wc = rev * 45 / 365 - 4110 * 30 / 365
    assert (rev - 4110) / a == pytest.approx(1.39, abs=.005)
    assert (rev - 4110 - tax - wc) / a == pytest.approx(1.16, abs=.005)
    r = model.run(battery=False, debt=s0["debt"], energy_scale=294.0 / 295.14)
    assert r["cfads"][0] / a == pytest.approx(1.16, abs=.005)
    assert (r["idc"], r["fee"]) == pytest.approx((5783, 1703), abs=1)
    assert r["equity_irr"] == pytest.approx(.1264, abs=5e-5)


def test_one_year_late_moves_every_receipt(base):
    own, late = round2.one_year_late(base)
    assert own == pytest.approx(9396, abs=1)
    assert late == pytest.approx(.0819, abs=5e-5)
    assert late < base["equity_irr"] - .015      # not only the extra cost


def test_balance_sheets_close(base):
    for assets, loan, owners in round2.balance_sheets(base):
        assert assets == pytest.approx(loan + owners, abs=1e-6)


def test_the_loan_grows_with_the_energy_of_the_case(s0):
    loans = [model.run(energy_scale=k, size_on_case=True)["debt"] for k in (.90, .95, 1.0)]
    assert loans[0] < loans[1] < loans[2]
    # without battery the 75 % cap decides, so a dearer plant gets a larger loan
    assert model.run(battery=False, capex_scale=1.1, size_on_case=True)["debt"] > s0["debt"]


def test_fifteen_instalments_give_the_loan():
    for k, target, printed in ((1.0, 1.30, 121_999), (src.P90_1Y, 1.20, 121_025)):
        o = model.operating_lines(dict(model.DEFAULT, energy_scale=k))
        cash = (o["revenue"] - o["opex"] - o["repl"])[:15] * .93 / target
        assert sum(c / 1.06 ** (t + 1) for t, c in enumerate(cash)) == pytest.approx(printed, abs=1)


def test_owners_table_gives_the_return():
    rows = (ROOT / "diagrams/data/ch21-r-owner-s1.csv").read_text().split()[1:]
    assert len(rows) == 27
    assert fn.irr([float(r.split(",")[1]) for r in rows]) == pytest.approx(.1022, abs=1e-4)


def test_yearly_cash_sums_to_the_printed_npv(base):
    cash = round2.project_cash(base)
    assert round2.npv_at(cash, .075) == pytest.approx(5159, abs=1)
    assert base["npv"] == pytest.approx(5159, abs=1)
    assert (round2.payback(base), round2.payback(base, .075)) == (11, 23)


@pytest.mark.parametrize("printed", [
    "[170,188]", "[121,025]", "[1,397]", "[86.1 %]", "[60.2]", "[2.7]", "[1,527]", "[783]",
    "[8,654]", "[64 %]", "7\\,452$", "[52.2]", "[56.5]", "[71.3]", "[109,363]", "[8.2 %]", "[13,606]", "[11,689]", "[1.16]", "=+171", "1382-800=167"])
def test_the_chapter_prints_it(printed):
    assert printed in TEXT
