"""Chapter 35 (rewrite): second-route checks and the numbers printed in the text."""
from __future__ import annotations

import itertools
import math
import subprocess
import sys

import numpy as np
import pytest

from companion.ch35 import exercises as ex
from companion.ch35 import lessons as ls
from companion.ch35.common import EXPECTED
from plantp import scada as sc

U = 24 / 150_024


def out(name: str) -> dict[str, dict[str, float]]:
    text = (EXPECTED / name).read_text(encoding="utf-8")
    assert text.strip()
    d: dict[str, dict[str, float]] = {}
    for line in text.splitlines():
        key, _, rest = line.partition(": ")
        d[key] = {}
        for part in rest.split(", "):
            k, eq, v = part.partition("=")
            if eq:
                try:
                    d[key][k] = float(v)
                except ValueError:
                    pass
    return d


@pytest.fixture(scope="module")
def r():
    return out("lessons.txt")


def test_span_budget_against_module(r):
    km = r["span last span of string 3 road"]["km"]
    assert sc.fibre_budget_db(km, 1, 4) == pytest.approx(6.19, abs=.01)
    assert r["span T06 to substation road"]["db"] == pytest.approx(8.17, abs=.01) and r["span T06 to substation road"]["db"] < 10
    assert r["ring A as one passive loop road"]["db"] == pytest.approx(13.0, abs=.05)
    assert max(ls.spans(ls.RING_A) + ls.spans(ls.RING_PV) + ls.spans(ls.RING_B)[:5]) == pytest.approx(1.972, abs=.001)


def test_rings_follow_the_strings():
    a, b = ls.spans(ls.RING_A), ls.spans(ls.RING_B)
    assert a[:4] == pytest.approx([1.88, 1.20, .60, .60], abs=.005)        # string 1
    assert a[:4:-1] == pytest.approx([1.71, .60, 1.20, .60], abs=.005)     # string 2 from the substation
    assert b[:4] == pytest.approx([1.97, .60, .60, 1.70], abs=.005)        # string 3
    assert set(ls.RING_A[1:-1]) | set(ls.RING_B[1:5]) == set(ls.T.values())


def test_ring_unavailability_by_enumeration(r):
    lost = 0.
    for state in itertools.product((0, 1), repeat=9):      # turbine 4: spans 0-3 and 4-8
        if any(state[:4]) and any(state[4:]):
            k = sum(state)
            lost += U ** k * (1 - U) ** (9 - k)
    assert lost * 8760 * 3600 == pytest.approx(r["ring of eight, worst"]["seconds"], rel=1e-4)
    assert r["chain place 4"]["hours"] == pytest.approx(5.6, abs=.01)
    assert r["shared 100 m"]["factor"] == pytest.approx(6.36, abs=.01)


def test_traffic_and_serial(r):
    assert r["tags"]["base"] == 14_280 and r["tags"]["with_battery"] == 23_880
    assert r["tags"]["mbit"] == pytest.approx(2.28, abs=.01)
    assert r["poll 9600"]["cycle"] == pytest.approx(30 * (53 * 11 / 9600 + .015), abs=1e-4)
    assert r["poll 9600"]["cycle"] == pytest.approx(2.27, abs=.005)
    assert r["poll 9600"]["eight_bits"] == pytest.approx(sc.polling_cycle_s(30, 8, 45, 9600, 15), abs=.01)


def test_queue_formula_by_simulation():
    rng = np.random.default_rng(1)
    n, rho = 200_000, .7
    arrive = np.cumsum(rng.exponential(1 / rho, n))
    serve = rng.exponential(1., n)
    free, wait = 0., np.empty(n)
    for i in range(n):
        start = max(arrive[i], free)
        wait[i], free = start - arrive[i], start + serve[i]
    assert wait.mean() == pytest.approx(rho / (1 - rho), rel=.07)


def test_time_order_by_draws(r):
    rng = np.random.default_rng(2)
    e = rng.normal(0, 1., (2, 400_000))
    assert np.mean(1 + e[0] < e[1]) == pytest.approx(r["order gap 1 ms"]["ms1"], abs=.003)
    assert r["stamped on arrival"]["wrong"] == pytest.approx(r["stamped on arrival"]["by_hand"], abs=.006)


def test_counters(r):
    assert r["counter"]["wrap"] == pytest.approx(40.5, abs=.05)
    x = np.float32(r["float"]["total"])
    assert float(np.spacing(x)) == 512
    assert r["float"]["lost"] == pytest.approx(1 - 1536 / (100_000 / 60), abs=1e-3)


def test_total(r):
    assert r["total"]["true"] == pytest.approx(14.4) and r["total"]["scale_fixed"] == pytest.approx(16.21, abs=.01)
    assert r["total"]["screen"] == pytest.approx(1215, abs=1)


def test_alarm_counts(r):
    assert [r[f"alarms {k}"]["n"] for k in ("raw", "band", "delay", "both")] == [358, 94, 10, 6]
    assert r["flood"]["all"] == 4 * 21 + 4 * 10 + 4 * 2 + 3 == 135


def test_retention(r):
    assert r["disk"]["minute"] == pytest.approx(3 * 14_502 * 60 * 24 * 365 * 25 * 12 / 1e9)
    assert r["disk"]["share"] == pytest.approx(.963, abs=.001)
    assert r["raw year"]["gb"] == pytest.approx(1306, abs=1)


def test_sample_without_replacement():
    bad, n, total = 145, 299, 14_502
    miss = math.comb(total - bad, n) / math.comb(total, n)
    assert miss < .05 and miss == pytest.approx(.05, abs=.003)


