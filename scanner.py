import io
import json
import math
import os
import time
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import yfinance as yf


MAX_US_SYMBOLS = 250
MAX_SA_SYMBOLS = 250
BATCH_SIZE = 25
CHART_CANDLES_COUNT = 180
GANN_CYCLES: List[int] = [21, 34, 55, 89, 144]

DEFAULT_RADAR_MODE = os.getenv("RADAR_MODE", "daily").strip().lower()
if DEFAULT_RADAR_MODE not in ("intraday", "daily"):
    DEFAULT_RADAR_MODE = "daily"

DPO_PERIODS: List[int] = [144, 89, 55, 34, 21, 13, 8, 5]
ROC_CONFIG: List[Tuple[int, float]] = [
    (260, 0.20),
    (130, 0.20),
    (65, 0.20),
    (21, 0.40),
]

STRATEGY_MODE_CONFIG: Dict[str, Dict[str, Any]] = {
    "intraday": {
        "label": "مضاربة لحظية",
        "impulse_lookback": 10,
        "consolidation_bars": 3,
        "min_impulse_pct": 2.5,
        "min_up_ratio": 0.65,
        "max_cons_range_pct": 2.4,
        "max_vol_dry_ratio": 0.88,
        "min_breakout_vol_mult": 1.30,
    },
    "daily": {
        "label": "على اليومي",
        "impulse_lookback": 15,
        "consolidation_bars": 5,
        "min_impulse_pct": 8.0,
        "min_up_ratio": 0.70,
        "max_cons_range_pct": 6.5,
        "max_vol_dry_ratio": 0.82,
        "min_breakout_vol_mult": 1.35,
    },
}

FALLBACK_SA_SYMBOLS: List[str] = [
    "2222.SR", "1120.SR", "2010.SR", "1180.SR", "7010.SR", "1211.SR", "2380.SR", "2310.SR",
    "4190.SR", "2060.SR", "4200.SR", "2280.SR", "3010.SR", "4030.SR", "2350.SR", "1150.SR",
    "2170.SR", "4003.SR", "2050.SR", "1830.SR", "6010.SR", "4160.SR", "1010.SR", "1020.SR",
    "1030.SR", "1050.SR", "1060.SR", "1080.SR", "1111.SR", "1140.SR", "1182.SR", "1183.SR",
    "1201.SR", "1202.SR", "1210.SR", "1212.SR", "1213.SR", "1214.SR", "1301.SR", "1302.SR",
    "1303.SR", "1304.SR", "1320.SR", "1321.SR", "1322.SR", "1810.SR", "1820.SR", "1831.SR",
    "1832.SR", "1833.SR", "2001.SR", "2020.SR", "2030.SR", "2040.SR", "2070.SR", "2080.SR",
    "2081.SR", "2082.SR", "2083.SR", "2090.SR", "2100.SR", "2110.SR", "2120.SR", "2130.SR",
    "2140.SR", "2150.SR", "2160.SR", "2180.SR", "2190.SR", "2200.SR", "2210.SR", "2220.SR",
    "2223.SR", "2230.SR", "2240.SR", "2250.SR", "2270.SR", "2281.SR", "2282.SR", "2283.SR",
    "2290.SR", "2300.SR", "2320.SR", "2330.SR", "2340.SR", "2360.SR", "2370.SR", "2381.SR",
    "2382.SR", "3002.SR", "3003.SR", "3004.SR", "3005.SR", "3007.SR", "3008.SR", "3020.SR",
    "3030.SR", "3040.SR", "3050.SR", "3060.SR", "3080.SR", "3090.SR", "3091.SR", "3092.SR",
    "4001.SR", "4002.SR", "4004.SR", "4005.SR", "4006.SR", "4007.SR", "4008.SR", "4009.SR",
    "4011.SR", "4012.SR", "4013.SR", "4014.SR", "4015.SR", "4016.SR", "4017.SR", "4020.SR",
    "4031.SR", "4040.SR", "4050.SR", "4051.SR", "4061.SR", "4070.SR", "4071.SR", "4072.SR",
    "4080.SR", "4081.SR", "4082.SR", "4090.SR", "4100.SR", "4110.SR", "4130.SR", "4140.SR",
    "4141.SR", "4142.SR", "4143.SR", "4150.SR", "4161.SR", "4162.SR", "4163.SR", "4164.SR",
    "4170.SR", "4180.SR", "4191.SR", "4192.SR", "4210.SR", "4220.SR", "4230.SR", "4240.SR",
    "4250.SR", "4260.SR", "4261.SR", "4262.SR", "4263.SR", "4270.SR", "4280.SR", "4290.SR",
    "4291.SR", "4292.SR", "4300.SR", "4310.SR", "4320.SR", "4321.SR", "4322.SR", "4323.SR",
    "4324.SR", "5110.SR", "6001.SR", "6002.SR", "6004.SR", "6012.SR", "6013.SR", "6014.SR",
    "6015.SR", "6020.SR", "6040.SR", "6050.SR", "6060.SR", "6070.SR", "6090.SR", "7020.SR",
    "7030.SR", "7040.SR", "7200.SR", "7201.SR", "7202.SR", "7203.SR", "7204.SR", "8010.SR",
    "8012.SR", "8020.SR", "8030.SR", "8040.SR", "8050.SR", "8060.SR", "8070.SR", "8100.SR",
    "8120.SR", "8150.SR", "8160.SR", "8170.SR", "8180.SR", "8190.SR", "8200.SR", "8210.SR",
    "8230.SR", "8240.SR", "8250.SR", "8260.SR", "8270.SR", "8280.SR", "8300.SR", "8310.SR",
    "8311.SR", "8313.SR"
]

