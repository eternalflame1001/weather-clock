"""日経平均（^N225）の当日データをYahoo Financeから取り、nikkei.json に書き出す。
GitHub Actionsから定期実行される。ページ（index.html）はこのJSONを読む。"""
import json, urllib.request, datetime, sys

URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5EN225?range=1d&interval=5m"
JST = datetime.timezone(datetime.timedelta(hours=9))

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def main():
    res = get(URL)["chart"]["result"][0]
    m = res["meta"]
    ts = res.get("timestamp") or []
    closes = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    series = []
    for t, c in zip(ts, closes):
        if c is None:
            continue
        series.append({"t": datetime.datetime.fromtimestamp(t, JST).strftime("%H:%M"), "c": round(c, 2)})
    price = m.get("regularMarketPrice")
    prev = m.get("chartPreviousClose") or m.get("previousClose")
    if price is None or prev is None:
        sys.exit("price missing")
    reg = m.get("currentTradingPeriod", {}).get("regular", {})
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    out = {
        "symbol": "N225",
        "close": round(price, 2),
        "previous_close": round(prev, 2),
        "change": round(price - prev, 2),
        "percent_change": round((price - prev) / prev * 100, 2),
        "high": m.get("regularMarketDayHigh"),
        "low": m.get("regularMarketDayLow"),
        "market_time": m.get("regularMarketTime"),
        "is_market_open": bool(reg.get("start", 0) <= now <= reg.get("end", 0)),
        "fetched_at": int(now),
        "series": series,
    }
    with open("nikkei.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(out["close"], out["change"], len(series))

if __name__ == "__main__":
    main()
