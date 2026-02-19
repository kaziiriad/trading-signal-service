from enum import Enum


class Action(str, Enum):
    """Trading action types."""
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    """Order lifecycle statuses."""
    PENDING = "pending"
    EXECUTED = "executed"
    CLOSED = "closed"
    FAILED = "failed"


class WebSocketEventType(str, Enum):
    """WebSocket event types for real-time updates."""
    ORDER_PENDING = "order.pending"
    ORDER_EXECUTED = "order.executed"
    ORDER_CLOSED = "order.closed"
    ORDER_FAILED = "order.failed"
    ERROR = "error"