FALLBACK_US_SYMBOLS: List[str] = [
    "WFF", "NVDA", "TSLA", "AAPL", "MSFT", "GOOGL", "AMZN", "META", "AMD", "AVGO", "PLTR",
    "SMCI", "COIN", "MSTR", "MARA", "SOFI", "RIVN", "LCID", "ARM", "MU", "INTC",
    "LLY", "CRWD", "NFLX", "UBER", "SHOP", "SQ", "ROKU", "SNOW", "DDOG", "NET",
    "PANW", "ZS", "OKTA", "ABNB", "DASH", "RBLX", "U", "PATH", "AI", "SOUN",
    "IONQ", "RGTI", "QUBT", "AFRM", "UPST", "HOOD", "DKNG", "PENN", "PYPL", "V",
    "MA", "JPM", "BAC", "GS", "XOM", "CVX", "OXY", "SLB", "HAL", "BA", "LMT",
    "RTX", "GE", "CAT", "DE", "DIS", "WMT", "COST", "TGT", "HD", "LOW", "NKE"
]


def _fetch_text_url(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def get_all_sa_symbols() -> List[str]:
    symbols: List[str] = []
    urls = [
        "https://raw.githubusercontent.com/ahmed-saudi/saudi-stocks-list/main/stocks.json",
        "https://raw.githubusercontent.com/datasets/saudi-exchange-listings/main/data/listings.csv",
    ]
    for url in urls:
        try:
            raw = _fetch_text_url(url, timeout=10)
            if url.endswith(".json"):
                data = json.loads(raw)
                if isinstance(data, list):
                    for item in data:
                        code = str(item.get("symbol") or item.get("code") or item).strip().replace(".SR", "")
                        if code.isdigit() and len(code) == 4:
                            symbols.append(f"{code}.SR")
            elif url.endswith(".csv"):
                df = pd.read_csv(io.StringIO(raw))
                for col in df.columns:
                    if "symbol" in col.lower() or "code" in col.lower():
                        for val in df[col].dropna():
                            code = str(val).strip().replace(".SR", "")
                            if code.isdigit() and len(code) == 4:
                                symbols.append(f"{code}.SR")
            if len(symbols) >= 150:
                break
        except Exception:
            continue

    merged = list(dict.fromkeys(symbols + FALLBACK_SA_SYMBOLS))
    return merged[:MAX_SA_SYMBOLS]


def get_all_us_symbols() -> List[str]:
    extracted: List[str] = []
    try:
        nasdaq_txt = _fetch_text_url("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", timeout=15)
        for line in nasdaq_txt.splitlines()[1:]:
            parts = line.split("|")
            if len(parts) >= 7:
                sym = parts[0].strip()
                test_issue = parts[3].strip()
                etf = parts[6].strip()
                if sym and sym.isalpha() and 1 <= len(sym) <= 5 and test_issue == "N" and etf == "N":
                    extracted.append(sym)
    except Exception:
        pass

    try:
        other_txt = _fetch_text_url("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", timeout=15)
        for line in other_txt.splitlines()[1:]:
            parts = line.split("|")
            if len(parts) >= 7:
                sym = parts[0].strip()
                etf = parts[4].strip()
                test_issue = parts[6].strip()
                if sym and sym.isalpha() and 1 <= len(sym) <= 5 and test_issue == "N" and etf == "N":
                    extracted.append(sym)
    except Exception:
        pass

    merged = list(dict.fromkeys(FALLBACK_US_SYMBOLS + extracted))
    return merged[:MAX_US_SYMBOLS]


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
                if symbol in sub.columns:
                    cols[field] = pd.to_numeric(sub[symbol], errors="coerce")
        if "Close" not in cols:
            return pd.DataFrame()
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


def _compute_rsi_series(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta.clip(upper=0.0))
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def _compute_macd_series(close: pd.Series) -> Tuple[pd.Series, pd.Series, pd.Series]:
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def _compute_dpo_summation(close: pd.Series) -> Dict[str, Any]:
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
    close = ohlcv["Close"]
    open_p = ohlcv["Open"]
    high_p = ohlcv["High"]
    low_p = ohlcv["Low"]
    vol = ohlcv["Volume"]
    n = len(close)

    cur_close = _safe_float(close.iloc[-1], 0.0)
    prev_close = _safe_float(close.iloc[-2], cur_close) if n >= 2 else cur_close
    cur_open = _safe_float(open_p.iloc[-1], cur_close)
    prev_open = _safe_float(open_p.iloc[-2], prev_close) if n >= 2 else prev_close
    cur_high = _safe_float(high_p.iloc[-1], cur_close)
    cur_low = _safe_float(low_p.iloc[-1], cur_close)

    cur_vol = _safe_float(vol.iloc[-1], 0.0)
    prev_vol = _safe_float(vol.iloc[-2], 0.0) if n >= 2 else 0.0
    vol_ma50 = _safe_float(vol.iloc[-50:].mean(), 0.0) if n >= 5 else _safe_float(vol.mean(), 0.0)

    rvol = (cur_vol / vol_ma50) if vol_ma50 > 0 and cur_vol > 0 else 1.0
    vol_vs_prev = (cur_vol / prev_vol) if prev_vol > 0 and cur_vol > 0 else 1.0
    above_prev_vol = bool(cur_vol > prev_vol and cur_vol > 0)
    above_vol_ma50 = bool(cur_vol > vol_ma50 and cur_vol > 0)

    candle_span = max(1e-9, cur_high - cur_low)
    close_strength = (cur_close - cur_low) / candle_span
    bar_green = bool(cur_close >= cur_open)
    prev_green = bool(prev_close >= prev_open)
    price_up_1d = bool(cur_close > prev_close)
    price_up_2d = bool(n >= 3 and cur_close > _safe_float(close.iloc[-3], cur_close))

    vol_surge_strong = bool(above_prev_vol and above_vol_ma50 and (bar_green or price_up_1d))
    vol_surge_moderate = bool((above_vol_ma50 or rvol >= 1.25) and (bar_green or price_up_1d))
    liquidity_spike = bool((rvol >= 1.5 and price_up_1d) or (vol_surge_strong and close_strength >= 0.65))

    roc1 = ((cur_close - prev_close) / prev_close * 100.0) if prev_close > 0 else 0.0
    roc3 = ((cur_close - _safe_float(close.iloc[-4], cur_close)) / _safe_float(close.iloc[-4], 1.0) * 100.0) if n >= 4 else 0.0
    roc5 = ((cur_close - _safe_float(close.iloc[-6], cur_close)) / _safe_float(close.iloc[-6], 1.0) * 100.0) if n >= 6 else 0.0
    roc10 = ((cur_close - _safe_float(close.iloc[-11], cur_close)) / _safe_float(close.iloc[-11], 1.0) * 100.0) if n >= 11 else 0.0

    scalp_momentum = (roc1 * 0.35) + (roc3 * 0.35) + (roc5 * 0.20) + (roc10 * 0.10)
    vol_boost = min(35.0, max(0.0, (rvol - 1.0) * 20.0)) + (12.0 if vol_surge_strong else (6.0 if vol_surge_moderate else 0.0))
    close_boost = 8.0 if close_strength >= 0.7 else (4.0 if close_strength >= 0.5 else 0.0)
    expansion_score = round(min(100.0, max(0.0, 42.0 + scalp_momentum * 4.2 + vol_boost + close_boost)), 1)

    scalp_liquidity_score = round(
        min(100.0, max(0.0, expansion_score * 0.55 + min(100.0, rvol * 32.0) * 0.45)),
        1,
    )

    if liquidity_spike and scalp_momentum > 0:
        scalp_tag = "انفجار سيولة"
    elif (vol_surge_moderate or rvol >= 1.2) and scalp_momentum > 0:
        scalp_tag = "زخم سكالب"
    else:
        scalp_tag = "هادئ"

    return {
        "rvol": round(rvol, 2),
        "vol_vs_prev": round(vol_vs_prev, 2),
        "volume": int(cur_vol),
        "vol_ma50": int(vol_ma50),
        "above_prev_vol": above_prev_vol,
        "above_vol_ma50": above_vol_ma50,
        "vol_surge_strong": vol_surge_strong,
        "vol_surge_moderate": vol_surge_moderate,
        "liquidity_spike": liquidity_spike,
        "close_strength": round(close_strength, 2),
        "bar_green": bar_green,
        "prev_green": prev_green,
        "price_up_1d": price_up_1d,
        "price_up_2d": price_up_2d,
        "roc1": round(roc1, 2),
        "roc3": round(roc3, 2),
        "roc5": round(roc5, 2),
        "roc10": round(roc10, 2),
        "scalp_momentum": round(scalp_momentum, 2),
        "expansion_score": expansion_score,
        "scalp_liquidity_score": scalp_liquidity_score,
        "scalp_tag": scalp_tag,
    }


def _compute_gann_and_liquidity(ohlcv: pd.DataFrame, rvol: float) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[int, float], Dict[int, float]]:
    close = ohlcv["Close"]
    high_p = ohlcv["High"]
    low_p = ohlcv["Low"]
    n = len(close)
    price_now = _safe_float(close.iloc[-1], 0.0)

    gann_1x1_by_idx: Dict[int, float] = {}
    gann_1x2_by_idx: Dict[int, float] = {}

    if n < 8 or price_now <= 0:
        gann_info = {
            "pivot_low_price": round(price_now, 4),
            "pivot_high_price": round(price_now, 4),
            "atr_unit": 0.0,
            "angle_1x1": round(price_now, 4),
            "angle_1x2": round(price_now, 4),
            "gann_zone": "توازن",
            "active_cycle": None,
            "cycle_bars_left": None,
            "cycle_dates": [],
        }
        liq_info = {
            "liq_high": round(price_now, 4),
            "liq_low": round(price_now, 4),
            "liquidity_sweep": False,
            "gann_liquidity_score": 35.0,
        }
        return gann_info, liq_info, gann_1x1_by_idx, gann_1x2_by_idx

    lookback = min(20, n - 1)
    tr_sum = 0.0
    for i in range(n - lookback, n):
        c_i = _safe_float(close.iloc[i])
        h_i = _safe_float(high_p.iloc[i], c_i)
        l_i = _safe_float(low_p.iloc[i], c_i)
        prev_c = _safe_float(close.iloc[i - 1], c_i)
        tr = max(h_i - l_i, abs(h_i - prev_c), abs(l_i - prev_c))
        tr_sum += tr
    raw_atr = tr_sum / lookback
    pct_step = price_now * 0.0035
    atr_unit = max(min(raw_atr * 0.55, price_now * 0.012), pct_step, 0.002)

    start_idx = max(0, n - 60)
    pivot_low_idx = start_idx
    pivot_low_price = _safe_float(low_p.iloc[start_idx], price_now)
    pivot_high_idx = start_idx
    pivot_high_price = _safe_float(high_p.iloc[start_idx], price_now)

    for i in range(start_idx, n):
        l_i = _safe_float(low_p.iloc[i], pivot_low_price)
        h_i = _safe_float(high_p.iloc[i], pivot_high_price)
        if l_i <= pivot_low_price:
            pivot_low_price = l_i
            pivot_low_idx = i
        if h_i >= pivot_high_price:
            pivot_high_price = h_i
            pivot_high_idx = i

    for i in range(pivot_low_idx, n):
        bars_elapsed = i - pivot_low_idx
        gann_1x1_by_idx[i] = round(pivot_low_price + bars_elapsed * atr_unit, 4)
        gann_1x2_by_idx[i] = round(pivot_low_price + bars_elapsed * (atr_unit * 0.5), 4)

    angle_1x1_now = gann_1x1_by_idx.get(n - 1, price_now)
    angle_1x2_now = gann_1x2_by_idx.get(n - 1, price_now)

    if price_now >= angle_1x1_now:
        gann_zone = "فوق 1x1 (صاعد)"
    elif price_now >= angle_1x2_now:
        gann_zone = "بين 1x2 و 1x1"
    else:
        gann_zone = "تحت 1x1"

    bars_since_low = (n - 1) - pivot_low_idx
    active_cycle: Any = None
    cycle_bars_left: Any = None
    for cyc in GANN_CYCLES:
        diff = abs(bars_since_low - cyc)
        if diff <= 2:
            active_cycle = cyc
            cycle_bars_left = 0
            break
        if bars_since_low < cyc and (cycle_bars_left is None or (cyc - bars_since_low) < cycle_bars_left):
            active_cycle = cyc
            cycle_bars_left = cyc - bars_since_low

    cycle_dates: List[Dict[str, Any]] = []
    for cyc in GANN_CYCLES:
        t_idx = pivot_low_idx + cyc
        if 0 <= t_idx < n:
            cycle_dates.append({
                "cycle": cyc,
                "time": ohlcv.index[t_idx].strftime("%Y-%m-%d"),
            })

    liq_start = max(0, n - 30)
    liq_high = _safe_float(high_p.iloc[liq_start:n - 1].max(), _safe_float(high_p.iloc[-1], price_now)) if n > liq_start + 1 else _safe_float(high_p.iloc[-1], price_now)
    liq_low = _safe_float(low_p.iloc[liq_start:n - 1].min(), _safe_float(low_p.iloc[-1], price_now)) if n > liq_start + 1 else _safe_float(low_p.iloc[-1], price_now)

    cur_high = _safe_float(high_p.iloc[-1], price_now)
    cur_low = _safe_float(low_p.iloc[-1], price_now)
    liquidity_sweep = bool(cur_high > liq_high or (cur_low < liq_low and price_now > liq_low))

    score = 35.0
    if price_now >= angle_1x1_now:
        score += 25.0
    elif price_now >= angle_1x2_now:
        score += 15.0
    if rvol >= 1.5:
        score += 20.0
    elif rvol >= 1.15:
        score += 10.0
    if liquidity_sweep:
        score += 12.0
    if cycle_bars_left is not None and cycle_bars_left <= 3:
        score += 8.0

    gann_info = {
        "pivot_low_price": round(pivot_low_price, 4),
        "pivot_high_price": round(pivot_high_price, 4),
        "atr_unit": round(atr_unit, 4),
        "angle_1x1": round(angle_1x1_now, 4),
        "angle_1x2": round(angle_1x2_now, 4),
        "gann_zone": gann_zone,
        "active_cycle": active_cycle,
        "cycle_bars_left": cycle_bars_left,
        "cycle_dates": cycle_dates,
    }

    liq_info = {
        "liq_high": round(liq_high, 4),
        "liq_low": round(liq_low, 4),
        "liquidity_sweep": liquidity_sweep,
        "gann_liquidity_score": round(min(100.0, max(0.0, score)), 1),
    }

    return gann_info, liq_info, gann_1x1_by_idx, gann_1x2_by_idx


