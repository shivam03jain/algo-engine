from datetime import datetime, timedelta

from app.domain.candle import Candle
from app.domain.tick import Tick


class CandleBuilder:
    """
    Aggregates ticks into OHLCV candles for a fixed interval.

    Usage:
        builder = CandleBuilder(interval_seconds=60)
        completed = builder.update(tick)  # returns Candle when bar closes
    """

    def __init__(self, interval_seconds: int = 60) -> None:
        self._interval = interval_seconds
        self._bars: dict[str, Candle] = {}

    def _bar_start(self, ts: datetime) -> datetime:
        epoch = int(ts.timestamp())
        aligned = epoch - (epoch % self._interval)
        return datetime.utcfromtimestamp(aligned)

    def update(self, tick: Tick) -> Candle | None:
        start = self._bar_start(tick.timestamp)
        end = start + timedelta(seconds=self._interval)
        existing = self._bars.get(tick.symbol)

        if existing is None or existing.start != start:
            completed = existing
            self._bars[tick.symbol] = Candle(
                symbol=tick.symbol,
                open=tick.ltp,
                high=tick.ltp,
                low=tick.ltp,
                close=tick.ltp,
                volume=tick.volume,
                start=start,
                end=end,
            )
            return completed

        bar = self._bars[tick.symbol]
        bar.high = max(bar.high, tick.ltp)
        bar.low = min(bar.low, tick.ltp)
        bar.close = tick.ltp
        bar.volume += tick.volume
        return None
