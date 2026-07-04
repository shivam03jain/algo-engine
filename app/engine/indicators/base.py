from abc import ABC, abstractmethod

from app.domain.tick import Tick


class Indicator(ABC):
    """Computes one indicator value from a stream of ticks."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def update(self, tick: Tick) -> float | None:
        """
        Feed a tick and return the indicator value.
        Returns None until enough data is available (e.g. warmup period).
        """
        pass
