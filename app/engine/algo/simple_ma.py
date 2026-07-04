from app.domain.enriched_tick import EnrichedTick
from app.domain.signal import Signal, SignalAction
from app.engine.algo.base import Strategy


class SimpleMAStrategy(Strategy):
    """
    Demo strategy: compare tick LTP to SMA.

    Emits a signal only when the side changes to avoid spamming every tick.
    """

    def __init__(self, sma_key: str = "sma_20") -> None:
        self._sma_key = sma_key
        self._last_action: dict[str, SignalAction] = {}

    async def on_enriched_tick(self, data: EnrichedTick) -> Signal | None:
        sma = data.indicators.get(self._sma_key)
        if sma is None:
            return None

        symbol = data.tick.symbol
        ltp = data.tick.ltp

        if ltp > sma:
            action = SignalAction.BUY
            reason = f"LTP {ltp} above {self._sma_key} {sma}"
        elif ltp < sma:
            action = SignalAction.SELL
            reason = f"LTP {ltp} below {self._sma_key} {sma}"
        else:
            action = SignalAction.HOLD
            reason = f"LTP {ltp} equals {self._sma_key} {sma}"

        if self._last_action.get(symbol) == action:
            return None

        self._last_action[symbol] = action
        return Signal(symbol=symbol, action=action, reason=reason)
