#!/usr/bin/env python3
"""Collect the files for the book shops: _shops/learn/ and _shops/reference/.

    python tools/make_shop_files.py

Takes the finished PDF, EPUB and Kindle EPUB of both books, gives them plain
Latin names (some shops refuse others), and draws the covers from the vector
cover. The texts to paste and the rules of each shop are in shops/.
"""
from __future__ import annotations

import glob
import io
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = os.path.join(os.path.dirname(ROOT), "First_Edition_Release_2026-11-19")
OUT = os.path.join(ROOT, "_shops")
BOOKS = {
    "learn": (os.path.join(ROOT, "_book"), os.path.join(ROOT, "cover", "cover.pdf")),
    "reference": (os.path.join(FIRST, "_book"), os.path.join(FIRST, "source", "cover", "cover.pdf")),
}
COVERS = {"cover-kindle.jpg": 2560, "cover-large.jpg": 3600}   # height in pixels


def one(folder: str, pattern: str, skip: str = "\0") -> str:
    found = [p for p in glob.glob(os.path.join(folder, pattern)) if not p.endswith(skip)]
    if len(found) != 1:
        sys.exit(f"make_shop_files: expected one {pattern} in {folder}, found {len(found)}")
    return found[0]


def draw(src: str, dst: str, height: int) -> str:
    import pymupdf
    from PIL import Image
    page = pymupdf.open(src)[0]
    zoom = height / page.rect.height
    pm = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False, colorspace=pymupdf.csRGB)
    im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
    im.save(dst, "JPEG", quality=95, subsampling=0, optimize=True, dpi=(300, 300))
    return f"{im.width} x {im.height} px"


def main() -> int:
    for book, (folder, cover) in BOOKS.items():
        out = os.path.join(OUT, book)
        os.makedirs(out, exist_ok=True)
        for name, src in (("book.pdf", one(folder, "*.pdf")),
                          ("book.epub", one(folder, "*.epub", "-kindle.epub")),
                          ("book-kindle.epub", one(folder, "*-kindle.epub"))):
            shutil.copyfile(src, os.path.join(out, name))
            print(f"{book}/{name}: {os.path.getsize(src) / 2**20:.1f} MB")
        for name, height in COVERS.items():
            print(f"{book}/{name}: {draw(cover, os.path.join(out, name), height)}")
        shutil.copyfile(os.path.join(ROOT, "shops", book + ".md"), os.path.join(out, "listing.md"))
    shutil.copyfile(os.path.join(ROOT, "shops", "README.md"), os.path.join(OUT, "README.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
