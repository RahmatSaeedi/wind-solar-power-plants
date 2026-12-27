"""Numbers and plot data of the two model lessons of the 2026-12 rewrite.

    python -m companion.pilot.numbers

Lesson 1: DC feeder of one combiner box (values of chapter 6).
Lesson 2: one ring of the Plant P rotor (values of chapter 11). The ring is
solved here with its own few lines, as the student does by hand: straight
lift line, no tip loss, no high-thrust correction. plantp.wind.bem solves
the whole rotor with all of them.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from plantp import dc, wind  # noqa: E402

I_FEEDER, V_START = 24 * 13.11, 26 * 41.96      # A, V at full sun
R_TIP, N_B = 75.0, 3
RING = {"r": 45.0, "c": 4.0, "twist": 1.8}       # rounded from chapter 11
TASK = {"r": 60.0, "c": 3.0, "twist": 0.0}


def feeder(area_mm2, length=180.0, metal="aluminium", v=V_START, i=I_FEEDER):
    """(loop ohm, drop V, loss W, fraction of the start voltage)"""
    r = 2 * dc.resistivity_at(metal, 50) * length / (area_mm2 * 1e-6)
    return r, r * i, r * i * i, r * i / v


def min_area(frac=0.01, length=180.0, metal="aluminium"):
    return (2 * dc.resistivity_at(metal, 50) * length * I_FEEDER
            / (frac * V_START) * 1e6)


def solidity(ring):
    return N_B * ring["c"] / (2 * math.pi * ring["r"])


def blade_side(a, ap, ring, tsr):
    """Angles (rad, deg) and coefficients the blade gives for guesses a, a'."""
    phi = math.atan2(1 - a, tsr * ring["r"] / R_TIP * (1 + ap))
    alpha = math.degrees(phi) - ring["twist"]
    cl = 0.11 * (alpha + 2)
    return phi, alpha, cl, cl * math.cos(phi), cl * math.sin(phi)


def one_round(a, ap, ring, tsr):
    phi, alpha, cl, cn, ct = blade_side(a, ap, ring, tsr)
    s = solidity(ring)
    k = s * cn / (4 * math.sin(phi) ** 2)
    kp = s * ct / (4 * math.sin(phi) * math.cos(phi))
    return k / (1 + k), kp / (1 - kp), phi, alpha, cl


def iterate(ring, tsr, rounds):
    a = ap = 0.0
    out = []
    for _ in range(rounds):
        a, ap, phi, alpha, cl = one_round(a, ap, ring, tsr)
        out.append((math.degrees(phi), alpha, cl, a, ap))
    return out


def thrust_curves(a, ring, tsr):
    """Ring thrust coefficient: from the air, from the blade (a' solved)."""
    ap = 0.0
    for _ in range(60):
        ap = one_round(a, ap, ring, tsr)[1]
    phi, alpha, _, cn, _ = blade_side(a, ap, ring, tsr)
    return (4 * a * (1 - a),
            solidity(ring) * (1 - a) ** 2 * cn / math.sin(phi) ** 2, alpha)


def rotor_cp():
    """Whole rotor, held speed against design speed, with and without stall."""
    b = wind.design_blade()

    def straight(al):
        return 0.11 * (al + 2), 0.005 + 0.00008 * al ** 2
    return {(t, s): wind.bem(b, t, polar_fn=None if s else straight).cp
            for t in (6.4, 8.0) for s in (True, False)}


def main() -> None:
    out = []
    for m, areas in (("aluminium", (240, 300, 400)), ("copper", (185, 240))):
        for s in areas:
            r, dv, p, f = feeder(s, metal=m)
            out.append(f"{m} {s}: R {r:.5f} ohm, drop {dv:.2f} V, "
                       f"loss {p:.0f} W, {100 * f:.2f} %")
        out.append(f"{m}: smallest area for 1 %: {min_area(metal=m):.1f} mm2")
    out.append(f"half current, 240: {feeder(240, i=I_FEEDER / 2)[2]:.0f} W")
    out.append(f"task 140 m: {min_area(length=140):.1f} mm2; 300 gives "
               f"{100 * feeder(300, 140)[3]:.2f} %")
    for name, ring in (("ring", RING), ("task", TASK)):
        out.append(f"{name} {ring}: solidity {solidity(ring):.5f}")
        for k, x in enumerate(iterate(ring, 8.0, 7), 1):
            out.append(f"  round {k}: phi {x[0]:.2f} alpha {x[1]:.2f} "
                       f"cl {x[2]:.3f} a {x[3]:.4f} ap {x[4]:.4f}")
    for t in (6.4, 8.0, 9.5):
        x = iterate(RING, t, 60)[-1]
        out.append(f"tsr {t}: a {x[3]:.4f}, alpha {x[1]:.2f} deg")
    for (t, s), cp in rotor_cp().items():
        out.append(f"rotor tsr {t} stall {'on' if s else 'off'}: cp {cp:.4f}")
    (HERE / "expected").mkdir(exist_ok=True)
    text = "\n".join(out) + "\n"
    (HERE / "expected" / "numbers.txt").write_text(text, encoding="utf-8",
                                                   newline="\n")
    print(text)
    data = ROOT / "diagrams" / "data"
    with open(data / "p11-crossing.csv", "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write("a,air,b64,b80,b95\n")
        for k in range(0, 51):
            a = k / 100
            row = [thrust_curves(a, RING, t) for t in (6.4, 8.0, 9.5)]
            # the straight lift line holds up to about 10 degrees only
            cells = [f"{x[1]:.4f}" if x[2] <= 10 else "nan" for x in row]
            fh.write(f"{a:.2f},{row[0][0]:.4f}," + ",".join(cells) + "\n")


if __name__ == "__main__":
    main()
