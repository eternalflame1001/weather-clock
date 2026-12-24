"""NHKニュースの見出しを取って news.json に書く（主要3件＋経済2件）。
見出しだけを使い、本文は取らない。取れなかったときは前の news.json をそのまま残す。
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    # NHKを優先。更新が止まっている（いちばん新しい記事が2日より前）ときは次の候補へ。最後の候補はYahoo!ニュースのトピックス
    ("主要", 3, ["https://www.nhk.or.jp/rss/news/cat0.xml", "https://www3.nhk.or.jp/rss/news/cat0.xml",
                "https://news.yahoo.co.jp/rss/topics/top-picks.xml"]),
    ("経済", 2, ["https://www.nhk.or.jp/rss/news/cat5.xml", "https://www3.nhk.or.jp/rss/news/cat5.xml",
                "https://news.yahoo.co.jp/rss/topics/business.xml"]),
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
            newest = max((o["pub"] for o in out if o["pub"]), default="")
            if out and newest and datetime.now(timezone.utc) - datetime.fromisoformat(newest) < timedelta(days=2):
                print(f"使用 {u}（最新 {newest}）")
                return out
            print(f"古いか空なので使わない {u}（最新 {newest or 'なし'}）", file=sys.stderr)
        except Exception as e:  # 次のアドレスを試す
            print(f"取得失敗 {u}: {e}", file=sys.stderr)
    return []


# ニュース一覧のページ用（分野ごとに多めに取る）
LIST_FEEDS = [
    ("主要", 6, ["https://www.nhk.or.jp/rss/news/cat0.xml", "https://www3.nhk.or.jp/rss/news/cat0.xml", "https://news.yahoo.co.jp/rss/topics/top-picks.xml"]),
    ("経済", 6, ["https://www.nhk.or.jp/rss/news/cat5.xml", "https://www3.nhk.or.jp/rss/news/cat5.xml", "https://news.yahoo.co.jp/rss/topics/business.xml"]),
    ("国際", 6, ["https://www.nhk.or.jp/rss/news/cat6.xml", "https://www3.nhk.or.jp/rss/news/cat6.xml", "https://news.yahoo.co.jp/rss/topics/world.xml"]),
    ("社会", 6, ["https://www.nhk.or.jp/rss/news/cat1.xml", "https://www3.nhk.or.jp/rss/news/cat1.xml", "https://news.yahoo.co.jp/rss/topics/domestic.xml"]),
]


def main():
    lists = {}
    cache = {}
    for cat, n, urls in LIST_FEEDS:
        got = fetch(urls)
        cache[cat] = got
        lists[cat] = got[:n]
    items, seen = [], set()
    for cat, n, urls in FEEDS:
        k = 0
        for it in (cache.get(cat) or fetch(urls)):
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
        json.dump({"fetched_at": datetime.now(timezone.utc).isoformat(), "items": items, "lists": lists}, f, ensure_ascii=False)
    print(f"ニュース {len(items)} 件")


if __name__ == "__main__":
    main()
