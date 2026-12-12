import json
from datetime import datetime, timezone
import yfinance as yf

WATCHLIST = [
    # --- السوق السعودي (KSA) ---
    {"id": "2381", "market": "KSA", "tvSymbol": "TADAWUL:2381", "tickerCode": "2381.SR", "symbol": "2381", "name": "الحفر العربية", "sectorKey": "TENI"},
    {"id": "1120", "market": "KSA", "tvSymbol": "TADAWUL:1120", "tickerCode": "1120.SR", "symbol": "1120", "name": "مصرف الراجحي", "sectorKey": "TBNI"},
    {"id": "2222", "market": "KSA", "tvSymbol": "TADAWUL:2222", "tickerCode": "2222.SR", "symbol": "2222", "name": "أرامكو السعودية", "sectorKey": "TENI"},
    {"id": "1180", "market": "KSA", "tvSymbol": "TADAWUL:1180", "tickerCode": "1180.SR", "symbol": "1180", "name": "البنك الأهلي السعودي", "sectorKey": "TBNI"},
    {"id": "2010", "market": "KSA", "tvSymbol": "TADAWUL:2010", "tickerCode": "2010.SR", "symbol": "2010", "name": "سابك", "sectorKey": "TMAT"},
    {"id": "4193", "market": "KSA", "tvSymbol": "TADAWUL:4193", "tickerCode": "4193.SR", "symbol": "4193", "name": "الكثيري", "sectorKey": "TMAT"},
    {"id": "7202", "market": "KSA", "tvSymbol": "TADAWUL:7202", "tickerCode": "7202.SR", "symbol": "7202", "name": "إس تي سي (stc)", "sectorKey": "TTEL"},
    {"id": "1211", "market": "KSA", "tvSymbol": "TADAWUL:1211", "tickerCode": "1211.SR", "symbol": "1211", "name": "معادن", "sectorKey": "TMAT"},
    {"id": "3010", "market": "KSA", "tvSymbol": "TADAWUL:3010", "tickerCode": "3010.SR", "symbol": "3010", "name": "أسمنت العربية", "sectorKey": "TMAT"},

    # --- السوق الأمريكي (US) ---
    {"id": "TSLA", "market": "US", "tvSymbol": "TSLA", "tickerCode": "TSLA", "symbol": "TSLA", "name": "Tesla, Inc.", "sectorKey": "US_AUTO"},
    {"id": "NVDA", "market": "US", "tvSymbol": "NVDA", "tickerCode": "NVDA", "symbol": "NVDA", "name": "NVIDIA Corp.", "sectorKey": "US_SEMI"},
    {"id": "AAPL", "market": "US", "tvSymbol": "AAPL", "tickerCode": "AAPL", "symbol": "AAPL", "name": "Apple Inc.", "sectorKey": "US_TECH"},
    {"id": "MSFT", "market": "US", "tvSymbol": "MSFT", "tickerCode": "MSFT", "symbol": "MSFT", "name": "Microsoft Corp.", "sectorKey": "US_TECH"},
    {"id": "GOOGL", "market": "US", "tvSymbol": "GOOGL", "tickerCode": "GOOGL", "symbol": "GOOGL", "name": "Alphabet Inc.", "sectorKey": "US_TECH"},
    {"id": "LLY", "market": "US", "tvSymbol": "LLY", "tickerCode": "LLY", "symbol": "LLY", "name": "Eli Lilly & Co.", "sectorKey": "US_HEALTH"},
    {"id": "AMZN", "market": "US", "tvSymbol": "AMZN", "tickerCode": "AMZN", "symbol": "AMZN", "name": "Amazon.com Inc.", "sectorKey": "US_CONS"},
    {"id": "META", "market": "US", "tvSymbol": "META", "tickerCode": "META", "symbol": "META", "name": "Meta Platforms", "sectorKey": "US_TECH"},
    {"id": "AMD", "market": "US", "tvSymbol": "AMD", "tickerCode": "AMD", "symbol": "AMD", "name": "Advanced Micro Devices", "sectorKey": "US_SEMI"},
]

def build_stock_entry(item, bench_roc):
    df = yf.download(item["tickerCode"], period="1y", interval="1d", progress=False, auto_adjust=True)
    if df is None or df.empty or len(df) < 25:
        return None
    close = df["Close"].dropna()
    last_price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])
    change_pct = ((last_price - prev_close) / prev_close) * 100.0 if prev_close else 0.0

    # مثال سريع لحساب ROC موزون مبسط وربطه بالمرجع المناسب لكل سوق
    r21 = ((last_price / float(close.iloc[-22])) - 1.0) * 100.0 if len(close) > 22 else 0.0
    r65 = ((last_price / float(close.iloc[-66])) - 1.0) * 100.0 if len(close) > 66 else r21
    r130 = ((last_price / float(close.iloc[-131])) - 1.0) * 100.0 if len(close) > 131 else r65
    r260 = ((last_price / float(close.iloc[-261])) - 1.0) * 100.0 if len(close) > 261 else r130
    weighted_roc = round(0.4 * r21 + 0.2 * r65 + 0.2 * r130 + 0.2 * r260, 2)

    return {
        **item,
        "price": round(last_price, 2),
        "changePct": round(change_pct, 2),
        "rsi14": 60.0,
        "rvol": 1.4,
        "weightedRoc": weighted_roc,
        "benchmarkRoc": round(bench_roc, 2),
        "spreadVsBenchmark": round(weighted_roc - bench_roc, 2),
        "dpoRangePosPct": 70.0,
        "ascentAngleDeg": 58.0,
        "expAtrMult": 1.25,
        "expPctEma": 2.5,
        "distFromSma50Pct": 6.0,
        "adrExtensionRatio": 1.3,
        "adrPct": 2.1,
        "volVsMa50Pct": 45.0,
        "volumeBehavior": "VOLUME_BUILDUP",
        "earlyExpansion": True,
        "turkiStrategyType": "زخم قيادي (Leader)",
        "turkiGrade": "A",
        "scannerScore": 82,
        "atr": round(max(0.1, last_price * 0.02), 2),
    }

def main():
    tasi_roc = 2.15
    spy_roc = 4.85
    stocks = []
    for item in WATCHLIST:
        bench = spy_roc if item["market"] == "US" else tasi_roc
        row = build_stock_entry(item, bench)
        if row:
            stocks.append(row)

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "strategyMeta": {"name": "TURKI_STRATEGY"},
        "marketPulse": {
            "US": {"spyPrice": 604.2, "spyChg": 0.54, "spyWeightedRoc": spy_roc, "qqqPrice": 521.8, "qqqChg": 0.81},
            "KSA": {"tasiLevel": 12210.4, "tasiChg": 0.68, "tasiWeightedRoc": tasi_roc},
        },
        "stocks": stocks,
    }
    with open("signals.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
