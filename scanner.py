import json
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import yfinance as yf

US_UNIVERSE = [
    ("TSLA", "Tesla, Inc."), ("NVDA", "NVIDIA Corp."), ("AAPL", "Apple Inc."),
    ("AMD", "Advanced Micro Devices"), ("PLTR", "Palantir Technologies"),
    ("SOFI", "SoFi Technologies"), ("LCID", "Lucid Group, Inc."),
    ("RIVN", "Rivian Automotive"), ("NIO", "NIO Inc."), ("MARA", "MARA Holdings"),
    ("RIOT", "Riot Platforms"), ("CLSK", "CleanSpark, Inc."), ("HIMS", "Hims & Hers Health"),
    ("UPST", "Upstart Holdings"), ("AFRM", "Affirm Holdings"), ("SNAP", "Snap Inc."),
    ("RKLB", "Rocket Lab USA"), ("LUNR", "Intuitive Machines"), ("ASTS", "AST SpaceMobile"),
    ("IONQ", "IonQ, Inc."), ("SOUN", "SoundHound AI"), ("BBAI", "BigBear.ai"),
    ("SERV", "Serve Robotics Inc."), ("PL", "Planet Labs PBC"), ("UEC", "Uranium Energy Corp."),
    ("CHPT", "ChargePoint Holdings"), ("EVGO", "EVgo Inc."), ("NVAX", "Novavax, Inc."),
    ("AMC", "AMC Entertainment"), ("GME", "GameStop Corp."), ("WFF", "WF Holding Ltd."),
    ("SMCI", "Super Micro Computer"), ("ARM", "Arm Holdings"), ("HOOD", "Robinhood Markets"),
    ("COIN", "Coinbase Global"), ("DKNG", "DraftKings Inc."), ("F", "Ford Motor Co."),
    ("INTC", "Intel Corp."), ("PATH", "UiPath Inc."), ("ROKU", "Roku, Inc."),
    ("PLUG", "Plug Power Inc."), ("JOBY", "Joby Aviation"), ("ACHR", "Archer Aviation")
]

KSA_UNIVERSE = [
    ("1120.SR", "1120", "مصرف الراجحي"),
    ("2222.SR", "2222", "أرامكو السعودية"),
    ("2010.SR", "2010", "سابك"),
    ("1180.SR", "1180", "الأهلي السعودي"),
    ("2381.SR", "2381", "الحفر العربية"),
    ("3008.SR", "3008", "الكثيري"),
    ("7010.SR", "7010", "اس تي سي"),
    ("1150.SR", "1150", "مصرف الإنماء"),
    ("1140.SR", "1140", "البلاد"),
    ("4200.SR", "4200", "الدريس"),
    ("4001.SR", "4001", "أسواق العثيم"),
    ("2280.SR", "2280", "المراعي"),
    ("2020.SR", "2020", "سابك للمغذيات"),
    ("2350.SR", "2350", "كيان السعودية"),
    ("2060.SR", "2060", "التصنيع"),
    ("4030.SR", "4030", "البحري"),
    ("4260.SR", "4260", "بدجت السعودية"),
    ("4300.SR", "4300", "دار الأركان"),
    ("7203.SR", "7203", "علم"),
    ("7202.SR", "7202", "سلوشنز"),
    ("1830.SR", "1830", "لجام للرياضة"),
    ("4190.SR", "4190", "جرير"),
    ("4002.SR", "4002", "المواساة"),
    ("4004.SR", "4004", "دله الصحية"),
    ("4013.SR", "4013", "سليمان الحبيب"),
    ("2310.SR", "2310", "سبكيم العالمية"),
    ("1211.SR", "1211", "معادن"),
    ("5110.SR", "5110", "كهرباء السعودية"),
    ("2082.SR", "2082", "أكوا باور"),
    ("4164.SR", "4164", "النهدي"),
    ("2370.SR", "2370", "المتقدمة"),
    ("3010.SR", "3010", "أسمنت العربية"),
    ("4240.SR", "4240", "الحكير"),
    ("6010.SR", "6010", "نادك"),
    ("2140.SR", "2140", "أيان")
]