def _evaluate_strategy_mode(ohlcv: pd.DataFrame, mode: str) -> Dict[str, Any]:
    cfg = STRATEGY_MODE_CONFIG.get(mode, STRATEGY_MODE_CONFIG["daily"])
    close = ohlcv["Close"]
    open_p = ohlcv["Open"]
    high_p = ohlcv["High"]
    low_p = ohlcv["Low"]
    vol = ohlcv["Volume"]
    n = len(close)

    cons_bars = int(cfg["consolidation_bars"])
    imp_lookback = int(cfg["impulse_lookback"])
    min_required = cons_bars + imp_lookback + 3

    cur_close = _safe_float(close.iloc[-1], 0.0)
    cur_open = _safe_float(open_p.iloc[-1], cur_close)
    cur_vol = _safe_float(vol.iloc[-1], 0.0)
    prev_vol = _safe_float(vol.iloc[-2], 0.0) if n >= 2 else 0.0
    vol_ma50 = _safe_float(vol.iloc[-50:].mean(), 0.0) if n >= 5 else _safe_float(vol.mean(), 0.0)
    vol_ratio50 = (cur_vol / vol_ma50) if vol_ma50 > 0 and cur_vol > 0 else 1.0

    if n < min_required or cur_close <= 0:
        return {
            "mode": mode,
            "mode_label": cfg["label"],
            "stage": "NEUTRAL",
            "stage_ar": "محايد",
            "score": 0.0,
            "impulse_pct": 0.0,
            "up_ratio": 0.0,
            "has_impulse": False,
            "cons_high": round(cur_close, 4),
            "cons_low": round(cur_close, 4),
            "cons_range_pct": 0.0,
            "cons_vol_ratio": 1.0,
            "vol_dried_up": False,
            "is_consolidating": False,
            "breakout_confirmed": False,
            "stop_loss": round(cur_close * 0.98, 4),
            "target_1": round(cur_close * 1.03, 4),
            "reason": "بيانات غير كافية",
        }

    cons_slice_high = high_p.iloc[-(cons_bars + 1):-1]
    cons_slice_low = low_p.iloc[-(cons_bars + 1):-1]
    cons_slice_close = close.iloc[-(cons_bars + 1):-1]
    cons_slice_vol = vol.iloc[-(cons_bars + 1):-1]

    cons_high = _safe_float(cons_slice_high.max(), cur_close)
    cons_low = _safe_float(cons_slice_low.min(), cur_close)
    cons_mid = _safe_float(cons_slice_close.mean(), cur_close)
    cons_range_pct = ((cons_high - cons_low) / cons_mid * 100.0) if cons_mid > 0 else 999.0

    cons_avg_vol = _safe_float(cons_slice_vol.mean(), 0.0)
    cons_vol_ratio = (cons_avg_vol / vol_ma50) if vol_ma50 > 0 and cons_avg_vol > 0 else 1.0
    vol_dried_up = bool(vol_ma50 > 0 and cons_vol_ratio <= float(cfg["max_vol_dry_ratio"]))
    is_consolidating = bool((cons_range_pct <= float(cfg["max_cons_range_pct"])) and vol_dried_up)

    imp_end_idx = n - cons_bars - 1
    imp_start_idx = max(0, imp_end_idx - imp_lookback)
    imp_start_price = _safe_float(open_p.iloc[imp_start_idx], cur_close)
    imp_end_price = _safe_float(close.iloc[imp_end_idx], cur_close)
    impulse_pct = ((imp_end_price - imp_start_price) / imp_start_price * 100.0) if imp_start_price > 0 else 0.0

    imp_closes = close.iloc[imp_start_idx:imp_end_idx + 1]
    imp_opens = open_p.iloc[imp_start_idx:imp_end_idx + 1]
    up_bars = int((imp_closes > imp_opens).sum())
    total_imp_bars = max(1, len(imp_closes))
    up_ratio = up_bars / total_imp_bars

    has_impulse = bool((impulse_pct >= float(cfg["min_impulse_pct"])) and (up_ratio >= float(cfg["min_up_ratio"])))

    breakout_confirmed = bool(
        has_impulse
        and is_consolidating
        and (cur_close > cons_high)
        and (cur_close > cur_open)
        and (vol_ratio50 >= float(cfg["min_breakout_vol_mult"]))
        and (cur_vol >= prev_vol * 1.10)
    )

    score = 0.0
    if has_impulse:
        score += 35.0
    elif impulse_pct > 0:
        score += 15.0

    if is_consolidating:
        score += 30.0
    elif cons_range_pct <= float(cfg["max_cons_range_pct"]) * 1.35:
        score += 12.0

    if vol_ratio50 >= float(cfg["min_breakout_vol_mult"]):
        score += 15.0
    elif vol_ratio50 >= 1.0:
        score += 8.0

    if breakout_confirmed:
        score += 20.0

    score = round(min(100.0, max(0.0, score)), 1)

    if breakout_confirmed:
        stage = "BREAKOUT"
        stage_ar = "اختراق مؤكد"
        reason = f"اختراق قمة الدمج ({cons_high:.2f}) بحجم {vol_ratio50:.2f}x بعد اندفاع +{impulse_pct:.1f}%"
    elif is_consolidating and has_impulse:
        stage = "CONSOLIDATING"
        stage_ar = "دمج وتجفيف حجم"
        reason = f"قاعدة دمج هادئة وتجفيف حجم ({cons_vol_ratio:.2f}x) بعد موجة +{impulse_pct:.1f}%"
    elif has_impulse:
        stage = "IMPULSE"
        stage_ar = "زخم أولي"
        reason = f"موجة زخم أولي +{impulse_pct:.1f}% بنسبة شموع صاعدة {up_ratio * 100:.0f}%"
    else:
        stage = "NEUTRAL"
        stage_ar = "محايد"
        reason = "لا يوجد اكتمال لشروط الزخم والدمج حالياً"

    stop_loss = round(min(cons_low, cur_close * 0.985) * 0.995, 4)
    risk_dist = max(cur_close - stop_loss, cur_close * 0.015)
    target_1 = round(cur_close + risk_dist * 2.0, 4)

    return {
        "mode": mode,
        "mode_label": cfg["label"],
        "stage": stage,
        "stage_ar": stage_ar,
        "score": score,
        "impulse_pct": round(impulse_pct, 2),
        "up_ratio": round(up_ratio * 100.0, 1),
        "has_impulse": has_impulse,
        "cons_high": round(cons_high, 4),
        "cons_low": round(cons_low, 4),
        "cons_range_pct": round(cons_range_pct, 2),
        "cons_vol_ratio": round(cons_vol_ratio, 2),
        "vol_dried_up": vol_dried_up,
        "is_consolidating": is_consolidating,
        "breakout_confirmed": breakout_confirmed,
        "stop_loss": stop_loss,
        "target_1": target_1,
        "reason": reason,
    }


