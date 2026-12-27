"""Chapter 47 (rewrite): results of lessons.py by a second route, inputs compared
with the chapters they come from, and the values printed in the text."""
import itertools
import math
import pathlib
import random
import re
import statistics as st

import pytest

from companion.plantp import civilmfg as cm

ROOT = pathlib.Path(__file__).resolve().parents[2]


def read(ch):
    files = [*sorted((ROOT / "chapters").glob(f"{ch}-*.qmd")), *sorted((ROOT / f"chapters/{ch}").glob("_*.qmd"))]
    return "\n".join(p.read_text(encoding="utf-8") for p in files).replace("\u00a0", " ")


TEXT = read("47")
LINES = {}
for ln in (ROOT / "companion/ch47/expected/lessons.txt").read_text(encoding="utf-8").splitlines():
    if ": " in ln:
        k, v = ln.split(": ", 1)
        LINES[k] = dict(x.split("=", 1) for x in v.split(", ") if "=" in x)


def val(line, key):
    return float(LINES[line][key])


def printed(*parts):
    for part in parts:
        assert part in TEXT, part


def test_inputs_are_those_printed_in_the_owner_chapters():
    for ch, parts in {"30": ["[417 t]", "184.6", "[50 mm]", "[893 m³]", "[2.4]", "0.93"],
                      "29": ["[33.5]", "[31.8", "[356]"], "31": ["[149 t]", "29", "جرثقیل هم در هر ۱۳ روز یک توربین نصب می‌کند"]}.items():
        text = read(ch)
        for p in parts:
            assert p in text, (ch, p)


def test_shell_mass_from_two_cylinders():
    for name, d, t in (("section 1", 4.31, .050), ("section 4", 3.19, .026)):
        m = math.pi / 4 * ((d + t) ** 2 - (d - t) ** 2) * 25 * 7.85
        assert m == pytest.approx(val(name, "shell"), rel=1e-5)
    assert .93 * (50 / 49.28) ** 5 == pytest.approx(1.0, abs=.001)
    printed("[417 t]", "[411 t]", "49.3", "=1.00")


def modulus(outside, wall):
    return math.pi / 32 * (outside ** 4 - (outside - 2 * wall) ** 4) / outside


def test_foot_stress_against_the_modulus_of_chapter_30():
    """Chapter 30 prints W = 0.769 m3 for 4.50 m outside. A thin line through the middle of
    the wall gives 1 % less stress than the outer fibre; a wrong radius gives 5 % more."""
    assert "0.769" in read("30")
    w = modulus(4.50, .050)
    assert w == pytest.approx(.769, abs=.0005)
    outer = 184.6 / w
    assert outer == pytest.approx(240, abs=.3)
    assert .985 < val("weld line", "stress") / outer < 1.0
    # strips round the wall: their moment must give back the design moment
    n0, r, k = val("weld line", "n_per_mm") * 1000, (4.50 - .05) / 2, 3600
    a = 2 * math.pi / k
    assert sum(n0 * math.cos(i * a) ** 2 * r * r * a for i in range(k)) == pytest.approx(184.6e6, rel=1e-4)
    assert val("weld line", "weight_per_mm") == pytest.approx(6.75e6 / (math.pi * 4450), rel=1e-4)
    printed(r"11\,870", "[237 MPa]")
    assert "12\\,650" not in TEXT and "253 MPa" not in TEXT


def test_damage_at_the_third_seam():
    """Moment falls in a line to the hub, the diameter from 4.50 to 4.12 m over the section."""
    s0 = 1 / modulus(4.50, .05)
    s3 = (92.5 / 100) / modulus(4.50 - .38 * 7.5 / 25, .05)
    d3 = .93 * (s3 / s0) ** 5
    assert d3 == pytest.approx(val("seam at 7.5 m", "damage"), abs=1e-4)
    e = 21 / (2 * math.pi)
    more = ((1 + 3 * e / 50) / (1 + 3 * 3.0 / 50)) ** 5
    assert d3 * more == pytest.approx(val("seam at 7.5 m", "with_step"), abs=1e-4)
    assert d3 * more < 1 < .93 * more          # allowed at the seam, not at the foot
    printed("0.82", "0.89")


def findings():
    rows = TEXT[:TEXT.index("{#tbl-ch47-findings}")].split("| یافته | بخش |")[-1].splitlines()[2:]
    return [ln.split("|")[2].strip() for ln in rows if ln.startswith("|")]


def test_findings_per_section():
    f = findings()
    assert [f.count(k) for k in "۱۲۳۴"] == [7, 2, 2, 0]
    printed("بخش ۱ هفت یافته دارد و بخش ۲ دو یافته")


