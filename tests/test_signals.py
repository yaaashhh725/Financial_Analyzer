import pandas as pd
from src.signals import detect_golden_crossover, detect_death_crossover

def test_golden_and_death_cross():
    # Create fake SMA data to force crosses
    dates = pd.date_range("2023-01-01", periods=5, freq="D")
    df = pd.DataFrame({
        "sma_50": [1, 2, 3, 4, 2],   # goes up, then falls
        "sma_200": [2, 2, 2, 2, 2],  # constant
    }, index=dates)

    golden = detect_golden_crossover(df)
    death = detect_death_crossover(df)

    assert dates[2].date() in golden   # 3 crosses above 2
    assert dates[4].date() in death    # 2 crosses below 2
