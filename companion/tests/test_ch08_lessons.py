"""Chapter 8 (rewrite): numbers printed in the lessons, and limits with known answers."""
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch08 import exercises as ex, lessons as le
from companion.ch08.examples_a import MOTOR
from plantp import machines as m

BOOK = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in sorted((BOOK / "chapters/08").glob("*.qmd")))
LESSONS = (BOOK / "companion/ch08/expected/lessons.txt").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def a():
    return ex.answers()


def printed(*items):
    for x in items:
        assert x in TEXT, x


def test_chain_and_torque():
    assert le.P_ROTOR / 1e6 == pytest.approx(5.32, abs=0.005)
    t = m.torque_nm(le.P_SHAFT, 1155)
    assert t / 1e3 == pytest.approx(43.1, abs=0.05)
    assert t / 80e3 == pytest.approx(0.54, abs=0.005)
    printed("43.1", "0.54", "57.75")


def test_induction_machine_limits():
    im = m.InductionMachine(**MOTOR)
    assert abs(im.operate(1e-7)["torque"]) < 0.01
    v, r1, x1, xm, r2, x2 = 230.0, .09, .33, 10.0, .075, .35
    zth = complex(0, xm) * complex(r1, x1) / complex(r1, x1 + xm)
    vth = abs(v * complex(0, xm) / complex(r1, x1 + xm))
    xk = zth.imag + x2
    s = r2 / math.hypot(zth.real, xk)
    t = 3 * vth ** 2 / (2 * 50 * math.pi * (zth.real + math.hypot(zth.real, xk)))
    slips = np.linspace(.05, .3, 2501)
    tq = [im.operate(x)["torque"] for x in slips]
    assert max(tq) == pytest.approx(t, rel=1e-3)
    assert slips[int(np.argmax(tq))] == pytest.approx(s, abs=2e-3)
    printed("0.111", "623")


def test_rotor_heat_equals_kinetic_energy_at_no_load():
    from companion.ch08.examples_more3 import run_up
    q = run_up(1.0, 1.0, lambda x: 0.0, t_end=4)
    assert q["e95"][0] / 1e3 == pytest.approx(0.5 * (50 * math.pi) ** 2 / 1e3, rel=0.02)


def test_best_efficiency_where_losses_are_equal():
    x = np.linspace(.2, 1, 80001)
    share = le.FIXED
    best = x[int(np.argmin((share + (1 - share) * x * x) / x))]
    assert best == pytest.approx(math.sqrt(share / (1 - share)), abs=1e-4)


def test_loss_year_speed_and_torque_formula():
    _, loss = le.loss_year()
    assert loss.sum() / 1e6 == pytest.approx(503, abs=1)
    base = le.P_GEN * (1 / le.E_GEN - 1) / 1e3
    assert ex.year(base, le.FIXED) == pytest.approx(loss.sum() / 1e6, abs=1)
    printed("503", "4830", "3340")


def test_two_bids_are_a_tie_whatever_the_exponent():
    diff = [le.loss_year(.35, .975, k)[1].sum() / 1e6 - le.loss_year(.20, .973, k)[1].sum() / 1e6 for k in (1, 1.5, 2)]
    assert diff[1] == pytest.approx(-10, abs=1)
    assert diff[0] > 0 > diff[2]
    printed("512", "8000")


def test_decision_matrix():
    e = le.topo_energy()
    t = le.totals(e)
    assert [round(t[k], 2) for k in ("DFIG", "HS", "MS", "DD")] == [3.54, 3.70, 3.92, 3.51]
    ms3 = dict(le.SCORE, MS=[5, 3, 4, 3])
    assert le.totals(e, score=ms3)["MS"] == pytest.approx(3.72, abs=.005)
    w = [20, 20, 20, 15, 25]
    moved = le.totals(e, w=w, score=ms3)
    assert max(moved, key=moved.get) == "DFIG"
    assert [round(moved[k], 2) for k in ("DFIG", "HS", "MS")] == [3.76, 3.70, 3.66]
    assert le.totals(e, w=w)["MS"] == pytest.approx(3.86, abs=.005)
    printed("3.72", "3.70", "3.76", "3.66", "3.86")


