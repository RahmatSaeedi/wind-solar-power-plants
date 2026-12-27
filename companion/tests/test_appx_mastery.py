"""Appendix X: the numbers printed in every mastery test are the numbers of its
program, and every label the tests cite exists."""
import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "appendices" / "X"
PARTS = [p for p in range(1, 11) if (FOLDER / f"_X-{p:02d}.qmd").exists()]
REF = r"@((?:sec|tbl|fig|eq|exm|exr)-[A-Za-z0-9-]+)"


def text(part):
    return (FOLDER / f"_X-{part:02d}.qmd").read_text(encoding="utf-8")


def plain(s):
    """One spelling for a printed number: no commas, braces or signs of math."""
    s = s.replace("{,}", "").replace("−", "-").replace(r"\,", " ").replace(r"\ ", " ")
    s = s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٫", "0123456789."))
    return re.sub(r"(?<=\d)[, ](?=\d{3}(?!\d))", "", s)


def answer(part, q):
    """Question and answer of one number, as plain text."""
    t = text(part)
    ask = re.search(rf"\{{#exr-appx-p{part}-{q}\}}(.*?)\n:::", t, re.S)[1]
    tell = re.search(rf"\*\*@exr-appx-p{part}-{q}\.\*\*(.*?)(?=\n\*\*@exr-|\n\| اگر)", t, re.S)[1]
    return plain(re.sub(REF, " ", ask + tell))


def rows():
    out = []
    for part in PARTS:
        module = importlib.import_module(f"companion.appx.mastery_part{part}")
        out += [pytest.param(part, *r, id=f"p{part}-q{r[0]}-{r[1]}") for r in module.sheet().rows]
    return out


@pytest.mark.parametrize("part,question,name,printed", rows())
def test_number_is_printed(part, question, name, printed):
    number = plain(printed.split()[0])
    if not re.search(rf"(?<![\d.]){re.escape(number)}(?!\d|\.\d)", answer(part, question)):
        pytest.fail(f"part {part}, question {question}: {name} = {printed} is not printed", pytrace=False)


@pytest.mark.parametrize("part", PARTS)
def test_shape(part):
    """8 to 10 questions, each with an answer, a marking line and a row to read again."""
    t = text(part)
    asked = re.findall(rf"\{{#exr-appx-p{part}-(\d+)\}}", t)
    assert 8 <= len(asked) <= 10 and asked == [str(i + 1) for i in range(len(asked))]
    assert re.findall(rf"\*\*@exr-appx-p{part}-(\d+)\.\*\*", t) == asked
    assert t.count("**نمره.**") == len(asked) == t.count("**اشتباه رایج:**")
    assert f"{{#sec-app-x-part{part}}}" in t and f"{{#tbl-app-x-p{part}-again}}" in t


@pytest.mark.parametrize("part", PARTS)
def test_marks_add_up(part):
    """Two marks a question: the gate table names every question once."""
    t = text(part)
    gate = t[:t.index(f"{{#tbl-app-x-p{part}-gate}}")]
    n = len(re.findall(rf"\{{#exr-appx-p{part}-(\d+)\}}", t))
    fa = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    cells = [r.split("|") for r in gate.splitlines() if re.match(r"\| [الفبپت]+\. ", r)]
    named = sorted(int(x) for c in cells for x in re.findall(rf"@exr-appx-p{part}-(\d+)", c[2]))
    assert named == list(range(1, n + 1))
    assert sum(int(re.findall(r"\d+", c[3].translate(fa))[1]) for c in cells) == 2 * n


@pytest.mark.parametrize("part", PARTS)
def test_no_private_numbering(part):
    """The print numbers the exercises through the appendix: cite them by label."""
    assert not re.findall(r"(?:پرسش|پرسش‌های|تمرین) [۰-۹0-9\[]", text(part).replace("تمرین‌های [-@", ""))


def test_cited_labels_exist():
    have = set()
    for folder in ("chapters", "appendices"):
        for p in (ROOT / folder).rglob("*.qmd"):
            have |= set(re.findall(r"\{#([A-Za-z0-9-]+)", p.read_text(encoding="utf-8")))
    for p in [*FOLDER.glob("*.qmd"), ROOT / "appendices" / "X-mastery-tests.qmd"]:
        cited = {r.rstrip("-") for r in re.findall(REF, p.read_text(encoding="utf-8"))}
        assert not cited - have, (p.name, cited - have)
