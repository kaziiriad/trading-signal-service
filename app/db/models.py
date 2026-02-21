from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.enums import Action, OrderStatus, TradeOutcome


# Create PostgreSQL ENUM types
ActionEnum = PgEnum(Action, name="action", create_type=True)
OrderStatusEnum = PgEnum(OrderStatus, name="order_status", create_type=True)
TradeOutcomeEnum = PgEnum(TradeOutcome, name="trade_outcome", create_type=True)


class OrderORM(Base):
    """Orders table - stores trading orders."""
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    order_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    signal_id: Mapped[str] = mapped_column(String(100), index=True)
    user_id: Mapped[str] = mapped_column(String(100), index=True)

    # Order details
    action: Mapped[Action] = mapped_column(ActionEnum, nullable=False)
    instrument: Mapped[str] = mapped_column(String(20), nullable=False)
    entry_price: Mapped[float | None] = mapped_column(nullable=True)
    stop_loss: Mapped[float] = mapped_column(nullable=False)
    take_profit: Mapped[float] = mapped_column(nullable=False)

    # Status
    status: Mapped[OrderStatus] = mapped_column(OrderStatusEnum, default=OrderStatus.PENDING, index=True)

    # Broker
    broker_order_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Error details (if failed)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Performance analytics
    outcome: Mapped[TradeOutcome] = mapped_column(
        TradeOutcomeEnum,
        default=TradeOutcome.PENDING,
        nullable=False,
        index=True,
    )
    profit_loss: Mapped[float | None] = mapped_column(
        nullable=True,
        comment="Profit/loss in price units (pips for forex)",
    )


class AccountORM(Base):
    """Broker accounts table - stores user broker credentials."""
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    account_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(String(100), index=True)

    # Broker details
    broker_name: Mapped[str] = mapped_column(String(100), nullable=False)
    account_number: Mapped[str] = mapped_column(String(100), nullable=False)
    api_key: Mapped[str] = mapped_column(String(500), nullable=False)  # Encrypted in production

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())