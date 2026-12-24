import pandas as pd
import pytest

import data


def series(n=250):
    return pd.Series(range(1, n + 1), index=pd.date_range("2025-01-01", periods=n), dtype=float)


def fail(ticker):
    raise RuntimeError("429")


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DB", tmp_path / "prices.db")


def test_falls_back_then_uses_cache(monkeypatch):
    monkeypatch.setattr(data, "yahoo", fail)
    monkeypatch.setattr(data, "nasdaq", lambda t: series())
    assert data.load_prices("AAPL")[1] == "Nasdaq"
    monkeypatch.setattr(data, "nasdaq", fail)
    assert len(data.load_prices("AAPL")[0]) == 250


def test_clear_error_when_providers_fail(monkeypatch):
    monkeypatch.setattr(data, "yahoo", fail)
    monkeypatch.setattr(data, "nasdaq", fail)
    with pytest.raises(data.DataError, match="rate limiting"):
        data.load_prices("AAPL")
