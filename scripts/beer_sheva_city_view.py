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
    if name == "places.js":
        content = re.sub(r'^\s*beaches:.*\n', "", content, count=1, flags=re.M)
        content = re.sub(r'function renderBeachInfo\(cat\)\{[\s\S]*?(?=function renderComingSoon)', "", content, count=1)
        content = content.replace("    renderBeachInfo(cat);\n", "")
        content = content.replace('(state.category==="beaches"?"חוף בבאר שבע":"מקום בבאר שבע")', '"מקום בבאר שבע"')
    if name == "places.html":
        content = re.sub(r'<section id="beachInfo"[\s\S]*?</section>', "", content, count=1)
        content = content.replace("לעדכון הרשמי על החופים", "לעדכון הרשמי")
    if name == "attractions.html":
        content = content.replace('water:"ים ושיט",', '')
        content = content.replace('/שיט|ים|גלישה|אדווה|לי־גל/.test(t)?"water":', '')
        content = content.replace("{...x,local:false,area:\"ashdod\"}", "{...x,local:false,area:x.area===\"nearby\"?\"nearby\":\"ashdod\"}")
        content = content.replace("+esc((x.description||x.tagline||\"\").slice(0,175))+", "+esc(x.description||x.tagline||\"\")+")
        content = content.replace("+'</div><div class=\"body\"><div class=\"tags\">", "+(x.image_credit?'<small class=\"attractionImageCredit\">'+esc(x.image_credit)+'</small>':'')+'</div><div class=\"body\"><div class=\"tags\">")
        content = content.replace("const goodUrl=x=>{try", "const goodUrl=x=>{if(typeof x!==\"string\"||!x.trim())return \"\";try")
        content = content.replace("function render(){const arr=entries.filter(x=>(state.kind===\"all\"||x.kind===state.kind)&&(state.audience===\"all\"||x.audiences.includes(state.audience))&&(state.area===\"all\"||x.area===state.area)&&", "function render(){const available=entries.filter(x=>(state.audience===\"all\"||x.audiences.includes(state.audience))&&(state.area===\"all\"||x.area===state.area));if(state.kind!==\"all\"&&!available.some(x=>x.kind===state.kind))state.kind=\"all\";document.getElementById(\"chips\").innerHTML=attractionChips(available);const arr=available.filter(x=>(state.kind===\"all\"||x.kind===state.kind)&&")
        content = content.replace("arr.length+\" אטרקציות\"", "arr.length+(arr.length===1?\" אטרקציה\":\" אטרקציות\")")
        content = content.replace("return '<article class=\"card\"><div class=\"media\">'+(goodUrl(x.image)?", "return '<article class=\"card\">'+(goodUrl(x.image)?'<div class=\"media\">'+")
        content = content.replace("':'<span>תמונת המקום תתווסף לאחר אימות</span>')+(x.image_credit?'<small class=\"attractionImageCredit\">'+esc(x.image_credit)+'</small>':'')+'</div><div class=\"body\"><div class=\"tags\">", "'+(x.image_credit?'<small class=\"attractionImageCredit\">'+esc(x.image_credit)+'</small>':'')+'</div>':'')+'<div class=\"body\"><div class=\"tags\">")
        content = content.replace("+(!goodUrl(x.booking_url)&&goodUrl(x.operator_website_url)?'<a class=\"secondary\" target=\"_blank\" rel=\"noopener\" href=\"'+esc(x.operator_website_url)+'\">אתר המקום ↗</a>':'')", "")
        content = content.replace("document.getElementById(\"chips\").innerHTML=Object.entries(kinds).map", "const attractionChips=available=>Object.entries(kinds).filter(([k])=>k===\"all\"||available.some(x=>x.kind===k)).map")
        content = content.replace("</head>", '<style>.media img{width:100%;height:100%;object-fit:cover}.media{position:relative}.attractionImageCredit{position:absolute;inset:auto 8px 8px auto;padding:3px 6px;background:#111c;color:#fff;border-radius:4px}</style></head>', 1)
    if name == "attraction.html":
        content = content.replace("const safe=s=>{try", "const safe=s=>{if(typeof s!==\"string\"||!s.trim())return \"\";try")
        content = content.replace("+(website?'<a class=\"btn secondary\" target=\"_blank\" rel=\"noopener\" href=\"'+esc(website)+'\">לאתר הרשמי של המקום ↗</a>':'')", "")
        content = content.replace("const website=safe(p.operator_website_url||'');const actions=", "const actions=")
        content = content.replace(":'<div class=\"missing\">צילום המקום יעלה לאחר אימות</div>'", ":''")
    if name == "category-landing.css":
        content += "\n@media(max-width:600px){html,body{overflow-x:clip}}\n"
    if name == "index.html":
        shortcuts = {
            "lecture": ("attractions.html", "✦", "אטרקציות"),
            "exhibition": ("places.html?category=nature", "◇", "טיולים"),
            "sport": ("places.html?category=must-see", "◎", "מקומות להכיר"),
        }
        for category, (href, icon, label) in shortcuts.items():
            content = re.sub(
                rf'<a class="isnetNavSmall" href="category\.html\?category={category}">.*?</a>',
                f'<a class="isnetNavSmall" href="{href}"><span aria-hidden="true">{icon}</span><strong>{label}</strong></a>',
                content, count=1,
            )
        classes_url = "https://isnet.co.il/meusharim/beer-sheva/"
        if classes_url not in content:
            for before, insertion in [
                ('<a class="isnetNavSmall" href="places.html?category=must-see"><span aria-hidden="true">◎</span><strong>מקומות להכיר</strong></a>', '<a class="isnetNavSmall" href="https://isnet.co.il/meusharim/beer-sheva/"><span aria-hidden="true">▧</span><strong>חוגים והעשרה</strong></a>'),
                ('<a href="category.html?category=stage">הופעות ומוזיקה</a>', '<a href="https://isnet.co.il/meusharim/beer-sheva/">חוגים בבאר שבע</a>'),
            ]:
                if before not in content:
                    raise ValueError("Missing classes navigation anchor in Beer Sheva guide")
                content = content.replace(before, before + "\n" + insertion, 1)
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


