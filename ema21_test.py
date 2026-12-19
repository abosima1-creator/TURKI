"""اختبار: السعر فوق المتوسط 21 على فريمات محددة، مع شرط السعر فوق المتوسط 50 على فريم بوابة.
الدخول عند أول لحظة يتحقق فيها كل الشروط معاً.
الفريمات الأعلى تُقرأ من آخر شمعة مكتملة فقط (بدون نظر للمستقبل)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from upgrade import backtest

MAX_SYMBOLS = 30
COST = 0.001
FRAMES = {"5m": ("60d", "5m"), "15m": ("60d", "15m"), "1h": ("730d", "1h"), "D": ("2y", "1d")}

# كل خيار: (فريم الدخول، فريمات المتوسط 21، فريم بوابة المتوسط 50)
OPTIONS = {
    "15m | EMA21 على 15د": ("15m", ["15m"], None),
    "15m | EMA21 على 15د + MA50 على 15د": ("15m", ["15m"], "15m"),
    "15m | EMA21 على 15د و1س + MA50 على يوم": ("15m", ["15m", "1h"], "D"),
    "1h | EMA21 على 1س": ("1h", ["1h"], None),
    "1h | EMA21 على 1س + MA50 على 1س": ("1h", ["1h"], "1h"),
    "1h | EMA21 على 1س + MA50 على يوم": ("1h", ["1h"], "D"),
    "1h | EMA21 على 1س و يوم + MA50 على يوم": ("1h", ["1h", "D"], "D"),
    "5m | EMA21 على 5د + MA50 على 5د": ("5m", ["5m"], "5m"),
    "5m | EMA21 على 5د و15د + MA50 على 1س": ("5m", ["5m", "15m"], "1h"),
}


def utc(d):
    d = d.copy()
    d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index.tz_convert("UTC")
    return d


def clean(raw):
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return utc(raw[["Open", "High", "Low", "Close", "Volume"]].dropna())


def above_ema21(d):
    return d.Close > d.Close.ewm(span=21, adjust=False).mean()


def above_ma50(d):
    return d.Close > d.Close.rolling(50).mean()


def higher_as_of(index, state_series):
    """حالة الفريم الأعلى من آخر شمعة مكتملة، مربوطة بتوقيت الفريم الحالي."""
    s = state_series.shift(1, fill_value=False).astype(bool).sort_index()
    s = s.reindex(s.index.union(index)).ffill().reindex(index).fillna(False)
    return s.astype(bool)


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
    res = {k: [] for k in OPTIONS}
    for sym in symbols():
        data = {}
        try:
            for fname, (period, interval) in FRAMES.items():
                data[fname] = clean(yf.download(sym, period=period, interval=interval, auto_adjust=True, progress=False))
        except Exception as e:
            print("تعذر", sym, e)
            continue
        if any(len(d) < 250 for d in data.values()):
            continue
        for name, (entry, ema_frames, gate) in OPTIONS.items():
            e = data[entry]
            cond = pd.Series(True, index=e.index)
            for f in ema_frames:
                cond &= above_ema21(data[f]).reindex(e.index, method="ffill").fillna(False) if f == entry else \
                    higher_as_of(e.index, above_ema21(data[f]))
            if gate:
                cond &= above_ma50(data[gate]).reindex(e.index, method="ffill").fillna(False) if gate == entry else \
                    higher_as_of(e.index, above_ma50(data[gate]))
            sig = (cond & ~cond.shift(1, fill_value=False)).astype(bool)
            c = e.Close
            atr = pd.concat([e.High - e.Low, (e.High - c.shift(1)).abs(), (e.Low - c.shift(1)).abs()], axis=1).max(axis=1).rolling(14).mean()
            for t in backtest(e, sig, atr, False, cost=COST)["log"]:
                res[name].append((str(t[0]), t[1]))
    out = {k: stats(v) for k, v in res.items() if len(v) >= 30}
    Path("ema21_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, s in sorted(out.items(), key=lambda kv: -kv[1]["avg_r"]):
        ok = s["avg_r"] > 0.03 and s["h1"] and s["h2"] and s["h1"] > 0.03 and s["h2"] > 0.03 and s["t"] >= 2
        print(k, s, "PASS" if ok else "")
    if not out:
        print("ما فيه صفقات كافية")


if __name__ == "__main__":
    main()
