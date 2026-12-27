"""Chapter 41 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import math
import pathlib
import random
import statistics as st

import pytest
from scipy import integrate, optimize, stats

from companion.ch41 import lab_d, lessons
from companion.ch41 import sources as src
from plantp import pvcell
from plantp import pvfab as fab

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/41-pv-manufacturing.qmd", *sorted((ROOT / "chapters/41").glob("_41-*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")
CH10 = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "chapters/10").glob("_10-*.qmd")))
OUT = ROOT / "companion/ch41/expected/lessons.txt"
LINES = {}
for ln in OUT.read_text(encoding="utf-8").splitlines():
    if ": " in ln and not ln.startswith("#"):
        k, v = ln.split(": ", 1)
        LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


# ------------------------------------------------------------------ the cell
def test_inputs_are_those_of_chapter_10():
    for part in ("41.96", "13.11", "49.90", "13.98", "42.2", "43.3", "22.5"):
        assert part in CH10, part
    printed("[41.96 V]", "[13.11 A]", "[49.90 V]", "[13.98 A]")


def test_budget_steps_multiply_to_the_label():
    p = 2.278 * 1.134 * 10 * 43.3 * .761 * .893
    assert p == pytest.approx(760, abs=2)
    p *= .923 * 42.2 / 43.3 * .693 / .761
    assert p == pytest.approx(623, abs=2)
    assert 760 - 58 - 18 - 61 - 33 - 37 - 3 == 550
    printed("702\\times42.2/43.3=684", "684\\times0.693/0.761=623")


def test_diffusion_length_by_random_walk():
    """Steps of one unit in 1-D: D = 1/2 per time step; the walker dies with
    probability 1/tau a step. The mean square distance is 2 D tau = 2 L^2."""
    rng, tau, sq = random.Random(41), 100, []
    for _ in range(12000):
        x = 0
        while rng.random() > 1 / tau:
            x += rng.choice((-1, 1))
        sq.append(x * x)
    assert math.sqrt(st.mean(sq) / 2) == pytest.approx(math.sqrt(.5 * tau), rel=.04)
    assert 1e4 * math.sqrt(27 * 100e-6) == pytest.approx(520, abs=1)
    printed("520\\ \\mu\\text{m}")


def test_voltage_balances_the_leaks():
    leaks = [5.9, 9, 22, 30, 15]
    kt = 1.380649e-23 * 298.15 / 1.602176634e-19

    def solve(total):
        return optimize.brentq(lambda v: total * 1e-15 * (math.exp(v / kt) - 1) - 42.2e-3, .4, .9)
    base = solve(sum(leaks))
    assert base == pytest.approx(.693, abs=.0005)
    gain = [1000 * (solve(sum(leaks) - x) - base) for x in leaks[1:]]
    assert gain == pytest.approx([3.0, 8.0, 11.7, 5.2], abs=.06)
    assert 1000 * (solve(5.9) - base) == pytest.approx(67.6, abs=.2)
    assert solve(51.9) == pytest.approx(.705, abs=.001)
    printed("[11.7]", "[67.6]", "705\\ \\text{mV}", "2.47\\ \\text{mV}")
    assert 1000 * (solve(74.4) - base) == pytest.approx(2.47, abs=.01)


def test_grid_optimum_by_search_and_heat_by_integral():
    rho, j, v, w = 120, .0395, .58, .0015

    def loss(s):
        heat = 2 * integrate.quad(lambda x: rho * (j * x) ** 2, 0, s / 2)[0]
        return w / s + heat / (j * v * s)
    best = optimize.minimize_scalar(loss, bounds=(.03, .3), method="bounded")
    assert best.x == pytest.approx(.103, abs=.0006)
    assert 100 * best.fun == pytest.approx(2.18, abs=.01)
    assert w / best.x == pytest.approx(2 * (best.fun - w / best.x), rel=.01)
    printed("0.103\\ \\text{cm}", "2.18\\,\\%")


def test_ingot_by_freezing_layer_by_layer():
    def at(k, g, n=40000):
        melt, amount = 1.0, 1.0
        for _ in range(int(g * n)):
            amount -= k * amount / melt / n
            melt -= 1 / n
        return k * amount / melt / k
    for g, times in ((.5, 2), (.75, 4), (.9, 10)):
        assert at(1e-5, g) == pytest.approx(times, rel=.01)
    assert at(.008, .64) == pytest.approx(2.75, rel=.02)
    assert at(.8, .9) == pytest.approx(1.58, abs=.01)


def test_cracked_wafers_and_silicon():
    assert 1 - stats.binom.pmf(0, 72, .0005) == pytest.approx(.035, abs=.0005)
    assert 331.2 * .0205 * 2.33 == pytest.approx(15.8, abs=.05)
    printed("0.9995^{72}=0.965")


def test_binning_by_drawing_cells():
    rng = random.Random(7)
    cells = [rng.gauss(14.0, .08) for _ in range(60000)]
    def moved(shift):
        return st.mean(math.floor(c / .1) != math.floor((c * (1 + shift) + rng.gauss(0, .02)) / .1) for c in cells)
    assert moved(0) == pytest.approx(.16, abs=.01)
    assert moved(.005) == pytest.approx(.69, abs=.02)


def test_shape_step_and_shares_free_of_order():
    """Fill factor from the curve itself (search), not from Green's formula."""
    kt = 1.380649e-23 * 298.15 / 1.602176634e-19

    def ff(voc, n):
        a = n * kt
        f = lambda v: v * (1 - math.expm1(v / a) / math.expm1(voc / a)) / voc
        return -optimize.minimize_scalar(lambda v: -f(v), bounds=(.4, voc), method="bounded").fun
    assert ff(.761, 1) == pytest.approx(.856, abs=.002)
    assert ff(.761, 2 / 3) == pytest.approx(.893, abs=.003)
    assert ff(.693, 1) == pytest.approx(.846, abs=.002)
    assert 623 / .893 * (.856 - .846) == pytest.approx(7, abs=.5)
    parts = [.761 / .693, 1 / .923, 590 / 553.1, .893 / .846, 43.3 / 42.2, 553.1 / 550]
    total = sum(math.log(x) for x in parts)
    assert [100 * math.log(x) / total for x in parts] == pytest.approx([29, 25, 20, 17, 8, 2], abs=.6)


