"""Socket.IO service for real-time order updates using Redis pub/sub."""
import json
import logging

import redis
from socketio import AsyncServer

from app.core.config import settings
from app.models.enums import OrderStatus

logger = logging.getLogger(__name__)

# Global Socket.IO server
sio: AsyncServer | None = None

# Redis channel for order updates
REDIS_CHANNEL = "order_updates"


def get_socketio_server() -> AsyncServer:
    """
    Get or create the Socket.IO server instance.

    Returns:
        AsyncServer: The Socket.IO server instance.
    """
    global sio
    if sio is None:
        sio = AsyncServer(
            async_mode="asgi",
            cors_allowed_origins="*",
            logger=True,
            engineio_logger=True,
        )
        _register_event_handlers(sio)
        logger.info("[Socket.IO] Server created (Redis pub/sub for cross-process)")
    return sio


def _register_event_handlers(server: AsyncServer) -> None:
    """Register Socket.IO event handlers."""

    @server.event
    async def connect(sid, environ):
        """Handle client connection."""
        logger.info(f"[Socket.IO] Client connected: {sid}")
        return True

    @server.event
    async def disconnect(sid):
        """Handle client disconnection."""
        logger.info(f"[Socket.IO] Client disconnected: {sid}")


def broadcast_order_event(
    event_type: str,
    order_id: str,
    signal_id: str,
    user_id: str,
    instrument: str,
    action: str,
    status: OrderStatus,
    entry_price: float | None = None,
    broker_order_id: str | None = None,
) -> None:
    """
    Broadcast an order event via Redis pub/sub.

    This publishes to Redis channel, and the web server subscribes
    and emits to connected WebSocket clients.

    Args:
        event_type: Event type (e.g., "order.pending", "order.executed")
        order_id: Order ID
        signal_id: Original signal ID
        user_id: User ID
        instrument: Trading instrument
        action: BUY or SELL
        status: Order status
        entry_price: Entry price
        broker_order_id: Broker's order ID
    """
    # Create synchronous Redis client for publishing
    redis_client = redis.from_url(settings.redis_url, decode_responses=False)

    message = {
        "type": event_type,
        "order_id": order_id,
        "signal_id": signal_id,
        "user_id": user_id,
        "instrument": instrument,
        "action": action,
        "status": status.value,
        "entry_price": entry_price,
        "broker_order_id": broker_order_id,
    }

    try:
        # Publish to Redis channel
        redis_client.publish(REDIS_CHANNEL, json.dumps(message))
        logger.info(f"[Socket.IO] Published to Redis: {event_type} for order {order_id}")
    except Exception as e:
        logger.error(f"[Socket.IO] Failed to publish to Redis: {e}")
    finally:
        redis_client.close()


async def start_redis_listener() -> None:
    """
    Start Redis pub/sub listener in background.

    This subscribes to the Redis channel and emits messages
    to connected Socket.IO clients.

    Should be run as a background task in the web server.
    """
    import asyncio
    from redis.asyncio import Redis

    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = redis_client.pubsub()

    await pubsub.subscribe(REDIS_CHANNEL)
    logger.info(f"[Socket.IO] Subscribed to Redis channel: {REDIS_CHANNEL}")

    # Get the Socket.IO server
    server = get_socketio_server()

    try:
        async for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    # Emit to all connected Socket.IO clients
                    await server.emit("order_update", data)
                    logger.info(
                        f"[Socket.IO] Emitted to clients: {data.get('type')} "
                        f"for order {data.get('order_id')}"
                    )
                except json.JSONDecodeError as e:
                    logger.error(f"[Socket.IO] Failed to decode message: {e}")
                except Exception as e:
                    logger.error(f"[Socket.IO] Failed to emit to clients: {e}")
    except asyncio.CancelledError:
        logger.info("[Socket.IO] Redis listener cancelled")
    finally:
        await pubsub.close()
        await redis_client.close()
        logger.info("[Socket.IO] Redis listener stopped")


# TODO: Implement room-based broadcasting for user-specific updates
#
# Currently, broadcasts go to ALL connected clients.
# For a multi-user system, implement room-based broadcasting:
# - User A only receives updates for their own orders
# - Admin users can receive all updates
#
# Guidance:
# - Add endpoint: sio.enter_room(user_id, sid)
# - Modify broadcast to include user_id routing
# - Use sio.emit(..., room=user_id) for targeted updates
# - Add authentication middleware to identify users