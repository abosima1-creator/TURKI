"""ترقية رادار TURKI: اختيار بالسيولة، بيانات سنتين، 3 استراتيجيات مع اختبار تاريخي، وفاصل 15 دقيقة."""
import json

import pandas as pd
import yfinance as yf

NAMES = {"breakout": "اختراق 20 يوم", "pullback": "ارتداد مع الاتجاه", "sweep": "سحب سيولة وارتداد"}


NAMES["explosion"] = "انفجار سعري"
NAMES["squeeze"] = "انضغاط قبل الاختراق"

def signals(d, market_ok=None):
    c, h, l, v = d["Close"], d["High"], d["Low"], d["Volume"]
    ma50, ma200 = c.rolling(50).mean(), c.rolling(200).mean()
    ema20 = c.ewm(span=20, adjust=False).mean()
    pc = c.shift(1)
    atr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    vavg = v.shift(1).rolling(20).mean()
    up = (c > ma50) & (ma50 > ma200)
    low20 = l.shift(1).rolling(20).min()
    if market_ok is not None:  # لا اختراق ولا ارتداد والمؤشر تحت متوسط 50
        up = up & market_ok.reindex(d.index.strftime("%Y-%m-%d"), method="ffill").fillna(True).to_numpy().astype(bool)
    top20 = h.shift(1).rolling(20).max()
    width = c.rolling(20).std() / c.rolling(20).mean()
    tight = width <= width.rolling(120).quantile(0.2)  # تذبذب ضيق جداً
    return {
        "squeeze": tight.shift(1, fill_value=False) & (c > ma50) & (c >= 0.97 * top20) & (c <= top20) & (v > 1.3 * vavg),
        "explosion": (c < 10) & (c > 1.08 * pc) & (v > 5 * vavg) & (c > top20) & (c >= l + 0.7 * (h - l)) & (c * v > 1e6),
        "breakout": up & (c > c.shift(60)) & (c > h.shift(1).rolling(20).max()) & (v > 1.5 * vavg),
        "pullback": up & (l <= ema20) & (c > ema20) & (c > h.shift(1)),
        "sweep": (l < low20) & (c > low20) & (c > (h + l) / 2) & (v > vavg),
    }, atr


