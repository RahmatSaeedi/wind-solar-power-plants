#!/usr/bin/env python3
"""One website for both books: _site/ = landing page + learn/ (this edition) + reference/ (first edition).

    python tools/build_site.py                 # after the full build
    python tools/build_site.py --learn none    # try it without the new edition

Reads the two finished websites and changes neither. Nothing is uploaded.
Addresses of the first edition (chapters/..., appendices/...) keep working:
a small page at the old place sends the reader to reference/ with the same #section.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from urllib.parse import quote, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = os.path.join(os.path.dirname(ROOT), "First_Edition_Release_2026-11-19", "_book")
SITE = os.path.join(ROOT, "_site")
LIMIT = 1_000_000_000            # GitHub Pages and GitLab Pages: 1 GB (checked 2026-12-24)
ONE_FILE = 100_000_000           # largest file GitHub takes in a repository
SKIP = shutil.ignore_patterns("kindle-preview", "book-kindle*", "*.tif", "site_url")

MOVED = """<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>این صفحه جابه‌جا شده است</title><link rel="canonical" href="{to}">
<script>location.replace("{to}" + location.hash);</script>
<noscript><meta http-equiv="refresh" content="0; url={to}"></noscript></head>
<body><p><a href="{to}">این صفحه به کتاب مرجع رفته است.</a></p></body></html>
"""
BAR = ('<nav aria-label="دو کتاب" style="direction:rtl;text-align:center;padding:.35rem 1rem;'
       'font-size:.9rem;border-bottom:1px solid #8886">{here} · <a href="{up}index.html">صفحه نخست دو کتاب</a>'
       ' · <a href="{up}{other}/index.html">{name}</a></nav>')
NAMES = {"learn": "کتاب درسی", "reference": "کتاب مرجع"}


def bar(html: str, book: str, depth: int) -> str:
    """A line at the top of every page: which book this is, and the way to the other."""
    other = "reference" if book == "learn" else "learn"
    line = BAR.format(here=NAMES[book], up="../" * (depth + 1), other=other, name=NAMES[other])
    return re.sub(r"(<body\b[^>]*>)", lambda m: m[1] + line, html, count=1)


def take(src: str, book: str) -> list[str]:
    dst = os.path.join(SITE, book)
    shutil.copytree(src, dst, ignore=SKIP)
    pages = []
    for folder, _, names in os.walk(dst):
        for n in names:
            if n.endswith(".html"):
                p = os.path.join(folder, n)
                r = os.path.relpath(p, dst).replace("\\", "/")
                text = open(p, encoding="utf-8").read()
                open(p, "w", encoding="utf-8", newline="\n").write(bar(text, book, r.count("/")))
                pages.append(r)
    return pages


def files(book: str) -> str:
    d, out = os.path.join(SITE, book), []
    for n in sorted(os.listdir(d), key=lambda x: not x.endswith(".pdf")):
        if n.endswith((".pdf", ".epub")):
            mb = os.path.getsize(os.path.join(d, n)) / 1e6
            out.append(f'<a href="{book}/{quote(n)}" download>{n.rsplit(".", 1)[1].upper()} ({mb:.0f} MB)</a>')
    return "".join(out)


def dead_links() -> list[str]:
    bad = []
    for folder, _, names in os.walk(SITE):
        for n in (x for x in names if x.endswith(".html")):
            p = os.path.join(folder, n)
            for h in re.findall(r'<(?:a|img|link|script)\b[^>]*?\s(?:href|src)="([^"#?]+)', open(p, encoding="utf-8").read()):
                if re.match(r"[a-z][a-z0-9+.-]*:|//", h, re.I):
                    continue
                if not os.path.exists(os.path.normpath(os.path.join(folder, unquote(h).replace("&amp;", "&")))):
                    bad.append(f"{os.path.relpath(p, SITE)} -> {h}")
    return bad


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--learn", default=os.path.join(ROOT, "_book"), help="website of this edition, or none")
    ap.add_argument("--reference", default=FIRST)
    a = ap.parse_args()
    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    shutil.copytree(os.path.join(ROOT, "landing"), SITE)
    os.makedirs(os.path.join(SITE, "fonts"))
    for f in ("Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf", "OFL.txt"):
        shutil.copy(os.path.join(ROOT, "fonts", f), os.path.join(SITE, "fonts", f))
    open(os.path.join(SITE, ".nojekyll"), "w").close()
    old = take(a.reference, "reference")
    if a.learn != "none":
        take(a.learn, "learn")
    p = os.path.join(SITE, "index.html")
    text = open(p, encoding="utf-8").read()
    for book in ("learn", "reference"):
        if os.path.isdir(os.path.join(SITE, book)):
            text = text.replace(f"<!--files:{book}-->", files(book))
    open(p, "w", encoding="utf-8", newline="\n").write(text)
    for r in old:
        if "/" in r:
            q = os.path.join(SITE, r)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            open(q, "w", encoding="utf-8", newline="\n").write(MOVED.format(to="../" * r.count("/") + "reference/" + r))
    sizes = [(os.path.getsize(os.path.join(d, n)), n) for d, _, ns in os.walk(SITE) for n in ns]
    total, big, bad = sum(s for s, _ in sizes), [n for s, n in sizes if s > ONE_FILE], dead_links()
    print(f"_site/: {len(sizes)} files, {total / 1e6:.0f} MB of {LIMIT / 1e6:.0f}; dead links {len(bad)}; files over 100 MB {len(big)}")
    print("\n".join(bad[:20] + big))
    return 1 if bad or big or total > LIMIT else 0


if __name__ == "__main__":
    sys.exit(main())
