"""Chapter 20 (rewrite): second-route checks of the lesson results. Only
pure helpers are called; no test writes into expected/."""
import itertools
import math

import numpy as np
import pytest

from companion.ch19 import lessons as l19
from companion.ch20 import examples_a as ea
from companion.ch20 import exercises as ex
from companion.ch20 import lab_e
from companion.ch20 import lessons as le
from companion.ch20 import planner
from plantp import control as ct

ETA = le.ETA


@pytest.mark.parametrize("kp,ki,tau", [(1.5, .8, 2.0), (1.5, .8, 2.6), (6, 8, 2.0), (3, 1, 4.0)])
def test_damping_from_roots(kp, ki, tau):
    r = np.roots([tau, 1 + kp, ki]).astype(complex)
    w, z = le.zeta(kp, ki, tau)
    assert abs(math.sqrt(abs(r[0] * r[1])) - w) < 1e-9
    assert abs(-(r[0] + r[1]).real / 2 / w - z) < 1e-9


def test_delay_limit_by_simulation():
    _, lim = le.delay_limit(1.5, .8, 2.0)
    assert 1.95 < lim < 2.05

    def grows(d):
        dt, n = .01, 20000
        y, integ, ys = 0.0, 0.0, [0.0] * n
        k0 = round(d / dt)
        for k in range(n):
            e = 1 - (ys[k - k0] if k >= k0 else 0.0)
            integ += e * dt
            y += dt * (1.5 * e + .8 * integ - y) / 2
            ys[k] = y
        a = np.abs(np.array(ys) - 1)
        return a[-2000:].max() > a[4000:6000].max()
    assert not grows(lim * .95)
    assert grows(lim * 1.05)


def test_cloud_loop_needs_anti_windup():
    a, b = le.cloud_loop(False), le.cloud_loop(True)
    assert a.max() > 105.9 and b.max() < 100.7
    s = (a > 100.5).sum() * .01
    # discharge of the stored command at 0.8 x 6 MW/s takes about 200 s
    assert 190 < s < 230


def test_ramp_by_steps():
    dt = .0005
    t = np.arange(0, 4, dt)
    cloud = np.maximum(45 - 30 / 1.4 * t, 15)
    grid = np.maximum(45 - 10 * t, 15)
    gap = grid - cloud
    assert abs(gap.max() - 16) < .02
    assert abs(gap.sum() * dt / 60 - .40) < .002


def test_voltage_droop_by_iteration():
    v = 0.0
    for _ in range(400):                       # damped repetition of the rule
        q = -v / .04 * .33
        v += .3 * (.020 + .1096 * q - v)
    assert abs(v - .0105) < 1e-4 and abs(33 * v / .04 - 8.7) < .05


def test_floor_by_emptying():
    e, out = 4 + 5 / ETA, 0.0
    while e > 4 + 1e-9:
        out += .001 * ETA
        e -= .001
    assert abs(out - 5) < .002


def test_four_hours_by_all_paths():
    price = (10, 50, 10, 50)
    best = {}
    for keep in (0, 10):
        best[keep] = max(
            sum(p * (a - b) for p, a, b in zip(price, (0,) + path, path))
            for path in itertools.product((0, 10, 20), repeat=4)
            if path[1] >= keep and path[3] == 0)
    assert best == {0: 1600, 10: 1200}


def test_quantile_by_search():
    x = np.random.default_rng(1).normal(60, 10, 40000)
    qs = np.arange(.05, .96, .05)
    cost = [(30 * np.clip(b - x, 0, None) + 10 * np.clip(x - b, 0, None)).mean()
            for b in np.quantile(x, qs)]
    assert abs(qs[int(np.argmin(cost))] - .25) < .051


def test_sync_window_by_steps():
    dt, slip = 1e-4, .1
    ang = (np.arange(0, 10, dt) * slip * 360) % 360
    inside = ((ang <= 10) | (ang >= 350)).sum() * dt
    assert abs(inside - .56) < .005


def test_hours_held_comes_from_the_simulation():
    calls, outs = planner.drawn()
    ready = [planner.ready_hours(*a)["ready"] for a in ((calls,), ((), outs), (calls, outs))]
    assert ready == [1455, 1455, 1448]
    both = planner.ready_hours(calls, outs)
    assert both["of"] == 1460 and round(1448 / 1460 * 100, 1) == 99.2


def test_noon_alarm_is_our_own_rounding():
    """The smallest day: the store holds 9.39, the plan reads 9."""
    price = np.where(np.arange(24) == 19, 90., 40.)
    given, room = np.full(24, 20.), np.full(24, 20.)
    e0 = 4 + 5 / ETA
    p = planner.plan_day(price, given, room, e0, np.full(24, 4.), 4.)
    e = e0
    for x in np.asarray(p):
        e -= x / ETA if x > 0 else x * ETA
        assert 4 - 1e-6 <= e <= 36 + 1e-6
    assert abs((e0 - 9) / ETA - .42) < .005


def test_battery_only_floor_is_small():
    own = l19.idle()
    _, m, run = planner.floors(own)
    assert 7.6 < m.max() < 7.8 and 4.5 < m.min() < 4.7
    worst = max(own[t:t + 24].sum() for t in range(0, 8736)) / 1e3
    assert abs(4 + worst / ETA - m.max()) < .01


def test_battery_side_decides_the_transformer():
    even = max(planner.halves(w, 81.4 - w, 10., 10., 32.87)[1][0:2] for w in (35., 45., 55.))
    one = planner.halves(55., 26.4, 20., 0., 32.87)[1]
    assert max(even) < 63 < max(one)


def test_sharing():
    f = (50.1 + 3 * 50 - .2 * 4) / 4
    assert abs(f - 49.825) < 1e-9
    assert abs((50.1 - f) / .2 - 1.375) < 1e-9


def test_hour_11_balance():
    c = ct.Controller(e=6.4)
    r = c.step(0, 105.2, -1.1, 80.0, True)
    assert abs(r["export"] - 80) < 1e-9 and abs(r["charge"] - 20) < 1e-9
    assert abs(105.2 - r["export"] - r["charge"] - 5.2) < 1e-9


def test_offered_service_restores_the_window():
    assert (lab_e.W0, lab_e.W1) == (18, 22)
    with pytest.raises(TypeError):
        ex.offered_year("x", 1.0, 17, 21, "plan")
    assert (lab_e.W0, lab_e.W1) == (18, 22)


def test_slower_plant_damps_less_and_overshoots():
    assert le.zeta(1.5, .8, 2.6)[1] < le.zeta(1.5, .8, 2.0)[1]
    assert ea.delayed_loop(1.5, .8, 2.6, .35).max() > ea.delayed_loop(1.5, .8, 2.0, .35).max()
