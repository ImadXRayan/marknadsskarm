"""Hämtar arabiska nyhetsrubriker till news.json (körs av GitHub Actions)."""
import email.utils
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

GENERAL = [
    ("الجزيرة", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9"),
    ("BBC عربي", "https://feeds.bbci.co.uk/arabic/rss.xml"),
    ("فرانس 24", "https://www.france24.com/ar/rss"),
    ("DW عربية", "https://rss.dw.com/rdf/rss-ar-all"),
]
ECONOMY = [
    ("", "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ar&gl=SA&ceid=SA:ar"),
    ("فرانس 24", "https://www.france24.com/ar/%D8%A7%D9%82%D8%AA%D8%B5%D8%A7%D8%AF/rss"),
]


def text(el, tag):
    for child in el:
        if child.tag.split("}")[-1] == tag:
            return (child.text or "").strip()
    return ""


def fetch(src, url, limit=12):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
    out = []
    for item in [e for e in root.iter() if e.tag.split("}")[-1] == "item"][:limit]:
        title = re.sub(r"\s+", " ", text(item, "title"))
        if not title:
            continue
        name = src
        if not name and " - " in title:  # Google News: "Rubrik - Källa"
            title, name = title.rsplit(" - ", 1)
        when = text(item, "pubDate") or text(item, "date")
        try:
            ts = email.utils.parsedate_to_datetime(when).timestamp()
        except Exception:
            try:
                ts = datetime.fromisoformat(when.replace("Z", "+00:00")).timestamp()
            except Exception:
                ts = 0
        out.append({"t": title, "s": name, "ts": ts})
    return out


def collect(feeds, n):
    items, seen = [], set()
    for src, url in feeds:
        try:
            items += fetch(src, url)
        except Exception as e:
            print("fel:", url, e)
    items.sort(key=lambda x: x["ts"], reverse=True)
    out = []
    for i in items:
        if i["t"] not in seen:
            seen.add(i["t"])
            out.append(i)
    return out[:n]


data = {"updated": datetime.now(timezone.utc).isoformat(),
        "general": collect(GENERAL, 30), "economy": collect(ECONOMY, 20)}
with open("news.json", "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False)
print(len(data["general"]), "nyheter,", len(data["economy"]), "ekonomi")
