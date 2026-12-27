"""The printed numbers of the two model lessons (pilot/)."""
import math

import pytest

from companion.pilot import numbers as n


def test_feeder_by_hand():
    rho = 2.82e-8 * (1 + 0.00403 * 30)
    r = 2 * rho * 180 / 240e-6
    got = n.feeder(240)
    assert got[0] == pytest.approx(r, rel=1e-9)
    assert got[1] == pytest.approx(14.92, abs=0.005)
    assert got[2] == pytest.approx(got[1] * n.I_FEEDER)
    assert 100 * got[3] == pytest.approx(1.37, abs=0.005)
    assert n.min_area() == pytest.approx(328, abs=0.5)
    assert 100 * n.feeder(400)[3] < 1 < 100 * n.feeder(300)[3]


def test_loss_scales_with_current_squared_and_voltage():
    assert n.feeder(240, i=n.I_FEEDER / 2)[2] == pytest.approx(
        n.feeder(240)[2] / 4)
    half_v = n.feeder(240, v=n.V_START / 2, i=2 * n.I_FEEDER)
    assert half_v[3] == pytest.approx(4 * n.feeder(240)[3])


def test_ring_forces_agree_at_the_solution():
    """Integrated check in SI units: blade force = momentum loss of the air."""
    a, ap = n.iterate(n.RING, 8.0, 80)[-1][3:]
    phi, _, _, cn, ct = n.blade_side(a, ap, n.RING, 8.0)
    rho, v, r, c, dr = 1.225, 10.0, 45.0, 4.0, 0.5
    om = 8 * v / 75
    w2 = (v * (1 - a)) ** 2 + (om * r * (1 + ap)) ** 2
    m_dot = rho * 2 * math.pi * r * dr * v * (1 - a)
    assert 3 * 0.5 * rho * w2 * c * cn * dr == pytest.approx(
        m_dot * 2 * a * v, rel=1e-6)
    assert 3 * 0.5 * rho * w2 * c * ct * dr * r == pytest.approx(
        m_dot * 2 * ap * om * r * r, rel=1e-6)
    assert a == pytest.approx(1 / 3, abs=0.001)


def test_faster_rotation_slows_the_air_more():
    a = [n.iterate(n.RING, t, 80)[-1][3] for t in (6.4, 8.0, 9.5)]
    assert a[0] < a[1] < a[2] < 0.401


def test_most_of_the_loss_is_stall():
    cp = n.rotor_cp()
    with_stall = 1 - cp[6.4, True] / cp[8.0, True]
    without = 1 - cp[6.4, False] / cp[8.0, False]
    assert with_stall == pytest.approx(0.147, abs=0.005)
    assert without == pytest.approx(0.037, abs=0.005)


def _cells(name, first_cell_pattern):
    """Numbers of the table rows whose first cell matches, in print order."""
    import re
    from pathlib import Path
    text = (Path(__file__).parents[2] / "pilot" / name).read_text("utf-8")
    rows = [ln for ln in text.splitlines()
            if re.match(r"\| " + first_cell_pattern, ln)]
    return [[float(x) for x in re.findall(r"\[(\d+(?:\.\d+)?)", ln)]
            for ln in rows]


def test_printed_iteration_table():
    printed = _cells("_p11-bem.qmd", "[۱-۷] ")
    assert len(printed) == 7
    for got, want in zip(printed, n.iterate(n.RING, 8.0, 7)):
        for g, w, d in zip(got, want, (2, 2, 3, 3, 4)):
            assert g == round(w, d)


def test_printed_cable_table():
    printed = _cells("_p06-drop.qmd", r"\[\d+ mm²\]")
    assert [r[0] for r in printed] == [240, 300, 400]
    for area, drop, pct in (r[:3] for r in printed):
        _, dv, _, f = n.feeder(area)
        assert (drop, pct) == (round(dv, 1), round(100 * f, 2))


def test_printed_answers_of_the_ring_task():
    import re
    from pathlib import Path
    text = (Path(__file__).parents[2] / "pilot" / "pilot-lessons.qmd"
            ).read_text("utf-8")
    got = [float(x) for x in re.findall(r"\[(0\.[23]\d\d)\]", text)]
    a = [x[3] for x in n.iterate(n.TASK, 8.0, 60)]
    assert got == [round(x, 3) for x in a[:4] + a[-1:]]
