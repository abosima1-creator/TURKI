import json
from datetime import datetime, timezone
import yfinance as yf
import pandas as pd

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


def analyze_ticker(yf_symbol: str, market: str, display_symbol: str, tv_symbol: str, name: str):
    try:
        df = yf.download(yf_symbol, period="1y", interval="1d", progress=False, auto_adjust=False)
        if df is None or len(df) < 60:
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.dropna(subset=["Close", "High", "Low", "Volume"])
        if len(df) < 60:
            return None

        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        vol = df["Volume"]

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

        atr = max(0.01, calc_atr(df, 14))
        target = round(price + atr * 3.0, 2)

        # شروط محسّنة لتقليل الاختراقات الضعيفة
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

        history = []
        for idx in range(len(df) - 6, max(50, len(df) - 90), -1):
            c_i = float(close.iloc[idx])
            c_prev = float(close.iloc[idx - 1])
            v_i = float(vol.iloc[idx])
            v_avg = float(vol.iloc[idx - 20:idx].mean())
            if v_avg > 0 and (v_i / v_avg) >= 1.8 and abs((c_i - c_prev) / c_prev) >= 0.03:
                c_after3 = float(close.iloc[idx + 3])
                ret3 = round(((c_after3 - c_i) / c_i) * 100.0, 1)
                dt_str = str(df.index[idx])[:10]
                history.append({
                    "date": dt_str,
                    "type": "اختراق +3" if c_i > c_prev else "انفجار",
                    "ret": ret3
                })
                if len(history) >= 5:
                    break

        if not history:
            history = [{"date": str(df.index[-4])[:10], "type": "متابعة", "ret": round(change_pct, 1)}]

        candles = [round(float(x), 2) for x in close.iloc[-24:].tolist()]

        return {
            "id": display_symbol,
            "market": market,
            "tvSymbol": tv_symbol,
            "tickerCode": display_symbol,
            "symbol": display_symbol,
            "name": name,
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
            "rvol": round(rvol, 2),
            "volumeM": round(volume_m, 2),
            "dollarVolM": dollar_vol_m,
            "atr": round(atr, 2),
            "target": target,
            "signal": signal,
            "signalState": signal_state,
            "strategyName": strategy_name,
            "history": history,
            "candles": candles
        }
    except Exception:
        return None


def fetch_index_quote(yf_sym: str):
    try:
        df = yf.download(yf_sym, period="5d", interval="1d", progress=False, auto_adjust=False)
        if df is None or len(df) < 2:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        c1 = float(df["Close"].iloc[-1])
        c0 = float(df["Close"].iloc[-2])
        chg = ((c1 - c0) / c0) * 100.0 if c0 > 0 else 0.0
        return round(c1, 2), round(chg, 2)
    except Exception:
        return None


def main():
    stocks = []

    for sym, name in US_UNIVERSE:
        item = analyze_ticker(sym, "US", sym, sym, name)
        if item:
            stocks.append(item)

    for yf_sym, code, name in KSA_UNIVERSE:
        item = analyze_ticker(yf_sym, "KSA", code, f"TADAWUL:{code}", name)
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
                "liquiditySarB": max(3.5, sample_liq_sar_b),
                "advancingCount": adv_ksa,
                "decliningCount": dec_ksa
            }
        },
        "stocks": stocks
    }

    with open("signals.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Generated signals.json with {len(stocks)} stocks.")


if __name__ == "__main__":
    main()