RESTAURANT_PROFILES = {
    "bs-food-8bfca9e9ab48749a": {
        "description": "פיצרייה שכונתית עם פיצות במגוון תוספות ומאפים. אפשר לשבת במקום או להזמין משלוח.",
        "address": "שלושת בני עין חרוד 76",
        "phone": "086237727"
    },
    "bs-food-129ea797816b66ef": {
        "description": "סנדוויץ׳ בר ברחוב רינגלבלום שמתמקד בכריכים עם שילובי מילויים. מתאים לארוחת צהריים מהירה.",
        "address": "רינגלבלום 15",
        "phone": "0536461366"
    },
    "bs-food-b5d2390a63b81419": {
        "description": "סושי־בר ומסעדה אסייתית עם רולים, מנות ווק וגריל. בתפריט גם מנות טבעוניות וקוקטיילים.",
        "address": "חיל ההנדסה 1",
        "phone": "086655999"
    },
    "bs-food-71d7edea149f571b": {
        "description": "בר ברחוב הפלמ״ח בעיר העתיקה, לבילוי ערב ולישיבה על משקה.",
        "address": "הפלמ\"ח 65",
        "phone": "0546663484"
    },
    "bs-food-31865cfdf954edcf": {
        "description": "מסעדת גריל משפחתית ותיקה בעיר העתיקה, שעוברת בין דורות. הקבב ומבחר הבשרים נצלים על פחמים.",
        "address": "קק\"ל 58",
        "phone": "086278865"
    },
    "bs-food-30c628fd0e37af43": {
        "description": "המבורגרייה בעיר העתיקה עם תפריט שמתמקד בבורגרים ותוספות. מתאימה לארוחה זריזה.",
        "address": "קק\"ל 32",
        "phone": "0537139789"
    },
    "bs-food-7ca85f44ad3d2276": {
        "description": "בית קפה בפארק הסופרים בשכונה ב׳. מזמינים בדלפק קפה, כריכים, מאפים או גלידה, ויושבים בחוץ ליד הדשא.",
        "address": "גרץ 7",
        "phone": "0512192040"
    },
    "bs-food-e821692ad9c3f8b0": {
        "description": "מסעדה רומנית ביתית ברחוב הרצל בעיר העתיקה. המטבח מתמקד באוכל רומני מסורתי.",
        "address": "הרצל 21 העיר העתיקה",
        "phone": "0543017838"
    },
    "bs-food-8d1c79696297b439": {
        "description": "מסעדת בוטיק איטלקית במדרחוב קק״ל בעיר העתיקה. מקום לארוחה בישיבה בסגנון איטלקי.",
        "address": "קק\"ל 29",
        "phone": "086648181"
    },
    "bs-food-25c0b84a1fdb45c0": {
        "description": "חנות עוגיות וקינוחים שמייצרת את העוגיות בבאר שבע. בתפריט עוגיות, גלידה וקינוחי קרמבל.",
        "address": "דרך מצדה 35 באר שבע",
        "phone": "0546920264"
    },
    "bs-food-466ea4fddde27ea1": {
        "description": "בר־מסעדה ברחוב רינגלבלום, באזור הסטודנטים. התפריט מתמקד במנות בשריות.",
        "address": "רינגלבלום 13",
        "phone": "0537292317"
    },
    "bs-food-235ce431f9c70e76": {
        "description": "גלידריה משפחתית ותיקה ברחוב הדסה בעיר העתיקה. מגישה גלידות במגוון טעמים וגם קינוחים.",
        "address": "הדסה 50",
        "phone": "086814555"
    },
    "bs-food-82170fbb4c867185": {
        "description": "מסעדה איטלקית עם פסטות, פיצות ותפריט יינות וקוקטיילים. מתאימה לארוחה זוגית או קבוצתית.",
        "address": "רחוב הע״ל",
        "phone": "089790103"
    },
    "bs-food-4e0632098cb4bc03": {
        "description": "אוכל רחוב בסגנון דרום־אמריקאי. בתפריט ג׳בטות וטורטיות עם מילויים בשריים, לצד אורז וסלטים.",
        "address": "קק״ל 53"
    },
    "bs-food-abef8241f06f6b41": {
        "description": "מסעדת בשרים מעושנים במתחם תמוז. הארוחה מוגשת כמשתה בכמה סבבים, עם הסברים על עישון וצליית הנתחים.",
        "address": "הרצל 12",
        "phone": "0732777777"
    },
    "bs-food-c6fecbc4d75b6997": {
        "description": "פיצרייה בעיר העתיקה שמכינה פיצה נפוליטנית בעבודת יד ואופה אותה בתנור אבן.",
        "address": "הסתדרות 98",
        "phone": "0526067255"
    },
    "bs-food-394307507853dbb5": {
        "description": "סושי־בר ותיק במדרחוב קק״ל. מגיש רולים ומנות אסייתיות מוקפצות.",
        "address": "קק\"ל 46",
        "phone": "086272724"
    },
    "bs-food-90848d8ea28c8cbf": {
        "description": "בית קפה וגלריה לאמנות עכשווית בעיר העתיקה. לצד הישיבה לקפה אפשר לראות עבודות של אמנים מהדרום.",
        "address": "החלוץ 39",
        "phone": "0507180081"
    },
    "bs-food-6d9d09e949680a7b": {
        "description": "דלפק אוכל ברחוב החלוץ שמתמקד בעוף בגריל עם תוספות חמות. מתאים לארוחת צהריים.",
        "address": "החלוץ 77",
        "phone": "0526775413"
    },
    "bs-food-7532d63d3b8353c8": {
        "description": "בית קפה סמוך לשער 90 של אוניברסיטת בן־גוריון. מגיש קפה, מאפים ואוכל קל, עם מנות טבעוניות או שניתן להתאים לטבעונים.",
        "address": "יוסף בן מתתיהו 70",
        "phone": "0515773897"
    },
    "bs-food-fa743cc7c18afe7d": {
        "description": "מסעדה מרוקאית משפחתית ותיקה בעיר העתיקה. השף בבר בן מויאל ממשיך את מסורת הבישול של הוריו.",
        "address": "מורדי הגטאות 27",
        "phone": "0507949495"
    },
    "bs-food-26b9e3c6e4f21333": {
        "description": "פודטראק קפה במתחם המוזיאונים בעיר העתיקה. מגיש קפה, מאפים, טוסטים ועוגות.",
        "address": "העצמאות 60, מתחם המוזיאונים"
    },
    "bs-food-7303110817fa1ce3": {
        "description": "בית קפה שקולה את פולי הקפה בעצמו. בבוקר מגישים מאפים וכריכים מלחם שנאפה במקום, ובערב מציעים יין ומנות קטנות.",
        "address": "יעקב כהן 12",
        "phone": "0546710296"
    },
    "bs-food-151a22a25cc1b91b": {
        "description": "דוכן ותיק ברחוב החלוץ, שפועל מאז 1986. מתמחה בבאגטים טריים עם מילויים שונים.",
        "address": "החלוץ 77",
        "phone": "086280015"
    },
    "bs-food-dad9ae7dba3fa5bb": {
        "description": "מסעדת שף וחצר יין בפארק קרסו למדע. בחצר מוגשים יינות ישראליים לצד מנות קטנות ומנות בשר מהטאבון.",
        "address": "פארק קרסו למדע, העיר העתיקה",
        "phone": "0525030040"
    },
    "bs-food-25b1a2f2f2610ee4": {
        "description": "קפה ובר בוטיק במדרחוב קק״ל בעיר העתיקה. מקום לעצירת קפה ביום או לקוקטייל בערב.",
        "address": "קרן קיימת לישראל 138",
        "phone": "0549213335"
    },
    "bs-food-5ffbc4641a2dc61a": {
        "description": "בית קפה ובר שכונתי ברחוב ביאליק, עם בירות מהחבית ותוכנית שכוללת ערבי מוזיקה וסטנדאפ.",
        "address": "ביאליק 26"
    },
    "bs-food-77ce78ca08d97993": {
        "description": "מסעדה במתחם מבנה שמתמחה במטבח ישראלי־ים תיכוני. בתפריט מנות פתיחה כמו סיגרים ומנות בשר.",
        "address": "יצחק נפחא 25",
        "phone": "0549788827"
    },
    "bs-food-236fdccb5664b222": {
        "description": "בית הקפה ברחוב סמילנסקי שילב אוכל וקפה עם תערוכות ומופעים. באותה כתובת פועל כיום הביסטרו לולה בורגר.",
        "address": "סמילנסקי 13"
    },
    "bs-food-8fd6a9f7e9ab019d": {
        "description": "בית קפה וחנות של עמותת חוות רימון, שמעסיקים בני נוער. במקום מגישים קפה וכריכים ומוכרים לחם, עוגות וירקות מהחווה.",
        "address": "אלכסנדר ינאי 14/1 באר שבע",
        "phone": "0544328025"
    },
    "bs-food-54853af3b2b648e6": {
        "description": "מסעדת טאפאס ים־תיכונית עם דגים, בשרים ופסטות, לצד בר משקאות.",
        "address": "חיל ההנדסה 6",
        "phone": "086655122"
    },
    "bs-food-c22303f986d47f71": {
        "description": "פיצרייה חלבית במדרחוב קק״ל, ליד קבב אמונה. מגישה פיצות לישיבה במקום ולמשלוח.",
        "address": "קק\"ל 64",
        "phone": "086440050"
    },
    "bs-food-f62eac3aceb63222": {
        "description": "אירוח קבוצות בבית בסגנון מרוקאי. המקום מקיים סדנאות בישול וארוחות משתה מרוקאיות בתיאום מראש.",
        "address": "שכונת פלח 5, באר שבע",
        "phone": "0547843410"
    },
    "bs-food-c9454e68f7a3b43f": {
        "description": "בר פסטה ברחוב רינגלבלום. אפשר לבחור פסטה ברוטב כמו רוזה או פסטו, לצד רביולי ומנות נוספות מהמטבח האיטלקי.",
        "address": "רינגלבלום 19",
        "phone": "0536461367"
    },
    "bs-food-b427587f6cf72a2f": {
        "description": "פסטה בר איטלקי במדרחוב קק״ל. בתפריט פסטות, רביולי, סלטים ומנות ראשונות, ובערב גם קוקטיילים.",
        "address": "קק\"ל 75",
        "phone": "086335666"
    },
    "bs-food-a61d96c0747807d5": {
        "description": "בית קפה־מסעדה עם השפעות צרפתיות ואיטלקיות. מגיש ארוחות בוקר, סלטים, פסטות ודגים, לצד יין וקוקטיילים.",
        "address": "ראובן רובין 3"
    },
    "bs-food-b3cfd6c9edd7f32b": {
        "description": "בית קפה־מסעדה בסגנון צרפתי־איטלקי ברחוב ראובן רובין. מגיש ארוחות בוקר וגם פסטות ודגים לארוחה מלאה.",
        "address": "ראובן רובין 3",
        "phone": "086329999"
    },
    "bs-food-4067f792798c9520": {
        "description": "טורטייה־בר במדרחוב קק״ל. התפריט מבוסס על טורטיות עם מילויים כמו פרגית ובקר, רטבים ותוספות.",
        "address": "קק\"ל 43",
        "phone": "0524081133"
    },
    "bs-food-22843ab481516ff7": {
        "description": "דיינר ובר במתחם מבנה, עם המבורגרים, מנות בשר ובירות.",
        "address": "יצחק נפחא 25",
        "phone": "086655120"
    },
    "bs-food-91d07839d9163e85": {
        "description": "מסעדת בשרים בבית הנגבי בעיר העתיקה. במתחם יש קצבייה, מעשנות וחדרי אוכל פרטיים.",
        "address": "הסתדרות 22",
        "phone": "0723303700"
    },
    "bs-food-df8410e61521635c": {
        "description": "בר יין ברחוב הרצל, עם יינות מהארץ ומהעולם ומנות קטנות מתפריט עונתי.",
        "address": "הרצל 22, בתחילת מדרחוב קק״ל.",
        "phone": "0507291913"
    },
    "bs-food-a9ef895d7ba5f78f": {
        "description": "מסעדה תאילנדית במבנה עות׳מאני בעיר העתיקה. מגישה קארי, נודלס וסושי, לצד קוקטיילים.",
        "address": "סמילנסקי 23",
        "phone": "086654854"
    },
    "bs-food-48558150232e0243": {
        "description": "טוסטייה בעיר העתיקה שמתמחה בטוסטים עם נקניקים ונקניקיות. בתפריט יש גם כריכים וסלטים.",
        "address": "הסתדרות 37",
        "phone": "0546844511"
    },
    "bs-food-052f0f8a16f6d7fc": {
        "description": "אירוח ביתי טבעוני בשכונת נווה נוי. מתקיימות ארוחות נושא וסדנאות בישול בתיאום מראש.",
        "address": "שכונת נווה נוי",
        "phone": "0509903733"
    },
    "bs-food-79ef7e71df074876": {
        "description": "ביסטרו המבורגרים ברחוב סמילנסקי, במקום שבו פעל קפה לולה. בתפריט המבורגרים בשריים ומנות טבעוניות.",
        "address": "סמילנסקי 13",
        "phone": "086288937"
    },
    "bs-food-9f413feb71528573": {
        "description": "בר־מסעדה שכונתי עם חצר. מגיש פיצה, סביצ׳ה, יין וקוקטיילים.",
        "address": "שלמה המלך 2",
        "phone": "0503344618"
    },
    "bs-food-5fe189b0dbc373a3": {
        "description": "מסעדה בעיר העתיקה במבנה ותיק ברחוב טרומפלדור. בתפריט מנות בשר, פירות ים, פסטות וסלטים.",
        "address": "טרומפלדור 69 העיר העתיקה",
        "phone": "0547530376"
    },
    "bs-food-4431e9d4737b21e2": {
        "description": "מקום לאוכל ביתי ברחוב טרומפלדור. מגיש חומוס, חלה עם שניצל ומנות בסגנון ביתי.",
        "address": "טרומפלדור 38",
        "phone": "086655067"
    },
    "bs-food-d58191dceac1f579": {
        "description": "דוכן אוכל רחוב אסייתי במתחם ביג. מגיש מוקפצים בווק וסושי בשירות מהיר.",
        "address": "מתחם ביג באר שבע",
        "phone": "086655999"
    },
    "bs-food-ca589984cf799a49": {
        "description": "מסעדה איטלקית עם טאבון במרכז החלל. לצד האוכל מגישים יין, בירות מהחבית וקוקטיילים.",
        "address": "חלקיקי האור 16",
        "phone": "086100195"
    },
    "bs-food-f0cad3f259a027c7": {
        "description": "בר יין שמתמקד ביינות ישראליים ומגיש לצדם מנות ממטבח צמחוני של השפית לימור עמר.",
        "address": "העיר העתיקה, באר שבע"
    },
    "bs-food-9f281b8c7415dd12": {
        "description": "מסעדת שף עם מנות פתיחה עונתיות, נתחי בשר מיושנים, יינות ישראליים וקינוחים.",
        "address": "אליהו נאוי 35",
        "phone": "0503455856"
    }
}

