import pandas as pd, numpy as np
from typing import List
from datetime import date

def detect_golden_crossover(df: pd.DataFrame) -> List[date]:
    # Vectorised: 1 if crossover happened
    golden = (df["sma_50"] > df["sma_200"]) & \
             (df["sma_50"].shift(1) <= df["sma_200"].shift(1))
    return [d.date() for d in df.loc[golden].index]

def detect_death_crossover(df: pd.DataFrame) -> List[date]:
    death = (df["sma_50"] < df["sma_200"]) & \
            (df["sma_50"].shift(1) >= df["sma_200"].shift(1))
    return [d.date() for d in df.loc[death].index]