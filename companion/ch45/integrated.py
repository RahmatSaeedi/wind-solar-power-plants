"""Chapter 45 - three integrated Plant P examples: usable energy, C-rate,
round-trip efficiency and degradation of the S1 battery by hand; the
acceptance of one container's evidence; and the battery manufacturing and
evidence basis D-049.

Run from the project root:   python -m companion.ch45.integrated
Writes companion/ch45/expected/int_*.txt.
"""
from __future__ import annotations

from companion.ch45 import sources as src
from companion.ch45.common import emit
from plantp import storage as st

C, B = src.CELL, src.BUILD


# [start: hand]
def by_hand(window=(0.10, 0.90), rt_ac: float = 0.86, fade: float = 0.02,
            years=(0, 10, 20)) -> dict:
    n = B["s_module"] * B["m_rack"] * B["r_container"] * B["containers"]
    e_nom = n * C["q_ah"] * C["v_nom"] / 1e6                 # MWh
    usable = e_nom * (window[1] - window[0])
    p_mw = B["pcs"] * B["pcs_mw"]
    c_rate = p_mw / e_nom
    e_out = usable * rt_ac ** 0.5                            # discharge side
    # [end: hand]
    lines = ["the S1 battery by hand (ch 19 build, teaching values)",
             f"  {n:,} cells x {C['q_ah']:.0f} Ah x {C['v_nom']} V = "
             f"{e_nom:.2f} MWh nominal",
             f"  window {window[0]:.0%}-{window[1]:.0%}: {usable:.2f} MWh usable "
             "at the cells",
             f"  {p_mw:.0f} MW of PCS: C-rate {c_rate:.2f} on the nominal energy",
             f"  round trip {rt_ac:.0%} at AC: about {e_out:.1f} MWh delivered "
             "from a full window",
             f"  fade {fade:.0%} a year (linear, teaching):",
             "  year   health   usable MWh"]
    out = {}
    for y in years:
        h = 1 - fade * y
        out[y] = usable * h
        lines.append(f"  {y:4d}   {h:6.0%}   {usable * h:10.2f}")
    lines += ["  check: 40 MWh nominal at 20 MW is a two-hour battery, and",
              "  the window keeps a fifth of it unused; the linear fade is a",
              "  teaching line - ch 19 restores the usable energy by",
              "  augmentation in years 8 and 13 (D-023)"]
    emit("int_hand", lines)
    _ = st
    return dict(n=n, e_nom=e_nom, usable=usable, c_rate=c_rate, out=out)


def acceptance() -> dict:
    from companion.ch45 import examples_b as eb
    from companion.ch45 import lab_d
    g = eb.grading()
    w = eb.welds()
    b = eb.bms()
    soc = lab_d.soc_day()
    lines = ["evidence for container C5 before it ships, summarised",
             f"  cell lot L4506: {len(g['f_k'])} leakers removed at a 14-day rest "
             "(file read);",
             "    lot L4507's file accepted without reading its rest time -",
             "    the trail of lab D starts here",
             f"  module welds: {len(w['bad'])} cold welds in one module - rework "
             "and re-measure",
             f"  BMS configuration: {', '.join(b['bad'])} above the cell limit -",
             "    correct it, record the new fingerprint",
             f"  SOC simulator v1 (training model): invariant error {soc['err']:.0e}"
             " Ah",
             "  missing: OCV spread after a rest at site acceptance - added",
             "  decision: C5 ships after the weld rework and the BMS fix;",
             "  the site test plan gains the OCV check; the cell maker's rest",
             "  time becomes a contract item with its record"]
    emit("int_accept", lines)
    return dict(bad_bms=b["bad"], welds=len(w["bad"]))


def basis() -> None:
    """D-049 as printed in chapter 45, section sec-ch45-data (chapter 59 prints
    this file): every line at most 78 characters."""
    lines = ["D-049 battery manufacture and evidence basis (alternative plan S1)",
             "  1 cell maker: a file with each lot - for every cell its number,",
             "    factory, capacity, resistance, two voltages, temperature and",
             "    days of rest; the integrator checks it before use",
             "  2 cell maker: seven days of rest at 30 % charge; lot median at",
             "    most 0.21 mV a day, a cell at most 3.5 robust distances above",
             "    its lot; a shorter test needs the owner's written consent",
             "  3 integrator: keeps the cells of a lot together, lists the cell",
             "    numbers of each module, records the resistance of every weld",
             "  4 integrator: reads the settings of all 96 racks at the factory",
             "    and at site; the trip lies below the cell limit by sensor",
             "    error, heating while reacting and the farthest cell",
             "  5 integrator: records every cell voltage at the end of the",
             "    factory test and compares it again before the first charge",
             "  6 one named person for each day of waiting; nobody charges a",
             "    cell below its lowest state of charge without the cell",
             "    maker's written permission",
             "  7 operator: reads the balancing log every month; the battery",
             "    rests at the floor or top of the window once a week, and three",
             "    points are kept for the error in between; 0.4 more a day later",
             "  8 owner's representative: accepts a certificate only for the",
             "    same cell, factory and level; a second factory is a change",
             "  9 operator: keeps a suspect rack isolated; only the owner's",
             "    representative releases it, after the cell maker's letter",
             " 10 owner: owns data and records to the end of life; the contract",
             "    names who takes the battery back",
             "  open: the maker's data for this cell and factory (U-126)"]
    assert max(map(len, lines)) <= 78
    emit("int_basis", lines)


if __name__ == "__main__":
    by_hand()
    acceptance()
    basis()
