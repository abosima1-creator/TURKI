import json
import math
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf

DPO_PERIODS = [144, 89, 55, 34, 21, 13, 8, 5]


def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
    df = df[cols].dropna().copy()
    return df


def compute_weighted_roc(close: pd.Series) -> float:
    if len(close) < 25:
        return 0.0
    last = float(close.iloc[-1])

    def roc_n(n: int) -> float:
        idx = max(0, len(close) - 1 - n)
        base = float(close.iloc[idx])
        return ((last / base) - 1.0) * 100.0 if base > 0 else 0.0

    r21 = roc_n(21)
    r65 = roc_n(65)
    r130 = roc_n(130)
    r260 = roc_n(260)
    return round(0.4 * r21 + 0.2 * r65 + 0.2 * r130 + 0.2 * r260, 2)


def compute_dpo_range_pos(close: pd.Series) -> float:
    if len(close) < 30:
        return 50.0
    dpo_total = pd.Series(0.0, index=close.index)
    for p in DPO_PERIODS:
        if len(close) > p:
            shift = int(round(p / 2.0 + 1.0))
            ma = close.rolling(p).mean().shift(shift)
            dpo_total = dpo_total.add((close - ma).fillna(0.0), fill_value=0.0)
    tail = dpo_total.tail(60)
    lo, hi = float(tail.min()), float(tail.max())
    if hi - lo <= 1e-9:
        return 50.0
    pos = ((float(tail.iloc[-1]) - lo) / (hi - lo)) * 100.0
    return round(max(0.0, min(100.0, pos)), 1)


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    if len(close) < period + 2:
        return 50.0
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    val = float(rsi.iloc[-1]) if not np.isnan(rsi.iloc[-1]) else 50.0
    return round(val, 1)


def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    if len(df) < period + 2:
        return round(float(df["Close"].iloc[-1]) * 0.02, 4)
    high, low, close = df["High"], df["Low"], df["Close"]
    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    atr = float(tr.rolling(period).mean().iloc[-1])
    return round(max(0.01, atr), 4)


def extract_ohlc_list(df: pd.DataFrame, limit: int = 80) -> list:
    if df is None or df.empty:
        return []
    sub = df.tail(limit)
    out = []
    for idx, row in sub.iterrows():
        ts = idx.strftime("%Y-%m-%d %H:%M") if hasattr(idx, "strftime") else str(idx)
        out.append({
            "t": ts,
            "open": round(float(row["Open"]), 2),
            "high": round(float(row["High"]), 2),
            "low": round(float(row["Low"]), 2),
            "close": round(float(row["Close"]), 2),
            "volume": int(float(row.get("Volume", 0))),
        })
    return out


