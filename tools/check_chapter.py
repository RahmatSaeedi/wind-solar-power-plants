#!/usr/bin/env python3
"""Every gate of one rewritten chapter, in a dozen lines of output.

    python -X utf8 tools/check_chapter.py 7            # all gates, last kept draft PDF
    python -X utf8 tools/check_chapter.py 7 --render   # render first

Runs readability (against the frozen first draft), terms, lint, coverage, the chapter's
tests, control characters, orphan section files, overflow and lost glyphs. A failed gate
prints its details. Exit 1 if any gate fails. Passing says nothing about teaching.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN = os.path.join(os.path.dirname(ROOT), "First_Draft_Frozen_2026-12-23", "chapters")
TAILS = re.compile(r"^(?:eq|ho|imes|heta|rac|lpha|ext\{|au|abla|ode|ewline)\b(?=[ \\{_^=])", re.M)


def call(*cmd: str) -> tuple[int, str]:
    env = dict(os.environ, PYTHONUTF8="1")
    p = subprocess.run([sys.executable, *cmd], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return p.returncode, p.stdout + p.stderr


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("chapter", type=int)
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    n, nn, bad = a.chapter, f"{a.chapter:02d}", 0

    def show(name: str, ok: bool, line: str, detail: str = "") -> None:
        nonlocal bad
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name:12s} {line}")
        if not ok and detail:
            print("\n".join("       " + x for x in detail.strip().split("\n")[-25:]))

    if a.render:
        code, out = call("tools/draft.py", str(n), "--to", "pdf")
        show("render", code == 0, " | ".join(x.strip() for x in out.split("\n") if " pp " in x or "glyphs:" in x), out)
    code, out = call("tools/check_readability.py", nn, "--against", FROZEN)
    now = [x for x in out.split("\n") if x.startswith("now")]
    lost = [x for x in out.split("\n") if x.startswith("labels dropped")]
    show("readability", code == 0, " ".join((now + [""])[0].split()), out)
    show("labels", bool(lost) and lost[0].rstrip().endswith("referenced somewhere: 0"), (lost + ["?"])[0], out)
    code, out = call("tools/check_terms.py", str(n))
    m = re.search(r"check_terms: (\d+) fault", out)
    show("terms", bool(m) and m[1] == "0", (m or [out[-80:]])[0], out)
    code, out = call("tools/lint_chapter.py", str(n))
    # Another writer's unfinished chapter must not fail this one: an error counts
    # when it names this chapter (its files or its labels). The rest is reported.
    errs = [ln for ln in out.splitlines() if ln.startswith("ERROR")]
    mine = [ln for ln in errs if f"/{n:02d}" in ln.replace(chr(92), "/") or f"-ch{n:02d}-" in ln]
    note = out.strip().split("\n")[-1]
    if errs and not mine:
        note += f"; all {len(errs)} in other chapters"
    show("lint", not mine and (code == 0 or bool(errs)), note, out)
    code, out = call("tools/check_coverage.py", str(n))
    show("coverage", code == 0, out.strip().split("\n")[-1], out)
    tests = sorted(glob.glob(os.path.join(ROOT, "companion", "tests", f"test_ch{nn}*.py")))
    if tests:
        code, out = call("-m", "pytest", "-p", "no:cacheprovider", *tests)
        show("tests", code == 0, out.strip().split("\n")[-1], out)
    main_file = glob.glob(os.path.join(ROOT, "chapters", f"{nn}-*.qmd"))[0]
    text = open(main_file, encoding="utf-8").read()
    faults, orphans = [], []
    for f in [main_file, *sorted(glob.glob(os.path.join(ROOT, "chapters", nn, "*.qmd")))]:
        body, base = open(f, encoding="utf-8").read(), os.path.basename(f)
        faults += [f"{base}: control character" for _ in re.findall(r"[\x00-\x08\x09\x0b-\x1f\x7f]", body)]
        faults += [f"{base}: Cyrillic {m!r} (the PDF font prints it blank)" for m in re.findall("[\u0400-\u04ff]+", body)]
        faults += [f"{base}: orphan LaTeX tail {m[0]!r}" for m in TAILS.finditer(body)]
        if f != main_file and base not in text:
            orphans.append(base)
    show("characters", not faults, f"{len(faults)} control characters, broken commands or Cyrillic", "\n".join(faults))
    show("files", not orphans, f"{len(orphans)} section file(s) that the chapter does not include", "\n".join(orphans))
    pdf = os.path.join(ROOT, "_pilot", f"ch{nn}-draft.pdf")
    if os.path.exists(pdf):
        srcs = glob.glob(os.path.join(ROOT, "chapters", nn, "*.qmd")) + [main_file]
        fresh = os.path.getmtime(pdf) >= max(map(os.path.getmtime, srcs))
        code, out = call("tools/check_overflow.py", pdf)
        show("overflow", code == 0, out.strip().split("\n")[-1], out)
        show("fresh", fresh, "PDF newer than the sources" if fresh else "sources changed after the last render")
    else:
        show("overflow", False, "no kept draft PDF")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
