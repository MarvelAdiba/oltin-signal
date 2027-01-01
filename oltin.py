"""Oltin (XAU/USD) H1 signali: EMA 50/200 + RSI + ATR -> Telegram. Savdo OCHMAYDI."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SL_ATR = 1.5
RR = 2.0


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


def signal(candles):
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
    dist = SL_ATR * a
    return (f"XAU/USD {side} (H1)\nNarx: {c:.2f}\nSL: {c - sign * dist:.2f}\n"
            f"TP: {c + sign * dist * RR:.2f}\nRSI: {r:.0f}\n"
            "Bu maslahat emas. Yangiliklarni va XM narxini tekshiring.")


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


def fetch(api_key, now):
    query = urllib.parse.urlencode({"symbol": "XAU/USD", "interval": "1h", "outputsize": 600,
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
    candles = fetch(env["TWELVE_API_KEY"], now)
    test = env.get("TEST") == "true"
    if test:
        send(env["TELEGRAM_TOKEN"], env["TELEGRAM_CHAT_ID"],
             f"Sinov: bot ishlayapti. Oxirgi narx: {candles[-1]['close']:.2f}")
    # Bozor yopiq bo'lsa yoki sham eski bo'lsa, signal takrorlanmaydi
    if now - (candles[-1]["time"] + timedelta(hours=1)) >= timedelta(hours=1):
        print("Yangi sham yo'q (bozor yopiq bo'lishi mumkin).")
        return
    text = signal(candles)
    print(text or "Signal yo'q.")
    if text:
        send(env["TELEGRAM_TOKEN"], env["TELEGRAM_CHAT_ID"], text)


if __name__ == "__main__":
    main()
