import json
import math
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

DPO_PERIODS = [144, 89, 55, 34, 21, 13, 8, 5]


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


def calc_weighted_roc_at(closes: list[float], idx: int):
    r21 = roc_at(closes, idx, 21)
    r65 = roc_at(closes, idx, 65)
    r130 = roc_at(closes, idx, 130)
    r260 = roc_at(closes, idx, 260)
    if r21 is None or r65 is None or r130 is None or r260 is None:
        return None
    return round(r21 * 0.4 + r65 * 0.2 + r130 * 0.2 + r260 * 0.2, 2)


def calc_movs_at(roc_series: list[float | None], idx: int):
    if idx < 25:
        return None
    periods_h = [21, 13, 8, 5, 3]
    vals = []
    for p in periods_h:
        start = max(0, idx - p + 1)
        window = [x for x in roc_series[start:idx + 1] if x is not None]
        if len(window) < p:
            return None
        vals.append(max(window))
    if idx < 29:
        return round(sum(vals) / len(vals), 2)
    prev_avgs = []
    for offset in range(5):
        sub_idx = idx - offset
        sub_vals = []
        for p in periods_h:
            st = max(0, sub_idx - p + 1)
            win = [x for x in roc_series[st:sub_idx + 1] if x is not None]
            if len(win) < p:
                return None
            sub_vals.append(max(win))
        prev_avgs.append(sum(sub_vals) / len(sub_vals))
    return round(sum(prev_avgs) / len(prev_avgs), 2)


