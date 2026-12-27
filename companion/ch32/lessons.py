"""Chapter 32 (rewrite of 2026-12): the numbers of the lessons, the worked
examples and the project sheet, and the data of the new figures.

    python -m companion.ch32.lessons

Writes expected/lessons.txt and diagrams/data/ch32-r-*.csv. The first-draft
programs of this folder and their outputs stay as they were: other chapters
and the appendices include some of them. Every input is a teaching value.
None of the results is a safe distance, a fire-system size or a limit.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import stats

from companion.ch14 import lessons as l14
from companion.ch14 import sources as s14
from companion.ch22 import sources as s22  # noqa: F401  (workforce lives in ch 22)
from companion.ch32 import examples_d, lab_i
from companion.ch32 import sources as src
from companion.ch32.common import csv, emit
from plantp import datapack
from plantp import safety as sf
from plantp import siting as st

ROOT = Path(__file__).resolve().parents[2]
LOG: list[str] = []


def say(text: str) -> None:
    LOG.append(text)


# ------------------------------------------------------------- A: system
def zero_hours(rate: float, conf: float = 0.95, per: float = 200_000.0) -> float:
    """Hours without an event that bring the upper bound down to `rate`."""
    return -math.log(1 - conf) * per / rate


FIRMS = [   # contractor, hours, recordable injuries; 11 in all, as in HOURS
    ("civil works", 380_000, 2), ("electrical", 210_000, 1),
    ("turbine erection", 160_000, 6), ("PV mechanical", 240_000, 1),
    ("logistics", 60_000, 1)]


def split_chance(k: int = 6, h: float = 160_000, n: int = 11, total: float = 1_050_000) -> float:
    """Exact: chance that k or more of the n known injuries fall in a share h/total of the hours."""
    return float(stats.binom.sf(k - 1, n, h / total))


def funnel() -> list[tuple]:
    total_n = sum(n for _, _, n in FIRMS)
    total_h = sum(h for _, h, _ in FIRMS)
    out = []
    for name, h, n in FIRMS:
        mu = total_n * h / total_h
        out.append((name, h, n, n / h * 2e5, mu, float(stats.poisson.sf(n - 1, mu)),
                    float(stats.poisson.ppf(.975, mu)) / h * 2e5))
    return out


def chain(start: float, pfd: list[float], n: int = 8) -> float:
    f = start * n
    for p in pfd:
        f *= p
    return f


def system() -> None:
    c, o = src.HOURS["construction (18 months)"], src.HOURS["operation (year 1)"]
    say(f"A hours: {c['hours']:,} h / {src.WORKFORCE['worker_months']:,} worker-months = "
        f"{c['hours'] / src.WORKFORCE['worker_months']:.0f} h a month")
    for k, d in (("construction", c), ("operation", o)):
        for ev in ("lost_time", "recordable"):
            r, lo, hi = sf.incident_rate(d[ev], d["hours"])
            say(f"A rate {k} {ev}: {d[ev]} -> {r:.2f} ({lo:.2f}-{hi:.2f}) per 200,000 h")
    z = zero_hours(0.571)
    say(f"A zero events: -ln(0.05) = {-math.log(.05):.2f}; hours for the bound to reach 0.57: "
        f"{z:,.0f} h = {z / o['hours']:.0f} years of operation")
    say(f"A chance of zero in 52,000 h at the construction rate: {math.exp(-52_000 * 3 / 1_050_000):.2f}")
    for name, h, n, r, mu, p, hi in funnel():
        say(f"A funnel {name}: {n} in {h:,} h, rate {r:.2f}, expected {mu:.2f}, P(this many or more) "
            f"{p:.4f}, 97.5 % line {hi:.2f}")
    p = funnel()[2][5]
    say(f"A funnel: chance that at least one of five looks this odd {1 - (1 - p) ** 5:.3f}")
    say(f"A funnel, exact split of the 11 known injuries: {100 * split_chance():.2f} %; worst of five about "
        f"{100 * (1 - (1 - split_chance()) ** 5):.1f} %")
    x = np.linspace(40_000, 420_000, 60)
    m = 11 / 1_050_000
    csv("ch32-r-funnel.csv", "h,hi", [(f"{q / 1000:.0f}", f"{stats.poisson.ppf(.975, m * q) / q * 2e5:.2f}")
                                       for q in x])
    f = chain(.02, [.1] * 4)
    say(f"A barriers: 8 x 0.02 x 0.1^4 = {f:.1e}; one out {chain(.02, [.1] * 3):.1e}; start for 1e-5: "
        f"{1e-5 / 8 / 1e-4:.4f}")
    for n, k in ((20, 20), (20, 18), (60, 54)):
        lo = stats.beta.ppf(.05, k, n - k + 1)
        hi = stats.beta.ppf(.95, k + 1, n - k) if k < n else 1.0
        say(f"A audit {k} of {n}: {100 * lo:.0f}-{100 * hi:.0f} %; one-sided bound for a clean sample "
            f"{100 * .05 ** (1 / n):.0f} %")


# ------------------------------------------------------------- B: hazards
@lru_cache(maxsize=1)
def year():
    return datapack.load_hourly()


def stopping(kmh: float, tr: float = 1.5, mu: float = .45) -> tuple[float, float]:
    v = kmh / 3.6
    return v * tr, v * v / (2 * mu * 9.81)


def leq(parts: list[tuple[float, float]]) -> float:
    return 10 * math.log10(sum(10 ** (lv / 10) * h for lv, h in parts) / 8)


def wind_chill(t: float, kmh: float) -> float:
    return 13.12 + .6215 * t - 11.37 * kmh ** .16 + .3965 * t * kmh ** .16


def rwl(h: float, v: float, d: float, a: float, fm: float = .85, cm: float = .9) -> float:
    return (23 * min(1, 25 / h) * (1 - .003 * abs(v - 75)) * min(1, .82 + 4.5 / d)
            * (1 - .0032 * a) * fm * cm)


def hazards() -> None:
    d = year()
    g, t, v = (d[k].to_numpy() for k in ("ghi_wm2", "t_air_c", "ws_100m_ms"))
    h = d.index.hour.to_numpy()
    say(f"B stored: container {40.13 / 8 * 1000:,.0f} kWh, half {40.13 / 16 * 1000:,.0f} kWh = "
        f"{40.13 / 16 * 3600:,.0f} MJ; oil of one main transformer {22 * .87 * 46:.0f} GJ")
    say(f"B light: {(g > 50).sum():,} h above 50 W/m2, {((g >= 1) & (g <= 50)).sum()} h faint")
    for u, r in ((50, 2000), (50, 800), (230, 2000), (230, 800)):
        say(f"B body: {u} V over {r} ohm = {1000 * u / r:.1f} mA")
    for a, b in ((1.8, 1.75), (1.0, 1.2), (.3, .6), (2.0, 1.75)):
        say(f"B fall: {a} + {b} -> {sf.fall_clearance(a, b):.2f} m")
    for x in (.5, .1, .01):
        say(f"B purge to {x:.0%} at 10 an hour: {-math.log(x) * 6:.1f} min")
    for q in (.5, 2, 8):
        say(f"B dilution {q} m3/h: {sf.dilution_flow(q, .01):.0f} m3/h, {sf.dilution_flow(q, .01) / 60:.1f} an hour")
    hot = t >= 35
    say(f"B heat: {t.max():.1f} C; {hot.sum()} h >= 35; 05-11 h {(hot & (h >= 5) & (h < 11)).sum()}, 11-18 h "
        f"{(hot & (h >= 11) & (h < 18)).sum()}")
    a, b = (int((hot & (h >= k) & (h < k + 8)).sum()) for k in (5, 11))
    say(f"B heat, a shift of 8 h: 05-13 {a} h, 11-19 {b} h, less by {100 * (1 - a / b):.0f} %; 05-13 after 11 h "
        f"{int((hot & (h >= 11) & (h < 13)).sum())}")
    csv("ch32-r-heat.csv", "h,n", [(k, int((hot & (h == k)).sum())) for k in range(24)])
    say(f"B cold: 0 C and 36 km/h (10 m/s) feels {wind_chill(0, 36):.1f}; -8.6 C and 36 km/h {wind_chill(-8.6, 36):.1f}")
    say(f"B cold on the nacelle: -8.6 C at the ground, 0.65 C lower at 100 m, 36 km/h: "
        f"{wind_chill(-8.6 - .65, 36):.1f}")
    say(f"B spanner 0.5 kg from 100 m without air drag: {math.sqrt(2 * 9.81 * 100):.0f} m/s, {.5 * 9.81 * 100:.0f} J")
    work = (h >= 6) & (h < 18)
    for lim in (12, 15):
        n = (work & (v > lim)).sum()
        say(f"B wind > {lim}: {n} of {work.sum():,} day hours = {100 * n / work.sum():.1f} %; day and night "
            f"{(v > lim).sum()} h")
    say(f"B hot day hours {(work & hot).sum()} = {100 * (work & hot).sum() / work.sum():.1f} %; both "
        f"{(work & hot & (v > 12)).sum()}")
    say(f"B thunder: 20 s = {.343 * 20:.1f} km, 30 s = {.343 * 30:.1f} km")
    for k in (20, 30, 40, 50, 60):
        a, b = stopping(k)
        say(f"B stop {k} km/h: {a:.1f} + {b:.1f} = {a + b:.1f} m; pedestrian {100 / (1 + math.exp(-(k - 50) / 7)):.0f} %")
    csv("ch32-r-stop.csv", "v,r,b", [(k, f"{stopping(k)[0]:.2f}", f"{stopping(k)[1]:.2f}") for k in (20, 30, 40, 50, 60)])
    base = [(98, 1), (90, 2), (80, 4), (65, 1)]
    say(f"B noise day {leq(base):.1f}; grinder alone {leq([(98, 1)]):.1f}; without grinder {leq(base[1:]):.1f}; "
        f"grinder 95 dB {leq([(95, 1)] + base[1:]):.1f}; grinder half an hour {leq([(98, .5)] + base[1:] + [(65, .5)]):.1f}")
    e = [10 ** (a / 10) * b for a, b in base]
    say("B noise shares " + ", ".join(f"{100 * x / sum(e):.1f}" for x in e))
    dust = [(3, 3), (1.2, 2), (.3, 2), (.05, 1)]
    say(f"B dust {sum(a * b for a, b in dust) / 8:.2f}; grading in a closed cab at 0.3 "
        f"{(.3 * 3 + 1.2 * 2 + .3 * 2 + .05) / 8:.2f} mg/m3")
    vib = [(15, 1), (5, 1.5), (8, 2)]
    say(f"B vibration {math.sqrt(sum(a * a * b for a, b in vib) / 8):.1f} m/s2; breaker alone "
        f"{math.sqrt(225 / 8):.1f}; without breaker {math.sqrt((25 * 1.5 + 64 * 2) / 8):.1f}")
    for name, w, n in (("one, low pallet", rwl(50, 40, 100, 30), 1), ("two, low pallet", rwl(50, 40, 100, 30), 2),
                       ("two, 75 cm, close", rwl(25, 75, 25, 0), 2)):
        say(f"B lift {name}: limit {w:.1f} kg, load {28 / n:.0f} kg, index {28 / n / w:.2f}")
    say(f"B climb: {90 * 9.81 * 100 / 1000:.0f} kJ, metabolic {90 * 9.81 * .5:.0f} kJ, 15 min "
        f"{90 * 9.81 * 100 / .2 / 900:.0f} W, 25 min {90 * 9.81 * 100 / .2 / 1500:.0f} W")


# ------------------------------------------------------------- C: fire
def oil_fire(area: float) -> dict:
    q = .039 * 46_000 * area                         # kW
    return dict(mw=q / 1000, dia=math.sqrt(4 * area / math.pi), r12=sf.distance_for_flux(q, .3, 12.5),
                r5=sf.distance_for_flux(q, .3, 5.0), burn_h=22 * 870 / (.039 * area) / 3600)


def smoke_time(q_kw: float, area: float = 150, height: float = 4, to: float = 2, dt: float = .1) -> float:
    """Seconds until the layer falls to `to` m (constant fire, one door for make-up air)."""
    z, t = height, 0.0
    while z > to:
        z -= .071 * (.7 * q_kw) ** (1 / 3) * z ** (5 / 3) / (1.1 * area) * dt
        t += dt
    return t


def smoke_time_growing(alpha: float = .0469, cap: float = 300, dt: float = .1) -> float:
    """The same room with a fire that grows as alpha t^2 up to `cap` kW."""
    z, t = 4.0, 0.0
    while z > 2:
        q = min(alpha * t * t, cap)
        z -= .071 * (.7 * q) ** (1 / 3) * z ** (5 / 3) / 165 * dt
        t += dt
    return t


def smoke_break_even() -> float:
    """Heat rate (kW) at which the smoke reaches 2 m exactly when the last of 30 people is out."""
    lo, hi = 20.0, 300.0
    while hi - lo > .1:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if smoke_closed(mid) > rset() else (lo, mid)
    return lo


def smoke_closed(q_kw: float, area: float = 150, height: float = 4, to: float = 2) -> float:
    k = .071 * (.7 * q_kw) ** (1 / 3) / (1.1 * area)
    return 1.5 / k * (to ** (-2 / 3) - height ** (-2 / 3))


RSET = dict(detect=30, alarm=30, pre=60, walk=25 / 1.2, queue=30 / 1.3)


def rset(**new) -> float:
    return sum({**RSET, **new}.values())


def fire() -> None:
    for a in (60, 90, 140):
        o = oil_fire(a)
        say(f"C pool {a} m2: {o['mw']:.0f} MW, diameter {o['dia']:.1f} m, 12.5 kW/m2 at {o['r12']:.1f} m, 5 at "
            f"{o['r5']:.1f} m, burns {o['burn_h']:.2f} h")
    q = 1794 * 60
    for r in (10, 15, 20, 30, 40):
        say(f"C flux of 60 m2 at {r} m: {sf.heat_flux_point(q, .3, r):.1f} kW/m2")
    csv("ch32-r-flux.csv", "r,a,b", [(r, f"{sf.heat_flux_point(1794 * 60, .3, r):.2f}",
                                      f"{sf.heat_flux_point(1794 * 140, .3, r):.2f}") for r in range(10, 61)])
    for gap in (1.5, 3, 6):                          # measured from a flame 1.5 m inside the wall
        say(f"C container 4 MW, 0.35, gap {gap} m: {sf.heat_flux_point(4000, .35, gap + 1.5):.1f} kW/m2")
    for nm, al in (("slow", .0029), ("medium", .0117), ("fast", .0469)):
        say(f"C growth {nm}: 100 kW {math.sqrt(100 / al):.0f} s, 1 MW {math.sqrt(1000 / al):.0f} s")
    csv("ch32-r-growth.csv", "t,m,f", [(s, f"{.0117 * s * s:.0f}", f"{.0469 * s * s:.0f}") for s in range(0, 301, 5)])
    for q in (100, 300, 1000):
        say(f"C smoke {q} kW: {smoke_time(q):.0f} s ({smoke_time(q) / 60:.1f} min), closed form {smoke_closed(q):.0f} s")
    rows, z, t = [], 4.0, 0.0
    while t <= 200:
        if abs(t / 5 - round(t / 5)) < 1e-6:
            rows.append((f"{t:.0f}", f"{z:.2f}"))
        z = max(z - .071 * 210 ** (1 / 3) * z ** (5 / 3) / 165 * .1, 0)
        t = round(t + .1, 1)
    csv("ch32-r-smoke.csv", "t,z", rows)
    aset = smoke_time(300)
    say(f"E ASET {aset:.0f} s; RSET as drawn {rset():.0f} s, margin {aset - rset():.0f} s; parts "
        + ", ".join(f"{k} {v:.0f}" for k, v in RSET.items()))
    q = smoke_closed(100)
    say(f"E smoke of 100 kW: {q:.0f} s, margin {q - rset():.0f} s; break-even fire {smoke_break_even():.0f} kW")
    for k in (30, 20, 8, 1):
        say(f"E people {k}: RSET {rset(queue=k / 1.3):.0f} s, margin {round(aset) - round(rset(queue=k / 1.3))} s")
    for name, r in (("second exit", rset(queue=15 / 1.3)), ("drill", rset(pre=30)),
                    ("both", rset(pre=30, queue=15 / 1.3)),
                    ("both, heat detector", rset(pre=30, queue=15 / 1.3, detect=120)),
                    ("30 people replaced by 8", rset(queue=8 / 1.3))):
        say(f"E RSET {name}: {r:.0f} s, margin {aset - r:.0f} s")
    g = smoke_time_growing()
    say(f"E ASET if the fire first grows (fast class, cap 300 kW): {g:.0f} s; RSET as drawn with detection 46 s "
        f"{rset(detect=46):.0f}, margin {g - rset(detect=46):.0f}; medium class {smoke_time_growing(.0117):.0f} s")
    for w, r in ((.2, .05), (.3, .1), (.5, .3)):
        i = 18_000 * w * r
        say(f"C grass {w} kg/m2, {r} m/s: {i:.0f} kW/m, flame {.0775 * i ** .46:.1f} m, three times "
            f"{3 * .0775 * i ** .46:.1f} m")
    for w in (30, 60, 120, 240):
        say(f"C watch {w} min: {100 * stats.norm.cdf(math.log(w / 25) / .9):.0f} %")
    say(f"C voting: one of 40 gives {40 * .05:.1f} false a year; missed one {.02 * .5 / 2:.4f}, two must agree "
        f"{1 - (1 - .005) ** 2:.4f}")


# ------------------------------------------------------------- D: water
def water() -> None:
    t = examples_d.arrival()
    q = np.percentile(t, [10, 50, 90, 99])
    say("D arrival P10, P50, P90, P99: " + ", ".join(f"{x:.0f}" for x in q))
    for m in (45, 60, 75, 120):
        say(f"D arrival later than {m} min: {100 * (t > m).mean():.1f} %")
    csv("ch32-r-arrival.csv", "t,p", [(m, f"{100 * (t > m).mean():.1f}") for m in range(30, 121, 2)])
    for vol, rate in ((180, 3000), (180, 1500), (900, 3000), (900, 1500)):
        say(f"D {vol} m3 at {rate} L/min: {sf.autonomy_minutes(vol, rate):.0f} min")
    say(f"D water for the whole burn of 22 m3 oil in 60 m2 at 3,000 L/min: "
        f"{oil_fire(60)['burn_h'] * 180:.0f} m3")
    refill = .65 * 60
    say(f"D wells {refill:.0f} L/min; refill of 180 m3 {180_000 / refill / 60:.0f} h")
    for km in (2, 10, 35):
        trip = 2 * km / 40 * 60 + 18
        say(f"D tanker {km} km: {trip:.0f} min, {10_000 / trip:.0f} L/min, for 1,500 L/min "
            f"{math.ceil(1500 * trip / 10_000)} tankers")
    rain = .0217
    say(f"D runoff transformer, no battery: oil 22 + rain {60 * rain:.1f} + quarter of 180 = 45 -> "
        f"{22 + 60 * rain + 45:.0f} m3")
    say(f"D runoff transformer with 900 m3: 22 + {60 * rain:.1f} + quarter of 900 = 225 -> {22 + 60 * rain + 225:.0f} m3")
    say(f"D runoff battery yard: 0.6 x 180 = 108 + 2400 x {rain * 1000:.0f} mm = {2400 * rain:.0f} -> {108 + 2400 * rain:.0f} m3")
    say(f"D impaired hours {36 + 72 + 120 + 20}, share of the year {100 * 248 / 8760:.1f} %")
    say(f"D oil on site: base 2 x 22 + 10 x 2.6 = {44 + 26} m3; with battery + 4 x 2.6 = {70 + 10.4:.0f} m3; "
        f"first draft 122")
    say(f"E detector, tested every 6 months: {.02 * .5 / 2:.4f}; every 12 months {.02 / 2:.4f}")


# ------------------------------------------------------------- G: people
def noise(lw: float, r: float) -> float:
    """Half sphere and 2 dB/km, the book's cautious screening value."""
    return lw - 20 * math.log10(r) - 8 - 2 * r / 1000


