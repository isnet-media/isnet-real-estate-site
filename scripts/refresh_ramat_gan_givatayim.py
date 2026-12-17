#!/usr/bin/env python3
"""Refresh only the combined RG/Givatayim guide using public listings, no AI calls.
A failed or empty source never erases known listings. Cinema snapshots are replaced
only after verifying the theater identity and every returned business day.
"""
import argparse
import copy
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from sync_events_from_sources import source_rows, choose_category

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "events-preview/ramat-gan-givatayim/data"
TZ = ZoneInfo("Asia/Jerusalem")
CITIES = {"רמת גן", "גבעתיים"}
CATS = {"kids", "lecture", "music", "standup", "seniors", "classes", "community", "theatre", "culture", "sports"}
def read(name): return json.loads((DATA / name).read_text(encoding="utf-8"))
def save(name, data):
    path = DATA / name
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

def norm(s):
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", str(s or ""))).strip().casefold()
def key(e):
    return (e["city"], norm(e["title"]), norm(e.get("venue")), e["start_date"], e.get("start_time",""))
def category(e):
    c=e.get("category") or choose_category(e["title"], e.get("venue",""))
    return "culture" if c=="exhibition" else c if c in CATS else "community"
def make_id(e):
    return "rgg-" + hashlib.sha256("|".join(key(e)).encode()).hexdigest()[:16]
def valid_https(url):
    return isinstance(url,str) and urlsplit(url).scheme=="https" and bool(urlsplit(url).hostname)
# Artwork is taken only from a verified organizer card, never a stock image,
# a source-wide OpenGraph image, a secondary editorial site, or a generated image.
from urllib.parse import urljoin
MONTHS = dict(zip("ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר".split(),range(1,13)))
def card_datetime(s):
    m=re.search(r"(\d{1,2})\s+ב("+ "|".join(MONTHS)+r")\s+(\d{4})\s+בשעה\s+(\d{2}:\d{2})",s)
    if m:
        return f"{int(m[3]):04d}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}",m[4]
    m=re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{2}:\d{2})",s)
    return (f"{int(m[3]):04d}-{int(m[2]):02d}-{int(m[1]):02d}",m[4]) if m else (None,None)
def image_candidate(img,base,prefix):
    if not img:return None
    for attr in ("data-src","src"):
        raw=img.get(attr,"")
        if not raw:continue
        u=urljoin(base,raw);p=urlsplit(u)
        if p.scheme=="https" and p.hostname==urlsplit(base).hostname and p.path.startswith(prefix) and re.search(r"\.(?:jpe?g|png|webp|jfif)$",p.path,re.I) and not re.search(r"no[_-]?pic|placeholder|logo|default",p.path,re.I):
            return u
    return None

def smarticket_media(soup,source):
    result=[]
    base=source["url"]
    for a in soup.select('a[href][aria-labelledby*="show_name_"]'):
        title=a.select_one(".details .h2");dt=a.select_one(".show_datetime");venue=a.select_one(".theater_name")
        if not title or not dt or not venue:continue
        day,clock=card_datetime(dt.get_text(" ",strip=True))
        img=image_candidate(a.select_one("img"),base,"/uploads/thumbs/")
        origin=urljoin(base,a["href"])
        if not(day and clock and img and valid_https(origin) and urlsplit(origin).hostname==urlsplit(base).hostname):continue
        result.append(dict(title=title.get_text(" ",strip=True),date=day,time=clock,venue=venue.get_text(" ",strip=True),image=img,origin=origin,name=source["name"],source_id=source["id"],kind="official_event_card"))
    return result

