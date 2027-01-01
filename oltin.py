"""Oltin (XAU/USD) H1 signali: EMA 50/200 + RSI + ATR -> Telegram. Savdo OCHMAYDI."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SL_ATR = 1.5
RR = 2.0
# para: (narxdagi kasr xonalari, "mening strategiyam" SL zaxirasi)
PAIRS = {"XAU/USD": (2, 5.0), "EUR/USD": (5, 0.0010)}  # oltin: 5$, EURUSD: 10 pips
MIN_DAY_BARS = 12  # bundan kam shamli kun (bayram qoldig'i) to'liq kun emas
NY = ZoneInfo("America/New_York")


def ema(values, n):
    k = 2 / (n + 1)
    e = sum(values[:n]) / n
    for v in values[n:]:
        e += (v - e) * k
    return e


def rsi(closes, n=14):
    diff = [b - a for a, b in zip(closes, closes[1:])]
    up = sum(max(d, 0) for d in diff[:n]) / n
    down = sum(max(-d, 0) for d in diff[:n]) / n
    for d in diff[n:]:
        up = (up * (n - 1) + max(d, 0)) / n
        down = (down * (n - 1) + max(-d, 0)) / n
    return 100.0 if down == 0 else 100 - 100 / (1 + up / down)


def atr(c, n=14):
    tr = [max(b["high"] - b["low"], abs(b["high"] - a["close"]), abs(b["low"] - a["close"]))
          for a, b in zip(c, c[1:])]
    return sum(tr[-n:]) / n


def signal(candles, symbol="XAU/USD"):
    """candles: eskidan yangiga, hammasi yopilgan. Signal matni yoki None."""
    if len(candles) < 250:
        raise ValueError(f"Ma'lumot kam: {len(candles)} ta sham")
    closes = [x["close"] for x in candles]
    fast, slow, r, a = ema(closes, 50), ema(closes, 200), rsi(closes), atr(candles)
    last = candles[-1]
    o, h, l, c = last["open"], last["high"], last["low"], last["close"]
    sell = fast < slow and c < fast and h >= fast - 0.5 * a and c < o and 35 < r < 60
    buy = fast > slow and c > fast and l <= fast + 0.5 * a and c > o and 40 < r < 65
    if not (sell or buy):
        return None
    side, sign = ("BUY", 1) if buy else ("SELL", -1)
    d = PAIRS[symbol][0]
    dist = SL_ATR * a
    return (f"{symbol} {side} (H1)\nNarx: {c:.{d}f}\nSL: {c - sign * dist:.{d}f}\n"
            f"TP: {c + sign * dist * RR:.{d}f}\nRSI: {r:.0f}\n"
            "Bu maslahat emas. Yangiliklarni va XM narxini tekshiring.")


def trade_day(candle):
    """XM kuni: Nyu-York 17:00 da almashadi (server vaqti 00:00)."""
    return (candle["time"].astimezone(NY) + timedelta(hours=7)).date()


def day_levels(candles, day):
    """`day` dan oldingi oxirgi to'liq kun bo'yicha chiziqlar."""
    days = {}
    for x in candles:
        d = trade_day(x)
        if d < day and d.weekday() < 5:
            days.setdefault(d, []).append(x)
    full = [d for d, bars in days.items() if len(bars) >= MIN_DAY_BARS]
    if not full:
        return None
    d = max(full)
    high = max(x["high"] for x in days[d])
    low = min(x["low"] for x in days[d])
    half = (high - low) / 2
    return {"day": d, "high": high, "low": low, "mid": low + half,
            "top": high + half, "bottom": low - half}


def my_signal(candles, symbol="XAU/USD"):
    """H1 shami o'rta chiziqni kesib yopilsa signal; har yo'nalishda kuniga bitta."""
    day = trade_day(candles[-1])
    lv = day_levels(candles, day)
    if not lv:
        return None
    mid = lv["mid"]
    d, buffer = PAIRS[symbol]

    def cross(i):
        prev, cur = candles[i - 1]["close"], candles[i]["close"]
        if prev <= mid < cur:
            return "BUY"
        if prev >= mid > cur:
            return "SELL"
        return None

    last = len(candles) - 1
    side = cross(last)
    if not side or any(cross(i) == side for i in range(1, last) if trade_day(candles[i]) == day):
        return None
    c = candles[-1]["close"]
    sign, tp = (1, lv["top"]) if side == "BUY" else (-1, lv["bottom"])
    if sign * (tp - c) <= 0:  # narx TP dan o'tib ketgan
        return None
    return (f"MENING STRATEGIYAM: {symbol} {side}\nNarx: {c:.{d}f}\nSL: {mid - sign * buffer:.{d}f}\n"
            f"TP: {tp:.{d}f}\nO'rta chiziq: {mid:.{d}f} ({lv['day']:%d.%m} kuni)\n"
            "Bu maslahat emas. Yangiliklarni va XM narxini tekshiring.")


def levels_text(lv, symbol="XAU/USD"):
    d = PAIRS[symbol][0]
    return (f"Mening strategiyam ({lv['day']:%d.%m} kuni):\nTepa qizil: {lv['top']:.{d}f}\n"
            f"Tepa yashil: {lv['high']:.{d}f}\nSabzi: {lv['mid']:.{d}f}\n"
            f"Past yashil: {lv['low']:.{d}f}\nPast qizil: {lv['bottom']:.{d}f}")


def get_json(url, data=None):
    host = urllib.parse.urlsplit(url).hostname  # to'liq URL logga chiqmaydi: ichida kalit bor
    try:
        with urllib.request.urlopen(url, data=data, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            body = json.load(e)
            reason = str(body.get("description") or body.get("message") or "")
        except Exception:
            reason = ""
        for key in ("TWELVE_API_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID"):
            if os.environ.get(key):
                reason = reason.replace(os.environ[key], "***")
        raise SystemExit(f"So'rov xatosi ({host}): HTTP {e.code} {reason}")
    except Exception as e:
        raise SystemExit(f"So'rov xatosi ({host}): {type(e).__name__}")


def fetch(api_key, now, symbol="XAU/USD"):
    query = urllib.parse.urlencode({"symbol": symbol, "interval": "1h", "outputsize": 600,
                                    "timezone": "UTC", "apikey": api_key})
    data = get_json("https://api.twelvedata.com/time_series?" + query)
    if data.get("status") != "ok":
        raise SystemExit(f"API xatosi: {data.get('code')} {data.get('message')}")
    candles = []
    for v in reversed(data["values"]):
        start = datetime.strptime(v["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        if start + timedelta(hours=1) <= now:  # faqat yopilgan shamlar
            candles.append({"time": start, **{k: float(v[k]) for k in ("open", "high", "low", "close")}})
    return candles


def send(token, chat_id, text):
    body = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    get_json(f"https://api.telegram.org/bot{token}/sendMessage", body)


def main():
    env = os.environ
    for k in ("TWELVE_API_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID"):
        if k in env:
            env[k] = env[k].strip()
    missing = [k for k in ("TWELVE_API_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID") if not env.get(k)]
    if missing:
        sys.exit("Secrets yetishmayapti: " + ", ".join(missing))
    now = datetime.now(timezone.utc)

    def post(text):
        send(env["TELEGRAM_TOKEN"], env["TELEGRAM_CHAT_ID"], text)

    errors = []
    for symbol in PAIRS:
        try:  # bitta paradagi xato qolganini to'xtatmaydi
            check(symbol, env, now, post)
        except (SystemExit, ValueError) as e:
            print(f"{symbol}: {e}")
            errors.append(symbol)
    if errors:
        sys.exit("Xato: " + ", ".join(errors))


def check(symbol, env, now, post):
    candles = fetch(env["TWELVE_API_KEY"], now, symbol)
    d = PAIRS[symbol][0]
    if env.get("TEST") == "true":
        text = f"Sinov: bot ishlayapti. {symbol} oxirgi narx: {candles[-1]['close']:.{d}f}"
        # keyingi savdo kuni uchun: oxirgi to'liq kun
        lv = day_levels(candles, now.date() + timedelta(days=1))
        post(text + ("\n\n" + levels_text(lv, symbol) if lv else ""))
    # Bozor yopiq bo'lsa yoki sham eski bo'lsa, signal takrorlanmaydi
    if now - (candles[-1]["time"] + timedelta(hours=1)) >= timedelta(hours=1):
        print(f"{symbol}: yangi sham yo'q (bozor yopiq bo'lishi mumkin).")
        return
    found = [t for t in (signal(candles, symbol), my_signal(candles, symbol)) if t]
    if not found:
        print(f"{symbol}: signal yo'q.")
    for text in found:
        print(text)
        post(text)


if __name__ == "__main__":
    main()
