"""Chapter 2 rewrite: the printed numbers, by a second route where there is one."""
import math

from companion.ch02 import lessons as ls


def test_corrections_join_the_page_to_chapter_1():
    h, _, _, raw = ls.data()
    steps = ls.page_steps(h, raw)
    assert abs(steps[0][1] - 75619.3) < 0.1            # the page as written
    assert abs(steps[-1][1] - 289842) < 1              # generation in chapter 1


def test_row_of_modules():
    s = ls.row_stack()
    assert s["nominal"] == 26 * 1134 + 25 * 20 and s["worst"] == 77
    assert abs(s["rss"] - math.sqrt(129)) < 1e-9
    sigma = s["rss"] / math.sqrt(3)                    # even spread: t / sqrt(3) each
    assert abs(s["even"] / (3 * sigma) - 1) < 0.02     # nearly normal: three sigma


def test_acceptance_chances():
    assert abs(ls.below_guarantee(98.5) - 0.5) < 1e-12
    assert ls.below_guarantee(98.4) > 0.7 > 0.05 > ls.below_guarantee(98.8)


def test_torque_gives_the_power_back():
    omega, torque = ls.rotor_torque()
    assert abs(omega * torque - 5.0) < 1e-12


def test_exercise_numbers():
    from companion.ch02 import exercises as ex

    e, cf, big_u, p90 = ex.variant()
    assert e == 287_479 and round(cf, 3) == 0.410 and round(p90, 1) == 274.5
    assert abs(ex.phi(1.2816) - 0.9) < 1e-4
    assert abs(ex.rss(3, 4) - 5) < 1e-12


def test_a_bias_turns_the_answer_to_the_lender():
    from companion.ch02 import lessons as le
    assert abs(le.lender(p50=289.7, u=10.1) - 0.10) < 0.01
    assert abs(le.lender() - 0.64) < 0.01


def test_square_sum_fails_near_rated_power():
    from companion.ch02 import lessons as le
    _, curve, _, _ = le.data()
    by_slope, by_draws, shift = le.near_rated(curve)
    assert by_draws > 1.5 * by_slope and shift < -10
