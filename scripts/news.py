"""NHKニュースの見出しを取って news.json に書く（主要3件＋経済2件）。
見出しだけを使い、本文は取らない。取れなかったときは前の news.json をそのまま残す。
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    ("主要", 3, ["https://www3.nhk.or.jp/rss/news/cat0.xml", "https://www.nhk.or.jp/rss/news/cat0.xml"]),
    ("経済", 2, ["https://www3.nhk.or.jp/rss/news/cat5.xml", "https://www.nhk.or.jp/rss/news/cat5.xml"]),
]


def fetch(urls):
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (weather-clock)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                root = ET.fromstring(r.read())
            out = []
            for it in root.iter("item"):
                t = (it.findtext("title") or "").strip()
                if not t:
                    continue
                pub = it.findtext("pubDate") or ""
                try:
                    pub = parsedate_to_datetime(pub).astimezone(timezone.utc).isoformat()
                except Exception:
                    pub = ""
                out.append({"title": t, "pub": pub})
            if out:
                return out
        except Exception as e:  # 次のアドレスを試す
            print(f"取得失敗 {u}: {e}", file=sys.stderr)
    return []


def main():
    items, seen = [], set()
    for cat, n, urls in FEEDS:
        k = 0
        for it in fetch(urls):
            if it["title"] in seen:
                continue
            seen.add(it["title"])
            items.append({"cat": cat, **it})
            k += 1
            if k >= n:
                break
    if not items:
        print("ニュースが取れなかったので前のものを残す", file=sys.stderr)
        return
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump({"fetched_at": datetime.now(timezone.utc).isoformat(), "items": items}, f, ensure_ascii=False)
    print(f"ニュース {len(items)} 件")


if __name__ == "__main__":
    main()
