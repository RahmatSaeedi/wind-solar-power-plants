"""Appendix D - a filled calculation sheet with an independent check: the
voltage rise of the last section of string WS1 by the chapter 24 approximation,
checked by an exact phasor solution. The cable data come from chapter 24.

Run from the project root:   python -m companion.appx.appendix_d
Writes companion/appx/expected/appd_sheet.txt.
"""
from __future__ import annotations

import cmath
import math

from companion.appx.common import emit
from companion.ch24.lessons import r90
from companion.ch24.sources import MV_CABLES

# inputs: the last section of string WS1, example exm-ch24-rise of chapter 24
_C = MV_CABLES[630]
P_MW = 20.0          # four 5 MW turbines at full output
PF = 0.95            # lagging, at the substation end
U_KV = 33.0          # nominal line-to-line
L_KM = 1.88          # straight-line route, chapter 23 circuit list
R_KM = r90(630)      # ohm/km, 630 mm2 Al at 90 C, with skin effect
X_KM = _C["x"]       # ohm/km


def method_a() -> float:
    """Chapter 24 approximation: dU = sqrt(3) I L (R cos phi + X sin phi)."""
    i = P_MW * 1e6 / (math.sqrt(3) * U_KV * 1e3 * PF)
    phi = math.acos(PF)
    du = math.sqrt(3) * i * L_KM * (R_KM * math.cos(phi) + X_KM * math.sin(phi))
    return du / (U_KV * 1e3) * 100


def method_b() -> float:
    """Exact per-phase phasor: Vs = Vr + I Z, with Vr fixed at nominal."""
    vr = U_KV * 1e3 / math.sqrt(3)
    i_mag = P_MW * 1e6 / (3 * vr * PF)
    i = cmath.rect(i_mag, -math.acos(PF))
    z = complex(R_KM * L_KM, X_KM * L_KM)
    vs = vr + i * z
    return (abs(vs) - vr) / vr * 100


def main() -> None:
    a, b = method_a(), method_b()
    i = P_MW * 1e6 / (math.sqrt(3) * U_KV * 1e3 * PF)
    diff = abs(a - b) / b * 100
    loss = 3 * R_KM * L_KM * i ** 2 / 1000
    lines = [f"inputs: P={P_MW:g} MW, pf={PF}, U={U_KV:g} kV, L={L_KM} km, "
             f"r90={R_KM:.4f}, x={X_KM} ohm/km",
             f"current: {i:.1f} A",
             f"approximation: {a:.4f} % = {a / 100 * U_KV * 1e3:.1f} V",
             f"exact phasor: {b:.4f} % = {b / 100 * U_KV * 1e3:.1f} V",
             f"difference: {diff:.2f} % of the exact value",
             f"loss: {loss:.1f} kW"]
    emit("appd_sheet", lines)


if __name__ == "__main__":
    main()
