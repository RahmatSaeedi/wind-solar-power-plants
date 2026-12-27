"""Chapter 51, integrated Plant P examples: three numbers by hand, the
first-year operating review and the operating basis D-055.

Run from the project root:   python -m companion.ch51.integrated
Writes companion/ch51/expected/int_*.txt.
"""
from __future__ import annotations

from companion.ch20 import sources as s20
from companion.ch51 import sources as src
from companion.ch51.common import emit
from plantp import operations


def by_hand() -> dict:
    """First edition only: the rewrite takes the battery time (4.3 h) from
    chapter 34, see lessons.py. Not printed in the new chapter."""
    eta = s20.LIMITS["eta"]
    floor = s20.LIMITS["e_min"] + 5.0 / eta
    room = (s20.LIMITS["e_max"] - 30.0) / eta
    a = src.AUX_OP
    hours = operations.autonomy_h(a["battery_kwh"], a["load_kw"])
    lines = ["three numbers by hand, checked by the scripts",
             f"  service floor: 4 + 5 / {eta:.3f} = {floor:.1f} MWh",
             f"  room to charge at 30 MWh: (36 - 30) / {eta:.3f} = {room:.1f} MWh",
             f"  station battery: 44 x 0.8 / 4.6 = {hours:.1f} h"]
    emit("int_hand", lines)
    return dict(floor=floor, room=room, hours=hours)


def review() -> dict:
    """First edition only: the rewrite prints no year review."""
    items = {
        "roles covered on every shift": False,
        "handovers complete": False,
        "procedures reviewed within a year": False,
        "events reported within a day": False,
        "settlement data validated before submission": True,
        "service availability at its target": False,
        "fire tests within their intervals": False,
        "water within 10 % of the model, causes known": False,
        "line patrols and clearances in date": False,
        "commitments on time": False,
        "asset register matching SCADA": False,
        "exercises done as planned": False,
    }
    ok = sum(items.values())
    lines = ["first-year operating review: does the operation run on its records?"]
    lines += [f"  [{'x' if v else ' '}] {k}" for k, v in items.items()]
    lines += [f"  {ok} of {len(items)}: the plant ran and exported all year; the",
              "  records that prove how it was run lag behind it - each open",
              "  line has its lesson in this chapter, an owner and a date",
              "  for the second year"]
    emit("int_review", lines)
    return dict(ok=ok, total=len(items))


def basis() -> None:
    """D-055 as printed in chapter 51, section sec-ch51-data (chapter 59 prints
    this file): every line at most 78 characters."""
    lines = ["D-055 operating basis (paper rehearsal; the plant is not built yet)",
             "  1 plant manager: checks each role on each shift with the end date of",
             "    its certificate; limits nights in a row and hours a week; a shift",
             "    without an authorised person has a named one on call with boundary",
             "    and arrival time, and nothing is reclosed until then",
             "  2 shift lead: stays responsible until the next lead signs; handover",
             "    by eight questions, and 'none' is written down",
             "  3 shift lead: reads the limit register each morning; a limit without",
             "    source or end stays until the owner's engineer finds its owner",
             "  4 operator: reads each instruction back digit by digit; carries out",
             "    a reduction at the POC and at the time the instruction names; a cap",
             "    ends only with a message from the network control centre",
             "  5 programme lead: sends the programme with its forecast version and",
             "    corrects it when the error leaves its normal band; the fallback",
             "    programme is written in advance",
             "  6 plan S1 only: the shift lead looks at the next day before filling",
             "    the battery; the service floor comes before sales; the operator",
             "    reads the balancing log monthly and corrects the charge count",
             "    weekly at the top or bottom of the window",
             "  7 shift lead: shelving plus repair time stays below the time to harm;",
             "    five groups are never shelved by anyone: fire; personal safety;",
             "    protection; station DC and trip circuits; transformer gas and heat",
             "  8 operator: does not repair and never calls a circuit dead; that is",
             "    for the authorised person; nobody re-energises after a trip of",
             "    unknown cause, not even once; restoration begins with permission",
             "    from the network control centre",
             "  9 performance analyst: sums lost energy with its sign each week and",
             "    writes the error of the sum, unexplained energy and missing data",
             " 10 owner's representative: signs claims and invoice objections, with",
             "    their error and evidence",
             " 11 safety lead: night drill, numbers tried within 90 days and two",
             "    separate roads; until then no night work in a nacelle without the",
             "    rescue and medical team on site",
             " 12 maintenance lead: closes a work order only with the asset, the",
             "    failure code and the test result",
             " 13 grid-study engineer: writes the tap-changer target and the reactive",
             "    power answer; 1.04 pu until both banks are in service; the operator",
             "    changes neither",
             " 14 shift lead: after a lost link holds the cap until a new message and",
             "    takes the programme to its fallback after one hour",
             " 15 meter lead: reads a missing interval first from the meter's memory;",
             "    nobody counts missing data as zero",
             " 16 water lead: decides each wash by its value, the month's permit and",
             "    the level of the well",
             " 17 maintenance lead: renews the list of jobs ready for a cap weekly",
             "  open: procedures, network instructions, contract rules (U-132);",
             "    noise survey; night drill; reactive power answer"]
    assert max(map(len, lines)) <= 78
    emit("int_basis", lines)


if __name__ == "__main__":
    by_hand()
    review()
    basis()