def calc_dpo_sum_at(closes: list[float], idx: int) -> float:
    total = 0.0
    for period in DPO_PERIODS:
        shift = int(1 + period // 2)
        ref_idx = idx - shift
        if ref_idx >= period - 1:
            ma_val = sma_at(closes, ref_idx, period)
            if ma_val is not None and ma_val != 0:
                total += ((closes[idx] - ma_val) / ma_val) * 100.0
    return round(total, 2)


def calc_dpo_summation_metrics(closes: list[float], last_idx: int) -> dict:
    lookback = min(40, last_idx + 1)
    start_idx = last_idx - lookback + 1
    series = [calc_dpo_sum_at(closes, i) for i in range(start_idx, last_idx + 1)]
    curr_dpo = series[-1]
    prev_dpo = series[-2] if len(series) >= 2 else curr_dpo

    win21 = series[-21:] if len(series) >= 21 else series
    hh21 = max(win21)
    ll21 = min(win21)
    rng = max(0.01, hh21 - ll21)
    range_pos_pct = round(max(0.0, min(100.0, ((curr_dpo - ll21) / rng) * 100.0)), 1)

    near_high_70 = (curr_dpo >= hh21 * 0.70) and (curr_dpo > prev_dpo)
    near_high_90 = (curr_dpo >= hh21 * 0.90) and (curr_dpo > prev_dpo)
    mid_line = (hh21 + ll21) / 2.0
    above_mid = (curr_dpo > mid_line) and (curr_dpo > prev_dpo)
    bounce_from_low = (range_pos_pct <= 35.0) and (curr_dpo > prev_dpo)

    return {
        "dpoSum": curr_dpo,
        "dpoPrev": prev_dpo,
        "dpoHh21": round(hh21, 2),
        "dpoLl21": round(ll21, 2),
        "dpoRangePosPct": range_pos_pct,
        "dpoNearHigh70": near_high_70,
        "dpoNearHigh90": near_high_90,
        "dpoAboveMid": above_mid,
        "dpoBounceFromLow": bounce_from_low,
        "dpoSeries": [round(x, 2) for x in series[-24:]]
    }


def evaluate_visual_momentum_rules(
    bars: list[dict],
    idx: int,
    atr: float,
    rvol: float,
    sma50: float,
    ema10: float,
    dpo_range_pos_pct: float
) -> dict:
    curr = bars[idx]
    prev = bars[idx - 1]
    prev2 = bars[idx - 2] if idx >= 2 else prev

    start_adr = max(0, idx - 13)
    adr_vals = []
    for i in range(start_adr, idx + 1):
        c_bar = bars[i]
        if c_bar["close"] > 0:
            adr_vals.append(((c_bar["high"] - c_bar["low"]) / c_bar["close"]) * 100.0)
    adr_pct = round(sum(adr_vals) / len(adr_vals), 2) if adr_vals else 2.0

    curr_range_pct = ((curr["high"] - curr["low"]) / curr["close"]) * 100.0 if curr["close"] > 0 else 0.0
    rng = max(0.0001, curr["high"] - curr["low"])
    close_upper_pct = ((curr["close"] - curr["low"]) / rng) * 100.0

    adr_expansion = (curr_range_pct >= adr_pct * 1.15) and (close_upper_pct >= 70.0)
    breakout_valid = bool(
        (curr["close"] > prev["high"])
        and adr_expansion
        and (rvol >= 1.3)
    )

    follow_through_ok = bool(
        (curr["close"] > prev["high"] and prev["close"] > prev2["high"])
        or (curr["close"] > prev["close"] and close_upper_pct >= 75.0 and rvol >= 1.5)
    )

    prev_was_down = prev["close"] < prev2["close"]
    curr_is_down = curr["close"] < prev["close"]
    single_pullback_ok = bool(
        curr_is_down
        and (not prev_was_down)
        and (curr["low"] >= prev["low"] * 0.985)
    )

    win5 = bars[max(0, idx - 4):idx + 1]
    max5 = max(b["high"] for b in win5)
    min5 = min(b["low"] for b in win5)
    mid5 = (max5 + min5) / 2.0 if (max5 + min5) > 0 else 1.0
    sideways_tight = (((max5 - min5) / mid5) * 100.0) <= max(3.5, adr_pct * 1.4)

    # انضغاط سابق قبل الشمعة الحالية
    prev_win5 = bars[max(0, idx - 5):idx]
    if len(prev_win5) >= 3:
        p_max5 = max(b["high"] for b in prev_win5)
        p_min5 = min(b["low"] for b in prev_win5)
        p_span_pct = ((p_max5 - p_min5) / p_min5) * 100.0 if p_min5 > 0 else 0.0
        was_contracted = p_span_pct <= max(3.8, adr_pct * 1.6)
    else:
        was_contracted = False

    closes = [b["close"] for b in bars]
    vols = [b["volume"] for b in bars]

    sw_3_7 = roc_at(closes, idx, 5)
    sw_15 = roc_at(closes, idx, 15)
    vol_ma50 = sma_at(vols, idx, 50)
    vol_ma20 = sma_at(vols, idx, 20)

    impulse_3_7_ok = bool(sw_3_7 is not None and sw_3_7 > 12.0 and (vol_ma50 is None or curr["volume"] > vol_ma50))
    impulse_15_ok = bool(sw_15 is not None and sw_15 > 20.0 and (vol_ma50 is None or curr["volume"] > vol_ma50))
    prev_high_break_vol = bool(
        idx >= 2
        and curr["close"] > max(b["high"] for b in bars[max(0, idx - 5):idx])
        and prev["volume"] > 0
        and curr["volume"] > prev["volume"] * 1.2
    )
    impulse_wave_ok = impulse_3_7_ok or impulse_15_ok or prev_high_break_vol

    v0, v1, v2 = bars[idx - 2]["volume"], bars[idx - 1]["volume"], curr["volume"]
    if vol_ma20 and vol_ma20 > 0 and curr["volume"] >= vol_ma20 * 1.8 and curr["volume"] > v1 * 1.3:
        volume_behavior = "VOLUME_SPURT"
    elif v2 > v1 and v1 > v0:
        volume_behavior = "VOLUME_BUILDUP"
    elif v2 < v1 and v1 < v0:
        volume_behavior = "VOLUME_DRIES_UP"
    else:
        volume_behavior = "NORMAL_VOLUME"

    ref5_close = closes[max(0, idx - 5)]
    move5_pct = ((curr["close"] - ref5_close) / ref5_close) * 100.0 if ref5_close > 0 else 0.0
    norm_scale = max(1.0, adr_pct * 2.2)
    slope_ratio = max(-1.5, min(2.5, move5_pct / norm_scale))
    ascent_angle_deg = round(math.degrees(math.atan(slope_ratio)), 1)
    steep_ascent_ok = bool(ascent_angle_deg >= 60.0 and curr["close"] > prev["close"])

    up_days_5 = sum(
        1 for i in range(max(1, idx - 4), idx + 1)
        if bars[i]["close"] > bars[i - 1]["close"]
    )
    up_ratio_5 = up_days_5 / 5.0
    initial_momentum_ok = bool(
        up_ratio_5 >= 0.80
        and (vol_ma50 is None or curr["volume"] > vol_ma50)
        and (steep_ascent_ok or impulse_wave_ok or curr["close"] > prev["close"])
    )

    no_supply_test_ok = bool(
        curr_is_down
        and (vol_ma20 is not None and vol_ma20 > 0 and curr["volume"] < vol_ma20 * 0.85)
        and (curr["low"] >= min(b["low"] for b in bars[max(0, idx - 3):idx]))
    )

    # --- طبقة التمدد (Expansion) ---
    safe_atr = max(0.01, atr)
    exp_atr_mult = round((curr["close"] - ema10) / safe_atr, 2) if ema10 > 0 else 0.0
    exp_pct_ema = round(((curr["close"] - ema10) / ema10) * 100.0, 2) if ema10 > 0 else 0.0
    dist_from_sma50_pct = round(((curr["close"] - sma50) / sma50) * 100.0, 2) if sma50 > 0 else 0.0
    sw5_span_pct = ((max5 - min5) / min5) * 100.0 if min5 > 0 else 0.0
    adr_extension_ratio = round(sw5_span_pct / max(0.5, adr_pct), 2)

    over_expansion = bool(
        exp_atr_mult >= 2.8
        or dist_from_sma50_pct >= 14.0
        or (dpo_range_pos_pct >= 92.0 and exp_atr_mult >= 2.2)
    )
    early_expansion = bool(
        (not over_expansion)
        and curr["close"] > prev["high"]
        and curr_range_pct >= adr_pct * 1.15
        and close_upper_pct >= 70.0
        and (rvol >= 1.3 or volume_behavior in ("VOLUME_BUILDUP", "VOLUME_SPURT"))
        and exp_atr_mult > 0.35
    )
    active_expansion = bool(
        (not over_expansion)
        and (not early_expansion)
        and curr["close"] > prev["close"]
        and exp_atr_mult > 1.2
    )

    if over_expansion:
        expansion_stage = "OVER_EXPANSION"
    elif early_expansion:
        expansion_stage = "EARLY_EXPANSION"
    elif active_expansion:
        expansion_stage = "ACTIVE_EXPANSION"
    elif was_contracted or sideways_tight:
        expansion_stage = "CONTRACTION_WATCH"
    else:
        expansion_stage = "NORMAL_FLOW"

    is_overextended = bool(over_expansion or adr_extension_ratio >= 2.6)

    if breakout_valid or follow_through_ok or impulse_wave_ok or initial_momentum_ok:
        momentum_phase = "EXTENDED_EXPANSION" if over_expansion else "BREAKOUT_EXPANSION"
    elif single_pullback_ok or no_supply_test_ok:
        momentum_phase = "PULLBACK_CONTINUATION"
    elif sideways_tight and rvol >= 1.2:
        momentum_phase = "PRE_BREAKOUT_ACCUMULATION"
    else:
        momentum_phase = "STANDARD_FLOW"

    return {
        "adrPct": adr_pct,
        "currRangePct": round(curr_range_pct, 2),
        "closeUpperPct": round(close_upper_pct, 1),
        "breakoutValid": breakout_valid,
        "followThroughOk": follow_through_ok,
        "singlePullbackOk": single_pullback_ok,
        "sidewaysTight": sideways_tight,
        "wasContracted": was_contracted,
        "impulseWaveOk": impulse_wave_ok,
        "volumeBehavior": volume_behavior,
        "ascentAngleDeg": ascent_angle_deg,
        "steepAscentOk": steep_ascent_ok,
        "initialMomentumOk": initial_momentum_ok,
        "noSupplyTestOk": no_supply_test_ok,
        "expAtrMult": exp_atr_mult,
        "expPctEma": exp_pct_ema,
        "distFromSma50Pct": dist_from_sma50_pct,
        "adrExtensionRatio": adr_extension_ratio,
        "expansionStage": expansion_stage,
        "earlyExpansion": early_expansion,
        "activeExpansion": active_expansion,
        "overExpansion": over_expansion,
        "isOverextended": is_overextended,
        "momentumPhase": momentum_phase
    }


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


def fetch_bars_list(yf_symbol: str, period: str = "14mo") -> list[dict] | None:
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
    tasi_roc_series: list[float | None] | None,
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

    ema10 = float(close.ewm(span=10, adjust=False).mean().iloc[-1])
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
    volume_confirmed = rvol >= 1.5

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
    weighted_roc = calc_weighted_roc_at(closes_list, last_idx)

    tasi_roc_val = None
    if tasi_bars and tasi_roc_series and len(tasi_bars) == len(tasi_roc_series):
        curr_date = bars[last_idx]["date"]
        matched_idx = None
        for i in range(len(tasi_bars) - 1, -1, -1):
            if tasi_bars[i]["date"] == curr_date and tasi_roc_series[i] is not None:
                matched_idx = i
                break
        if matched_idx is not None:
            tasi_roc_val = tasi_roc_series[matched_idx]
        else:
            for i in range(len(tasi_roc_series) - 1, -1, -1):
                if tasi_roc_series[i] is not None:
                    tasi_roc_val = tasi_roc_series[i]
                    break

    movs_val = None
    if market == "KSA" and tasi_roc_series:
        valid_tasi_roc = [x for x in tasi_roc_series if x is not None]
        if len(valid_tasi_roc) >= 26:
            movs_val = calc_movs_at(valid_tasi_roc, len(valid_tasi_roc) - 1)

    spread_vs_tasi = (
        round(weighted_roc - tasi_roc_val, 2)
        if (weighted_roc is not None and tasi_roc_val is not None and market == "KSA")
        else None
    )

    above_movs_both = bool(
        weighted_roc is not None
        and tasi_roc_val is not None
        and movs_val is not None
        and weighted_roc > movs_val
        and tasi_roc_val > movs_val
    )

    dpo_metrics = calc_dpo_summation_metrics(closes_list, last_idx)
    vis_rules = evaluate_visual_momentum_rules(
        bars, last_idx, atr, rvol, sma50, ema10, dpo_metrics["dpoRangePosPct"]
    )

    sector_key = find_sector_for_symbol(display_symbol) if market == "KSA" else "US"
    sector_info = sector_breadth_map.get(sector_key)
    sector_breadth_pct = sector_info["breadthPct"] if sector_info else None
    sector_zone = sector_info["zone"] if sector_info else "NEUTRAL"

    is_leader_momentum = bool(
        (
            momentum_pattern in ("MO1_BREAKOUT", "MO2_FOLLOW_THROUGH")
            or vis_rules["breakoutValid"]
            or vis_rules["followThroughOk"]
            or vis_rules["impulseWaveOk"]
            or vis_rules["steepAscentOk"]
            or vis_rules["initialMomentumOk"]
            or vis_rules["earlyExpansion"]
        )
        and (rvol >= 1.3 or volume_surge or vis_rules["volumeBehavior"] in ("VOLUME_BUILDUP", "VOLUME_SPURT"))
        and (spread_vs_tasi is None or spread_vs_tasi >= 0)
    )
    is_early_bounce = bool(
        (
            dpo_metrics["dpoBounceFromLow"]
            or vis_rules["singlePullbackOk"]
            or vis_rules["noSupplyTestOk"]
            or (change_pct <= -4.0 and rvol >= 1.5)
        )
        and ((spread_vs_tasi is not None and spread_vs_tasi > 0) or rsi14 >= 42.0)
    )

    if is_leader_momentum:
        turki_strategy_type = "زخم قيادي (Leader)"
        strategy_name = "اختراق صحيح +3"
        signal = "صعود مؤكد"
        signal_state = "green"
    elif is_early_bounce:
        turki_strategy_type = "ارتداد مبكر (Bounce)"
        strategy_name = "الارتداد"
        signal = "ترقب ارتداد"
        signal_state = "amber"
    elif change_pct >= 5.0 and rvol >= 1.5:
        turki_strategy_type = "زخم سعري (Momentum)"
        strategy_name = "قممية صعود +6%"
        signal = "صعود"
        signal_state = "green"
    else:
        turki_strategy_type = "متابعة وانتقائية (Watch)"
        strategy_name = "استمرار الزخم الأولي"
        if change_pct > 0 and rsi14 >= 52.0 and volume_confirmed:
            signal = "صعود"
            signal_state = "green"
        else:
            signal = "ترقب اليوم التالي"
            signal_state = "amber"

    scanner_score = 0
    if momentum_pattern != "NONE" or vis_rules["breakoutValid"] or vis_rules["impulseWaveOk"] or vis_rules["initialMomentumOk"]:
        scanner_score += 20
    if vis_rules["earlyExpansion"]:
        scanner_score += 10
    if volume_surge or vis_rules["volumeBehavior"] == "VOLUME_SPURT":
        scanner_score += 18
    elif rvol >= 1.5 or vol_vs_ma50_pct > 50.0 or vis_rules["volumeBehavior"] == "VOLUME_BUILDUP":
        scanner_score += 12
    if spread_vs_tasi is not None and spread_vs_tasi > 0:
        scanner_score += 15
    if above_movs_both:
        scanner_score += 8
    if sector_breadth_pct is not None and sector_breadth_pct >= 50.0:
        scanner_score += 10
    if dpo_metrics["dpoNearHigh70"] or dpo_metrics["dpoBounceFromLow"] or vis_rules["singlePullbackOk"] or vis_rules["noSupplyTestOk"]:
        scanner_score += 10
    if vis_rules["steepAscentOk"] or vis_rules["closeUpperPct"] >= 70.0:
        scanner_score += 12
    if vis_rules["overExpansion"] and not vis_rules["singlePullbackOk"] and not vis_rules["noSupplyTestOk"]:
        scanner_score = max(0, scanner_score - 12)
    scanner_score = min(100, scanner_score)

    turki_grade = (
        "A+" if scanner_score >= 80
        else "A" if scanner_score >= 65
        else "B" if scanner_score >= 45
        else "C"
    )

    scanner_tag = (
        "ذروة تمدد — جني أرباح / لا تطارد" if vis_rules["overExpansion"]
        else "بداية تمدد من انضغاط" if (vis_rules["earlyExpansion"] and vis_rules["wasContracted"])
        else "بداية تمدد وزخم" if vis_rules["earlyExpansion"]
        else "انفجار زخم وحجم" if (momentum_pattern != "NONE" and volume_surge)
        else "زخم أولي وزاوية حادة" if (vis_rules["initialMomentumOk"] and vis_rules["steepAscentOk"])
        else "موجة دفع وزاوية حادة" if (vis_rules["impulseWaveOk"] and vis_rules["steepAscentOk"])
        else "اختراق ADR واستمرارية" if (vis_rules["breakoutValid"] or vis_rules["followThroughOk"])
        else "تفوق على تاسي + قطاع داعم" if (spread_vs_tasi is not None and spread_vs_tasi > 0 and (sector_breadth_pct or 0) >= 50.0)
        else "اختبار غياب العرض" if vis_rules["noSupplyTestOk"]
        else "تراجع فردي داعم" if vis_rules["singlePullbackOk"]
        else "انضغاط وتجميع" if vis_rules["expansionStage"] == "CONTRACTION_WATCH"
        else "ارتداد نسبي داعم" if is_early_bounce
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
    volumes_24 = [round(float(x) / 1_000_000.0, 2) for x in vol.iloc[-24:].tolist()]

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
        "ema10": round(ema10, 2),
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
        "tasiWeightedRoc": tasi_roc_val,
        "movsBenchmark": movs_val,
        "aboveMovsBoth": above_movs_both,
        "spreadVsTasi": spread_vs_tasi,
        "dpoSum": dpo_metrics["dpoSum"],
        "dpoRangePosPct": dpo_metrics["dpoRangePosPct"],
        "dpoNearHigh70": dpo_metrics["dpoNearHigh70"],
        "dpoNearHigh90": dpo_metrics["dpoNearHigh90"],
        "dpoAboveMid": dpo_metrics["dpoAboveMid"],
        "dpoBounceFromLow": dpo_metrics["dpoBounceFromLow"],
        "dpoSeries": dpo_metrics["dpoSeries"],
        "adrPct": vis_rules["adrPct"],
        "currRangePct": vis_rules["currRangePct"],
        "closeUpperPct": vis_rules["closeUpperPct"],
        "breakoutValid": vis_rules["breakoutValid"],
        "followThroughOk": vis_rules["followThroughOk"],
        "singlePullbackOk": vis_rules["singlePullbackOk"],
        "sidewaysTight": vis_rules["sidewaysTight"],
        "wasContracted": vis_rules["wasContracted"],
        "impulseWaveOk": vis_rules["impulseWaveOk"],
        "volumeBehavior": vis_rules["volumeBehavior"],
        "ascentAngleDeg": vis_rules["ascentAngleDeg"],
        "steepAscentOk": vis_rules["steepAscentOk"],
        "initialMomentumOk": vis_rules["initialMomentumOk"],
        "noSupplyTestOk": vis_rules["noSupplyTestOk"],
        "expAtrMult": vis_rules["expAtrMult"],
        "expPctEma": vis_rules["expPctEma"],
        "distFromSma50Pct": vis_rules["distFromSma50Pct"],
        "adrExtensionRatio": vis_rules["adrExtensionRatio"],
        "expansionStage": vis_rules["expansionStage"],
        "earlyExpansion": vis_rules["earlyExpansion"],
        "activeExpansion": vis_rules["activeExpansion"],
        "overExpansion": vis_rules["overExpansion"],
        "isOverextended": vis_rules["isOverextended"],
        "momentumPhase": vis_rules["momentumPhase"],
        "turkiStrategyType": turki_strategy_type,
        "turkiGrade": turki_grade,
        "scannerScore": scanner_score,
        "scannerTag": scanner_tag,
        "atr": round(atr, 2),
        "target": target,
        "signal": signal,
        "signalState": signal_state,
        "strategyName": strategy_name,
        "history": history,
        "candles": candles,
        "volumes24": volumes_24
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
        b = fetch_bars_list(sym, period="14mo")
        if b:
            us_bars_map[sym] = b

    for yf_sym, code, _ in KSA_UNIVERSE:
        b = fetch_bars_list(yf_sym, period="14mo")
        if b:
            ksa_bars_map[code] = b
            bars_by_symbol[code] = b

    tasi_bars = fetch_bars_list("^TASI.SR", period="14mo")
    tasi_roc_series = None
    if tasi_bars and len(tasi_bars) > 0:
        tasi_closes = [b["close"] for b in tasi_bars]
        tasi_roc_series = [calc_weighted_roc_at(tasi_closes, i) for i in range(len(tasi_closes))]

    sector_breadth_map = calculate_all_sectors_breadth(bars_by_symbol, ma_period=50, overbought=85.0, oversold=25.0)

    stocks = []

    for sym, name in US_UNIVERSE:
        if sym in us_bars_map:
            item = build_stock_record(
                us_bars_map[sym], "US", sym, sym, name,
                tasi_bars, tasi_roc_series, sector_breadth_map
            )
            if item:
                stocks.append(item)

    for yf_sym, code, name in KSA_UNIVERSE:
        if code in ksa_bars_map:
            item = build_stock_record(
                ksa_bars_map[code], "KSA", code, f"TADAWUL:{code}", name,
                tasi_bars, tasi_roc_series, sector_breadth_map
            )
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
        "strategyMeta": {
            "name": "TURKI_STRATEGY",
            "dpoPeriods": DPO_PERIODS,
            "rocWeights": {"21": 0.4, "65": 0.2, "130": 0.2, "260": 0.2}
        },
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
