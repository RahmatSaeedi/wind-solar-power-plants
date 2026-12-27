"""Part II design studio: a larger rotor or more modules behind the same 100 MW?

Run from the project root:   python -m companion.ch11.studio
Writes companion/ch11/expected/studio.txt and diagrams/data/ch11-r-studio*.csv.
Data: Plant P Reference Data Pack 1.1.0 (synthetic), wind model of chapter 11,
array of chapter 10, inverter of chapter 9. All prices are teaching values.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from companion.ch09 import lessons as ch9
from companion.ch10 import pvyear10
from companion.ch11 import lab_d, rotor
from companion.ch11.common import EXPECTED, csv
from plantp import datapack, pe, wind as w

BUDGET = 5000.0                       # k u, extra money of the client
OFFER, GEARBOX, TOWER = 380.0, 70.0, 100.0      # k u a turbine
BOX = 125.0                           # k u a combiner box with 20 strings
CAP, LOSS, SOIL = 100.0, 0.02, 0.0143           # MW, unit to POC, chapter 10
ALPHA = 0.20                          # wind shear exponent of chapter 11
PRICE, RATE, YEARS = 70.0, 0.07, 25   # as in the Part I studio
TIP = 90.3                            # m/s


# ------------------------------------------------------------- hand formulas
def generator(ratio: float, radius: float = 81.0) -> dict:
    """Generator side at 5.32 MW rotor power and the largest rotor speed."""
    om = TIP / radius
    slow = 5e6 / 0.94 / om
    fast = slow * 0.98 / ratio
    return {"rpm": om * 30 / np.pi * ratio, "slow": slow / 1e6, "torque": fast / 1e3,
            "amp": 4518 * fast / 43.1e3}


def block(boxes: int) -> dict:
    """One solar block with this many combiner boxes."""
    mw = boxes * 20 * 26 * 550e-6
    fault = (boxes - 1) * 279.6
    return {"mwp": mw, "ratio": mw / 5, "fault": fault, "hold": 16.3 * (5592 / fault) ** 2}


def annuity() -> float:
    return (1 - (1 + RATE) ** -YEARS) / RATE


def turning_price(gain_modules: float, gain_per_rotor: float) -> float:
    """Price of one rotor package at which the budget buys equal energy."""
    return BUDGET * gain_per_rotor / gain_modules


# ------------------------------------------------------------- wind
@lru_cache(maxsize=1)
def wind_year():
    v, wd, rho = lab_d.hourly()
    xy = lab_d.rotate(lab_d.layouts()["A: 2 rows of 6, 4D x 8D"], lab_d.prevailing(wd))
    return w.density_equivalent_speed(v, rho), wd, xy


def waked(xy, v, wd, ct, d, k=0.05):
    """plantp.wind.farm_speeds for all hours at once: (hours, turbines)."""
    th = np.radians(wd)
    u = np.stack([-np.sin(th), -np.cos(th)])
    lost = np.zeros((len(v), len(xy)))
    for i in range(len(xy)):
        for j in range(len(xy)):
            dx, dy = xy[j] - xy[i]
            x = dx * u[0] + dy * u[1]
            y = np.abs(dx * u[1] - dy * u[0])
            hit = (x > 0) & (y < d / 2 + k * x)
            one = 1 - np.sqrt(np.maximum(1 - ct[hit], 0))      # Jensen, as in plantp.wind
            lost[hit, j] += (one * (d / (d + 2 * k * x[hit])) ** 2) ** 2
    return v[:, None] * (1 - np.sqrt(lost))


def farm_pack(d: float = 150.0, hub: float = 100.0, alpha: float = ALPHA, faster=1.0):
    """MW every hour: pack curve; a larger rotor reaches the same power in
    less wind (power ~ area x v^3 up to 5 MW)."""
    ve, wd, xy = wind_year()
    q = ve * faster * (hub / 100) ** alpha
    s = (d / 150) ** (2 / 3)
    vg, _, _, ctg = rotor.curve_arrays()
    vs = waked(xy, q, wd, np.interp(q * s, vg, ctg), d)
    return lab_d.pack_power(vs * s).sum(axis=1) / 1e3


@lru_cache(maxsize=4)
def blade_curve(radius: float):
    """Power (kW) and thrust coefficient of a rotor with its own blade."""
    t = w.Turbine(w.design_blade(radius=radius), tsr_opt=rotor.tsr_opt(),
                  omega_max=TIP / radius)
    vg = np.arange(0.0, 30.01, 0.5)
    p, ct = np.zeros_like(vg), np.zeros_like(vg)
    for x in np.arange(3.0, 25.01, 0.5):
        o, k = w.operate(t, float(x), rotor.RHO0), int(round(x / 0.5))
        p[k], ct[k] = o.power_w / 1e3, o.ct
    p = w.smooth_power_curve(vg, p)
    p[(vg > 25.0) | (vg < 2.5)] = 0.0
    return vg, p, ct


def farm_blade(radius: float = 75.0, hub: float = 100.0, alpha: float = ALPHA):
    """The second route: no scaling of a curve, each blade calculated."""
    ve, wd, xy = wind_year()
    q = ve * (hub / 100) ** alpha
    vg, p, ct = blade_curve(radius)
    vs = waked(xy, q, wd, np.interp(q, vg, ct), 2 * radius)
    return np.interp(vs, vg, p, right=0.0).sum(axis=1) / 1e3


# ------------------------------------------------------------- sun
@lru_cache(maxsize=8)
def solar(extra_boxes: int = 0):
    """MW every hour after ten inverters, energy cut by them (MWh), hours."""
    t = datapack.load_hourly()["t_air_c"].to_numpy(float)
    c0, c1, c2 = ch9.COEF
    x = pvyear10.dc_power(n_strings=4200 + 200 * extra_boxes) * (1 - SOIL) / 50e6
    y = np.where(x > c0, (-(1 + c1) + np.sqrt((1 + c1) ** 2 - 4 * c2 * (c0 - x))) / (2 * c2), 0)
    lim = np.minimum(1.0, pe.derating(t, 1200.0))
    out = np.minimum(y, lim)
    return 50 * out, 50 * float((y - out).sum()), int((y > lim).sum())


# ------------------------------------------------------------- plant
def delivered(gen, cap: float = CAP):
    """(GWh at the POC, MWh above the limit, hours above it)."""
    p = (1 - LOSS) * gen
    over = np.maximum(p - cap, 0)
    return (p.sum() - over.sum()) / 1e3, float(over.sum()), int((over > 0).sum())


def gains(w0, w1, cap: float = CAP, rotors: int = 9, boxes: int = 4):
    p0 = solar(0)[0]
    base = delivered(w0 + p0, cap)[0]
    return (delivered(w0 + rotors / 12 * (w1 - w0) + p0, cap)[0] - base,
            delivered(w0 + solar(boxes)[0], cap)[0] - base)


def mixed(w0, w1, rotors: int, boxes: int) -> float:
    """Extra GWh at the POC when the money is divided between both."""
    return (delivered(w0 + rotors / 12 * (w1 - w0) + solar(boxes)[0])[0]
            - delivered(w0 + solar(0)[0])[0])


def nine_blocks(w0, w1, rotors: int = 7, blocks: int = 9) -> float:
    """Extra GWh with one box on some of the ten blocks and new rotors."""
    sun = solar(0)[0] + blocks / 10 * (solar(1)[0] - solar(0)[0])
    return delivered(w0 + rotors / 12 * (w1 - w0) + sun)[0] - delivered(w0 + solar(0)[0])[0]


def best_buy(w0, w1) -> list[tuple[float, int, int, float]]:
    """All whole purchases inside the budget: (GWh, rotors, boxes, k u)."""
    out = []
    for n in range(0, 10):
        for k in range(0, 41):
            cost = n * (OFFER + GEARBOX + TOWER) + k * BOX
            if cost > BUDGET:
                continue
            full, rest = divmod(k, 10)
            sun = solar(full)[0]
            if rest:
                sun = sun + rest / 10 * (solar(full + 1)[0] - sun)
            out.append((delivered(w0 + n / 12 * (w1 - w0) + sun)[0], n, k, cost))
    base = delivered(w0 + solar(0)[0])[0]
    return sorted(((e - base, n, k, c) for e, n, k, c in out), reverse=True)


def shear(v1: float, v2: float, z1: float, z2: float) -> float:
    return float(np.log(v2 / v1) / np.log(z2 / z1))


def turn(alphas, rotor_gain, module_gain) -> float:
    return float(np.interp(module_gain, rotor_gain, alphas))


def main() -> None:
    out: list[str] = []
    say = out.append
    for r in (100.4, 108.4):
        g = generator(r)
        say(f"162 m, ratio {r}: {g['rpm']:.0f} rpm, slow torque {g['slow']:.2f} MNm, generator"
            f" {g['torque']:.1f} kNm, {g['amp']:.0f} A")
    b = rotor.blade()
    say(f"tip speed ratio at rated wind 10.03 m/s and full speed {TIP / 10.03:.2f}:"
        f" Cp {w.bem(b, 9.0).cp:.4f} against {w.bem(b, 8.5).cp:.4f}")
    for n in (21, 22, 25):
        k = block(n)
        say(f"block with {n} boxes: {k['mwp']:.3f} MWp, ratio {k['ratio']:.2f}, fault"
            f" {k['fault']:.0f} A, 240 mm2 holds {k['hold']:.1f} s")
    w0, w1 = farm_pack(), farm_pack(162.0, 106.0)
    p0 = solar(0)[0]
    e0, over, hrs = delivered(w0 + p0)
    say(f"wind {w0.sum() / 1e3:.2f} -> {w1.sum() / 1e3:.2f} GWh"
        f" ({100 * (w1.sum() / w0.sum() - 1):.1f} %); solar {p0.sum() / 1e3:.2f} GWh")
    say(f"base: {e0:.2f} GWh at the POC, above the limit {over:.0f} MWh in {hrs} h")
    curve = [(0, 0.0)]
    for n in range(1, 6):
        p, cut, h = solar(n)
        e, o, hh = delivered(w0 + p)
        curve.append((n * 10 * BOX, e - e0))
        say(f"  +{n} box a block: gain {e - e0:.2f} GWh, step {curve[-1][1] - curve[-2][1]:.2f},"
            f" cut by inverters {cut:.0f} MWh in {h} h, by the limit {o:.0f} MWh in {hh} h")
    say(f"  today: cut by inverters {solar(0)[1]:.0f} MWh in {solar(0)[2]} h")
    line = []
    for n in range(0, 13):
        e, o, hh = delivered(w0 + n / 12 * (w1 - w0) + p0)
        line.append((n, e - e0))
        if n >= 6:
            say(f"  {n} rotors: gain {e - e0:.2f} GWh, by the limit {o:.0f} MWh in {hh} h")
    a, m = gains(w0, w1)
    say(f"nine rotors {a:.2f}, four boxes {m:.2f}, difference {a - m:.2f} GWh; per rotor {a / 9:.3f}")
    say(f"turning price of a rotor package {turning_price(m, a / 9):.0f} k u; missing items up to"
        f" {turning_price(m, a / 9) - OFFER:.0f}")
    say(f"value of the difference: {(a - m) * PRICE:.0f} k u a year,"
        f" {(a - m) * PRICE * annuity():.0f} k u today")
    for n, k in ((6, 1), (7, 1), (4, 2)):
        g = mixed(w0, w1, n, k)
        say(f"mix {k} box a block and {n} rotors: {n * 550 + k * 1250} k u, gain {g:.2f} GWh,"
            f" {g * PRICE:.0f} k u a year, {g * PRICE * annuity():.0f} k u today")
    for e, n, k, c in best_buy(w0, w1)[:6]:
        say(f"best inside the budget: {n} rotors and {k} boxes, {c:.0f} k u, gain {e:.2f} GWh")
    rest = mixed(w0, w1, 0, 4) - mixed(w0, w1, 0, 1)
    seven = mixed(w0, w1, 7, 1) - mixed(w0, w1, 0, 1)
    say(f"after the first box: seven rotors {seven:.2f}, three more boxes {rest:.2f} GWh; equal"
        f" energy for equal money at {3 * 10 * BOX / (rest / (seven / 7)):.0f} k u a rotor")
    alphas = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25)
    b0 = farm_blade()
    wa = [farm_pack(162.0, 106.0, x) for x in alphas]
    wb = [farm_blade(81.0, 106.0, x) for x in alphas]
    ga, gb = [gains(w0, x)[0] for x in wa], [gains(b0, x)[0] for x in wb]
    mb = gains(b0, b0)[1]
    for n in (6, 7):
        xa, xb = [mixed(w0, x, n, 1) for x in wa], [mixed(b0, x, n, 1) for x in wb]
        say(f"one box and {n} rotors by shear, pack curve: " + ", ".join(f"{x:.2f}" for x in xa))
        say("  blade model: " + ", ".join(f"{x:.2f}" for x in xb))
        say(f"  equal to four boxes at shear {turn(alphas, xa, m):.3f} and"
            f" {turn(alphas, xb, gains(b0, b0)[1]):.3f}")
    xa, xb = [nine_blocks(w0, x) for x in wa], [nine_blocks(b0, x) for x in wb]
    say("seven rotors and nine boxes by shear, pack curve: " + ", ".join(f"{x:.2f}" for x in xa))
    say("  blade model: " + ", ".join(f"{x:.2f}" for x in xb))
    say(f"  equal to four boxes at shear {turn(alphas, xa, m):.3f} and {turn(alphas, xb, mb):.3f}")
    say(f"mast means 6.27 (60 m), 6.48 (80 m), 7.07 m/s (100 m): shear"
        f" {shear(6.27, 7.07, 60, 100):.3f} from 60/100, {shear(6.27, 6.48, 60, 80):.3f} from"
        f" 60/80, {shear(6.48, 7.07, 80, 100):.3f} from 80/100")
    for x, i, j in zip(alphas, ga, gb):
        say(f"  shear {x:.2f}: rotors {i:.2f} (pack curve), {j:.2f} (blade model)")
    say(f"blade model: rotors {gb[4]:.2f}, modules {mb:.2f}, difference {gb[4] - mb:.2f} GWh")
    say(f"order turns at shear {turn(alphas, ga, m):.3f} (pack curve),"
        f" {turn(alphas, gb, mb):.3f} (blade model)")
    rng, res = np.random.default_rng(5), []
    for _ in range(300):
        q = rng.permutation(365)
        res.append(gains(w0.reshape(365, 24)[q].ravel(), w1.reshape(365, 24)[q].ravel()))
    res = np.array(res)
    say(f"300 random pairings of wind days and sun days: rotors {res[:, 0].min():.2f} to"
        f" {res[:, 0].max():.2f}, modules {res[:, 1].min():.2f} to {res[:, 1].max():.2f}")
    for f in (0.94, 1.06):
        i, j = gains(farm_pack(faster=f), farm_pack(162.0, 106.0, faster=f))
        say(f"wind speed x {f}: rotors {i:.2f}, modules {j:.2f}")
    for cap in (80.0, 1000.0):
        i, j = gains(w0, w1, cap)
        say(f"limit {cap:.0f} MW: rotors {i:.2f}, modules {j:.2f}")
    csv("ch11-r-studio-box.csv", "cost,gain", [(f"{c / 1e3:.3f}", f"{g:.3f}") for c, g in curve[:5]])
    csv("ch11-r-studio-rot.csv", "cost,offer,gain",
        [(f"{n * 0.55:.3f}", f"{n * 0.38:.3f}", f"{g:.3f}") for n, g in line])
    text = "\n".join(out) + "\n"
    (EXPECTED / "studio.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
