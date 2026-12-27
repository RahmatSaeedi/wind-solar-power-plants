"""Chapter 52: the chapter's results by a second route."""
from __future__ import annotations

import itertools
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch52 import lessons as L
from plantp import ram

BOOK = Path(__file__).resolve().parents[2]
TEXT = "".join(p.read_text(encoding="utf-8") for p in sorted((BOOK / "chapters/52").glob("_52-*.qmd")))


def out(name: str) -> dict:
    for line in (L.EXPECTED / "lessons.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith(name + ": "):
            return {k: float(v) for k, v in re.findall(r"(\w+)=(-?[\d.]+(?:e-?\d+)?)", line)}
    raise KeyError(name)


def printed(*numbers: str) -> None:
    for n in numbers:
        assert n in TEXT, n


def test_strings_by_walking_the_calendar():
    days = [L.strings_out(d) for d in range(365)]
    assert sum(days) == 4 * 38 + 9 * 24 + 20 * 10 == 568
    sun = L.hours()["pv_av"].reshape(365, 24).sum(axis=1) / 10
    lost = sum(n / 420 * e for n, e in zip(days, sun))
    assert lost == pytest.approx(42.4, abs=.05)
    first_six = sum(4 / 420 * sun[d] for d in range(152, 158))
    assert 1 - first_six / lost == pytest.approx(.95, abs=.005)
    printed("568", "42.4", "40.3")


def test_the_wash_hides_the_missing_strings():
    assert (1 + L.WASH_GAIN) * (1 - 4 / 420) == pytest.approx(1.0, abs=.0005)
    c = L.case()
    d, p = c["days"], c["peer"]
    assert p[(d >= 180) & (d < 190)].mean() == pytest.approx(1.0, abs=.002)
    assert p[(d >= 196) & (d < 214)].mean() == pytest.approx(1 - 9 / 420, abs=.002)
    assert c["own"][(d >= 163) & (d < 172)].mean() > 1.005 > p[(d >= 163) & (d < 172)].mean()


def test_five_days_by_drawing_them():
    rng = np.random.default_rng(1)
    gap = 100 * 4 / 420
    wrong = {n: (rng.normal(0, .6, (200000, n)).mean(1) > gap / 2).mean() for n in (1, 4, 5)}
    assert wrong[5] < .05 < wrong[4] + .005 and wrong[1] == pytest.approx(.214, abs=.004)


def test_age_replacement_with_random_lives():
    rng = np.random.default_rng(2)
    life = 6 * rng.weibull(3, 400000)
    cost = np.where(life > 3, 1, 4).sum() / np.minimum(life, 3).sum()
    assert cost == pytest.approx(.465, abs=.004)
    assert 4 / life.mean() == pytest.approx(.746, abs=.004)
    flat = rng.exponential(life.mean(), 400000)
    for a in (2, 5, 9):
        assert np.where(flat > a, 1, 4).sum() / np.minimum(flat, a).sum() > 4 / flat.mean()
    pump = 8 * rng.weibull(2, 400000)
    assert np.where(pump > 4, 2, 10).sum() / np.minimum(pump, 4).sum() == pytest.approx(1.02, abs=.01)


def test_window_by_drawing_looks():
    rng = np.random.default_rng(3)
    seen = np.zeros(200000, bool)
    for _ in range(int(12 // 6)):
        seen |= rng.random(200000) < .6
    assert 1 - seen.mean() == pytest.approx(.16, abs=.004)


def test_weeks_left_reach_the_limit():
    o = out("vibration")
    left = math.log(4.5 / 3.52) / .037
    assert left == pytest.approx(6.6, abs=.05)
    assert o["soon"] < o["curve"] < left < o["line"] < 14
    printed("6.6", "6.4", "9.6", "5.9")


def test_hidden_failure_by_random_dates():
    rng = np.random.default_rng(4)
    t = rng.exponential(1 / .5, 400000)
    month = np.clip(1 / 12 - np.minimum(t, 1 / 12), 0, None).mean() * 12
    assert month == pytest.approx(.0208, abs=.001)
    year = np.clip(1 - np.minimum(rng.exponential(1 / .15, 400000), 1), 0, None).mean()
    assert year + .7 * month == pytest.approx(.0896, abs=.006)


def test_pumps_by_simulation():
    rng = np.random.default_rng(5)
    n, lam, T, beta = 4_000_000, .1, .25, .1
    at = rng.random(n) * T                          # a random moment since the last test
    a, b = (rng.exponential(1 / ((1 - beta) * lam), n) < at for _ in range(2))
    c = rng.exponential(1 / (beta * lam), n) < at
    assert ((a & b) | c).mean() == pytest.approx(out("pumps")["pair"], rel=.05)


def test_cut_sets_by_every_state():
    names = ["line", "bay", "dc", "common", "T1", "T2"]

    def down(s):
        return s["line"] or s["bay"] or s["dc"] or s["common"] or (s["T1"] and s["T2"])
    states = [dict(zip(names, v)) for v in itertools.product([0, 1], repeat=6)]
    bad = [{k for k in names if s[k]} for s in states if down(s)]
    smallest = [b for b in bad if not any(o < b for o in bad)]
    assert len(smallest) == 5 and {"T1", "T2"} in smallest
    q = {"line": L.EXPORT["line"] / 8760, "bay": .48 / 8760, "dc": .24 / 8760, "common": 2.19 / 8760, "T1": .005, "T2": .005}
    p = sum(math.prod(q[k] if s[k] else 1 - q[k] for k in names) for s in states if down(s))
    assert 8760 * p == pytest.approx(4.35, abs=.01)


def test_budget_against_the_two_factors():
    """Second route: devices x rate x hours x mean power, with the rates of chapters 11, 18, 28 and 39."""
    h = L.hours()
    wind, sun = h["w_lt"].mean(), h["pv_deg"].mean()            # MW of twelve turbines, of ten blocks
    path = 223.2 + 139
    service = h["w_lt"][151 * 24:181 * 24].mean() * 48
    want = {True: (168 + .01 * 336, 53.8), False: (168 + .01 * 5040, 100.8)}
    kept = 8760 * (.019 * wind + .01 * sun)
    assert kept == pytest.approx(4835, abs=1)
    for spare, (turbine, block) in want.items():
        total = wind * turbine + sun * (block + .02 * 48) + service + path
        assert sum(L.budget(spare).values()) == pytest.approx(total, rel=.001)
    assert out("against the model, spares")["over"] == pytest.approx(616, abs=1)
    assert out("against the model, no spares")["over"] == pytest.approx(2261, abs=1)
    printed("3776", "| 76 | 1133 |", "**5452**", "**7096**", "4835", "[0.6 GWh]", "[2.3 GWh]")


def test_gearbox_time_in_the_text():
    f, d = next((f, d) for name, f, d in L.SYSTEMS if name == "gearbox")
    assert d == 1440 and "[1,440 h]" in TEXT
    assert out("one rate doubled")["gearbox"] == pytest.approx(12 * f * d * 1.873, rel=.002)


def test_years_have_the_mean_of_the_budget():
    x = L.years(4000, seed=77)
    want = sum(v for k, v in L.budget().items() if k != "turbine service")
    assert x.mean() == pytest.approx(want, rel=.05)
    assert np.median(x) < x.mean() and .30 < (x > x.mean()).mean() < .42
    for name, row in (("base", (4.0, 4.9, 8.8)), ("crane", (3.0, 3.6, 5.7)), ("no spare transformers", (4.9, 6.6, 13.3))):
        o = out(f"years {name}")
        assert (round(o["p50"] / 1000, 1), round(o["mean"] / 1000, 1), round(o["p90"] / 1000, 1)) == row
        printed(f"| {row[1]} | {row[0]} | {row[2]} |")


def test_acceptance_limit_against_one_dead_string():
    rng = np.random.default_rng(6)
    dead, sound = rng.normal(.95, .0114, 400000), rng.normal(1, .012, 400000)
    assert (dead > .95).mean() == pytest.approx(.5, abs=.01)
    assert (dead > .975).mean() == pytest.approx(.014, abs=.002)
    assert (sound < .975).mean() == pytest.approx(.019, abs=.002)
    printed("[0.975]", "[1.4 %]")
    assert "بیشتر از [0.95]" not in TEXT


def test_common_cause_turning_point():
    line = .0424 * 28.8                     # failures a year x hours, chapter 18
    beta = line / (.01 * 4380)
    assert beta == pytest.approx(.028, abs=.0005)
    for b in (.01, .02):
        assert .219 < b * 43.8 < line
    for b in (.03, .05, .10):
        assert b * 43.8 > line
    printed("[2.8 %]", "[0.36 h]")


def test_diesel_needs_a_load_test_every_four_weeks():
    def u(load_weeks):
        return .7 * .5 / 12 / 2 + .3 * .5 * load_weeks / 52 / 2
    assert u(13) == pytest.approx(.033, abs=.0005) and u(13) > .02
    assert u(4) == pytest.approx(.020, abs=.0005) and u(5) > .021
    assert .3 * .5 / 2 > .02                                  # no idle test can repair a yearly load test


def test_spares_and_pool():
    assert .12 * (5040 - 336) * 1.873 * 70 / 1000 == pytest.approx(out("spare turbine transformer")["gain"], abs=.1)
    assert .1 * 196 * 24 * 1.2495 * 70 / 1000 == pytest.approx(out("spare PV transformer")["gain"], rel=.01)
    r = 1.07 ** 25
    assert .07 * r / (r - 1) == pytest.approx(out("annuity")["factor"], abs=1e-6)
    assert 2 * .01 * 3660 * 2.547 * 70 / 1000 == pytest.approx(out("pool")["ku"], abs=.05)


def test_fewer_washes_cost_more_than_the_model_allows():
    n4, s4 = L.soiling(.04)
    n8, s8 = L.soiling(.08)
    n10, s10 = L.soiling(.10)
    assert (n4, n8, n10) == (14, 6, 5) and s4 < s8 < s10
    sun = L.hours()["pv_deg"].sum() / (1 - .0143)
    assert sun * (s10 - .0143) == pytest.approx(2275, abs=5)
    printed("[1.5 GWh]", "[2.3 GWh]", "[2.6 GWh]")


def test_one_crew_doubles_the_double_outage():
    rng = np.random.default_rng(7)
    lam, mu = 2 / 8760, 1 / 100

    def both(crews, years=60000):
        t = down = total = 0.0
        n = 0
        while t < years * 8760:
            up, fix = (2 - n) * lam, min(n, crews) * mu
            dt = rng.exponential(1 / (up + fix))
            total += dt * (n == 2)
            t += dt
            n += 1 if rng.random() < up / (up + fix) else -1
        return total / years
    assert both(2, 20000) == pytest.approx(4.36, rel=.08)
    assert both(1, 20000) == pytest.approx(8.72, rel=.08)


def test_service_month_from_the_hours():
    w = L.hours()["w_lt"]
    assert w[151 * 24:181 * 24].mean() * 48 == pytest.approx(554, abs=1)
    assert w[334 * 24:].mean() * 48 == pytest.approx(1649, abs=1)


def test_small_formulas():
    assert ram.k_of_n(9, 10, 1 - 36 / 8760) == pytest.approx(.9993, abs=5e-5)
    assert 16 / 58 == pytest.approx(.28, abs=.005)
    assert 103247 / 21 / (103247 / 30) - 1 == pytest.approx(.43, abs=.002)
    assert 1 - math.exp(-.5 * 26 / 365) == pytest.approx(.035, abs=2e-4)
    assert 6 * 30 + 10 * 12 == 300 and 300 * 37 / 420 == pytest.approx(26.4, abs=.05)
    assert .6 * .1 * .1 + .4 * .1 * 1 == pytest.approx(.046)
    assert 1 - .965 ** 5 == pytest.approx(.16, abs=.005) and 12 * 109 / 156 == pytest.approx(8.4, abs=.05)
