import typer
import logging, logging.config
from config import CFG
import sys

app = typer.Typer()
logging.basicConfig(level=CFG["logging"]["level"])
log = logging.getLogger(__name__)

@app.command()
def run(
    ticker: str = typer.Option(..., "--ticker", "-t", help="Ticker symbol to analyze"),
    output: str = typer.Option(..., "--output", "-o", help="Path to write JSON results"),
):
    # print(f"Analyzing {ticker} → {output}")
    from data_fetcher import fetch_stock_data
    from processor import process_data
    from signals import detect_golden_crossover, detect_death_crossover
    from database import save_df, SignalEvent, Session, save_ticker_info
    import json, pathlib

    try:

        raw = fetch_stock_data(ticker)
        df  = process_data(raw)
        if df.empty:
                    log.warning(f"Insufficient historical data for {ticker} (e.g., recent IPO). Cannot perform analysis.")
                    # Still save basic info
                    save_ticker_info(ticker, raw["fundamentals"])
                    out = {"ticker": ticker, "status": "INSUFFICIENT_DATA", "message": "Not enough trading days for full analysis (e.g., < 200 days for SMA)."}
                    pathlib.Path(output).write_text(json.dumps(out, indent=2, default=str))
                    print(f"Analysis for {ticker} skipped due to insufficient data. See {output}.")
                    return # Exit successfully

        crosses = detect_golden_crossover(df)
        death_crosses = detect_death_crossover(df)

        save_df(df, ticker)

        save_ticker_info(ticker, raw["fundamentals"])

        with Session() as s:
            for d in crosses:
                s.merge(SignalEvent(ticker=ticker, date=d, signal="GOLDEN_CROSS"))
            s.commit()

        with Session() as s:
            for d in death_crosses:
                s.merge(SignalEvent(ticker=ticker, date=d, signal="DEATH_CROSS"))
            s.commit()

        # JSON export
        out = {
            "ticker": ticker,
            "latest_close": float(df["close"].iloc[-1]),
            "golden_crosses": [str(d) for d in crosses],
            "death_crosses": [str(d) for d in death_crosses],
            'book_value_per_share': float(df["bvps"].iloc[-1]) if df["bvps"].iloc[-1] else None,
            "pb_ratio": float(df["pb_ratio"].iloc[-1]) if df["pb_ratio"].iloc[-1] else None,
            "ev": float(df["ev"].iloc[-1]) if df["ev"].iloc[-1] else None,
            "sample_metrics": df.tail(5).to_dict(orient="records")
        }
        pathlib.Path(output).write_text(json.dumps(out, indent=2, default=str))
        print("Done →", output)
    except Exception as e:
        log.error("Pipeline failed for %s: %s", ticker, e)
        # Optionally write a minimal JSON error report instead of crashing
        error_out = {"ticker": ticker, "error": str(e)}
        pathlib.Path(output).write_text(json.dumps(error_out, indent=2))
        sys.exit(1)  # exit gracefully without traceback

if __name__ == "__main__":
    app()