def theater_media(soup):
    base="https://t-g.co.il/"
    result=[]
    for a in soup.select('.elementor-heading-title a[href*="/events/"]'):
        href=urljoin(base,a["href"])
        if urlsplit(href).hostname!="t-g.co.il":continue
        # Use only an image linked to the same event in the common listing card.
        parent=a
        for _ in range(9):
            parent=parent.parent
            if parent is None:break
            links=[b for b in parent.select("a[href] img") if urljoin(base,b.parent.get("href",""))==href]
            dates=parent.select(".jet-listing-dynamic-field__content")
            if not links or not dates:continue
            # Reject ancestors covering multiple different event cards.
            if len({urljoin(base,l["href"]) for l in parent.select('.elementor-heading-title a[href*="/events/"]')})!=1:break
            date_matches={m.group(0) for d in dates for m in re.finditer(r"\b\d{1,2}[./]\d{1,2}\b",d.get_text(" ",strip=True))}
            img=image_candidate(links[0],base,"/wp-content/uploads/")
            if len(date_matches)==1 and img:
                day,month=map(int,re.split(r"[./]",date_matches.pop()))
                result.append(dict(title=a.get_text(" ",strip=True),day=day,month=month,image=img,origin=href,name="תיאטרון גבעתיים",source_id="tg",kind="official_theater_card"))
            break
    return result

def media_match(e,rows):
    # Exact title, source, time and date; an occurrence in the same location
    # is required when the listing has separate venues. For the theater's
    # first-party WordPress fallback, its event date + title must be unambiguous.
    def title(s):return norm(s).replace("סטנד אפ","סטנדאפ")
    def same_title(a,b):
        a,b=title(a),title(b)
        return a==b
    matches=[]
    for r in rows:
        if r["source_id"]!=e["source_id"]:continue
        if r.get("date"):
            if r["date"]!=e["start_date"] or r["time"]!=e.get("start_time"):continue
            if not same_title(r["title"],e["title"]):continue
            if norm(r["venue"]) not in norm(e["venue"]) and norm(e["venue"]) not in norm(r["venue"]):continue
        else:
            dt=datetime.fromisoformat(e["start_date"])
            if (dt.day,dt.month)!=(r["day"],r["month"]):continue
            a,b=title(e["title"]),title(r["title"])
            if a!=b and not(min(len(a.split()),len(b.split()))>=2 and (a.startswith(b+" ") or b.startswith(a+" "))):continue
        matches.append(r)
    if not matches:return None
    # Prefer an exact occurrence poster. Do not resolve ambiguous titles by guesswork.
    exact=[r for r in matches if r.get("date")] or matches
    return exact[0] if len({r["image"] for r in exact})==1 else None

def attach_media(e,r,now):
    if not r:return False
    # Named credits already verified by the editorial team are preserved.
    if e.get("image_verified") and e.get("image_url")==r["image"]:return False
    if e.get("image_verified") and str(e.get("image_credit","")).startswith("צילום:"):return False
    e.update(image_url=r["image"],image_source=r["name"],image_origin_url=r["origin"],
        image_credit="תמונת אירוע מאתר "+r["name"],image_rights_status="official_promotional",
        source_image_kind=r["kind"],image_publishable=True,image_verified=True,
        image_represents_event=True,image_checked_at=now.date().isoformat())
    return True

