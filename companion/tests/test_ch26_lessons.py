"""Chapter 26 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch26 import exercises, lessons as le
from companion.ch26.common import EXPECTED

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "26").glob("_26-*.qmd")))


@pytest.fixture(scope="module")
def out():
    rows = {}
    for name in ("lessons.txt", "exercises.txt"):
        for line in (EXPECTED / name).read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(": ")
            rows[key] = dict(x.split("=", 1) for x in rest.split(", ") if "=" in x)
    return rows


def num(out, key, name):
    return float(out[key][name])


def idmt(i, pick, tms):
    """Normal inverse curve, written out again."""
    return tms * 0.14 / ((i / pick) ** 0.02 - 1)


def test_bus_fault_in_ohms(out):
    for g in (900, 1000, 1500):
        for closed in (False, True):
            x = 33 ** 2 / g + 2.824 / 16 + .12 * 33 ** 2 / 63 / (2 if closed else 1)
            key = f"fault {g} {'closed' if closed else 'open'}"
            assert num(out, key, "bus") == pytest.approx(33e3 / math.sqrt(3) / x, rel=1e-4)


def test_duty_of_the_breakers(out):
    """7.8 kA open and 12.5 kA closed with the converters and the battery."""
    unit = 1.1 * 5.5e6 / (math.sqrt(3) * 33e3)
    pcs = 1.1 * 5e6 / (math.sqrt(3) * 33e3)
    assert num(out, "fault 1500 open", "bus") + 11 * unit + 2 * pcs == pytest.approx(7757, abs=60)
    assert num(out, "fault 1500 closed", "bus") + 22 * unit + 4 * pcs == pytest.approx(12536, abs=60)


def test_earth_fault_by_three_phase_network(out):
    """Solve the three phases directly: no sequence networks."""
    x1, x0, r = num(out, "slg", "z1"), 2.0, 47.6
    # phase impedance matrix with the neutral resistor common to the phases
    zs, zm = 1j * (x0 + 2 * x1) / 3, 1j * (x0 - x1) / 3
    z = np.full((3, 3), zm + r, dtype=complex) + np.eye(3) * (zs - zm)
    e = 33e3 / math.sqrt(3)
    ia = e / z[0, 0]                     # phases b and c carry no current
    assert abs(ia) == pytest.approx(num(out, "slg", "ner"), rel=2e-3)


def test_grading_by_hand(out):
    """Line-line fault at the head, 1500 MVA, coupler open: every step from raw data."""
    x_bus = 33 ** 2 / 1500 + 2.824 / 16 + .12 * 33 ** 2 / 63
    three = 33e3 / math.sqrt(3) / x_bus
    others = 7 * 1.1 * 5.5e6 / (math.sqrt(3) * 33e3)      # the seven units of the other feeders
    ll = math.sqrt(3) / 2 * three
    tf = idmt(ll + math.sqrt(3) / 2 * others, 500, .10)
    ti = idmt(ll, 1600, .12)
    th = idmt(three / 4, 400, .20)                        # one 132 kV phase carries the full value
    row = out["grade head LL 1500 open"]
    assert (float(row["m1"]), float(row["m2"])) == pytest.approx((ti - tf, th - ti), abs=2e-3)
    least = out["least margins"]
    assert float(least["feeder_incomer"]) == pytest.approx(.341, abs=.002)
    assert float(least["incomer_hv"]) == pytest.approx(.328, abs=.002)


def test_screen_by_hand(out):
    """35 and 50 mm2 copper, coupler closed on one transformer."""
    x_bus = 33 ** 2 / 1500 + 2.824 / 16 + .12 * 33 ** 2 / 63
    grid = 33e3 / 2 / x_bus
    unit, pcs = (1.1 * s / (math.sqrt(3) * 33e3) for s in (5.5e6, 5e6))
    screen = grid + math.sqrt(3) / 2 * (22 * unit + 4 * pcs)
    row = out["screen one transformer c=1.0"]
    assert float(row["ka"]) * 1e3 == pytest.approx(screen, rel=2e-3)
    for mm in (35, 50):
        assert float(row[f"h{mm}"]) == pytest.approx((143 * mm / (float(row["ka"]) * 1e3)) ** 2, rel=1e-3)
    assert float(row["incomer"]) == pytest.approx(idmt(grid, 1600, .12) + .06, rel=1e-3)
    assert float(row["h35"]) < float(row["bf"]) < float(row["incomer"]) < float(row["h50"])


def test_unit_stage_by_hand(out):
    """690 V fault behind the unit transformer, solar feeder two, coupler closed."""
    x_bus = 33 ** 2 / 1500 + 2.824 / 16 + .12 * 33 ** 2 / 63 / 2
    x_unit = .06 * 33 ** 2 / 5.5
    others = 19 * 1.1 * 5.5e6 / (math.sqrt(3) * 33e3)
    i = (33e3 / math.sqrt(3) + others * x_bus) / (x_bus + x_unit)
    row = out["unit and PVF2 closed"]
    assert float(row["ka"]) * 1e3 == pytest.approx(i, rel=.01)
    assert float(row["margin"]) == pytest.approx(idmt(i, 500, .10) - .35, abs=.005)
    assert .22 < float(row["margin"]) < .25


def test_diesel_circuit(out):
    """The longest C32 circuit found by walking along the cable."""
    row = out["diesel loop by hand"]
    r = float(row["per_m"])
    xs, metres = 230 / 541.3, 0.0
    while 230 / abs(complex(r * metres, xs)) > 320:
        metres += .01
    assert metres == pytest.approx(float(row["m"]), rel=.01)
    metres = 0.0
    while 230 / (r * metres + xs) > 320:
        metres += .01
    assert metres == pytest.approx(float(row["resistive_c32"]), rel=.01)


def test_delta_star_current():
    """Ampere turns: the 2/sqrt(3) of the trace example."""
    i = 4270.3
    turns = 132 / math.sqrt(3) / 33      # star winding turns / delta winding turns
    # LL fault on the delta side: windings carry i/3, i/3 and 2i/3
    assert 2 * i / 3 / turns == pytest.approx(i * 2 / math.sqrt(3) / 4, rel=1e-9)


def test_trace(out):
    z = 3.4607 * 1j + le.z_cable("WS1", 3)
    i = 33e3 / 2 / abs(z)
    assert num(out, "trace", "i") == pytest.approx(i, rel=1e-4)
    assert num(out, "trace", "tf") == pytest.approx(idmt(i, 500, .1), rel=1e-4)
    for shown in ("4.27", "0.32 s", "0.85 s", "1.23 s", "7.12 A"):
        assert shown in TEXT


def test_conductor_heating_by_steps():
    """Small steps of rho(T) J2 dt = c dT for 16 mm2 against the closed form."""
    out_row = next(x for x in (EXPECTED / "lessons.txt").read_text(encoding="utf-8").splitlines()
                   if x.startswith("down 16"))
    linear = float(out_row.split("linear=")[1].split(",")[0])
    real = float(out_row.split("real=")[1])
    temp, n = 0.0, 20000
    for _ in range(n):
        temp += linear / n * (1 + .00393 * temp)
    assert temp == pytest.approx(real, rel=.02)


def test_golden_position():
    """The three-rod error 1/(1-x) - 1/x - 1 of a small electrode is zero at 61.8 %."""
    lo, hi = .3, .9
    for _ in range(60):
        x = (lo + hi) / 2
        if 1 / (1 - x) - 1 / x - 1 < 0:
            lo = x
        else:
            hi = x
    assert lo == pytest.approx((math.sqrt(5) - 1) / 2, abs=1e-6)


def test_rolling_sphere_by_geometry(out):
    """A circle of radius R touching ground and mast: distance checked numerically."""
    for r in (20, 45):
        d = num(out, f"sphere {r}", "ground")
        assert math.hypot(d, 20 - r) == pytest.approx(r, rel=1e-4)


def test_ground_potential(out):
    """Raw complex impedances and three node voltages at the 132 kV bus, no closed formula."""
    e = 132e3 / math.sqrt(3)
    rg = 150 / (4 * math.sqrt(7000 / math.pi)) + 150 / 2400
    assert num(out, "grid", "rg") == pytest.approx(rg, rel=1e-4)

    def source(x, ratio):
        return complex(x / ratio, x)

    a = np.exp(2j * math.pi / 3)
    seq = np.array([[1, 1, 1], [1, a * a, a], [1, a, a * a]])
    for n in (0, 1, 2):
        z1 = source(132 ** 2 / 1500, 20) + source(2.824, 6)
        z0 = source(1.4 * 132 ** 2 / 1500, 20) + source(3 * 2.824, 6)
        zt = source(.9 * .12 * 132 ** 2 / 63, 40)
        y0 = 1 / z0 + n / zt
        y_abc = seq @ np.diag([y0, 1 / z1, 1 / z1]) @ np.linalg.inv(seq)
        emf = e * np.array([1, a * a, a])
        inject = seq @ np.diag([1 / z0, 1 / z1, 1 / z1]) @ np.linalg.inv(seq) @ emf
        # phase a on the earth grid: v_a = 0, phases b and c carry no fault current
        v = np.zeros(3, dtype=complex)
        v[1:] = np.linalg.solve(y_abc[1:, 1:], inject[1:])
        fault = inject - y_abc @ v
        v0 = v.sum() / 3
        far = abs(3 * v0 / z0)
        row = out[f"earth fault 1500 n{n}"]
        assert float(row["total"]) == pytest.approx(abs(fault[0]), rel=.015)
        assert float(row["far"]) == pytest.approx(far, rel=.015)
        assert float(row["gpr"]) == pytest.approx(.4 * far * rg, rel=.015)


def test_outputs_are_current(tmp_path, monkeypatch):
    """Run the programs again: the files in the book must be what they print today."""
    for mod, name in ((le, "lessons.txt"), (exercises, "exercises.txt")):
        shown = (EXPECTED / name).read_text(encoding="utf-8")
        monkeypatch.setattr(mod, "EXPECTED", tmp_path)
        mod.main()
        fresh = (tmp_path / name).read_text(encoding="utf-8")
        assert len(fresh.splitlines()) > 60
        assert fresh == shown