def _fetch_single_fallback(symbols: List[str], period: str = "1y") -> Dict[str, pd.DataFrame]:
    out: Dict[str, pd.DataFrame] = {}
    for sym in symbols:
        try:
            df = yf.Ticker(sym).history(period=period, interval="1d", auto_adjust=True)
            extracted = _extract_ohlcv(df, sym)
            if not extracted.empty and len(extracted) >= 10:
                out[sym] = extracted
        except Exception:
            continue
        time.sleep(0.15)
    return out


def _fetch_market_data_batched(
    symbols: List[str],
    fallback_symbols: List[str],
    period: str = "1y",
) -> Dict[str, pd.DataFrame]:
    result: Dict[str, pd.DataFrame] = {}
    if not symbols:
        return result

    for i in range(0, len(symbols), BATCH_SIZE):
        chunk = symbols[i:i + BATCH_SIZE]
        fetched_chunk = False
        for attempt in range(2):
            try:
                raw = yf.download(
                    tickers=" ".join(chunk),
                    period=period,
                    interval="1d",
                    group_by="ticker",
                    auto_adjust=True,
                    threads=False,
                    progress=False,
                )
                found_in_chunk = 0
                for sym in chunk:
                    extracted = _extract_ohlcv(raw, sym)
                    if not extracted.empty and len(extracted) >= 10:
                        result[sym] = extracted
                        found_in_chunk += 1
                if found_in_chunk > 0:
                    fetched_chunk = True
                    break
            except Exception:
                pass
            time.sleep(1.0)
        time.sleep(1.0 if not fetched_chunk else 0.4)

    if len(result) < 5 and fallback_symbols:
        missing_core = [s for s in fallback_symbols[:40] if s not in result]
        result.update(_fetch_single_fallback(missing_core, period=period))

    return result


