from pydantic import BaseModel, condecimal
from datetime import date
from typing import List, Optional

class PriceBar(BaseModel):
    date: date
    open: condecimal(gt=0)
    high: condecimal(gt=0)
    low: condecimal(gt=0)
    close: condecimal(gt=0)
    volume: int

class Fundamentals(BaseModel):
    market_cap: Optional[condecimal(ge=0)]
    book_value: Optional[condecimal(ge=0)]
    name: Optional[str]

class SignalEvent(BaseModel):
    ticker: str
    date: date
    signal: str  # "GOLDEN_CROSS" or "DEATH_CROSS"