def test_contact_share_grows_with_its_own_total():
    good = .001 * .103 / .003
    bad = 10 * good
    assert good == pytest.approx(.034, abs=.001) and good / .64 == pytest.approx(.05, abs=.005)
    assert bad / (.64 + bad - good) == pytest.approx(.36, abs=.005)
    assert (.64 + bad - good) / .64 == pytest.approx(1.48, abs=.01)


def test_low_light_and_spread_of_cells():
    """The shunted cell: 300 ohm cm2, at one sun and at a fifth."""
    kt = 1.380649e-23 * 298.15 / 1.602176634e-19

    def p(sun, shunt):
        f = lambda v: v * (.0422 * sun - 81.9e-15 * math.expm1(v / kt) - v / shunt)
        return -optimize.minimize_scalar(lambda v: -f(v), bounds=(.3, .69), method="bounded").fun
    full, low = p(1, 300) / p(1, 5000), p(.2, 300) / p(.2, 5000)
    assert 1 - full == pytest.approx(.045, abs=.006)
    assert 1 - low == pytest.approx(.21, abs=.03)


def test_classes_of_sorted_and_random_modules():
    rng = random.Random(11)
    cells = sorted(rng.gauss(552.5 / 72, .013 * 552.5 / 72) for _ in range(72 * 4000))
    sort_ = [sum(cells[k:k + 72]) for k in range(0, len(cells), 72)]
    rng.shuffle(cells)
    mix = [sum(cells[k:k + 72]) for k in range(0, len(cells), 72)]

    def share(x, lo, hi):
        return 100 * sum(lo <= v < hi for v in x) / len(x)
    assert share(mix, 550, 555) == pytest.approx(99.7, abs=.4)
    assert [share(sort_, 0, 545), share(sort_, 545, 550), share(sort_, 550, 555)] == pytest.approx([15, 22, 27], abs=1.2)


