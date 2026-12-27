"""Chapter 38 - synthetic design registers of Plant P (teaching values
A-417 to A-424). Nothing here is a real project's record; the defects are
planted so the checks can find them. Ratings, cables and requirement
numbers follow chapters 9, 17, 23, 24, 25 and 26. The data of the first draft
are kept in sources_first.py.

DOCS        master document register (MDR) of 120 deliverables at the
            status date, week 40 of the detailed design
HISTORY     status changes of a few documents (two illegal ones planted)
REFS        cross-references between documents with the revision used
ONE_LINE, EQUIPMENT, CABLES, PROTECTION
            four registers that should agree on ratings and tags
REQ_ROWS    demands of tbl-ch17-register: design document, method, evidence
ICD         interface items of the PV inverter skid (inverter + unit
            transformer + MV switchgear)
ARROWS      from, to, quantity carried (change impact of C-017)
TQS         technical queries with days open
HANDOVER    handover package items with weight and share complete
"""
from __future__ import annotations

import numpy as np

from companion.ch38 import common  # noqa: F401  (puts plantp on the path)

STATUS_DATE_WEEK = 40
CREDIT = {"WIP": 0.10, "IFR": 0.30, "IFI": 0.30, "IFA": 0.60, "APP": 0.80,
          "IFC": 0.90, "ASB": 1.00, "SUP": 0.0}          # rules of credit (teaching)


def _docs(seed: int = 381):
    rng = np.random.default_rng(seed)
    mix = [("ELE", "DWG", 34), ("ELE", "CAL", 12), ("ELE", "LST", 8), ("ELE", "SPC", 6),
           ("CIV", "DWG", 18), ("CIV", "CAL", 6), ("MEC", "DWG", 6), ("CTL", "DWG", 10),
           ("CTL", "LST", 6), ("CTL", "SPC", 4), ("PRJ", "REG", 4), ("GEN", "PRO", 6)]
    docs, n = [], 0
    for dis, typ, count in mix:
        for k in range(count):
            n += 1
            planned_week = int(rng.integers(8, 60))
            hours = {"DWG": 60, "CAL": 80, "LST": 40, "SPC": 50, "REG": 30, "PRO": 30}[typ]
            hours = int(hours * rng.uniform(0.6, 1.6))
            # status at week 40 depends on how early it was planned
            if planned_week < 20:
                status = rng.choice(["IFC", "APP", "IFA"], p=[0.6, 0.2, 0.2])
            elif planned_week < 35:
                status = rng.choice(["IFA", "IFR", "IFC"], p=[0.4, 0.4, 0.2])
            elif planned_week < 45:
                status = rng.choice(["IFR", "WIP"], p=[0.5, 0.5])
            else:
                status = "WIP"
            rev = {"WIP": "A", "IFR": "A", "IFA": "B", "APP": "0", "IFC": "0"}[str(status)]
            docs.append(dict(id=f"PLP-{dis}-{typ}-{100 + k:04d}", title=f"{dis} {typ} {k + 1}",
                             rev=rev, status=str(status), planned_week=planned_week,
                             hours=hours, spent=int(hours * CREDIT[str(status)]
                                                    * rng.uniform(0.9, 1.5)),
                             owner="lead " + dis, asset="", approved_by=""))
    # planted defects (A-417)
    docs[3]["id"] = "PLP-ELX-DWG-0103"                  # unknown discipline
    docs[40]["id"] = "PLP-CIV-DWG-12"                   # short number
    docs[10]["rev"], docs[10]["status"] = "1", "IFR"     # number before approval
    docs[22]["rev"], docs[22]["status"] = "C", "IFC"     # letter after approval
    docs[55]["rev"], docs[55]["status"] = "B", "APP"
    for i in (5, 17, 29, 61, 77, 88, 95, 101, 116):
        docs[i]["owner"] = ""                           # metadata gaps
    for d in docs:                                      # approval for approved docs
        if d["status"] in ("APP", "IFC") and d["owner"]:
            d["approved_by"] = "checker " + d["id"][4:7]
        if d["id"][9:12] in ("DWG", "LST") and d["owner"]:
            d["asset"] = "=" + d["id"][4:7]
    docs[30]["approved_by"] = ""                        # approved without a checker
    return docs


DOCS = _docs()

HISTORY = {   # status changes; each ends at the status in DOCS (two illegal planted)
    "PLP-ELE-DWG-0104": ["WIP", "IFR", "IFA", "APP", "IFC"],
    "PLP-ELE-CAL-0101": ["WIP", "IFR", "IFC"],          # skipped the approval
    "PLP-ELE-DWG-0119": ["WIP", "IFR", "WIP", "IFR", "IFA", "APP"],
    "PLP-CTL-DWG-0104": ["WIP", "IFI", "IFC"],          # issued for information, then built
    "PLP-CIV-DWG-0104": ["WIP", "IFR", "IFA", "APP", "IFC"],
}

