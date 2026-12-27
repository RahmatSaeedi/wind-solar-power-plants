"""Chapter 44 rewrite: numbers of the lessons checked by a second route, and against the text."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch09 import lessons as l9
from companion.ch44 import exercises as ex, lessons as le, sources as src
from plantp import convmfg as cm

ROOT = Path(__file__).resolve().parents[2]
TEXT = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "chapters/44").glob("_44-*.qmd")}
ALL = "\n".join(TEXT.values())


def switched_leg(i_pk, m, phi, v_dc=1000., f_sw=3000., d=l9.DEV_NPC, n=600000):
    """One 50 Hz period of a neutral-point-clamped leg, switched: the reference meets two
    triangular carriers, every instant has one current path, every change of path costs energy."""
    x = (np.arange(n) + .5) / n
    ref, i = m * np.sin(2 * np.pi * x), i_pk * np.sin(2 * np.pi * x - phi)
    tri = np.abs(2 * ((x * f_sw / 50) % 1) - 1)
    st = np.where(ref > tri, 1, np.where(ref < tri - 1, -1, 0))
    path = {(1, True): ("T1", "T2"), (0, True): ("D5", "T2"), (-1, True): ("D3", "D4"),
            (1, False): ("D1", "D2"), (0, False): ("D6", "T3"), (-1, False): ("T3", "T4")}
    a = np.abs(i)
    drop = {"T": (d["v_t0"] + d["r_t"] * a) * a, "D": (d["v_d0"] + d["r_d"] * a) * a}
    w = dict.fromkeys(["T1", "T2", "T3", "T4", "D1", "D2", "D3", "D4", "D5", "D6"], 0.)
    for (s, pos), devices in path.items():
        on = (st == s) & ((i > 0) == pos)
        for k in devices:
            w[k] += drop[k[0]][on].sum() / n
    for k in np.flatnonzero(np.diff(st)):
        pos, scale = i[k] > 0, a[k] / d["i_ref"] * v_dc / 2 / d["v_ref"]
        up = max(st[k], st[k + 1]) == 1                       # between P and O, else O and N
        switch = {(True, True): "T1", (False, True): "T2", (True, False): "T3", (False, False): "T4"}[up, pos]
        diode = {(True, True): "D5", (False, True): "D4", (True, False): "D1", (False, False): "D6"}[up, pos]
        w[switch] += 50 * d["e_on_off"] / 2 * scale           # turn-on or turn-off: half each
        if (st[k + 1] > st[k]) == pos:                        # the switch turns on: the diode recovers
            w[diode] += 50 * d["e_rr"] * scale
    return w


@pytest.mark.parametrize("i_pk, deg", [(l9.I_PK, math.degrees(math.acos(.909))), (1701., 0.), (1701., 180.)])
def test_leg_loss_by_switching_one_period(i_pk, deg):
    a, b = le.pe.npc_leg_losses(i_pk, .95, deg, 1000., 3000., l9.DEV_NPC), switched_leg(i_pk, .95, math.radians(deg))
    for k in a:
        assert b[k] == pytest.approx(a[k], abs=9), k
    assert sum(b.values()) == pytest.approx(sum(a.values()), rel=.004)


def test_leg_loss_in_the_text():
    leg = le.leg(math.degrees(math.acos(.909)))
    assert leg["T1"] == pytest.approx(988, abs=1) and leg["D5"] == pytest.approx(318, abs=1)
    assert le.Q_STACK == pytest.approx(12534, abs=2)
    assert max(leg.values()) / (sum(leg.values()) / 6) == pytest.approx(1.42, abs=.005)
    assert l9.budget()["total"] == pytest.approx(84347, abs=5)


def test_charging_moves_the_hot_spot():
    i5 = 5e6 / 4 / (math.sqrt(3) * 600) * math.sqrt(2)
    out, inn = (le.pe.npc_leg_losses(i5, .95, d, 1000., 3000., l9.DEV_NPC) for d in (0., 180.))
    assert out["T1"] + out["D1"] > out["T2"] + out["D2"]
    assert inn["T2"] + inn["D2"] > 1.6 * (inn["T1"] + inn["D1"])
    assert inn["T2"] + inn["D2"] == pytest.approx(1085, abs=1)


def test_bad_print_temperature_and_life():
    r = cm.tim_r(100, .8, 78 * .45)
    assert r == pytest.approx(.016 / .45, rel=.002)
    bad = le.life(.044 + .016 / .45)
    assert bad["tj"] == pytest.approx(84.3, abs=.05)
    # the year's damage against the median swing alone
    assert (bad["swing"] / le.life(.060)["swing"]) ** 5 == pytest.approx(bad["dmg"], rel=.03)
    # using the rise over the coolant would overstate the loss of life
    assert (39.3 / 29.6) ** 5 > 1.5 * bad["dmg"]


def test_plates_by_solving_the_network():
    k = np.array([1., 1., 2., 1.])
    lo, hi = 0., 100.
    for _ in range(80):
        dp = (lo + hi) / 2
        lo, hi = (dp, hi) if np.sqrt(dp / k).sum() < 3.9 else (lo, dp)
    q = np.sqrt(dp / k)
    p = le.plate(2.)
    assert q[2] == pytest.approx(p["q"], abs=1e-6) and q[0] == pytest.approx(p["others"], abs=1e-6)
    assert "0.74" in TEXT["_44-r2-heat.qmd"]


def test_link_and_margins():
    assert 1 / (1 / 24 + 1 / 24) == 12
    rng = np.random.default_rng(1)
    v = 650 + 5 * (35 + 25 * rng.normal(1, .12, 400000))
    assert (v > 960).mean() == pytest.approx(.2525, abs=.003)
    v = 650 + 5 * (35 + 25 * rng.normal(.8, .12, 400000))
    assert (v > 960).mean() == pytest.approx(.0098, abs=.001)
    assert 1 - .998 ** 40 == pytest.approx(.077, abs=.0005)


def test_solder_ratio_and_line_escape():
    n = {d: cm.cycles_to_failure(cm.solder_strain(d, 11, 20, .1)) for d in (.8, 3.2)}
    assert n[.8] / n[3.2] == pytest.approx(23, abs=.1)
    assert 800 * .4 * .15 * .3 * .4 == pytest.approx(5.76)
    assert sum(cm.escapes(src.LINE["defects_ppm"], src.LINE["detect"]).values()) == pytest.approx(14.06)


def test_torque_audit_by_simulation():
    rng = np.random.default_rng(2)
    hit = np.mean([(rng.choice(400, 40, replace=False) < 2).any() for _ in range(20000)])
    assert hit == pytest.approx(.19, abs=.01)


def test_family_and_false_alarms():
    f = le.family()
    assert f["hot"] < 88.5 and f["z"][37] > 7 and np.sum(f["z"] > 4) == 1
    a = le.false_alarms(4000, 9)
    assert .13 < a["over3"] < .19 and a["over4"] < .03


def test_run_time():
    f = le.family()
    z = lambda m: (f["hot"] - f["med"]) * (1 - math.exp(-m / 12)) / math.hypot(f["s"] * (1 - math.exp(-m / 12)), .5)
    assert z(3.2) < 4 < z(3.5)


def test_holdup_by_integration():
    v, t, dt = 380., 0., 1e-5
    while v > 250:
        v -= 600 / v / 1.5e-3 * dt
        t += dt
    assert t == pytest.approx(.1024, abs=2e-4)


def test_fingerprints_in_the_text():
    can = le.examples_t.canonical
    mark = lambda c: cm.fingerprint(can(le.params(c)))[:8]
    m = le.machines()
    odd = [k for k, c in m.items() if mark(c) != mark(le.BASE)]
    assert odd == ["INV-04"] and m["INV-09"]["firmware"] != le.BASE["firmware"]
    assert mark(dict(le.BASE, q_v_droop_pct=4)) == mark(le.BASE)
    t = TEXT["_44-r6-versions.qmd"]
    site = dict(le.BASE, q_v_droop_pct=5.0, ramp_pct_s=8.0)
    for c in (le.BASE, m["INV-04"]):
        assert mark(c) in t
    assert len({mark(c) for c in (le.BASE, site, dict(site, island_detect="off"))}) == 3


def test_rollout_by_simulation():
    rng = np.random.default_rng(3)
    first = rng.exponential(10, 200000)
    assert (first < 14).mean() == pytest.approx(le.rollout()["p1"], abs=.005)
    second = rng.exponential(10 / 3, 200000)
    assert ((first < 14) | (second < 14)).mean() == pytest.approx(.996, abs=.001)


def test_simulated_sequence():
    assert not le.failing(le.Release11, le.CASES + le.COLD + le.MORE + le.EDGE)
    assert le.play(cm.ConverterSim, le.COLD[0][1]) == "FAULT"
    ten = [bool(le.failing(c, le.CASES)) for c in (le.NoTimeout, le.DeafStop, le.OneLimit, le.EasyReset, le.BlindSync)]
    assert ten == [True, False, True, True, False]
    assert le.failing(le.DeafStop, le.MORE) and le.failing(le.BlindSync, le.MORE)
    tr = le.transitions()
    counts = [len(tr & le.visited(c)) for c in (le.CASES, le.CASES + le.COLD, le.CASES + le.COLD + le.MORE)]
    assert (len(tr), counts, len(le.MORE)) == (23, [9, 10, 23], 13)
    # the gap named in the exercise: grid lost during synchronising
    assert le.play(le.Release11, le.SYNC + [("grid_lost", {})]) == "SYNC"


@pytest.mark.parametrize("start, runs", [(le.READY, False), (le.SYNC, True), (le.RUN, True)])
def test_link_limits_in_every_live_state(start, runs):
    """Written from the requirement: switching only inside 933 to 1300 V, blocking to 1500 V."""
    here = le.play(le.Release11, start)
    for v in (933., 1000., 1300.):
        assert le.play(le.Release11, start + le.tick(v)) == here
    for v in (0., 900., 932.9):
        assert le.play(le.Release11, start + le.tick(v)) == "OFF"
    assert le.play(le.Release11, start + le.tick(1400.)) == ("FAULT" if runs else here)
    assert le.play(le.Release11, start + le.tick(1501.)) == "FAULT"


def test_no_path_reaches_run_with_an_empty_or_high_link():
    rng = np.random.default_rng(6)
    pool = [("start", {}), ("grid_ok", {}), ("synced", {}), ("stop", {}), ("reset", dict(cause_cleared=True)),
            ("fault", dict(kind="x"))] + [("tick", dict(v_dc=v)) for v in (0., 900., 933., 1200., 1301., 1400., 1501.)]
    seen = 0
    for _ in range(3000):
        sim = le.Release11()
        for k in rng.integers(0, len(pool), 40):
            ev, kw = pool[k]
            sim.event(ev, **kw)
            if sim.state in ("SYNC", "RUN"):
                seen += sim.state == "RUN"
                assert 933 <= sim.v_dc <= 1300
    assert seen > 10


def test_tracker_depends_on_the_start():
    r = le.ramp_test()
    po, hc = r["perturb and observe"], r["perturb, hold, compare"]
    assert sum(x > .94 for x in po) == 4 and sum(x < .78 for x in po) == 4
    assert min(hc) > .999


def test_stored_energy_by_steps():
    v, t = 1500., 0.
    while v > 50:
        v -= v / 600
        t += 1
    assert t / 60 == pytest.approx(34, abs=.2)


def test_one_stack_out_by_the_hour():
    """Second route: chapter 9's own inverter year (no soiling, no ageing) gives a little more."""
    y, o = l9.inverter_year(), le.stack_out()
    loss = 1 - sum(min(a, .75) for a in y["y"]) / sum(min(a, 1.) for a in y["y"])
    assert .09 < o["share"] < loss < .125
    assert o["poc_mwh"] < o["lost_mwh"] and le.STACK_DAY == pytest.approx(.209, abs=.002)


