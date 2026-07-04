from abc import ABC, abstractmethod
from app.domain.order import Order


class OrderProvider(ABC):

    @abstractmethod
    async def place_order(self, order: Order):
        pass

    @abstractmethod
    async def modify_order(self, order_id: str, **kwargs):
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str):
        pass

    @abstractmethod
    async def order_status(self, order_id: str):
        pass