def test_validator_one_fault_at_a_time():
    good = dict(tag="PLP-WTG-07.ActivePower", value=1.2, unit="MW", quality="good", t=5)
    assert ls.reasons(good, {}) == []
    assert ls.reasons(good, {good["tag"]: 5}) == ["time"]
    for key, bad, why in (("tag", "WTG7", "tag"), ("value", "hot", "value"), ("unit", "kW", "unit"),
                          ("quality", "fine", "quality")):
        assert ls.reasons({**good, key: bad}, {}) == [why]
    assert ls.reasons({"tag": "x"}, {}) == ["fields"]


def test_lab_finds_both_faults(r):
    ok, no = ls.flow()
    assert [w for _, w in no] == [["tag"], ["time"], ["value"]] and len(ok) == 2821
    assert r["lab PLP-WTG-07.ActivePower"]["age"] == 179
    assert r["lab PLP-WTG-01.ActivePower"]["last"] == pytest.approx(1254.6, abs=.1)
    assert all(sc.tag_ok(t) for t in ls.LIMITS)


def test_exercise_answers():
    v = ex.values()
    assert v["e8_db"] == pytest.approx(8.2) and v["e12_h"] == 7 and v["e17_n"] == 149
    assert v["cm_return"] > 8 > v["cm_span"] and v["cm_offer_buffer_gb"] < v["cm_buffer_gb"]
    assert v["int1_age"] == pytest.approx(3.82) and v["int3_gb"] == pytest.approx(302.7, abs=.1)


def test_span_by_hand(r):
    # 1.97 km straight x 21/13.3 x 0.35 dB/km + 1 splice + 4 connectors + margin
    hand = 1.97231 * 21 / 13.3 * .35 + .1 + 4 * .5 + 3
    assert hand == pytest.approx(r["span last span of string 3 road"]["db"], abs=.001)


def test_bypass_only_fails_at_t06(r):
    over = [n for n in range(1, 13) if r[f"bypass of T{n:02d}"]["db"] > 10]
    assert over == [6]


def test_ring_with_every_switch_as_its_own_part(r):
    """Turbine 4 of 8: 9 spans and 8 switches; add up every state with up to four failures."""
    us = ls.OWN_SWITCH
    parts = [U] * 9 + [us] * 8                            # spans 0-8, switch j sits between span j-1 and j
    all_up, lost = math.prod(1 - p for p in parts), 0.
    for n in range(1, 5):
        for down in itertools.combinations(range(17), n):
            sw = {d - 8 for d in down if d > 8}            # switches 1..8
            left = any(d < 4 for d in down) or bool(sw & {1, 2, 3})
            right = any(4 <= d < 9 for d in down) or bool(sw & {5, 6, 7, 8})
            if 4 in sw or (left and right):
                lost += all_up * math.prod(parts[d] / (1 - parts[d]) for d in down)
    assert lost * 8760 * 3600 == pytest.approx(r["own switch"]["exact"], rel=1e-4)


def test_delay_in_the_off_direction_too():
    noise = [0, 9, 0, 9, 9, 9, 9, 9, 9, 0, 9, 9, 0, 0, 0, 0, 0, 0]
    assert sc.transitions(sc.alarm_states(noise, 5, 0, 5)) == 1
    assert sc.transitions(sc.alarm_states(noise, 5, 0, 1)) == 3


def test_ten_minute_series_with_delay_both_ways():
    """A delay on the way back as well leaves two changes, with or without the band."""
    rng, t = np.random.default_rng(352), np.arange(3600)
    temp = 79. + 1.5 * np.sin(2 * np.pi * t / 1800) + rng.normal(0, .6, t.size)

    def changes(band):
        on, up, down, n = False, 0, 0, 0
        for x in temp:
            up, down = (up + 1 if x > 80 else 0), (down + 1 if x < 80 - band else 0)
            if (not on and up >= 10) or (on and down >= 10):
                on, n = not on, n + (not on)
        return n
    assert changes(0) == changes(1) == 2


def test_counter_types_over_the_life():
    kwh = 295.14e6 * 25
    assert 2 ** 31 < kwh and 2 ** 32 < kwh < 2 ** 63      # 32 bits in kWh are not enough
    assert kwh / 1000 < 2 ** 31                           # 32 bits in MWh are


def test_lab_wind_and_power_agree():
    ok, _ = ls.flow()
    by = {t: {x["t"]: x["value"] for x in ok if x["tag"] == t} for t in ls.LIMITS}
    one, seven, wind = by["PLP-WTG-01.ActivePower"], by["PLP-WTG-07.ActivePower"], by["PLP-MET-01.WindSpeed"]
    assert max(abs(one[k] - seven[k]) for k in range(300)) < .2
    assert np.mean([seven[k] - ls.power(wind[k]) for k in range(420)]) == pytest.approx(0, abs=.02)
    assert np.mean([one[k] / 1000 - ls.power(wind[k]) for k in range(560, 600)]) == pytest.approx(0, abs=.03)
    assert seven[420] / ls.power(wind[599]) > 2


def test_signs_and_serial_cycle():
    rec = dict(tag="PLP-WTG-07.ActivePower", value=3.02, t=420)
    assert ls.suspect(rec, 430) == [] and ls.suspect(rec, 431) == ["age"]
    assert ls.suspect({**rec, "value": 1255.}, 420) == ["range"]
    assert sc.polling_cycle_serial_s(1, 0, 11, 11, 0) == pytest.approx(11)


def test_outputs_are_current():
    for name in ("lessons", "exercises"):
        path = EXPECTED / f"{name}.txt"
        before = path.read_text(encoding="utf-8")
        assert before.strip()
        subprocess.run([sys.executable, "-X", "utf8", "-m", f"companion.ch35.{name}"], check=True, capture_output=True)
        assert path.read_text(encoding="utf-8") == before