HOUSES = {"house C": (6800., 1500.), "house A": (5600., 2200.), "camp": (3200., 5200.), "house D": (2600., 750.)}


def pv_distance(p) -> float:
    dx = max(6900 - p[0], 0, p[0] - 8300)
    dy = max(2300 - p[1], 0, p[1] - 3150)
    return math.hypot(dx, dy)


def toward(p, src_xy=(7600., 2725.), half: float = 45.) -> tuple[int, int]:
    """Working hours with the wind blowing from the PV block to a place, and those above 8 m/s."""
    d = year()
    b = math.degrees(math.atan2(p[0] - src_xy[0], p[1] - src_xy[1])) % 360     # bearing to the house
    frm = (b + 180) % 360
    wd = d["wd_100m_deg"].to_numpy()
    h = d.index.hour.to_numpy()
    hit = (np.abs((wd - frm + 180) % 360 - 180) <= half) & (h >= 6) & (h < 18)
    return int(hit.sum()), int((hit & (d["ws_100m_ms"].to_numpy() > 8)).sum())


def people() -> None:
    out = 450 * .6
    say(f"G camp: {out:.0f} people, {out * .07 * 1.8:.1f} m3 on the worst day, {100 * out * .07 * 1.8 / 56.16:.0f} % of the wells; "
        f"mean workforce {4534 / 18:.0f}, outside {4534 / 18 * .6:.0f}, {4534 / 18 * .6 * .07:.1f} m3 a mean day")
    bus, car = 4 * 70 * 26 * 18, 4534 / 18 * .6 / 1.5 * 70 * 26 * 18
    say(f"G travel: bus {bus:,.0f} km, cars {car:,.0f} km, crashes {bus * .5e-6:.2f} and {car * .5e-6:.2f}; ratio {car / bus:.0f}")
    say(f"G shade {450 * .6 * .25:.0f} people, {450 * .6 * .25 * 1.5:.0f} m2; first aid {450 / 25:.0f}; water "
        f"{450 * .005:.2f} and {450 * .008:.2f} m3")
    for v, p in ((10, 20), (40, 60)):
        say(f"G gate {v} x {p}: {v * p * 20 / 3600:.2f} an hour")
    vill = s14.village()
    say(f"G distances from the PV block: house C {pv_distance(HOUSES['house C']):.0f}, house A "
        f"{pv_distance(HOUSES['house A']):.0f}, village {min(pv_distance(p) for p in vill):.0f} m")
    for nm, r in (("house C", pv_distance(HOUSES["house C"])), ("house A", pv_distance(HOUSES["house A"])),
                  ("village", min(pv_distance(p) for p in vill)), ("old 1.2 km", 1200)):
        say(f"G piling 115 dB at {nm} ({r:.0f} m): {noise(115, r):.1f} dB(A)")
    xy = l14.lay()["W2b"]
    near = min(math.dist(HOUSES["camp"], p) for p in xy)
    say(f"G night pour 100 dB at the camp ({near:.0f} m): {noise(100, near):.1f} dB(A)")
    vc = (7600., 6250.)
    for nm, p in (("village", vc), ("house C", HOUSES["house C"]), ("house A", HOUSES["house A"])):
        a, b = toward(p)
        say(f"G dust toward {nm}: {a} of 4,380 h, above 8 m/s {b}")
    say(f"G substation to house A {math.dist(s14.SITE_SUB, HOUSES['house A']):.0f} m, nearest village house "
        f"{min(math.dist(s14.SITE_SUB, p) for p in vill):.0f} m; track junction to entrance "
        f"{7600 - s14.SITE_ENTRANCE[0]:.0f} m")