def test_repair_log_is_longer_than_one_tower():
    """Two welders have 174 m in 21 seams; section 1 has 9 round seams, 2 flanges and 25 m
    of long seam, and four welders. The table must therefore be of the whole factory."""
    names = set(re.findall(r"W-1\d", TEXT[TEXT.index("نقشه جوش** ("):TEXT.index("{#tbl-ch47-weldlog}")]))
    assert names == {"W-11", "W-12", "W-13", "W-14"}
    assert 110 + 64 > val("seams", "length")
    head = TEXT[:TEXT.index("{#tbl-ch47-repairs}")][-1500:]
    assert "برای همه برج‌ها" in head
    assert 1.1 / 110 < 1.6 / 64 and 4 / 10 > 2 / 11
    printed("[2.5 %]", "[40 %]")


def test_impact_rule_three_verdicts():
    order = dict(grade="S355", t_mm=50, impact_c=-20, impact_j=27, cev_max=.43)
    base = dict(grade="S355", t_mm=50)
    assert cm.impact(base | dict(impact_c=0, impact_j=(48, 52, 45)), order) == "unknown"
    assert cm.impact(base | dict(impact_c=-20, impact_j=(41, 22, 39)), order) == "ok"
    assert cm.impact(base | dict(impact_c=-20, impact_j=(31, 17, 36)), order) == "fail"
    assert cm.cev(.20, 1.55, .10, 0, 0, .05, .10) == pytest.approx(.485, abs=.0051)


def test_attachment_sample_by_counting_every_choice():
    miss = sum(1 for c in itertools.combinations(range(60), 3) if min(c) >= 6)
    assert 1 - miss / math.comb(60, 3) == pytest.approx(val("attachments 6", "find3"), abs=1e-6)
    printed("[28 %]", "=0.72")


def test_crack_shadow_by_ray():
    """Length of a vertical ray inside a thin slab that leans 10 degrees."""
    w, b, step = .05, math.radians(10), 1e-4
    inside = sum(1 for i in range(-20000, 20000) if abs(i * step * math.sin(b)) <= w / 2)
    assert inside * step == pytest.approx(val("radiograph 10", "way"), rel=.002)


def test_step_and_roundness():
    assert cm.seam_offset(12, -9) == pytest.approx((13540 + 12) / (2 * math.pi) - (13540 - 9) / (2 * math.pi))
    # ellipse of the same perimeter: longest radius stands delta/4 outside
    a, b = 2155 + 8.8355, 2155 - 8.8355
    assert 2 * (a - b) == pytest.approx(val("ovality", "diff82"), abs=.01)
    # bending of a strip by half of N e
    t, e = 50.0, 3.0
    assert 1 + (e / 2) / (t * t / 6) * t == pytest.approx(cm.offset_factor(e, t))
    printed("[1.20]")


def test_flange_opens_when_clamp_is_gone():
    f = 0.0
    while .9 * 1600 - 200 * 1.6 - (1 - .14) * f > 0:
        f += .1
    assert f == pytest.approx(val("flange 1.6", "opens"), abs=.2)
    printed("=1302", "[1419 kN]", r"1.29\ \text{mm}")


def test_bars_by_volume():
    assert 320 * 11 * math.pi / 4 * .032 ** 2 * 7.85 == pytest.approx(val("bars B1", "drawing"), rel=.002)
    draw = [22.2, 11.5, 11.6, 5.1, 6.6]
    assert sum(draw) == pytest.approx(57.1, abs=.15)
    printed("[54.4 t]", "[57.1 t]")


def test_acceptance_by_simulation():
    rng = random.Random(3)
    for mu, lim, key in ((37, 35, "rule35"), (37, 39, "rule39"), (41.7, 39, "rule39")):
        hit = sum(st.fmean(rng.gauss(mu, 3.8) for _ in range(3)) >= lim for _ in range(40000)) / 40000
        assert hit == pytest.approx(val(f"accept {mu:.1f}" if mu != 41.7 else "accept 41.7", key), abs=.01)
    printed("[82 %]", "[18 %]", "[11 %]")


def test_acceptance_with_the_second_part():
    """The limit for one cube hardly changes the two errors, but it stops one bad truck."""
    rng = random.Random(9)
    for mu in (37.0, 41.7):
        x = [[rng.gauss(mu, 3.8) for _ in range(3)] for _ in range(60000)]
        both = sum(st.fmean(c) >= 39 and min(c) >= 31 for c in x) / len(x)
        assert both == pytest.approx(val(f"accept two parts {mu}", "both"), abs=.008)
    bad = (48, 46, 24)
    assert st.fmean(bad) >= 39 and min(bad) < 31
    printed("[48]", "[46]", "[24]")


def test_water_ratio_step_by_step():
    f = 1.0
    for _ in range(1000):
        f *= 18.5 ** (-(5 / 380) / 1000)
    assert 100 * (1 - f) == pytest.approx(val("water 40", "loss_pct"), abs=1e-6)
    printed("[3.8 %]", r"=230\ \text{L}")


