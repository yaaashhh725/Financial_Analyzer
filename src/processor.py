# src/processor.py
import pandas as pd
import numpy as np

def process_data(raw: dict) -> pd.DataFrame:
    """
    Processes raw price and fundamental data into a single DataFrame.
    
    - Merges daily prices with historical quarterly fundamentals.
    - Calculates technical indicators (SMAs, 52-week high).
    - Calculates fundamental ratios (P/B, BVPS).
    """
    # 1. Process Price Data
    prices = pd.DataFrame([p.model_dump() for p in raw["prices"]])
    prices.columns = [col.lower() for col in prices.columns]
    
    prices["date"] = pd.to_datetime(prices["date"])
    prices = prices.set_index("date").sort_index()
    prices = prices.astype({
        "open": "float64", "high": "float64",
        "low": "float64", "close": "float64", "volume": "int64"
    })

    # 2. Process Fundamental Data
    fundamentals_df = raw["fundamentals_df"].copy()
    fundamentals_df.index = pd.to_datetime(fundamentals_df.index)
    
    # 3. Merge Daily and Quarterly Data
    # Use merge_asof to join daily prices with the latest known quarterly data
    merged_df = pd.merge_asof(
        prices.sort_index(),
        fundamentals_df.sort_index(),
        left_index=True,
        right_index=True,
        direction="backward" # Forward-fill logic
    )

    # 4. Calculate Technical Indicators
    merged_df["sma_50"] = merged_df["close"].rolling(50).mean()
    merged_df["sma_200"] = merged_df["close"].rolling(200).mean()
    merged_df["52w_high"] = merged_df["high"].rolling(252).max()
    merged_df["pct_off_high"] = (merged_df["close"] / merged_df["52w_high"] - 1) * 100

    # 5. Calculate Fundamental Ratios
    # Book Value Per Share (BVPS)
    merged_df["bvps"] = merged_df["stockholders_equity"] / merged_df["shares_outstanding"]
    
    # Price-to-Book Ratio (P/B)
    # Market cap per share is the close price.
    merged_df["pb_ratio"] = merged_df["close"] / merged_df["bvps"]
    
    # Enterprise Value (simplified: just market cap)
    merged_df["ev"] = merged_df["close"] * merged_df["shares_outstanding"]
    
    # Replace infinite values that can result from division by zero
    merged_df.replace([np.inf, -np.inf], np.nan, inplace=True)

    # We need at least 200 days of data for signal detection
    return merged_df.dropna(subset=["sma_200"])