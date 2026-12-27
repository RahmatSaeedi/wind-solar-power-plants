"""Chapter 32, exercises: every number of the answer section.

Run from the project root:   python -m companion.ch32.exercises
Writes companion/ch32/expected/exercises.txt.
Teaching values only (A-368 to A-375).
"""
from __future__ import annotations

import math

from companion.ch32 import lessons as le
from companion.ch32 import sources as src  # noqa: F401  (path of plantp)
from companion.ch32.common import emit

G = 9.81


def rate(n: float, hours: float) -> float:
    return n / hours * 200_000


def fall(rope: float, absorber: float) -> float:
    return rope + absorber + 0.3 + 1.5 + 1.0


def purge_min(volume: float, flow: float, share: float) -> float:
    return volume / flow * 60 * math.log(1 / share)


def stop(kmh: float, react: float = 1.5, mu: float = 0.45) -> float:
    v = kmh / 3.6
    return v * react + v * v / (2 * mu * G)


def leq8(parts: list[tuple[float, float]]) -> float:
    return 10 * math.log10(sum(h * 10 ** (x / 10) for h, x in parts) / 8)


def pool_mw(area: float) -> float:
    return 0.039 * 46 * area


def flux(q_mw: float, r: float, chi: float = 0.3) -> float:
    return chi * q_mw * 1000 / (4 * math.pi * r * r)


def rset(people: int, detect: float = 30, decide: float = 60,
         doors: int = 1) -> float:
    return detect + 30 + decide + 25 / 1.2 + people / (1.3 * doors)


def medical(km: float, kmh: float = 25) -> float:
    return 6 + km / kmh * 60


