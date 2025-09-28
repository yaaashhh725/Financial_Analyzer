from sqlalchemy import create_engine, Column, String, Date, Float, Integer
from sqlalchemy.orm import declarative_base, sessionmaker
import pandas as pd
from config import CFG
from models import Fundamentals

Base = declarative_base()
engine = create_engine(CFG["database"]["path"], echo=False)
Session = sessionmaker(bind=engine)

class DailyMetric(Base):
    __tablename__ = "daily_metrics"
    ticker = Column(String, primary_key=True)
    date = Column(Date, primary_key=True)
    close = Column(Float)
    sma_50 = Column(Float)
    sma_200 = Column(Float)
    pb_ratio = Column(Float)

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
    df = df.reset_index()
    df["ticker"] = ticker
    # Idempotent INSERT OR REPLACE
    df[['ticker','date','close','sma_50','sma_200','pb_ratio']]\
      .to_sql("daily_metrics", engine, if_exists="append", index=False, method="multi")
    
def save_ticker_info(ticker: str, fundamentals: Fundamentals):
    with Session() as s:
        s.merge(Ticker(ticker=ticker, market_cap=float(fundamentals.market_cap or 0), name=fundamentals.name or ""))
        s.commit()
