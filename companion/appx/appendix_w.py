"""Appendix W: where each official text is read, and when it was last read.

    python -m companion.appx.appendix_w

writes appendices/W/_W-countries.qmd and appendices/W/_W-standards.qmd again
from the registers of chapters 55 to 57 and glossary/standards-register.csv.
Run it after any change in those four files. It prints a warning for a
register row that PLACES does not know yet; such a row is still printed,
with the address of the register.
"""
from __future__ import annotations

import csv
import importlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "companion") not in sys.path:
    sys.path.insert(0, str(ROOT / "companion"))

from plantp import stdreg  # noqa: E402

OUT = ROOT / "appendices" / "W"
REGISTER = ROOT / "glossary" / "standards-register.csv"
COUNTRY = {55: "ایران", 56: "افغانستان", 57: "تاجیکستان"}
NOV, DEC = "۱۷ نوامبر", "۲۴ دسامبر"
VERIFIED = "تأییدشده"
WIDE = 29                                  # characters in one line of an address

FAO = "https://faolex.fao.org/docs/pdf/"
MMK = "http://mmk.tj/system/files/Legislation/"
ESCAP = "https://policy.asiapacificenergy.org/sites/default/files/"
OFAC = "https://ofac.treasury.gov/"
OFACP = OFAC + "sanctions-programs-and-country-information/"
MAJLES, CABINET, SPEAKER = "مجلس شورای اسلامی", "هیأت وزیران", "رئیس مجلس"
COURT = "دیوان عدالت اداری"
MOE, INSO = "وزارت نیرو", "سازمان ملی استاندارد"
MEW, NEPA = "وزارت آب و انرژی", "اداره ملی حفاظت محیط زیست"
MEWR, NCL = "وزارت انرژی و منابع آب", "مرکز ملی قانون‌گذاری"


def place(key, body, facts, *urls, label="", read=DEC):
    """key: words of the name or the address of the row in SOURCES ('' = a page
    only the research notes name); facts: pattern for the source text of a fact, or '#' and numbers;
    urls: full addresses, for rows where the register gives only the site."""
    return dict(key=key, body=body, facts=facts, urls=urls, label=label, read=read)