def test_tube_twist_by_adding_metres():
    gj, m, th, dx = 80e9 * 7.90254e-6, val("wind 18", "per_m"), 0.0, .01
    for i in range(3000):
        th += m * (30 - (i + .5) * dx) * dx / gj
    assert math.degrees(th) == pytest.approx(val("wind 18", "twist"), rel=1e-4)
    printed(r"=3.7^\circ", "[74 mm]", "[0.21°]")


def test_posts_all_in_one_row():
    rows = [ln.split(",") for ln in
            (ROOT / "diagrams/data/ch47-r-posts.csv").read_text().split()[1:]]
    out = [int(float(r)) for r, v in rows if abs(float(v)) > 25]
    assert len(rows) == 120 and out == [7] * 9
    assert st.fmean(float(v) for r, v in rows if float(r) == 7) == pytest.approx(31, abs=.1)


def test_queue_and_lead():
    """Day by day: the shop hands over every a days, the crane takes one every 13."""
    def lead(a):
        return next(s for s in range(300) if all(a * n - s <= 13 * (n - 1) for n in range(1, 13)))
    assert [lead(a) for a in (9, 13, 16, 17)] == [val(f"lead {a}", "days") for a in (9, 13, 16, 17)] == [9, 13, 49, 61]
    assert max(a for a in range(5, 30) if lead(a) <= 40) == 15      # exercise 20
    rows = [ln.split(",") for ln in (ROOT / "diagrams/data/ch47-r-lead.csv").read_text().split()[1:]]
    crane, shop = [float(x[1]) for x in rows], [float(x[2]) for x in rows]
    assert crane[1] - crane[0] == 13 and shop[1] - shop[0] == 17
    assert shop[0] == -44 and shop[-1] == crane[-1]
    assert 7 * val("register", "open_mean") / val("register", "per_week") == pytest.approx(
        val("register", "true_mean"), rel=.05)
    printed("=61", "۴۴ روز")


def test_worked_example_small_tower():
    r, t = 1500, 24
    n = 35e9 / (math.pi * r * r)
    cr = .605 * 210000 * t / r
    cap = 1 / (1 / (.4 * cr) + 1 / 345)
    pressed = n / t + 2.2e6 / (2 * math.pi * r * t)
    assert cap == pytest.approx(val("x buckling", "cap"), abs=.05)
    assert pressed / cap == pytest.approx(.892, abs=.001)
    assert 4 * 35 / (80 * 2.9) - 2.2 / 80 == pytest.approx(.576, abs=.0005)
    printed("4951", "=242", "[89 %]", "0.576", "=1.32", "=65.6", "[216 MPa]")


def test_project_sheet():
    z = [81, 88, 79, 90, 84, 86, 83, 89]
    assert st.fmean(z) == 85 and min(z) == 79
    assert 17 / (2 * math.pi) == pytest.approx(val("p step", "e"), abs=1e-4)
    assert st.fmean([41.2, 42.6, 40.7]) == pytest.approx(41.5)
    assert 1.12 * math.pi * 3.56 * .036 * 25 * 7.85 - 86.1 == pytest.approx(2.4, abs=.05)
    printed("[88.5 t]", "[41.5]", "=1.23")


def test_new_exercises():
    assert 50 * math.sqrt(.5) == pytest.approx(35.4, abs=.05)                       # 9
    b = next(d for d in range(1, 9000) if .1 / math.sin(math.radians(d / 100)) < .54) / 100
    assert b == pytest.approx(10.7, abs=.05)                                         # 10
    def miss(k):
        return math.prod((80 - k - i) / (80 - i) for i in range(4))
    assert miss(34) > .10 >= miss(35)                                                # 11
    assert (1520 - .86 * 1375) / 200 == pytest.approx(1.69, abs=.005)               # 13
    assert 3 - 1.6 - .6 < .93                                                        # 14
    row = lambda d, l, n: d * d / 162 * l * n / 1000
    plan, shop = row(20, 6, 240) + row(25, 7, 200), row(22, 6, 240) + row(25, 7, 172)
    assert (round(plan, 2), round(shop, 2)) == (8.96, 8.95)                          # 15
    assert 18.5 ** -(110 / 8 / 380) == pytest.approx(.90, abs=.001)                  # 16
    err = lambda mu, n, lim: .5 * math.erfc(abs(lim - mu) / (3.8 / math.sqrt(n)) / math.sqrt(2))
    assert err(37, 3, 39.35) == pytest.approx(err(41.7, 3, 39.35)) == pytest.approx(.142, abs=.002)
    assert err(37, 8, 39.35) < .05 < err(37, 7, 39.35)                               # 17
    assert math.degrees(63.6 * 18.6 ** 2 / (2 * 632000)) == pytest.approx(1.0, abs=.005)   # 18
    assert 6 / 7.8 == pytest.approx(.77, abs=.005)                                   # 19
    assert 3 * 7.1 / math.sqrt(12) == pytest.approx(6.1, abs=.05)                    # 25
    assert 3 * 7.1 / math.sqrt(19) < 5 < 3 * 7.1 / math.sqrt(18)
