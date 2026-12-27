"""Quality before value: the first check of every analogue input (chapter 34)."""
from __future__ import annotations


# [start: read]
def read_input(ma: float, low: float, high: float):
    """Return (value, quality). A broken loop has no value at all."""
    if ma < 3.6 or ma > 21.0:
        return None, "bad"
    return low + (ma - 4) / 16 * (high - low), "good"


def reference_mvar(ma: float, last: float):
    """Reactive-power reference from the voltage loop; hold on bad quality."""
    kv, quality = read_input(ma, 0.0, 150.0)
    if quality == "bad":
        return last, "hold and alarm"
    error = 1 - kv / 132.0
    return max(-33.0, min(33.0, error / 0.04 * 33.0)), "normal"
# [end: read]
