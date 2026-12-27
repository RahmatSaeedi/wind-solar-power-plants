"""Chapter 59 (rewrite): the reference list of the plant file, read from the
present text of chapters 1 to 58. Nothing is typed twice: sheet ids, decisions,
documents and open unknowns are found in the chapters.

Run from the project root:   python -m companion.ch59.filebook
Writes chapters/59/_59-z2-file.qmd and renews the counts of the three countries
in _59-r7-place.qmd and _59-y-exercises.qmd.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# [start: items]
ITEMS = [   # the fourteen items of the file, the chapters that feed them, who signs
    ("پایه، الزام‌ها و تغییرها", [1, 2, 3, 4, 5, 38], "مدیر پروژه"),
    ("برنامه اندازه‌گیری و کیفیت داده", [12, 13], "تحلیلگر انرژی"),
    ("ساختگاه، جانمایی و آب", [14, 29], "مهندس عمران؛ مسئول محیط زیست"),
    ("انرژی، تلفات و عدم قطعیت", [15, 16], "تحلیلگر مستقل انرژی"),
    ("معماری و انتخاب تجهیز", [8, 9, 10, 11, 18, 19], "مهندس مالک"),
    ("نمودار تک‌خطی، بارها، کابل و حفاظت", [6, 7, 23, 24, 25, 26, 27], "مهندس برق دارای پروانه"),
    ("سازه، نصب، ایمنی و مردم", [30, 31, 32, 33], "مهندس سازه؛ مسئول ایمنی؛ مسئول محیط زیست"),
    ("شبکه، کنترل و خدمت‌ها", [17, 20, 28], "بهره‌بردار شبکه"),
    ("مشخصات خرید و کیفیت ساخت", list(range(39, 49)), "مهندس مالک؛ مسئول کیفیت"),
    ("اجرا، راه‌اندازی و تحویل", [49, 50], "مدیر ساخت؛ مدیر راه‌اندازی"),
    ("بهره‌برداری، نگهداری و داده", [34, 35, 36, 51], "مدیر بهره‌برداری"),
    ("قابلیت اطمینان و پایش", [37, 52], "مهندس قابلیت اطمینان"),
    ("اقتصاد، تأمین مالی، ریسک و پایان عمر", [21, 22, 53], "مدیر مالی؛ وام‌دهنده"),
    ("کشور، انطباق و استاندارد", [54, 55, 56, 57, 58], "مدیر انطباق؛ وکیل محلی"),
]
# [end: items]
SHARED = {35: "همراه با فصل ۳۴"}          # U-115 and U-116 serve both chapters


@lru_cache(maxsize=None)
def text(n: int) -> str:
    files = sorted((ROOT / "chapters").glob(f"{n:02d}-*.qmd")) + sorted((ROOT / "chapters" / f"{n:02d}").glob("*.qmd"))
    main = files[0].read_text(encoding="utf-8")
    named = [f for f in files[1:] if f.name in main]          # old section files that are no longer included do not count
    return "\n".join([main] + [f.read_text(encoding="utf-8") for f in named])


@lru_cache(maxsize=None)
def title(n: int) -> str:
    return re.search(r"^# (.+?) *\{#sec-ch%02d" % n, text(n), re.M).group(1)


def sheet(n: int) -> tuple[str, str]:
    """(label of the finished sheet, its id or '')."""
    t = text(n)
    labels = [x for x in (f"sec-ch{n:02d}-sheet-done", f"sec-ch{n:02d}-deliverable", f"sec-ch{n:02d}-c-deliverable",
                          f"sec-ch{n:02d}-project") if "{#" + x in t]
    ids = re.findall(r"\[([A-Z]{2,3}-0\d\d)\]\{\.ltr\}", t[t.find("{#" + labels[0]):] if labels else "")
    ids += re.findall(r"برگه[^\n]{0,40}?\[([A-Z]{2,3}-0\d\d)\]\{\.ltr\}", t)
    ids = [i for i in ids if not re.match(r"(REQ|STD|IF|CQ|DEV-1|NCR|RSK|INT|IN|IR|AF|TJ|A|U|D|P|C)-", i)]
    named = [i for i in ids if re.search(r"برگه[^\n]{0,60}?\[" + i, t)]
    return (labels[0] if labels else "", named[0] if named else "")


def decisions(n: int) -> list[int]:
    """Numbers in 'decision D-0xx' sentences of the chapter's last pages."""
    out = set()
    for line in text(n).splitlines():
        if "تصمیم" in line:
            out |= {int(x) for x in re.findall(r"\[D-0(\d\d)\]", line)}
    return sorted(out)


