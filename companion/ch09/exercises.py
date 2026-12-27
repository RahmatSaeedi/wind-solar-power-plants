"""Every number in the answers of the chapter 9 exercises, the blank worked
examples and the self-tests of groups 4 to 6.

    python -m companion.ch09.exercises
"""
import math
from pathlib import Path

OUT = Path(__file__).with_name("expected") / "exercises.txt"
S2, S3, PI = math.sqrt(2), math.sqrt(3), math.pi


def floor_dc(v_ll, margin=1.10):
    return margin * S2 * v_ll


def voc(n, temp_c, v_stc=49.90):
    return n * v_stc * (1 - 0.0027 * (temp_c - 25))


def cond_igbt(v0, r, i_pk, m_cos):
    return (v0 * i_pk * (1 / (2 * PI) + m_cos / 8)
            + r * i_pk ** 2 * (1 / 8 + m_cos / (3 * PI)))


def loss3(p, c=(0.00275, 0.00298, 0.01154)):
    return c[0] + c[1] * p + c[2] * p * p


def dip(v, k=2.0, i_max=1.1):
    i_q = min(k * (1 - v), i_max) if v < 0.9 else 0.0
    i_p = min(math.sqrt(i_max ** 2 - i_q ** 2), 1.0)
    return i_q, i_p, v * i_p


def availability(rate, repair_h):
    return (1 / rate) / (1 / rate + repair_h / 8760)


