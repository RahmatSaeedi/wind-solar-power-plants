"""Chapter 4 (rewrite): the numbers the lessons rest on, and limits with known answers."""
import math

import numpy as np
import pytest

from companion.ch04 import exercises as ex, lessons as le


@pytest.fixture(scope="module")
def a():
    return ex.answers()


def test_joint_without_current_stays_at_room_temperature():
    room = np.full(8760, 40.0)
    age, tops, _ = le.joint_life(30e-6, np.zeros(8760), room, years=2)
    assert age is None and max(tops) == pytest.approx(40.0)


def test_lower_resistance_lives_longer():
    current, room = np.full(8760, 700.0), np.full(8760, 45.0)
    good, bad = (le.joint_life(r, current, room)[0] or 99 for r in (20e-6, 60e-6))
    assert good > bad


def test_bar_without_current_and_feedback():
    assert le.bar_temperature(0, le.CU, 0.08, 0.01, 40) == pytest.approx(40)
    one = le.bar_temperature(500, le.CU, 0.08, 0.01, 40) - 40
    two = le.bar_temperature(1000, le.CU, 0.08, 0.01, 40) - 40
    assert two > 4 * one


def test_one_transformer_out_thin_bar_fails_others_pass(a):
    assert a["ex 2 Cu 60x5: k, rise, T"][2] > 90
    assert a["ex 2 Cu 80x10: k, rise, T"][2] < 90
    assert a["ex 2 Al 100x10: k, rise, T"][2] < 90


def test_contact_and_sampling_limits():
    assert ex.accept(0, 20, 0) == 1 and ex.accept(1, 20, 0) == 0
    assert ex.accept(0.05, 20, 0) == pytest.approx(0.95 ** 20)


def test_camera_is_right_when_emissivity_is_right():
    assert ex.camera(0.6, 0.6, 60, 25) == pytest.approx(60)
    assert ex.camera(0.2, 0.95, 80, 30) < 45


def test_adiabatic_end_temperature_closes():
    t = ex.fault_temp(12500, 240, 146, 228, 1, 90)
    assert t == pytest.approx(133, abs=1)
    assert 1 == pytest.approx(146 ** 2 * math.log((t + 228) / 318) / (12500 / 240) ** 2)


def test_betz_is_the_maximum():
    x = np.linspace(0, 0.5, 5001)
    assert (4 * x * (1 - x) ** 2).max() == pytest.approx(16 / 27)


def test_sheet(a):
    rise, limit, low, _ = a["sheet rise K, limit uohm, rise of 16 uohm at 460 and 1102"]
    assert rise == pytest.approx(18.0, abs=0.1)
    assert limit == pytest.approx(18.5, abs=0.1)
    assert low < 3


def test_two_slope_curve_meets_at_the_knee_and_is_kinder_below():
    one = 2e6 * (71 / le.KNEE) ** 3
    assert le.two_slope_life(le.KNEE) == pytest.approx(one, rel=0.01)
    assert le.two_slope_life(20.0) > 2e6 * (71 / 20) ** 3
    assert le.two_slope_life(80.0) == pytest.approx(2e6 * (71 / 80) ** 3, rel=0.01)