def _get_benchmark_info(market: str) -> Dict[str, Any]:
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
    open_p = ohlcv["Open"]
    vol = ohlcv["Volume"]
    n = len(close)

    price = _safe_float(close.iloc[-1], 0.0)
    prev_close = _safe_float(close.iloc[-2], price) if n >= 2 else price
    change_pct = ((price - prev_close) / prev_close * 100.0) if prev_close > 0 else 0.0

    ma50_series = close.rolling(window=50, min_periods=5).mean()
    ma200_series = close.rolling(window=200, min_periods=10).mean()
    vol_ma50_series = vol.rolling(window=50, min_periods=5).mean()
    rsi_series = _compute_rsi_series(close, 14)
    macd_line, signal_line, hist_series = _compute_macd_series(close)

    ma50 = _safe_float(ma50_series.iloc[-1], price)
    ma200 = _safe_float(ma200_series.iloc[-1], ma50)

    cond_ma50_breakout = bool(price > ma50)
    cond_ma_cross = bool(ma50 >= ma200)

    rsi14 = _safe_float(rsi_series.iloc[-1], 50.0)
    cond_rsi_gt50 = bool(rsi14 > 50.0)

    macd_val = _safe_float(macd_line.iloc[-1], 0.0)
    macd_hist = _safe_float(hist_series.iloc[-1], 0.0)
    macd_prev_hist = _safe_float(hist_series.iloc[-2], macd_hist) if n >= 2 else macd_hist
    cond_macd_bull = bool(
        (macd_val > _safe_float(signal_line.iloc[-1], 0.0))
        or (macd_hist > macd_prev_hist and macd_val >= _safe_float(signal_line.iloc[-1], 0.0) * 0.98)
    )

    dpo_data = _compute_dpo_summation(close)
    w_roc, roc_breakdown = _compute_weighted_roc(close)
    vol_data = _compute_volume_and_scalp_momentum(ohlcv)
    gann_data, liq_data, gann_1x1_map, gann_1x2_map = _compute_gann_and_liquidity(ohlcv, vol_data["rvol"])

    intraday_eval = _evaluate_strategy_mode(ohlcv, "intraday")
    daily_eval = _evaluate_strategy_mode(ohlcv, "daily")
    active_eval = intraday_eval if DEFAULT_RADAR_MODE == "intraday" else daily_eval

    stock_roc21 = roc_breakdown.get("roc21", 0.0)
    rel_strength = round(stock_roc21 - bench_roc21, 2)
    cond_rs_strong = bool(rel_strength > 0.0)
    cond_scalp_active = bool(vol_data["scalp_tag"] != "هادئ")

    score = 0.0
    score += max(0.0, min(25.0, 12.5 + w_roc * 0.65))
    if dpo_data["dpo_sum_pct"] > 0:
        score += min(12.0, dpo_data["dpo_sum_pct"] * 0.6)
    if dpo_data["dpo_rising"]:
        score += 8.0
    score += max(0.0, min(15.0, (vol_data["rvol"] - 0.7) * 10.0))
    if vol_data["vol_surge_strong"]:
        score += 10.0
    elif vol_data["vol_surge_moderate"]:
        score += 5.0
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

    start_idx = max(0, n - CHART_CANDLES_COUNT)
    candles: List[Dict[str, Any]] = []

    for i in range(start_idx, n):
        c_val = _safe_float(close.iloc[i])
        o_val = _safe_float(open_p.iloc[i], c_val)
        h_val = _safe_float(ohlcv["High"].iloc[i], c_val)
        l_val = _safe_float(ohlcv["Low"].iloc[i], c_val)
        v_val = _safe_float(vol.iloc[i], 0.0)
        prev_v = _safe_float(vol.iloc[i - 1], 0.0) if i > 0 else 0.0
        prev_c = _safe_float(close.iloc[i - 1], c_val) if i > 0 else c_val

        m50_i = _safe_float(ma50_series.iloc[i], c_val)
        m200_i = _safe_float(ma200_series.iloc[i], m50_i)
        vma50_i = _safe_float(vol_ma50_series.iloc[i], 0.0)
        rsi_i = _safe_float(rsi_series.iloc[i], 50.0)
        macd_i = _safe_float(macd_line.iloc[i], 0.0)
        sig_i = _safe_float(signal_line.iloc[i], 0.0)

        bar_up = (c_val >= o_val) or (c_val > prev_c)
        vol_ok = (v_val > vma50_i and v_val > 0)
        vol_strong = vol_ok and (v_val > prev_v)
        trend_ok = (c_val > m50_i) and (rsi_i > 50.0) and (macd_i > sig_i)

        sig_level = 0
        if trend_ok and (m50_i >= m200_i) and vol_strong and bar_up:
            sig_level = 2
        elif trend_ok and vol_ok and bar_up:
            sig_level = 1

        liq_sig = 1 if (vol_strong and bar_up and (h_val >= liq_data["liq_high"] or (l_val <= liq_data["liq_low"] and c_val > liq_data["liq_low"]))) else 0

        candles.append({
            "time": ohlcv.index[i].strftime("%Y-%m-%d"),
            "open": round(o_val, 4),
            "high": round(h_val, 4),
            "low": round(l_val, 4),
            "close": round(c_val, 4),
            "volume": int(v_val),
            "ma50": round(m50_i, 4),
            "ma200": round(m200_i, 4),
            "gann_1x1": gann_1x1_map.get(i),
            "gann_1x2": gann_1x2_map.get(i),
            "sig": sig_level,
            "liq_sig": liq_sig,
        })

    return {
        "symbol": symbol,
        "market": market,
        "price": round(price, 4),
        "prev_close": round(prev_close, 4),
        "change_pct": round(change_pct, 2),
        "momentum_score": momentum_score,
        "expansion_score": vol_data["expansion_score"],
        "scalp_liquidity_score": vol_data["scalp_liquidity_score"],
        "gann_liquidity_score": liq_data["gann_liquidity_score"],
        "scalp_tag": vol_data["scalp_tag"],
        "scalp_momentum": vol_data["scalp_momentum"],
        "weighted_roc": w_roc,
        "rel_strength": rel_strength,
        "rsi14": round(rsi14, 1),
        "macd_bull": cond_macd_bull,
        "macd": round(macd_val, 4),
        "macd_hist": round(macd_hist, 4),
        "ma50": round(ma50, 4),
        "ma200": round(ma200, 4),
        "setup_stage": active_eval["stage"],
        "setup_stage_ar": active_eval["stage_ar"],
        "setup_score": active_eval["score"],
        "mode_eval": {
            "intraday": intraday_eval,
            "daily": daily_eval,
        },
        "conditions": {
            "ma50_breakout": cond_ma50_breakout,
            "ma_cross": cond_ma_cross,
            "rsi_gt50": cond_rsi_gt50,
            "macd_bull": cond_macd_bull,
            "vol_surge": vol_data["vol_surge_moderate"],
            "vol_surge_strong": vol_data["vol_surge_strong"],
            "rs_strong": cond_rs_strong,
            "scalp_active": cond_scalp_active,
            "has_impulse": active_eval["has_impulse"],
            "is_consolidating": active_eval["is_consolidating"],
            "breakout_confirmed": active_eval["breakout_confirmed"],
            "liquidity_sweep": liq_data["liquidity_sweep"],
        },
        "full_match": full_match,
        "dpo": dpo_data,
        "roc_breakdown": roc_breakdown,
        "volume_info": vol_data,
        "gann_info": gann_data,
        "liquidity_info": liq_data,
        "candles": candles,
    }


