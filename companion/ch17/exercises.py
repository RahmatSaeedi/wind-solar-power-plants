"""Chapter 17 (rewrite of 2026-12): answers of the exercises, self-tests
and step-by-step examples.

    python -m companion.ch17.exercises
"""
from __future__ import annotations

import math

import numpy as np

from companion.ch17 import lessons as le, sources as src
from companion.ch17.common import EXPECTED
from plantp import datapack

OUT: list[str] = []


def say(key: str, **kw) -> None:
    OUT.append(f"{key}: " + ", ".join(f"{k}={v:.5g}" for k, v in kw.items()))


def tan_of(pf: float) -> float:
    return math.tan(math.acos(pf))


def shifted_pumps(first: int) -> tuple[float, int]:
    """Peak (MW) and hour of the peak day when the twelve pumping hours
    start at `first`; the pumps take 8.1 MW, their mean on that day."""
    c = src.regional()
    d = slice(189 * 24, 190 * 24)
    rest = c["town"][d] + c["industry"][d]
    pump = c["pump"][d][c["pump"][d] > 0].mean()
    on = [(first + k) % 24 for k in range(12)]
    new = rest.copy()
    new[on] += pump
    return float(new.max()), int(new.argmax())


def rooftop(mw: float) -> tuple[float, int, float]:
    """Peak (MVA) of the 132/33 kV transformers, its hour and the years to
    63 MVA at 2 % when `mw` of rooftop panels feed the 33 kV side. Panels
    give 85 % of rating times the horizontal irradiance in kW/m2; the
    reactive load stays."""
    sun = .85 * datapack.load_hourly()["ghi_wm2"].to_numpy(float) / 1000
    p = le.load()
    s = np.hypot(p - mw * sun, p * tan_of(.92))
    k = int(s.argmax())
    return float(s[k]), k % 24, le.years_to(63, float(s[k]), .02)


def selftests() -> None:
    for mw in (0, 20, 40):
        peak, hour, years = rooftop(mw)
        say(f"T rooftop {mw} MW", mva=peak, hour=hour, years=years)
    say("T rooftop sun at the peak", share=100 * .85 * .3102)
    say("T interval", half=50, hour=max((40 + 44) / 2, (50 + 42) / 2), mwh=(40 + 44 + 50 + 42) / 2)
    say("T metrics", lf=120e3 / 20 / 8760, h=120e3 / 20)
    say("T diversity", cf=14 / 20, df=20 / 14)
    say("T growth", double=math.log(2) / math.log(1.03), rate=100 * ((63 / 56.34) ** .1 - 1))
    say("T night", kw=45 + 20 + 15 + 230 + 60 + 25)
    say("T hvac", mwh=50 * 14 * 365 / 1e3)
    say("T resilience", h35=.25 * 40 * .93 / .195, soc400=le.soc_needed(400, 24))
    say("T netflow", up=40, down=10, largest=82.8 - 10)
    say("T security", h=40 * .8 * .93 / 20)
    say("T capacity", use=100 * 60 / .9 / 70, rise=100 * le.R * 50 / 132 ** 2, scr=6)
    say("T hosting", cap=60 + 25, up120=120 + 15.1, thermal=133,
        volt=.011 * 132 ** 2 / (le.R + le.X * tan_of(.95)), less=105.1 - 8)
    say("T dynamic", static=95 - 65.1, moving=95 - 88)
    say("T loss", p80=le.R * (80 / 132) ** 2, half_year=le.R * (100 / 132) ** 2 * 4380)
    say("T cost", deep=14.48 + 14 * 100 / 200)
    say("T factory", lf=167e3 / 25.7 / 8760)


def exercises() -> None:
    p = np.array([22, 20, 26, 38, 44, 30.])
    say("9", mwh=p.sum(), mean=p.mean(), lf=p.mean() / p.max())
    say("10", mean=(30 + 34 + 41 + 35) / 4, more=100 * (41 / 35 - 1))
    say("11", cf=31 / 39, df=39 / 31)
    say("12", n=le.years_to(50, 40, .04))
    say("13", s=30 / .88, q=30 * (tan_of(.88) - tan_of(.97)), s2=30 / .97)
    net = np.array([60, 85, 40, 5]) - np.array([35, 30, 45, 38])
    say("14", up=net[net > 0].sum(), down=-net[net < 0].sum(), sum=net.sum())
    say("15", rise=100 * (1.2 * 80 + 4 * 20) / 132 ** 2, kv=1.32 * (1.2 * 80 + 4 * 20) / 132 ** 2 * 100)
    say("16", one=700 / 50, both=700 / 140)
    f = le.R / 132 ** 2
    say("17", loss=f * (1e4 * 2000 + 2500 * 3000), mean=35e4 / 8760,
        wrong=f * (35e4 / 8760) ** 2 * 8760)
    say("18", up=45 + 12, heat=90 * .95)
    say("19", mwh=.15 * 36 / .93, soc=10 + 100 * .15 * 36 / .93 / 20,
        real=3.6 / .93, soc_real=10 + 100 * 3.6 / .93 / 20)
    say("20", own=.45 * 12 + 9.5, shallow=.45 * 12 + 9.5 + 1.8,
        deep=.45 * 12 + 9.5 + 1.8 + 14 * 100 / 250)
    say("21", a=100 * 274.5 / 281, b=100 * 290.6 / 301)
    say("31", cap=80 + 15.1)
    say("32", save=8760 * 70, pay=900 / 613.2)
    say("34", ratio=753.87 / 484, share=100 * 33.7 / 100)
    for first in (6, 18, 22):
        say(f"35 pumps from {first}", peak=shifted_pumps(first)[0], hour=shifted_pumps(first)[1])
    g, d = le.plant(), le.load()
    cut = np.clip(2 * g - d - 90, 0, None)
    say("36", hours=int((cut > 0).sum()), gwh=cut.sum() / 1e3, share=100 * cut.sum() / g.sum())


def annuity(rate: float, years: int) -> float:
    q = (1 + rate) ** years
    return rate * q / (q - 1)


def steps() -> None:
    say("S1", kva=215 * 1.25 / .9, kva320=535 * 1.25 / .9)
    say("S2 line", mw=le.R * (100 / 132) ** 2, year=753.87 * 70)
    k = annuity(.07, 25)
    say("S2 rent", factor=k, build=4.98 * k, rent=4.98 * k + .0528, rent_no_interest=4.98 / 25 + .0528)


def main() -> None:
    selftests()
    exercises()
    steps()
    (EXPECTED / "exercises.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
