"""Appendix X - one small sheet per mastery test.

Every number printed in the answers of a test is put on a sheet by the program
of that Part.  The test suite then looks for each printed number in the answer
(or the text) of its own question, so the page and the program cannot drift.
"""
from __future__ import annotations

from companion.appx.common import EXPECTED


class Sheet:
    def __init__(self, part: int):
        self.part = part
        self.rows: list[tuple[int, str, str]] = []

    def put(self, question: int, name: str, value, form: str = ".2f", unit: str = "") -> float:
        """Record one printed number and give the unrounded value back."""
        self.rows.append((question, name, f"{value:{form}}{' ' + unit if unit else ''}"))
        return value

    def emit(self) -> None:
        EXPECTED.mkdir(exist_ok=True)
        lines = [f"Part {self.part}: numbers of the mastery test"]
        lines += [f"Q{q} {name}: {text}" for q, name, text in self.rows]
        text = "\n".join(lines) + "\n"
        (EXPECTED / f"mastery_part{self.part}.txt").write_text(text, encoding="utf-8", newline="\n")
        print(text)
