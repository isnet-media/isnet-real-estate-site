"""Local data and branding for the canonical Ashdod design."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "events-preview"
CITY = ROOT / "beer-sheva"
SLUG = "beer-sheva"
BRAND = "באר שבע נט"


# Optional campaign by placement. Each entry has desktop, mobile, alt, and href.
# Creatives are displayed at 970×120 on desktop and 320×100 on mobile.
BANNERS = {}


def add_banner(content, placement, anchor):
    from html import escape

    campaign = BANNERS.get(placement)
    if campaign:
        desktop, mobile, alt, href = (
            escape(campaign[key], quote=True) for key in ("desktop", "mobile", "alt", "href")
        )
        creative = (
            f'<a class="bsBanner__creative" href="{href}" rel="sponsored">'
            f'<picture><source media="(max-width: 600px)" srcset="{mobile}" width="320" height="100">'
            f'<img src="{desktop}" alt="{alt}" width="970" height="120" decoding="async"></picture></a>'
        )
        visibility = ""
        preview = ""
    else:
        creative = '<div class="bsBanner__creative bsBanner__sample">שטח פרסום <span>תצוגה מקדימה</span></div>'
        visibility = " hidden"
        preview = (
            '<script>if(new URLSearchParams(location.search).get("banner-preview")==="1")'
            'document.currentScript.previousElementSibling.hidden=false;</script>'
        )

    css = """
