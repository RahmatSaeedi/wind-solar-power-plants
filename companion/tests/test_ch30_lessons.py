"""Chapter 30 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

from companion.ch30 import lessons as L
from plantp import structures as st

ROOT = Path(__file__).resolve().parents[2]
ALL = "\n".join(p.read_text(encoding="utf-8")
                for p in (ROOT / "chapters" / "30").glob("_30-*.qmd"))
ALL = ALL.replace("\u00a0", " ")          # no-break space between value and unit


def printed(*items):
    for item in items:
        assert item in ALL, item


def test_tower_mode_against_the_uniform_cantilever():
    """Uniform tube, no top mass: f = 3.516/(2 pi) sqrt(EI/(m L^4)); its own
    weight softens it, so the light tube is compared with a small margin."""
    walls = [40, 40, 40, 40]
    p = L.pieces(walls, 300.0)
    f, shape = L.tower_mode(walls, 300.0, top_t=1e-6)
    stiff = (3.516 / (2 * math.pi)) * math.sqrt(
        210e9 * p[0, 2] / (p[0, 3] * 100 ** 4))
    slim = (3.516 / (2 * math.pi)) * math.sqrt(
        210e9 * p[-1, 2] / (p[-1, 3] * 100 ** 4))
    assert slim < f < 1.3 * stiff
    assert shape[-1] == pytest.approx(1.0)
    assert np.all(np.diff(shape) > 0)


def test_soil_only_lowers_the_frequency():
    walls = [50, 45, 36, 26]
    fixed, _ = L.tower_mode(walls, 417.0)
    last = 0.0
    for g, nu in ((20, .35), (25, .35), (80, .30), (1e5, .30)):
        f, _ = L.tower_mode(walls, 417.0, k_rot=L.k_rot(12, g, nu))
        assert last < f < fixed * 1.0005           # two solvers, same limit
        last = f
    assert fixed == pytest.approx(0.230, abs=6e-4)
    # Dunkerley's hand formula agrees with the beam model
    hand = st.frequency_with_foundation(fixed, L.k_rot(12, 80, .30),
                                        (271 + .24 * 417) * 1e3, 100)
    beam, _ = L.tower_mode(walls, 417.0, k_rot=L.k_rot(12, 80, .30))
    assert hand == pytest.approx(beam, rel=5e-3)
    assert beam > 0.225                      # outside the window, as the text says
    printed("[0.228]{.ltr}", "[417 t]{.ltr}")


def test_effective_area_by_counting_points():
    x = np.linspace(-12, 12, 2401)
    xx, yy = np.meshgrid(x, x)
    step = (x[1] - x[0]) ** 2
    for e in (3.0, 4.5, 6.0):
        both = (xx ** 2 + yy ** 2 < 144) & ((xx - 2 * e) ** 2 + yy ** 2 < 144)
        assert st.effective_area_circle(12, e) == pytest.approx(
            both.sum() * step, rel=2e-3)


def test_weight_and_the_mound_are_one_sum():
    """48.2 MN by volumes: what fills the pit plus the mound above ground."""
    pit = math.pi * 144 * 3.5
    concrete, soil = L.CONCRETE[24], L.SOIL_V[24]
    mound = concrete + soil - pit
    assert mound == pytest.approx(462, abs=2)
    total = ((276 + 340) * 9.81 + concrete * 24 + soil * 18) / 1e3
    assert total == pytest.approx(48.2, abs=.05)
    assert L.WEIGHT[24] == pytest.approx(48.2, abs=.01)
    # without the mound the edge lifts in normal production, for both towers
    water = 9.81 * pit / 1e3
    for tower, left in ((340, 39.9), (417, 40.6)):
        v = ((276 + tower) * 9.81 + concrete * 24 + (soil - mound) * 18) / 1e3
        assert v == pytest.approx(left, abs=.06)
        assert 95.5 / (v - water) > 3.0
    printed("[40.6 MN]{.ltr}", "[462 m³]{.ltr}")


def test_which_tower_needs_which_soil():
    """Springs in series, solved the other way: put the need back in."""
    for fixed, mass, need in ((.215, 353e3, 161), (.230, 371e3, 41)):
        f = 1 / math.sqrt(1 / fixed ** 2 + 4 * math.pi ** 2 * mass * 1e4 / (need * 1e9))
        assert f == pytest.approx(1.1 * 11.5 / 60, abs=2.5e-4)
    printed("[161 GN·m/rad]{.ltr}", "[417 t]{.ltr}")


def test_overturning_of_the_24_m_base():
    moment = 1.35 * (136.7 + 3.5 * 1.185)
    assert 0.9 * L.WEIGHT[24] * 12 / moment == pytest.approx(2.74, abs=0.02)
    water = 9.81 * math.pi * 144 * 3.5 / 1e3
    assert (0.9 * 48.2 - water) * 12 / moment == pytest.approx(1.76, abs=0.02)
    assert 95.5 / (48.2 - water) < 3.0       # still inside the kern
    printed("[893 m³]{.ltr}")


def test_reliability_by_simulation():
    rng = np.random.default_rng(1)
    r, s = rng.normal(1.8, .18, 2_000_000), rng.normal(1.0, .30, 2_000_000)
    beta = .8 / math.hypot(.18, .30)
    assert (r < s).mean() == pytest.approx(.5 * math.erfc(beta / 2 ** .5), rel=.03)


def test_weight_span_by_searching_the_low_points():
    w, h, span = 11.0, 22200.0, 300.0
    for d in (0.0, 10.0, 20.0):
        x = np.linspace(-400, 700, 1_100_001)
        # wire from our tower (0, 0) to a neighbour (span, d); its lowest point
        y = w * x * (x - span) / (2 * h) + d * x / span
        low = x[np.argmin(y)]
        assert 2 * low == pytest.approx(span - 2 * h * d / (w * span), abs=.01)
    printed("165", "[22.2 kN]{.ltr}")


def test_angle_tower_by_vectors():
    total = 3 * 38.3 + 16.4                 # three phases and the earth wire
    for deg, kn in ((40, 90), (44, 98), (45, 101), (86, 179), (43, 96)):
        a = math.radians(deg)
        pull = np.array([-1.0, 0.0]) * total + np.array([math.cos(a), math.sin(a)]) * total
        assert np.linalg.norm(pull) == pytest.approx(kn, abs=.6)
        printed(f"[{kn} kN]{{.ltr}}")


def test_leg_force_from_four_legs():
    """Moment about a diagonal: rigid square, legs at distance b/sqrt(2)."""
    m, b = 179.2 * 24, 8.0
    arm = np.array([b / 2 ** .5, 0, 0, -b / 2 ** .5])
    force = m * arm / (arm ** 2).sum()
    assert force.sum() == pytest.approx(0)
    assert force[0] == pytest.approx(380, abs=1)


def test_transformer_slides_before_it_tips():
    weight = 95 * 9.81
    push = weight * .625
    assert push > .3 * weight                       # slides
    assert .3 < 2.25 / 2.0                          # friction below b/2h: slides first
    assert push * 2.0 == pytest.approx(1164, abs=2)
    assert push * 2.0 < weight * 2.25              # and does not tip
    printed("[582 kN]{.ltr}", "2097")


def test_post_forces_and_broms():
    n = 1.2 * .5 * 1.09 * 34.4 ** 2 * L.AREA_T / 1e3
    a = math.radians(25)
    up, side = (1.5 * n * math.cos(a) - 29) / 12, 1.5 * n * math.sin(a) / 12
    assert (up, side) == (pytest.approx(9.4, abs=.05), pytest.approx(5.5, abs=.05))
    # moment about the toe: triangular pressure 3 Kp gamma z d over the depth
    z = np.linspace(0, 2.1, 20001)
    soil = np.trapezoid(3 * 3.0 * 18 * z * .15 * (2.1 - z), z)
    assert soil / (1.2 + 2.1) == pytest.approx(11.4, abs=.06)
    assert soil / (1.2 + 2.1) > 2 * side


def test_layers_in_series():
    assert 5.5 / (2 / 60 + 3.5 / 25) == pytest.approx(31.7, abs=.05)
    # displacement under a unit pressure, metre by metre
    g = np.where(np.arange(5500) < 2000, 60.0, 25.0)
    assert 5.5 / (1e-3 / g).sum() == pytest.approx(31.7, abs=.05)
    assert 8 * 31.7e6 * 12 ** 3 / (3 * .65) / 1e9 == pytest.approx(225, abs=1)
    printed("[225 GN·m/rad]{.ltr}")


def test_exercise_answers():
    # 16: shell use above one means "rejected"
    r, t = 2.0, .036
    stress = 120 / (math.pi * r * r * t) + 5 / (2 * math.pi * r * t)
    crit = .4 * .605 * 210e3 * t / r
    assert stress * (1 / crit + 1 / 345) == pytest.approx(1.10, abs=.005)
    # 18: Miner by hand on the two slopes
    knee = 71 * .4 ** (1 / 3)
    d = 1e6 / (5e6 * (knee / 60) ** 3) + 2e7 / (5e6 * (knee / 35) ** 5)
    assert d == pytest.approx(.84, abs=.005)
    # 32: the top metre is the pedestal only
    assert math.pi * 5.5 ** 2 / 4 == pytest.approx(24, abs=.3)
    printed("[0.84]{.ltr}", "[24 m³]{.ltr}")


def test_soil_from_characteristic_to_design():
    td = math.tan(math.radians(30.8)) / 1.25
    nq = math.tan(math.pi / 4 + math.atan(td) / 2) ** 2 * math.exp(math.pi * td)
    ng = 2 * (nq + 1) * td
    q = 9.19 * 3.5 * nq + .4 * 9.19 * 8.65 * ng
    assert q == pytest.approx(735, abs=6)
    # the pressure in the same case, from the 0.9 weight with water at the surface
    v = .9 * 48.2 - 15.5
    p = v * 1e3 / st.effective_area_circle(12, 190.2 / v)
    assert p == pytest.approx(194, abs=2)
    printed("735", "[194 kPa]{.ltr}", "[25.5°]{.ltr}")
    assert (136.7 + 3.5 * 1.185) / 48.2 == pytest.approx(2.92, abs=.005)


def test_storm_tension_from_the_length_of_the_wire():
    """Same wire on a calm day and in the storm: length of the parabola minus
    the elastic stretch must agree (steel-aluminium wire, 300 m)."""
    def length(h, w):
        return 300 + w ** 2 * 300 ** 3 / (24 * h ** 2) - h * 300 / 26e6

    calm = length(19e3, 11.0)
    q = .545 * (41.1 * 2 ** .11) ** 2
    assert length(L.storm_tension() * 1e3, math.hypot(11, q * .024)) == pytest.approx(calm, abs=1e-4)
    assert L.storm_tension() == pytest.approx(38.3, abs=.05)
    printed("38.3")


def test_mass_of_section_one():
    """Mean ring of a 25 m cone, 50 mm wall, with 12 % fittings."""
    ring = math.pi * ((4.5 + 4.125) / 2 - .05) * .05 * 25 * 7.85
    assert ring * 1.12 == pytest.approx(149, abs=2)
    assert 149 * 9.81 * 1.3 / 2 == pytest.approx(950, abs=1)
    printed("[149 t]{.ltr}", "[950 kN]{.ltr}")


def test_grout_is_too_weak_and_the_bolt_stays_closed():
    ring = math.pi / 4 * (4.7 ** 2 - 3.9 ** 2)
    assert ring == pytest.approx(5.40, abs=.01)
    assert 90 / 1.5 == 60
    assert 1031 < 1250
    printed("[73 MPa]{.ltr}", "[60 MPa]{.ltr}", "[1,031]{.ltr}")


def test_purlin_by_integrating_the_beam():
    """C200: 883 N/m on 5.90 m, simply supported."""
    w, span, i, z = 883.0, 5.90, 320e-8, 32e-6
    x = np.linspace(0, span, 20001)
    m = w * x * (span - x) / 2
    # unit load at midspan
    unit = np.where(x < span / 2, x / 2, (span - x) / 2)
    y = np.trapezoid(m * unit, x) / (210e9 * i)
    assert y * 1e3 == pytest.approx(20.7, abs=.1)
    assert m.max() / z / 1e6 == pytest.approx(120, abs=.6)
    assert y < span / 200


def test_zinc_year_by_year():
    zinc, steel, year = 120.0, 3.0, 0
    while zinc > 1e-9:
        zinc -= 6
        year += 1
    steel -= 2 * .03 * (25 - year)
    assert (year, steel) == (20, pytest.approx(2.70))


def test_slab_steel_by_the_stress_block():
    m, d, fy = 1.8e6, 1.6, 435e6
    a = 2874e-6
    assert a * fy * .9 * d == pytest.approx(m, rel=2e-3)


def test_pile_limit_on_the_test_curve():
    q, short = L.pile_limit()
    assert (q, short) == (pytest.approx(2205, abs=2), pytest.approx(3.6, abs=.05))
    settlement = 6.9 + (q - 1800) / 600 * (15.4 - 6.9)
    assert settlement == pytest.approx(short + 9, abs=.05)
    printed("[2,205 kN]{.ltr}", "[12.6 mm]{.ltr}")


def test_bus_currents_belong_to_chapter_26():
    """Force between two bars, mu0 i^2 / (2 pi d); 2.56 is the peak over the rms."""
    out = (ROOT / "companion" / "ch30" / "expected" / "lessons.txt").read_text(encoding="utf-8")
    assert "12.5" in out and "7.8" in out
    peak = 2.56 * 12.5e3
    force = 2e-7 * peak ** 2 / .5
    assert peak == pytest.approx(32.0e3, rel=2e-3)
    assert force == pytest.approx(410, abs=1)
    printed("[32.0 kA]{.ltr}", "[410 N]{.ltr}")