def main() -> None:
    f = 0.05 * 0.1 ** 3
    t07 = le.turbine_roads()["T07"]
    line, road = le.tower_by_line(18), le.tower_by_road(18)
    out = ["exercises of chapter 32: numbers of the answers",
           " self-tests",
           f"  barriers: {f:.1e} a year, once in {1 / f:,.0f} years",
           f"  zero events in 100,000 h: {rate(3.0, 100_000):.1f}",
           f"  classes for 38: {math.ceil(38 / 12)}",
           f"  body: {120 / 1000 * 1000:.0f} mA",
           f"  fall 1.5 + 1.2: {fall(1.5, 1.2):.1f} m",
           f"  purge half: {purge_min(20, 100, 0.5):.1f} min",
           f"  heat hours avoided, 05-13 for 11-19: {1 - 36 / 208:.0%}",
           f"  thunder 12 s: {12 * 340 / 1000:.1f} km",
           f"  stop 40 km/h, 2.5 s: {stop(40, 2.5):.1f} m",
           f"  noise 2 h of 95: {leq8([(2, 95)]):.0f} dB(A)",
           f"  climb 90 kg 60 m: {90 * G * 60 / 1000:.0f} kJ",
           f"  detector 1 MW vs 100 kW: "
           f"{math.sqrt(1000 / .0469) - math.sqrt(100 / .0469):.0f} s",
           f"  flame length at half fuel: x{0.5 ** 0.46:.2f}",
           f"  spurious: {60 * 0.03:.1f} a year",
           f"  water 240 m3 at 2,000: {240_000 / 2000:.0f} min",
           f"  runoff: {120 * 0.5 + 1500 * 0.02:.0f} m3",
           f"  PFD: {0.04 * 0.25 / 2:.3f}",
           f"  door 10 people: {10 / 1.3:.1f} s, RSET {rset(10):.0f} s",
           f"  sample of 30: {0.05 ** (1 / 30):.1%}",
           f"  camp at 60 % local: {450 * .4 * .07 * 1.8:.1f} m3/day",
           f"  buses, city at 70 km: {0.5 * 2 * 131_040 / 1e6:.2f} accidents",
           f"  night team at 2 min: {2 + 1 + 2 + 12 + 15 + 10} min",
           f"  tower at 11 km: {medical(11):.1f} min",
           f"  check-in 45 min: mean {45 / 2 + 35:.1f}, worst {45 + 35}",
           f"  AED 200 m: {2 + 400 / 80:.0f} min",
           f"  faults left after 5: {40 * math.exp(-0.4):.0f}",
           " exercises",
           f"  9  rate 4 in 250,000 h: {rate(4, 250_000):.1f}",
           f"     zero in 250,000 h: {rate(3.0, 250_000):.1f}",
           f"  10 mean 1.2, none: {math.exp(-1.2):.0%}",
           f"  11 barriers 3: {0.16 * .1 ** 3:.1e}, 1 out {0.16 * .01:.1e}",
           f"  12 body 48 V wet: {48 / 800 * 1000:.0f} mA",
           f"  13 fall 2.0 m: {fall(2.0, 1.75):.2f} m",
           f"  14 purge 30 m3 at 300 to 1 %: "
           f"{purge_min(30, 300, 0.01):.0f} min",
           f"  15 stop 50: {stop(50):.0f} m, 50 and wet .3 "
           f"{stop(50, mu=.3):.0f} m",
           f"  16 noise 98 x1, 90 x2, 80 x4: "
           f"{leq8([(1, 98), (2, 90), (4, 80)]):.1f}",
           f"     1/2 h at 98: "
           f"{leq8([(.5, 98), (2, 90), (4, 80)]):.1f}",
           f"  17 growth medium .0117 to 100 kW: "
           f"{math.sqrt(100 / .0117):.0f} s",
           f"  18 pool 90: {pool_mw(90):.0f} MW, flux at 25 m "
           f"{flux(pool_mw(90), 25):.1f}, r12.5 "
           f"{math.sqrt(.3 * pool_mw(90) * 1000 / (4 * math.pi * 12.5)):.1f}",
           f"  19 water 100 m3 at 2,000: {100_000 / 2000:.0f} min; refill "
           f"180 at 39: {180_000 / 39 / 60:.0f} h",
           f"  20 runoff 120 x .7 + 1,800 x .025: "
           f"{120 * .7 + 1800 * .025:.0f} m3",
           f"  21 PFD .02 six months: {.02 * .5 / 2:.3f}; two "
           f"{(.02 * .5) ** 2 / 3:.1e}",
           f"  22 RSET 20 people, drill: {rset(20, decide=30):.0f} s",
           f"  23 sample 60 clean: {0.05 ** (1 / 60):.1%}",
           f"  24 T07 at 40 km/h: {medical(t07, 40):.0f} min, down "
           f"{40 + medical(t07, 40):.0f} min",
           f"  25 radio 1.5 and 50: "
           f"{3.57 * (math.sqrt(1.5) + math.sqrt(50)):.1f} km",
           f"  26 store 0.5 x 40: {0.5 * 40:.0f}, benefit "
           f"{0.8 * 20:.0f}, net {0.8 * 20 - 6:.0f}",
           f"  27 theft hidden, 14 days: {14 / 2:.0f}; two a year "
           f"{2 * 14 / 2:.0f}",
           f"  28 noise 110 at 500 m: "
           f"{110 - 20 * math.log10(500) - 8 - 1:.1f}",
           f"  29 actions 9 of 12, 7 with proof: {9 / 12:.0%}, "
           f"{7 / 12:.0%}",
           f"  33 RSET 8 people: {rset(8):.0f} s, with drill "
           f"{rset(8, decide=30):.0f} s",
           f"  tower 18 at 20 km/h: line {medical(line, 20):.1f} min, "
           f"road {medical(road, 20):.1f} min; needed on the road "
           f"{road / 0.4:.1f} km/h",
           f"  hub at T02: {40 + medical(le.turbine_roads()['T02']):.0f} min"]
    emit("exercises", out)


if __name__ == "__main__":
    main()