# current revision of the documents the cross-references point to
CURRENT = {"PLP-ELE-DWG-0005": "2", "PLP-ELE-LST-0004": "1", "PLP-ELE-LST-0005": "1",
           "PLP-ELE-CAL-0011": "1", "PLP-CTL-LST-0001": "2", "PLP-CIV-DWG-0101": "0",
           "PLP-ELE-SPC-0007": "1", "PLP-CTL-DWG-0001": "1"}
REFS = [  # (from, to, revision used)
    ("PLP-ELE-LST-0005", "PLP-ELE-DWG-0005", "2"),   # equipment list -> one-line
    ("PLP-ELE-CAL-0011", "PLP-ELE-DWG-0005", "1"),   # protection study used rev 1
    ("PLP-ELE-SPC-0007", "PLP-ELE-CAL-0011", "1"),
    ("PLP-CTL-LST-0001", "PLP-ELE-DWG-0005", "2"),
    ("PLP-CTL-DWG-0001", "PLP-CTL-LST-0001", "1"),   # network drawing used I/O list rev 1
    ("PLP-CIV-DWG-0101", "PLP-ELE-LST-0004", "1"),
    ("PLP-CIV-DWG-0101", "PLP-ELE-DWG-0009", "0"),   # points to a drawing not registered
]

# four registers that should agree (A-418); planted disagreements
ONE_LINE = {   # PLP-ELE-DWG-0005 rev 2 (after ch 26: incomers 1,600 A)
    "=T1-Q2": dict(a=1600, ka=25), "=T2-Q2": dict(a=1600, ka=25),
    "=WS1-Q1": dict(a=630, ka=25), "=PVF2-Q1": dict(a=630, ka=25),
    "=PVF2-3-T1": dict(mva=5.5, vector="Dyn11"), "=WS1-2-T1": dict(mva=5.5, vector="Dyn11"),
    "=PVF2-W1": dict(mm2=240, km=0.6),
}
EQUIPMENT = {   # PLP-ELE-LST-0005 rev 1
    "=T1-Q2": dict(a=1250, ka=25), "=T2-Q2": dict(a=1600, ka=25),
    "=WS1-Q1": dict(a=630, ka=25), "=PVF2-Q1": dict(a=630, ka=25),
    "=PVF2-3-T1": dict(mva=5.0, vector="Dyn11"), "=WS1-2-T1": dict(mva=5.5, vector="Dyn5"),
}
CABLES = {   # PLP-ELE-LST-0006 rev 1, length from the route survey
    "=PVF2-W1": dict(mm2=240, km=0.9),
}
PROTECTION = {   # PLP-ELE-SPC-0007 rev 1, CT ratios used in the settings
    "=WS1-Q1": dict(ct=600), "=PVF2-Q1": dict(ct=800),
}
CT_LIST = {   # CT ratios on the switchgear data sheets
    "=WS1-Q1": dict(ct=600), "=PVF2-Q1": dict(ct=600),
}

REQ_ROWS = [   # number, demand, design document, method, approved evidence in week 40
    ("001", "export at the POC shall not exceed 100 MW (quarter-hour mean)", "PLP-CTL-SPC-0001", "test", False),
    ("002", "yearly energy shall be at least 97 % of the agreed model", "PLP-GEN-CAL-0006", "analysis", False),
    ("003", "power factor 0.95 at 100 MW shall be reached both ways", "PLP-ELE-CAL-0014", "test", False),
    ("004a", "POC voltage shall stay in the operator's range", "PLP-ELE-CAL-0014", "test", False),
    ("004b", "voltage rise along the line shall be below 1.1 %", "PLP-ELE-CAL-0009", "analysis", True),
    ("005", "plant shall stay connected inside the ride-through curve", "PLP-ELE-REP-0011", "test", False),
    ("006a", "diesel shall feed 80 kW for 24 h", "PLP-ELE-CAL-0008", "demonstration", False),
    ("006b", "battery, if built, shall keep its temperature for 24 h", "PLP-ELE-CAL-0007", "demonstration", False),
    ("007a", "power shall reach the ordered value within 60 s", "PLP-CTL-SPC-0001", "test", False),
    ("007b", "order and response shall be recorded", "PLP-CTL-SPC-0003", "", False),
    ("008", "sold and bought energy shall be metered separately", "", "inspection", False),
    ("009a", "day-ahead forecast shall be sent by 12:00", "", "", False),
    ("009b", "forecast error shall be below persistence", "PLP-GEN-REP-0008", "analysis", False),
    ("010", "mean inverter repair time shall be below 24 h", "", "analysis", False),
    ("011a", "water taken shall not exceed the permit", "PLP-CIV-REP-0002", "inspection", False),
    ("011b", "water shall be metered every month", "", "", False),
    ("012", "noise at the camp shall not exceed the permit", "PLP-GEN-REP-0011", "test", False),
]

