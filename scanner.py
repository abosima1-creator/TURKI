import json
import math
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yfinance as yf


# قوائم موسّعة (أكثر من 14 سهماً لكل سوق) لتفادي التقييد بعدد محدود أو بالأسهم القيادية فقط
US_SYMBOLS: List[str] = [
    "NVDA", "TSLA", "AAPL", "MSFT", "GOOGL", "AMZN", "META", "AMD",
    "AVGO", "PLTR", "SMCI", "COIN", "MSTR", "MARA", "SOFI", "RIVN",
    "LCID", "ARM", "MU", "INTC", "LLY", "CRWD", "NFLX", "UBER"
]

SA_SYMBOLS: List[str] = [
    "2222.SR", "1120.SR", "2010.SR", "1180.SR", "2380.SR", "2310.SR",
    "4190.SR", "2060.SR", "1211.SR", "7010.SR", "4200.SR", "2280.SR",
    "3010.SR", "4030.SR", "2350.SR", "1150.SR", "2170.SR", "4003.SR",
    "2050.SR", "1830.SR", "6010.SR", "4160.SR"
]

DPO_PERIODS: List[int] = [144, 89, 55, 34, 21, 13, 8, 5]
ROC_CONFIG: List[Tuple[int, float]] = [
    (260, 0.20),
    (130, 0.20),
    (65, 0.20),
    (21, 0.40),
]


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
            return default
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else f
    except Exception:
        return default


def _extract_close_series(df: pd.DataFrame, symbol: str) -> pd.Series:
    if df is None or df.empty:
        return pd.Series(dtype="float64")
    if isinstance(df.columns, pd.MultiIndex):
        if ("Close", symbol) in df.columns:
            s = df[("Close", symbol)]
        elif "Close" in df.columns.get_level_values(0):
            sub = df["Close"]
            s = sub[symbol] if symbol in sub.columns else sub.iloc[:, 0]
        else:
            return pd.Series(dtype="float64")
    else:
        if "Close" not in df.columns:
            return pd.Series(dtype="float64")
        s = df["Close"]
    return pd.to_numeric(s, errors="coerce").dropna()


def _extract_ohlcv(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()

    if isinstance(df.columns, pd.MultiIndex):
        cols: Dict[str, pd.Series] = {}
        for field in ["Open", "High", "Low", "Close", "Volume"]:
            if (field, symbol) in df.columns:
                cols[field] = pd.to_numeric(df[(field, symbol)], errors="coerce")
            elif field in df.columns.get_level_values(0):
                sub = df[field]
                s = sub[symbol] if symbol in sub.columns else sub.iloc[:, 0]
                cols[field] = pd.to_numeric(s, errors="coerce")
        out = pd.DataFrame(cols)
    else:
        needed = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
        if "Close" not in needed:
            return pd.DataFrame()
        out = df[needed].apply(pd.to_numeric, errors="coerce")

    if "Volume" not in out.columns:
        out["Volume"] = 0.0
    if "High" not in out.columns:
        out["High"] = out["Close"]
    if "Low" not in out.columns:
        out["Low"] = out["Close"]
    if "Open" not in out.columns:
        out["Open"] = out["Close"]

    out = out.dropna(subset=["Close"])
    out["Volume"] = out["Volume"].fillna(0.0)
    return out


def _compute_rsi(close: pd.Series, period: int = 14) -> float:
    if len(close) < period + 2:
        return 50.0
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta.clip(upper=0.0))
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    val = rsi.iloc[-1]
    return _safe_float(val, 50.0)


def _compute_macd_bullish(close: pd.Series) -> Tuple[bool, float, float]:
    if len(close) < 35:
        return False, 0.0, 0.0
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    hist = macd_line - signal_line
    bullish = bool(
        (macd_line.iloc[-1] > signal_line.iloc[-1])
        or (hist.iloc[-1] > hist.iloc[-2] and macd_line.iloc[-1] >= signal_line.iloc[-1] * 0.98)
    )
    return bullish, _safe_float(macd_line.iloc[-1]), _safe_float(hist.iloc[-1])


