from pydantic import BaseModel

from app.domain.tick import Tick


class EnrichedTick(BaseModel):
    """Tick plus computed indicator values for the algo engine."""

    tick: Tick
    indicators: dict[str, float]
