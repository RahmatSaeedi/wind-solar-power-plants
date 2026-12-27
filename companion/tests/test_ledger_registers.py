"""The registers of data-pack release 1.2.0: complete, and in step with the chapters.

Source files: companion/plantp_data/ledger/*.txt. After an edit there run
    python companion/plantp_data/generate_release.py --release 1.2.0
The tests find an assumption, unknown or decision number that a chapter uses and the
register lacks, and the reverse.
"""
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from plantp import datapack

REL = "1.2.0"
ROOT = Path(__file__).resolve().parents[2]
SIZE = {"A": 575, "U": 140, "D": 63}
TO = "\u062a\u0627"                                   # the Persian word for "to" in a range


def table(kind):
    return {"A": lambda: datapack.load_assumptions(REL), "U": datapack.load_unknowns,
            "D": datapack.load_decisions}[kind]()


def chapter_files():
    """The chapter files and every file they include (an unused old draft is not read)."""
    out = []
    for top in sorted((ROOT / "chapters").glob("[0-9][0-9]-*.qmd")):
        text = top.read_text(encoding="utf-8")
        out.append(top)
        for name in re.findall(r"\{\{<\s*include\s+(\S+?)\s*>\}\}", text):
            out.append(ROOT / name[1:] if name.startswith("/") else top.parent / name)
    return out


def used(kind):
    """Numbers named in the chapters, ranges such as A-144 to A-146 filled in."""
    found = {}
    for path in chapter_files():
        chapter = int(re.search(r"chapters[\\/](\d\d)", str(path))[1])
        text = path.read_text(encoding="utf-8").replace("{.ltr}", "")
        text = re.sub(r"[\[\]]", "", text)
        for m in re.finditer(rf"(?<![\w-]){kind}-(\d{{3}})(?!\d)"
                             rf"(?:\s*(?:{TO}|\.\.|\u2013)\s*{kind}-(\d{{3}})(?!\d))?", text):
            for k in range(int(m[1]), int(m[2] or m[1]) + 1):
                found.setdefault(k, set()).add(chapter)
    return found


def test_release_is_intact_and_regenerates():
    assert datapack.verify(REL) == []
    run = subprocess.run([sys.executable, str(ROOT / "companion/plantp_data/generate_release.py"),
                          "--release", REL, "--check"], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout


@pytest.mark.parametrize("release", ["1.0.0", "1.1.0"])
def test_older_releases_are_untouched(release):
    assert datapack.verify(release) == []


def test_only_texts_and_ledger_differ_from_1_1_0():
    old = datapack.load_manifest("1.1.0")["files"]
    new = datapack.load_manifest(REL)["files"]
    assert set(new) - set(old) == {"unknowns.csv", "decisions.csv"}
    assert {f for f in old if old[f]["sha256"] != new[f]["sha256"]} == {
        "CHANGELOG.md", "README.md", "assumptions.csv", "data_dictionary.csv",
        "expected_results.json"}


@pytest.mark.parametrize("kind", "AUD")
def test_numbers_run_without_a_gap(kind):
    assert list(table(kind).index) == [f"{kind}-{k:03d}" for k in range(1, SIZE[kind] + 1)]


@pytest.mark.parametrize("kind", "AUD")
def test_register_and_chapters_name_the_same_numbers(kind):
    frame, names = table(kind), used(kind)
    missing = {f"{kind}-{k:03d}": sorted(c) for k, c in names.items()
               if f"{kind}-{k:03d}" not in frame.index}
    assert missing == {}
    unused = {i for i in frame.index if int(i[2:]) not in names
              and frame.loc[i, "state"] != "withdrawn"}
    assert unused == set()


def test_owner_chapter_uses_its_number():
    for kind in "AUD":
        names = used(kind)
        frame = table(kind)
        final = frame[frame["state"] != "withdrawn"]
        wrong = [i for i, ch in final["introduced_in"].items()
                 if int(ch[2:]) not in names[int(i[2:])]]
        assert wrong == [], kind


def test_every_row_is_filled():
    a = pd.read_csv(datapack.release_dir(REL) / "assumptions.csv", keep_default_na=False)
    for column in ("quantity", "value", "unit", "status", "source", "introduced_in",
                   "state", "replaced_by"):
        assert (a[column] != "").all(), column
    assert set(a["status"]) <= {"assumed", "synthetic", "measured", "vendor", "verified"}
    assert set(a["state"]) <= {"current", "superseded", "withdrawn"}
    assert (a.loc[a["state"] == "withdrawn", "history"] != "").all()
    assert list(a.columns[:8]) == list(pd.read_csv(
        datapack.release_dir("1.1.0") / "assumptions.csv", nrows=0).columns)


def test_changed_values_name_the_old_one():
    old = datapack.load_assumptions("1.1.0")
    new = pd.read_csv(datapack.release_dir(REL) / "assumptions.csv",
                      keep_default_na=False).set_index("id")
    changed = [i for i in old.index if str(old.loc[i, "value"]) != new.loc[i, "value"]]
    assert changed and all(new.loc[i, "history"] for i in changed)


@pytest.mark.parametrize("key, text", [
    ("A-032", "0.116"), ("A-100", "512"), ("A-102", "2 x 63"), ("A-107", "5.5"),
    ("A-111", "0.975"), ("A-128", "0.8"), ("A-130", "0.10"), ("A-155", "in phase"),
    ("A-253", "2.0 percent"), ("A-278", "0.83"), ("A-285", "900"), ("A-296", "6.1 x 2.4"),
    ("A-305", "140"), ("A-311", "7.06"), ("A-330", "1 percent"), ("A-384", "45 km2")])
def test_corrected_rows(key, text):
    row = datapack.load_assumptions(REL).loc[key]
    assert text in f"{row['value']} {row['unit']} {row['note']}"


def test_texts_are_neutral():
    for name in ("README.md", "CHANGELOG.md", "assumptions.csv", "unknowns.csv",
                 "decisions.csv", "manifest.json"):
        text = (datapack.release_dir(REL) / name).read_text(encoding="utf-8").lower()
        for word in ("licence", "license", "copyright", "@", "http"):
            assert word not in text.replace("licensed volume", ""), (name, word)


def test_older_release_has_no_registers():
    with pytest.raises(FileNotFoundError):
        datapack.load_unknowns("1.1.0")