# ------------------------------------------------------------- H: rescue
MEDICAL = (6500., 2900.)      # assumed place: beside the access road, 0.6 km south of the substation
# access road round the west edge of farm 2, first turbine road round farm 1 (both farms: ch 14, TENURE)
ACCESS = [s14.SITE_ENTRANCE, (6390., 990.), (6390., 2010.), MEDICAL, s14.SITE_SUB]
FIRST_ROAD = [s14.SITE_ENTRANCE, (4890., 1690.), (4800., 2700.)]


def length(pts) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) / 1000       # km


@lru_cache(maxsize=1)
def to_entrance() -> float:
    """Medical point to the site entrance by the access road, km."""
    return length(ACCESS[:4])


@lru_cache(maxsize=1)
def turbine_roads() -> dict[str, float]:
    """Medical point to every turbine: access road, entrance, then the road tree of ch 14."""
    xy = np.vstack([np.array(s14.SITE_ENTRANCE), l14.lay()["W2b"]])
    edges, _ = st.minimum_spanning_tree(xy)
    near: dict[int, list] = {k: [] for k in range(len(xy))}
    for i, j, *_ in edges:
        i, j = int(i), int(j)
        d = length(FIRST_ROAD) if 0 in (i, j) else math.dist(xy[i], xy[j]) / 1000
        near[i].append((j, d))
        near[j].append((i, d))
    dist, todo = {0: to_entrance()}, [0]
    while todo:
        i = todo.pop()
        for j, d in near[i]:
            if j not in dist:
                dist[j] = dist[i] + d
                todo.append(j)
    return {f"T{k:02d}": dist[k] for k in range(1, len(xy))}