def lines():
    a = []
    # calculation
    d = 800 / 1200
    a.append(f"8 buck: D {d:.3f}, I 125 A, L {400 * d / (5000 * 25) * 1e3:.2f} mH")
    a.append(f"9 boost: D {1 - 700 / 1050:.3f}, I_in {30e3 / 700:.1f} A, "
             f"I_out {30e3 / 1050:.1f} A")
    a.append(f"10 rectifier 480 V: mean {3 * S2 / PI * 480:.0f} V, "
             f"peak {S2 * 480:.0f}, valley {S2 * 480 * math.cos(PI / 6):.0f}")
    a.append(f"11 660 V: peak {S2 * 660:.0f}, floor {floor_dc(660):.0f} V, "
             f"I {5.5e6 / S3 / 660:.0f} A")
    m = 2 * 600 * S2 / S3 / 1100
    a.append(f"12 m at 1100 V {m:.3f}; largest line voltage "
             f"{1100 / S2:.0f} V")
    a.append(f"13 27 modules: hot {910 * 27 / 26:.0f} V, Voc -10 C "
             f"{voc(27, -10):.0f}, -15 C {voc(27, -15):.0f}, "
             f"-20 C {voc(27, -20):.0f} V")
    l1, l2, c = 55.7e-6, 50.9e-6, 304e-6
    f = math.sqrt((l1 + l2) / (l1 * l2 * c)) / (2 * PI)
    a.append(f"14 C half: f_res {f:.0f} Hz")
    p1 = 1.0 * 1000 * (1 / (2 * PI) + 0.81 / 8)
    a.append(f"15 conduction: {p1:.0f} + "
             f"{cond_igbt(1.0, 0.5e-3, 1000, 0.81) - p1:.0f} = "
             f"{cond_igbt(1.0, 0.5e-3, 1000, 0.81):.0f} W; "
             f"cos -0.9: {cond_igbt(1.0, 0.5e-3, 1000, -0.81):.0f} W")
    a.append(f"16 T_j {50 + 600 * 0.05:.0f} C; R +30 % "
             f"{50 + 600 * 0.065:.0f} C")
    x = math.sqrt(0.003 / 0.009)
    pl = loss3(x, (0.003, 0.004, 0.009))
    a.append(f"17 peak at {x:.3f}: loss {pl:.5f}, eta {x / (x + pl):.4f}")
    a.append(f"18 precharge: {1200 / 40:.0f} A, tau {40 * 0.02:.1f} s, "
             f"{0.5 * 0.02 * 1200 ** 2 / 1e3:.1f} kJ, 3 tau 95 %, "
             f"at 3 tau current {30 * math.exp(-3):.1f} A")
    e = 0.5 * 0.020 * (1200 ** 2 - 1100 ** 2)
    a.append(f"19 chopper: {e:.0f} J, {e / 3e6 * 1e3:.2f} ms, "
             f"R {1200 ** 2 / 3e6:.2f} ohm, 200 ms {3e6 * 0.2 / 1e6:.1f} MJ")
    a.append(f"20 mppt: {900 * 12:.0f} -> {905 * 11.95:.0f} W; dI/dV "
             f"{(11.95 - 12) / 5:.4f}, -I/V {-12 / 900:.4f}")
    a.append(f"21 Q at 4.6 MW {math.sqrt(5.5 ** 2 - 4.6 ** 2):.2f} Mvar")
    a.append(f"22 P(f) 50.6 Hz droop 5 % dead 0.1: {0.5 / 2.5:.0%}")
    a.append("23 dip 0.75: Iq {:.2f} Ip {:.2f} P {:.2f}".format(*dip(0.75)))
    a.append(f"24 yield 0.98^5 {0.98 ** 5:.3f}")
    r = 80000e-9 * 8760
    a.append(f"25 {r:.2f} a year, {1 / r:.2f} years, "
             f"A {availability(r, 48):.4f}")
    a.append(f"28 SCR {1000 / 100:.0f} -> four plants {1000 / 400:.1f}")
    a.append(f"32 battery 800 V: {800 / 1.1 / S2:.0f} V; 480 V 5 MVA "
             f"{5e6 / S3 / 480:.0f} A, 600 V {5e6 / S3 / 600:.0f} A")
    fan, mod = 15000e-9 * 87600, 9600e-9 * 87600
    a.append(f"33 fans {fan:.2f} a year x 68 h = {fan * 68:.0f} h; modules "
             f"{mod:.2f} x 476 h = {mod * 476:.0f} h")
    a.append(f"34 meters for 5 %: "
             f"{0.05 * 81.3 / math.hypot(5081.3, 5000):.5%}")
    a.append(f"38 two phasors: mean |1 + e^jx| {4 / PI:.3f}, rms {S2:.3f}")
    a.append(f"39 island f {50 * math.sqrt(1 / 0.96):.2f} Hz")
    a.append(f"40 chopper 60 %: {1 - 0.6:.0%} left; at half power "
             f"duty {0.5:.2f}")
    # worked examples
    pl = 5000 * loss3(0.5)
    a.append(f"blank: loss {pl:.1f} kW, eta {2500 / (2500 + pl):.4f}, "
             f"I {2.5e6 / S3 / 600:.0f} A, "
             f"Q {math.sqrt(5.5 ** 2 - 2.5 ** 2):.2f} Mvar")
    a.append(f"plan: dR {5 / 494:.4f} K/W = {5 / 494 / 0.060:.0%}")
    # project
    a.append(f"project: year left {115738 / 10 * 0.0015:.1f} MWh; loss saved "
             f"{192.3 * (1 - 78.5 / 83.8):.1f} MWh")
    # self-tests
    a.append(f"st mppt: {11.0 - 980 * 0.005:.1f}; repair 24 h "
             f"{465 / 3:.0f} MWh; C {2 * 5.32e6 * 0.15 / 240000:.1f} F; "
             f"900 V {900 / 1.556:.0f} V")
    a.append(f"st kp 600 Hz {2 * PI * 600 * 106.6e-6:.2f}; Q 4 MW "
             f"{math.sqrt(5.5 ** 2 - 16):.2f}; SCR 6 dV {0.2 / 6:.1%}")
    a.append(f"st unbalanced dip, 6 mF: {0.33 * 1.25e6 / (2 * PI * 600):.0f}"
             f" V; Poisson, more than two: "
             f"{1 - math.exp(-1.31) * (1 + 1.31 + 1.31 ** 2 / 2):.2f}")
    a.append("st dip 0.6: {:.2f} {:.2f} {:.2f}".format(*dip(0.6)))
    a.append(f"st dc peak {1000 * math.sqrt(12e-3 / 20e-6) / 1e3:.1f} kA; "
             f"island {math.sqrt(80 / 64):.3f}; cm {30e-9 * 20e9:.0f} A")
    a.append(f"st yield {0.98 ** (1 / 7):.4f}; A 24 h "
             f"{availability(0.494, 24):.4f}; meters 0.05 % "
             f"{math.hypot(5081.3, 5000) * 0.0005:.1f} kW")
    return a


if __name__ == "__main__":
    text = "\n".join(lines()) + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text)