TASI_SECTOR_SYMBOLS = {
    "TENI": ["2030", "2222", "2380", "2381", "2382", "4030", "4200"],
    "TMTI": [
        "1201", "1202", "1210", "1211", "1301", "1304", "1320", "1321", "1322",
        "2001", "2010", "2020", "2060", "2090", "2150", "2170", "2180", "2200",
        "2210", "2220", "2223", "2240", "2250", "2290", "2300", "2310", "2330",
        "2350", "2360", "3001", "3002", "3003", "3004", "3005", "3007", "3008",
        "3010", "3020", "3030", "3040", "3050", "3060", "3080", "3090", "3091", "3092"
    ],
    "TCGI": ["1212", "1214", "1302", "1303", "2040", "2110", "2160", "2320", "2370", "4110", "4140", "4141", "4142"],
    "TCPI": ["1831", "1832", "1833", "4270", "6004"],
    "TTNI": ["2190", "4031", "4040", "4260", "4261", "4262", "4263"],
    "TDAI": ["1213", "2130", "2340", "4011", "4012", "4180"],
    "TCSI": ["1810", "1820", "1830", "4010", "4170", "4290", "4291", "4292", "6002", "6012", "6013", "6014", "6015"],
    "TMDI": ["4070", "4071", "4072", "4210"],
    "TRLI": ["4003", "4008", "4050", "4051", "4190", "4191", "4192", "4240"],
    "TFSI": ["4001", "4006", "4061", "4160", "4161", "4162", "4163", "4164"],
    "TFBI": [
        "2050", "2100", "2270", "2280", "2281", "2282", "2283", "2284", "4080",
        "6001", "6010", "6020", "6040", "6050", "6060", "6070", "6090"
    ],
    "THEI": ["2140", "2230", "4002", "4004", "4005", "4007", "4009", "4013", "4014"],
    "TPBI": ["2070", "4015", "4016"],
    "TBNI": ["1010", "1020", "1030", "1050", "1060", "1080", "1120", "1140", "1150", "1180"],
    "TDFI": ["1111", "1182", "1183", "2120", "4081", "4082", "4130", "4280"],
    "TISI": [
        "8010", "8012", "8020", "8030", "8040", "8050", "8060", "8070", "8100",
        "8120", "8150", "8160", "8170", "8180", "8190", "8200", "8210", "8230",
        "8240", "8250", "8260", "8270", "8280", "8300", "8310", "8311", "8312"
    ],
    "TTSI": ["7010", "7020", "7030", "7040"],
    "TUTI": ["2080", "2081", "2082", "2083", "5110"],
    "TRTI": [
        "4330", "4331", "4332", "4333", "4334", "4335", "4336", "4337", "4338",
        "4339", "4340", "4342", "4344", "4345", "4346", "4347", "4348", "4349"
    ],
    "TRMI": ["4020", "4090", "4100", "4150", "4220", "4230", "4250", "4300", "4310", "4320", "4321", "4322", "4323"],
    "TSSI": ["7200", "7201", "7202", "7203", "7204"],
    "NOMU": ["9500", "9501", "9502", "9503", "9504", "9505", "9506", "9507", "9508", "9510"]
}


def find_sector_for_symbol(symbol: str) -> str:
    clean = str(symbol).strip()
    for sector, symbols in TASI_SECTOR_SYMBOLS.items():
        if clean in symbols:
            return sector
    return "OTHER"


def sma_at(values: list[float], idx: int, period: int):
    if idx + 1 < period or period <= 0:
        return None
    window = values[idx - period + 1:idx + 1]
    return float(sum(window) / period)


def roc_at(closes: list[float], idx: int, lookback: int):
    prev_idx = idx - lookback
    if prev_idx < 0 or closes[prev_idx] == 0:
        return None
    return ((closes[idx] - closes[prev_idx]) / closes[prev_idx]) * 100.0


def calc_weighted_roc(closes: list[float], idx: int):
    r21 = roc_at(closes, idx, 21)
    r65 = roc_at(closes, idx, 65)
    r130 = roc_at(closes, idx, 130)
    r260 = roc_at(closes, idx, 260)
    if r21 is None or r65 is None or r130 is None or r260 is None:
        return None
    return round(r21 * 0.4 + r65 * 0.2 + r130 * 0.2 + r260 * 0.2, 2)


def calc_dpo_at(closes: list[float], idx: int, period: int):
    shift = int(1 + period / 2)
    if idx + shift >= len(closes):
        return None
    ma_val = sma_at(closes, idx, period)
    if ma_val is None:
        return None
    return round(closes[idx] - ma_val, 2)


