"""Chapter 49, integrated Plant P examples: three numbers by hand, the
readiness gate of the next package and the construction basis D-053.

Run from the project root:   python -m companion.ch49.integrated
Writes companion/ch49/expected/int_*.txt.
"""
from __future__ import annotations

from companion.ch49 import sources as src
from companion.ch49.common import emit
from plantp import construction as con
from companion.ch29 import sources as s29


def by_hand() -> dict:
    d = s29.DEMAND
    prog = con.rules_of_credit(src.CREDIT, {"received and inspected": 1.0, "mounted": 0.8,
                                            "clamps torqued": 0.6, "serial captured": 0.55,
                                            "inspected": 0.3})
    t12 = src.SITE_TEAM["mobilise_min"] + src.FRONTS["T12 erection"] / src.SITE_TEAM[
        "road_kmh"] * 60
    dust = d["dust_l_m2_day"] * d["road_area_m2"] / 1000 * d["dust_days"] / 18
    lines = ["three numbers by hand, checked by the scripts",
             f"  progress: 0.05x1 + 0.55x0.8 + 0.15x0.6 + 0.05x0.55 + 0.20x0.3 = {prog:.3f}",
             f"  response to T12: 6 + 9.4 / 25 x 60 = {t12:.1f} min",
             f"  dust water a month: 1.5 L/m2 x 168,000 m2 x 300 / 18 days = {dust:,.0f} m3"]
    emit("int_hand", lines)
    return dict(prog=prog, t12=t12, dust=dust)


def gate(package: str = "WP14 MV terminations") -> dict:
    checks = {
        "approved method statement": src.METHODS["MV terminations"][1] == "approved",
        "drawings issued for construction": all(s == "IFC" for _, _, s in
                                                src.DRAWINGS[package]),
        "competent crew (certificates in date)": all(
            u is None or u >= src.TODAY for _, _, u in src.ROSTER["jointer"]),
        "permits and approvals for the front": True,
        "predecessors released (station set, backfill)": True,
        "response time to the front within target": src.SITE_TEAM["mobilise_min"]
        + src.FRONTS["PV block PVF1-3"] / src.SITE_TEAM["road_kmh"] * 60
        <= src.SITE_TEAM["target_min"],
    }
    lines = [f"readiness gate before issuing {package}"]
    lines += [f"  [{'x' if v else ' '}] {k}" for k, v in checks.items()]
    n = sum(checks.values())
    lines += [f"  {n} of {len(checks)}: not issued - three readiness items fail",
              "  together (method, drawing, jointer); the package is a",
              "  bundle of its prerequisites, and a crew sent without them",
              "  works on what is not ready"]
    emit("int_gate", lines)
    return checks


def basis() -> None:
    lines = ["D-053 construction and installation basis",
             "  1 the front supervisor signs and starts a package when all six",
             "    conditions are ready: method and permit, drawing, materials,",
             "    work front, people, inspector; the permit owner counts the",
             "    request date with the long review time",
             "  2 the planner names the limiting crew each month, works block by",
             "    block and compares each delivery with the earliest and latest",
             "    day it is needed; before any crew is added, counts the real",
             "    days of the limiting crew and asks the date the substation",
             "    can take power",
             "  3 the named inspector records route, length, depth, post length",
             "    cut and joints before covering; the engineer of that trade",
             "    decides on a shortfall; the responsible electrical engineer",
             "    writes the bond limit for the real circuit with its parallel",
             "    paths",
             "  4 the contract manager fixes the credit weights before the",
             "    start; the planner reports the finish date from the limiting",
             "    crew; a week gained has a value only until the day the plant",
             "    can send power",
             "  5 the construction lead hands over a system with complete",
             "    sheets, no open class A item and its supplying systems ready;",
             "    the commissioning lead signs",
             "  6 the survey lead matches devices with the design register by",
             "    tag, serial and position (2 m); a mismatch is visited",
             "  7 the safety lead confirms the medical route, two tested ways to",
             "    call and the list of names before a front starts; the fire",
             "    protection lead writes an owner, a substitute and an end date",
             "    for each impairment",
             "  8 the water lead compares water paid for, arrived and used each",
             "    month; the social lead reports the share still needed",
             "  open: the contractor's method statements, permits and",
             "    approved plans (U-130)"]
    emit("int_basis", lines)


if __name__ == "__main__":
    by_hand()
    gate()
    basis()
