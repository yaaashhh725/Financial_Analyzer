import yfinance as yf, pandas as pd, logging
from models import PriceBar, Fundamentals
import numpy as np

log = logging.getLogger(__name__)

def fetch_stock_data(ticker: str) -> dict:
    log.info(f"Downloading {ticker}")
    t = yf.Ticker(ticker)
    prices = t.history(period="5y").reset_index()
    if prices.empty:
        raise ValueError("No price history")

    # Validate price rows
    price_records = [
        PriceBar(
            date=row.Date.date(),
            open=round(float(row.Open), 2),
            high=round(float(row.High), 2),
            low=round(float(row.Low), 2),
            close=round(float(row.Close), 2),
            volume=int(row.Volume),
        )
        for row in prices.itertuples()
    ]

    book = None
    # Fundamentals fallback chain
    try:
        q = t.quarterly_balance_sheet
        if not q.empty and "Stockholders Equity" in q.index:
            book = float(q.loc["Stockholders Equity"].iloc[0])
            log.info("Book value from quarterly_balance_sheet")

    except Exception as e:
        log.warning("quarterly_balance_sheet failed: %s", e)

    # Now we try for balance sheet (annual)
    if book is None:
        try:
            b = t.balance_sheet
            if not b.empty and "Stockholders Equity" in b.index:
                book = float(b.loc["Stockholders Equity"].iloc[0])
                log.info("Book value from balance_sheet ( annual )")
        except Exception as e:
            log.warning("balance_sheet failed: %s", e)

    # Now we try for balance info
    if book is None:
        book = t.info.get("bookValue")
        if book is not None:
            book = float(book)
            log.info("Book value from info['bookValue']")
        else:
            log.warning("bookValue missing in t.info")

    market_cap = t.info.get("marketCap", None)
    if market_cap is None:
        log.warning("marketCap missing in t.info")

    name = t.info.get("longName", None)
    if name is None:
        log.warning("longName missing in t.info")
        name = t.info.get("shortName", None)
        if name is None:
            log.warning("shortName also missing in t.info")
            name = ticker


    fundamentals = Fundamentals(book_value=book if book else None, market_cap=market_cap, name=name)
    return {"prices": price_records, "fundamentals": fundamentals}