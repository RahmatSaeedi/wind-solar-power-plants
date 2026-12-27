"""Chapter 43: a small loss and temperature calculator of one transformer.

Steady-state model of chapter 25 (it ignores the slow heating of the oil, so
its hot spots are on the high side). Teaching values.
"""
from __future__ import annotations

from dataclasses import dataclass


# [start: calc]
@dataclass
class SiteUnit:
    p0: float              # no-load loss, kW
    pk: float              # load loss at rated load, 75 C, kW
    oil: float             # top-oil rise at rated load, K
    step: float            # hot spot above top oil at rated load, K
    site: float = 3.5      # altitude 1 K and sun 2.5 K
    limit: float = 118.0   # hot-spot limit, C

    def loss(self, k):
        return self.p0 + self.pk * k ** 2

    def hot_spot(self, k, air):
        oil = self.oil * ((1 + 6 * k ** 2) / 7) ** 0.8
        return air + self.site + oil + self.step * k ** 1.6

    def allowed(self, air):
        low, high = 0.0, 1.5
        for _ in range(40):                  # halve the interval
            mid = (low + high) / 2
            if self.hot_spot(mid, air) > self.limit:
                high = mid
            else:
                low = mid
        return low

    def cut(self, loads, airs, cap=None):
        """Load given up, in per-unit hours; cap is a fixed limit."""
        return sum(max(0.0, k - (cap or self.allowed(a)))
                   for k, a in zip(loads, airs))
# [end: calc]
