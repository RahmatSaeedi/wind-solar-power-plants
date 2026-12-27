#!/usr/bin/env python3
"""Render a few chapters on their own into _draft/, leaving _book/ alone.

    python tools/draft.py 6              # chapter 6: HTML + PDF + EPUB
    python tools/draft.py 1 6 A          # chapters 1 and 6 and appendix A
    python tools/draft.py 6 --to pdf     # one format only (faster)
    python tools/draft.py 6 --no-render  # only report the page counts of the last draft

Why: `quarto render` always builds the whole book and empties _book/ first.
While a chapter is being written we want a quick PDF of that chapter alone, to
check right-to-left layout, math, tables, code and the page count against the
budget in outline/chapters.yml. This writes the scratch profile
_quarto-draft.yml (chapter list + output-dir _draft) and runs
`quarto render --profile draft`. Cross-references to chapters that are not in
the draft show as "?@sec-..." -- expected in a draft, not an error.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import os
import re
import shutil
import subprocess
import sys
import time

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_env  # noqa: E402
import build_all  # noqa: E402  (stale_figures)
import check_glyphs  # noqa: E402

DRAFT = os.path.join(ROOT, "_draft")
PROFILE = os.path.join(ROOT, "_quarto-draft.yml")
KEEP = os.path.join(ROOT, "_pilot")          # one kept PDF and log per chapter
LOCK = os.path.join(ROOT, "_render.lock")    # one render at a time
BS = chr(92)
LOCK_STALE = 45 * 60                         # seconds without a heartbeat


@contextlib.contextmanager
def render_lock(who: str):
    """Several writers share this folder; quarto empties _draft/ on every render."""
    told = False
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{who} pid {os.getpid()} {time.ctime()}".encode())
            os.close(fd)
            break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(LOCK) > LOCK_STALE:
                    os.remove(LOCK)
                    continue
            if not told:
                print("draft: another render is running, waiting ...", flush=True)
                told = True
            time.sleep(5)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(LOCK)


def used_figures(chapters: list[dict], appendices: list[dict]) -> set[str]:
    """Figures named in the sources of this draft (other writers' may be half done)."""
    todo = [f"chapters/{int(c['n']):02d}-{c['slug']}.qmd" for c in chapters]
    todo += [f"appendices/{a['id']}-{a['slug']}.qmd" for a in appendices] + ["index.qmd"]
    names: set[str] = set()
    while todo:
        path = os.path.join(ROOT, todo.pop())
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        todo += re.findall(r"include /(\S+?\.qmd)", text)
        names |= set(re.findall(r"diagrams/([\w.-]+?)\.(?:svg|pdf)", text))
    return names


def outline() -> dict:
    with open(os.path.join(ROOT, "outline", "chapters.yml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def resolve(keys: list[str]) -> tuple[list[dict], list[dict]]:
    out = outline()
    chapters = {str(c["n"]): c for p in out["parts"] for c in p["chapters"]}
    appendices = {str(a["id"]).upper(): a for a in out.get("appendices") or []}
    chosen_ch, chosen_ap = [], []
    for key in keys:
        if key.lstrip("0") in chapters or key in chapters:
            chosen_ch.append(chapters.get(key) or chapters[key.lstrip("0")])
        elif key.upper() in appendices:
            chosen_ap.append(appendices[key.upper()])
        else:
            sys.exit(f"draft: '{key}' is neither a chapter number nor an appendix id in the outline")
    return chosen_ch, chosen_ap


def true_numbers(first_chapter: int, first_part: int = 1) -> list[str]:
    """YAML lines (under format: pdf:) that make a PDF of some chapters keep the
    book's own chapter numbers: chapter 6 is printed as 6, not as 1."""
    tex = (f"{BS}AtBeginDocument{{{BS}setcounter{{chapter}}{{{first_chapter - 1}}}"
           f"{BS}setcounter{{part}}{{{first_part - 1}}}}}")
    return ["    include-in-header:", f"      - text: '{tex}'"]


def write_profile(chapters: list[dict], appendices: list[dict]) -> None:
    lines = ["# scratch profile written by tools/draft.py -- safe to delete",
             "project:", "  output-dir: _draft", "book:", "  chapters:", "    - index.qmd"]
    lines += [f"    - chapters/{int(c['n']):02d}-{c['slug']}.qmd" for c in chapters]
    if appendices:
        lines.append("  appendices:")
        lines += [f"    - appendices/{a['id']}-{a['slug']}.qmd" for a in appendices]
    lines += ["format:", "  pdf:", "    latex-clean: false  # keep the log for check_glyphs"]
    if chapters:
        lines += true_numbers(int(chapters[0]["n"]))
    with open(PROFILE, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def page_report(chapters: list[dict]) -> None:
    import pymupdf
    pdfs = glob.glob(os.path.join(DRAFT, "*.pdf"))
    if not pdfs:
        print("draft: no PDF in _draft/")
        return
    doc = pymupdf.open(pdfs[0])
    # level-1 bookmarks are the chapters (parts are absent in a draft)
    marks = [(title, page) for level, title, page in doc.get_toc() if level == 1]
    print(f"\n=== pages ({os.path.basename(pdfs[0])}: {doc.page_count} in total) ===")
    budget = {c["title_fa"]: c.get("pages") for c in chapters}
    for i, (title, page) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else doc.page_count + 1
        want = next((b for t, b in budget.items() if t and t[:12] in title), None)
        note = f"   (budget {want})" if want else ""
        print(f"  {end - page:4d} pp  {title}{note}")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("items", nargs="+", help="chapter numbers and/or appendix ids")
    ap.add_argument("--to", help="render one format only: pdf, html or epub")
    ap.add_argument("--no-render", action="store_true", help="only report page counts")
    args = ap.parse_args()

    chapters, appendices = resolve(args.items)
    tag = "-".join(f"ch{int(k):02d}" if k.isdigit() else f"app{k.upper()}" for k in args.items)
    with (contextlib.nullcontext() if args.no_render else render_lock(tag)):
        return run(args, chapters, appendices, tag)


def run(args, chapters, appendices, tag) -> int:
    if not args.no_render:
        env = check_env.tex_env()
        wanted = used_figures(chapters, appendices)
        for base in [b for b in build_all.stale_figures() if b in wanted]:
            code = subprocess.run([sys.executable, "tools/build_diagrams.py", base],
                                  cwd=ROOT, env=env).returncode
            if code != 0:
                sys.exit(f"draft: figure '{base}' failed to build")
        write_profile(chapters, appendices)
        quarto = shutil.which("quarto", path=env.get("PATH")) or "quarto"
        subprocess.run([sys.executable, "tools/gen_sec_alias.py"], cwd=ROOT, check=True)
        cmd = [quarto, "render", "--profile", "draft"] + (["--to", args.to] if args.to else [])
        print("$ " + " ".join(["quarto"] + cmd[1:]), flush=True)
        code = subprocess.run(cmd, cwd=ROOT, env=env).returncode
        if code != 0:
            sys.exit(f"draft: quarto render failed (exit {code})")
    if not args.no_render and args.to in (None, "pdf"):
        check_glyphs.collect(ROOT, os.path.join(DRAFT, "draft.log"))
        os.makedirs(KEEP, exist_ok=True)
        for pdf in glob.glob(os.path.join(DRAFT, "*.pdf"))[:1]:
            shutil.copy2(pdf, os.path.join(KEEP, f"{tag}-draft.pdf"))
            print(f"draft: kept as _pilot/{tag}-draft.pdf")
    page_report(chapters)
    return 0


if __name__ == "__main__":
    sys.exit(main())
