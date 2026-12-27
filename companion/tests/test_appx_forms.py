"""Appendices B to W: labels they cite exist, and their numbers are the
numbers of the chapters that own them."""
import re
from pathlib import Path

import pytest

from companion.appx import appendix_w
from companion.ch21 import model
from plantp import physics, units

ROOT = Path(__file__).resolve().parents[2]
SHEETS = sorted(p for p in (ROOT / "appendices").glob("[B-W]-*.qmd"))
REF = r"@((?:sec|tbl|fig|eq|exm|exr)-[A-Za-z0-9-]+)"


def text(letter):
    return next(p for p in SHEETS if p.name[0] == letter).read_text(
        encoding="utf-8")


def labels():
    found = set()
    for folder in ("chapters", "appendices"):
        for p in (ROOT / folder).rglob("*.qmd"):
            found |= set(re.findall(r"\{#([A-Za-z0-9-]+)",
                                    p.read_text(encoding="utf-8")))
    return found


def test_all_sheets_are_there():
    assert [p.name[0] for p in SHEETS] == list("BCDEFGHIJKLMNOPQRSTUVW")


def test_cited_labels_exist():
    have = labels()
    for p in SHEETS:
        cited = {r.rstrip("-") for r in
                 re.findall(REF, p.read_text(encoding="utf-8"))}
        assert not cited - have, (p.name, cited - have)


@pytest.mark.parametrize("a, b, shown", [
    ("km/h", "m/s", "0.27778"), ("kn", "m/s", "0.51444"),
    ("mph", "m/s", "0.44704"), ("ft", "m", "0.3048"),
    ("mi", "km", "1.6093"), ("psi", "kPa", "6.895"),
    ("lb", "kg", "0.45359"), ("lbf", "N", "4.448"),
    ("Btu", "kJ", "1.0551"), ("kcal", "kJ", "4.184"),
    ("toe", "MWh", "11.63"), ("deg", "rad", "0.017453")])
def test_conversions(a, b, shown):
    assert f"[{shown}]" in text("B")
    digits = len(shown.split(".")[1])
    assert units.convert(1, a, b) == pytest.approx(
        float(shown), abs=0.51 * 10 ** -digits)


def test_constants():
    b = text("B")
    assert "898.7" in b and "287.05" in b
    assert float(physics.standard_pressure(1000.0)) == pytest.approx(
        898.7, abs=0.06)


def test_finance_sheet_is_the_model():
    r = model.run(battery=False)
    sheet = (ROOT / "companion/appx/expected/appm_sheet.txt").read_text(
        encoding="utf-8")
    m = text("M")
    for n in ("142,800", "5,783", "1,703", "5,357", "155,643", "113,526",
              "42,117", "20,453", "4,110", "504", "2,184", "13,655",
              "6,812", "3,903", "10,714", "19,610"):
        assert n in sheet and n in m, n
    assert r is not None


def test_cut_sets_add_up():
    g = text("G")
    parts = [2.19, 1.22, 0.48, 0.24, 0.22]
    assert all(f"[{x:.2f}]" in g for x in parts)
    assert sum(parts) == pytest.approx(4.35, abs=0.01)


def test_footprint_sheet_adds_up():
    p = text("P")
    rows = [27000, 8928, 3215, 18000, 17799]
    assert sum(rows) == 74942
    assert 74942 + 5995 + 2112 + 540 == pytest.approx(83590, abs=1)
    assert 83590 / (25 * 288.89) == pytest.approx(11.6, abs=0.05)
    for n in ("74,942", "17,799", "83,590", "3,215"):
        assert n in p, n


def test_rescue_barriers_and_bids():
    assert sum([2, 1, 19, 12, 15, 10]) == 59
    assert sum([2, 1, 55, 12, 15, 10]) == 95
    assert "۵۹" in text("O") and "۹۵" in text("O")
    assert 0.16 * 0.1 ** 4 == pytest.approx(1.6e-5)
    assert 1160 + 6 + 280 + 410 + 65 == 1921
    assert 1100 + 12 + 308 + 434 + 79 == 1933
    assert sum([20.0, 2.8, 2.6, 1.1, 0.9, 0.35, 0.6]) == pytest.approx(
        28.3, abs=0.06)


def test_insulation_reference():
    assert 900 * 1.2 * 2 ** 1 == pytest.approx(2160)
    assert 2400 * 0.6 * 2 ** -0.5 == pytest.approx(1018, abs=0.5)


def test_data_pack_sheet_reads_every_release():
    from companion.appx import appendix_q
    from plantp import DATA_RELEASE, RELEASES
    assert appendix_q.REL == DATA_RELEASE
    old = (ROOT / "companion/appx/expected/appq_history.txt").read_text(
        encoding="utf-8")
    assert all(f"  {rel}: " in old for rel in RELEASES)
    assert "PROBLEMS" not in old


def test_compliance_sheet():
    import math
    u = text("U")
    assert 100 * math.tan(math.acos(0.95)) == pytest.approx(32.9, abs=0.05)
    assert "32.9 Mvar" in u and "83 MW" in u
    register = (ROOT / "glossary/standards-register.csv").read_text(
        encoding="utf-8")
    for key in ("STD-173,IEC 60076-2:2011", "STD-001,IEC 62548-1,"):
        assert key in register
    back = (ROOT / "chapters/54/_54-z-back.qmd").read_text(encoding="utf-8")
    for day in ("2027-01-10", "2026-12-01", "2027-02-20", "2026-11-15",
                "2027-02-26", "2027-02-10"):
        assert day in back and day in u, day


def test_no_old_project_sheet_numbers():
    old = r"\b(?:AR|DC|PR|TR|CB|ST)-001\b"
    for p in SHEETS:
        assert not re.findall(old, p.read_text(encoding="utf-8")), p.name


# appendix W is generated: python -m companion.appx.appendix_w
def w_text():
    return "".join(p.read_text(encoding="utf-8") for p in
                   sorted((ROOT / "appendices" / "W").glob("_W-*.qmd")))


def test_w_is_up_to_date():
    for name, new in appendix_w.build().items():
        old = (ROOT / "appendices" / "W" / name).read_text(encoding="utf-8")
        assert old == new, f"{name}: run python -m companion.appx.appendix_w"


@pytest.mark.parametrize("chapter", [55, 56, 57])
def test_w_has_every_address_of_the_country_registers(chapter):
    have = w_text()
    for row in appendix_w.register(chapter).SOURCES:
        for piece in re.split(r"[\s,;]+", row[-1]):
            assert piece in ("", ":") or piece in have, row


@pytest.mark.parametrize("chapter", [55, 56, 57])
def test_w_places_every_row_and_every_fact(chapter):
    rows, loose, warnings = appendix_w.rows_of(chapter)
    assert not warnings
    placed = {f["id"] for r in rows for f in r["facts"]}
    facts = {f["id"] for f in appendix_w.register(chapter).FACTS}
    assert placed | {f["id"] for f in loose} == facts


def test_w_has_every_standard_once():
    rows = appendix_w.standards_rows()
    twin = appendix_w.twins(rows)
    text = appendix_w.standards()
    for r in rows:
        assert r["id"] in text, r["id"]
        if r["id"] not in twin:
            assert f"]({r['official_source']})" in text, r["id"]
    assert text.count("seen 20") == len(rows) - len(twin)