PLACES = {
    55: [
        place("ira164435", MAJLES, "اصلاح الگوی مصرف", read=NOV),
        place("ira218000", MAJLES, "مانع‌زدایی"),
        place("ira235382", CABINET, "آیین‌نامه ماده ۴"),
        place("ira235384", CABINET, "آیین‌نامه ماده ۱۴"),
        place("news/20718", CABINET, "آیین‌نامه تجدیدپذیر ۱۴۰۵"),
        place("news/16054", CABINET, "۱۴۰۲/۱۲/۲۳|(نسخه|آیین‌نامه) ۱۴۰۲"),
        place("news/16476", CABINET, ""),
        place("news/17502", CABINET, "#11"),
        place("news/17680", CABINET, ""),
        place("news/17940", CABINET, ""),
        place("news/20604", CABINET, "آیین‌نامه ارزیابی"),
        place("news/16377", SPEAKER, "نامه.*۱۴۰۳/۲/۲۳"),
        place("news/16898", SPEAKER, "نامه.*۱۴۰۳/۵/۶"),
        place("news/17888", SPEAKER, "نامه.*۱۴۰۳/۱۱/۱۰"),
        place("news/20746", COURT, "۱۴۰۴/۱۰/۹"),
        place("news/21893", COURT, "رأی دیوان"),
        place("news/18215", "وزارت راه و شهرسازی", ""),
        place("news/20295", MOE, "۱۴۰۵/۱/۱۰"),
        place("news/20250", MOE, "۱۴۰۴/۱۲/۲۷"),
        place("news/21467", MOE, "پیش‌نویس، ۱۴۰۵/۷/۱"),
        place("news/22348", MOE, "پیش‌نویس، ۱۴۰۵/۹/۲۳"),
        place("wrm.ir", "شرکت مدیریت منابع آب ایران", "منابع آب",
              "https://www.wrm.ir/cs/GService/543/151", read=NOV),
        place("qa.inso", INSO, "فهرست (واردات )?آبان|هر دو فهرست", "https://qa.inso.gov.ir/portal/file/?1151613"),
        place("nezarat.inso", INSO, "فهرست استانداردهای اجباری|هر دو فهرست",
              "https://nezarat.inso.gov.ir/portal/file/?1127643"),
        place("", INSO, "#27", "https://www.inso.gov.ir/", label="صفحه نخست سازمان", read=NOV),
        place("ofac", "خزانه‌داری آمریکا", "کنترل دارایی", OFACP + "iran-sanctions"),
        place("eur-lex", "اتحادیه اروپا", "روزنامه رسمی اتحادیه",
              "https://eur-lex.europa.eu/eli/reg/2025/1975/oj", read=NOV),
    ],
    56: [
        place("policy.asia", MEW, "قانون برق|خدمات انرژی برق",
              ESCAP + "Power%20Services%20Regulation%20Act%202016.pdf"),
        place("mew.gov.af", MEW, "رهنمود", "https://mew.gov.af/", label="رهنمود جواز آب، مارس ۲۰۲۶", read=NOV),
        place("mew.gov.af", MEW, "مناقصه وزارت", "https://mew.gov.af/", label="مناقصه خط، نوامبر ۲۰۲۶", read=NOV),
        place("mew.gov.af", MEW, "جریده ۱۳۶۷", "https://mew.gov.af/",
              label="قانون تنظیم امور آب، جریده ۱۳۶۷", read=NOV),
        place("", MEW, "پایگاه وزارت", "https://mew.gov.af/", label="خبرهای وزارت", read=NOV),
        place("afg217880", NEPA, "مقرره ارزیابی", FAO + "afg217880.pdf"),
        place("nepa.gov.af", NEPA, "پایگاه اداره|#07,48", "https://nepa.gov.af/showDariPage/25",
              "https://nepa.gov.af/showDariPage/56"),
        place("dpmea", "معاونت اقتصادی ریاست وزرا", "معاونت اقتصادی|در صفحه‌ها فقط توان",
              "https://dpmea.gov.af/node/1852", "https://dpmea.gov.af/node/2580", "https://dpmea.gov.af/node/2613",
              "https://dpmea.gov.af/index.php/Committee8", read=NOV),
        place("asqa", "اداره ملی استاندارد", "سازمان ایزو|#08", "https://asqa.gov.af/",
              "https://committee.iso.org/member/513271.html", read=NOV),
        place("ofac", "خزانه‌داری آمریکا", "کنترل دارایی", OFACP + "afghanistan-related-sanctions",
              OFAC + "faqs/992"),
        place("legislation.gov.uk", "دولت بریتانیا", "SI 2020/948",
              "https://www.legislation.gov.uk/uksi/2020/948/contents"),
        place("carecprogram", "برنامه کارک", "CAREC|کارک",
              "https://www.carecprogram.org/uploads/CAREC_TA8727_CountryReport_Afghanistan.pdf"),
        place("osce.org", "سازمان امنیت و همکاری اروپا", "همکاری اروپا",
              "https://www.osce.org/files/f/documents/5/e/564931.pdf", read=NOV),
        place("euaa", "آژانس پناهندگی اتحادیه اروپا", "",
              "https://www.euaa.europa.eu/coi-report-afghanistan-country-focus/122-nature-issued-instructions",
              read=NOV),
    ],
    57: [
        place("449", MEWR, "قواعد ۴۴۹|نمونه‌قرارداد ۴۴۹", "https://www.mewr.tj/"),
        place("سغد", MEWR, "سند مناقصه سغد",
              "https://mewr.tj/wp-content/uploads/2024/08/Project-Sughd_RFQ.pdf"),
        place("2299", NCL, "قانون جامع محیط زیست", MMK + "кодекси экологи_tj.pdf"),
        place("326", NCL, "قانون زمین", MMK + "326тч.pdf"),
        place("1688", NCL, "قانون آب", "http://mmk.tj/content/кодекси-оби-ҷумҳурии-тоҷикистон"),
        place("1968", NCL, "۱۹۶۸", MMK + "1968_tj.pdf"),
        place("587", NCL, "۵۸۷", MMK + "587_tj.pdf"),
        place("1299", NCL, "۱۲۹۹", MMK + "1299_tj.pdf"),
        place("944", NCL, "۹۴۴", MMK + "944_tj.pdf"),
        place("قانون صرفه", NCL, "۱۰۱۸|متن نام نمی‌برد", MMK + "1018_tj.pdf", label="قانون صرفه‌جویی انرژی، ۱۰۱۸"),
        place("قانون صرفه", NCL, "۱۹۱۱", "https://faolex.fao.org/", label="اصلاح آن، ۲۰۲۲، ۱۹۱۱", read=NOV),
        place("178", NCL, "قانون میراث", MMK + "178_tj.pdf"),
        place("قانون انرژی", NCL, "قانون انرژی.*۳۳",
              ESCAP + "Law%20No.%2033%20of%202000%20on%20Energy%20%282013%20Ed.%29%28RU%29.pdf",
              label="قانون انرژی، متن ۲۰۱۳، ۳۳", read=NOV),
        place("قانون انرژی", NCL, "۱۹۰۹", FAO + "taj221527.pdf", label="اصلاح آن، ۲۰۲۲، ۱۹۰۹", read=NOV),
        place("kazniisa", "مؤسسه ساختمان قزاقستان", "لرزه‌ای", "https://kazniisa.kz/"),
        place("709", "دولت تاجیکستان", "۷۰۹"),
        place("", "شرکت برق تاجیک", "#02", "https://barqitojik.tj/", label="صفحه نخست شرکت"),
        place("", "شرکت شبکه انتقال", "#03", "https://shib.tj/", label="صفحه نخست شرکت"),
        place("khf.tj", "کمیته وضعیت اضطراری", "وضعیت اضطراری|پایگاه کمیته$", "https://khf.tj/", read=NOV),
        place("", "نهاد استاندارد", "#08", "https://standard.tj/", label="صفحه نخست نهاد", read=NOV),
        place("", "کمیته سرمایه‌گذاری", "پایگاه کمیته؛", "https://investcom.tj/", label="صفحه نخست کمیته"),
        place("adb.org", "بانک توسعه آسیایی", "گزارش مشاور",
              "https://www.adb.org/sites/default/files/project-documents/43150/43150-022-tacr-en.pdf", read=NOV),
    ],
}
# facts without an address: the first pattern that fits gives the row
REASONS = [("فقط خبر", "خبر|گفته"), ("پایگاه یا متن باز نشد", "باز نشد|خوانده نشد|فقط سرصفحه"),
           ("منبع ثانوی", "ترجمه غیررسمی|بانک جهانی|گزارش|راهنما|خصوصی|بین‌المللی|پایگاه همان سازمان"),
           ("متنی پیدا نشد، یا پاسخ در متن نیست", "")]


