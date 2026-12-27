"""Chapter 16 (rewrite): the printed numbers, checked by a second route."""
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
ALL = (ROOT / "chapters" / "16-uncertainty-yield.qmd").read_text(encoding="utf-8")
ALL += "\n".join(p.read_text(encoding="utf-8")
                 for p in sorted((ROOT / "chapters" / "16").glob("_16-*.qmd")))
ALL = ALL.replace("\u00a0", " ")           # number and unit are kept on one line
SAVED = "".join((ROOT / "companion" / "ch16" / "expected" / f).read_text(encoding="utf-8")
                for f in ("lessons.txt", "exercises.txt"))
Z90, Z99 = 1.2816, 2.3263


def printed(*items):
    for item in items:
        assert item in ALL, item


def saved(*items):
    for item in items:
        assert item in SAVED, item


def rss(*u):
    return math.sqrt(sum(x * x for x in u))


def test_plant_budget_from_the_printed_rows():
    wind = rss(2.57, 3.79, 2.46, 1.0, 0.3, 2.0, 1.0, 0.5)
    assert wind == pytest.approx(5.78, abs=0.01)
    lt = rss(wind / 100 * 193.14, 0.0309 * 108.36, 0.0042 * 301.5)
    assert lt == pytest.approx(11.72, abs=0.02)
    one = 0.979 * rss(lt, 9.57)
    assert one == pytest.approx(14.81, abs=0.02)
    assert 295.14 - Z90 * one == pytest.approx(276.16, abs=0.03)
    assert 295.14 - Z99 * one == pytest.approx(260.69, abs=0.06)
    ten = 0.979 * rss(lt, 9.57 / math.sqrt(10))
    assert 295.14 - Z90 * ten == pytest.approx(279.96, abs=0.03)
    saved("14.81", "276.16", "260.69")


def test_debt_by_discounting_each_payment():
    for energy, cover, debt in ((295.14, 1.30, 124465), (276.16, 1.20, 124084),
                                (260.69, 1.05, 131794)):
        pay = (energy * 70 - 4000) / cover
        value = sum(pay / 1.06 ** k for k in range(1, 16))
        assert value == pytest.approx(debt, abs=8)
    printed("[124465]", "[124084]")
    switch = (1 - 1.20 / 1.30) * (295.14 - 4000 / 70) / Z90
    assert switch == pytest.approx(14.28, abs=0.02)


def test_years_below_by_integration():
    """Shared long-term error: integrate the binomial over the true mean."""
    s_lt, s_y = 11.47, 9.36
    limit = -Z90 * rss(s_lt, s_y)
    x = np.linspace(-6, 6, 4001)
    w = np.exp(-x * x / 2)
    w /= w.sum()
    p = np.array([0.5 * math.erfc((m * s_lt - limit) / s_y / math.sqrt(2)) for m in x])
    assert (w * p).sum() == pytest.approx(0.10, abs=1e-3)
    dist = [(w * math.comb(15, k) * p ** k * (1 - p) ** (15 - k)).sum() for k in range(16)]
    assert dist[0] == pytest.approx(0.587, abs=0.01)
    assert sum(dist[6:]) == pytest.approx(0.091, abs=0.01)
    assert sum(k * d for k, d in enumerate(dist)) == pytest.approx(1.5, abs=0.01)


