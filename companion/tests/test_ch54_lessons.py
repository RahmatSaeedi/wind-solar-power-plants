"""Numbers printed in chapter 54, computed again by a second route."""
from __future__ import annotations

import itertools
import math
import re
from pathlib import Path

import numpy as np
import pytest

from plantp import compliance as cp

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in [ROOT / "chapters/54-applicable-requirements.qmd",
                           *sorted((ROOT / "chapters" / "54").glob("_54-*.qmd"))])
OUT = (ROOT / "companion/ch54/expected/lessons.txt").read_text(encoding="utf-8")


def printed(*items: str) -> None:
    for x in items:
        assert x in TEXT, f"not printed in the chapter: {x}"


def q(p: float, pf: float) -> float:
    return math.sqrt((p / pf) ** 2 - p ** 2)        # by Pythagoras, not by tan


def test_power_factor_forms():
    assert q(100, 0.95) == pytest.approx(32.9, abs=0.05)
    assert q(100, 0.93) == pytest.approx(39.5, abs=0.05)
    assert q(20, 0.95) == pytest.approx(6.57, abs=0.01)
    assert 33 / q(20, 0.95) == pytest.approx(5.0, abs=0.05)
    assert q(80, 0.95) == pytest.approx(26.3, abs=0.05)
    assert q(80, 0.93) == pytest.approx(31.6, abs=0.05)
    assert q(100, 0.97) == pytest.approx(25.1, abs=0.05)
    assert q(20, 0.90) - 7.4 == pytest.approx(2.3, abs=0.05)
    assert 22.4 / q(1, 0.95) == pytest.approx(68, abs=0.5)
    assert q(83, 0.95) == pytest.approx(27.3, abs=0.05)
    printed("32.9 Mvar", "39.5", "26.3", "31.6", "25.1", "68 MW", "27.28 Mvar")


def brute(limits, grid):
    ok = [x for x in grid if all(x >= v if k == "min" else x <= v for k, v in limits)]
    return (min(ok), max(ok)) if ok else None


def test_windows_by_trying_every_value():
    grid = range(0, 1001)
    for lim in ([("min", 150), ("max", 100)], [("min", 150), ("max", 250)],
                [("min", 60), ("min", 90), ("max", 150)],
                [("min", 60), ("min", 90), ("max", 150), ("max", 80)]):
        assert cp.window(lim) == brute(lim, grid)
    assert brute([("min", 150), ("max", 100)], grid) is None


def test_applicability_has_three_answers():
    p = dict(voltage_kv=132)
    assert cp.applicability(dict(scope=dict(v_min=66)), p) == "yes"
    assert cp.applicability(dict(scope=dict(v_max=33)), p) == "no"
    assert cp.applicability(dict(scope=dict(v_max=33)), dict(voltage_kv=33)) == "yes"


def test_chance_of_a_change_by_simulation():
    rng = np.random.default_rng(54)
    for rate, years, want in ((0.5, 1.0, 39), (0.5, 1.5, 53), (0.6, 2.0, 70), (0.2, 1.5, 26),
                              (0.5, 8 / 12, 28)):
        first = rng.exponential(1 / rate, 400_000)
        assert 100 * np.mean(first < years) == pytest.approx(want, abs=0.7)
        assert 100 * cp.change_chance(rate, years) == pytest.approx(want, abs=0.6)
    assert (1 - 0.5 / 12) ** 12 == pytest.approx(0.60, abs=0.005)
    assert 1 - (1 - 0.125) ** 4 == pytest.approx(0.41, abs=0.005)
    printed("39 %", "53 %", "0.41", "0.70", "0.26", "0.28")


def test_ramp_gap_by_time_steps():
    def gap(drop, rate, lim):
        t = np.linspace(0, drop / lim, 200_001)                 # minutes
        g = np.minimum(rate * t, drop) - np.minimum(lim * t, drop)
        return g.max(), g.sum() * (t[1] - t[0]) / 60
    assert gap(30, 21.4, 8)[0] == pytest.approx(18.8, abs=0.05)
    mw, mwh = gap(20, 15, 8)
    assert mw == pytest.approx(9.3, abs=0.05) and mwh == pytest.approx(0.19, abs=0.006)
    printed("=18.8", "9.3 MW", "0.19 MWh")


def test_regret():
    now, late = (16170 - 4253) * 1.075 ** (32 / 12), 6 * 1527      # both at the start of operation
    assert now == pytest.approx(14450, abs=5) and late == 9162
    for months, want in ((2, .83), (3, .76), (6, .61), (9, .51), (12, .44), (18, .34), (24, .28)):
        assert now / (now + months * 1527) == pytest.approx(want, abs=0.006)
        assert f"[{want}]" in TEXT or f"={want}$" in TEXT
    assert 0.3 * late == pytest.approx(2749, abs=0.6)
    printed("11,917", "14,450", "9,162", "p=0.61", "2\\,749", "=0.28")


