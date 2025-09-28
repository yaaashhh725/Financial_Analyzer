import pandas as pd
from models import PriceBar
import numpy as np

def process_data(raw: dict) -> pd.DataFrame:
    prices = pd.DataFrame([p.dict() for p in raw["prices"]])
    prices["date"] = pd.to_datetime(prices["date"])
    prices = prices.set_index("date").sort_index()

    prices = prices.astype(
        {
            "open": "float64",
            "high": "float64",
            "low": "float64",
            "close": "float64",
            "volume": "int64",
        }
    )

    # Technical
    prices["sma_50"] = prices["close"].rolling(50).mean()
    prices["sma_200"] = prices["close"].rolling(200).mean()
    prices["52w_high"] = prices["high"].rolling(252).max()
    prices["pct_off_high"] = (prices["close"] / prices["52w_high"] - 1) * 100

    # Fundamental (forward-fill quarterly)
    fund = raw["fundamentals"]
    prices["book_value"] = float(fund.book_value) if fund.book_value else np.nan
    prices["book_value"] = prices["book_value"].ffill()

    prices["pb_ratio"] = prices["close"] / prices["book_value"]

    if getattr(fund, "shares_outstanding", None):
        prices["bvps"] = prices["book_value"] / fund.shares_outstanding
    else:
        prices["bvps"] = None

    # Enterprise Value (simplified: use market_cap only)
    if getattr(fund, "market_cap", None):
        prices["ev"] = fund.market_cap
    else:
        prices["ev"] = None

    return prices.dropna(subset=["sma_200"])  # need 200 days for crossover