"""The listings of chapter 5 and the numbers its lessons quote."""
import math
import random

import pytest

from companion.ch05 import lessons as l, snippets as s
from plantp import datapack


def test_first_and_state(capsys):
    import runpy
    from pathlib import Path
    runpy.run_path(str(Path(s.__file__).with_name("first.py")))
    assert capsys.readouterr().out == "annual energy: 192.4 GWh\n"
    got = [s.turbine_state(v) for v in (2.9, 3, 12.99, 13, 25, 25.01)]
    assert got == ["off", "on the curve", "on the curve", "rated", "rated", "off"]


def test_loop_and_factor():
    assert s.day_energy([2, 6, 4], 1) == 12
    assert s.day_energy([2, 6, 4], 0.25) == 3
    s.test_known_answers()
    for bad in ((1, 0), (1, 5, 0), (-1, 5)):
        with pytest.raises(ValueError):
            s.capacity_factor(*bad)


def test_flags_and_reader(tmp_path):
    assert s.count_flags([{"flag": 0}, {"flag": 9}, {"flag": 0}]) == {0: 2, 9: 1}
    p = tmp_path / "speeds.csv"
    p.write_text('hour,ws_ms\n0,8.4\n1,"8,4"\n1,8,4\n2,-3\n\n3,120\n4,\n5,nan\n6,7.1\n7\n', encoding="utf-8-sig")
    good, bad = s.read_speeds(p)
    assert good == [8.4, 7.1] and [n for n, _ in bad] == [3, 4, 5, 6, 7, 8, 9, 11]


def test_model_and_balance():
    assert s.f(60, 1947.2) == pytest.approx(s.pv_energy_gwh(60, 1947.2))
    assert s.pv_energy_gwh(60, 1947.2) == pytest.approx(97.32, abs=0.01)
    rng = random.Random(1)
    g = [rng.uniform(0, 110) for _ in range(1000)]
    s.check_balance(g, *s.limit_export(g, 100))
    with pytest.raises(AssertionError):
        s.check_balance([110], [110], [0])
    with pytest.raises(AssertionError):
        s.check_balance([80, 90], [80], [0])


def test_mean_day_peaks():
    h = datapack.load_hourly()
    assert s.mean_day(h, "ghi_wm2").idxmax() == 11
    assert s.mean_day(h, "ws_100m_ms").idxmax() == 2


def test_puzzle_steps():
    steps, (t0, p0, t1, p1, n) = l.two_answers()
    assert n == 428
    assert [round(x[1]) for x in steps] == [1787, 1704, 1716, 1707, 1705, 1718]
    assert (-9999 - t1) / n == pytest.approx(t0 - t1, abs=1e-9)


def test_second_order_and_missing():
    assert (4 ** 3 + 10 ** 3) / 2 == 7 ** 3 + 3 * 7 * 3 ** 2
    ghi, gap = l.missing()
    f, seen, lost = gap.mean(), ghi[~gap].mean(), ghi[gap].mean()
    assert seen - ghi.mean() == pytest.approx(f * (seen - lost))


def test_money():
    cf, npv = l.cash()
    assert cf["dscr"][1] == pytest.approx(1.339, abs=0.001)
    assert cf["dscr"][15] == pytest.approx(1.226, abs=0.001)
    assert npv / 1e6 == pytest.approx(6.07, abs=0.01)


def test_battery_threshold():
    assert 90 - 40 / 0.86 == pytest.approx(43.49, abs=0.01)
    assert 20 * math.sqrt(0.86) == pytest.approx(18.55, abs=0.01)


def test_tower_and_feeders():
    """The text's hand route for the base spring, and the loss of two feeder groups."""
    assert l.hand(0.2151, 0.208, 351e3) / 1e9 == pytest.approx(92.8, abs=1.0)
    _, pv, wind = l.hourly()
    r = l.c3_feeder_r()
    both = l.losses(pv, r, n=3)[0].sum() + l.losses(wind, r, n=3)[0].sum()
    assert both == pytest.approx(2044, abs=2)
    assert l.losses(pv + wind, r)[0].sum() < both
