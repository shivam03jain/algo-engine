from datetime import datetime

from pydantic import BaseModel, Field


class Tick(BaseModel):
    """Single market price update from the feed."""

    symbol: str
    ltp: float
    volume: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
