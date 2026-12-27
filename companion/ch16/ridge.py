"""Chapter 16: the farm's energy per per cent of speed, layout by layout.

The wake model and the speed-ups are those of chapter 14 (Jensen, 2-degree
directions, long-term wind). Every free speed is scaled by the same factor and
the thrust and the wakes are computed again.

Run:  python -m companion.ch16.ridge
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from companion.ch14 import examples_b as eb, lessons as l14


@lru_cache(maxsize=None)
def energy(name: str, x: float = 0.0) -> float:
    """Energy of layout W1 or W2b in GWh when all speeds are (1 + x) times."""
    t, v, _ = l14._wind()
    xy = l14.lay()[name]
    s = np.asarray(eb.speedups(xy), float)
    g = l14.wake_factor(xy)
    u = v * (1 + x)
    vg, _, _, ctg = eb.l11.rotor.curve_arrays()
    c = 1 - np.sqrt(np.maximum(1 - np.interp(u, vg, ctg), 0))
    vs = u[None, :, None] * (1 - c[None, :, None] * g[:, None, :]) * (1 + s)
    return float((t[:, :, None] * eb.l11.pack_power(vs)).sum()) * l14.LT / 1e6


def sensitivity(name: str, d: float = 0.02) -> float:
    return (energy(name, d) - energy(name, -d)) / (2 * d * energy(name))


if __name__ == "__main__":
    for n in ("W1", "W2b"):
        print(n, f"{energy(n):.1f} GWh, S {sensitivity(n):.3f}, d 1 %: {sensitivity(n, .01):.3f}")
