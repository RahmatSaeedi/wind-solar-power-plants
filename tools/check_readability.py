#!/usr/bin/env python3
"""Readability report for a chapter (outline/readability-standard.md, v5).

    python tools/check_readability.py 1                  # per lesson + chapter
    python tools/check_readability.py                    # one line per chapter
    python tools/check_readability.py 1 --against DIR    # DIR = folder that
                                                         # holds the old NN/

It measures what made the first draft hard to read: numbers per 1,000 words,
long sentences and paragraphs, cross-references, missing figures, raw program
output, and ledger ids or tick marks left in reader text. With --against it
also lists labels that disappeared although another file still refers to them,
and numbers that appear only in the new text (a list to verify by hand).

It is a report, not a target. Exit code 1 only for things that are never right
in a lesson: ledger ids, tick marks, raw program output, a lost label that is
still referenced. Whether the lesson TEACHES is decided by a cold reader.
"""
from __future__ import annotations

import argparse
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORD = re.compile(r"[؀-ۿ‌]+|[A-Za-z]{2,}")
LEDGER = re.compile(r"\b(?:[AUD]-\d{2,4}|[EP](?!(?:10|25|50|75|80|84|90|95|99)\b)\d{2,3})\b")  # P50, P90 are percentiles
LABEL = re.compile(r"\{#((?:sec|eq|fig|tbl|exm|exr)-[\w-]+)")
REF = re.compile(r"(?:@|\(#)((?:sec|eq|fig|tbl|exm|exr)-[\w-]+)")
FA2EN = str.maketrans("۰۱۲۳۴۵۶۷۸۹٫", "0123456789.")


def section_files(folder: str, nn: str) -> list[str]:
    return sorted(f for f in glob.glob(os.path.join(folder, f"_{nn}-*.qmd"))
                  if "-gen-" not in os.path.basename(f))


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def is_theory(path: str, nn: str) -> bool:
    # lettered lesson groups; y (project) and z (assessment) are not lessons
    return re.match(rf"_{nn}-[a-w]\d?-", os.path.basename(path)) is not None


def split_lessons(text: str) -> list[tuple[str, str]]:
    """(title, body) of every `###` lesson (this book: ## group, ### lesson);
    a heading inside ::: is ignored."""
    out, fence, title, body = [], 0, None, []
    for line in text.split("\n"):
        if line.startswith(":::"):
            fence = max(fence - 1, 0) if line.strip() == ":::" else fence + 1
        head = None if fence else re.match(r"(#{2,3}) (.*)", line)
        if head:
            if title is not None:
                out.append((title, "\n".join(body)))
            title = head.group(2) if len(head.group(1)) == 3 else None
            body = []
        elif title is not None:
            body.append(line)
    if title is not None:
        out.append((title, "\n".join(body)))
    return out


