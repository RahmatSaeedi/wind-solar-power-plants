"""Numbers printed in chapter 56, computed again by a second route."""
from __future__ import annotations

import math
from pathlib import Path

import pytest

from companion.ch56 import lessons as ls
from companion.ch56 import register as rg

ROOT = Path(__file__).resolve().parents[2]
TEXT = "\n".join(p.read_text(encoding="utf-8").replace("\u00a0", " ") for p in sorted((ROOT / "chapters" / "56").glob("_56-*.qmd")))


def printed(*items: str) -> None:
    for x in items:
        assert x in TEXT, f"not printed in the chapter: {x}"


def swing(size, loss, h=3.0, damping=1.0, droop=.05, tau=6.0, share=.2, dt=.002):
    """Own Euler solution of the one-mass grid with a first-order governor."""
    f = g = low = 0.0
    for _ in range(int(40 / dt)):
        f += dt * 50 / (2 * h * size) * (g - loss - damping * size * f / 50)
        g += dt * (-share * size * f / (droop * 50) - g) / tau
        low = min(low, f)
    return 50 + low


@pytest.mark.parametrize("size,loss,want", [(1000, 100, 48.1), (600, 100, 46.8), (450, 25, 48.94), (450, 12.5, 49.47),
                                            (400, 20, 49.04), (500, 30, 48.85)])
def test_nadir_by_own_integration(size, loss, want):
    assert ls.nadir(size, loss)["nadir"] == pytest.approx(swing(size, loss), abs=0.02)
    assert swing(size, loss) == pytest.approx(want, abs=.055)


def test_island_rule():
    assert swing(2000, 100, damping=0.0) == pytest.approx(48.6, abs=.02)
    assert ls.nadir(100 / .0523, 100)["nadir"] == pytest.approx(49.0, abs=0.002)
    for size, loss in ((300, 16), (600, 31), (1000, 52), (350, 18), (500, 26), (450, 23.5)):
        assert .0523 * size == pytest.approx(loss, abs=.5)
    assert 55 / .0523 == pytest.approx(1052, abs=1) and 20 / .0523 == pytest.approx(382, abs=1)
    printed("[48.94 Hz]{.ltr}", "[23.5 MW]{.ltr}", "[49.47 Hz]{.ltr}", "[382 MW]{.ltr}", r"0.0523\times600=31", "[1050 MW]{.ltr}")


def test_line():
    i110 = 100e6 / (math.sqrt(3) * 110e3 * .95)
    assert i110 == pytest.approx(552.5, abs=.1)
    def drop(p, km, tan=math.tan(math.acos(.95))):
        return 100 * p * (.847 + tan * 2.824) / 110 ** 2 / 7.06 * km
    assert drop(100, 1) == pytest.approx(.208, abs=.001)
    assert 5 / drop(100, 1) == pytest.approx(24, abs=.2) and 20 / drop(100, 1) == pytest.approx(96, abs=.5)
    assert 5 / drop(100, 1, 0) == pytest.approx(50, abs=.6)
    assert drop(30, 30) == pytest.approx(1.9, abs=.05) and drop(100, 30) == pytest.approx(6.2, abs=.05)
    assert drop(25, 32) == pytest.approx(1.7, abs=.05) and drop(100, 22) == pytest.approx(4.6, abs=.05)
    assert drop(100, 60) / 4 == pytest.approx(3.1, abs=.05) and i110 / 4 == pytest.approx(138, abs=.5)
    assert ls.far(110, 40)["year"] == pytest.approx(754 * (132 / 110) ** 2 * 40 / 7.06, rel=.002)
    printed("[24 km]{.ltr}", "[96 km]{.ltr}", "[6,152 MWh]{.ltr}", "[1,538 MWh]{.ltr}", "[1.9 %]{.ltr}", "[138 A]{.ltr}")


def longest(t):
    def end(k):
        return t[k][0] + max((end(p) for p in t[k][1]), default=0)
    return max(map(end, t))


def test_two_paths():
    assert longest(ls.TASKS) == 10
    def cut(**kw):
        return longest({k: (d + kw.get(k, 0), p) for k, (d, p) in ls.TASKS.items()})
    assert cut(S8=-2) == cut(S6=-2) == cut(S8=-1) == 10
    assert cut(S8=-1, S6=-1) == cut(S2=-1) == 9
    assert cut(S5=5) == 11 and cut(S8=2) == 12 and cut(S1=-1, S6=1) == 10 and cut(S4=3) == 10
    waits = dict(ls.TASKS, S5=(4.0, ["S0", "S2"]))
    assert longest(waits) == 10 and longest(dict(waits, S5=(9.0, ["S0", "S2"]))) == 13


