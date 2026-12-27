"""Chapter 18 (rewrite): the printed numbers, checked by a second route."""
import math

import numpy as np
import pytest

from companion.ch18 import exercises as ex
from companion.ch18 import lessons as le
from companion.ch18.common import EXPECTED


@pytest.fixture(scope="module")
def out():
    rows = {}
    for line in (EXPECTED / "lessons.txt").read_text(encoding="utf-8").splitlines():
        key, _, rest = line.partition(": ")
        rows[key] = dict(x.split("=", 1) for x in rest.split(", ") if "=" in x)
    return rows


def num(out, key, name):
    return float(out[key][name])


def test_yearly_factor_by_discounting():
    pv = sum(1.07 ** -k for k in range(1, 26))
    assert 1 / pv + .02 == pytest.approx(.1058, abs=5e-5)
    assert le.YEARLY == pytest.approx(1 / pv + .02)


def test_chain_efficiencies():
    assert .983 * .98 * .9 * .98 == pytest.approx(.850, abs=5e-4)
    assert .99 * .9 * .99 * .983 == pytest.approx(.867, abs=5e-4)


def test_transformer_loss_hour_by_hour():
    """Slide a half-year outage over the whole year instead of using the mean."""
    p = np.concatenate([le.export()] * 2)
    lost = [np.clip(p[s:s + 4380] - 57.14, 0, None).sum() for s in range(0, 8760, 73)]
    assert np.mean(lost) == pytest.approx(11_160, rel=.01)
    whole = [p[s:s + 4380].sum() for s in range(0, 8760, 73)]
    assert np.mean(whole) == pytest.approx(147_900, rel=.01)
    assert (le.export() > 57.14).sum() == 1850
    assert le.unserved(le.export(), 57.14, .02, 4380) == pytest.approx(223, abs=.5)
    assert le.unserved(le.export(), 0, .01, 4380) == pytest.approx(1479, abs=.5)


def test_string_loss_section_by_section_each_hour():
    from companion.ch14 import sources as s14
    from companion.ch18 import examples_h as eh
    xy, chains, _ = le.strings()
    p = le.year()["w_av"] / 12
    total = 0.0
    for c in chains:
        for k, km in enumerate(eh._sections(xy, s14.SITE_SUB, c)):
            r = (.064, .0997, .160, .160)[k]
            amp = p * (4 - k) * 1e6 / (math.sqrt(3) * 33e3 * .95)
            total += float((3 * r * km * amp ** 2).sum()) / 1e6
    assert total == pytest.approx(571, abs=1.5)


def test_spares_by_simulation():
    rng = np.random.default_rng(18)
    gaps = rng.exponential(52 / 5, size=(200_000, 12)).cumsum(axis=1)   # weeks
    n = (gaps < 8).sum(axis=1)
    assert (n <= 1).mean() == pytest.approx(.82, abs=.005)
    assert (n <= 2).mean() == pytest.approx(.957, abs=.005)


def test_tank_day_by_day():
    use = le.water_use(le.cleanings(.04))
    days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    need = np.repeat(sum(use.values()) / days, days)
    supply = np.repeat(le.SPRING / days, days)
    def short(size):
        stock, miss = size, 0.0
        for s, n in zip(supply, need):
            stock = min(stock + s, size) - n
            miss += max(-stock, 0)
            stock = max(stock, 0)
        return miss
    assert short(1600) == 0
    assert short(1450) > 0


def test_four_choices_add_up(out):
    keys = [f"A2-A1 {k}" for k in ("collector", "line", "transformer", "coupling")]
    mwh = [num(out, k, "mwh") for k in keys]
    net = [num(out, k, "net") for k in keys]
    assert [round(x) for x in mwh] == [114, 394, -1256, 689]
    assert sum(mwh) == pytest.approx(-59, abs=.6)
    assert [round(x) for x in net] == [-41, -144, -14, 146]
    assert sum(net) == pytest.approx(-54, abs=.5)
    assert sum(x for x in mwh if x > 0) == pytest.approx(1197, abs=1)


