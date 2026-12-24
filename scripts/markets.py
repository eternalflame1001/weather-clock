"""日経平均（^N225）・S&P500（^GSPC）・ナスダック総合（^IXIC）の当日データをYahoo Financeから取り、
nikkei.json / sp500.json / nasdaq.json に書き出す。GitHub Actionsから定期実行される。
ページ（index.html）はこのJSONを読む。"""
import json, urllib.request, datetime, sys
from zoneinfo import ZoneInfo

MARKETS = [
    ("%5EN225", "N225", "nikkei.json", "Asia/Tokyo"),
    ("%5EGSPC", "SPX", "sp500.json", "America/New_York"),
    ("%5EIXIC", "IXIC", "nasdaq.json", "America/New_York"),
    ("JPY%3DX", "USDJPY", "usdjpy.json", "Asia/Tokyo"),
    ("CNYJPY%3DX", "CNYJPY", "cnyjpy.json", "Asia/Tokyo"),
    ("CNY%3DX", "USDCNY", "usdcny.json", "Asia/Tokyo"),
    ("EURJPY%3DX", "EURJPY", "eurjpy.json", "Asia/Tokyo"),
    ("GBPJPY%3DX", "GBPJPY", "gbpjpy.json", "Asia/Tokyo"),
    ("AUDJPY%3DX", "AUDJPY", "audjpy.json", "Asia/Tokyo"),
    ("TWDJPY%3DX", "TWDJPY", "twdjpy.json", "Asia/Tokyo"),
]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def fetch(code, symbol, tzname):
    tz = ZoneInfo(tzname)
    res = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{code}?range=1d&interval=5m")["chart"]["result"][0]
    m = res["meta"]
    ts = res.get("timestamp") or []
    closes = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    series = [{"t": datetime.datetime.fromtimestamp(t, tz).strftime("%H:%M"), "c": round(c, 2)}
              for t, c in zip(ts, closes) if c is not None]
    price = m.get("regularMarketPrice")
    prev = m.get("chartPreviousClose") or m.get("previousClose")
    if price is None or prev is None:
        raise ValueError(f"{symbol}: price missing")
    reg = m.get("currentTradingPeriod", {}).get("regular", {})
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    nd = 4 if ("CNY" in symbol or "TWD" in symbol) else 2  # 人民元は小数4桁まで残す
    return {
        "symbol": symbol,
        "close": round(price, nd),
        "previous_close": round(prev, nd),
        "change": round(price - prev, nd),
        "percent_change": round((price - prev) / prev * 100, 2),
        "high": m.get("regularMarketDayHigh"),
        "low": m.get("regularMarketDayLow"),
        "market_time": m.get("regularMarketTime"),
        "is_market_open": bool(reg.get("start", 0) <= now <= reg.get("end", 0)),
        "fetched_at": int(now),
        "series": series,
    }

def main():
    ok = 0
    for code, symbol, fname, tzname in MARKETS:
        try:
            out = fetch(code, symbol, tzname)
            with open(fname, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
            print(symbol, out["close"], out["change"], len(out["series"]))
            ok += 1
        except Exception as e:  # 片方が失敗しても、もう片方は保存する
            print(symbol, "ERROR", e, file=sys.stderr)
    if not ok:
        sys.exit(1)

if __name__ == "__main__":
    main()