def analyze_symbol(item: dict, market: str, bench_roc: float) -> dict | None:
    ticker = item["ticker"]
    df_d = clean_df(yf.download(ticker, period="14mo", interval="1d", progress=False, auto_adjust=True))
    if df_d.empty or len(df_d) < 30:
        return None

    df_15m = clean_df(yf.download(ticker, period="10d", interval="15m", progress=False, auto_adjust=True))

    close = df_d["Close"]
    vol = df_d["Volume"]

    price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])
    change_pct = ((price - prev_close) / prev_close) * 100.0 if prev_close > 0 else 0.0

    ema10 = float(close.ewm(span=10, adjust=False).mean().iloc[-1])
    sma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else float(close.mean())
    atr = compute_atr(df_d, 14)
    rsi14 = compute_rsi(close, 14)

    vol_ma50 = float(vol.rolling(50).mean().iloc[-1]) if len(vol) >= 50 else float(vol.mean())
    last_vol = float(vol.iloc[-1])
    prev_vol = float(vol.iloc[-2])
    rvol = round(last_vol / vol_ma50, 2) if vol_ma50 > 0 else 1.0
    vol_vs_ma50_pct = round(((last_vol / vol_ma50) - 1.0) * 100.0, 1) if vol_ma50 > 0 else 0.0

    if rvol >= 1.8 and last_vol > prev_vol:
        vol_behavior = "VOLUME_SPURT"
    elif rvol >= 1.25 and last_vol >= prev_vol * 0.95:
        vol_behavior = "VOLUME_BUILDUP"
    elif rvol < 0.7:
        vol_behavior = "VOLUME_DRIES_UP"
    else:
        vol_behavior = "NORMAL"

    exp_atr_mult = round((price - ema10) / atr, 2) if atr > 0 else 0.0
    exp_pct_ema = round(((price - ema10) / ema10) * 100.0, 2) if ema10 > 0 else 0.0
    dist_sma50_pct = round(((price - sma50) / sma50) * 100.0, 2) if sma50 > 0 else 0.0

    daily_range_pct = ((df_d["High"] - df_d["Low"]) / df_d["Close"]).tail(20) * 100.0
    adr_pct = round(float(daily_range_pct.mean()), 2)
    curr_range_pct = float(((df_d["High"].iloc[-1] - df_d["Low"].iloc[-1]) / price) * 100.0) if price > 0 else 0.0
    adr_ext_ratio = round(curr_range_pct / adr_pct, 2) if adr_pct > 0 else 1.0

    ema10_series = close.ewm(span=10, adjust=False).mean()
    slope_5 = ((float(ema10_series.iloc[-1]) - float(ema10_series.iloc[-6])) / atr) if len(ema10_series) >= 6 and atr > 0 else 0.0
    ascent_angle = round(max(0.0, min(85.0, math.degrees(math.atan(max(0.0, slope_5 * 0.85))))), 1)

    weighted_roc = compute_weighted_roc(close)
    spread_vs_bench = round(weighted_roc - bench_roc, 2)
    dpo_pos = compute_dpo_range_pos(close)

    over_exp = exp_atr_mult >= 2.8
    early_exp = (not over_exp) and (0.25 <= exp_atr_mult < 2.2) and (rvol >= 1.15) and (change_pct > 0)

    if over_exp:
        strategy_type = "ذروة تمدد وزخم"
    elif change_pct < 0 and price >= sma50 * 0.97:
        strategy_type = "ارتداد / تراجع فردي"
    elif early_exp or (spread_vs_bench > 3.0 and ascent_angle >= 55.0):
        strategy_type = "زخم قيادي (Leader)"
    else:
        strategy_type = "متابعة وتراكم"

    score = 50
    if price > ema10:
        score += 10
    if price > sma50:
        score += 10
    if spread_vs_bench > 0:
        score += min(12, int(spread_vs_bench))
    if rvol >= 1.3:
        score += 8
    if ascent_angle >= 60:
        score += 6
    if 55 <= rsi14 <= 72:
        score += 4
    score = max(35, min(98, score))

    grade = "A+" if score >= 87 else "A" if score >= 78 else "B" if score >= 68 else "C"

    ohlc_daily = extract_ohlc_list(df_d, 80)
    ohlc_15m = extract_ohlc_list(df_15m, 80) if not df_15m.empty else ohlc_daily[-40:]

    return {
        "id": item["symbol"],
        "market": market,
        "tvSymbol": item["tvSymbol"],
        "symbol": item["symbol"],
        "name": item["name"],
        "sectorKey": item.get("sector", market),
        "sectorBreadthPct": 62.0,
        "price": round(price, 2),
        "changePct": round(change_pct, 2),
        "ema10": round(ema10, 2),
        "sma50": round(sma50, 2),
        "rsi14": rsi14,
        "rvol": rvol,
        "weightedRoc": weighted_roc,
        "benchmarkRoc": bench_roc,
        "spreadVsBenchmark": spread_vs_bench,
        "dpoRangePosPct": dpo_pos,
        "ascentAngleDeg": ascent_angle,
        "expAtrMult": exp_atr_mult,
        "expPctEma": exp_pct_ema,
        "distFromSma50Pct": dist_sma50_pct,
        "adrExtensionRatio": adr_ext_ratio,
        "adrPct": adr_pct,
        "volVsMa50Pct": vol_vs_ma50_pct,
        "volumeBehavior": vol_behavior,
        "earlyExpansion": early_exp,
        "overExpansion": over_exp,
        "turkiStrategyType": strategy_type,
        "turkiGrade": grade,
        "scannerScore": score,
        "atr": round(atr, 2),
        "ohlcDaily": ohlc_daily,
        "ohlc15m": ohlc_15m,
    }


def get_index_pulse(ticker: str) -> tuple[float, float, float]:
    df = clean_df(yf.download(ticker, period="14mo", interval="1d", progress=False, auto_adjust=True))
    if df.empty or len(df) < 5:
        return 0.0, 0.0, 0.0
    c = df["Close"]
    last = float(c.iloc[-1])
    prev = float(c.iloc[-2])
    chg = ((last - prev) / prev) * 100.0 if prev > 0 else 0.0
    w_roc = compute_weighted_roc(c)
    return round(last, 2), round(chg, 2), w_roc


def main():
    wl_path = Path("watchlist.json")
    watchlist = json.loads(wl_path.read_text(encoding="utf-8"))

    tasi_lvl, tasi_chg, tasi_roc = get_index_pulse("^TASI.SR")
    spy_lvl, spy_chg, spy_roc = get_index_pulse("SPY")
    qqq_lvl, qqq_chg, _ = get_index_pulse("QQQ")

    stocks = []
    for item in watchlist.get("ksa", []):
        row = analyze_symbol(item, "KSA", tasi_roc)
        if row:
            stocks.append(row)

    for item in watchlist.get("us", []):
        row = analyze_symbol(item, "US", spy_roc)
        if row:
            stocks.append(row)

    stocks.sort(key=lambda x: x["scannerScore"], reverse=True)

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "strategyMeta": {
            "name": "TURKI_STRATEGY",
            "dpoPeriods": DPO_PERIODS,
            "rocWeights": {"21": 0.4, "65": 0.2, "130": 0.2, "260": 0.2},
        },
        "marketPulse": {
            "KSA": {
                "tasiLevel": tasi_lvl,
                "tasiChg": tasi_chg,
                "tasiWeightedRoc": tasi_roc,
            },
            "US": {
                "spyPrice": spy_lvl,
                "spyChg": spy_chg,
                "spyWeightedRoc": spy_roc,
                "qqqPrice": qqq_lvl,
                "qqqChg": qqq_chg,
            },
        },
        "stocks": stocks,
    }

    Path("signals.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated signals.json with {len(stocks)} stocks.")


if __name__ == "__main__":
    main()
