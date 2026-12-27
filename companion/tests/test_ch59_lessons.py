"""Chapter 59: second routes for the main results, and the printed numbers.

The energy and money models have no second route here; what is checked is the
arithmetic built on them, by hand formulas or by another method."""
import math
import re
from pathlib import Path

import numpy as np
import pytest

from companion.ch15 import lessons as l15
from companion.ch59 import filebook, lessons as l59, second_cash

ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / "companion/ch59/expected/lessons.txt").read_text(encoding="utf-8")


def got(key: str) -> dict[str, float]:
    line = next(x for x in TEXT.splitlines() if x.startswith(key + ": "))
    return {k: float(v) for k, v in re.findall(r"([\w]+)=(-?[\d.]+(?:e[+-]?\d+)?)(?=,|$)", line[len(key) + 2:])}


def test_one_hour_closes():
    r = dict(l59.one_hour(l59.pick_hour()))
    assert r["w_av"] + r["pv_av"] + r["losses"] + r["own use"] == pytest.approx(r["connection"], abs=1e-6)
    assert 85.2459e6 / (math.sqrt(3) * 132e3 * .95) == pytest.approx(got("hour money")["amps"], rel=1e-4)


def test_duration_loss_by_sorting():
    p = np.sort(l15.year()["net"])[::-1]
    n = int((p > 57).sum())
    assert n == got("limit one transformer out")["hours"]
    assert (p[:n].sum() - 57 * n) / 1e3 == pytest.approx(got("limit one transformer out")["gwh"], rel=1e-4)


def test_linear_rates_reproduce_the_full_model():
    gone = got("gone middle")["total"]
    v = 19610 - 651 * gone - .896 * sum(l59.COSTS.values()) - 10.36 * l59.yearly(6)
    assert v == pytest.approx(got("all middle")["npv"], rel=.01)


def test_corrections_all_have_one_sign():
    for c in l59.corrections().values():
        assert all(x >= 0 for x in c.values())


def test_turning_price_is_a_constant_income():
    """The hand rule of the lessons: income of year 1 stays 19.78 million u."""
    e, v = got("committee energy")["gwh"], got("verdict middle")
    assert e * v["least"] == pytest.approx(19.78e3, rel=.001)
    assert 19.776e3 / (.99 * e) > 69.65 and got("energy 1 % less")["irr"] > 10     # needs 69.7, has 70
    assert 19.78e3 / 275 == pytest.approx(got("turning price at 275 GWh")["ten"], rel=.005)


def test_two_bad_news_together():
    a, b, c = (got(k)["irr"] for k in ("energy 1 % less", "cost 1.5 % more", "both"))
    assert a > 10 and b > 10 and c < 10
    assert 10.442 - (10.442 - a) - (10.442 - b) == pytest.approx(c, abs=.02)


@pytest.mark.parametrize("row", list(second_cash.ROWS))
def test_verdict_by_a_separate_cash_flow(row):
    """second_cash imports nothing of the model of chapter 21."""
    energy, building, running = second_cash.ROWS[row]
    assert second_cash.owner_return(energy, building, running, 70.0) == pytest.approx(got(row)["irr"], abs=.02)
    assert second_cash.least(energy, building, running) == pytest.approx(got(row)["least"], abs=.03)


def test_calendar_by_walking_the_months():
    """Turbine by turbine instead of the closed form."""
    for free in (0, 8, 12):
        t = 10.0 if free else 14.0
        for k in range(12):
            if k >= free:
                t = max(t, 14.0)
            t += 174 / 30.4 / 12
        assert t + 1 == pytest.approx(l59.turbines(free)["ready"], abs=1e-9)


def test_update_by_grid():
    x = np.linspace(1e-4, 6, 60_000)
    w = x * np.exp(-4 * x) * x ** 9 * np.exp(-10 * x)       # prior times Poisson likelihood
    assert (x * w).sum() / w.sum() == pytest.approx(11 / 14, rel=1e-3)
    assert l59.update(2, 4, 9, 10) == (11, 14)


def test_bill_by_a_loop():
    plan, real = [10, 20, 30], [12, 15, 30]
    assert l59.bill(np.array(plan), np.array(real))[0] == pytest.approx((10 * 2 + 30 * 5) / 1000)


def test_permit_and_ratio():
    assert got("permit 150")["washes"] == pytest.approx((1800 - 1095) / 156, rel=1e-4)
    d = got("distance energy")
    assert d["ratio"] == pytest.approx(d["turn"] / d["can"], rel=1e-4)
    z = d["turn"] / (d["can"] / 1.2816)
    assert .5 * math.erfc(z / math.sqrt(2)) == pytest.approx(got("chance energy alone")["p"], abs=.002)


def test_sheet_by_hand_agrees_with_the_model():
    need, net = 19_630 / 285.89, 72.5 - 3.4
    assert 0 < net - need < .6
    assert got("project")["irr"] > 10
    assert need + 72.5 - net == pytest.approx(got("project")["least"], abs=.2)


def test_offer_of_the_studio_by_hand():
    e = 286.487 * (1 - .42 * .05)
    assert e * 71 > 286.487 * 69.03 > 286.487 * (1 - .42 * .10) * 71
    assert got("offer")["irr"] > 10 > got("offer, cap of ten per cent")["irr"]


def test_printed_numbers():
    body = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "chapters/59").glob("_59-[rs]*.qmd"))
    for k in ("verdict middle", "verdict cost at P80", "verdict severe", "verdict, imbalance on us"):
        r = got(k)
        assert f"[{r['irr']:.1f} %]" in body and f"[{r['least']:.1f}]" in body, k
    c = got("plan day ahead")
    assert f"{c['short']:,.0f}" in body and f"{c['long']:,.0f}" in body
    assert f"[{got('offer')['irr']:.1f}]" in body


def test_country_counts_are_current():
    """Fails when a register of chapters 55 to 57 changed: run companion.ch59.filebook."""
    place = (ROOT / "chapters/59/_59-r7-place.qmd").read_text(encoding="utf-8")
    for n, (known, rows) in filebook.country_counts().items():
        assert f"| {n} | [{known}]{{.ltr}} از [{rows}]{{.ltr}} |" in place, n


def test_reference_section_covers_every_chapter():
    text = (ROOT / "chapters/59/_59-z2-file.qmd").read_text(encoding="utf-8")
    fa = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    for n in range(1, 59):
        assert re.search(rf"^\| فصل {str(n).translate(fa)}\. ", text, re.M), n
    assert len(re.findall(r"tbl-ch59-file\d+", text)) == 14
    assert set(filebook.owner()) >= set(range(1, 63)) and set(filebook.unknowns()) >= set(range(1, 140))
