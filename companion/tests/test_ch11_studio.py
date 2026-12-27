"""Numbers of the Part II design studio."""
import numpy as np
import pytest

from companion.ch11 import studio as s
from plantp import wind as w


@pytest.fixture(scope="module")
def winds():
    return s.farm_pack(), s.farm_pack(162.0, 106.0)


def test_generator_and_block_by_hand():
    same, new = s.generator(100.4), s.generator(108.4)
    assert same["torque"] == pytest.approx(46.6, abs=0.1) and same["amp"] > 4518 * 1.05
    assert new["torque"] == pytest.approx(43.1, abs=0.1) and new["rpm"] == pytest.approx(1155, abs=3)
    b = s.block(25)
    assert (round(b["mwp"], 2), round(b["ratio"], 2), round(b["fault"])) == (7.15, 1.43, 6710)
    assert s.block(21)["fault"] == pytest.approx(5592, abs=1)


def test_wake_of_all_hours_equals_the_chapter_model():
    _, wd, xy = s.wind_year()
    v = np.array([6.0, 9.0, 12.0])
    ct = np.array([0.85, 0.80, 0.45])
    fast = s.waked(xy, v, wd[:3], ct, 150.0)
    for k in range(3):
        assert fast[k] == pytest.approx(w.farm_speeds(xy, v[k], float(wd[k]), ct[k], 150.0), rel=1e-9)


def test_answer_within_the_budget(winds):
    rotors, modules = s.gains(*winds)
    assert (round(rotors, 2), round(modules, 2)) == (15.45, 13.57)
    assert s.turning_price(modules, rotors / 9) == pytest.approx(633, abs=1)
    gain, n, k, cost = s.best_buy(*winds)[0]                  # every whole purchase tried
    assert (n, k, cost) == (7, 9, 4975) and gain == pytest.approx(15.69, abs=0.01)
    assert gain - rotors == pytest.approx(0.24, abs=0.01)


def test_hand_route_of_the_reader(winds):
    raw = (111.66 + 0.53) / 21
    four = (4 * raw - (7.560 - 0.529)) * 0.98 - (0.711 - 0.322)
    nine = (209.34 - 188.16) * 0.98 * 9 / 12 - (0.442 - 0.322)
    rotors, modules = s.gains(*winds)
    assert four == pytest.approx(modules, abs=0.12) and nine == pytest.approx(rotors, abs=0.02)


def test_the_check_can_fail(winds):
    b0 = s.farm_blade()
    modules = s.gains(b0, b0)[1]
    calm = s.gains(b0, s.farm_blade(81.0, 106.0, 0.0))[0]
    book = s.gains(b0, s.farm_blade(81.0, 106.0, 0.2))[0]
    assert calm < modules < book                              # no shear turns the answer round
    turn = s.turn((0.0, 0.2), [calm, book], modules)
    assert s.shear(6.27, 6.48, 60, 80) < turn < s.shear(6.27, 7.07, 60, 100)
    low = s.nine_blocks(b0, s.farm_blade(81.0, 106.0, s.shear(6.27, 6.48, 60, 80)))
    assert low > modules                                      # the proposal holds with both pairs
