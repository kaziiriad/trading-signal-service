"""Socket.IO service for real-time order updates."""
import logging

from socketio import AsyncServer
from socketio.redis_manager import RedisManager

from app.core.config import settings
from app.models.enums import OrderStatus

logger = logging.getLogger(__name__)

# Global Socket.IO server
sio: AsyncServer | None = None

# Global Redis manager (shared across all processes)
_redis_manager: RedisManager | None = None


def get_redis_manager() -> RedisManager:
    """
    Get or create the Redis manager for Socket.IO pub/sub.

    Returns:
        RedisManager: The Redis manager instance.
    """
    global _redis_manager
    if _redis_manager is None:
        # Create Redis manager for pub/sub between processes
        # Use default channel (no explicit channel parameter)
        _redis_manager = RedisManager(url=settings.redis_url)
        logger.info(f"[Socket.IO] Redis manager created: {settings.redis_url}")
    return _redis_manager


def get_socketio_server() -> AsyncServer:
    """
    Get or create the Socket.IO server instance.

    Returns:
        AsyncServer: The Socket.IO server instance.
    """
    global sio
    if sio is None:
        # For now, create without RedisManager to test basic WebSocket connectivity
        # We'll add RedisManager back once basic connection works
        sio = AsyncServer(
            async_mode="asgi",
            cors_allowed_origins="*",
            logger=True,  # Enable logging to debug connection issues
            engineio_logger=True,
        )
        _register_event_handlers(sio)
        logger.info("[Socket.IO] Server created (without Redis manager for testing)")
    return sio


def _register_event_handlers(server: AsyncServer) -> None:
    """Register Socket.IO event handlers."""
    # TODO: Add additional event handlers here as needed
    # Examples: error handling, custom events, etc.

    # Register connect/disconnect handlers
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
    Broadcast an order event to all connected WebSocket clients.

    Currently uses direct AsyncServer.emit() for single-process setup.
    For cross-process (worker → web), we'll need to add RedisManager back.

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
    import asyncio

    # Get the Socket.IO server
    sio = get_socketio_server()

    # For single-process setup, we can emit directly
    # In async context, we need to run the emit in an event loop
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # We're in an async context, create a task
            asyncio.create_task(sio.emit(
                "order_update",
                {
                    "type": event_type,
                    "order_id": order_id,
                    "signal_id": signal_id,
                    "user_id": user_id,
                    "instrument": instrument,
                    "action": action,
                    "status": status.value,
                    "entry_price": entry_price,
                    "broker_order_id": broker_order_id,
                },
            ))
        else:
            # We're in sync context, need to run async
            asyncio.run(sio.emit(
                "order_update",
                {
                    "type": event_type,
                    "order_id": order_id,
                    "signal_id": signal_id,
                    "user_id": user_id,
                    "instrument": instrument,
                    "action": action,
                    "status": status.value,
                    "entry_price": entry_price,
                    "broker_order_id": broker_order_id,
                },
            ))
    except Exception as e:
        logger.error(f"[Socket.IO] Failed to broadcast: {e}")

    logger.info(f"[Socket.IO] Broadcasted {event_type} for order {order_id}")


# todo: Implement room-based broadcasting for user-specific updates
#
# Currently, broadcast_order_event() sends updates to ALL connected clients.
# For a multi-user system, you should implement room-based broadcasting so:
# - User A only receives updates for their own orders
# - Admin users can receive all updates
#
# Guidance:
# - Create a room for each user: sio.enter_room(user_id, sid)
# - Modify broadcast_order_event() to accept target user_id
# - Use sio.emit(..., room=user_id) instead of global emit
# - Add an endpoint for WebSocket clients to join their user room
#
# File to modify: app/services/socket_service.py
# Look for: broadcast_order_event()
