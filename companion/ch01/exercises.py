"""Chapter 1 (rewrite 2026-12): numbers in the answers of the exercises and examples.

Run from the project root:   python -m companion.ch01.exercises
"""
from __future__ import annotations

import math

H = 8760


def finish(net):
    """Earliest finish of each task; net = {name: (months, predecessors)} in order."""
    end = {}
    for k, (d, pre) in net.items():
        end[k] = max((end[p] for p in pre), default=0) + d
    return end


def cycle(usable, eff, low, high):
    """(charge, delivery, gain) of one battery cycle a day."""
    e = math.sqrt(eff)
    return usable / e, usable * e, usable * e * high - usable / e * low


def main():
    print("screening example", 0.34 * 30 * H, 0.21 * 20 * H,
          (0.34 * 30 + 0.21 * 20) / 40)
    small = {"land": (2, []), "meas": (12, ["land"]), "grid": (9, ["land"]),
             "energy": (2, ["meas"]), "contract": (5, ["energy", "grid"]),
             "loan": (3, ["contract"])}
    print("small network", finish(small), finish({**small, "grid": (15, ["land"])}))
    print("battery 10 MWh", cycle(10, 0.90, 50, 80), 50 / 0.90)
    print("turbine 13", 5 * 0.35 * H)
    print("turbine 16000 MWh", 16000 / (5 * H))
    print("factory", 8 / 6.5, 12000 / (6.5 * H), 12000 / (8 * H))
    print("land", 90 * 1.8, 8 * 7 * 4 * 170 ** 2 / 1e4)
    print("tie network", finish({"P": (2, []), "Q": (5, ["P"]), "R": (3, ["P"]),
                                 "S": (4, ["Q", "R"]), "T": (6, ["R"])}))
    print("stopped turbine", 5 * 0.366 * 720, 5 * 0.366 * 720 / 289800)
    mean = (4 * 126 + 20 * 56) / 24
    print("shape value", 100 * 56, 100 * mean)
    print("peak 90", cycle(32, 0.86, 56, 90), 56 / 0.86)
    print("limit 80", 2363 / 289800, 2363 / 34.5)
    print("cloudy day", 20 * 0.86, 20 * 0.86 * 126 - 20 * 56)
    print("tuned hand", (0.22 * 50 + 0.37 * 60) * H)


if __name__ == "__main__":
    main()
