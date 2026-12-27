"""Chapter 48 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import itertools
import math
import pathlib
import random
import re

import numpy as np
import pytest

from companion.ch48 import lessons as le
from plantp import hwmfg

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = [ROOT / "chapters/48-instrumentation-network-manufacturing.qmd",
         *sorted((ROOT / "chapters/48").glob("_48-[rxyz]*.qmd"))]
TEXT = "\n".join(p.read_text(encoding="utf-8") for p in FILES).replace("\u00a0", " ")


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


@pytest.fixture(scope="module")
def lines():
    """Run every section afresh (no file is read)."""
    le.OUT.clear()
    for fn in (le.scene, le.stations, le.scale, le.points, le.budgets, le.interval, le.asfound, le.metering,
               le.checkmeter, le.ct, le.profile, le.power, le.cabinet, le.fibre, le.start, le.cover, le.extra):
        fn()
    out = {}
    for ln in le.OUT:
        k, v = ln.split(": ", 1)
        out[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)
    return out


def ends_line(p_true, lo, hi):
    """Straight line through (4 mA, lo) and (20 mA, hi), solved as a system."""
    ma = np.interp(p_true, [-10, 120], [4, 20])
    a, b = np.linalg.solve([[4, 1], [20, 1]], [lo, hi])
    return a * ma + b


def test_wrong_card_is_right_only_at_full_power():
    hi = le.WRONG[1]
    assert ends_line(100, 0, hi) == pytest.approx(100)
    assert ends_line(-0.5, 0, hi) == pytest.approx(8.64, abs=.01)
    diff = [abs(ends_line(p, 0, hi) - p) for p in range(-10, 121)]
    assert sum(d < 1e-6 for d in diff) == 1
    printed("8.6 MW", "118.18", "101.5", "[59.1]", "[118.2]")


def test_year_from_the_text_by_adding_hours():
    """Scene card on 8,760 invented hours with the printed yearly energy; the shape must not matter."""
    good = le.YEAR
    printed(f"{good}")
    said = float(re.search(r"\[(3\d\d) GWh\]", TEXT).group(1))
    rng = np.random.default_rng(1)
    for p in (rng.uniform(0, 68, 8760), 101 * rng.beta(.5, 1, 8760)):
        p += good * 1000 / 8760 - p.mean()
        s = sum(ends_line(x, 0, le.WRONG[1]) for x in p) / 1000
        assert round(s) == said
        assert round(100 * (s / good - 1)) == 18
    printed("۱۸ درصد")


def test_card_against_owner_chapter():
    t34 = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters/34").glob("_34-r*.qmd"))
    assert "جمع [222]" in t34 and "به [319]" in t34 and "465" in t34
    t37 = (ROOT / "chapters/37/_37-zz-studio.qmd").read_text(encoding="utf-8")
    assert "−10 MW" in t37 and "120 MW" in t37


def test_root_of_squares_by_drawing():
    random.seed(4)
    lim = (.2, .2, .2, .1706)
    n = 40000
    ms = sum(sum(random.uniform(-a, a) for a in lim) ** 2 for _ in range(n)) / n
    assert 2 * math.sqrt(ms) == pytest.approx(.446, rel=.02)
    same = [sum([random.choice((-10, 10))] * 4) for _ in range(100)]
    assert {abs(x) for x in same} == {40}
    printed("0.39\\ \\text{MW}")


def test_drift_by_walking_day_by_day(lines):
    err, day = .02, 0
    while err < .15:
        err += .04 / 365
        day += 1
    assert day / 365 == pytest.approx(float(lines["own"]["years"]), abs=.01)
    d = next(k for k in range(731) if 2.8 * k / 730 > 1.5)
    assert d == 392 and 730 - 391 == 339
    printed("3.25", "=391", "۳۳۹")


def meter(currents, volts=(1, 1, 1), phi=math.acos(.95), n=720):
    """Mean of the sum of v*i over one period; currents: (phase, sign)."""
    t = np.arange(n) * 2 * math.pi / n
    p = 0
    for k, (ph, sg) in enumerate(currents):
        v = volts[k] * np.cos(t - k * 2 * math.pi / 3)
        p = p + v * sg * np.cos(t - ph * 2 * math.pi / 3 - phi)
    return p.mean()


@pytest.mark.parametrize("pf", [1.0, .95, .6])
def test_reversed_transformer_by_waves(pf):
    phi = math.acos(pf)
    good = meter([(0, 1), (1, 1), (2, 1)], phi=phi)
    assert meter([(0, 1), (1, 1), (2, -1)], phi=phi) / good == pytest.approx(1 / 3)
    assert meter([(0, 1), (2, 1), (1, 1)], phi=phi) / good == pytest.approx(0, abs=1e-9)
    assert meter([(0, 1), (1, 1), (2, 1)], (1, 1, 0), phi) / good == pytest.approx(2 / 3)


def test_one_phase_shift_can_be_negative():
    good = meter([(0, 1), (1, 1), (2, 1)])
    assert meter([(1, 1), (2, 1), (0, 1)]) / good < 0


def test_difference_limit():
    e = np.linspace(-.2, .2, 41)
    assert max(abs(a - b) for a, b in itertools.product(e, e)) == pytest.approx(.4)
    for shared in (.5, -1):
        assert (1 + shared) - (1 + shared) == 0


def test_two_supplies_by_simulated_years():
    """Second failure while the first is still unseen: rates proportional to the wait."""
    lam, rng = 1 / 20, np.random.default_rng(7)
    hits, n = 0, 400_000
    a, b = rng.exponential(1 / lam, n), rng.exponential(1 / lam, n)
    hits = ((a < 1) & (b < 1)).mean()                     # both within one inspection year
    assert hits == pytest.approx(2 * lam * lam * .5, rel=.1)
    assert (365 / 2) / 3 == pytest.approx(60.8, abs=.1)


def test_start_clock_step_by_step():
    own = dict(core=3, clock=15, server=4, ring=4, gateway=2, historian=2)
    need = dict(core=(), clock=(), server=("core",), ring=("core",), gateway=("ring",), historian=("server", "clock"))
    left, done = dict(own), {}
    for minute in range(1, 40):
        going = [k for k in left if k not in done and all(done.get(j, 99) < minute for j in need[k])]
        for k in going:
            left[k] -= 1
            if left[k] == 0:
                done[k] = minute
    assert done["historian"] == 17 and done["server"] == 7 and done["gateway"] == 9


def test_poe_last_devices_and_port_power():
    assert le.refused(["AP", "CAM1", "CAM2", "CAM4", "PTZ"]) == ["PTZ"]
    assert le.refused(["PTZ", "CAM1", "CAM2", "AP", "CAM4"]) == ["AP", "CAM4"]
    # class power at the port: 0.35 A at 44 V and 0.6 A at 50 V; cable 20 and 12.5 ohm at most
    port = [(44 * .35, 44 * .35 - 20 * .35 ** 2), (50 * .6, 50 * .6 - 12.5 * .6 ** 2)]
    assert [round(d, 1) for _, d in port] == [12.9, 25.5]
    assert 4 * port[0][0] + port[1][0] == pytest.approx(91.6) and 4 * port[0][0] > 60
    printed("[77.1 W]", "[92 W]", "[61.6 W]")


def test_nightly_comparison_wait():
    random.seed(2)
    w = [90 - random.uniform(0, 90) for _ in range(20000)]
    assert sum(w) / len(w) == pytest.approx(45, rel=.02)


def test_form_check_cannot_see_the_scene():
    found = hwmfg.check_tags(le.tag_rows(), le.UNITS)
    assert {a for a, _ in found} == {"POC.Q", "T05.WS", "MET1.POA", "TX1.OIL"}


def test_five_checks_cover_the_eight_faults(lines):
    """The printed coverage table, read from the chapter, gives the same answer."""
    fa = {c: i for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
    block = TEXT.split("| وارسی | چه می‌بیند؟ |")[1].split(": عددها شماره")[0]
    rows = [ln for ln in block.splitlines() if ln.startswith("|") and "--" not in ln]
    sees = [{fa[c] for c in ln.split("|")[2] if c in fa} for ln in rows]
    assert len(sees) == 7
    full = set(range(1, 9))
    sizes = [k for k in range(1, 8) if any(set().union(*c) == full for c in itertools.combinations(sees, k))]
    assert min(sizes) == 5 == int(lines["cover"]["tests"])


def coverage():
    fa = {c: i for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
    block = TEXT.split("| وارسی | چه می‌بیند؟ |")[1].split(": عددها شماره")[0]
    rows = [ln.split("|") for ln in block.splitlines() if ln.startswith("|") and "--" not in ln]
    return {r[1].strip(): {fa[c] for c in r[2] if c in fa} for r in rows}


def test_comparison_at_full_power_sees_what_moves_the_number():
    """Push 100 MW through each planted fault and compare with the other meters (agreement 1 %)."""
    def path(ratio=1., offset=0., extra_ohm=0., card=(-10, 120), gain=1., other_end=0.):
        p = ratio * 100 + offset
        ma = min(4 + 16 * (p + 10) / 130, (24 - 12) / (250 + extra_ohm) * 1000)
        return (ends_line((ma - 4) / 16 * 130 - 10, *card)) * gain - other_end
    shown = {1: path(ratio=1 / 3), 2: path(offset=.65), 3: path(extra_ohm=600), 4: path(card=(0, le.WRONG[1])),
             5: path(gain=1000), 6: path(other_end=.49), 7: path(), 8: path()}
    seen = {k for k, v in shown.items() if abs(v - 100) > 1}
    row = next(v for k, v in coverage().items() if "توان کامل" in k)
    assert seen == row
    table = TEXT.split("| | ایستگاه |")[1].split("tbl-ch48-stations")[0]
    for k in (1, 2, 3, 6):
        assert f"[{round(shown[k], 2 if k == 2 else 1)}]" in table, (k, shown[k])


def test_low_operating_point_sees_the_scene_card_but_not_a_scale_fault():
    assert abs(ends_line(-.5, 0, le.WRONG[1]) + .5) > 1
    assert abs(-.5 / 3 + .5) < 1


def test_link_and_cabinet(lines):
    assert .35 * .71 + 1 + .2 == pytest.approx(1.4485)
    assert 1 - 10 ** -.15 == pytest.approx(.29, abs=.003)
    assert lines["hours bare"]["over50"] == "425" and lines["hours bare"]["over55"] == "52"
    printed("۴۲۵ ساعت", "۵۲ ساعت")


def test_sheet_hw001():
    assert 4 + 16 * 1000 / 1600 == 14 and (14 - 4) / 16 * 1500 == 937.5
    assert .79 / .9375 == pytest.approx(.843, abs=.001)
    assert 40 + 90 / (5.5 * 1.8) + 10 == pytest.approx(59.1, abs=.05)
    printed("937.5", "0.843", "59.1 °C", "51.1 °C", "56.1 °C", "HW-001")


def test_two_meter_arrangements():
    """Largest difference of two healthy paths, by trying every corner; a shared transformer cancels."""
    def path(ct, vt, m):
        return ct + vt + m
    e = (-.2, .2)
    shared = max(path(c, v, a) - path(c, v, b) for c, v, a, b in itertools.product(e, repeat=4))
    separate = max(path(*x[:3]) - path(*x[3:]) for x in itertools.product(e, repeat=6))
    vt_only = max(path(c, v, a) - path(d, v, b) for c, d, v, a, b in itertools.product(e, repeat=5))
    assert (round(shared, 6), round(separate, 6), round(vt_only, 6)) == (.4, 1.2, .8)
    rng = np.random.default_rng(3)
    assert 2 * rng.uniform(-.2, .2, (200_000, 6)).sum(axis=1).std() == pytest.approx(.49 * 2 / math.sqrt(3), rel=.02)
    day = next(d for d in range(400) if .0112 * (d - 30) > 1.2)
    assert day == 138                                   # crossed during day 137 to 138
    printed("[0.28]{.ltr} | [0.49]", "[0.4]{.ltr} | [1.2]", "روز ۱۳۷")
    t23 = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters/23").glob("*.qmd"))
    assert "sec-ch23-g-metering" in t23


def test_wrong_sign_of_a_phase_at_night():
    """At power factor 0.24 a small angle error turns the sign of a healthy phase; near one it does not."""
    err = math.radians(15)
    assert math.cos(math.acos(.24) + err) < 0 < math.cos(math.acos(.98) + err)


def test_dew_point_by_search():
    def sat(t):
        return 6.1094 * math.exp(17.625 * t / (t + 243.04))
    td = min((abs(sat(x / 100) - .5 * sat(30)), x / 100) for x in range(0, 3000))[1]
    assert td == pytest.approx(18.4, abs=.06)
    def wall(inside, outside):
        return (inside + outside) / 2
    assert wall(16, 14) < td and wall(td + .5, 14) < td and wall(22.95, 14) >= td - .01
    printed("[18.4 °C]", "22.8")


def test_loop_voltage_by_kirchhoff():
    ohm = 2 * 2400 * .0178 / .5
    left = {i: 24 - 4 - i / 1000 * (ohm + 250) for i in (12, 22)}
    assert left[22] == pytest.approx(10.7, abs=.05) and left[12] > 12
    stuck = max(i / 100 for i in range(400, 2201) if 24 - 4 - i / 1e5 * (ohm + 250) >= 12)
    assert (stuck - 4) / 16 * 1600 == pytest.approx(1500, abs=2)
    thick = 24 - 4 - .022 * (ohm / 2 + 250)
    printed(f"[{thick:.1f} V]")


def test_annual_balance_from_the_printed_table():
    block = TEXT.split("| کنتور توربین‌ها |")[1].split("tbl-ch48-balance")[0]
    v = [float(x.replace("−", "-")) for x in re.findall(r"\[([−\d.]+)\]", "[193.9]" + block.split("]", 1)[1])]
    tur, st, pv, sp, lost, sl, own, exp, poc, sm = v
    assert exp == pytest.approx(tur + pv + lost + own, abs=.006)
    assert (st, sp, sl, sm) == (pytest.approx(.01 * tur, abs=.01), pytest.approx(.005 * pv, abs=.01),
                                pytest.approx(-.1 * lost, abs=.01), pytest.approx(.0035 * poc, abs=.01))
    u = math.sqrt(st ** 2 + sp ** 2 + sl ** 2 + sm ** 2)
    assert exp - poc < u and u == pytest.approx(2.33, abs=.01)


def test_two_wind_sensors_by_drawing():
    """Each fails unseen in 10 % of years at a random time; how often are both blind at a random moment?"""
    rng = np.random.default_rng(6)
    n = 2_000_000
    fail = np.where(rng.random((2, n)) < .1, rng.random((2, n)), 2)
    need = rng.random(n)
    assert (fail[0] < need).mean() == pytest.approx(.05, rel=.02)
    assert ((fail[0] < need) & (fail[1] < need)).mean() == pytest.approx(1 / 300, rel=.05)


def test_open_rows_of_the_release_table():
    block = TEXT.split("| پرسش | کنترل پست |")[1].split("tbl-ch48-release")[0]
    rows = [[c.strip() for c in ln.split("|")[2:6]] for ln in block.splitlines()[2:] if ln.startswith("|")]
    assert all(c in {"تأییدشده", "رد", "مانده", "مدرک نرسیده", "–"} for r in rows for c in r)
    still = [sum(r[k] not in ("تأییدشده", "–") for r in rows) for k in range(4)]
    assert still == [5, 5, 0, 2]
    printed("تابلوی کنترل پست پنج سطر", "شبکه داده هم پنج سطر")


def test_simulated_share_and_data_flow():
    block = TEXT.split("| آزمون | تعداد |")[1].split("tbl-ch48-simulated")[0]
    n = [(int(re.search(r"\[(\d+)\]", ln).group(1)), "شبیه" in ln) for ln in block.splitlines()[2:] if ln.startswith("|")]
    tot = sum(a for a, _ in n)
    assert tot == 1197 and round(100 * sum(a for a, s in n if s) / tot) == 97
    flow = TEXT.split("| آنچه اینجا تعیین می‌شود |")[1].split("tbl-ch48-dataflow")[0]
    assert sum(float(x) for x in re.findall(r"\| \[([\d.]+)\]\{.ltr\} \|\n", flow)) == 9


def test_changed_exercises():
    area = 80 / (5.5 * (55 - 42 - 9))
    assert 42 + 9 + 80 / (5.5 * area) == pytest.approx(55) and area == pytest.approx(3.64, abs=.01)
    assert math.hypot(.5, .5, .2) == pytest.approx(.73, abs=.006)
    assert math.hypot(.5, .5, .1) == pytest.approx(.71, abs=.006)
    printed("51.3", "[0.73]", "[0.71]", "11.9")
