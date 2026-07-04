from datetime import datetime

from pydantic import BaseModel


class Candle(BaseModel):
    """
    OHLCV bar for one symbol over a fixed time window.

    Brokers like Fyers send ticks (ltp + volume), not candles.
    We build candles ourselves by aggregating ticks in a CandleBuilder.
    """

    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    start: datetime
    end: datetime
