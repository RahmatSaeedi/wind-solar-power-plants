"""Chapter 50, integrated Plant P examples: three numbers by hand, the
operational-acceptance verdict of block =PVF1-3 and the basis D-054.

Run from the project root:   python -m companion.ch50.integrated
Writes companion/ch50/expected/int_*.txt.
"""
from __future__ import annotations

from companion.ch50 import sources as src
from companion.ch50.common import emit
from plantp import commissioning as cm
from plantp import performance, protection


def by_hand() -> dict:
    c = src.STRING_COND
    voc, isc = cm.string_expected(c["n"], c["g"], c["t_cell"])
    t = protection.trip_time(5.0, 1.0, 0.10)
    used = [(h, e) for _, h, e, a in src.PR_DAYS if a >= 0.95]
    pr = performance.performance_ratio(sum(e for _, e in used) * 1000, src.PR_DC_KWP,
                                       sum(h for h, _ in used))
    lines = ["three numbers by hand, checked by the scripts",
             f"  one module short of 26 at {voc:,.0f} V: {voc / 26:.1f} V less, "
             f"{voc * 25 / 26:,.0f} V",
             f"  WS1 relay at 5 x pickup, TMS 0.10: 0.10 x 0.14 / (5^0.02 - 1) = {t:.2f} s",
             f"  PR of 9 days: {sum(e for _, e in used):,.0f} / (60 x "
             f"{sum(h for h, _ in used):.1f}) = {pr:.3f}"]
    emit("int_hand", lines)
    return dict(voc=voc, t=t, pr=pr)


def acceptance() -> dict:
    criteria = {
        "all A punch items closed": False,
        "B punch items with owner and date": True,
        "every requirement traced to a passed test or an accepted deviation": False,
        "PR test met (measured value, contract rule)": True,
        "auxiliary chains passed (transfer, autonomy, shedding, interlocks)": False,
        "fire cause-and-effect fully proven": False,
        "handover data imported without defects": False,
        "operators and authorised persons assessed": False,
        "emergency roles, contacts and drills complete": False,
        "spares received": False,
    }
    met = sum(criteria.values())
    lines = ["operational acceptance of Plant P (criteria of the contract, teaching)"]
    lines += [f"  [{'x' if v else ' '}] {k}" for k, v in criteria.items()]
    lines += [f"  {met} of {len(criteria)} met: the plant runs and exports in its",
              "  tests, but it is not handed over - each open criterion has",
              "  its record in this chapter, an owner and a date; handover",
              "  with a list of exceptions is a decision the owner signs,",
              "  not a default"]
    emit("int_accept", lines)
    return dict(met=met, total=len(criteria))


def basis() -> None:
    lines = [
        "D-054 commissioning, acceptance and handover basis",
        "  1 the authorised person of each boundary allows energising, by",
        "    permit, when every prerequisite is done; the person in charge",
        "    of the test writes the condition for stepping back first",
        "  2 the owner's engineer approves expected value and band before",
        "    the test, from the approved document; instruments in date",
        "  3 the protection engineer compares settings read from the relay",
        "    with the approved sheet, and reads differential current at a",
        "    load that would show a reversed current transformer",
        "  4 the protection engineer signs phasing; only then may the",
        "    authorised person close the coupler; nobody parallels the two",
        "    main transformers",
        "  5 the quality lead surveys joints at two thirds load or more; a",
        "    joint may fail below that load but may not pass",
        "  6 the grid-study engineer signs the reactive prediction for the",
        "    day before the test, and after the two 6 Mvar banks reads the",
        "    1.045 pu target back from the tap changer",
        "  7 the control engineer tests the POC power scale at three points",
        "    end to end, and a wrong value together with a lost link",
        "  8 the owner's contract manager writes the temperature rule, the",
        "    left-out days and the uncertainty rule before signing",
        "  9 the qualified fire firm tests each pair, detector to receiver,",
        "    without discharge; the authority having jurisdiction accepts",
        "  10 the operations manager confirms night drill, roles, numbers,",
        "     an authorised person per boundary and shift, and a restore",
        "  11 98 % means ready for review; the owner's representative signs",
        "     acceptance with name, date and the list of exceptions",
        "  12 if the battery is built, the owner's battery engineer signs",
        "     each cell's voltage change since the factory before the first",
        "     charge; until approval its two feeders have no cable",
        "  13 the owner's engineer confirms the class of each finding; no",
        "     class A finding is accepted as an exception",
        "  14 the operations manager reports telemetry availability each",
        "     month and checks warranty start dates on acceptance day",
        "  open: approved procedures, the grid operator's acceptance tests",
        "  and witness plan, the tap changer's manuals (U-131), and the",
        "  grid operator's answer to DEV-11",
    ]
    emit("int_basis", lines)


if __name__ == "__main__":
    by_hand()
    acceptance()
    basis()
