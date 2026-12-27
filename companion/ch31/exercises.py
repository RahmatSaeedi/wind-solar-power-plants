"""Chapter 31, worked steps and exercises: every number of the answers.

    python -m companion.ch31.exercises

Writes companion/ch31/expected/exercises.txt. Teaching values only.
"""
from __future__ import annotations

import math

from companion.ch31 import lessons as le
from companion.ch31 import sources as src
from companion.ch31.common import emit
from plantp import logistics as lg

G = le.G


def axle(payload, trailer, n, share=.05):
    return (trailer + (1 - share) * payload) * G / n


def moment(gross_t, span, group):
    return gross_t * G * (span / 4 - group / 8)


def chart(r):
    return lg.chart_capacity(r, src.CRANE_CHART)


def slide_speed(mu):
    a = 74 * 3 * .6
    return math.sqrt(mu * 25 * G * 1e3 / (.5 * 1.09 * (1.2 * a + mu * .5 * 74 * 3)))


def push(v, area, rho=1.1, cd=1.2):
    return .5 * rho * cd * area * v * v / 1e3


def run_below(series, limit):
    best = run = 0
    for x in series:
        run = run + 1 if x < limit else 0
        best = max(best, run)
    return best


HOURS = (6.1, 7.4, 8.8, 9.6, 10.3, 9.1, 8.2, 7.9, 8.6, 9.4, 9.8, 11.0)


