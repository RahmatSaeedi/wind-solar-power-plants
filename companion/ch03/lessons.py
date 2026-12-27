"""Chapter 3 (rewrite 2026-12): numbers printed in the lessons.

Run from the project root:   python -m companion.ch03.lessons
Writes companion/ch03/expected/lessons.txt and diagrams/data/ch03-r-*.csv.
Data: Plant P Reference Data Pack 1.0.0 (synthetic year), scenario S0.
Cable, soil, price and cost values are teaching values (A-032, A-033, A-321, A-322).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.special import exp1

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plantp import datapack, numerics as nm, screening as sc, stats as st  # noqa: E402
from plantp import money, solar  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "diagrams" / "data"
FEEDERS, V_LL, PF = 3, 33e3, 0.95
LENGTH = 5.0                                    # km
CABLES = {240: (0.125, 95.0, 410.0), 400: (0.0778, 125.0, 520.0),
          630: (0.0469, 165.0, 660.0)}          # ohm/km, k units/km, A (chapter 24)
IN_PLACE = 0.90                                 # one circuit in this trench
HOT = 1 + 0.00403 * 30                          # resistance at 50 C against 20 C, for the money
SOIL_A, DEPTH, RADIUS = 0.5e-6, 0.8, 0.04       # m2/s, m, m: buried cable for the check
RISE = 40.0                                     # K at the rated current, and the limit
TAU = 3 * 3600.0                                # s, buried cable
PRICE = 70.0                                    # units/MWh, chapter 21
OMEGA_RPM, F_TOWER, ZETA = 11.5, 0.22, 0.01


def plant_power(frame):
    curve = datapack.load_power_curve()
    pv = np.asarray(sc.pv_ac_power_mw(frame["ghi_wm2"], 60, 50))
    wind = np.asarray(sc.wind_power_mw(frame["ws_100m_ms"], curve["wind_speed_ms"].to_numpy(),
                                       curve["power_kw"].to_numpy(), 12))
    return pv, wind, np.minimum(pv + wind, 100.0)


def feeder_current(p_plant, feeders=FEEDERS):
    """Phase current of one feeder in A when the plant exports p_plant (MW)."""
    return np.asarray(p_plant) / feeders * 1e6 / (math.sqrt(3) * V_LL * PF)


def rating(section):
    return round(CABLES[section][2] * IN_PLACE)


I_RATED = 369.0


def steady_rise(i, rated=I_RATED):
    return RISE * (np.asarray(i) / rated) ** 2


def warm_up(current, tau=TAU, rated=I_RATED, y0=0.0):
    """Rise at the end of each hour; the current is constant inside it."""
    out, y, keep = [], y0, math.exp(-3600.0 / tau)
    for target in steady_rise(current, rated):
        y = target + (y - target) * keep
        out.append(y)
    return np.array(out)


def soil_rise(current, rated, a=SOIL_A):
    """Rise of the cable surface with a soil model: line source and its image, warm start.

    Scaled so that the rated current ends at 40 K, like the simple model."""
    n = len(current)
    t = np.arange(1, n + 1) * 3600.0
    share = (exp1(RADIUS ** 2 / (4 * a * t)) - exp1((2 * DEPTH) ** 2 / (4 * a * t))) \
        / (2 * math.log(2 * DEPTH / RADIUS))
    kernel = np.concatenate([np.diff(share, prepend=0.0), np.zeros(n)])
    heat = np.tile(steady_rise(current, rated), 2)
    out = np.fft.irfft(np.fft.rfft(heat, 4 * n) * np.fft.rfft(kernel, 4 * n))
    return share, out[n:2 * n]


def feeder_loss_mw(i, section=240):
    return 3 * np.asarray(i) ** 2 * CABLES[section][0] * LENGTH / 1e6


def table(path, header, rows):
    with open(DATA / path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n")
        for r in rows:
            fh.write(",".join(f"{x:.5g}" for x in r) + "\n")


def group_a(day):
    pv, wind, p = plant_power(day)
    i = feeder_current(p)
    loss = feeder_loss_mw(i)
    table("ch03-r-day.csv", "h,pv,wind,p,i,loss",
          zip(range(24), pv, wind, p, i, loss * 1000))
    d2r = math.radians
    el = 90 - 34 - 23.45
    h, ground = 4.6 * math.sin(d2r(25)), 4.6 * math.cos(d2r(25))
    shadow = h / math.tan(d2r(el))
    curve = datapack.load_power_curve()
    vs, pk = curve["wind_speed_ms"].to_numpy(), curve["power_kw"].to_numpy()
    p7, p8, p9 = np.interp([7, 8, 9], vs, pk)
    p1, p2 = np.interp([7.5, 8.5], vs, pk)
    af = money.annuity_factor(0.07, 25)
    e_n = (math.sin(d2r(283 + 180)), math.cos(d2r(283 + 180)))   # downwind (east, north)
    dx, dy = 600.0, 1100.0
    down = dx * e_n[0] + dy * e_n[1]
    cross = -dx * e_n[1] + dy * e_n[0]
    lcoe = (170.2e6 / money.annuity_factor(0.075, 25) + 4.0e6) / 295.1e3
    return [
        "A. shape and change",
        f"  rotor 150 -> 170 m: d x{170/150:.3f}, area x{(170/150)**2:.3f}, volume x{(170/150)**3:.3f}",
        "  battery string 800 V, 0.05 ohm, 1 MW: roots "
        + ", ".join(f"{(800 + s * math.sqrt(800**2 - 4 * 0.05 * 1e6)) / 0.1:.1f} A" for s in (-1, 1))
        + f"; largest power {800**2 / 0.2 / 1e6:.2f} MW",
        f"  0.995^25 = {0.995**25:.4f}, straight line {1 - 25 * 0.005:.4f}; "
        f"years to 0.90: {math.log(0.9) / math.log(0.995):.1f}",
        f"  12 sources of 105 dB: {105 + 10 * math.log10(12):.1f} dB; two equal: +{10 * math.log10(2):.2f} dB",
        f"  annuity factor 7 %, 25 a: {af:.3f}; 7 % 1 unit in year 25: {1.07**-25:.4f}",
        f"  LCOE with 170.2 M units, 4.0 M units/a, 295.1 GWh, 7.5 %, 25 a: {lcoe:.1f} units/MWh "
        f"(annuity {money.annuity_factor(0.075, 25):.3f})",
        f"  row: h {h:.3f} m, ground {ground:.3f} m, elevation {el:.2f} deg, shadow {shadow:.3f} m, "
        f"pitch {ground + shadow:.3f} m, coverage {4.6 / (ground + shadow):.3f}; at 0.40: {4.6 / 0.4:.2f} m",
        f"  power curve: P(7, 7.5, 8, 8.5, 9) = {p7:.0f}, {p1:.0f}, {p8:.0f}, {p2:.0f}, {p9:.0f} kW; "
        f"slope {p2 - p1:.0f} kW per m/s; relative {(p2 - p1) * 8 / p8:.2f}",
        f"  layout, wind from 283 deg: downwind unit ({e_n[0]:.4f}, {e_n[1]:.4f}); "
        f"600 E 1100 N -> along {down:.0f} m, across {cross:.0f} m",
        f"  day: p max {p.max():.1f} MW at hour {int(p.argmax())}, day energy {p.sum():.0f} MWh, "
        f"feeder {p.sum() / 3:.0f} MWh",
        "  feeder power (MW): " + " ".join(f"{x / 3:.1f}" for x in p),
        "  feeder current (A): " + " ".join(f"{x:.0f}" for x in i),
        f"  mean current {i.mean():.1f} A, rms {math.sqrt((i**2).mean()):.1f} A; loss of the day "
        f"{loss.sum():.2f} MWh, with the mean current {24 * float(feeder_loss_mw(i.mean())):.2f} MWh "
        f"({100 * float(24 * feeder_loss_mw(i.mean()) / loss.sum() - 1):.0f} %); largest {loss.max() * 1000:.0f} kW",
        f"  PV energy of the day {pv.sum():.0f} MWh; half sine 2 P L / pi with 50 MW, 14 h: "
        f"{2 * 50 * 14 / math.pi:.0f} MWh",
    ]


def group_b(day):
    _, _, p = plant_power(day)
    i = feeder_current(p)
    pk = p.max() / 3
    r, x = 0.125 * LENGTH, 0.116 * LENGTH
    ip = float(feeder_current(p.max()))
    phi = math.acos(PF)
    q = pk * math.tan(phi)
    vr = V_LL / math.sqrt(3)
    cur = ip * complex(math.cos(phi), -math.sin(phi))
    vsend = vr + complex(r, x) * cur
    approx = (r * pk * 1e6 + x * q * 1e6) / V_LL
    y = warm_up(i)
    air = warm_up(i, tau=1800.0)
    # fine curve for the figure
    rows, state = [], 0.0
    for hour in range(24):
        for m in range(0, 60, 10):
            rows.append((hour + m / 60, state, float(steady_rise(i[hour])), i[hour]))
            state = steady_rise(i[hour]) + (state - steady_rise(i[hour])) * math.exp(-600 / TAU)
    rows.append((24, state, float(steady_rise(i[23])), i[23]))
    table("ch03-r-warm.csv", "h,rise,steady,i", rows)
    one_p, three_p = OMEGA_RPM / 60, 3 * OMEGA_RPM / 60

    def gain(rr):
        return 1 / math.sqrt((1 - rr ** 2) ** 2 + (2 * ZETA * rr) ** 2)
    eul = {}
    for dt in (3600.0, 1800.0, 900.0):
        t, ye = nm.euler(lambda t, y: (RISE - y) / TAU, 0.0, 0.0, 3 * 3600.0, dt)
        eul[dt] = float(np.ravel(ye[-1])[0])
    exact = RISE * (1 - math.exp(-1))
    big = [0.0]
    for _ in range(6):
        big.append(big[-1] + 7 * 3600 / TAU * (RISE - big[-1]))
    return [
        "B. several unknowns, oscillation, time",
        f"  feeder at noon: P {pk:.2f} MW, Q {q:.2f} Mvar, S {pk / PF:.2f} MVA, phi {math.degrees(phi):.2f} deg, "
        f"I {ip:.1f} A",
        f"  drop: exact {(abs(vsend) - vr) * math.sqrt(3):.0f} V, RP+XQ {approx:.0f} V "
        f"(RP {r * pk * 1e6 / V_LL:.0f}, XQ {x * q * 1e6 / V_LL:.0f}), {100 * approx / V_LL:.2f} %; "
        f"loss {1000 * float(feeder_loss_mw(ip)):.0f} kW, {100 * float(feeder_loss_mw(ip)) / pk:.2f} %",
        f"  Z base 33 kV, 100 MVA: {33**2 / 100:.2f} ohm; feeder {r / 10.89:.4f} + j{x / 10.89:.4f} pu",
        f"  step to rated current: 1 h {RISE * (1 - math.exp(-1 / 3)):.1f}, 3 h {exact:.1f}, "
        f"9 h {RISE * (1 - math.exp(-3)):.1f} K; steady at 381 A {float(steady_rise(ip)):.1f} K",
        f"  Euler to 3 h: " + ", ".join(f"dt {k / 60:.0f} min {v:.2f} K" for k, v in eul.items())
        + f"; exact {exact:.2f} K; dt 7 h: " + ", ".join(f"{b:.0f}" for b in big),
        "  rise at the end of each hour (K): " + " ".join(f"{v:.1f}" for v in y),
        f"  buried: largest {y.max():.1f} K at hour {int(y.argmax()) + 1}; in air (30 min): {air.max():.1f} K; "
        f"after a warm night (start 25 K): {warm_up(i, y0=25.0).max():.1f} K",
        f"  tower {F_TOWER} Hz: 1P {one_p:.3f} Hz r {one_p / F_TOWER:.3f} gain {gain(one_p / F_TOWER):.2f}; "
        f"3P {three_p:.3f} Hz r {three_p / F_TOWER:.2f} gain {gain(three_p / F_TOWER):.2f}; peak {1 / (2 * ZETA):.0f}",
        f"  rpm where 1P = f: {F_TOWER * 60:.1f}; where 3P = f: {F_TOWER * 20:.1f}",
        f"  free sway: period {1 / F_TOWER:.2f} s; after 60 s {math.exp(-ZETA * 2 * math.pi * F_TOWER * 60):.3f} "
        f"of the start; one cycle x{math.exp(-2 * math.pi * ZETA):.3f}",
    ]


def group_b2():
    """Small systems, arrows, and what a slow sensor passes."""
    strings, i_string = (20, 20, 18), 13.107
    g12, g23, g1, g2, g3 = 100.0, 250 / 3, 50.0, 40.0, 200 / 3
    g = np.array([[g1 + g12, -g12, 0], [-g12, g12 + g23 + g2, -g23], [0, -g23, g23 + g3]])
    inj = np.array(strings) * i_string
    u = np.linalg.solve(g, inj)
    total = 100 + 80 * complex(math.cos(math.radians(60)), -math.sin(math.radians(60)))
    t = np.arange(15, 66, 10.0)
    w = np.array([568.8, 550.3, 531.5, 510.3, 493.2, 473.3])
    slope = float(((t - 40) * w).sum() / ((t - 40) ** 2).sum())
    lag = [(f, 1 / math.hypot(1, 2 * math.pi * f * 0.375)) for f in (0.05, 0.2, 1.0)]
    return [
        "B2. small systems and arrows",
        "  box currents (A): " + " ".join(f"{x:.1f}" for x in inj) + "; rises above the bus (V): "
        + " ".join(f"{x:.3f}" for x in u),
        "  currents to the bus (A): " + " ".join(f"{a * b:.1f}" for a, b in zip((g1, g2, g3), u))
        + f"; sum {g1 * u[0] + g2 * u[1] + g3 * u[2]:.1f}, injected {inj.sum():.1f}; "
        f"1->2 {g12 * (u[0] - u[1]):.1f}, 2->3 {g23 * (u[1] - u[2]):.1f}",
        f"  100 A at 0 deg + 80 A at -60 deg = {abs(total):.1f} A at "
        f"{math.degrees(math.atan2(total.imag, total.real)):.1f} deg",
        f"  module line: mean {w.mean():.2f} W at 40 C, slope {slope:.3f} W/K, at 25 C "
        f"{w.mean() - 15 * slope:.2f} W, {100 * slope / (w.mean() - 15 * slope):.2f} %/K",
        "  cup anemometer, tau 0.375 s: " + ", ".join(f"{f} Hz {a:.2f}" for f, a in lag),
    ]


def group_c(year):
    pv, wind, p = plant_power(year)
    i = feeder_current(p)
    y = warm_up(i)
    air = warm_up(i, tau=1800.0)
    order = np.sort(i)[::-1]
    table("ch03-r-duration.csv", "h,i", [(k, order[min(k, 8759)]) for k in range(0, 8761, 40)])
    best, cur = 0, 0
    for above in i > I_RATED:
        cur = cur + 1 if above else 0
        best = max(best, cur)
    top = int(y.argmax())
    v = year["ws_100m_ms"].to_numpy()
    curve = datapack.load_power_curve()
    vs, pk = curve["wind_speed_ms"].to_numpy(), curve["power_kw"].to_numpy()
    kw = np.interp(v, vs, pk)
    edges = np.arange(0, 27, 1.0)
    hrs, _ = np.histogram(v, bins=edges)
    ene = np.array([kw[(v >= a) & (v < a + 1)].sum() for a in edges[:-1]]) * 12 * 0.88 / 1e6
    table("ch03-r-bands.csv", "v,hours,gwh", zip(edges[:-1] + 0.5, hrs, ene))
    out = [
        "C. data and chance",
        f"  year: hours above 369 A {int((i > I_RATED).sum())}, largest {i.max():.0f} A "
        f"({int((i > i.max() - 1).sum())} hours at the 100 MW limit), longest run above {best} h",
        f"  rise over the year: largest {y.max():.1f} K at {year.index[top]}; hours above 40 K "
        f"{int((y > RISE).sum())}; in air {air.max():.1f} K",
        "  the hours before it (A): " + " ".join(f"{x:.0f}" for x in i[top - 11:top + 1]),
        f"  steady rise at 614 A: {float(steady_rise(i.max())):.0f} K",
        f"  days on which the rise passes 40 K: {len({str(year.index[k])[:10] for k in np.flatnonzero(y > RISE)})}",
        f"  yearly loss of one feeder {feeder_loss_mw(i).sum():.0f} MWh of {p.sum() / 3:.0f}",
        f"  wind: below 4 m/s {int(hrs[:4].sum())} h, {ene[:4].sum():.1f} GWh; 4-8: {int(hrs[4:8].sum())} h, "
        f"{ene[4:8].sum():.1f}; 8-13: {int(hrs[8:13].sum())} h, {ene[8:13].sum():.1f}; 13 up: "
        f"{int(hrs[13:].sum())} h, {ene[13:].sum():.1f}; sum {ene.sum():.1f} GWh",
    ]
    for name, col in (("summer day", "day_summer"),):
        out.append(f"  {name}: {datapack.load_hourly(col).index[0]}")
    return out


def group_d(year):
    _, _, p = plant_power(year)
    out = ["D. computing and deciding"]
    af = money.annuity_factor(0.07, 25)
    rows = []
    for n in (3, 6):
        i = feeder_current(p, n)
        for s, (r, cost, ref) in CABLES.items():
            loss = float(feeder_loss_mw(i, s).sum())
            y = warm_up(i, rated=ref * IN_PLACE)
            cap, lossv = LENGTH * cost, HOT * loss * PRICE * af / 1000
            rows.append((n, s, cap, lossv, cap + lossv))
            out.append(f"  {n} feeders, {s} mm2: rated {ref * IN_PLACE:.0f} A, peak {i.max():.0f} A, largest rise "
                       f"{y.max():.1f} K; each: cable {cap:.0f}, loss {loss:.0f} MWh/a = {lossv:.0f}, sum "
                       f"{cap + lossv:.0f}; all: {n * (cap + lossv):.0f} k units")
    i = feeder_current(p)
    k = HOT * float(feeder_loss_mw(i).sum()) * PRICE * af / 1000 * 240
    c1 = (165 - 95) / (630 - 240)
    a_opt = math.sqrt(k / (LENGTH * c1))
    c0 = 95 - 240 * c1
    out.append(f"  Kelvin, 3 feeders: k {k:.0f} k units mm2, c1 {c1:.4f} k units/(km mm2), c0 {c0:.1f}, "
               f"A* {a_opt:.0f} mm2; six feeders A* {a_opt / 2:.0f} mm2")
    out.append(f"  mean of I^2 over the year {float((i ** 2).mean()):.0f} A2, rms {math.sqrt((i ** 2).mean()):.0f} A")
    capped = feeder_current(np.minimum(p, 80))
    for n, s in ((3, 240), (3, 400), (3, 630), (6, 240)):
        c = capped * 3 / n
        loss = HOT * float(feeder_loss_mw(c, s).sum()) * PRICE * af / 1000
        out.append(f"  80 MW, {n} x {s}: largest rise {warm_up(c, rated=CABLES[s][2] * IN_PLACE).max():.1f} K, "
                   f"all {n * (LENGTH * CABLES[s][1] + loss):.0f} k units")
    share, _ = soil_rise(i, I_RATED)
    out.append("  soil model, share of the final rise after 3 h, 1 d, 7 d, 30 d: "
               + ", ".join(f"{share[h - 1]:.2f}" for h in (3, 24, 168, 720)))
    for factor in (0.90, 0.675):
        out.append(f"  largest rise with factor {factor} (simple / soil model): " + "; ".join(
            f"{n} x {s}: {warm_up(feeder_current(p, n), rated=CABLES[s][2] * factor).max():.1f} / "
            f"{soil_rise(feeder_current(p, n), CABLES[s][2] * factor)[1].max():.1f} K"
            for n, s in ((3, 240), (3, 400), (3, 630), (6, 240))))
    both = warm_up(i, tau=3600.0, rated=660 * 0.80).max()
    out.append(f"  630 with factor 0.80 and 1 h together: {both:.1f} K")
    grid = range(150, 901, 10)
    table("ch03-r-kelvin.csv", "a,cable,loss,sum",
          [(a, LENGTH * (c0 + c1 * a), k / a, LENGTH * (c0 + c1 * a) + k / a) for a in grid])
    table("ch03-r-kelvin-std.csv", "a,sum", [(s, t) for n, s, _, _, t in rows if n == 3])
    return out


def figure_data(year):
    """A week with a zero, a spike and a stuck sensor; the sum of 1, 2 and 10 dice."""
    v = year["ws_100m_ms"].to_numpy()
    week = v[5534:5534 + 169].copy()
    week[24], week[84], week[126:138] = 0.0, 44.0, week[126]
    table("ch03-r-outlier.csv", "h,v", enumerate(week))
    for n in (1, 2, 10):
        p = np.ones(1)
        for _ in range(n):
            p = np.convolve(p, np.ones(6) / 6)
        table(f"ch03-r-dice-{n}.csv", "s,p", [(k + n, x) for k, x in enumerate(p)])


def main() -> None:
    day, year = datapack.load_hourly("day_summer"), datapack.load_hourly()
    lines = group_a(day) + group_b(day) + group_b2() + group_c(year) + group_d(year)
    figure_data(year)
    text = "\n".join(lines) + "\n"
    (HERE / "expected" / "lessons.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
