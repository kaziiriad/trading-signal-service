from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.models.enums import Action, OrderStatus, TradeOutcome, WebSocketEventType


class OrderCreate(BaseModel):
    """Order creation request."""
    signal_id: str
    action: Action
    instrument: str
    entry_price: float | None = None
    stop_loss: float
    take_profit: float
    user_id: str | None = None


class Order(BaseModel):
    """Order with full details."""
    order_id: str = Field(default_factory=lambda: str(uuid4()))
    signal_id: str
    user_id: str
    action: Action
    instrument: str
    entry_price: float | None
    stop_loss: float
    take_profit: float
    status: OrderStatus = OrderStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    executed_at: datetime | None = None
    closed_at: datetime | None = None
    broker_order_id: str | None = None  # Order ID from mock broker

    # Performance analytics
    outcome: TradeOutcome = TradeOutcome.PENDING
    profit_loss: float | None = None  # Profit/loss in price units

    def mark_executed(self, broker_order_id: str) -> None:
        """Mark order as executed."""
        self.status = OrderStatus.EXECUTED
        self.executed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.broker_order_id = broker_order_id

    def mark_closed(self) -> None:
        """Mark order as closed."""
        self.status = OrderStatus.CLOSED
        self.closed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_failed(self, reason: str | None = None) -> None:
        """Mark order as failed."""
        self.status = OrderStatus.FAILED
        self.updated_at = datetime.utcnow()


class OrderResponse(BaseModel):
    """Order API response."""
    order_id: str
    signal_id: str
    user_id: str
    action: Action
    instrument: str
    entry_price: float | None
    stop_loss: float
    take_profit: float
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    executed_at: datetime | None
    closed_at: datetime | None
    broker_order_id: str | None
    outcome: TradeOutcome | None = None
    profit_loss: float | None = None


class OrderListResponse(BaseModel):
    """Paginated list of orders."""
    orders: list[OrderResponse]
    total: int
    page: int
    page_size: int


class WebSocketOrderEvent(BaseModel):
    """WebSocket event for order updates."""
    type: WebSocketEventType  # e.g., "order.pending", "order.executed", "order.closed"
    order_id: str
    signal_id: str
    user_id: str
    instrument: str
    action: Action
    status: OrderStatus
    entry_price: float | None
    broker_order_id: str | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)