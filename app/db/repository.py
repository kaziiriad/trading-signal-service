"""Database repository layer for CRUD operations."""
import logging
from typing import Optional
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.sql import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AccountORM, OrderORM
from app.models.account import AccountCreate, BrokerAccount
from app.models.analytics import TradingStats
from app.models.enums import OrderStatus, TradeOutcome
from app.models.order import Order

logger = logging.getLogger(__name__)


class OrderRepository:
    """Repository for Order CRUD operations."""

    @staticmethod
    async def create(db: AsyncSession, order: Order) -> Order:
        """Create a new order."""

        order_orm = OrderORM(
            order_id=order.order_id,
            signal_id=order.signal_id,
            user_id=order.user_id,
            action=order.action,
            instrument=order.instrument,
            entry_price=order.entry_price,
            stop_loss=order.stop_loss,
            take_profit=order.take_profit,
            status=order.status,
            broker_order_id=order.broker_order_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(order_orm)
        await db.flush()
        logger.info(f"[DB] Created order {order.order_id}")
        return order

    @staticmethod
    async def get_by_id(db: AsyncSession, order_id: str) -> Optional[Order]:
        """Get an order by ID."""
        result = await db.execute(
            select(OrderORM).where(OrderORM.order_id == order_id)
        )
        order_orm = result.scalar_one_or_none()
        if order_orm:
            return OrderRepository._to_domain(order_orm)
        return None

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: str, limit: int = 100, offset: int = 0) -> list[Order]:
        """Get all orders for a user."""
        result = await db.execute(
            select(OrderORM)
            .where(OrderORM.user_id == user_id)
            .order_by(OrderORM.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        orders = result.scalars().all()
        return [OrderRepository._to_domain(o) for o in orders]

    @staticmethod
    async def update_status(
        db: AsyncSession,
        order_id: str,
        status: OrderStatus,
        broker_order_id: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Optional[Order]:
        """Update order status."""
        values: dict = {}
        if status == OrderStatus.EXECUTED:
            values["executed_at"] = func.now()
        if status == OrderStatus.CLOSED:
            values["closed_at"] = func.now()
        if broker_order_id:
            values["broker_order_id"] = broker_order_id
        if error_message:
            values["error_message"] = error_message
        if values:
            values["status"] = status

        result = await db.execute(
            update(OrderORM)
            .where(OrderORM.order_id == order_id)
            .values(**values)
            .returning(OrderORM)
        )
        order_orm = result.scalar_one_or_none()
        if order_orm:
            await db.flush()
            logger.info(f"[DB] Updated order {order_id} to {status}")
            return OrderRepository._to_domain(order_orm)
        return None

    @staticmethod
    async def update_outcome(
        db: AsyncSession,
        order_id: str,
        outcome: TradeOutcome,
        profit_loss: Optional[float] = None,
    ) -> Optional[Order]:
        """Update order outcome for analytics."""
        values: dict = {"outcome": outcome}
        if profit_loss is not None:
            values["profit_loss"] = profit_loss

        result = await db.execute(
            update(OrderORM)
            .where(OrderORM.order_id == order_id)
            .values(**values)
            .returning(OrderORM)
        )
        order_orm = result.scalar_one_or_none()
        if order_orm:
            await db.flush()
            logger.info(f"[DB] Updated order {order_id} outcome to {outcome}")
            return OrderRepository._to_domain(order_orm)
        return None

    @staticmethod
    async def get_closed_orders(db: AsyncSession, user_id: str) -> list[Order]:
        """Get all closed orders for a user (for analytics)."""
        result = await db.execute(
            select(OrderORM)
            .where(OrderORM.user_id == user_id)
            .where(OrderORM.status == OrderStatus.CLOSED)
            .where(OrderORM.outcome != TradeOutcome.PENDING)
            .order_by(OrderORM.closed_at.desc())
        )
        orders = result.scalars().all()
        return [OrderRepository._to_domain(o) for o in orders]

    @staticmethod
    def _to_domain(orm: OrderORM) -> Order:
        """Convert ORM to domain model."""
        from app.models.order import Order

        return Order(
            order_id=orm.order_id,
            signal_id=orm.signal_id,
            user_id=orm.user_id,
            action=orm.action,
            instrument=orm.instrument,
            entry_price=orm.entry_price,
            stop_loss=orm.stop_loss,
            take_profit=orm.take_profit,
            status=orm.status,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
            executed_at=orm.executed_at,
            closed_at=orm.closed_at,
            broker_order_id=orm.broker_order_id,
            outcome=orm.outcome,
            profit_loss=orm.profit_loss,
        )


class AccountRepository:
    """Repository for Account CRUD operations."""

    @staticmethod
    async def create(db: AsyncSession, account_data: AccountCreate) -> BrokerAccount:
        """Create a new broker account."""
        # Generate account_id if not provided
        if account_data.account_id is None:
            from uuid import uuid4
            account_id = str(uuid4())
        else:
            account_id = account_data.account_id

        account_orm = AccountORM(
            account_id=account_id,
            user_id=account_data.user_id,
            broker_name=account_data.broker_name,
            account_number=account_data.account_number,
            api_key=account_data.api_key,
            is_active=account_data.is_active,
        )
        db.add(account_orm)
        await db.flush()
        logger.info(f"[DB] Created account {account_orm.account_id}")
        return BrokerAccount(
            account_id=account_orm.account_id,
            user_id=account_orm.user_id,
            broker_name=account_orm.broker_name,
            account_number=account_orm.account_number,
            api_key=account_orm.api_key,
            is_active=account_orm.is_active,
            created_at=account_orm.created_at,
            updated_at=account_orm.updated_at,
        )

    @staticmethod
    async def get_by_id(db: AsyncSession, account_id: str) -> Optional[BrokerAccount]:
        """Get an account by ID."""
        result = await db.execute(
            select(AccountORM).where(AccountORM.account_id == account_id)
        )
        account_orm = result.scalar_one_or_none()
        if account_orm:
            return AccountRepository._to_domain(account_orm)
        return None

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: str) -> list[BrokerAccount]:
        """Get all accounts for a user."""
        result = await db.execute(
            select(AccountORM)
            .where(AccountORM.user_id == user_id)
            .order_by(AccountORM.created_at.desc())
        )
        accounts = result.scalars().all()
        return [AccountRepository._to_domain(a) for a in accounts]

    @staticmethod
    async def get_active_by_user(db: AsyncSession, user_id: str) -> Optional[BrokerAccount]:
        """Get the active account for a user."""
        result = await db.execute(
            select(AccountORM)
            .where(AccountORM.user_id == user_id)
            .where(AccountORM.is_active == True)
            .order_by(AccountORM.created_at.desc())
        )
        account_orm = result.scalar_one_or_none()
        if account_orm:
            return AccountRepository._to_domain(account_orm)
        return None

    @staticmethod
    async def delete(db: AsyncSession, account_id: str) -> bool:
        """Delete an account."""
        result = await db.execute(
            delete(AccountORM).where(AccountORM.account_id == account_id)
        )
        await db.flush()
        if result.rowcount > 0:
            logger.info(f"[DB] Deleted account {account_id}")
            return True
        return False

    @staticmethod
    def _to_domain(orm: AccountORM) -> BrokerAccount:
        """Convert ORM to domain model."""
        return BrokerAccount(
            account_id=orm.account_id,
            user_id=orm.user_id,
            broker_name=orm.broker_name,
            account_number=orm.account_number,
            api_key=orm.api_key,
            is_active=orm.is_active,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
        )