def test_permit_and_heat():
    assert 6 + 36 - (10 + 12 + 1 + 18 + 3) == -2 and 11 + 36 - (16 + 18) == 13 and 6 + 36 - (9 + 5 + 12) == 16
    assert (1 - .02 * 8) * 55 == pytest.approx(46.2)
    assert (1 - .02 * 2.15) * .92 * 55 == pytest.approx(48.4, abs=.05)
    assert .84 * .92 * 55 == pytest.approx(42.5, abs=.05)
    assert (1 - .02 * 3) * .93 == pytest.approx(.874, abs=.001) and math.ceil(26.3 / 4.81) == 6
    assert (1 - .02 * 4) * .96 == pytest.approx(.883, abs=.001)
    air = lambda z: (1 - 6.5 * z / 288150) ** 4.256
    assert air(1800) / air(1200) == pytest.approx(.94, abs=.003) and air(900) / air(1200) == pytest.approx(1.03, abs=.003)


def cdf(n, m):
    return sum(math.exp(-m) * m ** k / math.factorial(k) for k in range(n + 1))


def test_spares():
    rates = {"control supply": .53, "power module": .84, "gate driver": .79}
    table = {k: [next(n for n in range(9) if cdf(n, r * w / 52) >= .98) for w in (12, 26, 40)] for k, r in rates.items()}
    assert table == {"control supply": [1, 2, 2], "power module": [1, 2, 3], "gate driver": [1, 2, 3]}
    assert cdf(1, .6) == pytest.approx(.88, abs=.002) and cdf(2, .6) == pytest.approx(.977, abs=.001)


def test_late_buyer():
    b = ls.model.run(battery=False)
    y = {k: b[k][2] / 12 for k in ("revenue", "opex", "ds", "tax", "dwc")}
    out, extra = y["opex"] + y["ds"], y["tax"] + y["dwc"]
    assert extra == pytest.approx(67, abs=.5) and b["dscr"][2] == pytest.approx(1.45, abs=.005)
    for late, want in ((2, 1.13), (3, .97), (4, .81), (6, .50)):
        assert (b["cfads"][2] - late * y["revenue"]) / b["ds"][2] == pytest.approx(want, abs=.006)
    assert b["dsra"] / out == pytest.approx(4.2, abs=.05) and b["dsra"] / (out + extra) == pytest.approx(4.0, abs=.05)
    kept = y["revenue"] - out - extra
    assert kept == pytest.approx(418, abs=1)
    for paid, months in ((3, 4.9), (6, 5.8), (9, 6.8)):
        assert (b["dsra"] + paid * kept) / (out + extra) == pytest.approx(months, abs=.05)
    assert 6 * (out + extra) == pytest.approx(8100, abs=10)


def test_share_of_price():
    """Cover by a direct rule: the lost revenue, less tax at 25 %, against the fixed instalment."""
    b = ls.model.run(battery=False)
    def low(w, a):
        got = []
        for t in range(len(b["ds"])):
            if b["ds"][t] > 0:
                keep = a + (1 - a) * (1 - w) ** (t + 1)
                rev = b["revenue"][t] * keep
                got.append((rev - b["opex"][t]) / b["ds"][t])
        return min(got)
    assert low(.05, .69) > low(.05, .5) > low(.05, 0) and low(.02, .36) == pytest.approx(low(.05, .69), abs=.06)
    for w, a in ((.02, .36), (.05, .69)):
        assert ls.share_needed(w) == pytest.approx(a, abs=.006)
        assert ls.cover(w, a) == pytest.approx(1.05, abs=.01)
    assert ls.cover(.05, .5) == pytest.approx(.88, abs=.006)
    assert ls.share_needed(.999) == pytest.approx(.84, abs=.005)
    assert .6 + .4 * .97 ** 10 == pytest.approx(.895, abs=.0005) and .7 + .3 * .96 ** 10 == pytest.approx(.90, abs=.002)
    printed("[36 %]{.ltr}", "[69 %]{.ltr}", "[84 %]{.ltr}", "[48 %]{.ltr}", "[75 %]{.ltr}")


def test_register():
    n = rg.counts(rg.FACTS)
    assert len(rg.FACTS) == 64 and [n[k] for k in (rg.V, rg.P, rg.T, rg.C)] == [13, 0, 50, 1]
    assert sorted(f["id"] for f in rg.FACTS) == [f"AF-{i:02d}" for i in range(1, 65)]
    assert all(f["ask"] for f in rg.FACTS if f["status"] == rg.T)
    ok = [f for f in rg.FACTS if f["status"] == rg.V]
    assert all(f["text"] in (rg.DARI, rg.TRANS, rg.WEB) and f["today"] in (rg.TODAY, rg.CITED) for f in ok)
    assert len(rg.by_addressee(rg.FACTS)[rg.NEPA]) == 11
    main = (ROOT / "chapters/56-afghanistan-dossier.qmd").read_text(encoding="utf-8").replace("\u00a0", " ")
    assert "۳۱ سطر" in main and "۳۳ سطر" in main and sum(f["read"] == rg.D for f in rg.FACTS) == 31
    printed("۵۰ سطر دفتر", "پاسخ ۵۰ سطر", "با ۱۱ سطر")