FOOD_DIRECTORY_ADDITIONS = [
    {
        "id": "bs-food-pizza-gold",
        "name": "פיצה גולד",
        "kind": "pizza",
        "label": "פיצרייה",
        "address": "יצחק בן צבי 10, מגדל הרכבת",
        "description": "פיצרייה ליד תחנת באר שבע מרכז, במגדל הרכבת. מתאימה לעצירה לפיצה באזור התחנה.",
        "source_url": "https://easy.co.il/list/Pizza?region=19",
        "site": "https://easy.co.il/list/Pizza?region=19",
        "moods": [
            "family"
        ]
    },
    {
        "id": "bs-food-pizza-guta",
        "name": "פיצה גוטה",
        "kind": "pizza",
        "label": "פיצרייה",
        "address": "חיים נחמן ביאליק 26, שכונה ב׳",
        "description": "פיצרייה שכונתית ברחוב ביאליק. מגישה פיצות ומציעה גם משלוחים.",
        "source_url": "https://easy.co.il/list/Pizza?region=619126",
        "site": "https://easy.co.il/list/Pizza?region=619126",
        "moods": [
            "family"
        ]
    },
    {
        "id": "bs-food-pizza-hagesher",
        "name": "פיצה הגשר",
        "kind": "pizza",
        "label": "פיצרייה",
        "address": "שדרות יעלים 40, שכונה ה׳",
        "description": "פיצרייה בשדרות יעלים עם פיצות בגדלים שונים ותוספות לבחירה. בתפריט יש גם סלטים.",
        "source_url": "https://www.israel.com/he/businesses/beer-sheva/restaurants/pizza-hagesher-beer-sheva",
        "site": "https://www.israel.com/he/businesses/beer-sheva/restaurants/pizza-hagesher-beer-sheva",
        "moods": [
            "family"
        ]
    },
    {
        "id": "bs-food-hummus-tchina",
        "name": "החומוס של טחינה",
        "kind": "hummus",
        "label": "חומוסייה",
        "address": "יוסף בן מתתיהו 70",
        "description": "הסניף הבאר־שבעי של החומוסייה שהתחילה בשדרות. מקום לארוחת חומוס בצהריים, ליד האוניברסיטה.",
        "source_url": "https://hummustchina.co.il/",
        "site": "https://hummustchina.co.il/",
        "moods": [
            "family"
        ],
        "phone": "077-701-5360"
    },
    {
        "id": "bs-food-hummus-eliyahu-negev",
        "name": "חומוס אליהו – מרכז הנגב",
        "kind": "hummus",
        "label": "חומוסייה",
        "address": "דרך מצדה 6, מרכז הנגב",
        "description": "סניף חומוס אליהו במרכז הנגב. התפריט מתמקד במנות חומוס חמות שמוגשות עם פיתות.",
        "source_url": "https://easy.co.il/page/26145498",
        "site": "https://easy.co.il/page/26145498",
        "moods": [
            "family"
        ]
    }
]

