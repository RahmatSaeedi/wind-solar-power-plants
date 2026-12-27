"""Chapter 49: the chapter's results by a second route."""
from __future__ import annotations

import itertools
import math
import random

import pytest

from companion.ch49 import lessons as L
from plantp import construction as cn


def paths(tasks):
    succ = {t: [s for s, v in tasks.items() if t in v[1]] for t in tasks}

    def walk(t):
        if not succ[t]:
            yield (t,)
        for s in succ[t]:
            for rest in walk(s):
                yield (t, *rest)
    return [p for t, v in tasks.items() if not v[1] for p in walk(t)]


def test_longest_chain_by_listing_every_path():
    lengths = {p: sum(L.BLOCK[t][0] + L.BLOCK[t][3] for t in p) for p in paths(L.BLOCK)}
    assert max(lengths.values()) == 50 == L.length(cn.crew_schedule(L.BLOCK, L.one_crew()))
    for t, (_, _, spare) in L.LOGIC.items():
        assert spare == 50 - max(v for p, v in lengths.items() if t in p)


def check_plan(plan, tasks, crews):
    for t, (d, before, crew, hold) in tasks.items():
        a, b, c = plan[t]
        assert b == a + d and c == b + hold
        assert all(plan[q][2] <= a for q in before)
    for crew in {v[2] for v in tasks.values()}:
        for day in range(0, 220):
            busy = sum(plan[t][0] <= day < plan[t][1] for t, v in tasks.items() if v[2] == crew)
            assert busy <= sum(x <= day for x in crews[crew])


def test_no_crew_is_in_two_places():
    check_plan(cn.crew_schedule(L.BLOCK, L.one_crew()), L.BLOCK, L.one_crew())
    for more in ({}, dict(electrical=[0., 0.]), dict(electrical=[0., 96.])):
        plan = L.ten(L.REAL, **more)
        tasks = {f"{b}-{k}": (L.REAL[b - 1] if k == "WP10" else v[0], [f"{b}-{q}" for q in v[1]], *v[2:])
                 for b in range(1, 11) for k, v in L.BLOCK.items()}
        check_plan(plan, tasks, L.one_crew(**more))


def test_ten_blocks_never_beat_the_electricians_hours():
    one, two = L.ends(L.ten()), L.ends(L.ten(electrical=[0., 0.]))
    first_job = 11                                  # the electricians cannot start before the first trench is open
    after = 2                                       # and a walkdown follows their last day
    assert max(one) >= 160 + first_job + after
    assert max(one) == 189 and max(two) == 158 and two == [50 + 12 * k for k in range(10)]
    everywhere = L.ends(L.ten(block_first=False))
    assert everywhere[0] == 186 and max(everywhere) == 204


def test_module_crews_do_not_move_the_end():
    fast = L.REAL[:5] + [10] * 5
    assert max(L.ends(L.ten(fast))) == max(L.ends(L.ten(L.REAL))) == 191
    assert max(L.ends(L.ten(L.REAL, electrical=[0., 96.]))) == 173
    assert max(L.ends(L.ten(fast, electrical=[0., 96.]))) == 158


def test_ring_by_solving_the_nodes():
    """Ten links in a ring, a 1 A source across one joint: node equations by elimination."""
    def reading(g_joint):
        n, g = 10, 1 / .02
        a = [[0.0] * n for _ in range(n)]
        for i in range(n):
            j, y = (i + 1) % n, (g_joint if i == 0 else g)
            a[i][i] += y
            a[j][j] += y
            a[i][j] -= y
            a[j][i] -= y
        m = [row[1:] for row in a[1:]]               # node 0 is the reference, current enters at node 1
        rhs = [1.0] + [0.0] * (n - 2)
        for i in range(n - 1):
            p = m[i][i]
            for k in range(i + 1, n - 1):
                f = m[k][i] / p
                m[k] = [x - f * y for x, y in zip(m[k], m[i])]
                rhs[k] -= f * rhs[i]
        v = [0.0] * (n - 1)
        for i in reversed(range(n - 1)):
            v[i] = (rhs[i] - sum(m[i][k] * v[k] for k in range(i + 1, n - 1))) / m[i][i]
        return v[0]
    assert reading(1 / .02) == pytest.approx(.018)
    assert reading(0.0) == pytest.approx(.18)


