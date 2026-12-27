"""Chapter 25 (rewrite): the printed numbers, checked by a second route.

The last two tests only say that the outputs are current and stand in the text."""
import cmath
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch25 import exercises as ex
from companion.ch25.common import EXPECTED

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def out():
    rows = {}
    for line in (EXPECTED / "lessons.txt").read_text(encoding="utf-8").splitlines():
        key, _, rest = line.partition(": ")
        rows[key] = dict(x.split("=", 1) for x in rest.split(", ") if "=" in x)
    return rows


def num(out, key, name):
    return float(out[key][name])


def test_regulation_with_complex_numbers(out):
    r, x = 290 / 63000, math.sqrt(.12 ** 2 - (290 / 63000) ** 2)
    phi = math.acos(.95)
    v = abs(1 + cmath.rect(1, -phi) * complex(r, x))
    assert 100 * (v - 1) == pytest.approx(num(out, "regulation 0.95", "pct"), abs=.05)


def test_fault_in_ohms(out):
    z = 33 ** 2 / 1000 + .12 * 33 ** 2 / 63
    assert 33 / math.sqrt(3) / z == pytest.approx(
        num(out, "impedance 12", "split_1000"), rel=1e-3)


def test_best_load_by_search(out):
    k = np.linspace(.05, 1.2, 20000)
    eta = k * 63000 * .95 / (k * 63000 * .95 + 42 + 290 * k ** 2)
    assert k[eta.argmax()] == pytest.approx(num(out, "best load", "k"), abs=1e-3)


@pytest.fixture(scope="module")
def series():
    """Hourly MW of model 15.1: wind, PV and export at the connection."""
    from companion.ch18 import lessons as l18
    y = l18.year()
    return np.asarray(y["w_av"]), np.asarray(y["pv_av"]), np.asarray(l18.export())


def test_one_unit_out_and_pool_from_the_hourly_series(out, series):
    lost = np.clip(series[2] - num(out, "one out", "mw"), 0, None).sum() / 8760
    assert lost == pytest.approx(num(out, "one out", "above"), rel=.01)
    six, short = lost * 4380 * .07, lost * 720 * .07       # thousand u
    pool = 1050 + short
    assert .02 * (900 + six - pool) == pytest.approx(
        num(out, "pool range", "all_repair"), abs=.15)
    assert .02 * (1700 + 2 * six - pool) == pytest.approx(
        num(out, "pool range", "all_lost"), abs=.3)


def ohm_loss(mw, kv, pk_kw, s_mva):
    """kW lost in a winding of R ohm: 3 I^2 R, with R from the load-loss test."""
    rated = s_mva * 1e6 / (math.sqrt(3) * kv * 1e3)
    r = pk_kw * 1e3 / (3 * rated ** 2)
    amp = mw * 1e6 / (math.sqrt(3) * kv * 1e3)
    return 3 * amp ** 2 * r / 1e3


def test_losses_of_one_hour_by_hand():
    # wind 48 MW and PV 30 MW: half A carries 41 MW and half B 37 MW
    a, b = 48 * 2 / 3 + 30 * .3, 48 / 3 + 30 * .7
    assert (a, b) == (41, 37)
    by_hand = 290 * (41 / 63) ** 2 + 290 * (37 / 63) ** 2
    assert ohm_loss(a, 33, 290, 63) + ohm_loss(b, 33, 290, 63) == pytest.approx(by_hand)


def test_yearly_losses_in_amperes_and_ohms(out, series):
    w, pv, _ = series
    main = (ohm_loss(2 / 3 * w + .3 * pv, 33, 290, 63)
            + ohm_loss(w / 3 + .7 * pv, 33, 290, 63)).sum() / 1e3
    wind = 12 * ohm_loss(w / 12, .69, 50, 5.5).sum() / 1e3
    sun = 10 * ohm_loss(pv / 10, .6, 45, 5.5).sum() / 1e3
    idle = (2 * 42 + 12 * 7 + 10 * 4.5) * 8.76
    for name, value in (("main", main), ("wind", wind), ("pv", sun)):
        assert value == pytest.approx(num(out, "loss year load q0", name), rel=1e-4)
    assert idle + main + wind + sun == pytest.approx(
        num(out, "loss year", "transformers"), rel=1e-4)


def test_hot_day_keeps_the_energy_balance():
    from companion.ch25 import lessons as le
    load = le.solar(.35, 1.0)
    rows = le.day(load, step=1.0)
    stored = np.mean([oil - air for _, _, air, oil, _ in rows])
    supplied = np.mean([52 * ((1 + 6 * k * k) / 7) ** .8 for _, k, *_ in rows])
    assert stored == pytest.approx(supplied, abs=.05)      # K, over a whole cycle
    rough = max(r[4] for r in le.day(load))
    assert max(r[4] for r in rows) == pytest.approx(rough, abs=.6)
    steady = le.day(lambda t: 1.0)
    assert steady[-1][3] - steady[-1][2] == pytest.approx(52, abs=.05)


def test_tap_case_in_kilovolts_and_ohms(out):
    ratio = 132 * (1 - .0625) / 33
    r = 290 / 63e3
    z = complex(r, math.sqrt(.12 ** 2 - r * r)) * 33 ** 2 / 126
    v_grid = .9 * 132 / math.sqrt(3)                       # kV, line to neutral
    i_lv = complex(100, -32.9) / (3 * v_grid) * ratio      # kA
    v = v_grid / ratio + i_lv * z
    assert abs(v) * math.sqrt(3) / 33 == pytest.approx(
        num(out, "tap low, full, giving Q", "v33"), rel=2e-3)
    assert (3 * v * i_lv.conjugate()).imag == pytest.approx(
        num(out, "tap low, full, giving Q", "q33"), rel=5e-3)


def test_site_rating_returns_the_same_hot_spot(out):
    def hot(k, air):
        return air + 52 * ((1 + 6 * k * k) / 7) ** .8 + 26 * k ** 1.6
    k = num(out, "main unit 45 C and altitude", "mva") / 63
    assert hot(k, 46) == pytest.approx(hot(1, 40), abs=.02)
    assert hot(1, 40) == pytest.approx(118)


def test_units_at_low_voltage(out):
    q = 22 * math.sqrt(4.95 ** 2 - (100 / 22) ** 2)
    assert q == pytest.approx(num(out, "unit reactive at 0.9", "mvar"), rel=1e-4)


def test_three_point_method_on_an_exact_exponential():
    for tau in (1.5, 3.0):
        a, b = (60 * (1 - math.exp(-t / tau)) for t in (3, 6))
        assert ex.final_rise(a, b) == pytest.approx(60)


def test_reference_loss_and_gas_return_to_start():
    assert ex.ref_loss(155, 72, 75) == pytest.approx(227)
    assert ex.gas(ex.gas(.25, 30, 10), 10, 30) == pytest.approx(.25)


def test_exercise_file_is_current(capsys):
    before = ex.OUT.read_text(encoding="utf-8")
    ex.main()
    assert ex.OUT.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("name, numbers", [
    ("a-field", ["6.0 kA", "43", "0.0046"]),
    ("b-heat", ["4,193", "5.61 GWh"]),
    ("f-care", ["223", "1,681", "57 MW", "1,178"]),
    ("d-proof", ["246.7", "61.5", "0.167"]),
    ("h-yard", ["1,691 A", "3,674", "3,206"]),
])
def test_numbers_stand_in_the_text(name, numbers):
    text = (ROOT / f"chapters/25/_25-{name}.qmd").read_text(encoding="utf-8")
    for n in numbers:
        assert re.search(re.escape(n), text), n