FOOD_DIRECTORY_SECTIONS = {
    "אפטר פיצה": "pizza",
    "פיצה אדוארד": "pizza",
    "פיצה אנטוניו": "pizza",
    "שפרה": "icecream",
    "גלידה באר שבע": "icecream",
    "היי קוקי": "icecream",
    "ליביה": "hummus",
    "פיצה גולד": "pizza",
    "פיצה גוטה": "pizza",
    "פיצה הגשר": "pizza",
    "החומוס של טחינה": "hummus",
    "חומוס אליהו – מרכז הנגב": "hummus"
}

TABLE_BOOKINGS = {
    "קמפאי": "https://tabitisrael.co.il/online-reservations/create-reservation?step=search&orgId=5e5e56e8f0a9eeb6856f4163&source=website",
    "קפאסה": "https://tabitisrael.co.il/online-reservations/create-reservation?step=search&orgId=5e7b28fbe652accd9762fcf9&source=website",
    "קו תאי": "https://ontopo.com/he/il/page/80942284",
    "הספריה": "https://tabitisrael.co.il/online-reservations/create-reservation?step=search&orgId=5e7b22a0590ec8e8fd6adf49",
    "CHI CHI": "https://tabitisrael.co.il/online-reservations/create-reservation?step=search&orgId=5e5e56e8f0a9eeb6856f4163&source=website",
    "ויוינו": "https://ontopo.com/he/il/page/33030649",
    "פיטמאסטר ב״ש": "https://ontopo.com/he/il/page/97455667",
    "בוצ’רי- אחוזת בשר": "https://tabitisrael.co.il/%D7%94%D7%96%D7%9E%D7%A0%D7%AA-%D7%9E%D7%A7%D7%95%D7%9D/create-reservation?step=search&orgId=6639e70bbea74b3d9a7c1414&locale=he-IL&source=website&type=future_reservation",
    "קולורטו": "https://tabitisrael.co.il/site/colorato",
    "מסעדת כרמים": "https://ontopo.com/he/il/page/cramimbeersheva",
    "משק": "https://ontopo.com/he/il/page/98331180",
    "יקוטה": "https://ontopo.com/he/il/page/60878839",
    "מילבה": "https://ontopo.com/he/il/page/53576291",
    "טרומפלדור 69": "https://ontopo.com/he/il/page/26544773"
}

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
        "pizza": '<path d="M-54 27L-5-61 62 30Q8 58-54 27ZM-54 27Q3 45 62 30"/><circle cx="-8" cy="-21" r="8"/><circle cx="9" cy="11" r="9"/><circle cx="33" cy="25" r="6"/>',
        "hummus": '<ellipse cx="0" cy="8" rx="65" ry="43"/><ellipse cx="0" cy="8" rx="50" ry="30"/><path d="M-30 10Q0-11 29 7Q11 23-12 15"/><circle cx="11" cy="-4" r="4"/><circle cx="-14" cy="-5" r="4"/>',
        "cafe": '<path d="M-54-25H40V12A36 36 0 0 1 4 48H-18A36 36 0 0 1-54 12ZM40-15H52Q77-15 68 7Q61 24 39 21M-66 49H62M-38-42Q-48-56-38-68M-9-42Q-19-56-9-68M19-42Q9-56 19-68"/>',
        "bar": '<path d="M-54-48H54L0 12ZM0 12V64M-28 64H28M-41-34H41M9-33L29-59"/><circle cx="7" cy="-24" r="6"/>',
        "asian": '<path d="M-66 1H66Q57 55 24 55H-24Q-57 55-66 1ZM-40 4L43-56M-28 8L67-45M-40-11Q-48-23-42-34M-15-13Q-23-26-15-41"/>',
        "meat": '<path d="M-54 45L49-54M-42 36L-62 14-35-12-13 9M-12 8L-33-15-6-41 15-19M16-20L-4-43 22-65 43-43"/>',
        "local": '<path d="M-65 30H65M-56 25A56 56 0 0 1 56 25M-13-33A13 13 0 0 1 13-33M-48 42H48M-32 11Q-27-9-8-16"/>',
    }.get("pizza" if item["kind"] == "italian" else item["kind"])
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
    items.extend(FOOD_DIRECTORY_ADDITIONS)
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
            "section": FOOD_DIRECTORY_SECTIONS.get(item["name"], ""),
            "city": SLUG, "kosher": "יש לבדוק מול המקום",
            "booking": TABLE_BOOKINGS.get(item["name"]),
            "kosherVerified": False, "saturdayVerified": False,
            **item, **(RESTAURANT_PROFILES.get(item["id"], {}) if item["id"] not in featured_ids else {}), **media,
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
            content = content.replace("מקור המידע: <a target=\"_blank\" rel=\"noopener\" href=\"'+esc(p.source_url||p.site)+'\">'+esc(p.source_label||'אתר המקום')+'</a>. צילום: '+esc(p.credit)+'. נבדק ב־19.10.2026. מומלץ לוודא שעות פעילות ותפריט לפני הגעה.", "'+esc(p.credit==='תמונת המחשה'?p.credit:'צילום: '+p.credit)+'")
            content = content.replace("<a class=\"book-link\" target=\"_blank\" rel=\"noopener\" href=\"'+esc(p.booking||p.site)+'\">'+(p.booking?'הזמנת שולחן':'לאתר המקום')+' ↗</a>", "'+(p.booking?'<a class=\"book-link\" target=\"_blank\" rel=\"noopener\" href=\"'+esc(p.booking)+'\">הזמנת שולחן ↗</a>':'')+'")
            content = content.replace(":'<a target=\"_blank\" rel=\"noopener\" href=\"'+p.site+'\">אתר המקום ↗</a>'", " :''")
            content = content.replace("+(p.menu?'<a target=\"_blank\" rel=\"noopener\" href=\"'+p.menu+'\">לתפריט ↗</a>':'')", "")
            content = content.replace("</dd><dt>כשרות</dt><dd>'+esc(p.kosher)+'</dd><dt>שבת</dt><dd>'+esc(p.saturday_note||(p.saturdayVerified?'פתוח בשבת ביום לפי המקור; מומלץ לבדוק שעות לפני הגעה':'לא אומתה פתיחה בשבת ביום'))+'</dd>", "</dd>'+(p.kosherVerified?'<dt>כשרות</dt><dd>'+esc(p.kosher)+'</dd>':'')+(p.saturdayVerified?'<dt>שבת</dt><dd>'+esc(p.saturday_note||'פתוח בשבת ביום')+'</dd>':'')+'")
            content = content.replace("url:p.site", "url:new URL('?place='+encodeURIComponent(p.id),location.href).href")
            content = content.replace("Object.entries(kinds).map", "Object.entries(kinds).filter(([k])=>k==='all'||places.some(p=>p.kind===k)).map")
        if name == "restaurants.js":
            content = content.replace("const params=new URLSearchParams(location.search);", "const params=new URLSearchParams(location.search);\nconst directorySections={pizza:'פיצריות בבאר שבע',icecream:'גלידריות וקינוחים בבאר שבע',hummus:'חומוסיות מומלצות בבאר שבע'};\nconst requestedSection=params.get('section');\nconst directorySection=Object.hasOwn(directorySections,requestedSection)?requestedSection:'';\nconst directoryPlaces=places.filter(p=>directorySection?p.section===directorySection:!p.section||p.name==='ליביה');\ndocument.querySelector('[data-food-section=\"'+directorySection+'\"]')?.setAttribute('aria-current','page');\nif(directorySection){\n const title=directorySections[directorySection];\n document.title=title+' | באר שבע נט';\n document.querySelector('#listTitle').textContent=title;\n document.querySelector('#foodSearch').setAttribute('aria-label','חיפוש ב'+title);\n document.querySelector('.hero').hidden=true;\n}")
            content = content.replace("showPlace(params.get('place'))", "showPlace(params.get('place')==='bs-food-a61d96c0747807d5'?'bs-food-b3cfd6c9edd7f32b':params.get('place'))")
            content = content.replace("const list=places.filter(", "const list=directoryPlaces.filter(")
            content = content.replace("||places.some(p=>p.kind===k)", "||directoryPlaces.some(p=>p.kind===k)")
            content = content.replace("function foodHome(){reset();", "function foodHome(){if(directorySection){location.assign('restaurants.html');return}reset();")
            content = content.replace("url:new URL('?place='+encodeURIComponent(p.id),location.href).href", "url:new URL('restaurants.html?'+new URLSearchParams({...((p.section&&p.name!=='ליביה')?{section:p.section}:{}),place:p.id}),location.href).href")
        if name == "restaurants.css":
            content += "\n.food-directory-menu{box-sizing:border-box;display:flex;flex-wrap:wrap;gap:8px;width:100%;max-width:1440px;margin:auto;padding:0 40px 10px}\n.food-directory-menu a{display:inline-flex;align-items:center;min-height:42px;padding:0 14px;border:1px solid var(--line);border-radius:999px;color:var(--cream);text-decoration:none}\n.food-directory-menu a:hover,.food-directory-menu a[aria-current=\"page\"]{border-color:var(--gold);color:var(--gold)}\n@media(max-width:640px){.food-directory-menu{padding:2px 14px 8px;gap:5px}.food-directory-menu a{justify-content:center;flex:1 1 auto;min-height:36px;padding:0 8px;font-size:12px}}\n.hero[hidden]{display:none}\n"
        if name == "restaurants.html":
            content = content.replace("</header>", "<nav class=\"food-directory-menu wrap\" aria-label=\"מדורי אוכל\"><a data-food-section=\"\" href=\"restaurants.html\">מסעדות</a><a data-food-section=\"pizza\" href=\"restaurants.html?section=pizza\">פיצריות</a><a data-food-section=\"icecream\" href=\"restaurants.html?section=icecream\">גלידריות</a><a data-food-section=\"hummus\" href=\"restaurants.html?section=hummus\">חומוסיות מומלצות</a></nav></header>", 1)
            content = re.sub(r'<section\b[^>]*aria-labelledby="moodTitle"[^>]*>[\s\S]*?</section>', "", content, count=1)
            content = re.sub(r'<meta[^>]*property="og:image"[^>]*>', "", content)
            text = {
                "עיר של ים.": "עיר של טעמים.",
                "ים אחד.": "עיר אחת.",
                "ים תיכון. שולחן פתוח.": "באר שבע. שולחן פתוח.",
                "מהדגים של הנמל לקפה של הבוקר, מארוחה טובה לערב שנשארים בו עוד קצת. בואו למצוא את המקום שלכם.": "מסעדות, בתי קפה ואוכל מקומי בבאר שבע, מהעיר העתיקה ועד השכונות.",
                "צילום: אתר Kira Rooftop": "תמונת המחשה",
                "האווירה בקירה רופטופ בבאר שבע": "תמונת המחשה של בית קפה",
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