def test_sample_by_drawing():
    rng = random.Random(49)
    hits = sum(any(x < 6 for x in rng.sample(range(120), 32)) for _ in range(20000)) / 20000
    assert hits == pytest.approx(1 - L.hyper0(120, 6, 32), abs=.01)


def test_startable_by_trying_every_order():
    names = list(L.SHEETS)

    def reach(sheets):
        best = 0
        for order in itertools.permutations(names):
            up = set()
            for s in order:
                n, d, a, needs = sheets[s]
                if n == d and not a and set(needs) <= up:
                    up.add(s)
            best = max(best, len(up))
        return best
    assert reach(L.SHEETS) == 0
    other = {**L.SHEETS, "AUX": (64, 64, 0, []), "DC-W": (238, 190, 1, ["CONV"])}
    assert reach(other) == 5


def test_weeks_and_forecast():
    assert sum(v[0] for v in L.WEEKS.values()) == 46500
    assert 40 + 62700 / 5100 == pytest.approx(52.29, abs=.01)
    assert L.week_of(84) == 40 and L.week_of(158) == pytest.approx(52.33, abs=.01)
    assert L.REAL == [16, 15, 13] + [13] * 7


def test_post_by_moments():
    def h(z, steps=20000):
        dz = z / steps
        m = sum(3 * 3 * 18 * (k + .5) * dz * .15 * (z - (k + .5) * dz) * dz for k in range(steps))
        return m / (1.2 + z)
    assert h(1.71) == pytest.approx(6.96, abs=.01)
    assert h(2.10) == pytest.approx(11.37, abs=.01)


def test_reach_uses_the_coordinates():
    from companion.ch32 import lessons as l32
    assert l32.drive(l32.tower_by_road(17)) <= 30 < l32.drive(l32.tower_by_road(18))
    assert math.isclose(l32.tower_by_line(18), 5.169, abs_tol=.001)


def test_skids_need_dates():
    p = L.ten(electrical=[0., 0.])
    for k, latest in ((1, 41), (10, 149)):
        t = f"{k}-WP09"
        later = L.ends(L.ten(electrical=[0., 0.], gates={t: latest}))
        too_late = L.ends(L.ten(electrical=[0., 0.], gates={t: latest + 1}))
        assert later[k - 1] == L.ends(p)[k - 1] < too_late[k - 1]


def test_turnover_of_the_verdict():
    """The electrical crew stops being the limit at 14 days a block with the real module pace."""
    gain = {}
    for days in (16, 14, 13):
        now = L.ten_with(days, L.REAL)
        gain[days] = (now - L.ten_with(days, L.REAL, electrical=[0., 96.]),
                      now - L.ten_with(days, L.REAL[:5] + [10] * 5))
    assert gain[16][0] == pytest.approx(18, abs=.5) and gain[16][1] == pytest.approx(0, abs=.5)
    assert gain[14][0] <= .5 and gain[13][0] <= .5
    assert gain[13][1] > 5


def test_swap_of_blocks_six_and_seven():
    p, late = L.ten(L.REAL), L.ten(L.REAL, gates={"6-WP10": 97})
    a, b = L.ends(p), L.ends(late)
    assert (a[5], a[6], b[5], b[6]) == (132, 148, 138, 140) and max(a) == max(b) == 191
    crew = [t for t, _ in sorted(late.items(), key=lambda x: x[1][0]) if t[:1] in "67" and t[1] == "-"]
    assert crew.index("7-WP12") < crew.index("6-WP12")
