"""Celery tasks for background signal processing."""
import asyncio
import logging
import random
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from worker.celery_app import celery_app

from app.core.mock_broker import MockBrokerError, execute_order
from app.db.database import AsyncSessionLocal
from app.db.mongo import mongo_service
from app.db.repository import AccountRepository, OrderRepository
from app.models.enums import Action, OrderStatus, TradeOutcome
from app.models.order import Order, WebSocketOrderEvent
from app.models.signal import SignalCreate
from app.services.socket_service import broadcast_order_event

logger = logging.getLogger(__name__)


@celery_app.task(name="process_signal")
def process_signal_task(
    signal_id: str,
    action: str,
    instrument: str,
    entry_price: float | None,
    stop_loss: float,
    take_profit: float,
    user_id: str,
) -> dict:
    """
    Process a trading signal in the background.

    This task:
    1. Creates an order in the database
    2. Executes the trade via mock broker
    3. Updates order status
    4. Logs activity to MongoDB
    5. Broadcasts status via WebSocket (to be integrated)

    Args:
        signal_id: Original signal ID
        action: BUY or SELL
        instrument: Trading pair
        entry_price: Optional entry price
        stop_loss: Stop loss price
        take_profit: Take profit price
        user_id: User who sent the signal

    Returns:
        dict: Order details with status
    """
    logger.info(f"[TASK] Processing signal {signal_id} for user {user_id}")

    # Import here to avoid circular imports
    from app.models.enums import Action

    # Create Order domain model
    order = Order(
        order_id=f"order-{signal_id}",
        signal_id=signal_id,
        user_id=user_id,
        action=Action(action),
        instrument=instrument,
        entry_price=entry_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        status=OrderStatus.PENDING,
    )

    # Run async database operations in sync context
    async def process():
        async with AsyncSessionLocal() as db:
            try:
                # Step 1: Create order in database
                await OrderRepository.create(db, order)
                logger.info(f"[TASK] Order {order.order_id} created in database")

                # Broadcast order created event (PENDING status)
                broadcast_order_event(
                    event_type="order.pending",
                    order_id=order.order_id,
                    signal_id=signal_id,
                    user_id=user_id,
                    instrument=instrument,
                    action=action,
                    status=OrderStatus.PENDING,
                    entry_price=entry_price,
                )

                # Step 2: Get user's active broker account
                account = await AccountRepository.get_active_by_user(db, user_id)
                if not account:
                    raise Exception(f"No active broker account found for user {user_id}")

                # Step 3: Execute trade via mock broker
                broker_order_id = execute_order(order)
                logger.info(f"[TASK] Order {order.order_id} executed by broker: {broker_order_id}")

                # Step 4: Update order status to EXECUTED
                updated_order = await OrderRepository.update_status(
                    db,
                    order.order_id,
                    OrderStatus.EXECUTED,
                    broker_order_id=broker_order_id,
                )

                # Step 5: Log activity to MongoDB
                await mongo_service.log_activity(
                    user_id=user_id,
                    action="order_executed",
                    order_id=order.order_id,
                    details=f"Executed {action} {instrument} @ {entry_price or 'MARKET'}",
                    metadata={
                        "signal_id": signal_id,
                        "broker_order_id": broker_order_id,
                        "action": action,
                        "instrument": instrument,
                        "stop_loss": stop_loss,
                        "take_profit": take_profit,
                    },
                )

                # Broadcast order executed event
                broadcast_order_event(
                    event_type="order.executed",
                    order_id=order.order_id,
                    signal_id=signal_id,
                    user_id=user_id,
                    instrument=instrument,
                    action=action,
                    status=OrderStatus.EXECUTED,
                    entry_price=entry_price,
                    broker_order_id=broker_order_id,
                )

                # Step 6: Commit transaction before scheduling next task
                await db.commit()

                # Step 7: Schedule status change to CLOSED (simulating trade completion)
                # In production, this would happen when the broker confirms the trade is closed
                # For now, we'll do it after a delay using another Celery task
                close_order_task.apply_async(
                    args=[order.order_id],
                    countdown=5,  # 5 seconds delay
                )

                return {
                    "order_id": order.order_id,
                    "status": "executed",
                    "broker_order_id": broker_order_id,
                    "message": "Order executed successfully",
                }

            except MockBrokerError as e:
                # Broker execution failed - mark order as failed
                await OrderRepository.update_status(
                    db,
                    order.order_id,
                    OrderStatus.FAILED,
                    error_message=str(e),
                )

                # Log failure to MongoDB
                await mongo_service.log_activity(
                    user_id=user_id,
                    action="order_failed",
                    order_id=order.order_id,
                    details=str(e),
                    metadata={"signal_id": signal_id},
                )

                # Broadcast order failed event
                broadcast_order_event(
                    event_type="order.failed",
                    order_id=order.order_id,
                    signal_id=signal_id,
                    user_id=user_id,
                    instrument=instrument,
                    action=action,
                    status=OrderStatus.FAILED,
                    entry_price=entry_price,
                )

                # Commit even for failed orders
                await db.commit()

                return {
                    "order_id": order.order_id,
                    "status": "failed",
                    "error": str(e),
                }

            except Exception as e:
                logger.error(f"[TASK] Error processing signal {signal_id}: {e}")
                await db.rollback()
                raise

    # Run the async function
    result = asyncio.run(process())
    return result


