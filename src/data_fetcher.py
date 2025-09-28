import yfinance as yf
import pandas as pd
import logging
from models import PriceBar, Fundamentals

log = logging.getLogger(__name__)

def fetch_stock_data(ticker: str) -> dict:
    """
    Fetches 5 years of daily price data and historical quarterly fundamentals.
    Implements a fallback strategy for missing fundamental data.
    Validates data using Pydantic models.
    """
    log.info(f"Fetching data for ticker: {ticker}")
    t = yf.Ticker(ticker)

    # 1. Fetch Price Data
    prices_df = t.history(period="5y").reset_index()
    if prices_df.empty:
        raise ValueError(f"No price history found for ticker: {ticker}")

    price_records = [PriceBar(**row) for index, row in prices_df.iterrows()]

    # 2. Fetch Fundamental Data (with fallback)
    fundamentals_df = pd.DataFrame()
    source = "N/A"
    try:
        qbs = t.quarterly_balance_sheet.T
        if not qbs.empty and "Stockholders Equity" in qbs.columns:
            fundamentals_df["stockholders_equity"] = qbs["Stockholders Equity"]
            source = "quarterly_balance_sheet"
            log.info(f"Fetched quarterly fundamentals from {source}")
    except Exception as e:
        log.warning(f"Could not fetch quarterly balance sheet: {e}. Falling back.")
        try:
            bs = t.balance_sheet.T
            if not bs.empty and "Stockholders Equity" in bs.columns:
                fundamentals_df["stockholders_equity"] = bs["Stockholders Equity"]
                source = "annual_balance_sheet"
                log.info(f"Fetched annual fundamentals from {source}")
        except Exception as e_annual:
            log.error(f"Could not fetch annual balance sheet either: {e_annual}")

    if fundamentals_df.empty:
        log.warning(f"No balance sheet data found for {ticker}. Ratios will be null.")
        # Create a dummy dataframe to avoid crashing
        fundamentals_df = pd.DataFrame(index=prices_df.Date)
        fundamentals_df['stockholders_equity'] = None
    
    # 3. Fetch Shares Outstanding
    try:
        qf = t.quarterly_financials.T
        if not qf.empty and "Shares Outstanding" in qf.columns:
            fundamentals_df["shares_outstanding"] = qf["Shares Outstanding"]
        else: # Fallback for shares outstanding
            shares = t.info.get("sharesOutstanding")
            if shares:
                fundamentals_df["shares_outstanding"] = shares
            else:
                fundamentals_df["shares_outstanding"] = None
                log.warning("Could not find shares outstanding data.")
        # Forward-fill shares data as it changes infrequently
        fundamentals_df["shares_outstanding"] = fundamentals_df["shares_outstanding"].ffill().bfill()
    except Exception as e:
        log.warning(f"Could not fetch quarterly financials for shares outstanding: {e}")
        fundamentals_df["shares_outstanding"] = t.info.get("sharesOutstanding")


    # 4. Fetch metadata for the Ticker table and JSON output
    info = t.info
    latest_book_value = None
    # Check if the column exists and has at least one non-null value
    if 'stockholders_equity' in fundamentals_df and fundamentals_df['stockholders_equity'].notna().any():
        raw_value = fundamentals_df['stockholders_equity'].iloc[-1]
        # Convert np.nan to None, which Pydantic's Optional field accepts
        latest_book_value = None if pd.isna(raw_value) else raw_value

    fundamentals_summary = Fundamentals(
        book_value=latest_book_value,
        market_cap=info.get("marketCap"),
        name=info.get("longName", ticker)
    )

    return {
        "prices": price_records,
        "fundamentals_df": fundamentals_df,
        "fundamentals": fundamentals_summary,
    }