def fa(n) -> str:
    return "".join("۰۱۲۳۴۵۶۷۸۹"[int(c)] if c.isdecimal() else c for c in str(n))


def ltr(x: str) -> str:
    return f"[{x}]{{.ltr}}"


def address(url: str) -> str:
    """The address as text, cut into spans that each fill a line, all linked.
    A file name in a script the book has no letters for is shown by its site."""
    shown = re.sub(r"^https?://", "", url).rstrip("/")
    target = url
    if not url.isascii():
        shown = shown.split("/")[0]
        from urllib.parse import quote
        target = quote(url, safe=":/%")
    parts, line = re.findall(r"(?:%20|[^/\-_%]|%(?!20))*?(?:[/\-_]|%20|$)", shown), ""
    lines = []
    for p in filter(None, parts):
        while len(p) > WIDE:
            p, rest = p[:WIDE], p[WIDE:]
            lines += [line] if line else []
            lines, line, p = lines + [p], "", rest
        if len(line + p) + (line + p).count("www") > WIDE:      # w is a wide letter
            lines.append(line)
            line = ""
        line += p
    lines.append(line)
    return " ".join(f"[{ltr(x)}]({target})" for x in lines if x)


def web(url: str) -> str:
    """The address as plain text that may break after a slash; the link sits on
    the number of the standard (theme/pdf-copytext.lua stops on a link that is
    cut by the end of a line in an English block)."""
    shown = re.sub(r"^https?://", "", url).rstrip("/")
    pieces = []
    for x in re.findall(r"[^/?=]+[/?=]?", shown):
        pieces += re.findall(r"[^-]+-?", x) if len(x) > 25 else [x]
    return "".join(f"{raw('allowbreak{}')}{whole(x)}" for x in pieces)


def raw(tex: str) -> str:
    return "`" + chr(92) + tex + "`{=latex}"


def whole(x: str) -> str:
    """Text that TeX neither hyphenates nor breaks."""
    return raw("mbox{") + x + "`}`{=latex}"


def register(n: int):
    return importlib.import_module(f"companion.ch{n}.register")


def origins(facts) -> list[tuple[dict, str]]:
    """Each fact with its source text; «همان» at the start takes the text above."""
    out, last = [], ""
    for f in facts:
        src = f["src"]
        if re.match("همان(،|$)", src):
            src = last + src[len("همان"):]
        else:
            last = src
        out.append((f, src))
    return out


def fits(pattern: str, fact: dict, src: str) -> bool:
    words, _, ids = pattern.partition("#")
    if fact["id"].split("-")[1] in ids.split(","):
        return True
    words = words.rstrip("|")
    return bool(words and re.search(words, src))


