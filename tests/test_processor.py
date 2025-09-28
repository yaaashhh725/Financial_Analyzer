import pandas as pd
from src.processor import process_data

def test_sma_calculation():
    # Synthetic dataset with a predictable SMA
    dates = pd.date_range("2023-01-01", periods=210, freq="D")
    close_prices = list(range(210))  # 0,1,2,...209
    raw = {
        "prices": [
            {"date": d, "open": c, "high": c, "low": c, "close": c, "volume": 100}
            for d, c in zip(dates, close_prices)
        ],
        "fundamentals": type("F", (), {"book_value": 100, "market_cap": 1_000_000, "shares_outstanding": 1000})()
    }

    df = process_data(raw)
    # Check SMA math: rolling mean of last 50 days
    expected_last_sma50 = sum(close_prices[-50:]) / 50
    assert abs(df["sma_50"].iloc[-1] - expected_last_sma50) < 1e-6
