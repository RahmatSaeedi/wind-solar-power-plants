"""Chapter 28, figure ch28-r-path: reactive power and voltage on the way from
the units to the connection point (1.00 pu there, tap 0, 100 MW).

    python -m companion.ch28.profile
"""
from __future__ import annotations

from companion.ch28 import lessons as L
from companion.ch28.common import EXPECTED
from companion.ch28.network import Plant


def main() -> None:
    out = []
    for name, lim in (("maker", 1.815), ("current", 9.9)):
        from companion.ch28.targets import flat
        r = flat(Plant(), 1.0, lim)
        n = len(r["vu"])
        out.append(f"{name}: units={r['q']:.1f} Mvar, poc={r['poc'].imag:.1f}, v132={r['v'][1]:.4f}, "
                   f"bus={r['v'][2]:.4f}/{r['v'][3]:.4f}, unit mean={sum(r['vu']) / n:.4f}, most={max(r['vu']):.4f}")
        L.OUT.clear()
        L.eats(r)
        out += L.OUT
    print("\n".join(out))
    (EXPECTED / "profile.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
