"""Chapter 14 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch14 import exercises as ex, lessons as ls, lessons2 as l2, sources as src
from plantp import siting as st

ROOT = Path(__file__).resolve().parents[2]
ALL = "\n".join(p.read_text(encoding="utf-8")
                for p in sorted((ROOT / "chapters" / "14").glob("_14-*.qmd")))
SAVED = (ROOT / "companion" / "ch14" / "expected" / "lessons.txt").read_text(encoding="utf-8")
SAVED2 = (ROOT / "companion" / "ch14" / "expected" / "lessons2.txt").read_text(encoding="utf-8")


def printed(*items):
    for item in items:
        assert item in ALL, item


def test_energy_of_the_layouts_and_of_the_project_sheet():
    base = ls.lay()["W2b"]
    alone, flat = ls.farm(base)
    assert alone == pytest.approx(205.7, abs=0.1)
    assert flat == pytest.approx(197.44, abs=0.02)
    rest = np.delete(base, 5, axis=0)
    assert ls.farm(rest)[1] == pytest.approx(182.6, abs=0.05)
    for name, e in (("P1", 199.7), ("P2", 197.5), ("P3", 199.7)):
        cand = next(p for k, p in ls.CANDS.items() if name in k)
        assert ls.farm(np.vstack([rest, cand]))[1] == pytest.approx(e, abs=0.06)
    printed("[236.9]", "[193.1]", "[196.9]", "[197.4]", "[182.6]", "[199.7]", "[197.5]", "[−14.8]")


def test_noise_is_the_sum_of_single_turbines():
    base = ls.lay()["W2b"]
    one = [ex.level(math.dist(p, ls.CAMP)) for p in base]
    assert ex.total(*one) == pytest.approx(ls.noise(base, ls.CAMP), abs=1e-6)
    assert ls.noise(base, ls.CAMP) == pytest.approx(41.4, abs=0.05)
    assert ls.noise(base, ls.FARM_A) == pytest.approx(40.1, abs=0.05)
    assert ex.level(800) == pytest.approx(38.3, abs=0.05)
    assert ex.total(38.2, 40.1) == pytest.approx(42.2, abs=0.1)
    printed("[41.4]", "[40.1 dB(A)]", "[43.1 dB(A)]", "[42.2]")


def test_sheet_distances_from_the_printed_coordinates():
    camp, t06 = (3200, 4900), (3600, 4500)
    assert math.dist(camp, t06) == pytest.approx(566, abs=0.5)
    assert math.dist(camp, (3600, 3900)) == pytest.approx(1077, abs=0.5)
    farm_a, grave, spring = (5600, 2200), (6000, 4800), (5600, 5400)
    want = {(3600, 900): (4579, 4924), (4800, 2100): (2955, 3396), (4800, 6300): (1921, 1204)}
    for p, (g, s) in want.items():
        assert math.dist(p, grave) == pytest.approx(g, abs=0.6)
        assert math.dist(p, spring) == pytest.approx(s, abs=0.6)
        printed(f"[{g:,}]", f"[{s:,}]")
    assert math.dist((4800, 2100), farm_a) == pytest.approx(806, abs=0.5)


def test_matrix_scores_and_the_tie():
    scale = ((180, 240), (20, 10), (12, 8), (45, 35), (30, 0), (5, 0))
    w = np.array([.30, .10, .10, .15, .15, .20])
    data = {"W1": (236.9, 18.21, 9.54, 39.9, 36.6, 0), "W2": (193.1, 12.63, 9.90, 47.3, 111.9, 4.4),
            "W2b": (196.9, 13.26, 9.90, 41.4, 0, 3.1)}
    s = {k: np.array([ex.score(v, *r) for v, r in zip(row, scale)]) for k, row in data.items()}
    # the inputs above are the rounded ones of the printed table; the program gives 6.41, 2.14, 4.83
    for k, total in (("W1", 6.41), ("W2", 2.14), ("W2b", 4.83)):
        assert w @ s[k] == pytest.approx(total, abs=0.03)
        assert f"total {total}" in SAVED

    def gap(we):
        ww = np.r_[we, w[1:] * (1 - we) / 0.7]
        return ww @ (s["W1"] - s["W2b"])
    lo, hi = 0.0, 0.3
    assert gap(lo) < 0 < gap(hi)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if gap(mid) < 0 else (lo, mid)
    assert lo == pytest.approx(0.083, abs=0.005) and "tie: 0.083" in SAVED
    assert np.sum(s["W2b"] > s["W2"]) == 4
    assert 0.5 * s["W1"][0] + (w @ s["W1"] - .3 * s["W1"][0]) * .5 / .7 == pytest.approx(7.3, abs=0.05)


def test_small_raster_by_program_and_by_hand():
    # rows from south to north, as in the figure
    cost = np.array([[1, 1, 1, 1], [1, 4, 4, 1], [1, 9, 1, 1]], float)
    path, c = st.least_cost_path(cost, (1, 0), (1, 3), 1.0)
    assert c == pytest.approx(2 * math.sqrt(2) + 1)
    assert 2.5 + 4 + 2.5 == 9.0
    printed("=9.0", "=3.8")


def test_corridor_and_station_arithmetic():
    assert 0.05 * 7061 == pytest.approx(353, abs=0.1)
    for a, b, c, tot in ((13.3, 4.0, 7.0, 28.5), (12.8, 2.6, 6.7, 26.2), (15.2, 0.7, 5.9, 25.4)):
        assert a + b + 1.6 * c == pytest.approx(tot, abs=0.15)
    assert math.dist((6.5, 3.5), (12.7, 3.0)) == pytest.approx(6.22, abs=0.005)


def test_pitch_puts_the_ray_on_the_next_foot():
    le, be, ta = 4.556, math.radians(25), 0.2652
    for s, d in ((0.0, 11.39), (0.05, 14.0), (0.04, 13.4), (-0.08, 8.75)):
        p = ex.pitch(s)
        assert p == pytest.approx(d, abs=0.04)
        top = le * math.sin(be)
        assert top - ta * (p - le * math.cos(be)) == pytest.approx(-s * p, abs=0.002)


def test_house_not_built_yet():
    r = math.hypot(800, 100)
    assert r == pytest.approx(806, abs=0.5)
    base = ls.lay()["W2b"]
    house = (2800.0, 2700.0)
    assert ls.noise(np.delete(base, 2, axis=0), house) == pytest.approx(41.4, abs=0.05)
    assert ls.noise(base, house) == pytest.approx(43.1, abs=0.05)


def test_saved_outputs_carry_the_printed_people_numbers():
    grazing = [p for k, p in src.TENURE.items() if "graz" in k.lower() or "custom" in k.lower()]
    assert grazing and st.polygon_area(grazing[0]) / 1e4 == pytest.approx(780, abs=1)
    assert "7.06" in SAVED and "E2 PV block closed 5 %: 594 ha" in SAVED2
    printed("[594 ha]", "[780 ha]", "[24 %]", "[65 %]", "[0.4 %]")


def test_saved_outputs_carry_the_second_round_numbers():
    for line in ("facing rows 6 D: loss 7.21 %, 190.85", "facing rows 8 D: loss 6.17 %, 193.00",
                 "B2 shift 300: loss 12.38 GWh, in wind from 265-275 deg 0.00", "B2 shift 1800: loss 6.34",
                 "+2.46 GWh = 172 k u", "circle at a shift of 947 m; wadi strip reached at: 1476 m",
                 "sets of 4: 1 of 495 work; [((5, 6, 10, 11), 39.994", "sets of 3: 0 of 220",
                 "together 0.79 GWh = 56 k u", "best way south 4.1 % more", "buffer 100 m: length 7.23 km",
                 "above 40 dB(A), normal: 65.1 %", "southern route by weight: {1.0: 8893, 10.0: 321}"):
        assert line in SAVED2, line
    printed("[219.3]", "[594 ha]", "[8893]", r"8893\times1+321\times10=12{,}103", "[7061]")


def test_each_layout_has_its_own_sensitivity():
    lay = ls.lay()
    assert l2.sens(lay["W2b"], l2.eb.speedups(lay["W2b"])) == pytest.approx(1.82, abs=0.015)
    assert l2.sens(lay["W1"], l2.eb.speedups(lay["W1"])) == pytest.approx(1.53, abs=0.01)
    assert "squares, common 2.52 % of speed: P90 207.0 - 184.6 = 22.4" in SAVED2
    printed("[1.82]", "[1.53]", "[1.37]", "[2.52 %]", "[22 GWh]", "[47]", "[1.4 %]")


def test_route_costs_and_mixed_layout():
    assert 2893 + 3154 * 4 == 15509 and 8893 + 321 * 10 == 12103
    mixed = np.array([(1800.0, y) for y in (1900, 2320, 2740, 3160, 3580, 4000, 6520)]
                     + [(4800.0, 3300.0 + 600 * k) for k in range(5)])
    assert ls.noise(mixed, (3200.0, 5200.0)) == pytest.approx(38.3, abs=0.06)
    nest = np.hypot(mixed[:, 0] - 1850, mixed[:, 1] - 5200)
    assert nest.min() > 1200 and (nest < 2000).sum() == 3


def test_only_one_quiet_set_of_four():
    from itertools import combinations
    base = ls.lay()["W2b"]
    def parts(p):
        return [ls.noise(base[k:k + 1], p) for k in range(len(base))]
    camp, farm = parts((3200.0, 5200.0)), parts((5600.0, 2200.0))
    def total(v, q):
        return 10 * math.log10(sum(10 ** ((x - (2 if k in q else 0)) / 10) for k, x in enumerate(v)))
    good = [q for q in combinations(range(12), 4) if total(camp, q) <= 40 and total(farm, q) <= 40]
    assert [tuple(k + 1 for k in q) for q in good] == [(5, 6, 10, 11)]
