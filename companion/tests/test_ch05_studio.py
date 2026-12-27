"""Numbers of the Part I design studio."""
import pytest

from companion.ch05 import studio as s


def test_hand_numbers():
    above = 97 * 2.5 + 53 * 7.3 + 51 * 12.2 + 12 * 17.1
    assert above == pytest.approx(1454, abs=6)
    gain, year, wait = s.compare(273.52, 1454)
    assert (round(gain), round(year), round(wait)) == (1186, 413, 1313)
    assert s.value(273.52) == pytest.approx(6310, abs=5)


def test_second_route_and_mixed_models():
    direct = s.value(273.52 - 1.454) - (s.value(273.52) / 1.07 - s.SHARE)
    gain, _, wait = s.compare(273.52, 1454)
    assert direct == pytest.approx(wait - gain, abs=1)
    assert s.compare(273.52, 2363)[0] > s.compare(273.52, 2363)[2]      # the mixed sheet turns the answer round
    assert s.compare(289.84, 2363)[0] < s.compare(289.84, 2363)[2]


def test_float_of_five_months():
    left = s.value(273.52) * (1 - 1.07 ** (-7 / 12))
    assert left == pytest.approx(244, abs=1)
    assert s.compare(273.52, 1454)[0] - (left + s.SHARE) == pytest.approx(42, abs=2)
