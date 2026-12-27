"""Chapter 4 (rewrite 2026-12): answers of the exercises, self-tests, sheet and examples.

Run from the project root:   python -m companion.ch04.exercises
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion.ch04 import lessons as le  # noqa: E402

HERE = Path(__file__).resolve().parent
E_STEEL = 210e9
SIGMA_SB = 5.67e-8


def accept(p, n, c):
    """Chance that a lot with share p of bad parts passes the plan (n, c)."""
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(c + 1))


def bar_rise(i, metal, width, thick, room):
    return float(le.bar_temperature(i, metal, width, thick, room)) - room


def fault_temp(i, area, k, beta, t, start):
    """Adiabatic end temperature; area in mm2, K in A s^0.5/mm2."""
    return (start + beta) * math.exp((i / area) ** 2 * t / k ** 2) - beta


def camera(eps_true, eps_set, t_c, room_c):
    """Temperature an infrared camera shows (C)."""
    a, b = (t_c + 273.15) ** 4, (room_c + 273.15) ** 4
    return ((eps_true * a + (1 - eps_true) * b - (1 - eps_set) * b) / eps_set) ** 0.25 - 273.15


def answers():
    a = {}
    # ---------------------------------------------------------------- A
    a["tip 10 rpm"] = 75 * 10 * 2 * math.pi / 60
    a["water kWh"] = 1000 * le.G0 * 100 / 3.6e6
    rho = 90000 / (287.05 * 283.15)
    a["rho, w/m2 at 8"] = (rho, 0.5 * rho * 512)
    a["disc 0.2 0.4"] = [4 * x * (1 - x) ** 2 for x in (0.2, 0.4)]
    a["shear to 150"] = [7.10 * 1.5 ** x for x in (0.171, 0.12)]
    a["thrust 13 m/s, CT .45, MN m"] = [
        x * 0.5 * le.RHO * le.AREA * 0.45 * 169 / 1e6 for x in (1, 100)]
    j = 3 * 18000 * 60 ** 2 / 6
    w = 14 * 2 * math.pi / 60
    a["inertia, MJ, kWh"] = (j, 0.5 * j * w * w / 1e6, 0.5 * j * w * w / 3.6e6)
    a["largest moment pressed 24 m"] = 48.2 * 3.0
    chain = 5.32 * 1.01
    a["gearbox +1 point MW"] = (chain, 5.0 / 0.94)
    a["air frame q 40 m/s"] = 0.5 * le.RHO * 1600
    # ---------------------------------------------------------------- B
    a["chip"] = 45 + 600 * (0.028 + 0.016 + 0.016)
    a["Cu 80x10 at 1842 A room 40"] = 40 + bar_rise(1842, le.CU, 0.08, 0.01, 40)
    a["inverter 3 MW kW, m3/s"] = (45.7, 45.7e3 / (1.05 * 1005 * 15))
    a["bar after 15 min of 57 to 77.5"] = 77.5 - (77.5 - 56.6) * math.exp(-15 / 25.6)
    a["fault 400 mm2 31.5 kA"] = fault_temp(31500, 400, 146, 228, 1, 90)
    a["smallest mm2"] = 31500 / (146 * math.sqrt(math.log(478 / 318)))
    a["camera eps .6, 60 C, room 25"] = camera(0.6, 0.95, 60, 25)
    a["steel 10 m 60 K mm, MPa"] = (12e-6 * 10 * 60 * 1e3, 210e3 * 12e-6 * 60)
    a["soil 1 m rho 2"] = 30 * 2 / (2 * math.pi) * math.log(4 / 0.08)
    # ---------------------------------------------------------------- C
    u0 = 132 / math.sqrt(3)
    a["132 kV field in, out"] = [u0 / (r * math.log(33 / 15)) for r in (15, 33)]
    a["force 40 kA .5 m"] = 2e-7 * 40e3 ** 2 / 0.5
    a["volt per turn, turns"] = (4.44 * 50 * 1.5 * 0.01, 400 / (4.44 * 50 * 1.5 * 0.01))
    a["skin 400 Hz"] = 9.33 * math.sqrt(50 / 400)
    a["photon 1000 nm eV"] = 1240 / 1000
    am = 1 / math.sin(math.radians(45))
    a["AM 45, DNI"] = (am, 1353 * 0.7 ** (am ** 0.678))
    i = math.pi * 0.245 ** 3 * 0.010
    m = math.pi * 0.49 * 0.010 * 20 * 7850
    a["mast I, k, m, f"] = (i, 3 * E_STEEL * i / 8000, m,
                            math.sqrt(3 * E_STEEL * i / 8000 / (0.24 * m)) / 2 / math.pi)
    a["isolation 50 Hz"] = 1 / abs(1 - 4)
    a["sound 105 at 2 km, 12 at 1 km"] = (
        105 - 20 * math.log10(2000) - 8, 105 - 60 - 8 + 10 * math.log10(12))
    a["capacity 2 e, 100 g"] = 2 * 96485 / 3.6 / 100
    # ---------------------------------------------------------------- D
    a["2 m at 200 MPa mm"] = 200 / 210e3 * 2000
    a["von Mises"] = math.sqrt(300 ** 2 + 3 * 100 ** 2)
    a["M12 K .12 .18 kN"] = [70 / (k * 0.012) / 1e3 for k in (0.12, 0.18)]
    a["life at 40, 80"] = [2e6 * (71 / s) ** 3 for s in (40, 80)]
    a["range cut to half damage"] = 1 - (0.5 / 1.09) ** (1 / 3)
    a["crack 40, 150 MPa mm"] = (40 / (1.12 * 150)) ** 2 / math.pi * 1e3
    a["buckling 1.5 m kN"] = math.pi ** 2 * E_STEEL * 4.60e-8 / 2.25 / 1e3
    a["80 kJ/mol x2 near 105"] = math.log(2) * 8.314 * 378.15 ** 2 / 80e3
    a["corrosion .01, Zn 115 um at 2, 4"] = (1.16, 115 / 2, 115 / 4)
    a["fibre 72/3 60 %"] = (0.6 * 72 + 0.4 * 3, 1 / (0.6 / 72 + 0.4 / 3))
    # ---------------------------------------------------------------- E, F
    a["shaft limits"] = (600.070 + 0.020, 600.000 + 0.100)
    a["Cpk 1 shift kN"] = 47.5 - 3 * 13
    a["TUR .05"] = 0.05 / 0.008
    a["a90 1.0 .3"] = 1.0 * math.exp(0.3 * math.log(9))
    a["(32,1) 1, 5 %"] = [accept(p, 32, 1) for p in (0.01, 0.05)]
    a["CE Cr Mo"] = 0.18 + 1.45 / 6 + (0.30 + 0.20) / 5
    a["rms W"] = (325 * 10 / 2, 325 * 10)
    a["pod 2 mm"] = 1 / (1 + math.exp(-(math.log(2 / 1.5)) / 0.4))
    a["tip 75 / 82.5, x^7"] = (75 / 82.5) ** 7
    # --------------------------------------- examples that fade, and the sheet
    a["ex 1 GWh"] = 341 * le.AREA * 8760 / 1e9
    for name, metal, wide, thick in (("Cu 80x10", le.CU, 0.08, 0.01),
                                     ("Al 100x10", le.AL, 0.10, 0.01),
                                     ("Cu 60x5", le.CU, 0.06, 0.005)):
        r, s = le.bar(metal, wide, thick)
        a[f"ex 2 {name}: k, rise, T"] = (1102 ** 2 * r / 10 / s,
                                          bar_rise(1102, metal, wide, thick, 55.7),
                                          55.7 + bar_rise(1102, metal, wide, thick, 55.7))
    a["ex 3 years, +10 %, thicker"] = (20 / 1.09, 20 / 1.45, 1.45 ** (1 / 3))
    rise = bar_rise(1102, le.AL, 0.10, 0.01, 40)
    limit = 15 * le.HA_JOINT / 1102 ** 2 * 1e6
    a["sheet rise K, limit uohm, rise of 16 uohm at 460 and 1102"] = (
        rise, limit, 16e-6 * 460 ** 2 / le.HA_JOINT, 16e-6 * 1102 ** 2 / le.HA_JOINT)
    a["sheet preload x4, kN"] = [4 * 70 / (k * 12) for k in (0.15, 0.25)]
    grip, d_t = 0.020, 35
    a["sheet bolt gains MPa, kN at most"] = (
        (23e-6 - 12e-6) * d_t * 210e3, (23e-6 - 12e-6) * d_t * 210e3 * 84.3 / 1e3)
    a["sheet mass Al, Cu"] = (2700 * 1e-3, 8960 * 0.8e-3)
    a["ex joint 30 at 1.5 / 20 at 1.5 / 30 at 2.5, K"] = [
        r * 1e-6 * 921 ** 2 / h for r, h in ((30, 1.5), (20, 1.5), (30, 2.5))]
    a["self: 30,0 at 5 %"] = accept(0.05, 30, 0)
    return a


def main():
    lines = []
    for key, v in answers().items():
        if isinstance(v, (tuple, list)):
            v = ", ".join(f"{x:.4g}" for x in v)
        else:
            v = f"{v:.4g}"
        lines.append(f"{key}: {v}")
    text = "\n".join(lines) + "\n"
    (HERE / "expected" / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
