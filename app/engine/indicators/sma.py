from collections import deque

from app.domain.tick import Tick
from app.engine.indicators.base import Indicator


class SMA(Indicator):
    """Simple Moving Average over tick LTP."""

    def __init__(self, period: int) -> None:
        self._period = period
        self._prices: deque[float] = deque(maxlen=period)

    @property
    def name(self) -> str:
        return f"sma_{self._period}"

    def update(self, tick: Tick) -> float | None:
        self._prices.append(tick.ltp)
        if len(self._prices) < self._period:
            return None
        return round(sum(self._prices) / len(self._prices), 2)
