from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class SignalAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Signal(BaseModel):
    """Trading signal produced by a strategy."""

    symbol: str
    action: SignalAction
    reason: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
