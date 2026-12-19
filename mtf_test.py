"""اختبار توافق MACD وRSI وStochastic على فريم الساعة مع تأكيد من اليومي.
يقارن: (أ) الإشارة على الساعة وحدها، (ب) نفس الإشارة بشرط أن اليومي (أمس) إيجابي.
يشتغل في GitHub Actions ويطبع النتائج."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from upgrade import backtest

MAX_SYMBOLS = 40
COST = 0.001


def indicators(d):
    c, h, l = d.Close, d.High, d.Low
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss.where(loss > 0))
    ll, hh = l.rolling(14).min(), h.rolling(14).max()
    k = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
    dline = k.rolling(3).mean()
    bullish = (macd > signal) & (rsi > 50) & (k > dline) & (k < 80)
    atr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1).rolling(14).mean()
    return bullish, atr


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


def naive_dates(index):
    """تحويل التواريخ إلى أيام بدون منطقة زمنية، حتى تتطابق الساعات مع اليوميات."""
    if index.tz is not None:
        index = index.tz_localize(None)
    return index.normalize()


def clean(raw):
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return raw[["Open", "High", "Low", "Close", "Volume"]].dropna()


def symbols():
    path = Path(__file__).with_name("signals.json")
    try:
        items = json.loads(path.read_text(encoding="utf-8"))["markets"]["US"]["items"]
        return [i["symbol"] for i in items][:MAX_SYMBOLS]
    except Exception:
        return ["AAPL", "MSFT", "NVDA", "AMD", "TSLA", "META", "AMZN", "GOOGL"]


def main():
    res = {"hourly_only": [], "hourly_plus_daily": []}
    for sym in symbols():
        try:
            h = clean(yf.download(sym, period="730d", interval="1h", auto_adjust=True, progress=False))
            dy = clean(yf.download(sym, period="2y", interval="1d", auto_adjust=True, progress=False))
        except Exception as e:
            print("تعذر", sym, e)
            continue
        if len(h) < 300 or len(dy) < 250:
            continue
        hb, atr = indicators(h)
        db, _ = indicators(dy)
        daily_ok = db.shift(1, fill_value=False).astype(bool)  # اليومي المكتمل أمس فقط
        daily_ok.index = naive_dates(daily_ok.index)
        daily_map = daily_ok.reindex(naive_dates(h.index), method="ffill").fillna(False).to_numpy()
        sig = hb.astype(bool) & ~hb.shift(1, fill_value=False).astype(bool)  # دخول عند بداية الإشارة
        sig = sig.reindex(h.index).fillna(False)
        for t in backtest(h, sig, atr, False, cost=COST)["log"]:
            res["hourly_only"].append((str(t[0]), t[1]))
        aligned = sig & pd.Series(daily_map, index=h.index)
        for t in backtest(h, aligned, atr, False, cost=COST)["log"]:
            res["hourly_plus_daily"].append((str(t[0]), t[1]))
    out = {}
    for k, v in res.items():
        if len(v) >= 30:
            out[k] = stats(v)
    Path("mtf_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, s in out.items():
        ok = s["avg_r"] > 0.03 and s["h1"] and s["h2"] and s["h1"] > 0.03 and s["h2"] > 0.03 and s["t"] >= 2
        print(k, s, "PASS" if ok else "")
    if not out:
        print("ما فيه صفقات كافية")


if __name__ == "__main__":
    main()
