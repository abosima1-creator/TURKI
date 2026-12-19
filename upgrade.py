"""ترقية رادار TURKI: اختيار بالسيولة، بيانات سنتين، 3 استراتيجيات مع اختبار تاريخي، وفاصل 15 دقيقة."""
import json

import pandas as pd
import yfinance as yf

NAMES = {"bbdip": "ارتداد بولنجر", "rsi2": "تشبع بيع سريع", "down3": "ثلاثة أيام هبوط",
         "brk55": "اختراق 55 يوم (وقف متحرك)", "leader": "تراجع سهم قيادي (وقف متحرك)"}
TRAIL = {"brk55", "leader"}


def signals(d, market_ok=None):
    """شراء التراجع داخل اتجاه صاعد (فوق متوسط 200)، والخروج عند العودة فوق متوسط 5."""
    c, h, l = d["Close"], d["High"], d["Low"]
    pc = c.shift(1)
    atr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    up = c > c.rolling(200).mean()
    change = c.diff()
    gain = change.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    loss = (-change.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    rsi2 = 100 * gain / (gain + loss)
    ma5, ma20 = c.rolling(5).mean(), c.rolling(20).mean()
    return {
        "brk55": up & (c > h.shift(1).rolling(55).max()),
        "leader": up & (c / c.shift(60) > 1.2) & (c < c.rolling(10).mean()) & (c > c.rolling(50).mean()),
        "bbdip": up & (c < ma20 - 2 * c.rolling(20).std()),
        "rsi2": up & (rsi2 < 10),
        "down3": up & (c < pc) & (pc < c.shift(2)) & (c.shift(2) < c.shift(3)) & (c < ma5),
    }, atr


def backtest(d, sig, atr, trail=False, cost=0.002):
    """دخول بافتتاح اليوم التالي، وقف 2.5 ATR، خروج عند إغلاق فوق متوسط 5 أو بعد 8 أيام."""
    o, l, c = (d[k].to_numpy() for k in ("Open", "Low", "Close"))
    ma5 = d["Close"].rolling(5).mean().to_numpy()
    s, a = sig.to_numpy(), atr.to_numpy()
    hold = 20 if trail else 8
    res, log, i = [], [], 0
    while i < len(d) - 1:
        if not s[i] or not a[i] > 0:
            i += 1
            continue
        entry, risk = o[i + 1], 2.5 * a[i]
        stop, out, j = entry - risk, None, i + 1
        while j < len(d):
            if l[j] <= stop:
                out = min(o[j], stop)
                break
            if (not trail and c[j] > ma5[j]) or j - i >= hold:
                out = c[j]
                break
            if trail:
                stop = max(stop, c[j] - 3 * a[i])
            j += 1
        if out is None:
            break
        res.append((out - entry - cost * entry) / risk)
        log.append([d.index[i].strftime("%Y-%m-%d"), round(float(res[-1]), 3)])
        i = j + 1
    n = len(res)
    return {"log": log, "trades": n,
            "win": round(100 * sum(r > 0 for r in res) / n, 1) if n else 0,
            "avg_r": round(float(sum(res)) / n, 3) if n else 0}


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
                x["best"] = x["active"]
    add_frames(data)
    flags = market_flags()
    for name, info in data["markets"].items():
        info["trend"] = flags.get(name)
    for name, market in data["markets"].items():
        try:
            result = quant_market(PANEL.get(name, {}))
        except Exception as e:
            print("تعذر الحساب الكمي:", e)
            result = None
        market["quant"] = result[0] if result else None
        scores = result[1] if result else {}
        for item in market["items"]:
            item["quant"] = scores.get(item["symbol"])
    for market in data["markets"].values():
        market["verdict"] = judge(market["items"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


FRAMES = {"5": None, "15": "15min", "30": "30min", "60": "60min"}


def frame_state(df, intraday=True):
    """حالة فريم واحد: اتجاه EMA9/21 وVWAP وRSI والحجم وكسر قمة 20 شمعة."""
    df = df.dropna(subset=["Close"])
    if len(df) < 25:
        return None
    c, h, v = df["Close"], df["High"], df["Volume"]
    e9, e21 = c.ewm(span=9, adjust=False).mean(), c.ewm(span=21, adjust=False).mean()
    change = c.diff()
    gain = change.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-change.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = float(100 - 100 / (1 + gain.iloc[-1] / max(loss.iloc[-1], 1e-9)))
    out = {"up": bool(e9.iloc[-1] > e21.iloc[-1] and c.iloc[-1] > e21.iloc[-1]),
           "cross": bool(e9.iloc[-1] > e21.iloc[-1] and e9.iloc[-2] <= e21.iloc[-2]),
           "rsi": round(rsi), "brk": bool(c.iloc[-1] > h.iloc[-21:-1].max()),
           "rvol": round(float(v.iloc[-1] / max(v.iloc[-21:-1].mean(), 1)), 2)}
    if intraday:
        session = df[df.index.date == df.index[-1].date()]
        value = float(((session["High"] + session["Low"] + session["Close"]) / 3 * session["Volume"]).sum())
        volume = float(session["Volume"].sum())
        out["vwap"] = bool(volume > 0 and c.iloc[-1] > value / volume)
    out["ok"] = bool(out["up"] and out["rsi"] > 50 and out.get("vwap", True))
    return out


def add_frames(data, per_market=None):
    """فريمات 5/15/30/60 دقيقة ويوم لأكثر الأسهم نشاطاً."""
    per_market = per_market or {"US": 60, "SA": 40}
    for market, info in data["markets"].items():
        items = sorted(info["items"], key=lambda i: i.get("scalp_liquidity_score", 0), reverse=True)[:per_market.get(market, 40)]
        for i in range(0, len(items), 25):
            chunk = items[i:i + 25]
            try:
                raw = yf.download([x["symbol"] for x in chunk], period="5d", interval="5m",
                                  group_by="ticker", auto_adjust=True, progress=False)
            except Exception as e:
                print("تعذر جلب 5 دقائق:", e)
                continue
            for item in chunk:
                try:
                    df = raw[item["symbol"]].dropna(subset=["Close"])
                    frames = {"5": frame_state(df)}
                    for key, rule in FRAMES.items():
                        if rule:
                            frames[key] = frame_state(df.resample(rule).agg(
                                {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna())
                    daily = pd.DataFrame(item["candles"]).rename(columns=str.capitalize)
                    daily.index = pd.to_datetime(daily["Time"])
                    frames["D"] = frame_state(daily, False)
                    item["mtf"] = {k: v for k, v in frames.items() if v}
                except Exception:
                    continue


PANEL = {}
QNAMES = {"mom12_1": "زخم 12-1 شهر", "mom6": "زخم 6 شهور", "mom1": "زخم شهر", "rev5": "انعكاس أسبوع",
          "lowvol": "تذبذب منخفض", "near_high": "قرب قمة السنة", "volsurge": "اندفاع حجم"}


def quant_market(frames, hold=5, cost=0.004):
    """مختبر كمي: يقيس ارتباط كل عامل بعائد الأسبوع القادم، ويعتمد فقط ما ثبت في نصفي الفترة."""
    close = pd.DataFrame({k: v["Close"] for k, v in frames.items()}).sort_index().ffill(limit=3)
    opens = pd.DataFrame({k: v["Open"] for k, v in frames.items()}).reindex(close.index)
    vol = pd.DataFrame({k: v["Volume"] for k, v in frames.items()}).reindex(close.index).replace(0, float("nan"))
    if close.shape[0] < 150 or close.shape[1] < 30:
        return None
    ret = close.pct_change()
    fwd = opens.shift(-1 - hold) / opens.shift(-1) - 1
    factors = {
        "mom12_1": close.shift(21) / close.shift(252) - 1, "mom6": close.shift(5) / close.shift(126) - 1,
        "mom1": close / close.shift(21) - 1, "rev5": -(close / close.shift(5) - 1),
        "lowvol": -ret.rolling(60).std(), "near_high": close / close.rolling(252, min_periods=120).max(),
        "volsurge": (vol.rolling(5).mean() / vol.rolling(60).mean()).apply(lambda col: col.map(lambda x: x if x > 0 else float("nan"))),
    }
    ranks = {k: f.rank(axis=1, pct=True) for k, f in factors.items()}
    target = fwd.rank(axis=1)
    table, chosen = [], {}
    for key, rank in ranks.items():
        ic = rank.corrwith(target, axis=1).dropna().iloc[::hold]
        if len(ic) < 20:
            continue
        mean, t = float(ic.mean()), float(ic.mean() / ic.std() * len(ic) ** 0.5) if ic.std() > 0 else 0.0
        half = len(ic) // 2
        a, b = float(ic.iloc[:half].mean()), float(ic.iloc[half:].mean())
        sign = 1 if mean > 0 else -1
        ok = bool(abs(t) >= 2 and a * sign > 0 and b * sign > 0)
        table.append({"key": key, "name": QNAMES[key], "ic": round(mean, 3), "t": round(t, 1), "h1": round(a, 3), "h2": round(b, 3), "ok": ok})
        if ok:
            chosen[key] = sign
    out = {"factors": table, "chosen": [QNAMES[k] for k in chosen], "n": int(close.shape[1]), "days": int(close.shape[0])}
    if not chosen:
        return out, {}
    score = sum(sg * (ranks[k] - 0.5) for k, sg in chosen.items()) / len(chosen)
    pct = score.rank(axis=1, pct=True)
    gain = []
    for i in range(260, len(close) - 1 - hold, hold):
        row = pct.iloc[i]
        if row.notna().sum() >= 30:
            gain.append(float(fwd.iloc[i][row >= 0.9].mean() - fwd.iloc[i].mean() - cost))
    if len(gain) >= 10:
        g = pd.Series(gain)
        out["top_excess"] = round(float(g.mean()) * 100, 2)
        out["top_t"] = round(float(g.mean() / g.std() * len(g) ** 0.5), 1) if g.std() > 0 else 0
        out["top_n"] = len(g)
    return out, {k: int(round(v * 100)) for k, v in pct.iloc[-1].dropna().items()}


def market_flags():
    """حالة السوق: هل المؤشر فوق متوسط 200 يوم؟"""
    out = {}
    for key, symbols in (("US", ["^GSPC"]), ("SA", ["^TASI.SR", "^TASI"])):
        for sym in symbols:
            try:
                c = yf.Ticker(sym).history(period="1y")["Close"].dropna()
                if len(c) > 200:
                    out[key] = {"symbol": sym, "above_ma200": bool(c.iloc[-1] > c.rolling(200).mean().iloc[-1])}
                    break
            except Exception as e:
                print("تعذر حالة السوق:", sym, e)
    return out


def judge(items):
    """تُعتمد الاستراتيجية فقط إذا ربحت في النصف الأقدم وفي النصف الأحدث من الصفقات."""
    every = [x for i in items for x in i.get("strategies", [])]
    dates = sorted(t[0] for x in every for t in x.get("log", []))
    cut = dates[len(dates) // 2] if dates else ""
    verdict = {}
    logs = [i.pop("base", [[], []]) for i in items]

    def mean(values):
        return sum(values) / len(values) if values else 0
    for key, name in NAMES.items():
        trades = [t for x in every if x["key"] == key for t in x.get("log", [])]
        old = [r for day, r in trades if day < cut]
        new = [r for day, r in trades if day >= cut]
        a, b = mean(old), mean(new)
        base = [t for x in logs for t in x[key in TRAIL]]
        base_a = mean([r for day, r in base if day < cut])
        base_b = mean([r for day, r in base if day >= cut])
        verdict[key] = {"name": name, "old": round(a, 3), "new": round(b, 3), "n": len(trades),
                        "ok": len(old) >= 50 and len(new) >= 50 and a > max(base_a, 0) + 0.03 and b > max(base_b, 0) + 0.03}
    for x in every:
        x.pop("log", None)
        x["best"] = bool(x["active"] and verdict[x["key"]]["ok"])
    return verdict


def run(S):
    us, fetch, analyze = S.get_all_us_symbols, S._fetch_market_data_batched, S._analyze_stock

    filters = {m: market_filter(m) for m in ("US", "SA")}

    def analyze_more(symbol, market, d, bench):
        item = analyze(symbol, market, d, bench)
        frame = d[["Open", "Close", "Volume"]].copy()
        frame.index = pd.to_datetime(frame.index).tz_localize(None).normalize()
        PANEL.setdefault(market, {})[symbol] = frame
        sigs, atr = signals(d, filters[market])
        price, a = item["price"], float(atr.iloc[-1]) if pd.notna(atr.iloc[-1]) else 0.0
        item["strategies"] = [
            {"key": k, "name": NAMES[k], "active": bool(s.iloc[-1]) and a > 0,
             "entry": price, "stop": round(price - 2.5 * a, 3), "target": round(float(d["Close"].iloc[-5:].mean()), 3),
             **backtest(d, s, atr, k in TRAIL)} for k, s in sigs.items()]
        for x in item["strategies"]:
            x["best"] = x["active"]
        # خط المقارنة: دخول بلا أي شرط غير الاتجاه الصاعد (كل 7 أيام)
        base = (d["Close"] > d["Close"].rolling(200).mean()) & (pd.Series(range(len(d)), index=d.index) % 7 == 0)
        item["base"] = [backtest(d, base, atr, t)["log"] for t in (False, True)]
        hits = {k: {t.strftime("%Y-%m-%d") for t in s[s].index} for k, s in sigs.items()}
        for candle in item["candles"]:
            candle["st"] = [k for k in hits if k not in TRAIL and candle["time"] in hits[k]]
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
