"""Chapter 34, rewrite of 2026-12: second-route checks of the lesson numbers
and of numbers printed in the chapter. Nothing here writes a file."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from companion.ch34 import exercises as ex
from companion.ch34 import lessons as le
from companion.ch34.quality_first import read_input, reference_mvar
from plantp import instrumentation as ic

ROOT = Path(__file__).resolve().parents[2]


def text(name: str) -> str:
    return (ROOT / "chapters" / "34" / f"_34-{name}.qmd").read_text(encoding="utf-8")


def test_scaling_there_and_back():
    ma = 4 + 16 * 132 / 150
    assert ma == pytest.approx(18.08)
    assert read_input(ma, 0, 150) == (pytest.approx(132), "good")
    assert read_input(0, 0, 150) == (None, "bad")
    assert 0 + (0 - 4) / 16 * 150 == -37.5
    assert "[18.08 mA]" in text("r1-measure") and "-37.5" in text("r1-measure")


def test_loose_wire_holds_the_reference():
    ma = 4 + 16 * 0.99 * 132 / 150
    q, state = reference_mvar(ma, 0.0)
    assert q == pytest.approx(8.25) and state == "normal"
    assert reference_mvar(0.0, q) == (q, "hold and alarm")
    assert "+8.25 Mvar" in text("r2-controller")


def test_uncertainty_by_drawing():
    rng = np.random.default_rng(34)
    lim = (0.5, 0.2 * 150 / 132, 0.021 / 14.08 * 100)
    e = sum(rng.uniform(-a, a, 200_000) for a in lim)
    assert e.std() == pytest.approx(0.329, abs=0.004)
    assert 2 * e.std() / 4 * 33 == pytest.approx(5.4, abs=0.1)


def test_two_wire_error():
    assert 2 * 0.0175 * 50 / 0.75 / 0.38 == pytest.approx(6.1, abs=0.1)


def test_pulse_share_by_drawing():
    start = np.random.default_rng(1).uniform(0, 50, 200_000)
    seen = (np.floor((start + 20) / 50) > np.floor(start / 50))
    assert 1 - seen.mean() == pytest.approx(0.60, abs=0.01)


@pytest.mark.parametrize("cycle, over", [(0.1, 0.4), (0.5, 30.7), (1.0, 96.8)])
def test_cycle_overshoot(cycle, over):
    """Second route: the plant is solved exactly between two samples and the
    controller uses the difference form; no code of the lessons is called."""
    dt = 0.005
    decay = math.exp(-dt / 2.0)
    wait = [0.0] * round(0.265 / dt)            # rest of the path
    y = u = last = 0.0
    held, top = 0.0, 0.0
    for k in range(int(80 / dt)):
        if k % round(cycle / dt) == 0:
            held = u                            # output of the cycle before
            err = 1.0 - y
            u += 1.5 * (err - last) + 0.8 * cycle * err
            last = err
        wait.append(held)
        x = wait.pop(0)
        y = x + (y - x) * decay
        top = max(top, y)
    assert (top - 1) * 100 == pytest.approx(over, abs=2.5)


def test_cycle_limit_both_sides():
    lim = (0.5 - 0.265) / 1.5
    ages = np.arange(0, 1, 1e-4) + 1                 # age of the held output, in cycles
    assert ages.mean() == pytest.approx(1.5, abs=1e-3)
    assert lim == pytest.approx(0.157, abs=0.001)
    assert 0.265 + 1.5 * 0.15 < 0.5 < 0.265 + 1.5 * 0.16
    assert np.abs(le.cycle_step(2.0, True, 60)).max() > 10       # it grows


def test_margin_from_the_open_loop():
    w = 0.7653
    g = complex(1.5, -0.8 / w) / complex(1, 2 * w)
    assert abs(g) == pytest.approx(1, abs=1e-3)
    pm = 180 + math.degrees(math.atan2(g.imag, g.real))
    assert pm == pytest.approx(88.3, abs=0.1)
    assert pm - math.degrees(w * 1.765) == pytest.approx(11, abs=0.3)


def test_battery_minute_by_minute():
    left, t = 250 / (1.11 * 1.25 * 1.10) * 60, 0        # A min
    while True:
        load = 150 if t == 0 else 44.697
        if left - load < 100:                           # keep the last peak
            break
        left, t = left - load, t + 1
    assert (t + 1) == pytest.approx(216, abs=1.5)
    raw, sized, hours = ex.battery(44.697, 250)
    assert sized == pytest.approx(277, abs=0.3) and hours == pytest.approx(3.6, abs=0.02)
    assert "[3.6]" in text("r5-supply")


def test_pair_of_controllers():
    one = 24 / 50024 * 8760
    total = one * 24 / 50024 + 0.02 * one + 0.05 * one
    assert one == pytest.approx(4.2, abs=0.01) and total * 60 == pytest.approx(18, abs=0.5)
    assert one / total == pytest.approx(14, abs=0.3)


def test_io_table_as_printed():
    """Adds the rows printed in the chapter, digit by digit."""
    digits = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    body = text("r3-design").split("{#tbl-ch34-io}")[0].split("| تجهیز |")[1]
    rows = [[int(c.strip(" *").translate(digits)) for c in line.strip("|").split("|")[-3:]]
            for line in body.splitlines() if line.startswith("|") and ":--" not in line]
    parts, total = rows[:-1], rows[-1]
    assert len(parts) == 6 and [sum(c) for c in zip(*parts)] == total == [54, 133, 35]
    cards = [math.ceil(n * 1.2 / size) for n, size in zip(total, (8, 16, 16))]
    assert cards == [9, 10, 3] and list(le.totals(le.EQUIPMENT)) == total


def slow_meter(ssc, share, seconds):
    """Discrete map of the droop loop with an instantly following converter."""
    g, dv, q = 33 / 0.04 / ssc, -0.01, 0.0
    for _ in range(seconds):
        q += share * (-dv / 0.04 * 33 - q)
        dv = -0.01 + q / ssc
    final = -0.01 / (1 + g)
    return abs(dv - final) / (0.01 - abs(final))


@pytest.mark.parametrize("ssc, share, after8", [(900, 1.0, 0.50), (900, 0.3, 0.001)])
def test_slow_meter_against_the_simulation(ssc, share, after8):
    y = le.droop_loop(ssc, share, 1.0)
    final = -0.01 / (1 + 33 / 0.04 / ssc)
    sim = abs(y[round(7.99 / 0.005)] - final) / (0.01 - abs(final))
    assert slow_meter(ssc, share, 8) == pytest.approx(after8, abs=0.01)
    assert sim == pytest.approx(slow_meter(ssc, share, 8), abs=0.02)


def test_slow_meter_weak_grid():
    assert slow_meter(300, 1.0, 3) > 10 and slow_meter(300, 0.3, 3) < 0.01
    assert np.ptp(le.droop_loop(300, 1.0, 1.0)[-400:]) > 0.1      # between the limits


def test_windows_of_half_cycles():
    def spread(ms):
        t = np.arange(0, ms, 0.01) / 1000
        r = [math.sqrt(2 * np.mean(np.sin(2 * math.pi * 50 * t + a) ** 2))
             for a in np.linspace(0, math.pi, 40)]
        return min(r), max(r)
    assert spread(30) == pytest.approx((1, 1), abs=1e-3)
    assert spread(25) == pytest.approx((0.934, 1.062), abs=2e-3)


def test_break_before_the_transducer():
    """0 V at a healthy transducer: good quality, impossible value."""
    assert read_input(4.0, 0, 150) == (pytest.approx(0), "good")
    assert "[4 mA]" in text("r2-controller") and "T-07" in text("r2-controller")


def test_export_limits_rule():
    ok = [(0, 100, True, True, 0), (60, 40, True, True, 60)]
    f = lambda more: [r[2:] for r in ic.judge_limits(ok + more, 0, 100, 30, 900, 100)[2:]]
    assert f([(120, 0, False, True, 120)]) == [(40, "bad quality")]
    assert f([(120, 0, True, False, 120)]) == [(40, "sender not allowed")]
    assert f([(120, 0, True, True, 30)]) == [(40, "old message")]
    assert f([(120, 140, True, True, 120)]) == [(40, "out of range")]
    assert f([(120, 0, True, True, 120)]) == [(0, "obeyed")]
    steps = [(120, 60, True, True, 120), (180, 80, True, True, 180)]
    assert f(steps) == [(60, "accepted"), (60, "confirmation asked")]
    assert f(steps + [(1080, 80, True, True, 1080)])[-1] == (80, "accepted")


def test_after_one_hour():
    k = 1.11 * 1.25 * 1.10
    i24, racks = 465 / 0.9 / 110, 150 / 0.9 / 110
    rest = lambda keep: (150 + (40 + i24) * 59 + (40 + keep) * 179 + 100) / 60 * k
    assert rest(i24 - racks) == pytest.approx(270, abs=0.5)
    assert rest(0) == pytest.approx(256, abs=0.5)


def test_line_ends():
    i = 100e3 / math.sqrt(3) / 132
    assert 3 * i * i * 0.847 / 1e6 == pytest.approx(0.49, abs=0.005)
    assert 3 * i * i * 2.824 / 1e6 - 0.3478 == pytest.approx(1.27, abs=0.01)


def test_wiring_interval_by_binomial_sums():
    assert stats.binom.sf(0, 125, 0.00041) == pytest.approx(0.05, abs=0.002)
    assert stats.binom.cdf(1, 125, 0.0374) == pytest.approx(0.05, abs=0.002)


def test_sheet_values():
    i, k = 40 + 620 / 0.9 / 110, 1.11 * 1.25 * 1.10
    assert (150 + 100 + i * 238) / 60 * k == pytest.approx(286, abs=0.6)
    assert (250 / k * 60 - 250) / i / 60 + 2 / 60 == pytest.approx(3.5, abs=0.03)
    assert (300 / k * 60 - 250) / i / 60 + 2 / 60 == pytest.approx(4.2, abs=0.05)
    assert i + 1.1 * 300 / 10 == pytest.approx(79.3, abs=0.05)
    assert 47 + 380 / 5.5 / 5.6 > 55
    assert "[286 Ah]" in text("y-project")
