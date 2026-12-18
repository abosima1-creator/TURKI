def _compute_atr_series(ohlcv: pd.DataFrame, period: int = 14) -> pd.Series:
    high = ohlcv["High"]
    low = ohlcv["Low"]
    close = ohlcv["Close"]
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low).abs(),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean().bfill()


def _compute_quality_and_risk(
    ohlcv: pd.DataFrame,
    market: str,
    rel_strength: float,
    rvol: float,
    close_strength: float,
    gann_score: float,
    liq_high: float,
    liq_low: float,
) -> Dict[str, Any]:
    close = ohlcv["Close"]
    vol = ohlcv["Volume"]
    price = _safe_float(close.iloc[-1], 0.0)
    atr14 = _safe_float(_compute_atr_series(ohlcv, 14).iloc[-1], price * 0.02)

    dollar_vol = price * _safe_float(vol.iloc[-20:].mean(), 0.0)
    min_dollar_vol = 5_000_000.0 if market == "US" else 1_500_000.0
    min_price = 5.0 if market == "US" else 1.0

    # كشف فخ الضخ/التخفيف المتطرف
    roc260 = ((price - _safe_float(close.iloc[0], price)) / max(_safe_float(close.iloc[0], price), 1e-9)) * 100.0
    is_toxic_spike = bool(price < min_price or dollar_vol < min_dollar_vol or (roc260 < -75.0 and rvol > 8.0))

    stop_loss = round(max(0.0001, min(liq_low * 0.995, price - 1.5 * atr14)), 4)
    risk = max(price - stop_loss, price * 0.015)
    target_1 = round(price + risk * 1.5, 4)
    target_2 = round(max(liq_high, price + risk * 2.5), 4)
    rr_ratio = round((target_2 - price) / risk, 2)

    quality_score = (
        (0.30 if not is_toxic_spike else -0.40)
        + min(0.25, max(0.0, (rel_strength + 10.0) / 80.0))
        + min(0.20, max(0.0, (rvol - 0.8) / 4.0))
        + (0.15 if close_strength >= 0.65 else 0.0)
        + (gann_score / 100.0) * 0.25
    )
    quality_score = round(min(100.0, max(0.0, quality_score * 100.0)), 1)

    return {
        "quality_score": quality_score,
        "is_toxic_spike": is_toxic_spike,
        "dollar_vol_20d": round(dollar_vol, 0),
        "atr14": round(atr14, 4),
        "risk_plan": {
            "entry": round(price, 4),
            "stop": stop_loss,
            "target_1": target_1,
            "target_2": target_2,
            "rr_to_t2": rr_ratio,
            "valid_rr": bool(rr_ratio >= 2.0 and target_2 > price > stop_loss),
        },
    }