"""Local data and branding for the canonical Ashdod design."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "events-preview"
CITY = ROOT / "beer-sheva"
SLUG = "beer-sheva"
BRAND = "באר שבע נט"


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
    return content


RESTAURANT_ARCHIVE_PHOTOS = {
    "הבגאט של אורי": {
        "image": "https://www.b7net.co.il/File/560613.jpg",
        "credit": "הבאגט של אורי, ארכיון באר שבע נט",
        "image_alt": "חזית הבאגט של אורי בבאר שבע",
    },
    "קבב אמונה": {
        "image": "https://www.b7net.co.il/File/559361.jpeg",
        "credit": "קבב אמונה באר שבע",
        "image_alt": "מנות על שולחן בקבב אמונה"
    },
    "ויוינו": {
        "image": "https://www.b7net.co.il/File/446205.jpg",
        "credit": "דניאל לילה",
        "image_alt": "פיצה מלנזנה של ויוינו"
    },
    "גלידה באר שבע": {
        "image": "https://www.b7net.co.il/File/569402.jpeg",
        "credit": "צילום פרטי",
        "image_alt": "ויטרינת הגלידות בגלידה באר שבע"
    },
    "עוף בגריל": {
        "image": "https://www.b7net.co.il/File/571541.jpg",
        "credit": "יהלי אוזן",
        "image_alt": "מנה של עוף בגריל"
    },
    "קפה לולה": {
        "image": "https://www.b7net.co.il/File/403630.jpg",
        "credit": "באדיבות מרכז אירלן – לעוף רחוק",
        "image_alt": "חלל קפה לולה בעת הרצאה"
    },
    "רימונה": {
        "image": "https://www.b7net.co.il/File/847995.jpeg",
        "credit": "קפה רימונה",
        "image_alt": "הכנת אוכל בקפה רימונה"
    },
    "קריולו פסטה בר": {
        "image": "https://www.b7net.co.il/File/540417.jpeg",
        "credit": "באדיבות מסעדת קריולו",
        "image_alt": "מבחר מנות של קריולו"
    },
    "שאטו ד’אור": {
        "image": "https://www.b7net.co.il/File/674006.jpeg",
        "credit": "צילום פרטי",
        "image_alt": "הכנת פסטה באירוע בשאטו ד׳אור"
    },
    "מילבה": {
        "image": "https://www.b7net.co.il/File/563740.jpeg",
        "credit": "מילבה",
        "image_alt": "חלל הישיבה החיצוני של מילבה"
    },
    "מסעדת כרמים": {
        "image": "https://www.b7net.co.il/File/340991.jpg",
        "credit": "מתוך פייסבוק, ארכיון באר שבע נט",
        "image_alt": "מנה במסעדת כרמים"
    },
    "יקוטה": {
        "image": "https://www.b7net.co.il/File/593055.jpeg",
        "credit": "יח״צ",
        "image_alt": "שולחן וחלל אירוח במסעדת יקוטה"
    }
}
RESTAURANT_PHOTO_ILLUSTRATIONS = {
    "אפטר פיצה": "pizza",
    "פינת האוכל": "street",
    "פיטמאסטר ב״ש": "grill",
    "סן שיי סושי בר": "asian",
    "פסטה בסטה": "italian",
    "היי קוקי": "dessert",
    "קפה לוטוס": "cafe",
    "לולה בורגר": "burger"
}


def restaurant_illustration(item):
    from html import escape
    from urllib.parse import quote

    name = escape(item["name"])
    seed = int(hashlib.sha256(item["id"].encode()).hexdigest()[:8], 16)
    base, ink = (
        ("#292d23", "#f0b971"), ("#382622", "#efb496"), ("#202d2b", "#b8d4b2"),
        ("#2b2633", "#d4b6e4"), ("#322a1f", "#e9c98b"), ("#26303a", "#e8be9a"),
    )[seed % 6]
    motif = {
        "italian": '<path d="M-54 27L-5-61 62 30Q8 58-54 27ZM-54 27Q3 45 62 30"/><circle cx="-8" cy="-21" r="8"/><circle cx="9" cy="11" r="9"/><circle cx="33" cy="25" r="6"/>',
        "cafe": '<path d="M-54-25H40V12A36 36 0 0 1 4 48H-18A36 36 0 0 1-54 12ZM40-15H52Q77-15 68 7Q61 24 39 21M-66 49H62M-38-42Q-48-56-38-68M-9-42Q-19-56-9-68M19-42Q9-56 19-68"/>',
        "bar": '<path d="M-54-48H54L0 12ZM0 12V64M-28 64H28M-41-34H41M9-33L29-59"/><circle cx="7" cy="-24" r="6"/>',
        "asian": '<path d="M-66 1H66Q57 55 24 55H-24Q-57 55-66 1ZM-40 4L43-56M-28 8L67-45M-40-11Q-48-23-42-34M-15-13Q-23-26-15-41"/>',
        "meat": '<path d="M-54 45L49-54M-42 36L-62 14-35-12-13 9M-12 8L-33-15-6-41 15-19M16-20L-4-43 22-65 43-43"/>',
        "local": '<path d="M-65 30H65M-56 25A56 56 0 0 1 56 25M-13-33A13 13 0 0 1 13-33M-48 42H48M-32 11Q-27-9-8-16"/>',
    }.get(item["kind"])
    if motif is None:
        motif = '<circle cx="0" cy="0" r="46"/><circle cx="0" cy="0" r="34"/>'
    label_size = min(43, 820 // max(1, len(item["name"])))
    corners = "".join(
        f'<circle cx="{45 + (seed >> i) % 630}" cy="{38 + (seed >> (i + 5)) % 216}" r="{2 + i % 3}"/>'
        for i in range(16)
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="430" viewBox="0 0 720 430">'
        f'<rect width="720" height="430" fill="{base}"/><g fill="{ink}" opacity=".25">{corners}</g>'
        f'<rect x="23" y="23" width="674" height="384" rx="20" fill="none" stroke="{ink}" opacity=".38"/>'
        f'<g fill="none" stroke="{ink}" stroke-linejoin="round" stroke-linecap="round" stroke-width="4">'
        f'<circle cx="360" cy="172" r="104" opacity=".4"/><circle cx="360" cy="172" r="93" opacity=".19"/>'
        f'<g transform="translate(360 172)">{motif}</g></g>'
        f'<text x="360" y="337" text-anchor="middle" fill="{ink}" font-family="Arial,sans-serif"'
        f' font-size="{label_size}" font-weight="700" direction="rtl">{name}</text></svg>'
    )
    return "data:image/svg+xml;charset=utf-8," + quote(svg, safe="")


def build_food(check=False):
    from sync_event_city_views import localize, TARGETS

    items = json.loads((CITY / "data/restaurants.json").read_text())["items"]
    featured = json.loads((CITY / "data/kampai-restaurants.json").read_text())
    featured_ids = {item["id"] for item in featured}
    featured_names = {name for item in featured for name in (item["name"], *item.get("search_aliases", []))}
    items = [*featured, *(item for item in items
                         if item["id"] not in featured_ids and item["name"] not in featured_names)]
    illustrations = "../kiryat-gat/assets/food/"
    illustration = illustrations + "home-illustration.jpg"
    cards = []
    for item in items:
        archive_photo = RESTAURANT_ARCHIVE_PHOTOS.get(item["name"])
        if item.get("image"):
            media = {}
        elif archive_photo:
            media = archive_photo
        else:
            asset = RESTAURANT_PHOTO_ILLUSTRATIONS.get(item["name"])
            media = {
                "image": illustrations + asset + "-illustration.jpg" if asset else restaurant_illustration(item),
                "credit": "תמונת המחשה",
                "image_alt": "תמונת המחשה עבור " + item["name"],
            }
        cards.append({
            "city": SLUG, "kosher": "יש לבדוק מול המקום",
            "kosherVerified": False, "saturdayVerified": False,
            **item, **media,
        })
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
            content = content.replace("esc(p.image)+'\" alt=\"'+esc(p.name)", "esc(p.image)+'\" alt=\"'+esc(p.image_alt||p.name)")
            content = content.replace("bar:'ברים ואוכל'", "bar:'ברים ואוכל',icecream:'גלידה וקינוחים'")
            content = content.replace("'sea','evening','coffee'", "'family','evening','coffee'")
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
