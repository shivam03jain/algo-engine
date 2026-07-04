from datetime import date
from enum import Enum

from pydantic import BaseModel


class InstrumentSegment(str, Enum):
    """Fyers symbol master file segments."""

    NSE_CM = "NSE_CM"
    NSE_FO = "NSE_FO"
    BSE_CM = "BSE_CM"
    BSE_FO = "BSE_FO"


class Instrument(BaseModel):
    """
    Normalized instrument from Fyers symbol master.

    One row = one tradable symbol (equity, future, or option).
    """

    symbol: str
    name: str
    segment: InstrumentSegment
    underlying: str | None = None
    expiry_timestamp: int | None = None
    option_type: str | None = None
    strike_price: float | None = None
    lot_size: int = 1
    tick_size: float = 0.01
    isin: str | None = None
    trade_status: int = 1
    last_update: date | None = None
    exchange_name: str | None = None

    @property
    def is_equity(self) -> bool:
        return self.segment == InstrumentSegment.NSE_CM and self.symbol.endswith("-EQ")

    @property
    def is_future(self) -> bool:
        return self.option_type in (None, "XX") and "FUT" in self.symbol

    @property
    def is_option(self) -> bool:
        return self.option_type in ("CE", "PE")