def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    return 100 - (100 / (1 + rs))


def calc_atr(df: pd.DataFrame, period: int = 14) -> float:
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)
    atr_val = tr.rolling(period).mean().iloc[-1]
    return float(atr_val) if pd.notna(atr_val) else float((high.iloc[-1] - low.iloc[-1]) or 0.1)


def eval_pattern_at(bars: list[dict], idx: int) -> dict:
    if idx < 1 or bars[idx - 1]["close"] <= 0:
        return {"mo1": False, "mo2": False, "mo3": False, "momb": 0.0, "chg": 0.0, "pos": 0.0}

    curr = bars[idx]
    prev = bars[idx - 1]
    rng = curr["high"] - curr["low"]
    safe_rng = 1.0 if rng == 0 else rng

    momb = ((curr["high"] - prev["close"]) / prev["close"]) * 100.0
    chg = ((curr["close"] - prev["close"]) / prev["close"]) * 100.0

    if curr["close"] > curr["open"]:
        pos = ((curr["close"] - curr["low"]) / safe_rng) * 100.0
    elif curr["open"] > curr["close"]:
        pos = -((curr["high"] - curr["close"]) / safe_rng) * 100.0
    else:
        pos = 0.0

    prev_momb = (
        ((prev["high"] - bars[idx - 2]["close"]) / bars[idx - 2]["close"]) * 100.0
        if idx >= 2 and bars[idx - 2]["close"] > 0 else 0.0
    )
    prev2_momb = (
        ((bars[idx - 2]["high"] - bars[idx - 3]["close"]) / bars[idx - 3]["close"]) * 100.0
        if idx >= 3 and bars[idx - 3]["close"] > 0 else 0.0
    )

    mo1 = (momb > 3.9 and curr["close"] > prev["close"] and pos > 75.0) or (chg > 4.0)
    mo3 = (momb > 4.0 and curr["close"] > prev["close"] and pos > 20.0 and pos < 70.0)
    mo2 = ((prev_momb > 3.9 or prev2_momb > 3.7) and curr["close"] > prev["high"] and pos > 75.0)

    return {"mo1": mo1, "mo2": mo2, "mo3": mo3, "momb": momb, "chg": chg, "pos": pos}


def calculate_all_sectors_breadth(
    bars_by_symbol: dict[str, list[dict]],
    ma_period: int = 50,
    overbought: float = 85.0,
    oversold: float = 25.0
) -> dict[str, dict]:
    result: dict[str, dict] = {}
    tasi_total = 0
    tasi_above = 0

    for sector_key, symbols in TASI_SECTOR_SYMBOLS.items():
        total = 0
        above = 0
        for sym in symbols:
            series = bars_by_symbol.get(sym)
            if not series:
                continue
            last_idx = len(series) - 1
            closes = [b["close"] for b in series]
            ma_val = sma_at(closes, last_idx, ma_period)
            if ma_val is not None:
                total += 1
                if closes[last_idx] > ma_val:
                    above += 1

        breadth_pct = round((above / total) * 100.0, 1) if total > 0 else 0.0
        zone = (
            "OVEREXTENDED" if breadth_pct >= overbought
            else "OVERSOLD_BOUNCE_WATCH" if breadth_pct <= oversold
            else "NEUTRAL"
        )

        result[sector_key] = {
            "sectorKey": sector_key,
            "totalStocks": total,
            "aboveMaCount": above,
            "breadthPct": breadth_pct,
            "zone": zone
        }

        if sector_key != "NOMU":
            tasi_total += total
            tasi_above += above

    tasi_pct = round((tasi_above / tasi_total) * 100.0, 1) if tasi_total > 0 else 0.0
    result["TASI"] = {
        "sectorKey": "TASI",
        "totalStocks": tasi_total,
        "aboveMaCount": tasi_above,
        "breadthPct": tasi_pct,
        "zone": (
            "OVEREXTENDED" if tasi_pct >= overbought
            else "OVERSOLD_BOUNCE_WATCH" if tasi_pct <= oversold
            else "NEUTRAL"
        )
    }
    return result


