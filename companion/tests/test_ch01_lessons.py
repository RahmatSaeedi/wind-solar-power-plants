"""Chapter 1 (rewrite): the numbers printed in the lessons, checked by other routes."""
import numpy as np
import pytest

from companion.ch01 import lessons as le


@pytest.fixture(scope="module")
def year():
    return le.series()


def test_energy_and_ratings(year):
    pv, wind, _ = year
    assert len(pv) == le.HOURS
    assert pv.max() <= 50 + 1e-9 and wind.max() <= 60
    assert pv.sum() / 1000 == pytest.approx(97.3, abs=0.05)
    assert wind.sum() / 1000 == pytest.approx(192.5, abs=0.05)


def test_curtailment_grows_as_the_limit_falls(year):
    pv, wind, _ = year
    e = [le.curtailed(pv + wind, lim)[0] for lim in (100, 90, 80)]
    assert e == pytest.approx([13.8, 507.3, 2362.9], abs=0.05)
    assert e[2] - e[1] > e[1] - e[0]          # faster than a straight line


def test_network_float_is_the_delay_that_costs_nothing():
    base = le.network()
    assert base.project_duration == 29
    assert base.total_float["D"] == 8
    assert le.network(D=16).project_duration == 29
    assert le.network(D=17).project_duration == 30
    assert le.network(C=18).critical_path == ["A", "C", "H", "I"] or \
        tuple(le.network(C=18).critical_path) == ("A", "C", "H", "I")


def test_income_two_tariffs(year):
    pv, wind, hour = year
    total = pv + wind
    share = np.divide(pv, total, out=np.zeros_like(pv), where=total > 0)
    r = le.income(np.minimum(total, 100), share, hour)
    assert r["mean_price"] == pytest.approx((4 * 126 + 20 * 56) / 24)
    assert r["tou"] < r["flat"]
    assert r["pv"] < r["wind"]


def test_daily_cycle_by_hand():
    bought, sold, day, _ = le.daily_cycle()
    assert sold / bought == pytest.approx(0.86)
    assert day == pytest.approx(29.68 * 126 - 34.51 * 56, abs=2)


def test_shuffling_keeps_the_energy_but_not_the_timing(year):
    pv, wind, _ = year
    low, cut, cmin, cmax = le.shuffled(pv, wind, runs=50)
    real_low = int((pv + wind < 10).sum())
    assert real_low < low < 0.45 * int((pv < 10).sum())
    assert cmin < cut < cmax


def test_exercise_answers():
    """Answers printed in the exercises, by a second route where there is one."""
    from companion.ch01 import exercises as ex
    net = {"P": (2, []), "Q": (5, ["P"]), "R": (3, ["P"]), "S": (4, ["Q", "R"]),
           "T": (6, ["R"])}
    assert max(ex.finish(net).values()) == 11
    assert max(ex.finish({**net, "Q": (3, ["P"])}).values()) == 11   # the tie holds
    charge, deliver, gain = ex.cycle(32, 0.86, 56, 56 / 0.86)
    assert abs(gain) < 1e-9 and abs(deliver / charge - 0.86) < 1e-12


def test_battery_fillings_and_equal_rating(year):
    from companion.ch01 import review_check as rc
    pv, wind, _ = year
    total = pv + wind
    surplus = le.curtailed(total, 80)[0]
    assert rc.fillings(total, 100) == pytest.approx(13.8 / 34.5, abs=0.01)
    assert 40 < rc.fillings(total, 80) < surplus / 34.5 < 69
    assert (wind * 110 / 60).sum() / 1000 == pytest.approx(353, abs=0.5)
    assert le.curtailed(wind * 110 / 60, 80)[0] > 5 * surplus
