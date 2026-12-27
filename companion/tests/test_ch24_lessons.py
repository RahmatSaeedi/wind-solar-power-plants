"""Chapter 24 (rewrite): the printed numbers, checked by a second route."""
import itertools
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch24 import exercises as ex
from companion.ch24 import lessons as le

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = ROOT / "companion" / "ch24" / "expected"
S3 = math.sqrt(3)


@pytest.fixture(scope="module")
def out():
    rows = {}
    for line in (EXPECTED / "lessons.txt").read_text(encoding="utf-8").splitlines():
        key, _, rest = line.partition(": ")
        rows[key] = dict(x.split("=", 1) for x in rest.split(", ") if "=" in x)
    return rows


def num(out, key, name):
    return float(out[key][name])


def test_soil_resistance_by_shells(out):
    """Add thin shells of soil from the cable to twice the depth."""
    x = np.geomspace(.0605, 1.6 - 0, 20001)          # to 2 L, L = 0.8 m
    shells = float((np.diff(x) / (2 * math.pi * np.sqrt(x[1:] * x[:-1]))).sum())
    assert shells == pytest.approx(le.t_soil(1.0, .8), rel=1e-4)
    assert shells == pytest.approx(.521, abs=1e-3)


def test_catalogue_rating_returns():
    for mm, i0 in ((240, 410), (400, 520), (630, 660)):
        assert le.amps(mm, 70, le.t_soil(1.0, .8, mm)) == pytest.approx(i0, rel=1e-6)


def test_factors():
    f = .97 * .88 * .93 * .85
    assert f == pytest.approx(.675, abs=5e-4)
    assert [round(i * f) for i in (410, 520, 660)] == [277, 351, 445]
    assert 15e3 / (S3 * 33 * .95) == pytest.approx(276.2, abs=.1)


def test_adiabatic_step_by_step(out):
    """Heat 240 mm2 of aluminium in small steps for one second at 12.5 kA."""
    theta, dt = 90.0, 1e-4
    for _ in range(10_000):
        rho = 2.82e-8 * (1 + .00403 * (theta - 20))
        theta += rho * (12.5e3 / 240e-6) ** 2 * dt / 2.5e6
    assert theta == pytest.approx(num(out, "k by hand", "temp_12"), abs=.2)


def test_capstan_in_small_steps():
    t = 5.18
    for _ in range(9000):
        t += t * .35 * math.radians(.01)
    assert t == pytest.approx(8.98, abs=.01)


def test_interlock_states():
    """Count the states allowed by the three rules as printed."""
    ok = [(b, k, e, d) for b, k, e, d in itertools.product((0, 1), repeat=4)
          if not (e and k) and not (d and not e) and not (b and not k)]
    assert len(ok) == 5
    assert sorted(ok) == sorted(le.interlock())
    assert not any(b and e for b, _, e, _ in ok)


def test_drum_cut():
    """The printed rule: full drums first, then longest first, first fit."""
    lengths = [1.690, 1.224, .871, .612, .612, .173]
    full = sum(int(x // 1.4) for x in lengths)
    cuts = sorted((x - 1.4 * (x // 1.4) for x in lengths), reverse=True)
    bins = []
    for c in cuts:
        for b in bins:
            if sum(b) + c <= 1.4 + 1e-9:
                b.append(c)
                break
        else:
            bins.append([c])
    assert full == 1 and full + len(bins) == 4
    assert 4 * 1.4 - sum(lengths) == pytest.approx(.42, abs=.005)


def test_drum_table(out):
    assert num(out, "drum 400 1.4 km", "drums") == 4
    assert num(out, "drum 400 1.4 km", "left") == pytest.approx(.42, abs=.005)


def test_hot_sag_from_the_catenary():
    """Exact catenary against the parabola of the chapter."""
    def length(h):
        c = h / 11
        return 2 * c * math.sinh(150 / c)
    want = length(19e3) * (1 + 19e-6 * 60)
    lo, hi = 5e3, 19e3
    for _ in range(60):
        h = (lo + hi) / 2
        lo, hi = (h, hi) if length(h) > want else (lo, h)
    c = h / 11
    assert c * (math.cosh(150 / c) - 1) == pytest.approx(9.0, abs=.03)


def test_line_balance():
    assert math.sqrt((35.2 + 9.7 - 12.25) / .1222e-3) == pytest.approx(517, abs=1)
    assert float(le.line_amps(45, .6)) == pytest.approx(517, abs=1)
    assert float(le.line_amps(45, 0)) > 230


def test_loss_budget_adds_up(out):
    r = {k: float(v) for k, v in out["loss budget"].items()}
    parts = sum(r[k] for k in ("cables", "unit", "main", "line", "idle_main", "idle_unit"))
    assert parts == pytest.approx(r["all"], abs=1)
    assert r["all"] == pytest.approx(5360, abs=5)


def test_voltage_drop_by_hand():
    """Last section of string 1: 368 A, 1.88 km, 630 mm2 at 90 C, pf 0.95."""
    r = .0469 * (1 + .00403 * 70) * 1.02
    drop = S3 * 368 * 1.879 * (r * .95 + .1007 * .312)
    assert drop == pytest.approx(108, abs=1.5)


def test_string_losses_hour_by_hour():
    """Three strings at pf 0.95, own sum over the hours of the year."""
    from companion.ch18 import lessons as l18
    p = np.asarray(l18.year()["w_av"]) / 12                 # MW per turbine
    r = [.0469 * 1.2821 * 1.02, .0778 * 1.2821 * 1.01, .125 * 1.2821, .125 * 1.2821]
    mwh = 0.
    for string in le.WS.values():
        for n, km, ohm in zip((4, 3, 2, 1), string, r):
            amp = n * p * 1e6 / (S3 * 33e3 * .95)
            mwh += float((3 * amp ** 2 * ohm * km).sum()) / 1e6
    assert mwh == pytest.approx(558, rel=.01)


def test_ring_with_far_units_reduced():
    unit = 5e3 / (S3 * 33 * .95)
    assert 5 * 445.5 / unit == pytest.approx(24.2, abs=.2)


def test_proportional_sharing_hides_loss():
    """Two units with separate hours lose more than the same energy shared."""
    a, b = np.array([1, 0.]), np.array([0, 1.])
    assert (a ** 2 + b ** 2).sum() == 2 * (2 * ((a + b) / 2) ** 2).sum()


def test_ring(out):
    assert min(num(out, f"tied with {n}", "mw") for n in (8, 7, 6, 5)) == pytest.approx(20, abs=.1)


def test_low_voltage(out):
    r = .193 * (1 + .00393 * 50)
    z = .024 + 2 * .35 * r
    assert 230 / z == pytest.approx(num(out, "water loop", "i"), rel=1e-3)
    assert 9450 * math.sqrt(.1) / 143 == pytest.approx(20.9, abs=.05)


def test_exercises_are_current():
    ex.main()
    rows = (EXPECTED / "exercises.txt").read_text(encoding="utf-8")
    for want in ("ex13: ground=0.88641, f=0.64314, a=334.43", "ex29: v=14.791", "st a8: a400=398.73"):
        assert want in rows