def later(a: str, b: str) -> str:
    order = [NOV, DEC]
    return max(a, b, key=lambda x: order.index(x) if x in order else len(order))


def rows_of(n: int) -> tuple[list[dict], list[dict], list[str]]:
    """Printed rows, facts without an address, and warnings."""
    reg = register(n)
    pairs = origins(reg.FACTS)
    rows, used, warn, hits = [], set(), [], []

    def add(p, label, urls):
        mine = [f for f, src in pairs if fits(p["facts"], f, src)]
        used.update(f["id"] for f in mine)
        hits.append((p, bool(mine)))
        read = p["read"]
        if mine:
            read = mine[0]["read"]
            for f in mine:
                read = later(read, f["read"])
        rows.append(dict(body=p["body"], label=label, urls=urls, read=read, facts=mine))

    def named(row):
        """Name, number and, where the register has it, the original title."""
        more = [x for x in row[1:-1] if x not in ("—", "")]
        return "؛ ".join([row[0]] + [ltr(x) if x.isascii() else x for x in more])

    known = set()
    for p in PLACES[n]:
        if not p["key"]:
            add(p, p["label"], list(p["urls"]))
            continue
        found = [s for s in reg.SOURCES if any(p["key"] in x for x in s)]
        if not found:
            warn.append(f"ch{n}: no register row for a place ({ascii(p['key'])})")
        for s in found[:1]:
            known.add(s)
            full = re.fullmatch(r"\S+\.\w+/\S{4,}", s[-1]) and not p["label"]
            add(p, p["label"] or named(s),
                ["https://" + s[-1]] if full or not p["urls"] else list(p["urls"]))
    for s in reg.SOURCES:
        if s not in known:
            warn.append(f"ch{n}: register row not placed yet: {s[-1]}")
            urls = ["https://" + x for x in re.findall(r"[\w.-]+\.\w{2,}(?:/[^\s,;]*)?", s[-1])]
            rows.append(dict(body="—", label=named(s), urls=urls, read="—", facts=[]))
    first = {}
    for r in rows:
        first.setdefault(r["body"], len(first))
    rows.sort(key=lambda r: first[r["body"]])
    loose = [f | {"src": src} for f, src in pairs if f["id"] not in used]
    for f in loose:
        if f["status"] == VERIFIED or re.search("ماده|بند ", f["src"]):
            warn.append(f"{f['id']}: names a text, but no place in PLACES fits it")
    for p, hit in hits:
        if p["facts"] and not hit:
            warn.append(f"ch{n}: no fact fits the place {ascii(p['key'] or p['urls'][0])}")
    return rows, loose, warn


def number(f: dict) -> int:
    return int(f["id"].split("-")[1])


def ids(facts) -> str:
    """Numbers only; a status is written when it is not «تأییدشده»."""
    out = []
    for status in sorted({f["status"] for f in facts}, key=lambda s: (s != VERIFIED, s)):
        nums = "، ".join(fa(f["id"].split("-")[1]) for f in sorted(facts, key=number) if f["status"] == status)
        out.append(nums if status == VERIFIED else f"{nums} ({status})")
    return "؛ ".join(out) or "—"


def countries() -> tuple[str, list[str]]:
    out, warnings, none = [], [], {}
    for n, name in COUNTRY.items():
        rows, loose, warn = rows_of(n)
        warnings += warn
        code = register(n).FACTS[0]["id"].split("-")[0]
        out += [f"### {name} {{#sec-app-w-ch{n}}}", "",
                f"شماره گزاره‌ها با {ltr(code + '-')} آغاز می‌شود و متنشان در @sec-ch{n}-register است.", "",
                "| ناشر | متن و شماره | نشانی | خوانده‌شده | گزاره‌ها |",
                "|" + "|".join(":" + "-" * k for k in (13, 26, 37, 12, 16)) + "|"]
        body = None
        for r in rows:
            cell = r["body"] if r["body"] != body else ""
            body = r["body"]
            out.append(f"| {cell} | {r['label']} | {' '.join(address(u) for u in r['urls'])} | "
                       f"{r['read']} | {ids(r['facts'])} |")
        out += ["", f": متن‌های {name}، به ترتیب ناشر. {{#tbl-app-w-ch{n}}}", ""]
        # chapter 56 notes apart whether the text was read and whether it is in use today
        unsure = [f for f in register(n).FACTS if f.get("text", "").startswith("بله") and f["status"] != VERIFIED]
        if unsure:
            out += ["متن این گزاره‌ها را خوانده‌ایم، ولی نشانه کافی از کاربرد امروزشان نداریم. برای همین "
                    "«نیازمند تأیید» مانده‌اند: "
                    + "، ".join(fa(f["id"].split("-")[1]) for f in sorted(unsure, key=number)) + ".", ""]
        for f in loose:
            why = next(k for k, words in REASONS if re.search(words, f["src"] + " " + f.get("text", "")))
            none.setdefault(why, {}).setdefault(n, []).append(f)
    out += ["### گزاره‌های بی‌نشانی {#sec-app-w-none}", "",
            "این گزاره‌ها بر متن رسمی تکیه ندارند. در دفتر هر فصل نوشته‌ایم از چه کسی باید پرسید.", "",
            "| چرا نشانی ندارد | " + " | ".join(COUNTRY.values()) + " |",
            "|:---------------------|:--------------------|:--------------------|:--------------------|"]
    for why, _ in REASONS:
        if why in none:
            cells = ["، ".join(fa(f["id"].split("-")[1]) for f in sorted(none[why].get(n, []), key=number)) or "—" for n in COUNTRY]
            out.append(f"| {why} | " + " | ".join(cells) + " |")
    out += ["", ": گزاره‌هایی که متن رسمی آن‌ها در دست نیست یا پاسخ را ندارد. {#tbl-app-w-none}", ""]
    return "\n".join(out), warnings


