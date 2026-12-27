# Selling the two books: what to upload where

`python tools/make_shop_files.py` collects the finished files in `_shops/learn/` and `_shops/reference/`. The texts to paste stand in `learn.md` and `reference.md` here.

| Shop | File | Cover | Know before you start |
|---|---|---|---|
| Amazon Kindle (KDP) | `book-kindle.epub` | `cover-kindle.jpg` | Persian as an eBook only, no printed book. |
| Google Play Books | `book.epub`, and `book.pdf` if you want | `cover-large.jpg` | The shop's pages say nothing about Persian. Try one book first. |
| Apple Books | `book.epub` | `cover-large.jpg` | Right to left is supported. Persian was not found in the guide: ask Apple first. |
| Kobo | `book.epub` | `cover-large.jpg` | Its help pages could not be read. Check the size limit and Persian there. |
| Microsoft Store | the `.msix` in `_app/`: one app with both books | from the package | Guide: `docs/WINDOWS-APP.md`. |
| Your own site, other shops | `book.pdf`, `book.epub` | `cover-large.jpg` | |

Shop rules were read on 2026-12-24. Read them again on the day you upload.

**Decide or supply yourself**

- **AI question.** KDP asks whether text, pictures or translations were made with AI tools. Answer it truthfully for both books: AI tools wrote text of these books, not only gathered information. Other shops may ask the same.
- **KDP Select.** Do not join while the book can be read free on your website: it demands that the digital book is sold only on Amazon.
- **Price.** The website is free to read. Shops may lower a price to match a free offer elsewhere.
- **ISBN.** Each book, and each format, needs its own if the shop asks for one.
- **Same title.** The books share a title. The subtitle and the cover tell them apart, so fill in the subtitle everywhere.
- **Privacy page for the Microsoft Store:** `privacy.html` on the joint website, ready when you publish the site.