# interface items of the PV inverter skid (A-419): field, item, owner (A inverter
# maker, B contractor), agreed value, what is missing for signature
ICD = [
    ("mechanical", "skid size and bolt pattern", "A", "6.1 x 2.4 m, 8 x M24", ""),
    ("mechanical", "33 kV cable entry from below", "B", "one circuit, section of the circuit list rev 2", ""),
    ("electrical", "inverter rating at 600 V", "A", "5.5 MVA, 5292 A, 9 cables a phase", "temperature and altitude"),
    ("electrical", "block transformer rating", "B", "5.5 MVA at 45 C, 1200 m, sun (draft)", "signature of C-017"),
    ("electrical", "fault current at the 33 kV switch", "B", "13.5 kA provisional", "owner: may the bus section be closed?"),
    ("protection", "boundary: inverter, LV breaker, 33 kV switch", "B", "drawing of the boundary", ""),
    ("thermal", "heat to be carried away", "A", "83.8 kW, own estimate", "maker's figure"),
    ("thermal", "free distance at air inlet and outlet", "A", "1.5 m", ""),
    ("controls", "points and commands", "A", "point list rev 2", ""),
    ("controls", "common time", "B", "plant clock over the data network", ""),
    ("civil", "foundation load and drainage", "B", "28 t, fall 1 %", ""),
    ("grid", "ride-through and reactive power", "A", "", "maker's written limit"),
]

# change impact of C-017 (A-420): from, to, which quantity the arrow carries.
# The walk starts at the source of truth of the changed value.
ROOT = "block transformer specification"
ARROWS = [
    (ROOT, "one-line diagram", "rating with its condition, vector group"),
    (ROOT, "equipment list", "rating with its condition"),
    (ROOT, "transformer data sheet", "losses, impedance, mass, size"),
    (ROOT, "interface document", "rating, mass, size on the skid"),
    (ROOT, "purchase request", "text of the site clause"),
    ("equipment list", "LV cable schedule", "terminal current and position"),
    ("transformer data sheet", "protection study", "impedance, inrush current"),
    ("transformer data sheet", "losses calculation", "no-load and load loss"),
    ("one-line diagram", "protection study", "circuits and ratings"),
    ("one-line diagram", "SCADA point list", "tags, limits for alarms"),
    ("interface document", "skid foundation drawing", "mass, bolt pattern"),
    ("protection study", "relay settings file", "settings"),
    ("relay settings file", "FAT procedure", "values to be tested"),
    ("SCADA point list", "HMI displays", "tags, scales"),
    ("SCADA point list", "FAT procedure", "points to be tested"),
    ("skid foundation drawing", "civil bill of quantities", "concrete volume"),
    ("LV cable schedule", "cable pulling plan", "number, length"),
]
LOOK_H = 1                       # hours to open a document and answer in writing
CORRECT_H = {ROOT: 4, "one-line diagram": 6, "equipment list": 4, "transformer data sheet": 6,
             "interface document": 3, "purchase request": 3, "LV cable schedule": 7,
             "protection study": 24, "losses calculation": 6, "SCADA point list": 4,
             "skid foundation drawing": 16, "relay settings file": 8, "FAT procedure": 6,
             "HMI displays": 4, "civil bill of quantities": 6, "cable pulling plan": 4}
# signed "no effect": the inverter sets the current (5292 A), not the transformer
NO_EFFECT = {"LV cable schedule"}


def _tqs(seed: int = 382):
    rng = np.random.default_rng(seed)
    return [int(x) for x in np.round(rng.gamma(1.6, 9.0, 42))]


TQS = _tqs()

HANDOVER = {   # item -> (weight, share complete, critical?) (A-421)
    "as-built drawings": (3, 0.92, True),
    "asset register attributes": (3, 0.85, True),
    "O&M manuals": (2, 0.70, False),
    "test and commissioning records": (3, 1.00, True),
    "spare parts lists": (1, 0.60, False),
    "software and settings backups": (2, 0.95, True),
    "warranties and certificates": (1, 0.80, False),
}
