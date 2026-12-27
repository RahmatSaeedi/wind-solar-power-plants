"""Second-route checks of the Part VII studio (chapter 37)."""
import math

import numpy as np
import pytest

from companion.ch37 import lessons, studio


@pytest.fixture(scope="module")
def night():
    return studio.night()


def test_screen_and_current_by_hand():
    # 50 MW on a -10 to 120 MW range: 60/130 of 16 mA above 4 mA
    assert studio.current(50.0) == pytest.approx(4 + 16 * 60 / 130)
    assert studio.screen(50.0) == pytest.approx(-10 + 60 / 130 * 120)
    assert studio.screen(50.0, studio.HIGH) == pytest.approx(50.0)
    # the error is one thirteenth of the distance from -10 MW
    for p in (-0.4, 3.0, 60.0, 100.0):
        assert p - studio.screen(p) == pytest.approx((p + 10) / 13)
    assert studio.screen(studio.true_power(60.0)) == pytest.approx(60.0)
    assert studio.true_power(60.0) == pytest.approx(790 / 12)


def test_the_number_on_the_screen_adds_up(night):
    """The printed numbers alone give the three parts of the false shortage."""
    m = np.round(night["meter"], 2)
    s = np.round(night["shown"], 2)
    keep = [i for i in range(12) if i != studio.GAP]
    apparent = night["expected"].sum() - s[keep].sum()
    real = night["expected"].sum() - m.sum()
    line = (0.847 / 132 ** 2 * m ** 2).sum()
    scale = ((m[keep] + .847 / 132 ** 2 * m[keep] ** 2 + 10) / 13).sum()
    hour = m[studio.GAP]
    line_kept = (.847 / 132 ** 2 * m[keep] ** 2).sum()
    assert apparent - real == pytest.approx(scale + hour - line_kept, abs=.05)
    assert line == pytest.approx(1.244, rel=.04)          # the plant squares the 33 kV power


def test_night_belongs_to_the_practice_year(night):
    assert lessons.date(292) == "20 Oct"
    assert night["y"]["down"][11, night["s"]].min() == 1.0          # T12 stands all night
    assert np.delete(night["y"]["down"][:, night["s"]], 11, axis=0).max() == 0
    assert night["meter"].max() < studio.CAP                        # the cap changed nothing that night
    assert night["y"]["net"][studio.FIRST + 12] < studio.CAP        # nor before the link came back


def test_real_loss_by_a_second_simulation(night):
    """T12 is put back into the plant hour by hour with the loss formulas of
    the practice year; the result must lie near the neighbours' estimate."""
    y, s = night["y"], night["s"]
    back = y["pot_true"][s]
    unit = .007 + .050 * (back / 5.5) ** 2
    f0 = y["w_feed"][s]
    cable = .570e3 * ((y["w_term"][s] + back) ** 2 - y["w_term"][s] ** 2) / (y["exp_w"] ** 2).sum()
    f1 = f0 + back - unit - cable
    gain = (f1 - f0).sum()
    est = night["others"].sum()
    assert gain == pytest.approx(est, rel=.03)
    assert gain < est                                               # the estimate is at the terminals


def test_month_error_from_the_counter(night):
    y = night["y"]
    a = slice(24 * 292 + 17, 24 * 304)
    e, n = y["net"][a].sum() + y["line"][a].sum(), 24 * 11 + 7
    assert (e + 10 * n) / 13 == pytest.approx(844.07, abs=.1)


def test_cap_is_kept_only_by_the_larger_number():
    """A small control loop, one step a second, instead of the inverse formula."""
    for larger in (False, True):
        p = 55.0
        for _ in range(4000):
            seen = max(studio.screen(p), p) if larger else studio.screen(p)
            p = min(p + .2 * (studio.CAP - seen), 95.0)
        assert p == pytest.approx(60.0 if larger else 65.83, abs=.01)


def test_choice_by_elimination():
    """Leave out one measure at a time: every need must lose its only answer."""
    chosen = "BCDEFG"
    ans = {k[0]: v for k, v in studio.MEASURES.items()}
    assert set("".join(ans[k][1] for k in chosen)) == set(studio.NEEDS)
    for k in chosen:
        rest = set("".join(ans[j][1] for j in chosen if j != k))
        assert rest != set(studio.NEEDS)
    assert sum(ans[k][0] for k in chosen) == 31
    assert "b" not in "".join(ans[k][1] for k in "CDEFG")


def test_one_phase_missing_is_two_thirds():
    v = i = 1.0
    phases = [math.sin(t + k) * math.sin(t + k) * v * i for t in np.linspace(0, 2 * math.pi, 600, endpoint=False) for k in (0, 2 * math.pi / 3)]
    full = [math.sin(t + k) ** 2 for t in np.linspace(0, 2 * math.pi, 600, endpoint=False) for k in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    assert sum(phases) / sum(full) == pytest.approx(2 / 3)