def event_refresh(now):
    data=read("events.json")
    bykey={key(e):e for e in data["events"]}
    results=[]
    artwork=[]
    for s in read("sources.json")["sources"]:
        if s["parser"] not in {"smarticket","habama","generic"}: continue
        try:
            resp=requests.get(s["url"],timeout=25,headers={"User-Agent":"ISNET-Events/1.0 public calendar","Accept-Language":"he-IL,he;q=0.9"})
            resp.raise_for_status()
            if urlsplit(resp.url).hostname!=urlsplit(s["url"]).hostname: raise ValueError("unexpected redirect")
            config={**s,"name":s["id"],"source_type":"secondary" if s["parser"]=="habama" else "official"}
            soup=BeautifulSoup(resp.text,"html.parser")
            found=source_rows(soup,config)
            if s["parser"]=="smarticket":artwork.extend(smarticket_media(soup,s))
            added=0
            for e in found:
                d=e.get("start_date","");t=e.get("start_time","")
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",d) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",t):continue
                if d<now.date().isoformat() or d>(now.date()+timedelta(days=180)).isoformat():continue
                if not e.get("title") or not e.get("venue") or s["city"] not in CITIES:continue
                # Do not import a venue explicitly identified as outside the two cities.
                if any(c in e["venue"] for c in ("תל אביב","ראשון לציון","פתח תקווה","הרצליה","חולון","נתניה","ירושלים","חיפה","אשדוד")):continue
                dest=e.get("ticket_url") or s["url"]
                if not valid_https(dest):continue
                item=dict(city=s["city"],city_slug="ramat-gan-givatayim",title=e["title"],venue=e["venue"],start_date=d,start_time=t,category=category(e),source_id=s["id"],source_name=s["name"],source_url=dest,listing_url=s["url"],source_scope="listing" if dest==s["url"] else "detail",sources=[dict(name=s["name"],url=dest)],publication_status="published",is_active=e.get("ticket_status")!="sold_out",ticket_status=e.get("ticket_status","unknown"),price_min_ils=None,checked_at=now.date().isoformat(),description="")
                exact=bykey.get(key(item))
                # A unique identical title/time within one city+source can match
                # an editorially normalized venue, without replacing editorial fields.
                if not exact:
                    same=[x for x in bykey.values() if x["city"]==item["city"] and x["source_id"]==item["source_id"] and norm(x["title"])==norm(item["title"]) and x["start_date"]==d and x.get("start_time")==t]
                    if len(same)==1:exact=same[0]
                if exact:
                    exact["checked_at"]=item["checked_at"]
                    if item["ticket_status"]=="sold_out":
                        exact["ticket_status"]="sold_out";exact["is_active"]=False
                    elif item["ticket_status"]!="unknown":
                        exact["ticket_status"]=item["ticket_status"]
                    if exact.get("source_scope")=="listing" and item["source_scope"]=="detail":
                        exact.update(source_url=dest,source_scope="detail")
                    continue
                if not item["is_active"]:continue
                item["event_id"]=make_id(item)
                bykey[key(item)]=item;added+=1
            results.append(dict(source=s["id"],status="ok" if found else "empty_preserved",observed=len(found),added=added))
        except Exception as ex:
            results.append(dict(source=s["id"],status="failed_preserved",error=str(ex)[:220]))
    # Only one extra organizer page per refresh; no model calls.
    try:
        resp=requests.get("https://t-g.co.il/",timeout=25,headers={"User-Agent":"ISNET-Events/1.0 public calendar"})
        resp.raise_for_status()
        if urlsplit(resp.url).hostname!="t-g.co.il":raise ValueError("unexpected redirect")
        artwork.extend(theater_media(BeautifulSoup(resp.text,"html.parser")))
    except Exception as ex:
        results.append(dict(source="tg-artwork",status="failed_preserved",error=str(ex)[:220]))
    matched=0
    for item in bykey.values():
        if item.get("end_date",item["start_date"])<now.date().isoformat():continue
        matched+=attach_media(item,media_match(item,artwork),now)
    results.append(dict(source="official-artwork",status="ok" if artwork else "empty_preserved",observed=len(artwork),updated=matched,covered=sum(bool(e.get("image_verified")) for e in bykey.values())))
    # Retain archived rows and editorial metadata; UI filters past rows.
    data["events"]=sorted(bykey.values(),key=lambda e:(e["start_date"],e.get("start_time",""),e["city"],e["title"]))
    data["generated_at"]=now.date().isoformat()
    save("events.json",data)
    return results

