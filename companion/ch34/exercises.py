"""Chapter 34: answers of the exercises and the project sheet IC-001 (teaching data)."""
from __future__ import annotations

import math

from companion.ch34.lessons import say, OUT, cycle_step
from companion.ch34.common import emit
from plantp import instrumentation as ic

K = 1.11 * 1.25 * 1.10
WC, PM = 0.7653, 88.286


def battery(i: float, ah: float) -> tuple[float, float, float]:
    """Raw Ah, sized Ah for 4 h, and hours of a battery of `ah` (method of ch 23)."""
    raw = (150 + i * 238 + 100) / 60
    return raw, raw * K, ((ah / K * 60 - 250) / i + 2) / 60


def sheet() -> None:
    say("sheet scaling", ma=ic.eng_to_ma(132, 0, 160), ma12=ic.eng_to_ma(158.4, 0, 160),
        dead=ic.ma_to_eng(0, 0, 160))
    u = [0.2 / math.sqrt(3), 0.1 * 160 / 132 / math.sqrt(3), 0.021 / 13.2 * 100 / math.sqrt(3)]
    k2 = 2 * math.sqrt(sum(x * x for x in u))
    say("sheet uncertainty", vt=u[0], tx=u[1], ai=u[2], k2=k2, kv=1.32 * k2, mvar=k2 / 4 * 33)
    for late in (True, False):
        d = 0.265 + (1.5 if late else 0.5) * 0.2
        y = cycle_step(0.2, late)
        say(f"sheet cycle late={late}", d=d, margin=PM - math.degrees(WC * d),
            over=(y.max() - 1) * 100)
    i = 620 / 0.9 / 110
    raw, ah, h = battery(40 + i, 250)
    say("sheet battery", a=i, raw=raw, ah=ah, hours250=h, hours300=battery(40 + i, 300)[2],
        charger=40 + i + 1.1 * 300 / 10)
    say("sheet panel", rise=380 / 5.5 / 5.6, at42=42 + 380 / 30.8, at47=47 + 380 / 30.8)
    dv = 12 * 2 * 40 * 0.0175 / 4
    say("sheet feeder", drop=dv, end=96.25 - dv)
    say("sheet modules", ai=60 * 1.2 / 8, di=150 * 1.2 / 16, do=38 * 1.2 / 16)
    say("sheet calibration", own=(0.10 - 0.04) / 0.04, plant=(0.20 - 0.04) / 0.04)


def steps() -> None:
    say("step 1", zero=ic.eng_to_ma(0, -120, 120), at60=ic.eng_to_ma(60, -120, 120),
        dead=ic.ma_to_eng(0, -120, 120), err=0.002 * 240, pct=0.48 / 60 * 100)
    raw = (3 * 479 + 20) / 60
    say("step 2", raw=raw, sized=raw * K, drop=3 * 2 * 80 * 0.0175 / 2.5)
    d = 0.18 + 1.5 * 0.2
    say("step 3", late=(0.5 - 0.18) / 1.5, same=(0.5 - 0.18) / 0.5, d=d,
        margin=PM - math.degrees(WC * d))


def questions() -> None:
    say("e scaling", kv8=ic.ma_to_eng(8, 0, 150), c=ic.ma_to_eng(10, -20, 80))
    say("e loop", ohm=(24 - 15) / 0.022 - 250, m=((24 - 13) / 0.022 - 250) / (2 * 0.0175 / 1.5))
    u = math.sqrt((0.2 ** 2 + 0.1 ** 2 + 0.1 ** 2) / 3)
    say("e uncert", c=u, k2=2 * u)
    say("e ct", a=10e3 / math.sqrt(3) / 132, pct=10e3 / math.sqrt(3) / 132 / 6)
    say("e phase", mvar=80 * math.radians(15 / 60))
    say("e rtd", r=ic.pt100_r(60), err=2 * 0.0175 * 80 / 1.5 / 0.385)
    say("e filter", noise=0.4 * math.sqrt(0.02 / 2 / 0.25), budget=315 + 150)
    say("e cal", years=(0.5 - 0.05) / 0.15, clock_s=0.005 / 10e-6, week=10e-6 * 7 * 86400)
    say("e scan", worst=10 + 2 * 20 + 10 + 40, miss=100 * (1 - 15 / 20))
    say("e cycle", late=(0.5 - 0.365) / 1.5, same=0.265 + 0.15)
    say("e watchdog", two=0.002 ** 2 * 365 * 8640, three=0.002 ** 3 * 365 * 8640)
    one = 12 / 80012 * 8760
    say("e pair", one=one, total=one * 12 / 80012 + 0.05 * one)
    say("e modules", ai=70 * 1.25 / 8, di=100 * 1.25 / 32)
    say("e panel", rise=320 / 5.5 / 4.5, area=320 / 5.5 / 8)
    say("e defects", n=40 / (1 - math.exp(-0.25 * 6)), left=40 / (math.exp(1.5) - 1))
    raw, ah, h = battery(43, 250)
    say("e battery", raw=raw, ah=ah, hours=h, per2=2 * 238 / 60)
    say("e uv", drop4=2 * 0.0175 * 60 * 15 / 4, area=2 * 0.0175 * 60 * 15 / 8.25)
    say("e hold", ms=0.5 * 2 * 940e-6 * (325 ** 2 - 200 ** 2) / (480 / 0.9) * 1000)
    say("e fire", ah=(1.5 * 24 + 4 * 0.5) * 1.25)
    say("e freq", mw=0.005 / 2 * 110, tol=math.hypot(0.6, 0.5))
    ia = 80e3 / math.sqrt(3) / 132
    say("e line", a=ia, mw=3 * ia ** 2 * 0.847 / 1e6, mvar=3 * ia ** 2 * 2.824 / 1e6 - 0.3478)
    say("e burn", c100=6 * (1 - math.exp(-1)), none125=100 * (1 - 0.1 ** (1 / 125)))


def main() -> None:
    OUT.clear()
    sheet()
    steps()
    questions()
    emit("exercises", OUT)


if __name__ == "__main__":
    main()
