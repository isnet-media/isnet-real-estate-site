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
    "TLV": "תל אביב–יפו",
}
KINDS = {"recall": "ריקול", "deals": "מבצעים", "prices": "מחירים", "stores": "רשתות וסניפים", "guide": "קנייה חכמה"}
FEED = Path("assets/supermarket-news/items.json")
NEWS = "/supermarket-news/"
NAME = "חדשות הסופרים"
NAV = re.compile(r'(<nav\b[^>]*\bclass="[^"]*\bsuper-category-track\b[^"]*"[^>]*>)(.*?)(</nav>)', re.S)
HOME = re.compile(r'<section\b[^>]*\bid="dealsBlock"[^>]*>')
SITE_STYLE = """
body{margin:0;background:#f6f8fa;color:#142331;font:1rem/1.65 system-ui,Arial,sans-serif}
main,header{max-width:68rem;margin:auto;padding:1.25rem}
a{color:#084d70}h1,h2,h3{line-height:1.3}.super-news-story{max-width:46rem;background:#fff;padding:clamp(1rem,4vw,2.5rem);border-radius:1.25rem;margin-inline:auto}
.super-news-story h1{font-size:clamp(1.8rem,5vw,3rem)}
.super-news-story .sn-art{border-radius:.8rem;margin-block:1.2rem}
.super-news-story figcaption{font-size:.875rem;color:#465955}
"""
MAGAZINE = """
.super-news-strip{box-sizing:border-box;margin:clamp(1.5rem,5vw,3rem) 0;padding:clamp(1rem,3vw,2rem);background:#edf5ef;color:#142d2a;border:1px solid #d7e7da;border-radius:1.4rem}
.sn-head{display:flex;align-items:end;justify-content:space-between;gap:1rem;flex-wrap:wrap;margin-bottom:1rem}
.sn-head h1,.sn-head h2,.sn-head p{margin:0;color:inherit}
.sn-head h2,.sn-head h1{font-size:clamp(1.65rem,4vw,2.65rem);line-height:1.1;margin-block:.25rem}
.sn-head .sn-kicker{color:#27634f;text-transform:none;font-size:.9rem;font-weight:750;letter-spacing:.035em}
.sn-all{display:inline-flex;align-items:center;min-height:2.75rem;padding:0 .9rem;border:1px solid #46735f;border-radius:.65rem;color:#174a3a;font-weight:750;text-decoration:none;background:#fff}
.super-news-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.75rem;align-items:stretch}
.super-news-card{background:#fff;border:1px solid #dce7e0;border-radius:1rem;overflow:hidden;min-width:0;display:flex;flex-direction:column}
.super-news-card:focus-within{outline:2px solid #19684c;outline-offset:2px}
.super-news-card.sn-lead{grid-row:span 2}
.super-news-card.sn-only{grid-column:1/-1}
.super-news-card.sn-alert{border-color:#b3565e}
.sn-art{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.super-news-card:not(.sn-lead) .sn-art{aspect-ratio:2.75}
.super-news-card .sn-copy{padding:.9rem 1rem 1rem;color:#142d2a}
.super-news-card h3,.super-news-card p{margin:0}
.super-news-card h3{margin-block:.4rem;line-height:1.2;font-size:clamp(1rem,2.3vw,1.3rem)}
.super-news-card.sn-lead h3{font-size:clamp(1.3rem,3.2vw,2.05rem)}
.super-news-card a{color:#153b32;text-underline-offset:.17em}
.super-news-meta{color:#395652;font-size:.875rem}
.sn-label{display:inline-block;background:#e7f2e9;color:#244e40;padding:.12rem .5rem;border-radius:.35rem;font-weight:750}
.sn-alert .sn-label,.sn-label.sn-alert-label{background:#ffe1df;color:#80212b}
.sn-credit{margin:.5rem 0;font-size:.875rem;color:#465955}
@media(max-width:700px){.super-news-grid{grid-template-columns:minmax(0,1fr)} .super-news-card.sn-lead{grid-row:auto} .super-news-card:not(.sn-lead){display:grid;grid-template-columns:minmax(0,1fr) minmax(6rem,.52fr)} .super-news-card:not(.sn-lead) .sn-art{grid-column:2;grid-row:1;height:100%;aspect-ratio:auto} .super-news-card:not(.sn-lead) .sn-copy{grid-area:1/1} .super-news-card .sn-copy{padding:.7rem .8rem} }
@media(max-width:340px){.super-news-card:not(.sn-lead){display:flex}.super-news-card:not(.sn-lead) .sn-art{aspect-ratio:2.5}}
"""
MAGAZINE += """
/* Scoped editorial layout: intrinsic image dimensions must never size a card. */
.super-news-strip,.super-news-strip *,.super-news-story,.super-news-story *{box-sizing:border-box}
.super-news-strip{width:100%;max-width:100%;min-width:0;background:#fff;border:0;border-top:4px solid #147b6e;border-radius:0;padding:clamp(12px,2vw,24px);margin:24px 0}
.super-news-strip .super-news-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;align-items:stretch;width:100%;min-width:0}
.super-news-strip .super-news-card{display:flex;flex-direction:column;grid-row:auto;min-width:0;width:100%;max-width:100%;overflow:hidden;border:1px solid #dce4e0;border-radius:12px;padding:0;margin:0;background:#fff}
.super-news-strip .super-news-card.sn-only{grid-column:1/-1;max-width:420px}
.super-news-strip .super-news-card .sn-art,.super-news-story .sn-art{display:block;width:100%!important;max-width:100%!important;height:auto!important;aspect-ratio:16/9!important;object-fit:contain!important;margin:0;min-width:0;background:#edf3f0}
.super-news-strip .super-news-card .sn-copy{min-width:0;width:100%;padding:14px;overflow-wrap:anywhere;white-space:normal}
.super-news-strip .super-news-card h3,.super-news-strip .super-news-card.sn-lead h3{font-size:clamp(18px,1.6vw,23px);line-height:1.3;margin:8px 0;font-weight:800;white-space:normal}
.super-news-strip .super-news-card h3 a{color:#142d2a;text-decoration:none;white-space:normal}
.super-news-strip .super-news-card h3 a:hover{text-decoration:underline}
.super-news-strip .super-news-card p{font-size:15px;line-height:1.55;white-space:normal}
.super-news-strip .super-news-card .super-news-meta{font-size:13px}
.super-news-strip .super-news-card.sn-alert{border-top:4px solid #a32832}
.super-news-story figure{margin:20px 0}
@media(max-width:900px){.super-news-strip .super-news-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.super-news-strip .super-news-grid{grid-template-columns:minmax(0,1fr)}.super-news-strip .super-news-card{max-width:100%}}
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
        if it.get("image") is not None:
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}\.svg", it["image"]) or not it.get("imageAlt", "").strip():
                raise ValueError("Invalid supermarket editorial illustration")
            if not (path.parent / it["image"]).is_file():
                raise ValueError("Missing supermarket editorial illustration")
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
    extra = " sn-alert-label" if it["kind"] == "recall" else ""
    return f'<p class="super-news-meta"><span class="sn-label{extra}">{KINDS[it["kind"]]}</span> · <time datetime="{stamp.isoformat()}">{stamp:%d.%m.%Y}</time></p>'


def artwork(it, lead=False):
    if not it.get("image"):
        return ""
    loading = "eager" if lead else "lazy"
    return (f'<img class="sn-art" src="/assets/supermarket-news/{it["image"]}"'
            f' alt="{escape(it["imageAlt"], quote=True)}" width="960" height="540" loading="{loading}" decoding="async">')


def cards(items):
    if not items:
        return '<p>כאן יופיעו עדכוני צרכנות על הקנייה בסופר.</p>'
    parts = []
    for i, it in enumerate(items):
        extra = (" sn-lead" if i == 0 else "") + (" sn-only" if len(items) == 1 else "")
        if it["kind"] == "recall":
            extra += " sn-alert"
        parts.append(f'<article class="super-news-card{extra}">{artwork(it, i == 0)}<div class="sn-copy">{meta(it)}'
                     f'<h3><a href="{NEWS}{it["slug"]}/">{escape(it["title"])}</a></h3>'
                     f'<p>{escape(it["summary"])}</p></div></article>')
    return '<div class="super-news-grid">' + ''.join(parts) + '</div>'


def document(title, content, *, canonical=None, noindex=False):
    canon = f'<link rel="canonical" href="https://isnet.co.il{canonical}">' if canonical else ""
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    return ('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title>{canon}{robots}'
            f'<link rel="stylesheet" href="{NEWS}news.css?v=20261214b"><style>{SITE_STYLE + MAGAZINE}</style></head><body>{content}</body></html>\n')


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
    (output / NEWS.strip("/") / "news.css").write_text(SITE_STYLE + MAGAZINE, encoding="utf-8")
    for it in items:
        if it["scope"] == "local" and not set(it["cities"]) & EDITIONS.keys():
            continue
        url = NEWS + it["slug"] + "/"
        body = "".join(f'<p>{escape(p)}</p>' for p in it["body"])
        nav = ' · '.join(f'<a href="/SUPER.{c}/news/">{place}</a>' for c, place in EDITIONS.items()
                         if it["scope"] == "national" or c in it["cities"])
        picture = ('<figure>' + artwork(it, True) + '<figcaption>גרפיקה מקורית · חדשות הסופרים</figcaption></figure>') if it.get("image") else ""
        write(output, url, document(it["title"], f'<header>{nav}</header>'
            f'<main><article class="super-news-story">{meta(it)}<h1>{escape(it["title"])}</h1>'
            f'<p><strong>{escape(it["summary"])}</strong></p>{picture}{body}'
            f'<p class="super-news-meta">מקור: {escape(it["sourceName"])}</p></article></main>', canonical=url))

    for city, place in EDITIONS.items():
        base = "/SUPER." + city + "/"
        folder = output / base.strip("/")
        separate_host = city == "TLV"
        if not separate_host and not (folder / "index.html").is_file():
            continue
        url = base + "news/"
        items_for_city = stories(items, city)
        supermarket_home = base
        write(output, url, document(f"{NAME} | {place}",
            f'<header><a href="{supermarket_home}">מחירי הסופר · {place}</a></header>'
            f'<main><section class="super-news-strip"><div class="sn-head"><div><p class="sn-kicker">צרכנות | {place}</p><h1>{NAME}</h1><p>ריקולים, מבצעים ועדכונים לקניות בסופר.</p></div></div>'
            f'{cards(items_for_city)}</section></main>', canonical=url))
        if separate_host:
            # Serve the central edition directly; do not send readers to stale prices.
            status_path = root / "SUPER.TLV/data/refresh-status.json"
            status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else {}
            dates = [str(b.get("previous_file_date", "")) for b in status.get("branches", []) if b.get("previous_file_date")]
            stamp = escape(min(dates)) if dates else "לא זמין"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "index.html").write_text(document("הסופרים של תל אביב", 
                '<header><h1>הסופרים של תל אביב</h1><a href="/">ישראל נט</a></header>'
                '<main><section class="super-news-strip"><h2>השוואת מחירים</h2>'
                '<p role="status">השוואת המחירים מושהית עד להשלמת אימות המחירונים העדכניים. '
                f'תאריך מחירון קודם: {stamp}. אין להסתמך עליו לקנייה היום.</p></section>'
                f'<section class="super-news-strip"><div class="sn-head"><h2>{NAME}</h2><a class="sn-all" href="{url}">לכל חדשות הסופרים</a></div>'
                f'{cards(items_for_city[:5])}</section></main>', canonical=base), encoding="utf-8")
            continue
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
                         f'<div class="sn-head"><div><p class="sn-kicker">צרכנות | {place}</p><h2 id="super-news-title">{NAME}</h2>'
                         f'<p>ריקולים, מבצעים ועדכונים לקנייה בסופר.</p></div><a class="sn-all" href="{url}">לכל חדשות הסופרים</a></div>'
                         f'{cards(items_for_city[:5])}</section>')
                html, home_count = HOME.subn(lambda m: strip+m[0], html, count=1)
                if not home_count:
                    raise ValueError(f"Cannot find supermarket home view in {base}")
                # Scope shared stylesheet to the cards so the established supermarket theme is unchanged.
                html = html.replace("</head>", "<style>"+MAGAZINE+"</style></head>", 1)
            page.write_text(html, encoding="utf-8")
