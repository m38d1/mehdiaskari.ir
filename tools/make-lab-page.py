#!/usr/bin/env python3
"""
make-lab-page.py — build an interactive tool page under /lab/ from the same
skeleton the blog uses, so the header, theme toggle, language toggle and
command palette can never drift from the rest of the site.

The page body comes from a "main part" file (everything between <main> and
</main>), which keeps the shared chrome machine-generated and the tool markup
hand-written.

The template's blog article schema (data-entity="article") is stripped: it
belongs to whichever post the template was built from and was showing up as a
BlogPosting for the wrong article on every /lab/ page. Each tool gets its own
WebApplication node (or CollectionPage for the landing page) plus a
BreadcrumbList that matches the page it is on.

Usage:
    python3 tools/make-lab-page.py weight-factor \
        --title "ماشین‌حساب ضریب وزن (W.F)" \
        --description "توضیح متا" \
        --main lab/weight-factor/_main.part

Re-running overwrites the page (idempotent for the chrome, the main part is
re-read each time).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "tools" / "post-template.html"

CSS_ANCHOR = '<link rel="stylesheet" href="/components.css">'
JS_ANCHOR = '  <script src="/components.js" defer></script>'
COVER_JS = '<script src="/cover.js" defer></script>'
PUBLISHED = '<meta property="article:published_time" content="{{DATE_ISO}}">'

# The blog article schema inside the shared template belongs to the post it was
# taken from — never to a tool page.
TEMPLATE_LD = re.compile(r'<script type="application/ld\+json" data-entity="article">.*?</script>\n?', re.S)

SITE = "https://mehdiaskari.ir"

JSONLD = """<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "WebApplication",
  "@id": "{url}#app",
  "name": "{title}",
  "url": "{url}",
  "description": "{desc}",
  "applicationCategory": "BusinessApplication",
  "operatingSystem": "Any",
  "inLanguage": "fa",
  "browserRequirements": "Requires JavaScript",
  "isAccessibleForFree": true,
  "offers": { "@type": "Offer", "price": "0", "priceCurrency": "IRR" },
  "author": { "@type": "Person", "name": "Mehdi Askari", "alternateName": "مهدی عسکری", "url": "https://mehdiaskari.ir/" },
  "publisher": { "@type": "Organization", "name": "Mehdi Askari", "url": "https://mehdiaskari.ir/", "logo": { "@type": "ImageObject", "url": "https://mehdiaskari.ir/icon.svg" } },
  "isPartOf": { "@type": "WebSite", "name": "Mehdi Askari", "url": "https://mehdiaskari.ir/" },
  "about": { "@type": "{about_type}", "name": "{about_name}", "url": "{about_url}" }
}
</script>"""

COLLECTION_LD = """<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "CollectionPage",
  "name": "{title}",
  "url": "{url}",
  "description": "{desc}",
  "inLanguage": "fa",
  "isPartOf": { "@type": "WebSite", "name": "Mehdi Askari", "url": "https://mehdiaskari.ir/" },
  "mainEntity": {
    "@type": "ItemList",
    "itemListElement": [
      { "@type": "ListItem", "position": 1,
        "name": "ماشین‌حساب ضریب وزن (W.F) — سهم از والد و سهم از کل",
        "url": "https://mehdiaskari.ir/lab/weight-factor/" },
      { "@type": "ListItem", "position": 2,
        "name": "داشبورد EVM — CPI، SPI، EAC و منحنی S",
        "url": "https://mehdiaskari.ir/lab/evm/" }
    ]
  }
}
</script>"""

# What each tool is about, so its schema points at its own subject instead of
# the weight-factor article that used to be copied onto every lab page.
ABOUT = {
    "weight-factor": ("Article", "محاسبه ضریب وزن (W.F) و پیشرفت وزنی",
                      "https://mehdiaskari.ir/blog/weight-factor-excel-msp/"),
    "evm": ("Thing", "Earned Value Management (EVM)",
            "https://en.wikipedia.org/wiki/Earned_value_management"),
}

# Third breadcrumb step per tool; the landing page stops at «آزمایشگاه».
CRUMB = {
    "weight-factor": "ماشین‌حساب ضریب وزن (W.F) — سهم از والد و سهم از کل",
    "evm": "داشبورد EVM — CPI، SPI، EAC و منحنی S",
}


def breadcrumb_ld(page_url, crumb_name):
    """خانه > آزمایشگاه [> tool] — never the blog article the template carried."""
    items = [("خانه", SITE + "/"), ("آزمایشگاه", SITE + "/lab/")]
    if crumb_name:
        items.append((crumb_name, page_url))
    rows = []
    for i, (name, item) in enumerate(items, 1):
        rows.append('    {\n      "@type": "ListItem",\n      "position": %d,\n'
                    '      "name": %s,\n      "item": "%s"\n    }%s'
                    % (i, json.dumps(name, ensure_ascii=False), item,
                       ',' if i < len(items) else ''))
    return ('<script type="application/ld+json">\n{\n'
            '  "@context": "https://schema.org",\n'
            '  "@type": "BreadcrumbList",\n'
            '  "@id": "%s#breadcrumb",\n'
            '  "itemListElement": [\n%s\n  ]\n}\n</script>\n'
            % (page_url, '\n'.join(rows)))


def build(slug, title, description, main_path, with_js=True, with_jsonld=True,
              collection=False, engine='wf-engine.js'):
    tpl = TEMPLATE.read_text(encoding='utf-8')
    main = Path(main_path).read_text(encoding='utf-8').strip()

    # the template's opening tag carries attributes (<main id="main" …>),
    # so a bare split on '<main>' silently kept the whole template as the head
    head = re.split(r'<main[^>]*>', tpl, maxsplit=1)[0]
    tail = '<footer' + tpl.split('<footer')[1]

    lab_url = 'https://mehdiaskari.ir/lab/' if slug == 'index' else f'https://mehdiaskari.ir/lab/{slug}/'
    head = head.replace('https://mehdiaskari.ir/blog/{{SLUG}}/', lab_url)
    head = head.replace('{{TITLE}}', title).replace('{{DESCRIPTION}}', description)
    head = head.replace('<meta property="og:type" content="article">',
                        '<meta property="og:type" content="website">')
    head = head.replace(PUBLISHED, '')
    head = head.replace(COVER_JS + '\n', '')
    head = TEMPLATE_LD.sub('', head)

    if CSS_ANCHOR not in head or JS_ANCHOR not in head:
        sys.exit('template anchors changed — update tools/make-lab-page.py')

    head = head.replace(CSS_ANCHOR, CSS_ANCHOR + '\n  <link rel="stylesheet" href="/lab/lab.css">')
    if with_js:
        scripts = (JS_ANCHOR +
                   f'\n  <script src="/lab/{engine}" defer></script>' +
                   f'\n  <script src="/lab/{slug}/app.js" defer></script>')
        head = head.replace(JS_ANCHOR, scripts)

    if with_jsonld:
        page_url = 'https://mehdiaskari.ir/lab/' if slug == 'index' \
                   else f'https://mehdiaskari.ir/lab/{slug}/'
        crumb_name = None if slug == 'index' else CRUMB.get(slug, title)
        about_type, about_name, about_url = ABOUT.get(
            slug, ('Thing', title, page_url))
        template_ld = COLLECTION_LD if collection else JSONLD
        ld = (template_ld.replace('{title}', title)
                          .replace('{slug}', slug)
                          .replace('{url}', page_url)
                          .replace('{desc}', description)
                          .replace('{about_type}', about_type)
                          .replace('{about_name}', about_name)
                          .replace('{about_url}', about_url))
        bc = breadcrumb_ld(page_url, crumb_name)
        head = head.replace('</head>', bc + '  ' + ld + '\n</head>')

    out = head + main + '\n\n' + tail
    # slug "index" is the /lab/ landing page itself, not /lab/index/
    dest = ROOT / 'lab' / ('index.html' if slug == 'index' else Path(slug) / 'index.html')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding='utf-8')
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slug')
    ap.add_argument('--title', required=True)
    ap.add_argument('--description', required=True)
    ap.add_argument('--main', required=True)
    ap.add_argument('--no-js', action='store_true',
                    help='omit wf-engine.js and lab/<slug>/app.js (for the landing page)')
    ap.add_argument('--no-jsonld', action='store_true', help='omit the WebApplication block')
    ap.add_argument('--engine', default='wf-engine.js',
                    help='shared engine file under /lab/ that this tool loads')
    ap.add_argument('--collection', action='store_true',
                    help='emit CollectionPage + ItemList instead of WebApplication (the /lab/ index)')
    a = ap.parse_args()
    dest = build(a.slug, a.title, a.description, a.main,
                 with_js=not a.no_js, with_jsonld=not a.no_jsonld, collection=a.collection,
                 engine=a.engine)
    print(f'wrote {dest.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
