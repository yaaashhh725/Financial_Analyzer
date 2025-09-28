# Financial Analyzer

Analyze equities with price-based signals and lightweight fundamentals using Yahoo Finance data, store metrics in SQLite, and export per-ticker JSON summaries.

---

## 1. Project Overview

This project fetches daily price history and select fundamentals via yfinance, computes technical indicators (SMA-50/200, 52-week high, percent off high), detects signal events (Golden Cross and Death Cross), and persists results to a local SQLite database. A simple Typer CLI drives the pipeline and can export a compact JSON report.

Key parts:

- Data fetch: `src/data_fetcher.py`
- Processing & indicators: `src/processor.py`
- Signals: `src/signals.py`
- Persistence: `src/database.py` (SQLite)
- CLI: `src/main.py`
- Configuration: `config.yaml`

Outputs:

- Database: `finance.db` (tables documented below)
- JSON report: path provided via `--output` argument

---

## 2. Setup Instructions

Requirements

- Python: 3.13+ (per `pyproject.toml`)
- OS: Windows/macOS/Linux; Internet access for Yahoo Finance

Install dependencies (choose one)

- Using pip
	- Create/activate a virtual environment (recommended)
	- Install from `pyproject.toml`:
		- pip install -e .  (if you have a PEP 517 builder) or
		- pip install pydantic pyyaml sqlalchemy typer yfinance

- Using uv (optional)
	- uv sync

Configuration

- Edit `config.yaml` if you want to change the database location or logging level.
	- Default DB: `sqlite:///finance.db` (created in the repo root)
	- Default logging: INFO

---

## 3. Usage Examples

Run the pipeline from the project root using Python’s module invocation. The CLI exposes a single command `run` with two required options: `--ticker/-t` and `--output/-o`.

Examples (US tickers)

- python -m src.main run -t AAPL -o aapl.json
- python -m src.main run -t NVDA -o nvda_analysis.json
- python -m src.main run -t IBM -o ibm_old_stock.json  (older, long-listed)

Examples (India tickers via Yahoo suffix .NS)

- python -m src.main run -t RELIANCE.NS -o reliance_analysis.json
- python -m src.main run -t TCS.NS -o tcs_analysis.json
- python -m src.main run -t INFY.NS -o infosys_old_stock.json  (older listing)
- Optional, newer listings: python -m src.main run -t ZOMATO.NS -o zomato_recent.json; python -m src.main run -t NYKAA.NS -o nykaa_recent.json

What the command does

1. Downloads up to 5 years of history (configurable) and fundamentals
2. Computes indicators and signals
3. Saves daily metrics and signal events to SQLite
4. Writes a JSON summary to the specified output path

JSON fields (example)

- ticker, latest_close, golden_crosses[], death_crosses[]
- bvps, pb_ratio, ev (when available)
- sample_metrics: last 5 rows of the processed DataFrame

---

## 4. Database Schema

Engine: SQLite (derived from `config.yaml` setting)

Tables

1. daily_metrics
   - ticker TEXT PK(part of composite)
   - date DATE  PK(part of composite)
   - close REAL
   - sma_50 REAL
   - sma_200 REAL
   - pb_ratio REAL

2. signal_events
   - ticker TEXT PK(part of composite)
   - date DATE  PK(part of composite)
   - signal TEXT PK(part of composite)  // e.g., GOLDEN_CROSS, DEATH_CROSS

3. tickers
   - ticker TEXT PK
   - name TEXT
   - market_cap REAL

Creation
 
- Tables are created automatically on first run by SQLAlchemy (`Base.metadata.create_all`).

Notes
 
- `signal_events` and `tickers` are inserted/updated using ORM `merge` for idempotency.
- `daily_metrics` uses DataFrame `.to_sql(..., if_exists="append")` and relies on the PK uniqueness. If you re-run for the same dates and ticker, duplicates may error depending on SQLite constraints. See Design Decisions for options.

