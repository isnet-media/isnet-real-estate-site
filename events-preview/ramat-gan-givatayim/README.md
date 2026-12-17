# מה עושים ברמת גן גבעתיים

One guide for both publishers, with per-city filters. The combined slug is
`ramat-gan-givatayim`. Do not duplicate this directory or copy event schedules
from another city. Home-page integration belongs to the respective CMS owner.

- `data/events.json`: local occurrences, not merely titles. Preserve manual
  corrections, actual city, venue, date/time, provenance and media verification.
- `data/cinema.json`: independent branch schedules (Planet Ayalon 1025 and Rav Hen
  Givatayim 1058). Initial dates are from a secondary listing and marked accordingly.
  Only complete official branch snapshots replace those dates. Never infer dates.
- `data/places.json`: editorial directory, not dated events. Keep opening times
  unclaimed unless independently checked.
- `data/sources.json`: central source directory. Only tested source adapters
  run mechanically; editorial sources require human/existing network agent review.
- Shared editorial film and stand-up catalogs are read directly from the network.
  Artist clips must be labeled representative; show trailers need exact identity.

Existing Beer Sheva guide workflow additionally refreshes local event listings on
Sunday and cinema on Thursday (no new schedule). Existing network editorial
automation should cover new sources, richer texts, verified video links and gaps.
No paid API or additional agent is required by the collector. Inspect
`data/refresh-status.json` for each source, including empty or failed results.
Never delete existing valid rows because a source is down or an incomplete
snapshot omits them. UI excludes old occurrences; dated records remain auditable.

### תמונות מקור
כרטיסי אירועים משתמשים רק בתמונת קידום של האירוע/הפעילות המדויקת, מתוך מקור מארגן רשמי. רענון הלוח הקיים מחלץ את התמונה מאותו כרטיס ב-Smarticket, ובתיאטרון גבעתיים גם מאתר ההפקות הרשמי לפי שם ותאריך. אין שימוש בתמונת קטגוריה חוזרת, תמונת AI או תמונת ברירת מחדל. אם אין תמונה מאומתת — הכרטיס מוצג כטקסט; תמונת מקור משויכת לסדרה חוזרת רק כשהמארגן עצמו משתמש בה לאותה פעילות. קישור למקור וקרדיט מופיעים בפרטי האירוע; קרדיט צלם נשמר כשהוא ידוע. הצגת כרזות רשמיות בקישור ישיר למקור אינה אימות עצמאי של רישיון צילום; יש להסיר אם מקור מציין מגבלת שימוש או בעל הזכויות מבקש זאת. 
