"""Chapter 6 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch06 import exercises as ex
from companion.ch06.feeder_small import feeder


def test_feeder_against_the_hand_value_and_physics():
    drop, fraction, loss = feeder(314.64, 180, 240, 1091)
    assert drop == pytest.approx(14.92, abs=0.005)
    assert fraction == pytest.approx(0.0137, abs=5e-5)
    assert loss == pytest.approx(4694, abs=1)
    assert feeder(0, 180, 240, 1091)[0] == 0
    assert feeder(314.64, 360, 240, 1091)[0] == pytest.approx(2 * drop)


def test_project_sheet_box_2():
    current = 20 * 13.11
    drop, fraction, loss = feeder(current, 140, 240, 1091)
    assert drop == pytest.approx(9.67, abs=0.01)
    assert loss == pytest.approx(2535, abs=2)
    assert feeder(current, 140, 185, 1091)[1] > 0.01 > fraction
    assert feeder(current / 2, 140, 240, 1091)[2] == pytest.approx(loss / 4)


def test_two_source_circuit_by_node_and_by_superposition():
    node = (10 / 2 + 5 / 3) / (1 / 2 + 1 / 3 + 1 / 4)
    one = 10 * ex.parallel(3, 4) / (2 + ex.parallel(3, 4))
    two = 5 * ex.parallel(2, 4) / (3 + ex.parallel(2, 4))
    assert node == pytest.approx(80 / 13)
    assert one + two == pytest.approx(node)


def test_conductor_temperature_closed_form_and_iteration():
    r20, alpha, rth = 1.72e-8 / 4e-6, 0.00393, 1 / (10 * math.pi * 0.006)
    q = 40**2 * r20 * (1 + alpha * 10)
    closed = 30 + q * rth / (1 - 40**2 * r20 * alpha * rth)
    t = 30.0
    for _ in range(200):
        t = 30 + 40**2 * r20 * (1 + alpha * (t - 20)) * rth
    assert t == pytest.approx(closed)
    assert closed == pytest.approx(74.3, abs=0.05)


def test_short_circuit_time_by_stepping_the_temperature():
    cv, rho, alpha, area, current = 897 * 2700, 2.82e-8, 0.00403, 240e-6, 12.33e3
    temps = np.linspace(90, 250, 20001)
    mid = (temps[1:] + temps[:-1]) / 2
    dt = cv * area**2 * np.diff(temps) / (current**2 * rho * (1 + alpha * (mid - 20)))
    assert dt.sum() == pytest.approx(3.29, abs=0.02)


def test_touch_currents_of_both_poles_add_up():
    v, rp, rm, rb = 1091, 30e3, 70e3, 1e3
    rth = ex.parallel(rp, rm)
    plus = v * rp / (rp + rm) / (rth + rb)
    minus = v * rm / (rp + rm) / (rth + rb)
    assert plus + minus == pytest.approx(v / (rth + rb))
    # node equation for the + pole, solved directly
    vp = v / rm / (1 / ex.parallel(rp, rb) + 1 / rm)
    assert vp / rb == pytest.approx(plus)


def test_exercise_answers_quoted_in_the_book():
    text = "\n".join(ex.lines())
    for piece in ("1.77e+24", "Vx 12.0 V", "145.9 mm2", "R 9.73 kohm",
                  "18 modules", "201 MWh", "area 8.13 mm2"):
        assert piece in text


def test_year_factor_uses_the_irradiance_and_no_performance_ratio():
    """The string current reaches its standard value when G does."""
    from companion.ch06 import lessons
    from plantp import datapack
    g = datapack.load_hourly()["ghi_wm2"].to_numpy()
    x = lessons.year_current()
    assert (x >= 1).sum() == (g >= 1000).sum() > 0
    # hour by hour, 240 mm2 feeder of 24 strings: R I^2 against V I
    r = 2 * 2.82e-8 * (1 + 0.00403 * 30) * 180 / 240e-6
    i = 314.64 * g / 1000
    assert (r * i**2).sum() / (1091 * i).sum() == pytest.approx(0.0087, abs=5e-5)