.bsBanner[hidden]{display:none}
.bsBanner{box-sizing:border-box;width:min(calc(100% - 24px),970px);margin:24px auto;color:#e2c68b}
.bsBanner__label{display:block;margin:0 4px 5px;font-size:.75rem;color:#c6b894}
.bsBanner__creative{display:grid;align-items:center;overflow:hidden;border:1px solid #77623e;
border-radius:14px;background:#191d27;box-shadow:0 8px 24px #0002}
.bsBanner__creative:focus-visible{outline:2px solid #efcc85;outline-offset:3px}
.bsBanner img{display:block;width:100%;height:auto}
.bsBanner__sample{min-height:110px;justify-items:center;align-content:center;gap:5px;
background:linear-gradient(115deg,#222532,#1b1d25 65%,#30291f);font-size:1.05rem;font-weight:700}
.bsBanner__sample span{font-size:.75rem;font-weight:400;color:#d1c6ad}
@media(max-width:600px){.bsBanner{width:min(calc(100% - 16px),320px);margin:18px auto}
.bsBanner__sample{min-height:98px}}
"""
    banner = (
        f'<aside class="bsBanner" aria-label="פרסומת"{visibility}>'
        f'<span class="bsBanner__label">פרסומת</span>{creative}</aside>{preview}'
    )
    if anchor not in content:
        raise ValueError(f"Missing Beer Sheva banner anchor for {placement}")
    return content.replace("</head>", f"<style>{css}</style></head>", 1).replace(anchor, banner + anchor, 1)


def decorate(content, name, suffix):
    content = content.replace("בראשון לציון", "בבאר שבע").replace("ראשון לציון", "באר שבע")
    content = content.replace("לגלות תרבות בראשון", "לגלות תרבות בבאר שבע")
    content = content.replace("discover-ashdod", "discover-beer-sheva")
    content = content.replace("rishonet-dark.svg", "b7net-dark.svg")
    content = content.replace("הים, התרבות, הטבע והפינות שעוד לא הכרתם.", "התרבות, הטבע והפינות שעוד לא הכרתם.")
    content = content.replace('cityEvents(\'ashdod\')', 'cityEvents(\'beer-sheva\')')
    content = content.replace("cityEvents('rishon-lezion')", "Promise.resolve({events:[]})")
    content = content.replace('location.pathname.includes("/rishon-lezion/")?"rishon-lezion":"ashdod"', '"beer-sheva"')
    if name == "saturday.js":
        content = content.replace("fetch('../ashdod/data/cinema.json'", "fetch('data/cinema.json'")
    if suffix == ".html":
        content = re.sub(r'<a\b[^>]*href="places\.html\?category=beaches"[^>]*>[\s\S]*?</a>', "", content)
        content = content.replace("assets/branding/site-logo.png", "assets/branding/what-to-do-beer-sheva-dark.svg")
    if name == "category-landing.css":
        content += "\n@media(max-width:600px){html,body{overflow-x:clip}}\n"
    if name == "index.html":
        canonical = (ROOT / "ashdod/index.html").read_text()
        match = re.search(r'<a\b[^>]*\bculinaryHomepageFeature\b[^>]*>[\s\S]*?</a>', canonical)
        if match:
            card = match[0].replace(' data-ashdod-culinary=""', '').replace(" data-ashdod-culinary", "")
            content, count = re.subn(
                r'(<a\b[^>]*\bsaturdayHomepageFeature\b[^>]*>[\s\S]*?</a>)',
                lambda anchor: anchor[0] + card,
                content,
                count=1,
            )
            if count != 1:
                raise ValueError("Missing Saturday card in the Beer Sheva guide")
    if name == "index.html":
        content = add_banner(content, "home", '<section aria-label="כל האפשרויות לבילוי בבאר שבע"')
    elif name == "category.html":
        content = add_banner(content, "category", '<section id="cards"')
    return content


def build_food(check=False):
    from sync_event_city_views import localize, TARGETS

    items = json.loads((CITY / "data/restaurants.json").read_text())["items"]
    illustrations = "../kiryat-gat/assets/food/"
    illustration = illustrations + "home-illustration.jpg"
    kinds = {"cafe": "cafe", "italian": "italian", "asian": "asian", "meat": "grill", "bar": "street"}
    cards = []
    for item in items:
        # The directory lists businesses, but does not grant image reuse.
        cards.append(dict(item, image=illustrations + kinds.get(item["kind"], "home") + "-illustration.jpg",
                          credit="תמונת המחשה", image_alt="תמונת המחשה", city=SLUG,
                          kosher="יש לבדוק מול המקום", kosherVerified=False, saturdayVerified=False))
    files = {}
    changed = []
    for name in ("restaurants.js", "restaurants.css", "restaurants.html"):
        src = ROOT / "ashdod" / name
        content = src.read_text()
        if name == "restaurants.js":
            packed = json.dumps(cards, ensure_ascii=False, separators=(",", ":"))
            content = re.sub(r"^const places=.*?;$", lambda _: "const places=" + packed + ";",
                             content, count=1, flags=re.M)
        content = localize(content, name, TARGETS[SLUG], src.suffix)
        content = content.replace("ashdodnet.com", "www.b7net.co.il").replace("isnet-ashdod-food", "isnet-beer-sheva-food")
        content = re.sub(r'(?:\.\./ashdod/)?assets/restaurants/[^"\s\'\)]+', illustration, content)
        if name == "restaurants.js":
            content = content.replace("נבדק ב־19.10.2026.", "נבדק ב־'+esc(p.checked_at)+'.")
            content = content.replace("Object.entries(kinds).map", "Object.entries(kinds).filter(([k])=>k==='all'||places.some(p=>p.kind===k)).map")
        if name == "restaurants.html":
            content = re.sub(r'<meta[^>]*property="og:image"[^>]*>', "", content)
            text = {
                "עיר של ים.": "עיר של טעמים.",
                "ים אחד.": "עיר אחת.",
                "עם הפנים לים": "עם המשפחה",
                "ים תיכון. שולחן פתוח.": "באר שבע. שולחן פתוח.",
                "נוף, בריזה ושולחן טוב": "ארוחה, קפה ושולחן טוב",
                "מהדגים של הנמל לקפה של הבוקר, מארוחה טובה לערב שנשארים בו עוד קצת. בואו למצוא את המקום שלכם.": "מסעדות, בתי קפה ואוכל מקומי בבאר שבע, מהעיר העתיקה ועד השכונות.",
                "צילום: אתר Kira Rooftop": "תמונת המחשה",
                "האווירה בקירה רופטופ בבאר שבע": "תמונת המחשה של בית קפה",
                'data-mood="sea"': 'data-mood="family"',
                'value="sea"': 'value="family"',
            }
            for old, new in text.items():
                content = content.replace(old, new)
            for filename, body in files.items():
                version = hashlib.sha256(body.encode()).hexdigest()[:12]
                content = re.sub(re.escape(filename) + r'(?:\?v=[^"\s]+)?', filename + "?v=" + version, content)
        files[name] = content
        path = CITY / name
        if not path.exists() or path.read_text() != content:
            changed.append(name)
            if not check:
                path.write_text(content)
    return changed
