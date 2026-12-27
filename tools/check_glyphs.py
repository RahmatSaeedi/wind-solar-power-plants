#!/usr/bin/env python3
r"""Report characters that LaTeX could not print.

    python tools/check_glyphs.py index.log [more.log ...]

When a font has no glyph for a character, LuaLaTeX leaves it out of the page and
writes one line to the log: no error, no mark in the PDF. That is how the mu of
$\mathrm{\mu m}$ was missing from 747 places ("25 m" for 25 micrometres) until
2026-12-11. draft.py and build_volume.py keep the log and call report(). Exit 1 if
any character was lost.
"""
from __future__ import annotations

import collections
import glob
import os
import re
import sys

LOST = re.compile(r"Missing character: There is no (.+?) \((U\+[0-9A-F]+)\) in font (.{0,60})")


def lost(log_path: str) -> collections.Counter:
    with open(log_path, encoding="utf-8", errors="replace") as fh:
        text = fh.read().replace("\r", "")
    return collections.Counter(LOST.findall(text))


def report(log_path: str) -> int:
    found = lost(log_path)
    total = sum(found.values())
    print(f"glyphs: {total} character(s) lost in print")
    for (char, code, font), n in found.most_common(12):
        print(f"  {n:5d}  {char}  {code}  in {font.split(';')[0]}")
    return total


def collect(root: str, dest: str) -> int:
    """After a render with `latex-clean: false`: keep index.log as `dest`, remove
    LaTeX's other working files from the book's folder, and report."""
    log = os.path.join(root, "index.log")
    total = -1
    if os.path.exists(log):
        os.replace(log, dest)
        total = report(dest)
    else:
        print("glyphs: NOT CHECKED, LaTeX left no log")
    for ext in ("aux", "toc", "lof", "lot", "out", "tex", "bcf", "run.xml", "idx", "ilg", "ind"):
        for path in glob.glob(os.path.join(root, "index." + ext)):
            os.remove(path)
    return total


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if sum(report(p) for p in sys.argv[1:]) else 0)
