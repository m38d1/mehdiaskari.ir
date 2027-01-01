#!/usr/bin/env python3
"""
make-sitemap.py — generate sitemap.xml from posts.json + known pages.

Order and priorities mirror the hand-maintained file this replaces:
home, resume page and its two PDFs, blog archive, lab pages, then posts
newest-first.

lastmod is explicit, never guessed:
  * static pages carry their date in STATIC — bump it in the same commit that
    changes the page (the resume page, the lab tools and the home page were
    last touched by v65 on 2027-01-01);
  * a post uses its optional "updated" date in posts.json when one is listed
    (the last real edit) and its published "date" otherwise.

The earlier git-log lookup made `--check` depend on the checkout: a shallow or
fresh clone fell back to the newest post date and reported a stale sitemap for
a file that was correct on the server.

Usage:
    python3 tools/make-sitemap.py            # rewrite sitemap.xml when dirty
    python3 tools/make-sitemap.py --check    # exit 1 when sitemap.xml is stale
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_JSON = ROOT / "posts.json"
SITEMAP = ROOT / "sitemap.xml"
SITE = "https://mehdiaskari.ir"

# (path, changefreq, priority, lastmod)
STATIC = [
    ("/", "weekly", "1.0", "2027-01-01"),
    ("/resume/", "monthly", "0.9", "2027-01-01"),
    ("/resume/Mehdi-Askari-Resume-FA.pdf", "monthly", "0.6", "2027-01-01"),
    ("/resume/Mehdi-Askari-Resume-EN.pdf", "monthly", "0.6", "2027-01-01"),
    ("/blog/all/", "weekly", "0.8", "2026-11-08"),
    ("/lab/", "weekly", "0.8", "2027-01-01"),
    ("/lab/evm/", "weekly", "0.8", "2027-01-01"),
    ("/lab/weight-factor/", "monthly", "0.8", "2027-01-01"),
    ("/project-controls/", "monthly", "0.8", "2026-10-25"),
    ("/claude-academy/", "monthly", "0.8", "2026-11-07"),
]

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def build() -> str:
    data = json.loads(POSTS_JSON.read_text(encoding="utf-8"))
    posts = data.get("posts", [])
    for p in posts:
        if not DATE_RE.match(p.get("date", "")):
            raise SystemExit(f"posts.json: bad date for {p.get('slug')}")
        if "updated" in p and not DATE_RE.match(p.get("updated", "")):
            raise SystemExit(f"posts.json: bad updated date for {p.get('slug')}")

    urls = list(STATIC)
    for p in sorted(posts, key=lambda x: x["date"], reverse=True):
        urls.append((f"/blog/{p['slug']}/", "monthly", "0.7", p.get("updated") or p["date"]))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, freq, prio, lastmod in urls:
        lines += ["  <url>",
                  f"    <loc>{SITE}{path}</loc>",
                  f"    <lastmod>{lastmod}</lastmod>",
                  f"    <changefreq>{freq}</changefreq>",
                  f"    <priority>{prio}</priority>",
                  "  </url>"]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def main():
    want = build()
    have = SITEMAP.read_text(encoding="utf-8") if SITEMAP.exists() else ""
    if "--check" in sys.argv:
        if have != want:
            print("sitemap.xml is stale — run: python3 tools/make-sitemap.py")
            return 1
        # Comparing text alone missed a missing </urlset> for months: crawlers
        # reject the whole file as invalid XML, so verify it parses too.
        try:
            ET.fromstring(have)
        except ET.ParseError as exc:
            print(f"sitemap.xml is not well-formed XML: {exc}")
            return 1
        print("sitemap.xml matches posts.json + pages and is well-formed")
        return 0
    if have != want:
        SITEMAP.write_text(want, encoding="utf-8")
        print("wrote sitemap.xml")
    else:
        print("sitemap.xml already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
