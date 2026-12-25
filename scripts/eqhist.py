"""地震の履歴ページ用：P2P地震情報から震度3以上の地震を新しい順に集め、
軽い形（時刻・震度・震源・規模・深さ・緯度経度）にして eqhist.json に書く。
元のデータは観測点の一覧を含んでとても大きいので、iPhoneではなくここで取って小さくする。"""
import json
import sys
import urllib.request
from datetime import datetime, timezone

URL = "https://api.p2pquake.net/v2/jma/quake?limit=100&order=-1&min_scale=30&offset={}"


def main():
    out, seen = [], set()
    for page in range(5):
        try:
            req = urllib.request.Request(URL.format(page * 100), headers={"User-Agent": "weather-clock/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                a = json.load(r)
        except Exception as e:
            print("取得失敗", e, file=sys.stderr)
            break
        if not a:
            break
        for x in a:
            e = x.get("earthquake") or {}
            t = e.get("time")
            if not t or t in seen or (e.get("maxScale") or 0) < 30:
                continue
            seen.add(t)
            h = e.get("hypocenter") or {}
            out.append({"t": t, "sc": e.get("maxScale"), "n": h.get("name") or "", "m": h.get("magnitude"),
                        "d": h.get("depth"), "la": h.get("latitude"), "lo": h.get("longitude")})
        if len(out) >= 60:
            break
    if not out:
        sys.exit(1)
    out.sort(key=lambda q: q["t"], reverse=True)
    with open("eqhist.json", "w", encoding="utf-8") as f:
        json.dump({"fetched_at": int(datetime.now(timezone.utc).timestamp()), "items": out[:60]}, f, ensure_ascii=False)
    print("地震の履歴", len(out), "件")


if __name__ == "__main__":
    main()
