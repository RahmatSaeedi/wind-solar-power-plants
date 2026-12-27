"""Chapter 28, studio: the last check of the sample answer. It uses an
assumption that the answer did not use: the bank loses 5 % of its
capacitance (tolerance and ageing, teaching value).

    python -m companion.ch28.bank_check
"""
from __future__ import annotations

from companion.ch28 import lessons as L
from companion.ch28.common import EXPECTED
from companion.ch28.network import Plant

VOLTS = (.90, .95, 1.0, 1.05)


def least(bank: tuple, derate: float = .9) -> tuple[float, float]:
    """(Mvar at 100 MW, voltage) at the worst voltage, best tap, maker's limit."""
    return min((L.best_flat(e, .33, derate, bank)[1]["poc"].imag, e) for e in VOLTS)


def main() -> None:
    out = []
    for q in (5.0, 5.5, 6.0):
        for keep in (1.0, .95):
            for der in (1.0, .9):
                m, e = least((q * keep, q * keep), der)
                out.append(f"bank 2x{q} kept {keep} derate {der}: least={m:.2f} at {e}")
        for tune in (7.0, 4.7):
            d = (q, tune, 1.5, "across")
            a = {h: max(L.l27.amp(h, n, g, filters=(d,)) for n in range(12) for g in L.l27.GRID)
                 for h in (3, 5, 7, 11, 13)}
            xl = 33 ** 2 / q / tune ** 2
            loss = (33 / (tune ** 2 - 1)) ** 2 / (1.5 * tune * xl) * 1e3
            out.append(f"bank {q} tuned {tune}: " + ", ".join(f"a{h}={v:.2f}" for h, v in a.items())
                       + f", resistor={loss:.0f} kW")
        out.append(f"bank {q} step: poc={100 * q / 900:.2f} %, bus={100 * q / 314.6:.2f} %")
    m, e = least((6.0, 0.0))
    out.append(f"bank 6.0, one out: least={m:.2f} at {e}")
    lo, hi = 60.0, 100.0
    for _ in range(9):
        p = (lo + hi) / 2
        q = min(L.best_flat(v, .33, .9, (6.0, 0), p, 5 * p / 100)[1]["poc"].imag for v in VOLTS)
        lo, hi = (p, hi) if q >= p * L.QREQ / 100 else (lo, p)
    out.append(f"bank 6.0, one out, power for pf 0.95: {lo:.1f} MW")
    net = Plant()
    for node in (2, 3):
        net.y[node, node] += .06j
    r = net.solve({"wind": 0, "pv": 0}, {"wind": 0, "pv": 0}, 1.05)
    out.append(f"banks 6.0 left on at night, 1.05: bus={r['v'][2]:.3f} q={r['poc'].imag:.1f}")
    (EXPECTED / "bank_check.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