@lru_cache(maxsize=1)
def towers() -> list[tuple[float, float]]:
    rows = (ROOT / "diagrams" / "data" / "ch29-towers.csv").read_text().split()[1:]
    return [(1000 * float(a), 1000 * float(b)) for a, b in (q.split(",") for q in rows)]


def tower_by_line(n: int) -> float:
    """Along the line, if a track beside it can be driven."""
    return length([MEDICAL, s14.SITE_SUB] + towers()[:n])


def tower_by_road(n: int) -> float:
    """Out of the gate, along the public road, then straight north to the tower."""
    x, y = towers()[n - 1]
    return to_entrance() + (abs(x - s14.SITE_ENTRANCE[0]) + y - 600) / 1000


def reach() -> dict[str, float]:
    t = turbine_roads()
    pv = (abs(8300 - MEDICAL[0]) + abs(2300 - MEDICAL[1])) / 1000
    return {"substation": length([MEDICAL, s14.SITE_SUB]), "far corner of the PV block": pv,
            "T07": t["T07"], "T02": t["T02"], "T01": t["T01"], "T12": t["T12"],
            "tower 18 along the line": tower_by_line(18), "tower 18 by the public road": tower_by_road(18)}


def drive(km: float, kmh: float = 25., mob: float = 6.) -> float:
    return mob + 60 * km / kmh


