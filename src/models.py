from pydantic import BaseModel, condecimal, model_validator
from datetime import date
from typing import List, Optional, Any

class PriceBar(BaseModel):
    Date: date
    Open: condecimal(gt=0)
    High: condecimal(gt=0)
    Low: condecimal(gt=0)
    Close: condecimal(gt=0)
    Volume: int

    @property
    def date(self):
        return self.Date
    @property
    def open(self):
        return self.Open
    #... and so on for high, low, close, volume
    @property
    def high(self):
        return self.High
    @property
    def low(self):
        return self.Low
    @property
    def close(self):
        return self.Close
    @property
    def volume(self):
        return self.Volume
    

    @model_validator(mode='after')
    def validate_high_low(cls, values: Any) -> Any:
        # Pydantic v2 uses model_validator
        if values.High < values.Low:
            raise ValueError(f"High price ({values.High}) cannot be less than Low price ({values.Low}) for date {values.Date}")
        return values

class Fundamentals(BaseModel):
    market_cap: Optional[condecimal(ge=0)] = None
    book_value: Optional[condecimal(ge=0)] = None
    name: Optional[str] = None

class SignalEvent(BaseModel):
    ticker: str
    date: date
    signal: str  # "GOLDEN_CROSS" or "DEATH_CROSS"