def _compute_dpo_summation(close: pd.Series) -> Dict[str, Any]:
    """
    حساب مجموع مؤشر DPO للفترات [144, 89, 55, 34, 21, 13, 8, 5]
    وفق قاعدة الإزاحة shift = int(period / 2) + 1
    """
    n = len(close)
    if n < 10:
        return {
            "dpo_sum": 0.0,
            "dpo_sum_pct": 0.0,
            "dpo_prev_sum_pct": 0.0,
            "dpo_rising": False,
            "range_high": 0.0,
            "range_low": 0.0,
            "range_pos_pct": 50.0,
            "dpo_details": {},
        }

    price_now = _safe_float(close.iloc[-1], 1.0)
    price_prev = _safe_float(close.iloc[-2], price_now) if n >= 2 else price_now

    sum_now = 0.0
    sum_prev = 0.0
    details: Dict[str, float] = {}

    for period in DPO_PERIODS:
        shift = int(period / 2) + 1
        if n > shift + period:
            sma = close.rolling(window=period, min_periods=max(3, period // 2)).mean()
            shifted_sma = sma.shift(shift)
            dpo_series = close - shifted_sma
            dpo_now = _safe_float(dpo_series.iloc[-1], 0.0)
            dpo_p = _safe_float(dpo_series.iloc[-2], dpo_now) if len(dpo_series) >= 2 else dpo_now
        elif n > max(5, period // 2):
            sma_short = close.rolling(window=min(n, period), min_periods=3).mean()
            dpo_now = _safe_float(close.iloc[-1] - sma_short.iloc[-1], 0.0)
            dpo_p = _safe_float(close.iloc[-2] - sma_short.iloc[-2], dpo_now) if n >= 2 else dpo_now
        else:
            dpo_now = 0.0
            dpo_p = 0.0

        sum_now += dpo_now
        sum_prev += dpo_p
        details[str(period)] = round(dpo_now, 4)

    dpo_sum_pct = (sum_now / price_now * 100.0) if price_now > 0 else 0.0
    dpo_prev_pct = (sum_prev / price_prev * 100.0) if price_prev > 0 else 0.0

    lookback = min(n, 144)
    win = close.iloc[-lookback:]
    r_high = _safe_float(win.max(), price_now)
    r_low = _safe_float(win.min(), price_now)
    span = r_high - r_low
    range_pos_pct = ((price_now - r_low) / span * 100.0) if span > 1e-9 else 50.0

    return {
        "dpo_sum": round(sum_now, 4),
        "dpo_sum_pct": round(dpo_sum_pct, 2),
        "dpo_prev_sum_pct": round(dpo_prev_pct, 2),
        "dpo_rising": bool(dpo_sum_pct > dpo_prev_pct),
        "range_high": round(r_high, 4),
        "range_low": round(r_low, 4),
        "range_pos_pct": round(range_pos_pct, 1),
        "dpo_details": details,
    }


def _compute_weighted_roc(close: pd.Series) -> Tuple[float, Dict[str, float]]:
    """
    حساب ROC الموزون لفترات 260, 130, 65, 21 بأوزان 0.2, 0.2, 0.2, 0.4
    مع معالجة ذكية في حال قصر تاريخ السهم
    """
    n = len(close)
    if n < 2:
        return 0.0, {"roc260": 0.0, "roc130": 0.0, "roc65": 0.0, "roc21": 0.0}

    last_price = _safe_float(close.iloc[-1], 0.0)
    if last_price <= 0:
        return 0.0, {"roc260": 0.0, "roc130": 0.0, "roc65": 0.0, "roc21": 0.0}

    weighted_sum = 0.0
    total_weight = 0.0
    breakdown: Dict[str, float] = {}

    for period, weight in ROC_CONFIG:
        effective_period = min(period, n - 1)
        if effective_period >= 1:
            base_price = _safe_float(close.iloc[-(effective_period + 1)], last_price)
            roc_val = ((last_price - base_price) / base_price * 100.0) if base_price > 0 else 0.0
        else:
            roc_val = 0.0
        breakdown[f"roc{period}"] = round(roc_val, 2)
        weighted_sum += roc_val * weight
        total_weight += weight

    weighted_roc = (weighted_sum / total_weight) if total_weight > 0 else 0.0
    return round(weighted_roc, 2), breakdown


def _compute_volume_and_scalp_momentum(ohlcv: pd.DataFrame) -> Dict[str, Any]:
    """
    دمج منطق حجم التداول (فوق الشمعة السابقة ومتوسط 50 شمعة + تأكيد زخم السعر)
    بالإضافة إلى زخم قصير الأجل للسكالبينج
    """
    close = ohlcv["Close"]
    open_p = ohlcv["Open"]
    vol = ohlcv["Volume"]
    n = len(close)

    cur_close = _safe_float(close.iloc[-1], 0.0)
    prev_close = _safe_float(close.iloc[-2], cur_close) if n >= 2 else cur_close
    cur_open = _safe_float(open_p.iloc[-1], cur_close)
    prev_open = _safe_float(open_p.iloc[-2], prev_close) if n >= 2 else prev_close

    cur_vol = _safe_float(vol.iloc[-1], 0.0)
    prev_vol = _safe_float(vol.iloc[-2], 0.0) if n >= 2 else 0.0
    vol_ma50 = _safe_float(vol.iloc[-50:].mean(), 0.0) if n >= 5 else _safe_float(vol.mean(), 0.0)

    rvol = (cur_vol / vol_ma50) if vol_ma50 > 0 and cur_vol > 0 else 1.0
    above_prev_vol = bool(cur_vol > prev_vol and cur_vol > 0)
    above_vol_ma50 = bool(cur_vol > vol_ma50 and cur_vol > 0)

    bar_green = bool(cur_close >= cur_open)
    prev_green = bool(prev_close >= prev_open)
    price_up_1d = bool(cur_close > prev_close)
    price_up_2d = bool(n >= 3 and cur_close > _safe_float(close.iloc[-3], cur_close))

    # شروط حجم التداول المدمجة من كود Volume AFL
    vol_surge_strong = bool(above_prev_vol and above_vol_ma50 and (bar_green or price_up_1d))
    vol_surge_moderate = bool((above_vol_ma50 or rvol >= 1.25) and (bar_green or price_up_1d))

    # زخم قصير المدى للسكالبينج (3، 5، 10 شمعات)
    roc3 = ((cur_close - _safe_float(close.iloc[-4], cur_close)) / _safe_float(close.iloc[-4], 1.0) * 100.0) if n >= 4 else 0.0
    roc5 = ((cur_close - _safe_float(close.iloc[-6], cur_close)) / _safe_float(close.iloc[-6], 1.0) * 100.0) if n >= 6 else 0.0
    roc10 = ((cur_close - _safe_float(close.iloc[-11], cur_close)) / _safe_float(close.iloc[-11], 1.0) * 100.0) if n >= 11 else 0.0

    # توسّع الزخم اللحظي / السكالبينج
    scalp_momentum = (roc3 * 0.45) + (roc5 * 0.35) + (roc10 * 0.20)
    vol_boost = min(35.0, max(0.0, (rvol - 1.0) * 18.0)) + (10.0 if vol_surge_strong else (5.0 if vol_surge_moderate else 0.0))
    expansion_score = round(min(100.0, max(0.0, 45.0 + scalp_momentum * 4.0 + vol_boost)), 1)

    return {
        "rvol": round(rvol, 2),
        "volume": int(cur_vol),
        "vol_ma50": int(vol_ma50),
        "above_prev_vol": above_prev_vol,
        "above_vol_ma50": above_vol_ma50,
        "vol_surge_strong": vol_surge_strong,
        "vol_surge_moderate": vol_surge_moderate,
        "bar_green": bar_green,
        "prev_green": prev_green,
        "price_up_1d": price_up_1d,
        "price_up_2d": price_up_2d,
        "roc3": round(roc3, 2),
        "roc5": round(roc5, 2),
        "roc10": round(roc10, 2),
        "scalp_momentum": round(scalp_momentum, 2),
        "expansion_score": expansion_score,
    }


def _fetch_market_data(symbols: List[str], period: str = "1y") -> Dict[str, pd.DataFrame]:
    result: Dict[str, pd.DataFrame] = {}
    if not symbols:
        return result

    try:
        raw = yf.download(
            tickers=" ".join(symbols),
            period=period,
            interval="1d",
            group_by="ticker",
            auto_adjust=True,
            threads=True,
            progress=False,
        )
        for sym in symbols:
            extracted = _extract_ohlcv(raw, sym)
            if not extracted.empty and len(extracted) >= 5:
                result[sym] = extracted
    except Exception:
        pass

    # fallback فردي لأي رمز لم يظهر في التحميل الجماعي
    for sym in symbols:
        if sym not in result:
            try:
                single = yf.Ticker(sym).history(period=period, interval="1d", auto_adjust=True)
                extracted = _extract_ohlcv(single, sym)
                if not extracted.empty and len(extracted) >= 5:
                    result[sym] = extracted
            except Exception:
                continue

    return result


def _get_benchmark_info(market: str) -> Dict[str, Any]:
    """
    مؤشر مرجعي مستقل لكل سوق:
    - السوق الأمريكي: ^GSPC (ثم SPY كبديل)
    - السوق السعودي: ^TASI (ثم ^TADAWUL.SR كبديل)
    """
    candidates = ["^GSPC", "SPY"] if market == "US" else ["^TASI", "^TADAWUL.SR"]
    for bench_sym in candidates:
        try:
            df = yf.Ticker(bench_sym).history(period="1y", interval="1d", auto_adjust=True)
            close = _extract_close_series(df, bench_sym)
            if len(close) >= 22:
                last_p = _safe_float(close.iloc[-1], 0.0)
                prev_p = _safe_float(close.iloc[-2], last_p)
                p21 = _safe_float(close.iloc[-22], last_p)
                chg_pct = ((last_p - prev_p) / prev_p * 100.0) if prev_p > 0 else 0.0
                roc21 = ((last_p - p21) / p21 * 100.0) if p21 > 0 else 0.0
                return {
                    "symbol": bench_sym,
                    "price": round(last_p, 2),
                    "change_pct": round(chg_pct, 2),
                    "roc21": round(roc21, 2),
                    "available": True,
                }
        except Exception:
            continue

    return {
        "symbol": candidates[0],
        "price": 0.0,
        "change_pct": 0.0,
        "roc21": 0.0,
        "available": False,
    }


def _analyze_stock(symbol: str, market: str, ohlcv: pd.DataFrame, bench_roc21: float) -> Dict[str, Any]:
    close = ohlcv["Close"]
    n = len(close)

    price = _safe_float(close.iloc[-1], 0.0)
    prev_close = _safe_float(close.iloc[-2], price) if n >= 2 else price
    change_pct = ((price - prev_close) / prev_close * 100.0) if prev_close > 0 else 0.0

    ma50 = _safe_float(close.rolling(window=min(50, n), min_periods=5).mean().iloc[-1], price)
    ma200 = _safe_float(close.rolling(window=min(200, n), min_periods=10).mean().iloc[-1], ma50)

    cond_ma50_breakout = bool(price > ma50)
    cond_ma_cross = bool(ma50 >= ma200)

    rsi14 = _compute_rsi(close, 14)
    cond_rsi_gt50 = bool(rsi14 > 50.0)

    cond_macd_bull, macd_val, macd_hist = _compute_macd_bullish(close)

    dpo_data = _compute_dpo_summation(close)
    w_roc, roc_breakdown = _compute_weighted_roc(close)
    vol_data = _compute_volume_and_scalp_momentum(ohlcv)

    # القوة النسبية مقابل مؤشر السوق الخاص بالسهم فقط
    stock_roc21 = roc_breakdown.get("roc21", 0.0)
    rel_strength = round(stock_roc21 - bench_roc21, 2)
    cond_rs_strong = bool(rel_strength > 0.0)

    # تقييم الزخم الكمي الموزون (0 - 100) بالاعتماد على التغير النسبي وحجم التداول النسبي
    score = 0.0
    # 1. الزخم الموزون ROC (حتى 25 نقطة)
    score += max(0.0, min(25.0, 12.5 + w_roc * 0.65))
    # 2. DPO Summation وارتفاعه (حتى 20 نقطة)
    if dpo_data["dpo_sum_pct"] > 0:
        score += min(12.0, dpo_data["dpo_sum_pct"] * 0.6)
    if dpo_data["dpo_rising"]:
        score += 8.0
    # 3. حجم التداول النسبي RVOL وتأكيد الحجم (حتى 25 نقطة)
    score += max(0.0, min(15.0, (vol_data["rvol"] - 0.7) * 10.0))
    if vol_data["vol_surge_strong"]:
        score += 10.0
    elif vol_data["vol_surge_moderate"]:
        score += 5.0
    # 4. الفلاتر الفنية والقوة النسبية (حتى 30 نقطة)
    score += 7.0 if cond_ma50_breakout else 0.0
    score += 6.0 if cond_ma_cross else 0.0
    score += 6.0 if cond_rsi_gt50 else 0.0
    score += 5.0 if cond_macd_bull else 0.0
    score += 6.0 if cond_rs_strong else 0.0

    momentum_score = round(min(100.0, max(0.0, score)), 1)

    full_match = bool(
        cond_ma50_breakout
        and cond_ma_cross
        and cond_rsi_gt50
        and cond_macd_bull
        and vol_data["vol_surge_moderate"]
    )

    # شارت شموع يومي مبسّط لآخر 60 شمعة للاستخدام المباشر في الواجهة
    tail_df = ohlcv.iloc[-60:]
    candles = [
        {
            "time": idx.strftime("%Y-%m-%d"),
            "open": round(_safe_float(row["Open"]), 4),
            "high": round(_safe_float(row["High"]), 4),
            "low": round(_safe_float(row["Low"]), 4),
            "close": round(_safe_float(row["Close"]), 4),
            "volume": int(_safe_float(row["Volume"])),
        }
        for idx, row in tail_df.iterrows()
    ]

    return {
        "symbol": symbol,
        "market": market,
        "price": round(price, 4),
        "prev_close": round(prev_close, 4),
        "change_pct": round(change_pct, 2),
        "momentum_score": momentum_score,
        "expansion_score": vol_data["expansion_score"],
        "scalp_momentum": vol_data["scalp_momentum"],
        "weighted_roc": w_roc,
        "rel_strength": rel_strength,
        "rsi14": round(rsi14, 1),
        "macd_bull": cond_macd_bull,
        "macd": round(macd_val, 4),
        "macd_hist": round(macd_hist, 4),
        "ma50": round(ma50, 4),
        "ma200": round(ma200, 4),
        "conditions": {
            "ma50_breakout": cond_ma50_breakout,
            "ma_cross": cond_ma_cross,
            "rsi_gt50": cond_rsi_gt50,
            "macd_bull": cond_macd_bull,
            "vol_surge": vol_data["vol_surge_moderate"],
            "vol_surge_strong": vol_data["vol_surge_strong"],
            "rs_strong": cond_rs_strong,
        },
        "full_match": full_match,
        "dpo": dpo_data,
        "roc_breakdown": roc_breakdown,
        "volume_info": vol_data,
        "candles": candles,
    }


def run_scanner() -> Dict[str, Any]:
    us_bench = _get_benchmark_info("US")
    sa_bench = _get_benchmark_info("SA")

    us_data = _fetch_market_data(US_SYMBOLS, period="1y")
    sa_data = _fetch_market_data(SA_SYMBOLS, period="1y")

    us_items: List[Dict[str, Any]] = []
    for sym in US_SYMBOLS:
        if sym in us_data:
            us_items.append(_analyze_stock(sym, "US", us_data[sym], us_bench["roc21"]))

    sa_items: List[Dict[str, Any]] = []
    for sym in SA_SYMBOLS:
        if sym in sa_data:
            sa_items.append(_analyze_stock(sym, "SA", sa_data[sym], sa_bench["roc21"]))

    us_items.sort(key=lambda x: x["momentum_score"], reverse=True)
    sa_items.sort(key=lambda x: x["momentum_score"], reverse=True)

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "markets": {
            "US": {
                "label": "السوق الأمريكي (US)",
                "benchmark": us_bench,
                "count": len(us_items),
                "full_match_count": sum(1 for item in us_items if item["full_match"]),
                "items": us_items,
            },
            "SA": {
                "label": "السوق السعودي (SA)",
                "benchmark": sa_bench,
                "count": len(sa_items),
                "full_match_count": sum(1 for item in sa_items if item["full_match"]),
                "items": sa_items,
            },
        },
    }


def main() -> None:
    payload = run_scanner()
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signals.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(
        f"Saved signals.json | US={payload['markets']['US']['count']} | "
        f"SA={payload['markets']['SA']['count']} | updated_at={payload['updated_at']}"
    )


if __name__ == "__main__":
    main()
