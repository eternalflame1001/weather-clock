"""市場が開いている（またはまもなく開く）かを判定する。GitHub Actionsの繰り返し処理が使う。
終了コード 0＝続ける、1＝止める。祝日は考えない（祝日に動いても無料の公開リポジトリなので問題ない）。"""
import datetime, sys
from zoneinfo import ZoneInfo

SOON = datetime.timedelta(minutes=75)  # 開始まで75分以内なら待って取り続ける
SESSIONS = [  # (タイムゾーン, 開始, 終了)  終了は引けのデータが確定するまで少し余裕を持たせる
    ("Asia/Tokyo", (9, 0), (15, 45)),
    ("America/New_York", (9, 30), (16, 15)),
]

def active(now):
    for tz, (sh, sm), (eh, em) in SESSIONS:
        t = now.astimezone(ZoneInfo(tz))
        if t.weekday() >= 5:
            continue
        start = t.replace(hour=sh, minute=sm, second=0, microsecond=0)
        end = t.replace(hour=eh, minute=em, second=0, microsecond=0)
        if start - SOON <= t <= end:
            return True
    return False

if __name__ == "__main__":
    now = datetime.datetime.now(datetime.timezone.utc)
    sys.exit(0 if active(now) else 1)
