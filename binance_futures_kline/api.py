"""Binance Futures API client for fetching perpetual contract data."""

import requests
import pandas as pd

BASE_URL = "https://fapi.binance.com"


def get_perpetual_symbols():
    """Fetch all USDT perpetual futures trading pairs from Binance."""
    url = f"{BASE_URL}/fapi/v1/exchangeInfo"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    symbols = []
    for s in data["symbols"]:
        if s["contractType"] == "PERPETUAL" and s["status"] == "TRADING":
            symbols.append({
                "symbol": s["symbol"],
                "baseAsset": s["baseAsset"],
                "quoteAsset": s["quoteAsset"],
            })

    symbols.sort(key=lambda x: x["symbol"])
    return symbols


def get_klines(symbol, interval="1h", limit=200):
    """Fetch K-line (candlestick) data for a given symbol.

    Args:
        symbol: Trading pair symbol, e.g. "BTCUSDT"
        interval: K-line interval. Valid values:
            1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
        limit: Number of candles to fetch (max 1500)

    Returns:
        pandas DataFrame with columns: Date, Open, High, Low, Close, Volume
    """
    url = f"{BASE_URL}/fapi/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    df = pd.DataFrame(data, columns=[
        "open_time", "Open", "High", "Low", "Close", "Volume",
        "close_time", "quote_volume", "trades",
        "taker_buy_base", "taker_buy_quote", "ignore",
    ])

    df["Date"] = pd.to_datetime(df["open_time"], unit="ms")
    df.set_index("Date", inplace=True)

    for col in ["Open", "High", "Low", "Close", "Volume"]:
        df[col] = df[col].astype(float)

    return df[["Open", "High", "Low", "Close", "Volume"]]
