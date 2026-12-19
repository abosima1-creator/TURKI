def evaluate_intraday_signal(
    intraday_df: pd.DataFrame,
    market: str,
    rvol_intraday: float,
    ema_fast_period: int = 9,
    ema_slow_period: int = 21,
) -> dict:
    """
    تقييم صفقة مضاربة لحظية باستخدام VWAP + Opening Range + EMA + RVOL.
    يفترض أن intraday_df يحتوي على بيانات الجلسة الحالية (فريم 5m أو 15m).
    """
    if intraday_df is None or len(intraday_df) < 12:
        return {"intraday_ready": False, "reason": "بيانات لحظية غير كافية"}

    high = intraday_df["High"]
    low = intraday_df["Low"]
    close = intraday_df["Close"]
    vol = intraday_df["Volume"]

    # حساب VWAP الجلسة
    typical_price = (high + low + close) / 3.0
    cum_vol = vol.cumsum().replace(0, 1e-9)
    vwap_series = (typical_price * vol).cumsum() / cum_vol
    vwap_now = float(vwap_series.iloc[-1])

    # نطاق الافتتاح (أول 3 شموع لـ 5m = 15 دقيقة، أو أول شمعتين لـ 15m)
    or_window = intraday_df.iloc[:3]
    or_high = float(or_window["High"].max())
    or_low = float(or_window["Low"].min())

    # المتوسطات الأسية اللحظية
    ema_fast = float(close.ewm(span=ema_fast_period, adjust=False).mean().iloc[-1])
    ema_slow = float(close.ewm(span=ema_slow_period, adjust=False).mean().iloc[-1])

    price = float(close.iloc[-1])
    candle_range = max(float(high.iloc[-1] - low.iloc[-1]), 1e-9)
    close_strength = float((price - low.iloc[-1]) / candle_range)

    # شروط التوافق اللحظي
    above_vwap = price > vwap_now
    or_breakout = price > or_high
    ema_bull = ema_fast >= ema_slow
    strong_close = close_strength >= 0.65
    valid_rvol = rvol_intraday >= 1.5

    # حساب نقاط الجودة اللحظية (من 100)
    score = 0
    score += 25 if above_vwap else 0
    score += 25 if or_breakout else 0
    score += 20 if ema_bull else 0
    score += 15 if valid_rvol else 0
    score += 15 if strong_close else 0

    # إدارة الصفقة اللحظية
    stop_loss = round(max(0.0001, min(vwap_now, or_high) * 0.995), 4)
    risk = max(price - stop_loss, price * 0.008)
    target_1 = round(price + risk * 1.5, 4)
    target_2 = round(price + risk * 2.5, 4)

    return {
        "intraday_ready": bool(above_vwap and or_breakout and ema_bull and valid_rvol),
        "intraday_score": score,
        "vwap": round(vwap_now, 4),
        "or_high": round(or_high, 4),
        "or_low": round(or_low, 4),
        "close_strength": round(close_strength, 2),
        "plan": {
            "entry": round(price, 4),
            "stop": stop_loss,
            "target_1": target_1,
            "target_2": target_2,
        },
        "tags": {
            "above_vwap": above_vwap,
            "or_breakout": or_breakout,
            "ema_bull": ema_bull,
            "strong_close": strong_close,
            "valid_rvol": valid_rvol,
        },
    }