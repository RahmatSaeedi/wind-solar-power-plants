"""Chapter 31 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch30 import lessons as l30
from companion.ch31 import exercises as ex
from companion.ch31 import lessons as le
from plantp import datapack

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "chapters" / "31").glob("_31-*.qmd")))
V = datapack.load_hourly()["ws_100m_ms"].to_numpy()


def test_taken_values_agree_with_chapter_30():
    assert le.WALLS == l30.WALLS
    assert le.TOWER_T == l30.TOWER
    assert le.bare(4)[0] == pytest.approx(le.BARE_HZ, abs=.005)
    assert le.bare(4)[2] == pytest.approx(8.4, abs=.05)
    near = np.mean((V > .85 * 8.4) & (V < 1.15 * 8.4))
    assert near == pytest.approx(.22, abs=.01)
    # share of section 1 by its own shell, the way of chapter 30
    shell = [l30.shell_t([w if i == k else 0 for i, w in enumerate(le.WALLS)]) for k in range(4)]
    for got, want in zip(le.sections(), shell):
        assert got == pytest.approx(want * le.TOWER_T / sum(shell), rel=.01)


@pytest.mark.parametrize("gross, group, span, allowed, ratio", [
    (232, 24, 32, 9000, 1.26), (232, 24, 24, 6500, 1.05), (221, 24, 32, 9000, 1.20),
    (221, 24, 24, 6500, 1.00), (186, 21, 32, 9000, 1.09), (186, 21, 24, 6500, .95)])
def test_bridge_moment_by_many_small_loads(gross, group, span, allowed, ratio):
    n = 20_000
    x = (span - group) / 2 + (np.arange(n) + .5) * group / n
    p = gross * 9.81 / n
    left = np.sum(p * (span - x)) / span
    m = left * span / 2 - np.sum(p * (span / 2 - x[x < span / 2]))
    assert m / allowed == pytest.approx(ratio, abs=.006)


def test_bend_by_the_chord():
    r = le.radius_for(37, 6)
    assert r == pytest.approx(117, abs=.5)
    half = math.asin(37 / r)
    assert r * (1 - math.cos(half)) == pytest.approx(6, abs=1e-9)


@pytest.mark.parametrize("driven, gross, want", [(38, 232, .029), (68, 262, .058)])
def test_grade_with_the_exact_angle(driven, gross, want):
    lo, hi = 0., .5
    for _ in range(80):
        a = (lo + hi) / 2
        if .3 * driven * math.cos(a) > gross * (math.sin(a) + .02 * math.cos(a)):
            lo = a
        else:
            hi = a
    assert math.tan(lo) == pytest.approx(want, abs=.001)
    assert math.tan(lo) < .064


def test_track_edge_by_moments():
    # trapezoidal pressure under a track, 1 m wide: force and moment restored
    length, mean, e = 12., 277., 1.
    a, b = mean * (1 - 6 * e / length), mean * (1 + 6 * e / length)
    x = (np.arange(100_000) + .5) * length / 100_000 - length / 2
    p = a + (b - a) * (x + length / 2) / length
    dx = length / 100_000
    assert np.sum(p) * dx == pytest.approx(mean * length)
    assert np.sum(p * x) * dx == pytest.approx(mean * length * e, rel=1e-6)
    assert (round(a), round(b)) == (138, 416)


def test_crane_radius_and_pad():
    assert le.RADIUS == pytest.approx(12 + 1.5 + 2.25 + 4.5)
    cap = 178 - .25 / 4 * (178 - 150)
    assert 168 / cap == pytest.approx(.95, abs=.005)
    # lift possible until the chart equals the load
    assert 20 + (178 - 168) / (178 - 150) * 4 == pytest.approx(21.4, abs=.05)
    # crane mats stay on a 30 m deep pad that begins at the foot of the mound
    assert le.TOE + 30 > le.RADIUS + le.HALF_CRANE + (le.MAT - 1.5) / 2


def window(day, limit, hours):
    d = V[24 * (day % 365) + 6:24 * (day % 365) + 18] < limit
    return any(d[k:k + hours].all() for k in range(12 - hours + 1))


def test_working_days_by_sliding_windows():
    for limit, h, want in ((12, 4, 348), (10, 6, 294), (10, 10, 262), (8, 8, 230)):
        assert sum(window(d, limit, h) for d in range(365)) == want


def calendar(start):
    """The campaign again, written as a list of jobs."""
    jobs = [None, (12, 8), (12, 4), (10, 10), None, None, (8, 8), None, None, None, None, None, None] * 12
    day = start
    for job in jobs:
        while job and not window(day, *job):
            day += 1
        day += 1
    return day - start


def test_campaign_by_a_second_calendar():
    months = [calendar(int(d)) for d in le.FIRST]
    assert months == [183, 179, 177, 172, 170, 165, 162, 173, 175, 175, 184, 188]
    every = [calendar(d) for d in range(365)]
    assert (min(every), np.median(every), max(every)) == (160, 174, 191)


def test_buffer_by_an_independent_sample():
    rng = np.random.default_rng(7)
    n = 400_000
    s = 4 * rng.standard_normal(n) - 1.5 * np.log(rng.random(n))
    s += np.select([(u := rng.random(n)) < 1 / 6, u < 1 / 3], [1, 2], 0)
    cost = {b: 3 * b + 29 * np.maximum(s - b, 0).mean() for b in np.arange(0, 15, .5)}
    assert cost[0] == pytest.approx(83.8, abs=1)
    assert cost[7] == pytest.approx(29.2, abs=.4)
    assert min(cost, key=cost.get) in (7., 7.5, 8.)
    assert np.mean(s > 0) == pytest.approx(.67, abs=.01)
    assert np.mean(s > 7) == pytest.approx(.124, abs=.005)
    assert np.mean(s > 7.5) == pytest.approx(3 / 29, abs=.006)


def test_cable_pull_in_small_steps():
    t = 0.
    for leg in range(5):
        for _ in range(6000):
            t += .35 * .074 * .01
        if leg < 4:
            for _ in range(9000):
                t += .35 * t * math.radians(.01)
    assert t == pytest.approx(31.0, abs=.05)


def test_order_and_distances():
    assert le.shortest()[0] == pytest.approx(8.4, abs=.06)
    far, order = le.shortest(last=6)          # index 6 is T07
    assert far == pytest.approx(11.4, abs=.06)
    assert order == [6, 5, 4, 1, 2, 3, 8, 9, 10, 11, 12, 7]
    d = le.turbine_km()
    assert sum(d[a - 1, b - 1] for a, b in zip(order, order[1:])) == pytest.approx(far)
    rng = np.random.default_rng(1)
    for _ in range(3000):                     # no random order with T07 last is shorter
        q = np.r_[rng.permutation([k for k in range(12) if k != 6]), 6]
        assert d[q[:-1], q[1:]].sum() >= far - 1e-9


def test_money_by_hand():
    assert 180 + 156 * 29 == 4704 and 360 + 156 * 29 == 4884
    assert sum((210, 35, 160, 55, 25, 4704 // 12)) == 877
    assert sum(13 * k for k in range(12)) - 2 * sum(13 * k for k in range(6)) == 468
    assert 468 * 191_870 / 12 / 365 * 70 / 1e3 == pytest.approx(1435, abs=1)
    assert (180 + 7 * 29) / 29 == pytest.approx(13.2, abs=.01)
    assert ex.run_below(ex.HOURS, 10) == 6


def test_text_prints_the_present_values():
    for part in ("149 t", "20.25 m", "0.95", "294", "11.4 km", "1435", "0.56 Hz", "8.4 m/s", "15.7 m"):
        assert part in TEXT.replace("\u00a0", " ")
    for old in ("186 قرقره", "214 h", "۱۸۶ قرقره"):
        assert old not in TEXT


# ------------------------------------------------------- second round
@pytest.mark.parametrize("r, inside, tip", [(60, 5.9, 12.3), (90, 3.8, 8.6), (114, 3.0, 6.9), (200, 1.7, 4.0)])
def test_one_vehicle_by_points_on_the_road(r, inside, tip):
    # two supports on the circle, the blade a straight line through them
    h = math.asin(26 / r)
    a, b = (np.array([r * math.sin(k), r * math.cos(k)]) for k in (-h, h))
    line = a + (b - a) * np.linspace(0, 74 / 52, 7401)[:, None]
    d = np.hypot(*line.T)
    assert r - d.min() == pytest.approx(inside, abs=.05)
    assert d.max() - r == pytest.approx(tip, abs=.05)
    assert le.one_vehicle(r) == pytest.approx((r - d.min(), d.max() - r), abs=1e-3)


def test_group_longer_than_the_span():
    # a uniform group longer than the span loads it as a full uniform load
    assert le.moment_ratio(232, 30, 24, 6500) == pytest.approx(232 * 9.81 / 30 * 24 ** 2 / 8 / 6500)


def test_full_drum_by_the_volume_of_the_cable():
    for d, km, want in ((.121, 1.4, (4.7, 5.0)), (.106, 1.4, (4.1, 4.3)), (.092, 1.5, (3.6, 3.8))):
        barrel = 29 * d
        for wide, w in zip((3.0, 2.4), want):
            k, outer = le.wound(d, km, wide, barrel)
            assert outer == pytest.approx(w, abs=.06)
            area = math.pi / 4 * (outer ** 2 - barrel ** 2) * wide      # square packing
            assert (k - 1.2) / k * area < km * 1000 * d * d < 1.02 * area
    assert le.wound(.121, 1.4, 3.0, 29 * .121)[1] + .3 > 4.85


def test_every_road_from_the_entrance_passes_t07():
    from companion.ch14 import lessons as l14, sources as s14
    from plantp import siting as st
    pts = np.vstack([s14.SITE_ENTRANCE, l14.lay()["W2b"]])
    edges, _ = st.minimum_spanning_tree(pts)
    assert [set(e) for e in edges if 0 in e] == [{0, 7}]                # point 7 is T07
    seen, todo = {0}, [0]
    while todo:                                                         # close T07: nothing is reached
        k = todo.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == k and y not in seen and y != 7:
                    seen.add(y)
                    todo.append(y)
    assert seen == {0}


def test_nights_of_a_tower_of_three_sections():
    a = np.array([le.three_nights(d) for d in range(365)])
    b = np.array([le.three_nights(d, "apart") for d in range(365)])
    assert (np.median(a[:, 0]), np.median(a[:, 1])) == (18, 4)
    assert (np.median(b[:, 0]), np.median(b[:, 1])) == (13, 2)


def test_median_with_wind_of_the_hook_height():
    days = [le.campaign(d, factor=1.02)[0] for d in range(365)]
    assert np.median(days) == pytest.approx(180, abs=.5)


def test_values_taken_from_other_chapters():
    def out(ch):
        return (ROOT / "companion" / ch / "expected" / "lessons.txt").read_text(encoding="utf-8")
    assert "corrected=25421.5" in out("ch29") and le.PIT_M3 == pytest.approx(25_421.5 / 12, rel=.002)
    assert "limit=51.4" in out("ch29") and 5.14 * 20 / 2 == pytest.approx(le.CLAY_KPA, abs=.5)
    from companion.ch24 import lessons as l24
    assert l24.KG == {630: 9.2, 400: 7.2, 240: 5.4}
    assert 1.4 * 9.2 + 2 == pytest.approx(14.9, abs=.05)
    assert "order at month 16" in out("ch22") and le.ORDER_MONTH + le.DELIVERY == 40
    assert le.BOLT_H == 24.0 and le.TRAFO_T[1] == 72.0


def test_text_of_the_second_round():
    t = TEXT.replace("\u00a0", " ")
    for part in ("12.3 m", "روز ۷۵", "روز ۱۴۰", "149 t", "159 t"):
        assert part in t
    for old in ("روز ۷۸", "روز ۱۴۳", "بار غیرعادی", "توفان"):
        assert old not in t
