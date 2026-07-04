from enum import Enum

from pydantic import BaseModel


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class Order(BaseModel):
    """
    Domain model for a trade order.

    Used by OrderProvider when placing/modifying orders.
    Keeping it as a Pydantic model gives us validation for free
    (e.g. quantity must be positive, price required for LIMIT orders).
    """

    symbol: str
    side: OrderSide
    quantity: int
    order_type: OrderType = OrderType.MARKET
    price: float | None = None
