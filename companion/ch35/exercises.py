"""Chapter 35 (rewrite): answers of the exercises, the step-by-step
examples and sheet CM-001.

    python -m companion.ch35.exercises      -> expected/exercises.txt
"""
from __future__ import annotations

import math

from companion.ch35 import lessons as ls
from companion.ch35.common import EXPECTED
from plantp import scada as sc

U = 24 / 150_024
DAY_GB = (2000 * 86400 + 12_280 * 8640) * 20 / 1e9      # fast and slow points


def values() -> dict[str, float]:
    v: dict[str, float] = {}
    # step-by-step examples
    v["int1_cycle"] = 12 * (80 * 11 / 19200 + .010)
    v["int1_eight_bits"] = 12 * (80 * 8 / 19200 + .010)
    v["int1_age"] = .1 + v["int1_cycle"] + .05 + 2 + 1
    v["int2_ring_s"] = 5 * 6 * U * U * 8760 * 3600
    v["int2_shared_s"] = .01 * .2 * 24 * 3600
    v["int2_own_s"] = ls.OWN_SWITCH * ls.YEAR
    v["int2_total_s"] = v["int2_ring_s"] + v["int2_shared_s"] + v["int2_own_s"]
    v["int2_share"] = v["int2_shared_s"] / v["int2_total_s"]
    v["int3_gb"] = sc.retention_gb(3 * 8000, 600, 20)
    v["int3_disk"] = v["int3_gb"] * 2 / .7
    # sheet CM-001
    v["cm_span"] = ls.optical(ls.spans(ls.RING_B)[0] * ls.ROAD, 0)[1]
    v["cm_return"] = ls.optical(sum(ls.spans(ls.RING_B)[4:]) * ls.ROAD, 3)[1]
    v["cm_poll"] = ls.serial_cycle(40, 8, 45, 19200, 15)
    v["cm_age"] = .1 + .02 + .0001 + .05 + 2 + 2
    v["cm_clock_ms"] = 20e-6 * 256 * 1e3
    v["cm_buffer_gb"] = 3 * DAY_GB
    v["cm_offer_buffer_gb"] = 2 * DAY_GB
    v["cm_5min_gb"] = sc.retention_gb(3 * 14_502, 300, 25)
    v["cm_disk_gb"] = (261.1 + v["cm_5min_gb"] + 3.65) * 2 / .7
    v["cm_disk_with_minute_gb"] = v["cm_disk_gb"] + sc.retention_gb(3 * 14_502, 60, 5) * 2 / .7
    v["cm_miss"] = .99 ** 100
    v["cm_shared_s"] = 86.4
    # exercises
    v["e8_db"] = .35 * 8 + .1 * 4 + 2 + 3
    v["e8_left"] = 10 ** (-v["e8_db"] / 10)
    v["e9_h"] = 8760 * (1 - (1 - U) ** 5)
    v["e10_mbit"] = 14_280 * 8 * (20 + 66 / 10) / 1e6
    v["e11_s"] = 45 * (53 * 11 / 19200 + .015)
    v["e12_h"] = math.ceil(math.log2(45 * 1.5 + 2))
    v["e13_raw"] = -45 / .1
    v["e13_unsigned"] = 65536 - 450
    v["st_unsigned16_days"] = 65535 / (ls.GWH * 1000 / 365)
    v["e14_years_unsigned"] = (2 ** 32 - 1) / (ls.GWH * 1e6)
    v["e14_years_signed"] = (2 ** 31 - 1) / (ls.GWH * 1e6)
    v["e14_years_mwh"] = (2 ** 32 - 1) / (ls.GWH * 1e3)
    v["e15_ms"] = .5 * math.erfc(3 / 2) * 100
    v["e16_gb"] = 400 * 86400 * 20 * 5 / 1e9
    v["e16_min"] = v["e16_gb"] * 8e9 / 2e7 / 60
    v["e17_n"] = math.ceil(math.log(.05) / math.log(.98))
    v["e18_ring"] = (2 * 7) * U * U * 8760 * 3600
    v["e19_true"] = 58 * 0.5
    v["e19_line"] = (80 + 40) / 2 * .5
    v["c1_gap"] = 299 / 14_502
    v["c2_bypass"] = ls.bypass(7)[2]
    v["c2_bypass_t06"] = ls.bypass(6)[2]
    v["c2_bypass_other_max"] = max(ls.bypass(k)[2] for k in range(1, 13) if k != 6)
    v["c3_window"] = 10 / (365 * 86400 / 3600)
    return v


def main() -> None:
    text = "".join(f"{k}: {x:.6g}\n" for k, x in values().items())
    (EXPECTED / "exercises.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
