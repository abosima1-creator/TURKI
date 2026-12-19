"""اختبار كل مؤشر على حدة (بدون توافق أو فلاتر) على 5 دقائق و15 دقيقة وساعة.
المؤشرات: MACD (تقاطع، وفوق الصفر)، RSI (تجاوز 50، وارتداد من 30)، تقاطع EMA9/EMA21 كمرجع.
كل اختبار يطبع نتيجته مستقلة، ويطبق نفس معيار النجاح: موجب بعد التكلفة في النصفين، و t ≥ 2."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from upgrade import backtest

MAX_SYMBOLS = 30
COST = 0.001
FRAMES = {"5m": ("60d", "5m"), "15m": ("60d", "15m"), "1h": ("730d", "1h")}


def events(d):
    c = d.Close
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    sig = macd.ewm(span=9, adjust=False).mean()
    delta = c.diff()
    g = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    l = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + g / l.where(l > 0))
    e9, e21 = c.ewm(span=9, adjust=False).mean(), c.ewm(span=21, adjust=False).mean()
    up = lambda s: (s > 0) & (s.shift(1) <= 0)           # عبور لأعلى
    cross_up = lambda a, b: (a > b) & (a.shift(1) <= b.shift(1))
    atr = pd.concat([d.High - d.Low, (d.High - c.shift(1)).abs(), (d.Low - c.shift(1)).abs()], axis=1).max(axis=1).rolling(14).mean()
    return {
        "MACD تقاطع فوق الإشارة": (cross_up(macd, sig)).fillna(False),
        "MACD يعبر فوق الصفر": up(macd).fillna(False),
        "RSI يعبر فوق 50": cross_up(rsi, pd.Series(50.0, index=rsi.index)).fillna(False),
        "RSI يرتد من 30": cross_up(rsi, pd.Series(30.0, index=rsi.index)).fillna(False),
        "مرجع: تقاطع EMA9 فوق EMA21": cross_up(e9, e21).fillna(False),
    }, atr


def utc(d):
    d = d.copy()
    d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index.tz_convert("UTC")
    return d


def clean(raw):
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return utc(raw[["Open", "High", "Low", "Close", "Volume"]].dropna())


def symbols():
    path = Path(__file__).with_name("signals.json")
    try:
        items = json.loads(path.read_text(encoding="utf-8"))["markets"]["US"]["items"]
        return [i["symbol"] for i in items][:MAX_SYMBOLS]
    except Exception:
        return ["AAPL", "MSFT", "NVDA", "AMD", "TSLA", "META"]


def stats(values):
    r = np.array([x[1] for x in values])
    days = sorted(x[0] for x in values)
    cut = days[len(days) // 2]
    h1 = [x[1] for x in values if x[0] < cut]
    h2 = [x[1] for x in values if x[0] >= cut]
    t = float(r.mean() / r.std() * len(r) ** 0.5) if r.std() > 0 else 0.0
    return {"n": len(r), "win": round(float((r > 0).mean() * 100), 1), "avg_r": round(float(r.mean()), 3),
            "t": round(t, 1), "h1": round(float(np.mean(h1)), 3) if h1 else None,
            "h2": round(float(np.mean(h2)), 3) if h2 else None}


def main():
    res = {}
    for sym in symbols():
        for fname, (period, interval) in FRAMES.items():
            try:
                d = clean(yf.download(sym, period=period, interval=interval, auto_adjust=True, progress=False))
            except Exception as e:
                print("تعذر", sym, fname, e)
                continue
            if len(d) < 300:
                continue
            ev, atr = events(d)
            for name, sig in ev.items():
                sig = sig.reindex(d.index).fillna(False).astype(bool)
                for t in backtest(d, sig, atr, False, cost=COST)["log"]:
                    res.setdefault(f"{fname} | {name}", []).append((str(t[0]), t[1]))
    out = {k: stats(v) for k, v in res.items() if len(v) >= 30}
    Path("single_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, s in sorted(out.items(), key=lambda kv: -kv[1]["avg_r"]):
        ok = s["avg_r"] > 0.03 and s["h1"] and s["h2"] and s["h1"] > 0.03 and s["h2"] > 0.03 and s["t"] >= 2
        print(k, s, "PASS" if ok else "")
    if not out:
        print("ما فيه صفقات كافية")


if __name__ == "__main__":
    main()
