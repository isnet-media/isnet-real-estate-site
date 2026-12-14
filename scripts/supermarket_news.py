"""Render one verified supermarket editorial feed, independent of price collection."""
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

EDITIONS = {
    "ASHDOD": "אשדוד", "YAVNE": "יבנה", "KGAT": "קריית גת",
    "RISHON": "ראשון לציון", "HOLON": "חולון", "BATYAM": "בת ים",
}
KINDS = {"recall": "ריקול", "deals": "מבצעים", "prices": "מחירים", "stores": "רשתות וסניפים", "guide": "קנייה חכמה"}
FEED = Path("assets/supermarket-news/items.json")
NEWS = "/supermarket-news/"
NAME = "חדשות הסופרים"
NAV = re.compile(r'(<nav\b[^>]*\bclass="[^"]*\bsuper-category-track\b[^"]*"[^>]*>)(.*?)(</nav>)', re.S)
HOME = re.compile(r'<section\b[^>]*\bid="dealsBlock"[^>]*>')
STYLE = """
body{margin:0;background:#f6f8fa;color:#142331;font:1rem/1.65 system-ui,Arial,sans-serif}
main,header{max-width:68rem;margin:auto;padding:1.25rem}
a{color:#084d70}h1,h2,h3{line-height:1.3}.super-news-grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,17rem),1fr))}
.super-news-card{padding:1.15rem;border:1px solid #dce5ea;background:#fff;border-radius:.8rem;display:grid;align-content:start;gap:.5rem}
.super-news-card h3,.super-news-card p{margin:0}.super-news-meta{color:#344e5d;font-size:.95rem}
.super-news-icon{display:block;width:3rem;height:3rem;background:#e9f2f8;border-radius:.5rem;padding:.35rem}
.super-news-story{max-width:44rem;background:#fff;padding:clamp(1rem,4vw,2.5rem);border-radius:.9rem}
"""
ICON = '<svg class="super-news-icon" viewBox="0 0 40 40" role="img" aria-label="סימון עדכון צרכני"><path d="M6 12h28v21H6zM13 12V8h14v4M11 20h18M11 26h12" fill="none" stroke="#125374" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def feed(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("items"), list):
        raise ValueError("Invalid supermarket editorial feed")
    keys, slugs, sources = set(), set(), set()
    for it in data["items"]:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", it["slug"]):
            raise ValueError("Invalid supermarket story slug")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", it["id"]):
            raise ValueError("Invalid stable supermarket story key")
        url = urlsplit(it["source"])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("Invalid supermarket story source")
        if it["id"] in keys or it["slug"] in slugs or (it["source"], it["title"]) in sources:
            raise ValueError("Duplicate supermarket story")
        keys.add(it["id"]); slugs.add(it["slug"]); sources.add((it["source"], it["title"]))
        if it["kind"] not in KINDS or not it["title"].strip() or not it["summary"].strip() or not it["sourceName"].strip():
            raise ValueError("Incomplete supermarket story")
        if not isinstance(it["body"], list) or not it["body"] or not all(isinstance(p, str) and p.strip() for p in it["body"]):
            raise ValueError("Missing supermarket story body")
        date.fromisoformat(it["published"])
        cities = it["cities"]
        if not isinstance(cities, list) or len(cities) != len(set(cities)):
            raise ValueError("Invalid supermarket story cities")
        if it["scope"] == "national":
            if cities:
                raise ValueError("National supermarket story has a local restriction")
        elif it["scope"] != "local" or not cities or not set(cities) <= EDITIONS.keys() | {"TLV"}:
            raise ValueError("Local supermarket story has invalid cities")
    return sorted(data["items"], key=lambda it: (it["published"], it["id"]), reverse=True)


def stories(items, city):
    return [it for it in items if it["scope"] == "national" or city in it["cities"]]


def meta(it):
    stamp = date.fromisoformat(it["published"])
    return f'<p class="super-news-meta">{KINDS[it["kind"]]} · <time datetime="{stamp.isoformat()}">{stamp:%d.%m.%Y}</time></p>'