@lru_cache(maxsize=1)
def owner() -> dict[int, int]:
    """decision -> the first chapter that names it as a decision."""
    first: dict[int, int] = {}
    for n in range(1, 59):
        for d in decisions(n):
            first.setdefault(d, n)
    first[12] = 9                    # chapter 7 names the 600 V of chapter 9 before it is decided
    return first


def documents(n: int) -> list[str]:
    return sorted(set(re.findall(r"PLP-[A-Z]{3}-[A-Z]{3}-\d{4}", text(n))))


@lru_cache(maxsize=1)
def unknowns() -> dict[int, int]:
    first: dict[int, int] = {}
    for n in range(1, 59):
        for u in sorted({int(x) for x in re.findall(r"\[U-(\d{3})\]", text(n))}):
            first.setdefault(u, n)
    return first


def ltr(x: str) -> str:
    return f"[{x}]{{.ltr}}"


def runs(prefix: str, xs: list[int], width: int = 3) -> str:
    out, i = [], 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1:
            j += 1
        a = ltr(f"{prefix}-{xs[i]:0{width}d}")
        out.append(a if i == j else a + (" تا " if j > i + 1 else "، ") + ltr(f"{prefix}-{xs[j]:0{width}d}"))
        i = j + 1
    return "، ".join(out) or "—"


def build() -> str:
    dec, unk = owner(), unknowns()
    out = ["## پرونده نیروگاه: فهرست مراجعه {#sec-ch59-k}", "",
           "هر سطر نشان می‌دهد برگه کامل یک فصل کجاست، کدام تصمیم در آن گرفته شده و چه داده‌ای هنوز نرسیده است. "
           "برگه‌های فصل‌های ۱، ۲ و ۸ شناسه جداگانه ندارند. متن هر تصمیم در پایان همان فصل است.", ""]
    for k, (name, chapters, who) in enumerate(ITEMS, 1):
        out += ["| فصل | برگه کامل | تصمیم | پرسش بی‌پاسخ |", "|:-----------------------------|:--------------------|:-------------|:-----------------|"]
        for n in chapters:
            lab, sid = sheet(n)
            out.append(f"| فصل {str(n).translate(FA)}. {title(n)} | @{lab}{'، ' + ltr(sid) if sid else ''} | {runs('D', [d for d, c in dec.items() if c == n])} "
                       f"| {SHARED.get(n) or runs('U', [u for u, c in unk.items() if c == n])} |")
        out += ["", f": بند {str(k).translate(FA)}، {name}. امضا: {who}. {{#tbl-ch59-file{k}}}", ""]
    return "\n".join(out)


def country_counts() -> dict[str, tuple[int, int]]:
    """Verified rows and all rows, from the registers of chapters 55 to 57."""
    from companion.ch55 import register as r5
    from companion.ch56 import register as r6
    from companion.ch57 import register as r7
    return {n: (r5.counts(r.FACTS)[r5.V], len(r.FACTS)) for n, r in (("ایران", r5), ("افغانستان", r6), ("تاجیکستان", r7))}


def renew_counts() -> None:
    """Put the present counts in the table of three countries and in exercise 8."""
    got = country_counts()
    place = ROOT / "chapters/59/_59-r7-place.qmd"
    s = place.read_text(encoding="utf-8")
    for n, (known, rows) in got.items():
        s, k = re.subn(rf"(?m)^(\| {n} \| )\[\d+\]\{{\.ltr\}} از \[\d+\]\{{\.ltr\}}", rf"\g<1>[{known}]{{.ltr}} از [{rows}]{{.ltr}}", s)
        assert k == 1, n
    place.write_text(s, encoding="utf-8", newline="\n")
    ex = ROOT / "chapters/59/_59-y-exercises.qmd"
    s = ex.read_text(encoding="utf-8")
    s, k = re.subn(r"ایران \[\d+\]\{\.ltr\} متن تأییدشده دارد و تاجیکستان \[\d+\]\{\.ltr\}",
                   f"ایران [{got['ایران'][0]}]{{.ltr}} متن تأییدشده دارد و تاجیکستان [{got['تاجیکستان'][0]}]{{.ltr}}", s)
    assert k == 1
    ex.write_text(s, encoding="utf-8", newline="\n")


def main() -> None:
    renew_counts()
    (ROOT / "chapters" / "59" / "_59-z2-file.qmd").write_text(build(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
