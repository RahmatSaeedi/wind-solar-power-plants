"""Every number in the answers of the chapter 6 exercises.

    python -m companion.ch06.exercises
"""
import math
from pathlib import Path

OUT = Path(__file__).with_name("expected") / "exercises.txt"
CU, AL = (1.72e-8, 0.00393), (2.82e-8, 0.00403)


def rho(metal, temp_c):
    return metal[0] * (1 + metal[1] * (temp_c - 20))


def loop(metal, temp_c, length_m, area_mm2):
    return 2 * rho(metal, temp_c) * length_m / (area_mm2 * 1e-6)


def area_min(metal, temp_c, length_m, current, drop_v):
    return 2 * rho(metal, temp_c) * length_m * current / drop_v * 1e6


def voc(n, temp_c, v_stc=49.90):
    return n * v_stc * (1 - 0.0027 * (temp_c - 25))


def parallel(*r):
    return 1 / sum(1 / x for x in r)


def lines():
    q = 13.11 * 6 * 3600
    yield f"E1 charge in 6 h {q:.0f} C, electrons {q / 1.602e-19:.3g}"
    rp = parallel(10, 15, 30)
    i = 24 / (5 + rp)
    v = i * rp
    yield f"E2 Rp {rp:.2f} I {i:.2f} V {v:.1f} branches {v/10:.2f} {v/15:.2f} {v/30:.2f}"
    for t in (20, 70):
        yield f"E3 250 m Cu 6 mm2 at {t}: {rho(CU, t) * 250 / 6e-6:.3f} ohm"
    vx = (12 / 3 + 2) / (1 / 3 + 1 / 6)
    yield f"E4 Vx {vx:.1f} V, I through 3 ohm {(12 - vx) / 3:.2f} A"
    vt, rt = 24 * 3 / 9, parallel(6, 3)
    il = vt / (rt + 8)
    yield (f"E5 Vth {vt:.1f} Rth {rt:.1f} Pmax {vt**2/4/rt:.1f} W; 8 ohm: "
           f"{il**2*8:.2f} W, efficiency {8/(8+rt):.0%}")
    rs = (51.2 - 49.6) / 80
    yield f"E6 Rs {rs*1e3:.0f} mohm; 150 A: {51.2-150*rs:.1f} V, {150**2*rs:.0f} W, Isc {51.2/rs:.0f} A"
    r = loop(CU, 30, 15, 4)
    yield f"E7 loop {r:.4f} ohm, drop {20*r:.2f} V {20*r/12:.1%}, loss {400*r:.1f} W"
    yield f"E7 area for 3 %: {area_min(CU, 30, 15, 20, 0.36):.1f} mm2; at 48 V, 5 A, 4 mm2: {5*r/48:.2%}"
    c, vv, rb = 4.7e-3, 800, 100e3
    yield f"E8 energy {c*vv*vv/2:.0f} J tau {rb*c:.0f} s to 50 V {rb*c*math.log(vv/50):.0f} s"
    yield f"E9 95 mm2 Cu 12 kA: {(143*95/12e3)**2:.2f} s; 20 kA 0.5 s: {20e3*math.sqrt(.5)/143:.0f} mm2"
    r = loop(CU, 30, 160, 2.5)
    yield f"E10 loop {r:.3f} ohm drop {6*r:.1f} coil {95-6*r:.1f} V; 4 mm2 {95-6*loop(CU,30,160,4):.1f} V"
    yield f"E11 cell {38 + 25/800*950:.1f} C; Voc 26 there {voc(26, 38+25/800*950):.0f} V"
    va = 250 * parallel(.050, .075)
    yield f"E12 racks {va/.050:.0f} {va/.075:.0f} A"
    yield f"E13 27 at -15: {voc(27,-15):.0f} V, max {int(1500/voc(1,-15))}"
    yield f"E14 back-feed 4 strings {3*13.98:.2f} A"
    e = 0.002 * 1076 + 0.1
    yield f"E15 one reading {e:.2f} V, difference {2*e:.1f} V, of 14.9 V {2*e/14.92:.0%}"
    rth, r20 = 4.5, 1.72e-8 / 6e-6
    yield f"E16 runaway {1/math.sqrt(r20*0.00393*rth):.0f} A"
    x = [(4, 0.9), (4, 0.5)]
    f = sum(h*a*a for h, a in x) / sum(h*a for h, a in x)
    yield f"E17 factor {f:.3f}, year loss {f*1.09:.2f} %"
    yield f"E18 induced 2 m2 at 100 m: {2 * 2e-7/100 * 3e10:.0f} V"
    n, i, p_kw = 16, 16 * 13.11, 16 * 13.11 * 1091 / 1e3
    a = area_min(AL, 50, 120, i, 10.91)
    yield f"D1 I {i:.1f} P {p_kw:.1f} kW Amin {a:.1f} mm2"
    for s in (120, 150, 185):
        rl = loop(AL, 50, 120, s)
        yield f"D1 {s}: {rl*1e3:.1f} mohm {rl*i:.2f} V {rl*i/1091:.2%} {rl*i*i:.0f} W"
    yield f"D2 module at -25 {voc(1,-25):.2f} V, 1500 -> {1500/voc(1,-25):.2f}; 26: {voc(26,-25):.0f} V"
    for n in (25, 26):
        yield f"D2 {n} modules hot 75 C, model scaled: {n/26*(928-(946-928)):.0f} V"
    rr = 300 / (10e-3 * math.log(1091 / 50))
    yield f"D3 R {rr/1e3:.2f} kohm, power {1091**2/rr:.0f} W; the 50 kohm {1091**2/50e3:.0f} W"
    a3 = area_min(CU, 30, 250, 15, 93.5 - 77)
    yield f"D4 three coils area {a3:.2f} mm2; 10 mm2: {93.5-15*loop(CU,30,250,10):.1f} V"
    n10 = int(1000 / voc(1, -10))
    vmp = n10 * 1091 / 26
    ib = 343.26e3 / vmp
    rl = loop(AL, 50, 180, 240)
    yield (f"C1 1000 V: {1000/voc(1,-10):.2f} -> {n10} modules, Vmp {vmp:.0f} V, I {ib:.0f} A, "
           f"loss {rl*ib*ib/1e3:.1f} kW {rl*ib/vmp:.2%}, strings {math.ceil(60e6/550/n10)}")
    from companion.ch06 import lessons as ls
    x = ls.year_current()
    saved = (loop(CU, 50, 70, 4) - loop(CU, 50, 70, 6)) * 13.11**2
    save = saved * (x**2).sum() / 1e3  # kWh a year for one string
    yield (f"C2 6 instead of 4 mm2: {save*4196/1e3:.0f} MWh a year; "
           f"per string {save:.1f} kWh, worth {save*.05:.2f}, so up to {save*.05/.08:.0f}")
    yield f"C3 one string of 24 out: {1/24:.1%}"
    vth, rt = 400, 20e3
    yield f"T1 touch 800 V, 20 kohm: {vth/(rt+1000)*1e3:.1f} mA"
    yield f"T2 battery 12.6 V: Rs {(12.6-9.8)/200*1e3:.0f} mohm, Isc {12.6/((12.6-9.8)/200):.0f} A"
    yield f"T3 cell 35 C, 900 W/m2: {35+25/800*900:.1f} C; -35 C: {1500/voc(1,-35):.2f} modules"
    yield f"T4 two coils on 4 mm2: {93.5-10*loop(CU,30,250,4):.1f} V; 17.5 A x 1.5 = {17.5*1.5:.2f} A"


def main():
    text = "\n".join(lines()) + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")


if __name__ == "__main__":
    main()
