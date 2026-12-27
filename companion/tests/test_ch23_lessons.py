"""Chapter 23 (rewrite): the printed numbers, checked by a second route."""
import cmath
import math
import random
from pathlib import Path

import pytest

from companion.ch23 import exercises, lessons as le
from companion.ch23.common import EXPECTED
from plantp import auxpower as ax

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "23").glob("_23-*1-*.qmd")))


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


def test_fault_level_in_ohms(out):
    """Everything referred to 33 kV, no per unit."""
    for grid, closed in ((1000, False), (1500, False), (1500, True)):
        x = 33 ** 2 / grid + 2.824 / 16
        x += .12 * 33 ** 2 / 63 / (2 if closed else 1)
        ka = 33 / math.sqrt(3) / x
        key = f"33 kV fault grid {grid} {'closed' if closed else 'open'}"
        assert num(out, key, "ka") == pytest.approx(ka, rel=1e-4)


def test_half_and_cables(out):
    assert num(out, "half", "limit") == pytest.approx(57.7, abs=.05)
    p, q = 15, 15 * .489
    i = math.hypot(p, q) * 1000 / (math.sqrt(3) * 33)
    assert num(out, "3 units", "a_unit") == pytest.approx(i, rel=1e-4)
    assert 276.75 < i < 351


def test_loads_together():
    kw = {x.tag.split()[0].strip(":"): x.kw for x in le.AUX}
    assert sum(kw.values()) == 322
    assert le.together("day")[0] == sum(kw[k] for k in le.TOGETHER["day"]) == 217
    night = 322 - kw["water"] - kw["workshop"] - 30
    assert night == 217
    assert le.one_unit()[0] == pytest.approx(96.5)


def test_motor_draws_more_than_its_shaft_power():
    """15 kW at the shaft, 0.91 efficiency, power factor 0.85, 6.2 times."""
    electrical = 15 / .91
    assert le.UNIT_KW == pytest.approx(electrical, abs=.05)
    assert le.START == pytest.approx(6.2 * electrical / .85, rel=.005)


def test_mean_during_an_outage(out):
    """One cooling unit all the time; fans and tap changers have no supply."""
    rows = {"DC": 12, "UPS": 25, "HVAC": 16.5, "ventilation": 12, "light": 7.5,
            "drainage": 2.4}
    assert le.outage_mean()[0] == pytest.approx(sum(rows.values()))
    assert num(out, "outage mean", "kw") == pytest.approx(75.4)
    assert le.outage_mean()[0] < 80


def test_largest_low_voltage_feeder(out):
    """The critical feeder carries all critical load with both cooling units."""
    kva = [12 / .9, 25 / .95, 33 / .85, 20 / .85, 15 / .95, 8 / .85]
    assert num(out, "critical feeder", "kw") == 113
    assert num(out, "critical feeder", "a") * math.sqrt(3) * .4 <= sum(kva)
    assert num(out, "critical feeder", "need") < 250 and 630 / 250 >= 1.6


def test_diesel(out):
    """Voltage divider in ohms, as a second route to the per-unit formula."""
    for gen, start, pct in ((125, 120.2, 16.1), (150, 120.2, 13.8),
                            (125, 77.6, 11.0)):
        xg, xm = .2 * 400 ** 2 / gen, 400 ** 2 / start
        assert 100 * xg / (xg + xm) == pytest.approx(pct, abs=.05)
    assert num(out, "diesel", "need") < 125
    assert num(out, "diesel", "peak_kw") <= 100 < num(out, "diesel", "both_kw")
    assert num(out, "fuel 80 kW 24 h", "litre") == pytest.approx(518.4)


def test_hidden_failure_by_simulation(out):
    random.seed(23)
    interval, down, total = 4 / 52, 0.0, 0.0
    for _ in range(200_000):
        t = random.expovariate(.5)
        down += max(0.0, interval - t)
        total += interval
    assert 100 * down / total == pytest.approx(num(out, "test every 4 weeks", "hidden_pct"),
                                               abs=.1)


def test_neutral_by_phasors(out):
    a = cmath.rect(1, 2 * math.pi / 3)
    assert abs(60 + 40 * a ** 2 + 20 * a) == pytest.approx(num(out, "e20", "n"), rel=1e-3)
    assert abs(91.3 + 39.1 * a ** 2 + 21.7 * a) == pytest.approx(63, abs=.5)
    assert abs(43.5 + 60.9 * a ** 2 + 47.8 * a) == pytest.approx(16, abs=.5)


def test_model_drawing():
    g = le.plant()
    assert g.checks() == [] and len(g.branches) == 68
    assert len(le.plant(detail=True).path("PVF1-1-S01", "GRID")) == 15
    assert len(g.path("WS3-4-LV", "GRID")) == 15 and len(g.path("WS3-1-LV", "GRID")) == 12


def test_radial_drawing_has_no_loop():
    """Closed branches are one fewer than the nodes; a closed tie adds one."""
    for closed, extra in ((False, -1), (True, 0)):
        g = le.plant()
        n = len(g.buses)
        live = [b for b in g.branches if closed or b.tag != "=MV-Q0"]
        assert n == 68 and len(live) - n == extra


def test_printed_numbers():
    for s in ("[326 MVA]", "[561 MVA]", "[57.7 MW]", "[292 A]", "[125 kVA]", "[400 kVA]",
              "[16.1 %]", "[96.5 kW]", "[7.8]", "[8.6 kA]", "[13.5 kA]", "[217 kW]"):
        assert s in TEXT, s
    assert "[60 MW]" not in TEXT    # the first draft's one-transformer limit
    for s in ("[319]", "[214 kW]", "[95 kW]"):    # the values of round one
        assert s not in TEXT, s


def test_files_are_current():
    le.OUT.clear()
    for f in (le.drawing, le.levels, le.faults, le.halves, le.quantities, le.auxiliary,
              le.generator, le.direct_current, le.border):
        f()
    assert "\n".join(le.OUT) + "\n" == (EXPECTED / "lessons.txt").read_text(encoding="utf-8")
    exercises.OUT.clear()
    exercises.main()
    assert "\n".join(exercises.OUT) + "\n" == (EXPECTED / "exercises.txt").read_text(
        encoding="utf-8")
    assert ax.next_size(300, 0) == 315