def test_noise_of_a_p90_by_repeating():
    rng = np.random.default_rng(16)
    n = 1000
    q = np.sort(rng.normal(size=(4000, n)), axis=1)[:, n // 10]
    assert q.std() * math.sqrt(n) == pytest.approx(1.71, abs=0.07)
    printed("1.71")


def test_three_worked_examples():
    lt = rss(1.80, 1.35, 1.5, 1.0, 0.8)
    assert lt == pytest.approx(2.99, abs=0.005)
    assert 100 - Z90 * rss(lt, 2.73) == pytest.approx(94.8, abs=0.05)
    assert 100 - Z90 * rss(lt, 2.73 / math.sqrt(10)) == pytest.approx(96.0, abs=0.05)
    years = math.sqrt(6.0 ** 2 + 1.4 ** 2 + 2 * 0.1 * 6.0 * 1.4)
    one = rss(7.20, 1.60, years)
    assert (round(years, 2), round(one, 2)) == (6.30, 9.70)
    assert 170 - Z90 * one == pytest.approx(157.6, abs=0.05)
    debts = [9.7122 * (e * 65 - 3000) / c / 1000
             for e, c in ((210, 1.35), (210 - Z90 * 13, 1.25), (210 - Z99 * 13, 1.0))]
    assert debts == [pytest.approx(v, abs=0.05) for v in (76.6, 74.3, 84.3)]
    printed("[74.3]", "157.6")


def test_project_sheet():
    wind = rss(2.57, 3.91, 1.46, 1.0, 0.3, 1.2, 1.0, 0.5)
    assert wind == pytest.approx(5.27, abs=0.01)
    lt = rss(wind / 100 * 193.14, 3.35, 1.28)
    years = math.sqrt(11.97 ** 2 + 3.03 ** 2 + 2 * 0.12 * 11.97 * 3.03)
    one = 0.979 * rss(lt, years)
    assert one == pytest.approx(16.32, abs=0.03)
    p50 = 295.14 - 1.14 - 0.35
    p90 = p50 - Z90 * one
    assert p90 == pytest.approx(272.7, abs=0.05)
    assert p50 - Z99 * one == pytest.approx(255.7, abs=0.1)
    assert years ** 2 / (lt ** 2 + years ** 2) == pytest.approx(0.58, abs=0.006)
    assert 9.7122 * (p90 * 70 - 4000) / 1.25 == pytest.approx(117259, abs=40)
    assert 9.7122 * (p50 * 70 - 4000) / 1.30 == pytest.approx(123685, abs=20)
    printed("[272.7 GWh]", "[255.7 GWh]", "[279.2 GWh]", "**[117.3]")


def test_studio_from_the_letter():
    alpha = math.log(6.71 / 6.30) / math.log(80 / 60)
    v = 6.71 * (110 / 80) ** alpha * 6.67 / 6.90
    turbine = 17.0 * (1 + 1.8 * (v / 7.0 - 1))
    wind = 7 * turbine * 0.914 * 0.97 * 0.98
    sun = 30 * 1.988 * 1.12 * 0.82 * (1 - 1.05 * 0.02)
    p50 = 0.99 * (wind + sun)
    assert (round(alpha, 3), round(v, 2)) == (0.219, 6.96)
    assert p50 == pytest.approx(154.3, abs=0.06)
    s = rss(rss(7.2, 3.0) / 100 * wind, 0.031 * sun, 0.063 * wind, 0.028 * sun)
    p90 = p50 - Z90 * s
    assert (s, p90) == (pytest.approx(10.49, abs=0.02), pytest.approx(140.8, abs=0.06))
    pay = (177.4 * 70 - 2600) / 1.20
    assert (p50 * 70 - 2600) / pay == pytest.approx(1.00, abs=0.006)
    assert (p90 * 70 - 2600) / pay == pytest.approx(0.89, abs=0.006)
    printed("154.3", "[177.4]", "[−15.3]", "79\\,450")


def test_exercise_answers():
    assert 90 * rss(2.38, 3.06, 1.53, 1.5, 2.5) / 100 == pytest.approx(4.58, abs=0.01)
    assert 10 * math.sqrt(1 - 0.85 ** 2) / math.sqrt(18) == pytest.approx(1.24, abs=0.005)
    assert [rss(1.5, 4 / math.sqrt(n)) for n in (1, 6, 60)] == [
        pytest.approx(v, abs=0.006) for v in (4.27, 2.22, 1.59)]
    assert 0.97 ** 20 == pytest.approx(0.54, abs=0.005)
    w = 1 / 144
    new = (240 * w + 230 * 0.02) / (w + 0.02)
    s = 1 / math.sqrt(w + 0.02)
    assert (new, s) == (pytest.approx(232.6, abs=0.05), pytest.approx(6.1, abs=0.05))
    assert new - Z90 * rss(s, 10) == pytest.approx(217.6, abs=0.1)
    a, b = 200 - Z90 * 20, 190 - Z90 * 9
    assert 9.7122 * (a * 70 - 2500) / 1.2 / 1000 == pytest.approx(78.6, abs=0.06)
    assert 9.7122 * (190 * 70 - 2500) / 1.3 / 1000 == pytest.approx(80.7, abs=0.06)
    assert 9.7122 * (200 * 70 - 2500) / 1.3 / 1000 == pytest.approx(85.9, abs=0.06)
    assert 9.7122 * (b * 70 - 2500) / 1.2 / 1000 > 80.7
    printed("[85.9]", "217.6", "156.9")


def test_four_shapes_with_one_spread():
    half = 5 * math.sqrt(6)
    assert 100 - half * (1 - math.sqrt(0.2)) == pytest.approx(93.2, abs=0.05)
    assert 100 - half * (1 - math.sqrt(0.02)) == pytest.approx(89.5, abs=0.05)
    s = math.sqrt(math.log(1 + 0.05 ** 2))
    assert 100 * math.exp(-Z90 * s) == pytest.approx(93.8, abs=0.05)
    assert 100 * math.exp(-Z99 * s) == pytest.approx(89.0, abs=0.05)
    printed("[93.2 %]", "[89.5 %]", "[93.8 %]", "[89.0 %]")


def test_ridge_has_its_own_sensitivity():
    """Rows in speed scale with the layout's sensitivity; the ridge row is 7.64 %."""
    from companion.ch16 import ridge
    assert ridge.energy("W2b") == pytest.approx(196.9, abs=0.1)
    assert ridge.energy("W1") == pytest.approx(236.9, abs=0.1)
    assert ridge.sensitivity("W2b") == pytest.approx(1.82, abs=0.02)
    s = ridge.sensitivity("W1")
    assert s == pytest.approx(1.53, abs=0.01)
    k = s / 1.82
    wind = 193.14 * 236.9 / 196.9
    lt = rss(rss(2.57 * k, 3.79 * k, s * 7.64, 1.0, 0.3, 2.0, 1.0, 0.5) / 100 * wind, 3.35, 1.28)
    iw, ip = 0.0465 * k * wind, 3.03
    one = 0.979 * rss(lt, math.sqrt(iw ** 2 + ip ** 2 + 2 * 0.12 * iw * ip))
    assert one == pytest.approx(30.2, abs=0.2)
    printed("[30.2]", "[294.9]", "[133.5]")


def test_scenarios_of_the_instalment():
    cash = 295.14 * 70 - 4000
    a7 = sum(1.07 ** -k for k in range(1, 16))
    assert cash / (124084 / a7) == pytest.approx(1.22, abs=0.006)
    assert cash / (12776 / 0.9) == pytest.approx(1.17, abs=0.006)
    assert ((295.14 - 5) * 70 - 4000) / 12776 == pytest.approx(1.28, abs=0.006)


def test_budget_from_raw_claims():
    lt = rss(1.7 * 1.2 / 2, 4 / math.sqrt(3), 1.5)
    assert (lt, rss(lt, 5)) == (pytest.approx(2.94, abs=0.01), pytest.approx(5.80, abs=0.01))
    more = rss(lt, 1.7 * 2)
    assert (more, rss(more, 5)) == (pytest.approx(4.49, abs=0.01), pytest.approx(6.72, abs=0.01))
    printed("P_{90}=92.6", "P_{90}=91.4")
