"""Studio of Part VIII: every verdict by a second route."""
from __future__ import annotations

import math

import pytest

from companion.ch50 import studio as st


def by_hand(uk: float) -> float:
    """Grid part of the 600 V fault in ohm at 33 kV, no per-unit values."""
    x = 2.977 + 0.218 + uk / 100 * 33 ** 2 / 5.5
    return 33000 / math.sqrt(3) / math.hypot(0.22, x)


@pytest.mark.parametrize("uk", [4.9, 5.4, 6.0, 6.6])
def test_grid_part(uk):
    assert st.lv_fault(uk)[0] == pytest.approx(by_hand(uk), rel=1e-3)


def test_order_band():
    assert st.in_band(5.4) and st.in_band(6.6)
    assert not st.in_band(4.9) and not st.in_band(5.39)


def test_first_answer_fails_and_approved_unit_passes():
    bad, good = st.checks(4.9), st.checks(6.0)
    assert not bad["ratio_ok"] and not bad["margin_ok"]
    assert good["ratio_ok"] and good["margin_ok"]
    assert (round(bad["ratio"], 2), round(bad["margin"], 2)) == (1.28, 0.22)


def test_the_whole_order_band_keeps_the_rules():
    assert all(st.checks(u / 100)["ratio_ok"] and st.checks(u / 100)["margin_ok"] for u in range(540, 661, 5))
    assert st.least_impedance() == pytest.approx(5.26, abs=0.01)


def test_new_settings_keep_all_four_rules_only_with_open_coupler():
    c = st.checks(4.9, 2350, 0.30)
    assert all(c[k] for k in ("ratio_ok", "margin_ok", "below_ok", "top_ok"))
    assert not st.checks(4.9, 2350, 0.30, units=22)["ratio_ok"]


def test_closed_coupler_is_open_even_for_the_approved_unit():
    c = st.checks(6.0, units=22)
    assert c["ratio"] == pytest.approx(1.29, abs=0.005) and not c["margin_ok"]


def test_force_and_mvar():
    assert st.force(4.9, 5.9) == pytest.approx(1.45, abs=0.005)
    assert st.mvar_gain(4.9) == pytest.approx(0.0605)


def test_money_and_weeks():
    w = st.ways()
    assert w["site spare"] == (pytest.approx(22 + 10 * .01 * 30 / 52 * 196 * 2.08), 93)
    assert w["send back"] == (pytest.approx(18 + 14 * 7 * 2.08), 117)
    assert w["site spare"][1] < st.FOUNDATION < st.LATEST
    assert w["accept"][0] == pytest.approx(-9.28)