HOME_TEAM = 10 + 35 + 10      # called from home at night: get ready, drive, reach the pad


def rescue(arrive: float) -> float:
    return 2 + 1 + arrive + 12 + 15 + 10


def plume(x: float, q: float = 50., u: float = 4., h: float = 20.) -> float:
    sy = .08 * x * (1 + .0001 * x) ** -.5
    sz = .06 * x * (1 + .0015 * x) ** -.5
    return q / (math.pi * u * sy * sz) * math.exp(-h * h / (2 * sz * sz)) * 1000


def emergency() -> None:
    say(f"H roads: medical point to the entrance {to_entrance():.2f} km; all turbines "
        + ", ".join(f"{k} {v:.2f}" for k, v in turbine_roads().items()))
    for nm, km in reach().items():
        say(f"H reach {nm}: {km:.2f} km, {drive(km):.1f} min at 25 km/h")
    say(f"H reach within 30 min: {(30 - 6) * 25 / 60:.1f} km; tower 18 by the public road needs "
        f"{tower_by_road(18) / .4:.1f} km/h; last tower by the road {tower_by_road(28):.1f} km, "
        f"{drive(tower_by_road(28)):.0f} min; line {tower_by_line(28):.1f} km, {drive(tower_by_line(28)):.0f} min")
    for nm in ("T07", "T02", "T01", "T12"):
        say(f"H rescue by day from {nm}: {rescue(drive(turbine_roads()[nm])):.1f} min; medical team at the tower "
            f"{3 + drive(turbine_roads()[nm]):.0f}")
    say(f"H rescue at night, team at home {HOME_TEAM} min: {rescue(HOME_TEAM)} min; team at the pad (2 min) {rescue(2)}")
    say(f"H rescue, two trained people in the nacelle: {2 + 1 + 15 + 10} min; ambulance {10 + 35 + 10} min")
    say(f"H T12 at 40 km/h: {drive(turbine_roads()['T12'], 40):.0f} min, down {rescue(drive(turbine_roads()['T12'], 40)):.0f}")
    for n in (1, 2, 3):
        say(f"H descent of {n}: {3 + n * (100 / .9 / 60 + 1):.1f} min")
    for h1, h2 in ((1.5, 1.5), (1.5, 30), (1.5, 100)):
        say(f"H radio {h1}, {h2}: {3.57 * (math.sqrt(h1) + math.sqrt(h2)):.1f} km")
    for c in (30, 60, 120):
        say(f"H lone, check every {c}: mean {c / 2 + 35:.0f}, worst {c + 35:.0f} min")
    for d in (50, 150, 300):
        say(f"H AED {d} m: {2 + 2 * d / 80:.1f} min, loss {10 * (1 + 2 * d / 80):.0f} points")
    v = 4000 / 60
    for nm, x in (("one point in the middle", 700 + 425), ("one in each part", 350 + 425), ("four", 350 + 212.5)):
        say(f"H muster {nm}: {x:.0f} m along the rows, {x / v:.0f} min")
    for x in (300, 600, 1581, 2570, 3000):
        say(f"H plume {x} m: {plume(x):.2f} mg/m3")
    xs = np.arange(100, 5001, 10)
    c = [plume(x) for x in xs]
    say(f"H plume peak {max(c):.2f} at {xs[int(np.argmax(c))]} m")
    csv("ch32-r-plume.csv", "x,c", [(x / 1000, f"{plume(x):.3f}") for x in range(100, 4001, 50)])
    say(f"H cost {3 * 25 * 5 + 8 * 3 * 5 + 6 * 40 * 2.5 + 30 * .5 * 2:,.0f}: people {3 * 25 * 5 + 8 * 3 * 5:.0f}, damage 600, near misses 30")
    for n in (5, 10, 20, 40):
        say(f"H inspections {n}: {40 * (1 - math.exp(-.08 * n)):.1f} found")


# ------------------------------------------------------------- I, J
def security() -> None:
    say(f"I loss {lab_i.eal():.2f}")
    for names in (["stores control"], ["marking and records"], ["community links"], ["longer fence at PV stations"],
                  ["marking and records", "community links"], ["marking and records", "stores control"],
                  ["marking and records", "stores control", "community links"]):
        f = lab_i.factors_of(names)["earth conductor at a PV station"]
        say(f"I {' + '.join(names)}: net {lab_i.saving(names):+.2f}, earth thefts {f:.2f}, days without earth "
            f"{15 * f:.1f} monthly, {3.5 * f:.1f} weekly")
    r = lab_i.reconcile(lab_i.gate_records())
    say(f"I gate {r['n']} entries: " + ", ".join(f"{k} {len(v)}" for k, v in r.items() if k != "n"))


def main() -> None:
    LOG.clear()
    LOG.append("numbers of the lessons of chapter 32 (teaching inputs)")
    for f in (system, hazards, fire, water, people, emergency, security):
        f()
    emit("lessons", LOG)


if __name__ == "__main__":
    main()
