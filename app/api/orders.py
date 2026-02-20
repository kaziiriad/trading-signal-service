"""Order management API endpoints."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.repository import OrderRepository
from app.models.order import OrderListResponse, OrderResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=OrderListResponse)
async def get_orders(
    db: AsyncSession = Depends(get_db),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    """
    Get all orders with optional user filtering and pagination.

    If user_id is provided, returns only that user's orders.
    Otherwise, returns all orders (admin access).
    """
    # todo: Add authentication/authorization to check admin access
    # when user_id is not provided
    #
    # Guidance:
    # - If user_id is None, check if requester has admin role
    # - Return 403 Forbidden if not admin
    # - FastAPI Depends() can be used for auth dependency

    if user_id:
        # Get orders for specific user
        offset = (page - 1) * page_size
        orders = await OrderRepository.get_by_user(db, user_id, limit=page_size, offset=offset)
        total = len(orders)  # In production, do a COUNT query
    else:
        # Get all orders (admin only)
        # For now, return empty list - implement with auth
        orders = []
        total = 0

    order_responses = [
        OrderResponse(
            order_id=o.order_id,
            signal_id=o.signal_id,
            user_id=o.user_id,
            action=o.action,
            instrument=o.instrument,
            entry_price=o.entry_price,
            stop_loss=o.stop_loss,
            take_profit=o.take_profit,
            status=o.status,
            created_at=o.created_at,
            updated_at=o.updated_at,
            executed_at=o.executed_at,
            closed_at=o.closed_at,
            broker_order_id=o.broker_order_id,
        )
        for o in orders
    ]

    return OrderListResponse(
        orders=order_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific order."""
    order = await OrderRepository.get_by_id(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

    return OrderResponse(
        order_id=order.order_id,
        signal_id=order.signal_id,
        user_id=order.user_id,
        action=order.action,
        instrument=order.instrument,
        entry_price=order.entry_price,
        stop_loss=order.stop_loss,
        take_profit=order.take_profit,
        status=order.status,
        created_at=order.created_at,
        updated_at=order.updated_at,
        executed_at=order.executed_at,
        closed_at=order.closed_at,
        broker_order_id=order.broker_order_id,
    )