def backtest(d, sig, atr, hold=10, cost=0.002):
    """دخول بافتتاح اليوم التالي، وقف 1.5 ATR، هدف 3 ATR. عند لمس الاثنين يُحسب الوقف."""
    o, h, l, c = (d[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    s, a = sig.to_numpy(), atr.to_numpy()
    res, i = [], 0
    while i < len(d) - 1:
        if not s[i] or not a[i] > 0:
            i += 1
            continue
        entry = o[i + 1]
        risk = 1.5 * a[i]
        stop, target = entry - risk, entry + 2 * risk
        exit_price = None
        j = i + 1
        while j < min(len(d), i + 1 + hold):
            if l[j] <= stop:
                exit_price = min(o[j], stop)
                break
            if h[j] >= target:
                exit_price = max(o[j], target)
                break
            if h[j] >= entry + risk:  # بعد ربح 1R يُنقل الوقف للدخول من الشمعة التالية
                stop = max(stop, entry)
            stop = max(stop, c[j] - 2 * a[i])  # وقف متحرك: الإغلاق ناقص 2 ATR
            j += 1
        if exit_price is None:
            if i + hold >= len(d):
                break  # صفقة لم تنته بعد
            j = i + hold
            exit_price = c[j]
        res.append((exit_price - entry - cost * entry) / risk)
        i = j + 1
    n = len(res)
    return {"trades": n,
            "win": round(100 * sum(r > 0 for r in res) / n, 1) if n else 0,
            "avg_r": round(float(sum(res)) / n, 2) if n else 0}


def market_filter(market):
    for s in (["^GSPC"] if market == "US" else ["^TASI.SR", "^TASI"]):
        try:
            c = yf.Ticker(s).history(period="2y")["Close"].dropna()
            if len(c) > 60:
                ok = c > c.rolling(50).mean()
                ok.index = c.index.strftime("%Y-%m-%d")
                return ok
        except Exception:
            pass
    return None


def intraday(symbol):
    try:
        d = yf.Ticker(symbol).history(period="5d", interval="15m").dropna()
        day = d[d.index.date == d.index[-1].date()]
        if len(day) < 5:
            return None
        typical = (day.High + day.Low + day.Close) / 3
        vwap = float((typical * day.Volume).sum() / day.Volume.sum())
        orh, price = float(day.High.iloc[:4].max()), float(day.Close.iloc[-1])
        bars = [{"time": int(t.tz_localize(None).timestamp()), "open": round(r.Open, 3), "high": round(r.High, 3),
                 "low": round(r.Low, 3), "close": round(r.Close, 3), "volume": int(r.Volume)} for t, r in d.iterrows()]
        return {"candles": bars, "vwap": round(vwap, 3), "or_high": round(orh, 3),
                "active": bool(price > vwap and price > orh),
                "time": day.index[-1].strftime("%Y-%m-%d %H:%M")}
    except Exception:
        return None


def liquid_us(S, original, limit=250, cheap_limit=60):
    S.MAX_US_SYMBOLS = 20000
    pool = [s for s in original() if s != "WFF"]
    value, price, surge = {}, {}, {}
    for i in range(0, len(pool), 200):
        chunk = pool[i:i + 200]
        try:
            raw = yf.download(chunk, period="1mo", group_by="ticker", auto_adjust=True, progress=False)
            for s in chunk:
                if s in raw.columns.get_level_values(0):
                    d = raw[s].dropna()
                    if len(d) > 10 and d.Close.iloc[-1] >= 0.1:
                        value[s] = float((d.Close * d.Volume).median())
                        price[s] = float(d.Close.iloc[-1])
                        usual = float(d.Volume.iloc[:-1].median())
                        jump = d.Close.iloc[-1] / d.Close.iloc[-2]
                        if price[s] < 10 and jump > 1.08 and usual > 0 and d.Volume.iloc[-1] > 3 * usual:
                            surge[s] = float(d.Volume.iloc[-1] / usual)
        except Exception as e:
            print("تعذر فحص دفعة:", e)
    ranked = sorted(value, key=value.get, reverse=True)
    main = [s for s in ranked if price[s] >= 2][:limit]
    cheap = [s for s in ranked if price[s] < 2][:cheap_limit]
    if len(main) < 50:
        return [s for s in S.FALLBACK_US_SYMBOLS if s != "WFF"]
    return list(dict.fromkeys(main + cheap + sorted(surge, key=surge.get, reverse=True)[:40]))

def read_items(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"markets": {}}


def us_names(S):
    names = {}
    for file in ("nasdaqlisted", "otherlisted"):
        try:
            text = S._fetch_text_url(f"https://www.nasdaqtrader.com/dynamic/SymDir/{file}.txt")
            for line in text.splitlines()[1:]:
                parts = line.split("|")
                if len(parts) > 2:
                    names[parts[0]] = parts[1].split(" - ")[0].replace(" Common Stock", "").strip()
        except Exception as e:
            print("تعذر جلب الأسماء:", e)
    return names


def enrich(S, path, old):
    """اسم الشركة وترتيب القوة النسبية، ثم تحديد أفضل الفرص."""
    data = read_items(path)
    known = {i["symbol"]: i["name"] for m in old["markets"].values() for i in m["items"] if i.get("name")}
    known.update(us_names(S))
    fails = 0
    for market in data["markets"].values():
        items = market["items"]
        moves = pd.Series({i["symbol"]: (i["candles"][-1]["close"] / i["candles"][-64:][0]["close"] - 1)
                           for i in items if i.get("candles")})
        rank = (moves.rank(pct=True) * 100).round()
        for item in items:
            symbol = item["symbol"]
            if symbol not in known and fails < 10:
                try:
                    known[symbol] = yf.Ticker(symbol).info["longName"]
                    fails = 0
                except Exception:
                    fails += 1
            item["name"] = known.get(symbol, "")
            item["rs_rank"] = int(rank.get(symbol, 0))
            for x in item.get("strategies", []):
                x["best"] = bool(x["active"] and x["trades"] >= 5 and x["avg_r"] > 0.2 and item["rs_rank"] >= 70)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def run(S):
    us, fetch, analyze = S.get_all_us_symbols, S._fetch_market_data_batched, S._analyze_stock

    filters = {m: market_filter(m) for m in ("US", "SA")}

    def analyze_more(symbol, market, d, bench):
        item = analyze(symbol, market, d, bench)
        sigs, atr = signals(d, filters[market])
        price, a = item["price"], float(atr.iloc[-1]) if pd.notna(atr.iloc[-1]) else 0.0
        item["strategies"] = [
            {"key": k, "name": NAMES[k], "active": bool(s.iloc[-1]) and a > 0,
             "entry": price, "stop": round(price - 1.5 * a, 3), "target": round(price + 3 * a, 3),
             **backtest(d, s, atr)} for k, s in sigs.items()]
        for x in item["strategies"]:
            x["best"] = x["active"] and x["trades"] >= 5 and x["avg_r"] > 0.2
        hits = {k: {t.strftime("%Y-%m-%d") for t in s[s].index} for k, s in sigs.items()}
        for candle in item["candles"]:
            candle["st"] = [k for k in hits if candle["time"] in hits[k]]
        if item["scalp_tag"] != "هادئ" or any(x["active"] for x in item["strategies"]):
            item["intraday"] = intraday(symbol)
        for candle in item["candles"]:  # تصغير ملف البيانات
            for key in ("gann_1x1", "gann_1x2", "sig", "liq_sig"):
                candle.pop(key, None)
        item.pop("gann_info", None)
        return item

    S.CHART_CANDLES_COUNT = 120
    from pathlib import Path
    path = Path(__file__).with_name("watchlist.txt")
    words = path.read_text(encoding="utf-8-sig").upper().split() if path.exists() else []
    mine = [w + ".SR" if w.isdigit() else w for w in words]
    sa = S.get_all_sa_symbols
    S.get_all_us_symbols = lambda: list(dict.fromkeys(
        [s for s in mine if not s.endswith(".SR")] + liquid_us(S, us)))
    S.get_all_sa_symbols = lambda: list(dict.fromkeys(
        [s for s in mine if s.endswith(".SR")] + sa()))
    S._fetch_market_data_batched = lambda symbols, fallback, period="2y": fetch(symbols, fallback, "2y")
    S._analyze_stock = analyze_more
    path = Path(S.__file__).with_name("signals.json")
    old = read_items(path)
    S.main()
    enrich(S, path, old)