def test_matrix_order_changes_with_the_sizing_losses():
    assert "both on sizing losses, speed law False" in LESSONS
    assert "totals: DFIG 3.34, HS 3.70, MS 3.45, DD 3.31" in LESSONS
    printed("3.34", "3.45", "3.31")


def test_cost_table_and_failures():
    worth = 70 * le.annuity()
    assert worth == pytest.approx(815, abs=1)
    for mwh, u in ((1372.4, 1.12e6), (277.0, 226e3), (126.9, 104e3), (49.9, 41e3)):
        assert mwh * worth == pytest.approx(u, rel=.01)
    assert 12 * .05 * 25 == pytest.approx(15)
    printed("−1,120,000", "+226,000", "+104,000", "−41,000")


def test_temperature_record_never_reaches_the_absolute_limit():
    from companion.ch08 import lab_d
    t = lab_d.temperature_record()[2]
    assert t.max() < 107


def test_integrated_examples(a):
    n1, n2 = a["int-1 at 7 m/s"], a["int-2 at 9 m/s"]
    assert (round(n1[0], 2), round(n1[1]), round(n1[4], 1)) == (1.52, 763, 19.0)
    assert n1[7] == pytest.approx(10.6, abs=.1) and n1[8] == pytest.approx(48.5, abs=.1)
    assert (round(n2[1]), round(n2[8])) == (974, 64)
    cold, hot = a["int-3 magnet -10 C: ratio, control rpm, diode rpm, A"], a["int-3 magnet 100 C: ratio, control rpm, diode rpm, A"]
    assert (round(cold[1]), round(cold[2])) == (1248, 1314) and cold[2] < 1328
    assert (round(hot[1]), round(hot[2])) == (1430, 1506) and hot[3] > 4518
    printed("1248", "1314", "1430", "1506", "1328", "4518")


def test_loaded_voltage_reaches_the_limit_near_1200_rpm(a):
    # no-load limit 1293 rpm; with rated torque the inductance adds a 224 V component at 90 degrees
    ratio = math.hypot(563, 224) / 563
    assert 1293 / ratio == pytest.approx(1200, abs=8)
    printed("606", "1200 rpm")


def test_separated_losses(a):
    cu1 = 3 * 98 ** 2 * .052 / 1e3
    gap = 58.6 - .9 - cu1
    out = gap * (1 - .015) - .5 - .3
    assert out / 58.6 == pytest.approx(.931, abs=5e-4)
    assert a["x52 separated losses: Cu1, Pag, Cu2, out, eff %"][4] == pytest.approx(93.1, abs=.05)
    printed("93.1")


def test_exercise_answers_are_printed(a):
    def r(key, i=0, d=0):
        return f"{a[key][i]:.{d}f}"
    printed(r("x10"), r("x13", 1, 1), r("x14"), r("x15", 3), r("x16"), r("x18", 0, 1), r("x24"),
            r("x26", 0, 1), r("x28", 1), r("x29"), r("x30"), r("x31", 2, 1), r("x36", 0, 3), r("x37", 0, 1),
            r("x39", 0, 1), r("x40"), r("x41"), r("x46", 1), r("x46", 3))


def test_exercise_45_and_47_reasoning(a):
    dip = a["x47 DOL, soft on 315 kVA x' .2"][0] / 100
    im = m.InductionMachine(**MOTOR).operate(1.0)["torque"]
    assert im == pytest.approx(150, abs=1)
    assert im * (1 - dip) ** 2 < 120


def test_figures_exist():
    main = (BOOK / "chapters/08-electrical-machines.qmd").read_text(encoding="utf-8")
    for name in re.findall(r"/diagrams/(ch08-[a-z0-9-]+)\.svg", main + TEXT):
        assert (BOOK / f"diagrams/{name}.svg").exists(), name
