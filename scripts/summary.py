"""経済総合ページ用：主な指数・為替・商品・暗号資産の現在値と前日比を summary.json に書く。
Yahoo Financeのチャート情報（1日分）から、現在値と前日終値だけを使う。
1つ取れなくても他は書く。記号の候補が複数あるものは、取れた最初のものを使う。"""
import json, sys, urllib.request, datetime

# (キー, 表示名, [Yahooの記号の候補], 単位)
ITEMS = [
    ("spx", "S&P 500", ["^GSPC"], ""),
    ("dow", "DOW", ["^DJI"], ""),
    ("ndq", "NASDAQ", ["^IXIC"], ""),
    ("nk", "NIKKEI 225", ["^N225"], ""),
    ("topix", "TOPIX", ["^TOPX", "^TPX", "998405.T", "1306.T"], ""),
    ("acwi", "ALL COUNTRY", ["ACWI"], "$"),
    ("btc", "BITCOIN", ["BTC-JPY"], "円"),
    ("gold", "GOLD", ["GC=F"], "$"),
    ("usdjpy", "USD/JPY", ["JPY=X"], "円"),
    ("us10y", "米10年債", ["^TNX"], "%"),
    ("wti", "WTI原油", ["CL=F"], "$"),
    ("vix", "VIX", ["^VIX"], ""),
]


def get(code):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.request.quote(code, safe="") + "?range=1d&interval=1h"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["chart"]["result"][0]["meta"]


def main():
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    out = []
    for key, name, codes, unit in ITEMS:
        for code in codes:
            try:
                m = get(code)
                px = m.get("regularMarketPrice")
                prev = m.get("chartPreviousClose") or m.get("previousClose")
                if px is None or not prev:
                    raise ValueError("price missing")
                reg = m.get("currentTradingPeriod", {}).get("regular", {})
                out.append({
                    "k": key, "name": "TOPIX ETF(1306)" if code == "1306.T" else name, "code": code, "unit": unit,
                    "close": round(px, 4), "prev": round(prev, 4),
                    "change": round(px - prev, 4), "pct": round((px - prev) / prev * 100, 2),
                    "time": m.get("regularMarketTime"),
                    "open": bool(reg.get("start", 0) <= now <= reg.get("end", 0)),
                })
                print(name, code, px, round((px - prev) / prev * 100, 2))
                break
            except Exception as e:
                print(name, code, "ERROR", e, file=sys.stderr)
    if not out:
        sys.exit(1)
    with open("summary.json", "w", encoding="utf-8") as f:
        json.dump({"fetched_at": int(now), "items": out}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