def plain(text: str) -> str:
    """Running prose: displays, code, tables and figures removed; inline math
    that holds a digit becomes the token N, other math M, references R."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"^```.*?^```[ \t]*$", "", text, flags=re.S | re.M)
    text = re.sub(r"\$\$.*?\$\$(\s*\{#[^}]*\})?", "", text, flags=re.S)
    text = re.sub(r"!\[(?:[^\[\]]|\[[^\]]*\])*\]\([^)]*\)(\{[^}]*\})?", "", text, flags=re.S)
    text = re.sub(r"^\|.*$", "", text, flags=re.M)
    text = re.sub(r"\$(?:\\.|[^$\\])+\$", lambda m: " N " if re.search(r"\d", m.group()) else " M ", text)
    text = re.sub(r"\[([^\]]*)\]\{\.ltr\}",
                  lambda m: " N " if re.search(r"\d", m.group(1)) else " " + m.group(1) + " ", text)
    text = re.sub(r"\[?@[\w:-]+(?:[;,]?\s*@[\w:-]+)*\]?", " R ", text)
    return text


def measure(body: str) -> dict:
    prose = plain(body)
    words = len(WORD.findall(prose)) or 1
    paras = [p for p in re.split(r"\n\s*\n", prose)
             if len(p.split()) > 8 and not re.match(r"\s*(#|:::|\d+\. |[-*] )", p)]
    plen = [len(p.split()) for p in paras] or [0]
    sents = [s for p in paras for s in re.split(r"[.؟!](?=\s|$)", p) if len(s.split()) > 3]
    slen = [len(s.split()) for s in sents] or [0]
    return {
        "words": words,
        "num": 1000 * len(re.findall(r"(?<!\w)N(?!\w)", prose)) / words,
        "numpara": max([len(re.findall(r"(?<!\w)N(?!\w)", p)) for p in paras] or [0]),
        "sent": sum(slen) / len(slen),
        "long": sum(x > 40 for x in slen),
        "para": max(plen),
        "refs": len(REF.findall(re.sub(r"\{#[^}]*\}", "", body))),
        "figs": len(set(re.findall(r"\{#(fig-[\w-]+)", body))),   # html and pdf copies count once
        "tbls": len(re.findall(r"\{#tbl-", body)),
        "eqs": body.count("$$") // 2,
        "dump": len(re.findall(r"^```\{\.text", body, flags=re.M)),
        "ids": len(LEDGER.findall(body)) + body.count("✓"),
    }


def chapter_measures(folder: str, nn: str) -> list[tuple[str, str, dict]]:
    out = []
    for f in section_files(folder, nn):
        if is_theory(f, nn):
            for title, body in split_lessons(read(f)):
                out.append((os.path.basename(f), re.sub(r"\s*\{#.*", "", title), measure(body)))
    return out


def summary(rows: list) -> dict:
    words = sum(m["words"] for _, _, m in rows) or 1
    return {
        "lessons": len(rows), "words": words,
        "num": sum(m["num"] * m["words"] for _, _, m in rows) / words,
        "sent": sum(m["sent"] * m["words"] for _, _, m in rows) / words,
        "long": sum(m["long"] for _, _, m in rows),
        "refs": sum(m["refs"] for _, _, m in rows) / max(len(rows), 1),
        "figs": sum(m["figs"] for _, _, m in rows),
        "nofig": sum(m["figs"] + m["tbls"] == 0 for _, _, m in rows),
        "dump": sum(m["dump"] for _, _, m in rows),
        "ids": sum(m["ids"] for _, _, m in rows),
    }


def line(tag: str, s: dict) -> str:
    return (f"{tag:10s} lessons {s['lessons']:3d}  words {s['words']:6d}  numbers/1000w {s['num']:5.1f}"
            f"  words/sentence {s['sent']:4.1f}  >40w {s['long']:3d}  refs/lesson {s['refs']:4.1f}"
            f"  figures {s['figs']:3d}  no-visual {s['nofig']:3d}  dumps {s['dump']:3d}  ids {s['ids']:3d}")


def numbers(text: str) -> set[str]:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).translate(FA2EN)
    text = re.sub(r"\{#[^}]*\}|@[\w:-]+|\([^)]*\.svg\)|\(#[\w-]+\)", " ", text)
    return {n for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", text)
            if "." in n or len(n.strip("0")) >= 2}


def compare(new_dir: str, old_dir: str, nn: str) -> int:
    new = "".join(read(f) for f in glob.glob(os.path.join(new_dir, "*.qmd")))
    old = "".join(read(f) for f in glob.glob(os.path.join(old_dir, "*.qmd")))
    lost = set(LABEL.findall(old)) - set(LABEL.findall(new)) - set(re.findall(r"\[\]\{#([\w-]+)", new))
    used: dict[str, list[str]] = {}
    for f in glob.glob(os.path.join(ROOT, "chapters", "**", "*.qmd"), recursive=True) + \
            glob.glob(os.path.join(ROOT, "appendices", "**", "*.qmd"), recursive=True) + \
            [os.path.join(ROOT, "index.qmd")]:
        for lab in REF.findall(read(f)):
            if lab in lost:
                used.setdefault(lab, []).append(os.path.relpath(f, ROOT))
    print(f"\nlabels dropped: {len(lost)}; still referenced somewhere: {len(used)}")
    for lab, where in sorted(used.items()):
        print(f"  ERROR {lab}  <- {', '.join(sorted(set(where))[:4])}")
    data = "".join(read(f) for f in glob.glob(os.path.join(ROOT, "companion", f"ch{nn}", "expected", "*"))
                   if f.endswith((".txt", ".json", ".csv")))
    fresh = sorted(numbers(new) - numbers(old) - numbers(data), key=float)
    print(f"numbers only in the new text ({len(fresh)}), verify each by hand:")
    print("  " + ", ".join(fresh))
    return len(used)


def main() -> int:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("chapter", nargs="?", type=int)
    ap.add_argument("--against", help="folder with the old chapter folders (chapters/ of a copy)")
    a = ap.parse_args()
    base = os.path.join(ROOT, "chapters")
    if a.chapter is None:
        for n in range(1, 100):
            nn = f"{n:02d}"
            rows = chapter_measures(os.path.join(base, nn), nn)
            if rows:
                print(line(f"ch{nn}", summary(rows)))
        return 0
    nn = f"{a.chapter:02d}"
    rows = chapter_measures(os.path.join(base, nn), nn)
    bad = 0
    for f, title, m in rows:
        notes = []
        if m["num"] > 30:
            notes.append(f"{m['num']:.0f} numbers/1000w")
        if m["numpara"] > 5:
            notes.append(f"a paragraph with {m['numpara']} numbers")
        if m["sent"] > 24:
            notes.append(f"sentences average {m['sent']:.0f} words")
        if m["long"]:
            notes.append(f"{m['long']} sentence(s) over 40 words")
        if m["para"] > 110:
            notes.append(f"a paragraph of {m['para']} words")
        if m["refs"] > 6:
            notes.append(f"{m['refs']} references")
        if m["figs"] + m["tbls"] == 0:
            notes.append("no figure, chart or table")
        hard = []
        if m["dump"]:
            hard.append(f"{m['dump']} raw program output")
        if m["ids"]:
            hard.append(f"{m['ids']} ledger id / tick mark")
        bad += len(hard)
        state = "ERROR" if hard else ("warn " if notes else "ok   ")
        print(f"{state} {f:28s} {m['words']:5d}w fig {m['figs']} eq {m['eqs']:2d}  "
              + "; ".join(["ERROR " + h for h in hard] + notes))
    print()
    if a.against:
        old_dir = os.path.join(a.against, nn)
        print(line("first", summary(chapter_measures(old_dir, nn))))
    print(line("now", summary(rows)))
    if a.against:
        bad += compare(os.path.join(base, nn), old_dir, nn)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