GROUPS = [("iec", "[IEC]{.ltr}", "کمیسیون بین‌المللی الکتروتکنیک"),
          ("iso", "[ISO]{.ltr} و سندهای مشترک آن", "سازمان بین‌المللی استانداردسازی"),
          ("other", "ناشران دیگر", "")]


def standards_rows() -> list[dict]:
    with open(REGISTER, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def twins(rows) -> dict[str, str]:
    """id of the second entry -> id of the first, from the register's notes."""
    out = {}
    for r in rows:
        m = re.search(r"Alias of (STD-\d+)", r["note"])
        if m:
            out[r["id"]] = m.group(1)
    return out


def group_of(r) -> str:
    body = r["issuing_body"]
    if body.startswith("IEC") and not body.startswith("IECRE"):
        return "iec"
    return "iso" if body.startswith("ISO") else "other"


def natural(text: str) -> list:
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.findall(r"\d+|\D+", text)]


def standards() -> str:
    rows = standards_rows()
    twin = twins(rows)
    shown = [r for r in rows if r["id"] not in twin]
    openrows = set(stdreg.open_items(rows, ("confirm", "check")))
    out = [f"دفتر {fa(len(rows))} ردیف دارد. {fa(len(twin))} سند دو بار ثبت شده است، پس اینجا "
           f"{fa(len(shown))} سند می‌بینید.", ""]
    for key, title, full in GROUPS:
        mine = sorted((r for r in shown if group_of(r) == key), key=lambda r: natural(r["designation"]))
        out += [f"### {title} {{#sec-app-w-{key}}}", ""]
        if full:
            out += [f"ناشر: {full}.", ""]
        out += ["::: {.ltr}", "```{=latex}", chr(92) + "sloppy", "```", ""]
        for r in mine:
            same = [r["id"]] + [a for a, b in twin.items() if b == r["id"]]
            title_text = re.sub(r"\s+-\s+", ": ", r["title"].replace("; ", ", ")).replace("_", chr(92) + "_")
            issuer = ""
            if key == "other" and r["issuing_body"].split(" ")[0] not in r["designation"]:
                issuer = f" {r['issuing_body']}."
            out += [f"[**{r['designation']}**]({r['official_source']}) {title_text}.{issuer} {web(r['official_source'])} "
                    f"({', '.join(whole(x) for x in same)}, {whole('seen ' + r['date_verified'])})", ""]
        out += [":::", ""]
    left = [r for r in shown if r["id"] in openrows]
    out += ["### ردیف‌های نیازمند وارسی {#sec-app-w-open}", "",
            f"کنار {fa(len(left))} سند در دفتر هنوز یک پرسش باز نوشته شده است. پیش از استفاده صفحه ناشر را دوباره ببینید: "
            + "، ".join(ltr(r["designation"]) for r in left) + ".", ""]
    return "\n".join(out)


def build() -> dict[str, str]:
    text, _ = countries()
    return {"_W-countries.qmd": text, "_W-standards.qmd": standards()}


def main() -> None:
    _, warnings = countries()
    OUT.mkdir(exist_ok=True)
    for name, text in build().items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
        print("written:", name, len(text.splitlines()), "lines")
    for w in warnings:
        print("CHECK", w)


if __name__ == "__main__":
    main()
