"""「今日は何の日」ページ用：日本語版ウィキペディアの日付の記事（例：12月24日）から
「記念日・年中行事」と「できごと」を取り出して onthisday.json に書く（今日と明日の2日分）。
内容はウィキペディア（CC BY-SA）なので、ページ側に出典を表示する。
同じ日付のファイルが既にあれば取り直さない。"""
import json
import os
import random
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "weather-clock/1.0 (https://github.com/eternalflame1001/weather-clock)"}


def wikitext(title):
    url = "https://ja.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": title, "prop": "wikitext", "format": "json", "formatversion": "2"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)["parse"]["wikitext"]


def strip_templates(s):
    out, depth, i = [], 0, 0
    while i < len(s):
        if s.startswith("{{", i):
            depth += 1
            i += 2
        elif s.startswith("}}", i) and depth:
            depth -= 1
            i += 2
        else:
            if not depth:
                out.append(s[i])
            i += 1
    return "".join(out)


def clean(s):
    s = re.sub(r"<ref[^>]*/>", "", s)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\{\{(?:仮リンク|ill2?|lang\|[a-z-]+)\|([^|}]*)[^}]*\}\}", r"\1", s)
    s = strip_templates(s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = s.replace("'''", "").replace("''", "")
    s = re.sub(r"（\s*）|\(\s*\)", "", s)
    return re.sub(r"\s+", " ", s).strip(" 　:：")


def section(text, names):
    lines, on, level = [], False, 0
    for ln in text.splitlines():
        m = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", ln)
        if m:
            lv = len(m.group(1))
            if on and lv <= level:
                break
            if not on and any(n in m.group(2) for n in names):
                on, level = True, lv
            continue
        if on:
            lines.append(ln)
    return lines


def parse(title, seed):
    t = wikitext(title)
    days = []
    for ln in section(t, ["記念日・年中行事", "記念日"]):
        if ln.startswith("*") and not ln.startswith("*:") and not ln.startswith("**"):
            c = clean(ln.lstrip("* "))
            if c and len(c) <= 60:
                days.append(c)
    events = []
    for ln in section(t, ["できごと", "出来事"]):
        if ln.startswith("*") and not ln.startswith("*:"):
            c = clean(ln.lstrip("* "))
            m = re.match(r"^(紀元前)?(\d{1,4})年(?:（[^）]*）)?\s*[-‐–—－]\s*(.+)$", c)
            if m and len(m.group(3)) >= 6 and not re.search(r"虐殺|テロ|殺害|暴徒|爆弾|襲撃|処刑|自殺", m.group(3)):  # 朝から重い話題は避ける
                events.append({"y": (m.group(1) or "") + m.group(2) + "年", "t": m.group(3)[:90]})
    rnd = random.Random(seed)
    pick = sorted(rnd.sample(events, min(6, len(events))), key=lambda e: (e["y"].startswith("紀元前"), int(re.sub(r"\D", "", e["y"]) or 0)))
    return {"days": days[:10], "events": pick}


def main():
    now = datetime.now(JST)
    out = {}
    try:
        with open("onthisday.json", encoding="utf-8") as f:
            old = json.load(f)
    except Exception:
        old = {}
    for d in (now, now + timedelta(days=1)):
        key = d.strftime("%m-%d")
        if key in old.get("data", {}):
            out[key] = old["data"][key]
            continue
        try:
            out[key] = parse(f"{d.month}月{d.day}日", d.strftime("%Y%m%d"))
            print(key, len(out[key]["days"]), "記念日", len(out[key]["events"]), "できごと")
        except Exception as e:
            print(key, "取得失敗", e, file=sys.stderr)
    if out:
        with open("onthisday.json", "w", encoding="utf-8") as f:
            json.dump({"fetched_at": int(now.timestamp()), "source": "ウィキペディア日本語版", "data": out}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
