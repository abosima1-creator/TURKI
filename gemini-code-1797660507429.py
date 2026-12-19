def evaluate_swing_signal(
    daily_df: pd.DataFrame,
    market: str,
    rel_strength_21d: float = 0.0,
    weekly_df: pd.DataFrame | None = None,
) -> dict:
    """
    تقييم صفقة سوينغ (يومي/أسبوعي): انضغاط + اختراق قمة تجميع + قوة نسبية + ATR.
    """
    if daily_df is None or len(daily_df) < 60:
        return {"swing_ready": False, "reason": "بيانات يومية غير كافية"}

    high = daily_df["High"]
    low = daily_df["Low"]
    close = daily_df["Close"]
    vol = daily_df["Volume"]

    price = float(close.iloc[-1])
    ema20 = float(close.ewm(span=20, adjust=False).mean().iloc[-1])
    ema50 = float(close.ewm(span=50, adjust=False).mean().iloc[-1])
    ma200 = float(close.rolling(min(200, len(close))).mean().iloc[-1])

    # ATR(14)
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low).abs(),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr_series = tr.ewm(alpha=1.0 / 14, adjust=False, min_periods=14).mean().bfill()
    atr14 = float(atr_series.iloc[-1])
    atr_avg_20 = float(atr_series.iloc[-20:].mean()) if len(atr_series) >= 20 else atr14

    # نطاق التجميع السابق (آخر 20 شمعة باستثناء اليوم)
    base_high = float(high.iloc[-21:-1].max())
    base_low = float(low.iloc[-21:-1].min())
    base_range_pct = ((base_high - base_low) / max(base_low, 1e-9)) * 100.0

    # RVOL اليومي
    vol_avg_20 = float(vol.iloc[-21:-1].mean()) if len(vol) >= 21 else float(vol.mean())
    rvol_daily = float(vol.iloc[-1]) / max(vol_avg_20, 1e-9)

    candle_range = max(float(high.iloc[-1] - low.iloc[-1]), 1e-9)
    close_strength = float((price - low.iloc[-1]) / candle_range)

    # فلتر أسبوعي اختياري
    weekly_ok = True
    if weekly_df is not None and len(weekly_df) >= 10:
        w_close = weekly_df["Close"]
        w_ema10 = float(w_close.ewm(span=10, adjust=False).mean().iloc[-1])
        weekly_ok = bool(float(w_close.iloc[-1]) >= w_ema10 * 0.98)

    # شروط التوافق
    trend_ok = price >= ema50 and ema20 >= ema50 * 0.98 and price >= ma200 * 0.95
    not_extended = (price - ema20) <= 3.5 * max(atr14, 1e-9)
    contraction_ok = (atr14 <= atr_avg_20 * 1.15) and (base_range_pct <= 38.0)
    breakout_ok = price > base_high and close_strength >= 0.60
    volume_ok = rvol_daily >= 1.35
    rs_ok = rel_strength_21d >= 0.0

    score = (
        (25 if trend_ok else 0)
        + (20 if breakout_ok else 0)
        + (15 if contraction_ok else 0)
        + (15 if volume_ok else 0)
        + (15 if rs_ok and weekly_ok else 0)
        + (10 if not_extended else 0)
    )

    # إدارة الصفقة (Swing Risk Plan)
    stop_loss = round(max(0.0001, min(base_low, price - 1.75 * atr14)), 4)
    risk = max(price - stop_loss, price * 0.025)
    target_1 = round(price + risk * 1.5, 4)
    target_2 = round(price + risk * 3.0, 4)
    rr_t2 = round((target_2 - price) / risk, 2)

    return {
        "swing_ready": bool(
            trend_ok and breakout_ok and volume_ok and not_extended and weekly_ok and rr_t2 >= 2.0
        ),
        "swing_score": score,
        "market": market,
        "base_high": round(base_high, 4),
        "base_low": round(base_low, 4),
        "base_range_pct": round(base_range_pct, 2),
        "rvol_daily": round(rvol_daily, 2),
        "atr14": round(atr14, 4),
        "plan": {
            "entry": round(price, 4),
            "stop": stop_loss,
            "target_1": target_1,
            "target_2": target_2,
            "rr_to_t2": rr_t2,
        },
        "tags": {
            "trend_ok": trend_ok,
            "contraction_ok": contraction_ok,
            "breakout_ok": breakout_ok,
            "volume_ok": volume_ok,
            "rs_ok": rs_ok,
            "weekly_ok": weekly_ok,
            "not_extended": not_extended,
        },
    }