def _load_existing_payload(out_path: str) -> Dict[str, Any]:
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "markets" in data:
                    return data
        except Exception:
            pass
    return {}


def run_scanner(out_path: str) -> Dict[str, Any]:
    prev_payload = _load_existing_payload(out_path)
    prev_markets = prev_payload.get("markets", {})

    us_symbols = get_all_us_symbols()
    sa_symbols = get_all_sa_symbols()
    print(f"Discovered symbols -> US: {len(us_symbols)} | SA: {len(sa_symbols)}")

    us_bench = _get_benchmark_info("US")
    sa_bench = _get_benchmark_info("SA")

    us_data = _fetch_market_data_batched(us_symbols, FALLBACK_US_SYMBOLS, period="1y")
    sa_data = _fetch_market_data_batched(sa_symbols, FALLBACK_SA_SYMBOLS, period="1y")

    us_items: List[Dict[str, Any]] = []
    for sym in us_symbols:
        if sym in us_data:
            price_now = _safe_float(us_data[sym]["Close"].iloc[-1], 0.0)
            if price_now > 0.0:
                us_items.append(_analyze_stock(sym, "US", us_data[sym], us_bench["roc21"]))

    sa_items: List[Dict[str, Any]] = []
    for sym in sa_symbols:
        if sym in sa_data:
            price_now = _safe_float(sa_data[sym]["Close"].iloc[-1], 0.0)
            if price_now > 0.0:
                sa_items.append(_analyze_stock(sym, "SA", sa_data[sym], sa_bench["roc21"]))

    if not us_items and prev_markets.get("US", {}).get("items"):
        us_items = prev_markets["US"]["items"]
        if not us_bench.get("available") and prev_markets["US"].get("benchmark"):
            us_bench = prev_markets["US"]["benchmark"]

    if not sa_items and prev_markets.get("SA", {}).get("items"):
        sa_items = prev_markets["SA"]["items"]
        if not sa_bench.get("available") and prev_markets["SA"].get("benchmark"):
            sa_bench = prev_markets["SA"]["benchmark"]

    us_items.sort(key=lambda x: x["scalp_liquidity_score"], reverse=True)
    sa_items.sort(key=lambda x: x["scalp_liquidity_score"], reverse=True)

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "default_mode": DEFAULT_RADAR_MODE,
        "markets": {
            "US": {
                "label": "السوق الأمريكي (US)",
                "benchmark": us_bench,
                "count": len(us_items),
                "full_match_count": sum(1 for item in us_items if item.get("full_match")),
                "scalp_active_count": sum(1 for item in us_items if item.get("conditions", {}).get("scalp_active")),
                "items": us_items,
            },
            "SA": {
                "label": "السوق السعودي (SA)",
                "benchmark": sa_bench,
                "count": len(sa_items),
                "full_match_count": sum(1 for item in sa_items if item.get("full_match")),
                "scalp_active_count": sum(1 for item in sa_items if item.get("conditions", {}).get("scalp_active")),
                "items": sa_items,
            },
        },
    }


def main() -> None:
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signals.json")
    payload = run_scanner(out_path)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(
        f"Saved signals.json | US={payload['markets']['US']['count']} | "
        f"SA={payload['markets']['SA']['count']} | updated_at={payload['updated_at']}"
    )


if __name__ == "__main__":
    import sys, upgrade; upgrade.run(sys.modules[__name__])
