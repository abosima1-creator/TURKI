"""سلم المتوسطات عبر الفريمات: 5 دقائق ثم 15 دقيقة ثم ساعة.
الدخول على 5 دقائق عندما تكون المتوسطات مرتبة صاعداً (EMA9 > EMA21 > EMA50) على الفريمات الثلاثة،
ونقارن: السلم وحده، والسلم + MACD إيجابي، والسلم + RSI فوق 50.
الفريمات الأعلى تُقرأ من آخر شمعة مكتملة فقط (بدون نظر للمستقبل)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from upgrade import backtest

MAX_SYMBOLS = 30
COST = 0.001


def stack_up(d):
    c = d.Close
    e9, e21, e50 = (c.ewm(span=s, adjust=False).mean() for s in (9, 21, 50))
    return (e9 > e21) & (e21 > e50)


def momentum(d):
    c = d.Close
    macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    delta = c.diff()
    g = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    l = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + g / l.where(l > 0))
    return macd > signal, rsi > 50


def utc(d):
    d = d.copy()
    d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index.tz_convert("UTC")
    return d


def clean(raw):
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return utc(raw[["Open", "High", "Low", "Close", "Volume"]].dropna())


def higher_state(d, frame_state):
    """حالة الفريم الأعلى من آخر شمعة مكتملة فقط."""
    s = frame_state.shift(1, fill_value=False).astype(bool).to_frame("s").reset_index()
    s.columns = ["t", "s"]
    return s.sort_values("t")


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
    res = {"ladder_only": [], "ladder_macd": [], "ladder_rsi": []}
    for sym in symbols():
        try:
            m5 = clean(yf.download(sym, period="60d", interval="5m", auto_adjust=True, progress=False))
            m15 = clean(yf.download(sym, period="60d", interval="15m", auto_adjust=True, progress=False))
            h1 = clean(yf.download(sym, period="730d", interval="1h", auto_adjust=True, progress=False))
        except Exception as e:
            print("تعذر", sym, e)
            continue
        if len(m5) < 300 or len(m15) < 100 or len(h1) < 300:
            continue
        s15 = higher_state(m15, stack_up(m15))
        s1h = higher_state(h1, stack_up(h1))
        base = m5.copy()
        base["up5"] = stack_up(m5).to_numpy()
        base = base.reset_index().rename(columns={base.index.name or "index": "t"}).sort_values("t")
        base = pd.merge_asof(base, s15.rename(columns={"s": "up15"}), on="t", direction="backward")
        base = pd.merge_asof(base, s1h.rename(columns={"s": "up1h"}), on="t", direction="backward")
        base = base.set_index("t")
        macd_ok, rsi_ok = momentum(m5)
        ladder = (base.up5 & base.up15.fillna(False) & base.up1h.fillna(False)).astype(bool)
        atr = pd.concat([m5.High - m5.Low, (m5.High - m5.Close.shift(1)).abs(), (m5.Low - m5.Close.shift(1)).abs()], axis=1).max(axis=1).rolling(14).mean()
        entry = ladder & ~ladder.shift(1, fill_value=False)
        cases = {"ladder_only": entry, "ladder_macd": entry & macd_ok, "ladder_rsi": entry & rsi_ok}
        for key, sig in cases.items():
            sig = sig.reindex(m5.index).fillna(False).astype(bool)
            for t in backtest(m5, sig, atr, False, cost=COST)["log"]:
                res[key].append((str(t[0]), t[1]))
    out = {k: stats(v) for k, v in res.items() if len(v) >= 30}
    Path("ma_ladder_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, s in out.items():
        ok = s["avg_r"] > 0.03 and s["h1"] and s["h2"] and s["h1"] > 0.03 and s["h2"] > 0.03 and s["t"] >= 2
        print(k, s, "PASS" if ok else "")
    if not out:
        print("ما فيه صفقات كافية")


if __name__ == "__main__":
    main()