def test_implied_voltage_by_multiplying_the_carriers():
    """0.8 % loss of carriers per second summed in steps, then np against ni^2."""
    gen, n, dt = 42.2e-3 / 1.602176634e-19 / .016, 0.0, 1e-6
    for _ in range(8000):
        n += dt * (gen - n * (1000 + 2 * 10 / .016))
    assert n == pytest.approx(7.3e15, rel=.01)
    assert .02569 * math.log(n * (1e16 + n) / 9.65e9 ** 2) == pytest.approx(.718, abs=.001)
    printed("7.3\\times10^{15}", "0.718")


# ---------------------------------------------------------------- the module
def test_ctm_chain_adds_up():
    assert 553.2 - 8.3 + 8.2 - 2.5 - .55 - .05 == pytest.approx(550, abs=.05)
    assert 550 / 553.2 == pytest.approx(.994, abs=.0005)


def test_clamp_by_numerical_beam():
    q, length = 2400 * 1.134, 2.278

    def worst(a):
        def m(x):
            r = q * length / 2
            return -q * x * x / 2 + (r * (x - a) if x > a else 0)
        return max(abs(m(i * length / 4000)) for i in range(2001))
    grid = [i / 1000 for i in range(150, 260)]
    best = min(grid, key=lambda f: worst(f * length))
    assert best == pytest.approx(.207, abs=.0015)
    assert worst(.207 * length) == pytest.approx(303, abs=1)
    assert worst(0) == pytest.approx(1765, abs=1)
    assert worst(.1 * length) == pytest.approx(1059, abs=2)
    printed("[472]", "[1059 N·m]")


def test_line_diode_and_insulation():
    assert 22 * 3600 / 30 * .85 * .985 == pytest.approx(2210, abs=1)
    assert 70 + 17.475 * .45 * 9 == pytest.approx(141, abs=.5)
    assert 70 + 17.475 * .45 * 15 == pytest.approx(188, abs=.5)
    assert 1 / sum(1 / 400e6 for _ in range(10920)) == pytest.approx(36630, abs=1)
    made = 655.2 * .95
    assert made * 95 / 1000 == pytest.approx(59.1, abs=.1)
    assert (made * 2 + 655.2 * .05 * .95 * 95) / 1000 == pytest.approx(4.2, abs=.05)


# -------------------------------------------------------- the file and the label
def flash_file():
    """The lot read again with nothing but split(): (sequence, serial, power) of
    the usable rows and the golden checks, without lab_d."""
    good, golden, bad, seen = [], [], 0, set()
    lines = lab_d.DATA_FILE.read_text(encoding="utf-8").splitlines()
    head = next(k for k, ln in enumerate(lines) if ln.startswith("serial"))
    names = lines[head].split(",")
    for ln in lines[head + 1:]:
        row = dict(zip(names, ln.split(",")))
        serial, power = row["serial"], row["pmax_w"]
        if "GOLD" in serial.upper():
            golden.append((int(row["seq"]), float(power)))
        elif serial in seen or "" in list(row.values())[:6] or float(power) < 100:
            bad += 1
        else:
            seen.add(serial)
            good.append((int(row["seq"]), serial, float(power)))
    return good, golden, bad


