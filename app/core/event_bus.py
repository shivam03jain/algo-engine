import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any


class EventBus:
    """
    Simple in-process pub/sub between pipeline stages.

    Channels: 'ticks', 'enriched', 'signals'
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable[[Any], Awaitable[None]]]] = (
            defaultdict(list)
        )

    def subscribe(self, channel: str, handler: Callable[[Any], Awaitable[None]]) -> None:
        self._subscribers[channel].append(handler)

    async def publish(self, channel: str, event: Any) -> None:
        for handler in self._subscribers[channel]:
            await handler(event)