def main() -> None:
    s2 = le.sections()[1]
    gross = 122 + 34 + 30
    out = [
        "self-tests",
        f"section 2 thicker 10 %: +{.1 * s2:.0f} t; axle {axle(122, 34, 14):.0f}",
        f"100 t, group 12 on 20 m: {moment(100, 20, 12):.0f} kNm",
        f"clearance at 0.22 m deck: {100 * (4.85 - 4.5 - .22):.0f} cm",
        f"section l 12.5, w 3: {le.radius_for(12.5, 3):.0f} m; blade 10 % longer: width {1.1 ** 2:.2f}",
        f"transformer on wet gravel: {100 * (.3 * 33.6 / 127 - .02):.1f} %",
        f"port, 6.5 d a set: sixth waits {5 * 6.5:.1f}, paid {5 * 6.5 - 21:.1f}",
        f"hub securing: {.5 * 45 * G:.0f} kN",
        f"nacelle 110+8 at 20.25: {118 / chart(20.25):.2f}",
        f"3000 kN on 5 x 8: {3000 / 40:.0f} kPa",
        f"hub 50 t at 60 deg: {50 * G / 2 / math.cos(math.radians(30)):.0f} kN",
        f"cover 5 t, 30 m2 at 8: {100 * push(8, 30) / (5 * G):.1f} %; blade {100 * push(8, 185) / (30 * G):.1f} %",
        f"three bad days: {.37 ** 3:.3f}; bare 0.50 Hz: {.5 * 3 / .2:.1f} m/s",
        f"two joints with two tools: {2 * 24 / 5:.1f} h",
        f"sample, zero allowed, 4 %: {.96 ** 50:.2f}; no pump needed {math.exp(-.3 * 6 / 4.33):.2f}",
        f"keeping two nacelles four weeks more: {2 * 7.5:.0f} h",
        f"leave or stay: {(300 + 5 * 40) / 40:.1f} d; buffer P {3 / 29:.2f}, {10 / 29:.2f}",
        f"a quarter of the energy: {1435 / 4:.0f} k u",
        f"75 mm cable: barrel {29 * .075:.2f} m",
        "",
        "worked steps",
        f"1 axle {axle(122, 34, 14):.0f}; gross {gross} t; river {moment(gross, 32, 21):.0f} ratio {moment(gross, 32, 21) / 9000:.2f};"
        f" overpass {moment(gross, 24, 21):.0f} ratio {moment(gross, 24, 21) / 6500:.2f}; canal ratio {le.moment_ratio(gross, 21, 12, 4200):.2f}",
        f"  limit on the river: {9000 / (32 / 4 - 21 / 8) / G:.0f} t; crane {127 / chart(20.25):.2f}; headroom {100 * (4.85 - .3 - 4.12):.0f} cm",
        f"2 hub: use {50 / chart(20.25):.2f}; push {push(10, 25):.2f} kN = {100 * push(10, 25) / (50 * G):.2f} %; "
        f"days 294/365 = {294 / 365:.2f}; two days in a row {(294 / 365) ** 2:.2f}",
        f"3 buffer: P {5 / 40:.3f}; {2 + 1.150 * 4:.1f} d",
        "",
        "exercises",
        f"9 axle {axle(89, 30, 10):.0f}",
        f"10 payload {(120 * 16 / G - 42) / .95:.0f} t",
        f"11 moment, load over the whole span {moment(232, 24, 24):.0f}; gross {6500 / 3 / G:.0f} t",
        f"12 R {le.radius_for(29, 3):.0f} m against {le.radius_for(26, 3):.0f}; at 60 m inside {le.one_vehicle(60, 58)[0]:.1f}, "
        f"tip {le.one_vehicle(60, 58)[1]:.1f}",
        f"13 inside {le.one_vehicle(90)[0]:.1f}, tip {le.one_vehicle(90)[1]:.1f}; held at both ends {le.widening(90, 37):.1f}",
        f"14 slope {100 * (.4 * 68 / 262 - .02):.1f} %",
        f"15 convoys {7 * 2 / 5:.1f}; weeks {36 / 2.8:.1f}, days {36 / 2.8 * 7:.0f}",
        f"16 closure {108 / 4 * 25 / 60:.1f} h",
        f"17 radius {12 + 1.5 + 1.75 + 4.5:.2f}; chart {chart(19.75):.0f}; use {168 / chart(19.75):.2f}",
        f"18 chart {1.2 * chart(20.25):.0f}, use {168 / 1.2 / chart(20.25):.2f}; load {(970 + 168) * G:.0f} kN, mean {(970 + 168) * G / 36:.0f} kPa",
        f"19 edge {277 * 1.5:.0f}, other edge {277 * .5:.0f}",
        f"20 mat width {6991 / 12 / 51:.1f} m",
        f"21 sling {50 * G / 2 / math.cos(math.radians(22.5)):.0f}, {50 * G / 2 / math.cos(math.radians(60)):.0f} kN",
        f"22 push {push(10, 84):.1f} kN, {100 * push(10, 84) / (61 * G):.2f} %, {15 * push(10, 84) / (61 * G):.2f} m",
        f"23 longest run {run_below(HOURS, 10)} h below 10, {run_below(HOURS, 9)} h below 9; hours below 10: {sum(x < 10 for x in HOURS)}",
        f"24 critical {.7 * 3.2 / .2:.1f} m/s, band {.85 * 11.2:.1f}-{1.15 * 11.2:.1f}",
        f"25 two turbines {2 * 2265} m2; on 5,000 m2: {5000 / 2265:.1f}",
        f"26 slides from {slide_speed(.4):.1f} (0.4), {slide_speed(.25):.1f} (0.25), {slide_speed(.6):.1f} m/s (0.6)",
        f"27 n 80, c 1, 4 %: {le.accept(80, 1, .04):.2f}; n 50: {le.accept(50, 1, .04):.2f}",
        f"28 mean {.3 * 3 / 4.33:.2f}, stock {le.stock(.3 * 3 / 4.33)}",
        f"29 mean wait {1 / .63 - 1:.2f} d; 12 rotors {12 * (1 / .63 - 1):.1f} d; nacelle day {1 / .72 - 1:.2f}, {12 * (1 / .72 - 1):.1f};"
        f" both {12 * (1 / .63 + 1 / .72 - 2):.1f}",
        f"30 {(200 + 6 * 35) / 35:.1f} d",
        f"31 campaign {180 + 156 * 41.5:,.0f}; more {156 * 12.5:,.0f}; a turbine {(180 + 156 * 41.5) / 12:.0f}, total {877 - 392 + (180 + 156 * 41.5) / 12:.0f}",
        f"32 barrel {29 * .085:.2f} m, radius {15 * .085:.2f}",
        f"33 long part first {.0259 * 250 * math.exp(.35 * math.pi / 2) + .0259 * 50:.1f}; short part first "
        f"{.0259 * 50 * math.exp(.35 * math.pi / 2) + .0259 * 250:.1f} kN",
        f"34 up {(.05 + .02) * 72 * G:.0f}, down {(.05 - .02) * 72 * G:.0f} kN",
        f"38 lorries: {7 * 29} k u; 40 month {36 - 24}",
    ]
    emit("exercises", out)


if __name__ == "__main__":
    main()