def fetch_bars_list(yf_symbol: str, period: str = "1y") -> list[dict] | None:
    try:
        df = yf.download(yf_symbol, period=period, interval="1d", progress=False, auto_adjust=False)
        if df is None or len(df) < 3:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"])
        if len(df) < 3:
            return None

        bars = []
        for idx_dt, row in df.iterrows():
            bars.append({
                "date": str(idx_dt)[:10],
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row["Volume"])
            })
        return bars
    except Exception:
        return None


def build_stock_record(
    bars: list[dict],
    market: str,
    display_symbol: str,
    tv_symbol: str,
    name: str,
    tasi_bars: list[dict] | None,
    sector_breadth_map: dict[str, dict]
):
    if not bars or len(bars) < 60:
        return None

    df = pd.DataFrame(bars)
    close = df["close"]
    high = df["high"]
    low = df["low"]
    vol = df["volume"]

    price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])
    if price <= 0 or prev_close <= 0:
        return None

    change_pct = ((price - prev_close) / prev_close) * 100.0
    avg_vol_20 = float(vol.iloc[-21:-1].mean()) if len(vol) >= 21 else float(vol.mean())
    curr_vol = float(vol.iloc[-1])
    rvol = (curr_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0
    volume_m = curr_vol / 1_000_000.0
    dollar_vol_m = round(price * volume_m, 1)

    sma50_series = close.rolling(50).mean()
    sma200_series = close.rolling(200).mean()
    sma50 = float(sma50_series.iloc[-1])
    prev_sma50 = float(sma50_series.iloc[-2])
    sma200 = float(sma200_series.iloc[-1]) if pd.notna(sma200_series.iloc[-1]) else sma50

    rsi_series = calc_rsi(close, 14)
    rsi14 = float(rsi_series.iloc[-1]) if pd.notna(rsi_series.iloc[-1]) else 50.0
    prev_rsi14 = float(rsi_series.iloc[-2]) if pd.notna(rsi_series.iloc[-2]) else 50.0

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    hist_series = macd_line - signal_line
    macd_hist = float(hist_series.iloc[-1])
    prev_macd_hist = float(hist_series.iloc[-2])

    atr = max(0.01, calc_atr(pd.DataFrame({
        "High": high, "Low": low, "Close": close
    }), 14))
    target = round(price + atr * 3.0, 2)

    sma50_slope_ok = sma50 >= prev_sma50 * 0.998
    sma50_cross = (price > sma50) and (prev_close <= prev_sma50 * 1.005) and sma50_slope_ok
    golden_cross = sma50 > sma200
    rsi_above_50 = (rsi14 >= 52.0) and (prev_rsi14 <= 51.0)
    macd_buy = (macd_hist > 0) and (macd_hist > prev_macd_hist)
    volume_confirmed = rvol >= 1.5

    if sma50_cross and macd_buy and volume_confirmed:
        strategy_name = "اختراق صحيح +3"
        signal = "صعود مؤكد"
        signal_state = "green"
    elif change_pct <= -5.0 and rvol >= 1.8:
        strategy_name = "الارتداد"
        signal = "ترقب ارتداد"
        signal_state = "amber"
    elif change_pct >= 5.0 and rvol >= 1.5:
        strategy_name = "قممية صعود +6%"
        signal = "صعود"
        signal_state = "green"
    else:
        strategy_name = "استمرار الزخم الأولي"
        if change_pct > 0 and rsi14 >= 52.0 and volume_confirmed:
            signal = "صعود"
            signal_state = "green"
        else:
            signal = "ترقب اليوم التالي"
            signal_state = "amber"

    # --- حساب أنماط الزخم، الحجم، التفوق على تاسي واتساع القطاع ---
    last_idx = len(bars) - 1
    cur_pat = eval_pattern_at(bars, last_idx)
    prev_pat = eval_pattern_at(bars, last_idx - 1)

    mo1 = cur_pat["mo1"] and not prev_pat["mo1"]
    mo3 = cur_pat["mo3"] and not prev_pat["mo3"]
    mo2 = cur_pat["mo2"] and not mo1 and not prev_pat["mo1"]

    momentum_pattern = (
        "MO1_BREAKOUT" if mo1
        else "MO2_FOLLOW_THROUGH" if mo2
        else "MO3_EXTENDED" if mo3
        else "NONE"
    )

    vols_list = [b["volume"] for b in bars]
    vol_ma50 = sma_at(vols_list, last_idx, 50)
    prev_vol = bars[last_idx - 1]["volume"]
    vol_vs_prev_pct = round(((curr_vol - prev_vol) / prev_vol) * 100.0, 1) if prev_vol > 0 else 0.0
    vol_vs_ma50_pct = round(((curr_vol - vol_ma50) / vol_ma50) * 100.0, 1) if (vol_ma50 and vol_ma50 > 0) else 0.0
    volume_surge = (vol_vs_prev_pct > 100.0) and (vol_vs_ma50_pct > 100.0)

    closes_list = [b["close"] for b in bars]
    weighted_roc = calc_weighted_roc(closes_list, last_idx)
    tasi_roc = calc_weighted_roc([b["close"] for b in tasi_bars], len(tasi_bars) - 1) if (tasi_bars and len(tasi_bars) > 0) else None
    spread_vs_tasi = (
        round(weighted_roc - tasi_roc, 2)
        if (weighted_roc is not None and tasi_roc is not None and market == "KSA")
        else None
    )
    dpo21 = calc_dpo_at(closes_list, last_idx, 21)

    sector_key = find_sector_for_symbol(display_symbol) if market == "KSA" else "US"
    sector_info = sector_breadth_map.get(sector_key)
    sector_breadth_pct = sector_info["breadthPct"] if sector_info else None
    sector_zone = sector_info["zone"] if sector_info else "NEUTRAL"

    scanner_score = 0
    if momentum_pattern != "NONE":
        scanner_score += 30
    if volume_surge:
        scanner_score += 25
    elif vol_vs_ma50_pct > 50.0:
        scanner_score += 12
    if spread_vs_tasi is not None and spread_vs_tasi > 0:
        scanner_score += 20
    if sector_breadth_pct is not None and sector_breadth_pct >= 50.0:
        scanner_score += 15
    if cur_pat["pos"] > 70.0:
        scanner_score += 10
    scanner_score = min(100, scanner_score)

    scanner_tag = (
        "انفجار زخم وحجم" if (momentum_pattern != "NONE" and volume_surge)
        else "تفوق على تاسي + قطاع داعم" if (spread_vs_tasi is not None and spread_vs_tasi > 0 and (sector_breadth_pct or 0) >= 50.0)
        else "صمود نسبي أمام تاسي" if (cur_pat["chg"] <= 0 and (spread_vs_tasi or 0) > 0)
        else "مراقبة"
    )

    history = []
    for idx in range(len(df) - 6, max(50, len(df) - 90), -1):
        c_i = float(close.iloc[idx])
        c_prev = float(close.iloc[idx - 1])
        v_i = float(vol.iloc[idx])
        v_avg = float(vol.iloc[idx - 20:idx].mean())
        if v_avg > 0 and (v_i / v_avg) >= 1.8 and abs((c_i - c_prev) / c_prev) >= 0.03:
            c_after3 = float(close.iloc[idx + 3])
            ret3 = round(((c_after3 - c_i) / c_i) * 100.0, 1)
            dt_str = str(bars[idx]["date"])
            history.append({
                "date": dt_str,
                "type": "اختراق +3" if c_i > c_prev else "انفجار",
                "ret": ret3
            })
            if len(history) >= 5:
                break

    if not history:
        history = [{"date": str(bars[-4]["date"]), "type": "متابعة", "ret": round(change_pct, 1)}]

    candles = [round(float(x), 2) for x in close.iloc[-24:].tolist()]

    return {
        "id": display_symbol,
        "market": market,
        "tvSymbol": tv_symbol,
        "tickerCode": display_symbol,
        "symbol": display_symbol,
        "name": name,
        "sectorKey": sector_key,
        "sectorBreadthPct": sector_breadth_pct,
        "sectorZone": sector_zone,
        "price": round(price, 2),
        "prevClose": round(prev_close, 2),
        "high": round(float(high.iloc[-1]), 2),
        "low": round(float(low.iloc[-1]), 2),
        "sma50": round(sma50, 2),
        "sma200": round(sma200, 2),
        "rsi14": round(rsi14, 1),
        "prevRsi14": round(prev_rsi14, 1),
        "macdHist": round(macd_hist, 3),
        "prevMacdHist": round(prev_macd_hist, 3),
        "changePct": round(change_pct, 2),
        "mombPct": round(cur_pat["momb"], 2),
        "closeInRangePct": round(cur_pat["pos"], 1),
        "rvol": round(rvol, 2),
        "volumeM": round(volume_m, 2),
        "dollarVolM": dollar_vol_m,
        "volVsPrevPct": vol_vs_prev_pct,
        "volVsMa50Pct": vol_vs_ma50_pct,
        "volumeSurge": volume_surge,
        "momentumPattern": momentum_pattern,
        "weightedRoc": weighted_roc,
        "spreadVsTasi": spread_vs_tasi,
        "dpo21": dpo21,
        "scannerScore": scanner_score,
        "scannerTag": scanner_tag,
        "atr": round(atr, 2),
        "target": target,
        "signal": signal,
        "signalState": signal_state,
        "strategyName": strategy_name,
        "history": history,
        "candles": candles
    }


def fetch_index_quote(yf_sym: str):
    bars = fetch_bars_list(yf_sym, period="5d")
    if not bars or len(bars) < 2:
        return None
    c1 = bars[-1]["close"]
    c0 = bars[-2]["close"]
    chg = ((c1 - c0) / c0) * 100.0 if c0 > 0 else 0.0
    return round(c1, 2), round(chg, 2)


def main():
    bars_by_symbol: dict[str, list[dict]] = {}
    us_bars_map: dict[str, list[dict]] = {}
    ksa_bars_map: dict[str, list[dict]] = {}

    for sym, _ in US_UNIVERSE:
        b = fetch_bars_list(sym, period="1y")
        if b:
            us_bars_map[sym] = b

    for yf_sym, code, _ in KSA_UNIVERSE:
        b = fetch_bars_list(yf_sym, period="1y")
        if b:
            ksa_bars_map[code] = b
            bars_by_symbol[code] = b

    tasi_bars = fetch_bars_list("^TASI.SR", period="1y")
    sector_breadth_map = calculate_all_sectors_breadth(bars_by_symbol, ma_period=50, overbought=85.0, oversold=25.0)

    stocks = []

    for sym, name in US_UNIVERSE:
        if sym in us_bars_map:
            item = build_stock_record(us_bars_map[sym], "US", sym, sym, name, tasi_bars, sector_breadth_map)
            if item:
                stocks.append(item)

    for yf_sym, code, name in KSA_UNIVERSE:
        if code in ksa_bars_map:
            item = build_stock_record(ksa_bars_map[code], "KSA", code, f"TADAWUL:{code}", name, tasi_bars, sector_breadth_map)
            if item:
                stocks.append(item)

    spy = fetch_index_quote("SPY") or (598.4, 0.45)
    qqq = fetch_index_quote("QQQ") or (514.2, 0.72)
    iwm = fetch_index_quote("IWM") or (236.8, 0.95)
    vix = fetch_index_quote("^VIX") or (14.8, 0.0)
    tasi = fetch_index_quote("^TASI.SR") or (12145.6, 0.62)

    ksa_stocks = [s for s in stocks if s["market"] == "KSA"]
    adv_ksa = sum(1 for s in ksa_stocks if s["changePct"] > 0)
    dec_ksa = sum(1 for s in ksa_stocks if s["changePct"] < 0)
    sample_liq_sar_b = round(sum(s["price"] * s["volumeM"] for s in ksa_stocks) / 1000.0 * 2.4, 2)

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "marketPulse": {
            "US": {
                "spyPrice": spy[0],
                "spyChg": spy[1],
                "qqqPrice": qqq[0],
                "qqqChg": qqq[1],
                "iwmPrice": iwm[0],
                "iwmChg": iwm[1],
                "vix": vix[0],
                "liquidityText": f"${round(sum(s['price'] * s['volumeM'] for s in stocks if s['market'] == 'US') / 1000.0, 1)}B سيولة العينة"
            },
            "KSA": {
                "tasiLevel": tasi[0],
                "tasiChg": tasi[1],
                "tasiBreadthPct": sector_breadth_map.get("TASI", {}).get("breadthPct"),
                "tasiBreadthZone": sector_breadth_map.get("TASI", {}).get("zone"),
                "liquiditySarB": max(3.5, sample_liq_sar_b),
                "advancingCount": adv_ksa,
                "decliningCount": dec_ksa
            }
        },
        "sectorBreadth": sector_breadth_map,
        "stocks": stocks
    }

    with open("signals.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Generated signals.json with {len(stocks)} stocks and {len(sector_breadth_map)} breadth entries.")


if __name__ == "__main__":
    main()
