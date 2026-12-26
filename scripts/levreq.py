"""旅先のイベントの依頼：ページ（levCheck）が ntfy.sh に送った「市の名前と0.1度に丸めた位置」を読み、
levreq.json に書く（data ブランチに保存され、1時間ごとのClaudeの確認が読む）。
ntfy.sh は12時間分だけ残すので、毎回その12時間分から作り直す（状態は持たない）。
誰でも送れる伝言板なので、日本の市区町村名と日本の範囲の位置になっているものだけを残す。"""
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
TOPIC = "wc-lev-e35f5523d5d5e655"
UA = {"User-Agent": "weather-clock/1.0 (https://github.com/eternalflame1001/weather-clock)"}
KANJI = r"[\u3005\u30f6\u30fc\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]"
CITY = re.compile(rf"^{KANJI}{{1,10}}[市区町村]$")
PREF = re.compile(rf"^{KANJI}{{1,3}}[都道府県]$")


def main():
    url = f"https://ntfy.sh/{TOPIC}/json?poll=1&since=12h"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        lines = r.read().decode("utf-8").splitlines()
    latest = {}
    for line in lines:
        try:
            m = json.loads(line)
            if m.get("event") != "message":
                continue
            q = json.loads(m.get("message", ""))
            pref, city = str(q.get("pref", "")), str(q.get("city", ""))
            lat, lon, rad = float(q.get("lat")), float(q.get("lon")), int(q.get("rad", 20))
        except Exception:
            continue
        if not (PREF.match(pref) and CITY.match(city)):
            continue
        if not (20 <= lat <= 46 and 122 <= lon <= 154) or rad not in (10, 20, 30, 50, 100):
            continue
        t = int(m.get("time", 0))
        key = pref + city
        if key not in latest or t > latest[key]["t"]:
            latest[key] = {"t": t, "pref": pref, "city": city,
                           "lat": round(lat, 1), "lon": round(lon, 1), "rad": rad}
    reqs = sorted(latest.values(), key=lambda x: -x["t"])[:10]
    for q in reqs:
        q["time"] = datetime.fromtimestamp(q.pop("t"), JST).strftime("%Y-%m-%dT%H:%M+09:00")
    out = {"updated": datetime.now(JST).strftime("%Y-%m-%dT%H:%M+09:00"), "requests": reqs}
    with open("levreq.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"levreq: {len(reqs)}件")


if __name__ == "__main__":
    main()