---

## 5. Design Decisions

Forward-fill fundamentals
 
- We forward-fill the fundamental `book_value` across price dates so the metric is available daily. This is especially helpful when fundamentals are quarterly/annual.

Missing data fallback chain

- `data_fetcher` attempts to derive a book value in this order:
  1. `quarterly_balance_sheet["Stockholders Equity"]` (most recent)
  2. `balance_sheet["Stockholders Equity"]` (annual)
  3. `info["bookValue"]`
- `market_cap` and `name` are read from `t.info` when available; fallbacks applied and warnings logged if missing.

Idempotency strategy

- `signal_events` and `tickers` use ORM `merge`, which is idempotent.
- `daily_metrics` is appended via `.to_sql`. For strict idempotency, consider one of:
  - Write to a temp table and run an UPSERT (`INSERT ... ON CONFLICT DO UPDATE`) for SQLite.
  - Use SQLAlchemy Core with `on_conflict_do_update` (SQLAlchemy 2.x + SQLite 3.24+).
  - Truncate and rewrite the recent window for the ticker.

Ticker handling (Yahoo Finance)
 
- US tickers: plain symbols (e.g., AAPL, MSFT, NVDA, IBM).
- India NSE: append `.NS` (e.g., RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS).

Book value and P/B caveat

- Yahoo `info["bookValue"]` is book value per share (BVPS), but balance sheets expose total equity. The code stores a single `book_value` and computes:
  - `pb_ratio = close / book_value`
  - `bvps` is separately computed as `book_value / shares_outstanding` when `shares_outstanding` is available.
- If the source for `book_value` is total equity but `shares_outstanding` is not available, `pb_ratio` may be distorted. See Data Quality Notes for guidance and possible improvements.

---

## 6. Data Quality Notes

Yahoo Finance variability
 
- Certain fields (e.g., Stockholders Equity, marketCap, bookValue) may be missing or delayed; the code logs warnings and applies fallbacks.

Adjustments & splits
 
- yfinance returns adjusted series by default; historical corporate actions can shift back-adjusted prices. This affects moving averages and crossover timing.

Trading calendars
 
- Non-trading days, holidays, and partial sessions create gaps; rolling windows (50/200) naturally handle gaps as they are date-indexed by available rows, not calendar days.

Fundamental semantics
 
- Mixing per-share (BVPS) and total-equity sources can bias P/B. Ideally, compute P/B using BVPS only; or convert total equity to BVPS by dividing by shares outstanding for the same period.

Reproducibility
 
- Data from third-party sources can revise retroactively. For auditability, persist raw snapshots or cache responses when necessary.

---

## 7. Testing Instructions

Unit tests live in `tests/`:

- `tests/test_processor.py` validates SMA calculations
- `tests/test_signals.py` validates crossover detection

Run tests

- Ensure `pytest` is installed (e.g., `pip install pytest`).
- From the repo root: python -m pytest -q

Suggested manual smoke tests (tickers across eras and markets)

- US, older: IBM, GE
- US, recent growth: NVDA, SNOW
- India, older: INFY.NS, HDFCBANK.NS
- India, recent: ZOMATO.NS, NYKAA.NS, POLICYBZR.NS

Examples

- python -m src.main run -t IBM -o ibm.json
- python -m src.main run -t NVDA -o nvda.json
- python -m src.main run -t INFY.NS -o infy.json
- python -m src.main run -t ZOMATO.NS -o zomato.json

Expected

- JSON file is written with latest metrics and cross dates.
- SQLite DB `finance.db` contains rows in `daily_metrics`, `signal_events`, and an entry in `tickers`.

---

### Troubleshooting

- SSL or network errors: try again; ensure internet access and no proxy block.
- No price history: verify the ticker (e.g., use `.NS` suffix for Indian stocks).
- Duplicate key errors on rerun: see Idempotency strategy—consider enabling UPSERTs for `daily_metrics`.

