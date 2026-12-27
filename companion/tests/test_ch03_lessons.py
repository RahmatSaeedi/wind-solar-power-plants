"""Chapter 3 (rewrite): the numbers the lessons rest on."""
import math

import numpy as np
import pytest

from companion.ch03 import exercises as ex, lessons as le
from plantp import datapack


@pytest.fixture(scope="module")
def current():
    _, _, p = le.plant_power(datapack.load_hourly())
    return le.feeder_current(p)


def test_the_summer_day_is_safe_and_the_year_is_not(current):
    _, _, p = le.plant_power(datapack.load_hourly("day_summer"))
    assert le.feeder_current(p).max() > le.I_RATED
    assert le.warm_up(le.feeder_current(p)).max() < le.RISE
    assert le.warm_up(current).max() > 2 * le.RISE


def test_warm_up_step_reaches_63_percent_after_one_time_constant():
    y = le.warm_up(np.full(30, le.I_RATED))
    assert y[2] == pytest.approx(40 * (1 - math.exp(-1)))
    assert y[-1] == pytest.approx(40, rel=1e-3)
    assert le.warm_up(np.zeros(3), y0=10).max() < 10


def test_mean_of_squares_exceeds_square_of_mean(current):
    assert le.feeder_loss_mw(current).mean() > le.feeder_loss_mw(current.mean())


def test_only_the_thick_cable_or_six_feeders_pass(current):
    def top(section, feeders):
        return le.warm_up(current * 3 / feeders, rated=le.CABLES[section][2] * le.IN_PLACE).max()
    assert top(240, 3) > 40 and top(400, 3) > 40
    assert top(630, 3) < 40 and top(240, 6) < 40


def test_a_lower_limit_cuts_peaks_not_hours(current):
    _, _, p = le.plant_power(datapack.load_hourly())
    capped = le.feeder_current(np.minimum(p, 80))
    assert (capped > le.I_RATED).sum() == (current > le.I_RATED).sum()


def test_exercise_answers():
    a = ex.answers()
    assert a["three unknowns"] == [2, 3, -1]
    assert ex.bayes(0.02, 0.9, 0.05) == pytest.approx(18 / 67)
    assert ex.above(0) == 0.5
    assert a["2 of 3"] == pytest.approx(0.972)


def test_the_first_drawing_fails_and_630_passes_in_the_soil_model(current):
    def top(section, feeders, factor):
        return le.soil_rise(current * 3 / feeders, le.CABLES[section][2] * factor)[1].max()
    for factor in (0.90, 0.675):
        assert top(240, 3, factor) > 40
        assert top(630, 3, factor) < 40 and top(240, 6, factor) < 40
    assert top(400, 3, 0.90) < 40 < top(400, 3, 0.675)


def test_soil_model_ends_at_the_rated_rise():
    share, rise = le.soil_rise(np.full(8760, le.I_RATED), le.I_RATED)
    assert (np.diff(share) > 0).all() and 0.97 < share[-1] < 1
    assert rise[-1] == pytest.approx(40, rel=0.03)


def test_the_loss_constant_of_the_text(current):
    k = 3 * 33.63 * le.LENGTH * float((current ** 2).mean()) * 8760 * le.PRICE * 11.65 / 1e9
    assert k == pytest.approx(221_200, rel=0.002)
    assert math.sqrt(k / (le.LENGTH * 0.1795)) == pytest.approx(496, abs=2)


def test_transformer_eigenvalues_give_minutes_and_hours():
    lam = np.sort(np.linalg.eigvals(np.array([[-0.003333, 0.003333], [0.0000667, -0.000159]])))
    assert -1 / lam[0] / 60 == pytest.approx(4.9, abs=0.05)
    assert -1 / lam[1] / 3600 == pytest.approx(3.1, abs=0.05)