def test_bank_order_under_three_answers():
    cost = lambda n, mvar: n * (100 + 30 * mvar)                    # chapter 28 price
    small, big = cost(2, 6), cost(2, 10)
    assert (small, big) == (560, 800)
    later = small + cost(2, 4)                                      # 12 Mvar now, 8 more later
    assert [small - small, small - small, later - big] == [0, 0, 200]
    assert "regret order 2 x 6 today: a095=0, ashare=0, a093=200" in OUT


def line(key):
    hit = [x for x in OUT.splitlines() if x.startswith(key + ":")]
    assert len(hit) == 1, key
    return dict((k, float(v)) for k, v in re.findall(r"(\w+)=([-\d.e+]+)", hit[0]))


def test_reactive_numbers_of_the_story():
    full = line("at 100 MW")
    assert full["normal"] == pytest.approx(22.4, abs=0.05)
    assert full["hot"] == pytest.approx(21.7, abs=0.05)
    assert full["banks"] == pytest.approx(33.06, abs=0.01)
    assert full["banks"] > q(100, 0.95) and full["banks"] < q(100, 0.93)
    assert line("one new 5 Mvar bank, normal day")["mvar"] == pytest.approx(27.4, abs=0.05)
    cap = line("cap 83.0 MW, no banks")
    assert cap["have"] < q(83, 0.95) < cap["have"] + 0.05           # no margin at 83 MW
    assert line("cap 82.5 MW, no banks")["have"] > q(82.5, 0.95)
    assert line("two banks of 9, aged, hot day")["mvar"] < q(100, 0.93)
    assert line("two banks of 10, aged, hot day")["mvar"] > q(100, 0.93)
    printed("22.4", "21.7", "27.4 Mvar")


JOBS = dict(answer=(2, []), study=(2, ["answer"]), review=(3, ["study"]),
            agreement=(1, ["review"]), settings=(2, ["agreement"]), order=(1, []), build=(8, ["order"]),
            tests=(1, ["settings", "build"]), who_fire=(1, []), fire_plan=(4, ["who_fire"]),
            water=(5, []), fire_visit=(1, ["fire_plan", "water"]),
            energise=(1, ["tests", "fire_visit"]))


def finish(jobs):
    def paths(j):
        pre = jobs[j][1]
        return [[j]] if not pre else [p + [j] for k in pre for p in paths(k)]
    return max(sum(jobs[k][0] for k in p) for p in paths("energise"))


def test_network_by_listing_every_path():
    def with_(**kw):
        return finish({**JOBS, **kw})
    assert with_(order=(1 + 1, [])) == 12 and with_(order=(1 + 2, [])) == 13
    both = dict(study=(3, []), review=(3, ["study", "answer"]))
    assert finish(JOBS) == 12
    assert with_(answer=(5, [])) == 15
    assert with_(**both) == 11
    assert with_(**both, answer=(5, [])) == 13
    assert with_(water=(12, [])) == 14
    assert with_(review=(2, ["study"])) == 11
    printed("4\\,581", "1,527")
    assert 3 * 1527 == 4581


def test_cap_against_banks():
    assert 255 * 6 / 12 == pytest.approx(128, abs=0.6)
    assert 560 / 255 * 12 == pytest.approx(26, abs=0.5)
    printed("26\\ \\text{months}")


def test_withholding_from_the_payment():
    for r, w, want in ((6, .10, 6.67), (7, .15, 8.24), (5, .2, 6.25), (5, .1, 5.56)):
        assert want * (1 - w) == pytest.approx(r, abs=0.01)
    assert 6.6 * 0.9 == pytest.approx(5.94)
    printed("6.67 %", "8.24", "6.25", "5.56", "5.94")


def test_finance_lines_match_the_run():
    for key, irr, cover, a, b in (("plan base", 12.756, 1.2745, "12.8 %", "1.27"),
                                  ("plan premium counted", 14.892, 1.3625, "14.9 %", "1.36"),
                                  ("plan tax written off in 5 y", 13.834, 1.1543, "13.8 %", "1.15"),
                                  ("plan local money loses 0.02", 8.0175, 0.90092, "8.0 %", "0.90"),
                                  ("plan dividends held", 12.176, 1.2745, "12.2 %", "1.27"),
                                  ("plan tax on interest", 11.887, 1.2076, "11.9 %", "1.21")):
        line = next(x for x in OUT.splitlines() if x.startswith(key + ":"))
        assert f"irr={irr}" in line and f"cover={cover}" in line
        printed(a, b)


def test_register_counts_in_the_text():
    rows = [x for x in TEXT.split("{#sec-ch54-register}")[1].splitlines()
            if x.startswith("| [Z-0")]
    assert len(rows) == 15
    state = [r.split("|")[4].strip() for r in rows]
    assert [state.count(s) for s in ("تأییدشده", "وابسته به پروژه", "نیازمند تأیید")] == [8, 2, 4]
