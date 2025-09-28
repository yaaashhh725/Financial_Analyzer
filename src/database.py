from sqlalchemy import create_engine, Column, String, Date, Float, Integer, text
from sqlalchemy.orm import declarative_base, sessionmaker
import pandas as pd
from config import CFG
from models import Fundamentals
import logging

log = logging.getLogger(__name__)

Base = declarative_base()
engine = create_engine(CFG["database"]["path"], echo=False)
Session = sessionmaker(bind=engine)

class DailyMetric(Base):
    __tablename__ = "daily_metrics"
    ticker = Column(String, primary_key=True)
    date = Column(Date, primary_key=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Integer)
    sma_50 = Column(Float)
    sma_200 = Column(Float)
    pb_ratio = Column(Float)
    bvps = Column(Float)
    ev = Column(Float)
    pct_off_high = Column(Float)

class SignalEvent(Base):
    __tablename__ = "signal_events"
    ticker = Column(String, primary_key=True)
    date = Column(Date, primary_key=True)
    signal = Column(String, primary_key=True)

class Ticker(Base):
    __tablename__ = "tickers"
    ticker = Column(String, primary_key=True)
    name = Column(String)
    market_cap = Column(Float)

Base.metadata.create_all(engine)

def save_df(df: pd.DataFrame, ticker: str):
    df_to_save = df.reset_index().copy()
    df_to_save["ticker"] = ticker
    
    # Ensure all required columns are present and in order
    required_cols = [
        'ticker', 'date', 'open', 'high', 'low', 'close', 'volume',
        'sma_50', 'sma_200', 'pb_ratio', 'bvps', 'ev', 'pct_off_high'
    ]
    # Add missing columns with None if they don't exist
    for col in required_cols:
        if col not in df_to_save.columns:
            df_to_save[col] = None

    df_to_save = df_to_save[required_cols]

    temp_table_name = "daily_metrics_temp"

    with engine.connect() as conn:
        # Write to a temporary table first
        df_to_save.to_sql(temp_table_name, conn, if_exists="replace", index=False)

        # Use SQL to perform an idempotent insert
        # This is the "INSERT OR REPLACE" command for SQLite
        upsert_sql = text(f"""
            INSERT OR REPLACE INTO daily_metrics ({', '.join(required_cols)})
            SELECT {', '.join(required_cols)} FROM {temp_table_name};
        """)
        
        conn.execute(upsert_sql)
        conn.commit() # Use conn.commit() with newer SQLAlchemy versions

    log.info(f"Idempotently saved {len(df_to_save)} rows for ticker {ticker}")


def save_ticker_info(ticker: str, fundamentals: Fundamentals):
    with Session() as s:
        s.merge(Ticker(ticker=ticker, market_cap=float(fundamentals.market_cap or 0), name=fundamentals.name or ""))
        s.commit()
