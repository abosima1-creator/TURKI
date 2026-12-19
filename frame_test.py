"""اختبار أنماط الشموع على فريمات صغيرة (5 و15 و30 دقيقة) لآخر 60 يوم.
يشتغل في GitHub Actions، ويطبع النتائج ويحفظها في frame_results.json."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from upgrade import backtest

FRAMES = {"5m": "5m", "15m": "15m", "30m": "30m"}
COST = 0.001          # تكلفة الدورة الكاملة تقريباً (فروق السعر والعمولة) للفريمات الصغيرة
MAX_SYMBOLS = 40


def patterns(d):
    o, h, l, c = d.Open, d.High, d.Low, d.Close
    pc, po, ppc, ppo = c.shift(1), o.shift(1), c.shift(2), o.shift(2)
    atr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    body = (c - o).abs()
    rng = (h - l).replace(0, np.nan)
    ema20 = c.ewm(span=20, adjust=False).mean()
    drop = (c.rolling(10).mean() > c).shift(1, fill_value=False)
    return {
        "morning_star": (ppc < ppo) & (body.shift(1) < 0.3 * rng.shift(1)) & (c > o) & (c > (ppo + ppc) / 2) & drop,
        "piercing": (c > o) & (pc < po) & (c > (po + pc) / 2) & (o < pc) & drop,
        "bullish_harami": (c > o) & (pc < po) & (o > pc) & (c < po) & drop,
    }, atr, ema20


def symbols():
    path = Path(__file__).with_name("signals.json")
    try:
        items = json.loads(path.read_text(encoding="utf-8"))["markets"]["US"]["items"]
        return [i["symbol"] for i in items][:MAX_SYMBOLS]
    except Exception:
        return ["AAPL", "MSFT", "NVDA", "AMD", "TSLA", "META", "AMZN", "GOOGL"]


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
    results = {}
    for name, interval in FRAMES.items():
        for sym in symbols():
            try:
                raw = yf.download(sym, period="60d", interval=interval, auto_adjust=True, progress=False)
                if raw.empty:
                    continue
                if isinstance(raw.columns, pd.MultiIndex):
                    raw.columns = raw.columns.get_level_values(0)
                d = raw[["Open", "High", "Low", "Close", "Volume"]].dropna()
                if len(d) < 200:
                    continue
            except Exception as e:
                print("تعذر", sym, interval, e)
                continue
            pats, atr, ema20 = patterns(d)
            for pk, p in pats.items():
                for fk, f in {"none": pd.Series(True, index=d.index), "above_ema20": d.Close > ema20}.items():
                    sig = (p & f).fillna(False).astype(bool)
                    for t in backtest(d, sig, atr, False, cost=COST)["log"]:
                        results.setdefault(f"{name}|{pk}|{fk}", []).append((str(t[0]), t[1]))
    rows = {}
    for key, vals in results.items():
        if len(vals) >= 30:
            rows[key] = stats(vals)
    Path("frame_results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for key, s in sorted(rows.items(), key=lambda kv: -kv[1]["avg_r"]):
        flag = "PASS" if (s["avg_r"] > 0.03 and s["h1"] and s["h2"] and s["h1"] > 0.03 and s["h2"] > 0.03 and s["t"] >= 2) else ""
        print(key, s, flag)
    if not rows:
        print("ما فيه بيانات كافية (تحقق من الاتصال أو الرموز)")


if __name__ == "__main__":
    main()
