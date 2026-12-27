"""Chapter 42 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import itertools
import math
import pathlib
import random
import statistics as st

import numpy as np
import pytest
from scipy import integrate, stats

from companion.ch42 import lessons

ROOT = pathlib.Path(__file__).resolve().parents[2]


def read(ch):
    files = [*sorted((ROOT / "chapters").glob(f"{ch}-*.qmd")), *sorted((ROOT / f"chapters/{ch}").glob("_*.qmd"))]
    return "\n".join(p.read_text(encoding="utf-8") for p in files).replace("\u00a0", " ")


TEXT = read("42")
OUT = ROOT / "companion/ch42/expected/lessons.txt"
LINES = {}
for ln in OUT.read_text(encoding="utf-8").splitlines():
    k, v = ln.split(": ", 1)
    LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


# ---------------------------------------------------------------- neighbours
def test_inputs_are_those_printed_in_the_owner_chapters():
    for ch, parts in {"11": ["[931 kN]", "[1155 rpm]", "[17.3 m]", "[11.8 t]", "[160 t]"],
                      "30": ["[417 t]"], "31": ["[149 t]", "[2.0 g]"]}.items():
        text = read(ch)
        for p in parts:
            assert p in text, (ch, p)


# ---------------------------------------------------------------- blade
def test_fibre_volume_by_weighing_a_litre():
    """Fill 1 cm3 with glass and resin and weigh it."""
    for wf in (0.70, 0.55 * 2.55 / (0.55 * 2.55 + 0.45 * 1.15)):
        v = 0.5
        for _ in range(200):                      # bisection on the volume share
            v += ((wf - v * 2.55 / (v * 2.55 + (1 - v) * 1.15)) * 0.5)
        if wf == 0.70:
            assert v == pytest.approx(val("fibre 0.70", "vf"), abs=1e-5)
        else:
            assert v == pytest.approx(0.55, abs=1e-9)


def test_infusion_by_marching_the_front():
    t, step = 0.0, 0.01
    for k in range(100):                          # slices of 1 cm, speed at the middle of each
        x = (k + .5) * step
        t += step / (2e-10 * 0.9e5 / (0.25 * 0.45 * x))
    assert t / 60 == pytest.approx(val("infusion 1.0", "minutes"), rel=0.01)


def _rayleigh(ei, mass, tip_kg=0.0):
    """Frequency from the energy of one assumed shape, improved three times:
    no matrices, only integrals along the blade."""
    s = lessons.X
    dx = s[1] - s[0]
    y = (s / lessons.LEN) ** 2
    j = int(round((70.0 - lessons.ROOT) / dx)) - 1
    m = mass.copy()
    m[j] += tip_kg / dx
    for _ in range(8):
        q = m * y                                        # inertia load
        shear = np.cumsum(q[::-1])[::-1] * dx - q * dx / 2
        moment = np.cumsum(shear[::-1])[::-1] * dx - shear * dx / 2
        kappa = moment / ei
        slope = np.cumsum(kappa) * dx - kappa * dx / 2
        new = np.cumsum(slope) * dx - slope * dx / 2
        om2 = (q * y).sum() / (q * new).sum()
        y = new / new[-1]
    return math.sqrt(om2) / (2 * math.pi)


def test_blade_frequency_without_matrices():
    ref = _rayleigh(lessons.EI0, lessons.MASS0)
    assert ref == pytest.approx(val("blade ref", "f"), rel=3e-3)
    mid = (lessons.RAD > 20) & (lessons.RAD < 50)
    b20 = _rayleigh(np.where(mid, .875, 1) * lessons.EI0, lessons.MASS0)
    b27 = _rayleigh(lessons.EI0, lessons.MASS0, 60.0)
    assert 100 * (b20 / ref - 1) == pytest.approx(val("blade B-20", "df"), abs=.08)
    assert 100 * (b27 / ref - 1) == pytest.approx(val("blade B-27", "df"), abs=.08)
    printed("[0.953]", "[0.981 Hz]", "[4.2 t·m]")


def test_sets_by_vectors_and_by_trying_all():
    m = [483.1, 487.9, 481.6, 488.2, 484.4, 482.7]

    def u(three):
        x = sum(v * math.cos(k * 2 * math.pi / 3) for k, v in enumerate(three))
        y = sum(v * math.sin(k * 2 * math.pi / 3) for k, v in enumerate(three))
        return math.hypot(x, y)
    assert u(m[:3]) == pytest.approx(val("sets", "as_built1"), rel=1e-5)
    s = sorted(m)
    pairs = [u(s[:3]) + u(s[3:])]
    allsets = [u(c) + u([v for v in m if v not in c]) for c in itertools.combinations(m, 3)]
    assert min(allsets) == pytest.approx(val("sets", "best"), rel=1e-5) == pytest.approx(pairs[0], rel=1e-5)
    assert u([485.0, 486.2, 483.9]) == pytest.approx(1.99, abs=.005)


def test_fatigue_by_counting_damage():
    f = val("fatigue 2e+06", "factor")
    assert 2e6 * f ** 10 == pytest.approx(75e6, rel=1e-4)
    assert 2e6 * 1.15 ** 10 / 75e6 == pytest.approx(.108, abs=.001)
    assert 25 ** .1 == pytest.approx(1.38, abs=.001)


# ---------------------------------------------------------------- root and flange
def test_insert_tension_by_summing_the_circle():
    for n, line in ((96, "root 96"), (128, "root 128")):
        a = [2 * math.pi * k / n for k in range(n)]
        peak = val(line, "design")
        moment = sum(peak * math.sin(x) * 1.6 * math.sin(x) for x in a)
        assert moment / 1000 == pytest.approx(2 * lessons.FLAP, rel=1e-4)


def test_tolerance_factor_by_drawing_samples():
    """95 of 100 sample sets must put mean - k s below the true 25 % point."""
    rng = np.random.default_rng(42)
    for n, k in ((12, val("insert tests", "k12")), (5, val("insert tests", "k5")), (8, val("ex worked", "k8"))):
        x = rng.normal(size=(200_000, n))
        ok = (x.mean(1) - k * x.std(1, ddof=1) < stats.norm.ppf(.05)).mean()
        # characteristic value = 5 % point with 75 % confidence
        assert ok == pytest.approx(.75, abs=.005)


def test_second_pass_as_a_linear_system():
    n = 96
    c = np.zeros((n, n))
    for d, share in ((1, .06), (2, .03), (3, .01)):
        for i in range(n):
            c[i, (i + d) % n] = c[i, (i - d) % n] = share
    first = np.array([1 - sum(c[i, j] for j in range(i + 1, n)) for i in range(n)])
    assert 100 * first.min() == pytest.approx(val("pass 1", "low"), abs=1e-3)
    gain = np.linalg.solve(np.eye(n) - np.tril(c, -1), 1 - first)
    second = first + gain - c @ gain
    assert 100 * second.min() == pytest.approx(val("pass 2", "low"), abs=1e-3)


def test_flange_margins():
    for z, m in ((.012, "1.20"), (.072, "1.12")):
        left = 1600 * .9 - 210e3 * 2676 / 300 / 1000 * .86 * z
        assert f"{left / .86 / 1375:.2f}" == m
        printed(m)


# ---------------------------------------------------------------- drivetrain
def test_contact_depth_from_the_stress_field():
    """Integrate the elliptic pressure strip; find where the shear is largest."""
    b, p0 = val("contact nominal", "b"), val("contact nominal", "p")
    force = integrate.quad(lambda x: p0 * math.sqrt(1 - (x / b) ** 2), -b, b)[0]
    assert force == pytest.approx(2500, rel=1e-4)

    def shear(z):
        px = lambda x: p0 * math.sqrt(max(1 - (x / b) ** 2, 0))
        sz = integrate.quad(lambda x: 2 / math.pi * px(x) * z ** 3 / (x * x + z * z) ** 2, -b, b)[0]
        sx = integrate.quad(lambda x: 2 / math.pi * px(x) * x * x * z / (x * x + z * z) ** 2, -b, b)[0]
        return (sz - sx) / 2
    z = max(np.arange(.5, 1.2, .01), key=shear)
    assert z == pytest.approx(val("contact nominal", "depth"), abs=.015)


def test_planet_sharing_by_equilibrium():
    f, k, d = val("sharing 20", "force"), 8.0, 20.0
    # force_i = k (u + d_i); unknown force_i / k and u
    a = np.array([[1, 0, 0, -k], [0, 1, 0, -k], [0, 0, 1, -k], [1, 1, 1, 0]])
    x = np.linalg.solve(a, [k * d, 0, 0, 3 * f])
    assert x[0] / f == pytest.approx(val("sharing 20", "factor"), abs=1e-5)


def test_three_gearboxes_and_ring():
    x = np.linalg.solve([[1, 1, 0], [0, 1, 1], [1, 0, 1]], [211, 223, 216])
    assert list(x) == pytest.approx([102, 109, 114])
    after = 5320 * .98
    assert (5320 - after) + (after - after * .98) == pytest.approx(val("back to back", "supply"), rel=1e-5)


def test_sideband_height_from_the_product():
    n = 7680
    t = np.arange(n) / n
    s = (1 + .44 * np.sin(2 * np.pi * t)) * np.sin(2 * np.pi * 30 * t)
    a = np.abs(np.fft.rfft(s)) * 2 / n
    assert a[29] == pytest.approx(.22) and a[31] == pytest.approx(.22) and a[30] == pytest.approx(1)
    assert val("unit G04", "side") == pytest.approx(.22, abs=.005)
    limits = lambda u: val(u, "x1") < .5 and val(u, "x2") < .5 and val(u, "depth") < .2
    assert [u for u in (f"unit G{k:02d}" for k in range(1, 11)) if not limits(u)] == ["unit G04", "unit G07", "unit G09"]
    assert limits("unit T-9") and val("unit T-9", "pairs") > 2 and val("unit G04", "pairs") == 1


def test_turned_coupling_from_printed_components():
    v1, v2 = (1.387, 1.163), (-1.125, -.817)
    assert math.hypot(*v1) == pytest.approx(1.81, abs=.002) and math.degrees(math.atan2(v1[1], v1[0])) == pytest.approx(40, abs=.1)
    assert math.hypot(*v2) == pytest.approx(1.39, abs=.002)
    c = [(a - b) / 2 for a, b in zip(v1, v2)]
    assert math.hypot(*c) == pytest.approx(val("turned coupling", "coupling"), abs=.002)


def test_air_gap_by_least_squares():
    g = [4.21, 4.34, 4.30, 4.06, 3.79, 3.66, 3.71, 3.94]
    a = np.radians(np.arange(8) * 45)
    s = np.linalg.lstsq(np.c_[np.ones(8), np.cos(a), np.sin(a)], np.array(g), rcond=None)[0]
    assert math.hypot(s[1], s[2]) == pytest.approx(val("air gap", "e"), abs=1e-4)
    assert (math.degrees(math.atan2(s[2], s[1])) + 180) % 360 == pytest.approx(val("air gap", "toward"), abs=.01)


def test_heat_run_with_the_temperature_coefficient():
    alpha20 = 1 / 254.5
    assert 20 + (18.30 / 15.20 - 1) / alpha20 == pytest.approx(val("heat run", "hot"), abs=1e-3)
    assert .01 * (71.9 + 234.5) == pytest.approx(3.1, abs=.05)


# ---------------------------------------------------------------- nacelle, decisions, money
def test_centre_of_gravity_by_moments():
    for r, line in (((47.1, 44.3, 35.2, 33.4), "centre of gravity"), ((45.2, 44.8, 35.3, 34.7), "sheet nacelle")):
        pos = ((2, 1.5), (2, -1.5), (-2, 1.5), (-2, -1.5))
        x = sum(a * p[0] for a, p in zip(r, pos)) / sum(r)
        y = sum(a * p[1] for a, p in zip(r, pos)) / sum(r)
        assert (x, y) == pytest.approx((val(line, "x"), val(line, "y")), abs=1e-6)
        assert (1000 * math.hypot(x - .2, y) < 100)


def test_late_reports_and_shocks():
    late, seen = [], 0
    for row in (ln for ln in TEXT.splitlines() if ln.startswith("| [NCR-")):
        cells = [c.strip() for c in row.strip("|").split("|")]
        age, due = (int(x) for x in cells[-1].split(" از "))      # int() reads Persian digits
        seen += 1
        if age > due:
            late.append(cells[0][1:8])
    assert seen == 8 and late == ["NCR-103", "NCR-108"]
    assert LINES["shocks"]["over"] == "N-05/N-11"


def test_serial_clause_by_simulation():
    rng = random.Random(7)
    hit = sum(sum(rng.random() < .1 for _ in range(36)) >= 3 for _ in range(40_000)) / 40_000
    assert 100 * hit == pytest.approx(val("serial", "p10"), abs=1)


def test_money_by_hand():
    assert sum(270 / 1.07 ** y for y in range(1, 21)) == pytest.approx(val("crane", "pv"), rel=1e-5)
    assert 120 / 1010 == pytest.approx(.119, abs=.001) and .4 * 1010 == 404
    rows = [ln for ln in TEXT.split("{#tbl-ch42-tiers}")[0].splitlines() if ln.startswith("|")][-5:]
    parts = [[int(c) for c in ln.strip("|").split("|")[1:]] for ln in rows]
    assert all(sum(q[:3]) == q[3] for q in parts)
    assert [q[3] for q in parts].count(max(q[3] for q in parts)) == 2          # two critical paths
    assert (730 + 1280) / 130 == pytest.approx(val("quality cost", "fail"), abs=1e-3)


def test_project_sheet_from_the_printed_table():
    b = {"B-31": 484.9, "B-32": 484.1, "B-33": 488.9, "B-34": 485.6}
    for v in b.values():
        printed(f"[{v}]")
    kg = lambda s: [1000 * (max(s) - v) / 70 for v in s]
    assert max(kg([b["B-31"], b["B-32"], b["B-33"]])) > 60 > max(kg([b["B-31"], b["B-32"], b["B-34"]]))
    assert 371 * .95 > 343 > 371 * .90 * .95           # where the 371 kN was measured decides
    assert 22.24 > val("weights", "high")               # B-33 is outside the control chart
    printed("371\\times0.95=352", "[70 kg]", "[51 mm]")


# ---------------------------------------------------------------- added in the second round
def test_resin_and_missing_plies_with_the_energy_method():
    ref = _rayleigh(lessons.EI0, lessons.MASS0)
    resin = _rayleigh(lessons.EI0, 1.01 * lessons.MASS0)
    assert resin / ref == pytest.approx(1.01 ** -.5, rel=1e-6)
    assert val("blade resin", "df") == pytest.approx(100 * (1.01 ** -.5 - 1), abs=1e-3)
    row = {k: float(v) for k, v in LINES["blade plies"].items()}
    assert row["df"] < 0 and row["dmass"] < 0 and row["dmoment"] < 0          # lighter and lower
    assert row["df"] == pytest.approx(-1.2, abs=.05) and row["dmass"] == pytest.approx(-1.7, abs=.05)


def test_caps_never_outweigh_the_blade():
    rows = np.genfromtxt(ROOT / "diagrams/data/ch42-r-span.csv", delimiter=",", names=True)
    assert (rows["cap"] <= .66 * rows["blade"] + 1e-9).all()
    assert np.sum(rows["blade"]) * 1.5 / 1000 == pytest.approx(22.0, rel=.02)     # first slice counted whole
    assert np.sum(rows["cap"]) * 1.5 / 1000 == pytest.approx(7.9, rel=.03)
    assert val("caps share", "glass_most") > 90                                # why glass alone was wrong


def test_clearance_limit_and_tolerance_budget():
    for name, sag in (("tested blade", 12.7), ("design", 12.1)):
        assert val(f"clearance {name}", "pct") == pytest.approx(100 * (17.3 - sag) / 17.3, abs=.02)
    assert val("clearance tested blade", "pct") < 30 < val("clearance characteristic", "pct")
    parts = [12.7 / .97 - 12.7, .15, 75 * math.radians(.15), 75 * math.radians(.10)]
    assert sum(parts) == pytest.approx(val("budget sum", "worst"), abs=.002)
    assert math.sqrt(sum(p * p for p in parts)) == pytest.approx(val("budget sum", "rss"), abs=.002)


def test_bond_line_verdict():
    for gap in (4, 6, 9):
        width = 600 / gap                                                      # the same paste, spread out
        assert width == pytest.approx(val(f"bond line {gap}", "width"), rel=1e-4)
        assert (width >= 100) == (gap <= 6)


def test_baseline_leaves_the_held_units_out():
    x = [val(f"unit G{k:02d}", "mesh") for k in range(1, 11) if k not in (4, 7, 9)]
    assert st.mean(x) == pytest.approx(val("baseline", "mean"), abs=1e-4)
    assert st.stdev(x) == pytest.approx(val("baseline", "sd"), abs=1e-4)
    assert st.mean(x) + 3 * st.stdev(x) == pytest.approx(val("baseline", "alert"), abs=1e-4)


def test_three_gearbox_uncertainty_by_drawing():
    rng, e = np.random.default_rng(3), val("loss measured", "supply_error")
    d = rng.normal(0, e, (200_000, 3))
    assert ((d[:, 0] + d[:, 2] - d[:, 1]) / 2).std() == pytest.approx(val("three gearboxes error", "independent"), rel=.01)
    assert e / 2 == pytest.approx(val("three gearboxes error", "common"), rel=1e-4)


def test_air_gap_two_positions():
    seat, run = np.array([.199, .2786]), np.array([.005, .0103])
    assert np.hypot(*seat) == pytest.approx(val("air gap turned", "seat"), abs=1e-3)
    assert np.hypot(*run) == pytest.approx(val("air gap turned", "runout"), abs=1e-3)


def test_cooler_saddles_and_coating():
    assert val("cooler 0.7", "mwh") > val("cooler 0.85", "mwh") > val("cooler 1.0", "mwh")
    assert val("saddles six", "worst") < 5 < val("saddles B", "worst")
    lows = {k: val(f"coating {k}", "low") for k in ("B-131", "B-132", "B-133")}
    assert [k for k, v in lows.items() if v < 400] == ["B-133"]
    assert val("coating B-133", "mean") > 500                                  # the mean alone releases it


def test_cap_capability_by_station():
    assert [val(f"cap thickness {r}", "cpk") >= 1.33 for r in (10, 30, 50)] == [True, True, False]


def test_crack_growth_by_small_steps():
    first, t, a, da = 5.67662e-07, 0.0, 3.0, .001        # mm per cycle at 3 mm; growth goes with a^1.5
    while a < 40.6:
        t += da / (first * (a / 3.0) ** 1.5)
        a += da
    turns = 11.5 * 60 * 8760                             # of the shaft in one year, if it never stopped
    share = t / val("crack growth", "life") / turns
    assert .5 < share <= 1.02


def test_insulation_and_frame_weld():
    for start, hot in ((40, 95.9), (50, 107.6)):
        assert val(f"coolant {start}", "hot_spot") == pytest.approx(hot, abs=.05)
    assert 2 ** ((104 - 94) / 10) == 2 and val("insulation rule", "at104") == .5
    ratio = val("insulation dusty", "equivalent_h") / val("insulation clean", "equivalent_h")
    assert ratio == pytest.approx(2, abs=.001)                                 # ten kelvin on every hour
    for cat in (71, 90, 112):
        knee = cat * .4 ** (1 / 3)
        assert 1e8 / (5e6 * (knee / 32) ** 5) == pytest.approx(val(f"frame weld {cat}", "damage"), rel=1e-4)
    printed("| [1.71]", "| [0.52]", "| [0.18]")


def test_characteristic_and_design_load():
    one = 1000 * 4 * lessons.FLAP / (96 * 3.2)
    assert one * lessons.DESIGN == pytest.approx(val("root 96", "design"), abs=.1)
    assert val("root 96", "design") / val("root 96", "characteristic") == pytest.approx(1.35, abs=.001)
    assert val("root 96", "characteristic") < val("root 320", "opens_low") < val("root 96", "design")
    printed("[14.8]", "[15.5 MN·m]")


def test_quality_plan_counts_and_order():
    plan = TEXT.split("| گام | نشان |")[1].split("{#tbl-ch42-qplan}")[0].splitlines()[2:]
    marks = [ln.split("|")[2].strip()[1] for ln in plan if ln.startswith("| ")]
    assert [marks.count(k) for k in "HWR"] == [6, 3, 4]
    names = [ln.split("|")[1] for ln in plan if ln.startswith("| ")]
    at = lambda word: next(i for i, n in enumerate(names) if word in n)
    assert at("لایه") < at("تزریق") and at("صاعقه") < at("چسباندن") and at("پوشش") < at("وزن")


def test_printed_against_program():
    printed("1513\\ \\text{MPa}", "[2.07 mm]", "[1.08]", "[471 kW]", "[235]", "[95]", "[27 mbar]", "[1432 MWh]", "35=857")


def test_outputs_current(monkeypatch, tmp_path):
    """Run the script into a scratch folder; the stored file must equal it."""
    monkeypatch.setattr(lessons, "EXPECTED", tmp_path)
    monkeypatch.setattr(lessons, "csv", lambda *a, **k: None)
    monkeypatch.setattr(lessons, "OUT", [])
    lessons.main()
    assert (tmp_path / "lessons.txt").read_text(encoding="utf-8") == OUT.read_text(encoding="utf-8")