def test_bus_halves(out):
    pf = .916                                  # chapter 7, at the 33 kV bus
    assert 60 / pf > 63 > 55 / pf
    assert num(out, "bus by kind", "A_hours") == 1048
    assert num(out, "bus mixed", "A_hours") == num(out, "bus mixed", "B_hours") == 0


def test_cables_in_the_trench():
    assert ex.amp(20) > 410 * .675 > ex.amp(15)
    assert ex.amp(25) > 660 * .675 > ex.amp(20)
    own = [n * 5e6 / (math.sqrt(3) * 33e3 * .898) for n in (4, 3, 2, 1)]
    assert own[1] > 410 * .675                 # 240 mm2 fails in the three-unit section
    for amp, cat in zip(own, (660, 520, 410, 410)):
        assert amp < cat * .675


def test_ring_is_held_by_the_six_unit_section():
    one = ex.amp(5)
    limits = [660 * .675, 520 * .675, 410 * .675, 410 * .675]
    share = [lim / (n * one) for lim, n in zip(limits, (8, 7, 6, 5))]
    assert min(share) == share[2] == pytest.approx(.50, abs=.005)


def test_reactive_margin_gone_at_low_voltage():
    p1 = 100 / 22
    assert 22 * math.sqrt(5.5 ** 2 - p1 ** 2) > 48.9 > 22 * math.sqrt((.9 * 5.5) ** 2 - p1 ** 2)


def test_island_diesel():
    assert 80 / .9 * 1.25 < 125
    assert le.dip(120, 125) == pytest.approx(16.1, abs=.05) and le.dip(120, 125) > 15
    assert le.dip(77.4, 125) == pytest.approx(11.0, abs=.05)
    assert .4 * 10 * .93 / .143 > 24 > .4 * 10 * .93 / .223


def test_auxiliary_transformers(out):
    assert num(out, "auxiliary panel", "kva") < 250
    assert 250 < num(out, "auxiliary base plant", "kva") < 400
    assert num(out, "auxiliary battery, one of two", "kva") == pytest.approx(222, abs=.5)
    assert num(out, "island block", "mean125") == pytest.approx(80)


def test_tower_falls_on_both_lines(out):
    assert .0424 * .1 * 168 * 33.77 == pytest.approx(num(out, "line events", "towers"), abs=.2)


def test_consultant_scores():
    w = [x[0] for x in le.CRITERIA.values()]
    a, b = (4, 4, 3, 4, 4, 5, 4), (5, 2, 3, 3, 4, 5, 4)
    assert (sum(x * y for x, y in zip(w, a)), sum(x * y for x, y in zip(w, b))) == (395, 370)
    ra, rb = (395 - 100) / 75, (370 - 125) / 75
    assert 4 * .4 + .6 * ra == pytest.approx(5 * .4 + .6 * rb)


def test_flow_balance(out):
    f = {k: float(v) for k, v in out["flows"].items()}
    left = f["mv"] - f["el_loss"] - f["aux"] - f["curtailed"] - f["outage"]
    assert left == pytest.approx(f["net"], abs=.01)


def test_matrix_is_dominated():
    rows = le.CRITERIA.values()
    assert all(a >= b for _, a, b in rows) and sum(w for w, _, _ in rows) == 100
    assert sum(w * a for w, a, _ in rows) == 425
    assert sum(w * b for w, _, b in rows) == 265
    money, a, b = le.CRITERIA["yearly money"]
    w = .643                                   # self-test: compact plan scores 5 on money
    rest = [(x, y, z) for k, (x, y, z) in le.CRITERIA.items() if k != "yearly money"]
    ra, rb = (sum(x * v[i] for v in rest for x in [v[0]]) / 75 for i in (1, 2))
    assert w * 4 + (1 - w) * ra == pytest.approx(w * 5 + (1 - w) * rb, abs=.005)


def test_exercise_answers():
    exact, bound = ex.string([2.0, .7, .7])
    assert (exact, bound) == pytest.approx((87.5, 124.5), abs=.1)
    assert 133.3 + 317.6 == pytest.approx(451, abs=.1)
    assert 5 * 60 + 15 * .12 * 92 == pytest.approx(466, abs=.5)
    assert 600 / .75 + 657 == pytest.approx(1457)
    assert 250 / (900 / 1.07 ** 4) == pytest.approx(.36, abs=.005)