def cinema_collect(v, now):
    """Read Cineworld public data using exact configured host and branch."""
    from planet_rishon_source import collect
    if v["id"]=="planet-ayalon":
        rows=collect(branch=v["branch_id"],branch_url=v["official_url"],city_name="אילון")
        return rows
    host="https://www.rav-hen.co.il"
    branch=v["branch_id"]
    resp=requests.get(v["official_url"],timeout=25);resp.raise_for_status()
    comp=BeautifulSoup(resp.text,"html.parser").select_one("schedule-component")
    if not comp or comp.get("data-default-cinema")!=branch or "גבעתיים" not in comp.get("data-title-param",""):raise ValueError("Rav Hen branch identity not verified")
    base=host+"/il/data-api-service/v1/quickbook/10100"
    def get(url):
        r=requests.get(url,timeout=25);r.raise_for_status();return r.json()["body"]
    until=(now.date()+timedelta(days=14)).isoformat()
    dates=get(base+"/dates/in-cinema/"+branch+"/until/"+until+"?attr=")["dates"]
    dates=sorted(set(d for d in dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}",d) and now.date().isoformat()<=d<=until))
    if not dates:raise ValueError("No confirmed Rav Hen dates")
    rows={}
    for day in dates:
        b=get(base+"/film-events/in-cinema/"+branch+"/at-date/"+day+"?attr=")
        films={str(f["id"]):f for f in b["films"]}
        for e in b["events"]:
            if str(e["cinemaId"])!=branch or e["businessDay"]!=day:raise ValueError("wrong branch/day")
            f=films[str(e["filmId"])]
            dt=datetime.fromisoformat(e["eventDateTime"])
            if dt.tzinfo:dt=dt.astimezone(TZ)
            if not 0<=(dt.date()-datetime.fromisoformat(day).date()).days<=1:raise ValueError("session date mismatch")
            if e.get("soldOut") or e.get("compositeBookingLink",{}).get("blockOnlineSales"):continue
            r=rows.setdefault(str(f["id"]),dict(source_id=str(f["id"]),title=f["name"],source_url=f.get("link"),genres=[],runtime_minutes=f.get("length"),schedule={}))
            r["schedule"].setdefault(dt.date().isoformat(),set()).add(dt.strftime("%H:%M"))
    if not rows:raise ValueError("No sessions; preserving previous snapshot")
    for r in rows.values():r["schedule"]={d:sorted(t) for d,t in r["schedule"].items()}
    return list(rows.values())
def cinema_refresh(now):
    data=read("cinema.json")
    results=[]
    for v in data["venues"]:
        try:
            rows=cinema_collect(v,now)
            if not rows or any(not r.get("schedule") or not r.get("title") for r in rows):raise ValueError("incomplete snapshot")
            # Only the successfully verified branch is replaced.
            candidate=copy.deepcopy(data)
            for m in candidate["movies"]:m["venues"]=[x for x in m["venues"] if x["id"]!=v["id"]]
            for row in rows:
                matching=[m for m in candidate["movies"] if norm(m["title"])==norm(row["title"])]
                if len(matching)==1:m=matching[0]
                else:
                    m=dict(id=v["id"]+"-"+row["source_id"],title=row["title"],genres=row.get("genres",[]),is_family=row.get("is_family",False),runtime_minutes=row.get("runtime_minutes"),venues=[])
                    candidate["movies"].append(m)
                schedule={d:sorted(set(times)) for d,times in row["schedule"].items()}
                m["venues"].append({**v,"schedule":schedule,"source_url":v["official_url"],"schedule_status":"official","schedule_checked_at":now.date().isoformat(),"booking_url":v["official_url"]})
            data=candidate
            results.append(dict(source=v["id"],status="ok",films=len(rows)))
        except Exception as ex:
            results.append(dict(source=v["id"],status="failed_preserved",error=str(ex)[:220]))
    data["movies"]=[m for m in data["movies"] if m["venues"]]
    if any(r["status"]=="ok" for r in results):data["updated_at"]=now.date().isoformat()
    save("cinema.json",data)
    return results
def main():
    p=argparse.ArgumentParser();p.add_argument("section",choices=["events","cinema"]);args=p.parse_args()
    now=datetime.now(TZ)
    outcomes=event_refresh(now) if args.section=="events" else cinema_refresh(now)
    report_file=DATA/"refresh-status.json"
    report=json.loads(report_file.read_text()) if report_file.exists() else {}
    report[args.section]=dict(checked_at=now.isoformat(),sources=outcomes)
    save("refresh-status.json",report)
    print(json.dumps(report[args.section],ensure_ascii=False,indent=2))
if __name__=="__main__":main()