def cards(items):
    if not items:
        return '<p>כאן יופיעו עדכוני צרכנות מאומתים הנוגעים לקנייה בסופר.</p>'
    return '<div class="super-news-grid">' + ''.join(
        f'<article class="super-news-card">{ICON}{meta(it)}'
        f'<h3><a href="{NEWS}{it["slug"]}/">{escape(it["title"])}</a></h3>'
        f'<p>{escape(it["summary"])}</p></article>' for it in items
    ) + '</div>'


def document(title, content, *, canonical=None):
    canon = f'<link rel="canonical" href="https://isnet.co.il{canonical}">' if canonical else ""
    return ('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title>{canon}'
            f'<link rel="stylesheet" href="{NEWS}news.css"></head><body>{content}</body></html>\n')


def write(output, url, value):
    target = output / url.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError(f"Supermarket news must not replace an existing page: {url}")
    target.write_text(value, encoding="utf-8")


def stage_news(root, output):
    path = root / FEED
    if not path.is_file():
        return
    items = feed(path)
    (output / NEWS.strip("/")).mkdir(exist_ok=True)
    (output / NEWS.strip("/") / "news.css").write_text(STYLE, encoding="utf-8")
    for it in items:
        if it["scope"] == "local" and not set(it["cities"]) & EDITIONS.keys():
            continue
        url = NEWS + it["slug"] + "/"
        body = "".join(f'<p>{escape(p)}</p>' for p in it["body"])
        nav = ' · '.join(f'<a href="/SUPER.{c}/news/">{place}</a>' for c, place in EDITIONS.items()
                         if it["scope"] == "national" or c in it["cities"])
        write(output, url, document(it["title"], f'<header>{nav}</header>'
            f'<main><article class="super-news-story">{ICON}{meta(it)}<h1>{escape(it["title"])}</h1>'
            f'<p><strong>{escape(it["summary"])}</strong></p>{body}'
            f'<p class="super-news-meta">מקור: {escape(it["sourceName"])}</p></article></main>', canonical=url))

    for city, place in EDITIONS.items():
        base = "/SUPER." + city + "/"
        folder = output / base.strip("/")
        if not (folder / "index.html").is_file():
            continue
        url = base + "news/"
        items_for_city = stories(items, city)
        write(output, url, document(f"{NAME} | {place}",
            f'<header><a href="{base}">מחירי הסופר · {place}</a></header>'
            f'<main><h1>{NAME}</h1><p>ריקולים, מבצעים ועדכונים לקניות בסופר ב{place} וברשתות המזון.</p>'
            f'{cards(items_for_city)}</main>', canonical=url))
        for page in sorted(folder.rglob("*.html")):
            dirs = page.relative_to(folder).parts[:-1]
            if "assets" in dirs or "news" in dirs:
                continue
            html = page.read_text(encoding="utf-8")
            def menu(match):
                link = (f'<a href="{url}" class="super-category" data-super-category="news">'
                        '<span class="super-category-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                        'stroke-width="1.7" stroke-linecap="round" aria-hidden="true">'
                        '<path d="M4 5h16v14H4zM8 9h8M8 13h8M8 16h4"/></svg></span>'
                        f'<span>{NAME}</span></a>')
                after_deals = re.search(r'<a\b[^>]*data-super-category="deals"[^>]*>.*?</a>', match[2], re.S)
                pos = after_deals.end() if after_deals else len(match[2])
                return match[1] + match[2][:pos] + link + match[2][pos:] + match[3]
            html, n = NAV.subn(menu, html, count=1)
            if not n:
                if not dirs and page.name == "index.html":
                    raise ValueError(f"Cannot find supermarket navigation in {base}")
                continue
            if not dirs and page.name == "index.html":
                strip = (f'<section class="super-news-strip" aria-labelledby="super-news-title">'
                         f'<h2 id="super-news-title"><a href="{url}">{NAME}</a></h2>{cards(items_for_city[:3])}</section>')
                html, home_count = HOME.subn(lambda m: strip+m[0], html, count=1)
                if not home_count:
                    raise ValueError(f"Cannot find supermarket home view in {base}")
                # Scope shared stylesheet to the cards so the established supermarket theme is unchanged.
                card_css = STYLE[STYLE.index(".super-news-grid") : STYLE.index(".super-news-story")]
                html = html.replace("</head>", "<style>.super-news-strip{margin:1.5rem 0;padding:1rem}"+card_css+"</style></head>", 1)
            page.write_text(html, encoding="utf-8")