@celery_app.task(name="close_order")
def close_order_task(order_id: str) -> dict:
    """
    Close an order after it has been executed.

    This simulates the broker closing a trade after it completes.
    In production, this would be triggered by broker webhooks.

    Args:
        order_id: Order ID to close

    Returns:
        dict: Updated order details
    """
    logger.info(f"[TASK] Closing order {order_id}")

    async def close():
        async with AsyncSessionLocal() as db:
            # Get the order
            order = await OrderRepository.get_by_id(db, order_id)
            if not order:
                raise Exception(f"Order {order_id} not found")

            # Update status to CLOSED
            updated_order = await OrderRepository.update_status(
                db,
                order_id,
                OrderStatus.CLOSED,
            )

            # Simulate trade outcome (WIN/LOSS/PUSH) and calculate profit/loss
            #
            # This simulates whether the trade was a winner or loser.
            # We determine:
            # 1. Was it a WIN (hit Take Profit), LOSS (hit Stop Loss), or PUSH (breakeven)?
            # 2. What was the actual profit/loss amount?
            #
            # Simulation parameters: 60% win rate, 35% loss rate, 5% push rate

            # Handle None entry_price - use midpoint of SL/TP as mock entry price
            entry = order.entry_price or (order.stop_loss + order.take_profit) / 2

            # Determine outcome based on weighted random roll
            roll = random.random()
            if roll < 0.60:
                # WIN (60% chance): Hit take profit
                outcome = TradeOutcome.WIN
                if order.action == Action.BUY:
                    profit_loss = order.take_profit - entry
                else:  # SELL
                    profit_loss = entry - order.take_profit
            elif roll < 0.95:
                # LOSS (35% chance): Hit stop loss
                outcome = TradeOutcome.LOSS
                if order.action == Action.BUY:
                    profit_loss = order.stop_loss - entry  # negative value
                else:  # SELL
                    profit_loss = entry - order.stop_loss  # negative value
            else:
                # PUSH (5% chance): Breakeven
                outcome = TradeOutcome.PUSH
                profit_loss = 0.0

            # Update the order with outcome and profit/loss
            await OrderRepository.update_outcome(db, order_id, outcome, profit_loss)
            logger.info(
                f"[TASK] Order {order_id} closed: {outcome.value} "
                f"P/L: {profit_loss:.5f}"
            )

            # Log activity to MongoDB
            await mongo_service.log_activity(
                user_id=order.user_id,
                action="order_closed",
                order_id=order_id,
                details=f"Closed {order.action.value} {order.instrument}",
                metadata={
                    "instrument": order.instrument,
                    "action": order.action.value,
                    "entry_price": order.entry_price,
                    "stop_loss": order.stop_loss,
                    "take_profit": order.take_profit,
                },
            )

            # Broadcast order closed event
            broadcast_order_event(
                event_type="order.closed",
                order_id=order_id,
                signal_id=order.signal_id or "",
                user_id=order.user_id,
                instrument=order.instrument,
                action=order.action.value,
                status=OrderStatus.CLOSED,
                entry_price=order.entry_price,
                broker_order_id=order.broker_order_id,
            )

            # Commit the changes
            await db.commit()

            # Small delay to ensure all async operations complete
            await asyncio.sleep(0.1)

            return {
                "order_id": order_id,
                "status": "closed",
                "message": "Order closed successfully",
            }

    result = asyncio.run(close())
    return result


@celery_app.task(name="health_check")
def health_check_task() -> dict:
    """
    Health check task to verify Celery workers are running.

    Returns:
        dict: Health status
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }