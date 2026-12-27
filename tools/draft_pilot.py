#!/usr/bin/env python3
"""Render pilot/pilot-lessons.qmd to _pilot/ (PDF), leaving _book/ alone.

    python tools/draft_pilot.py

Writes the scratch profile _quarto-pilot.yml, keeps LaTeX's log and reports
characters that did not reach the page (tools/check_glyphs.py).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_env  # noqa: E402
import check_glyphs  # noqa: E402

PROFILE = """# scratch profile written by tools/draft_pilot.py -- safe to delete
project:
  output-dir: _pilot
book:
  chapters:
    - index.qmd
    - pilot/pilot-lessons.qmd
format:
  pdf:
    latex-clean: false
"""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(os.path.join(ROOT, "_quarto-pilot.yml"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(PROFILE)
    env = check_env.tex_env()
    quarto = shutil.which("quarto", path=env.get("PATH")) or "quarto"
    code = subprocess.run([quarto, "render", "--profile", "pilot", "--to", "pdf"],
                          cwd=ROOT, env=env).returncode
    if code:
        return code
    lost = check_glyphs.collect(ROOT, os.path.join(ROOT, "_pilot", "pilot.log"))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
