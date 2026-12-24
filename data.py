"""Price data: SQLite cache -> Yahoo Finance -> Nasdaq (US only) -> old cache."""
import logging
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

DB = Path(__file__).parent / "cache" / "prices.db"
TTL = 12 * 3600
MIN_DAYS = 200
log = logging.getLogger(__name__)


class DataError(Exception):
    """Message is safe to show to the user."""


def _connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS prices "
                "(ticker TEXT PRIMARY KEY, fetched REAL, source TEXT, data TEXT)")
    return con


def _read(ticker):
    with closing(_connect()) as con:
        row = con.execute("SELECT fetched, source, data FROM prices WHERE ticker=?",
                          (ticker,)).fetchone()
    if not row:
        return None
    rows = [line.split(",") for line in row[2].split("\n")]
    series = pd.Series([float(c) for _, c in rows],
                       index=pd.to_datetime([d for d, _ in rows]))
    return row[0], row[1], series


def _write(ticker, source, series):
    data = "\n".join(f"{d:%Y-%m-%d},{c}" for d, c in series.items())
    with closing(_connect()) as con, con:
        con.execute("REPLACE INTO prices VALUES (?,?,?,?)",
                    (ticker, time.time(), source, data))


def yahoo(ticker):
    history = yf.Ticker(ticker).history(period="2y")
    return None if history.empty else history["Close"].dropna()


def nasdaq(ticker):
    if any(ch in ticker for ch in ".=^"):
        return None
    start = (datetime.now() - timedelta(days=730)).strftime("%Y-%m-%d")
    for asset in ("stocks", "etf"):
        res = requests.get(
            f"https://api.nasdaq.com/api/quote/{ticker}/historical",
            params={"assetclass": asset, "fromdate": start, "limit": 5000},
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
            timeout=20,
        )
        res.raise_for_status()
        table = (res.json().get("data") or {}).get("tradesTable") or {}
        if table.get("rows"):
            return pd.Series({
                pd.to_datetime(r["date"]): float(r["close"].replace("$", "").replace(",", ""))
                for r in table["rows"]
            }).sort_index()
    return None


def load_prices(ticker):
    """Return (closing prices, source name)."""
    saved = _read(ticker)
    if saved and time.time() - saved[0] < TTL:
        return saved[2], saved[1]

    failed = short = False
    for name, fetch in (("Yahoo Finance", yahoo), ("Nasdaq", nasdaq)):
        try:
            series = fetch(ticker)
        except Exception:
            log.warning("%s failed for %s", name, ticker, exc_info=True)
            failed = True
            continue
        if series is None:
            continue
        if len(series) < MIN_DAYS:
            short = True
            continue
        _write(ticker, name, series)
        return series, name

    if saved:
        return saved[2], f"{saved[1]} (old saved copy)"
    if short:
        raise DataError(f"{ticker} has less than {MIN_DAYS} trading days of history.")
    if failed:
        raise DataError("Price providers are unavailable or rate limiting. Try again later.")
    raise DataError(f"No data for {ticker}. Indian stocks need .NS or .BO, e.g. TCS.NS")