def test_cost_and_spares():
    c = le.bad_print_cost(17.3)
    assert c["field"] == pytest.approx(6.94, abs=.01) and 1.3 < c["pv"] < 2.2
    assert le.bad_print_cost(24)["pv"] > 1.3 > le.bad_print_cost(25)["pv"]
    rng = np.random.default_rng(4)
    assert (rng.poisson(.19407, 300000) <= 1).mean() == pytest.approx(.983, abs=.002)
    for life in (17.3, 30.):                              # the uncertain year, by drawing it
        t = life * rng.weibull(4, 400000)
        assert np.where(t < 25, c["field"] / 1.07 ** t, 0).mean() == pytest.approx(le.expected_cost(life), rel=.01)
    assert le.expected_cost(24.) > 1.3 > le.expected_cost(26.)


def test_spare_stack_by_drawing_failures():
    rng = np.random.default_rng(5)
    for rate, want in ((.841, 5.45), (1.98, 12.84)):
        n = rng.poisson(rate, (20000, 25))
        pv = (n * 2.667 * le.STACK_DAY / 1.07 ** np.arange(1, 26)).sum(axis=1)
        assert pv.mean() == pytest.approx(want, rel=.01) and np.quantile(pv, .99) < 27.4


def test_rule_power():
    p = [le.rule_power(x, 6000) for x in (.25, .4, .55)]
    assert p[0] < .1 and .4 < p[1] < .5 and p[2] > .92
    assert le.rule_power(0, 6000, heavy=True) > 5 * le.rule_power(0, 6000)


def test_project_sheet():
    p = ex.project()
    assert p["z"] < 4 and p["to45"] < 88.5
    assert p["flow"][2] < .61 * p["flow"][0] and p["total"] == pytest.approx(3.89, abs=.01)
    assert p["hold"][0] > 150 > p["hold"][1]
    assert [k for k, v in p["dc"].items() if v > 26.46] == ["B"]
    assert all(v == pytest.approx(.05) for v in p["qv"].values())