def test_drift_and_labels_recounted_from_the_file():
    good, gold, bad = flash_file()
    assert (len(good), len(gold), bad) == (2997, 30, 5)
    before = [p for s, p in gold if s < 2400]
    after = [p for s, p in gold if s >= 2400]
    assert len(before) == 24 and len(after) == 6
    limit = 3 * st.stdev(before)
    assert max(abs(p - st.mean(before)) for p in before) < limit < min(abs(p - st.mean(before)) for p in after)
    shift = st.mean(after) - st.mean(before)
    assert shift == pytest.approx(2.52, abs=.01)
    late = [p for s, _, p in good if s >= 2400]
    between = [p for s, _, p in good if 2300 <= s < 2400]
    assert (len(late), len(between)) == (599, 100)
    ratio = st.mean(after) / st.mean(before)

    def moved(x):
        return sum(p // 5 != p / x // 5 for p in late if p > 400)
    assert moved(ratio) == 269
    band = 2 * st.stdev(before) * math.sqrt(1 / 24 + 1 / 6)
    assert band == pytest.approx(.34, abs=.006)
    assert (moved(1 + (shift - band) / 551), moved(1 + (shift + band) / 551)) == (236, 301)
    # the counts of the decision box
    fixed = [(s, p / ratio if s >= 2400 else p) for s, _, p in good]
    assert sum(p < 550 for _, _, p in good) == 160
    assert sum(p < 550 for _, p in fixed) == 208
    assert st.mean(p for _, _, p in good) == pytest.approx(552.7, abs=.05)
    assert st.mean(p for _, p in fixed) == pytest.approx(552.2, abs=.05)
    x = [p for _, p in fixed]
    med = st.median(x)
    mad = st.median(abs(v - med) for v in x)
    odd = [s for s, p in fixed if abs(p - med) > 3.5 * 1.4826 * mad]
    assert (len(odd), sum(s < 2300 for s in odd)) == (12, 9)
    printed("۲۶۹", "[2.52 W]", "۲۰۸", "۶۹۹")


# ------------------------------------------------- one weak module, two routes
IL, I0, A, RS, RSH = (lambda m: (m.i_l, m.i_0, m.a, m.r_s, m.r_sh))(pvcell.fit(pvcell.PVM_550_DS))


def amps(v, light=1.0, rsh=RSH):
    """Module current by bisection on the diode equation (no Lambert W)."""
    def f(i):
        return light * IL - I0 * (math.exp(min((v + i * RS) / A, 700)) - 1) - (v + i * RS) / rsh - i
    return optimize.brentq(f, -400, 20)


def volts(i, light=1.0):
    if light * IL * RSH / (RSH + RS) <= i:
        return -1.5                                     # three diodes of 0.5 V
    return max(optimize.brentq(lambda v: amps(v, light) - i, -5, 60), -1.5)


def test_weak_module_alone_and_with_209_other_strings():
    best = -optimize.minimize_scalar(lambda v: -v * amps(v), bounds=(35, 48), method="bounded").fun

    def alone(d):
        grid = [11 + .05 * k for k in range(56)]
        return 26 * best - max(i * (25 * volts(i) + volts(i, 1 - d)) for i in grid)

    def shared(d, n=210):
        # weak string at the common voltage u: find its current, add the others
        def total(u):
            i = optimize.brentq(lambda x: 25 * volts(x) + volts(x, 1 - d) - u, 1, 13.95, xtol=1e-4)
            return u * ((n - 1) * amps(u / 26) + i)
        grid = [26 * (41.6 + .05 * k) for k in range(14)]
        return n * 26 * best - max(total(u) for u in grid)
    assert alone(.07) == pytest.approx(181, abs=3)
    assert alone(.5) == pytest.approx(570, abs=2)
    assert shared(.07) == pytest.approx(296, abs=5)
    assert shared(.5) == pytest.approx(913, abs=5)
    base = pvcell.fit(pvcell.PVM_550_DS)
    assert lessons.parallel_loss(base, .5) == pytest.approx(shared(.5), abs=5)
    # energy route: 25 modules carry the voltage of 26 and of the three diodes
    v = (26 * 41.96 + 1.5) / 25
    assert best + 1.5 * amps(v) + 25 * (best - v * amps(v)) == pytest.approx(shared(.5), rel=.03)
    printed("[570 W]", "[910 W]", "[6.4 %]")


def test_weak_half_cell_total_is_own_plus_extra():
    """24 half cells in series, straight from the curves by a grid in current."""
    sound = lab_d.cell_string([1.0])[0]
    pc = max(sound.v(i) * i for i in [k * .001 for k in range(5000, 6990)])
    for d, total, own in ((.10, 2.0, .42), (.20, 9.1, .83)):
        weak = lab_d.cell_string([1 - d])[0]
        grid = [k * .001 for k in range(4000, int(weak.isc * 1000))]
        best = max(i * (23 * sound.v(i) + weak.v(i)) for i in grid)
        got = 100 * (1 - best / (24 * pc))
        mine = 100 * (pc - max(i * weak.v(i) for i in grid)) / (24 * pc)
        assert got == pytest.approx(total, abs=.05)
        assert mine == pytest.approx(own, abs=.02)
        assert 100 * fab.cell_mismatch_loss(lab_d.cell_string([1.0] * 23 + [1 - d])) == pytest.approx(got - mine, abs=.08)
    printed("[2.0 %]", "[9.1 %]")


def test_spread_of_modules_in_energy():
    for s, mwh in ((.3, 11), (.7, 60), (2, 490), (3, 1100)):
        assert 11.25 * (s / 100) ** 2 * 108360 == pytest.approx(mwh, rel=.03)


def test_chance_flags_and_robust_scale():
    assert 2 * stats.norm.sf(3.5) * 2997 == pytest.approx(1.4, abs=.02)
    assert 1 / stats.norm.ppf(.75) == pytest.approx(1.4826, abs=.0001)
    x = [552, 551, 553, 550, 552, 554, 541, 551, 553]
    assert (541 - st.mean(x)) / st.stdev(x) == pytest.approx(-2.5, abs=.05)
    assert (541 - 552) / 1.4826 == pytest.approx(-7.4, abs=.05)


def test_series_resistance_from_two_curves():
    """Two curves by bisection; equal distance below the short-circuit current.
    The shunt resistance of the module grows as the light falls (chapter 10)."""
    dim = RSH / .6
    gap = amps(0) - amps(0, .6, dim)
    rs = []
    for share in (.6, .7, .8):
        low = share * amps(0, .6, dim)
        v1 = optimize.brentq(lambda v: amps(v) - (low + gap), 10, 49)
        v2 = optimize.brentq(lambda v: amps(v, .6, dim) - low, 10, 49)
        rs.append((v2 - v1) / gap)
    assert gap == pytest.approx(5.59, abs=.02)
    assert st.mean(rs) == pytest.approx(.19, abs=.005)


def test_two_testers_and_reading_corrected_to_stc():
    assert 6 * math.hypot(.57, .77) / 5 == pytest.approx(1.15, abs=.01)
    assert 6 * math.hypot(.57, .14) / 5 == pytest.approx(.70, abs=.01)
    assert 540 * 1000 / 985 / (1 - .0035 * 2) == pytest.approx(552.1, abs=.05)
    printed("552.1")


def test_sample_mean_by_drawing_laboratories():
    rng = random.Random(3)
    for n, u in ((12, 9.2), (100, 8.8)):
        means = [rng.gauss(0, 4.4) + rng.gauss(0, 4.6 / math.sqrt(n)) for _ in range(60000)]
        assert 2 * st.pstdev(means) == pytest.approx(u, abs=.1)


# ------------------------------------------------------------------ the years
def test_damp_heat_and_cycles():
    k = 8.617e-5
    def years(e, rh):
        return 1000 * math.exp(e / k * (1 / 308.15 - 1 / 358.15)) * (85 / rh) ** 3 / 8760
    got = [years(e, rh) for e in (.5, .7, .9) for rh in (60, 30)]
    assert got == pytest.approx([4.5, 36, 12.9, 103, 36.8, 295], rel=.01)
    assert 200 * (125 / 40) ** 2 / 365 == pytest.approx(5.4, abs=.06)
    printed("12.9")


def test_order_of_the_arguments_of_peck():
    """Exercise 41.14: 50 C and 40 % humidity, written out here."""
    hot = math.exp(.6 / 8.617e-5 * (1 / 323.15 - 1 / 358.15))
    wet = (85 / 40) ** 3
    assert (hot, wet) == (pytest.approx(8.2, abs=.05), pytest.approx(9.6, abs=.05))
    assert lessons.peck(.6, 40, 50) == pytest.approx(hot * wet, rel=1e-9)
    assert lessons.peck(.6, 50, 40) != pytest.approx(hot * wet, rel=.01)
    out = "\n".join(lessons.OUT) or OUT.read_text(encoding="utf-8")
    lessons.OUT.clear()
    lessons.exercises()
    line = next(x for x in lessons.OUT if x.startswith("x peck"))
    lessons.OUT.clear()
    assert out and float(line.split("years=")[1]) == pytest.approx(1000 * hot * wet / 8760, rel=1e-4)
    printed("A=79", "[9.0]")


def test_ranges_of_the_accelerated_tests():
    k = 8.617e-5

    def years(m, tf):
        return 1000 * math.exp(.7 / k * (1 / (tf + 273.15) - 1 / 358.15)) * (85 / 45) ** m / 8760
    assert [years(2, 35), years(3, 35), years(4, 35), years(3, 45)] == pytest.approx([16, 31, 58, 13], abs=.6)
    assert 200 * (125 / 55) ** 1.5 / 365 == pytest.approx(1.9, abs=.05)
    assert 200 * (125 / 35) ** 2.5 / 365 == pytest.approx(13, abs=.3)


def test_no_failure_bound_and_warranty():
    for n, p in ((8, .312), (60, .0487), (299, .00997)):
        assert (1 - p) ** n == pytest.approx(.05, abs=.001)
    assert 2 * math.sqrt(2 * .64 + 1 / 20) == pytest.approx(2.3, abs=.02)
    assert 2 * math.sqrt(.09 + 1 / 20) == pytest.approx(.75, abs=.005)
    assert 2 * math.sqrt(2 * .64) > 1 > 2 * math.sqrt(.09 + 1 / 10)


def test_light_loss_year_by_year():
    pv = sum(.011 * 108360 * .070 / 1.07 ** y for y in range(1, 26))
    assert pv == pytest.approx(972, abs=1)
    aged = sum(.011 * 108360 * .070 * (1 - .005 * (y - 1)) / 1.07 ** y for y in range(1, 26))
    assert aged == pytest.approx(930, abs=1)
    printed("[972 k u]", "[930 k u]", "=619\\ \\text{k u}")
    assert .007 / .011 * pv == pytest.approx(619, abs=1)


def test_project_sheet():
    good, bad = [551.2, 550.8, 551.1, 550.9, 551.3], [549.4, 549.2, 549.5]
    assert st.mean(bad) - st.mean(good) == pytest.approx(-1.69, abs=.005)
    assert 3 * st.stdev(good) == pytest.approx(.62, abs=.005)
    u = 2 * math.hypot(.008 * 549, 2.57 / math.sqrt(12))
    assert (549 - u, 549 + u) == pytest.approx((540.1, 557.9), abs=.05)
    one = stats.binom.sf(1, 31, .005)
    assert 1 - (1 - one) ** 5 == pytest.approx(.052, abs=.0005)
    printed("۳۰۰ ماژول قطعی", "[−1.69 W]", "5.2\\,\\%")


def test_plant_inputs():
    assert src.MODULES_PLANT == 10 * 21 * 20 * src.PLANT["modules_string"]
    assert src.PLANT["inverter_mppt_v"] == (933.0, 1300.0)


# -------------------------------------------------------------- the site
def test_site_numbers():
    assert 1 - .95 ** 5 == pytest.approx(.226, abs=.001)
    assert [math.ceil(math.log(.05) / math.log(1 - p)) for p in (.02, .01, .005)] == [149, 299, 598]
    assert stats.binom.sf(1, 31, .005) == pytest.approx(.011, abs=.001)
    assert stats.binom.sf(1, 31, .08) == pytest.approx(.72, abs=.005)
    assert [n * v * (1 + .0027 * 40) for v in (49.90, 50.42) for n in (26, 27)] == pytest.approx([1438, 1493, 1452, 1508], abs=1)
    assert 40 * .175 == pytest.approx(7) and 40 * 67.8 == pytest.approx(2712)
    # clamps 100 mm from the ends: numerical sum of the forces to the right of the middle
    q, length = 2400 * 1.134, 2.278
    mid = q * length / 2 * (length / 2 - .1) - sum(q * length / 2000 * (k + .5) * length / 2000 for k in range(1000))
    assert mid == pytest.approx(1455, abs=2)
    # potential of 26 modules in a floating string at 1091 V: those below -300 V
    assert sum(-545.5 + (k + .5) * 1091 / 26 < -300 for k in range(26)) == 6
