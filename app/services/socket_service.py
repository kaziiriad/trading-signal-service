"""Socket.IO service for real-time order updates."""
import logging

from socketio import AsyncServer

from app.core.config import settings
from app.models.enums import OrderStatus

logger = logging.getLogger(__name__)

# Global Socket.IO server
sio: AsyncServer | None = None


def get_socketio_server() -> AsyncServer:
    """
    Get or create the Socket.IO server instance.

    Returns:
        AsyncServer: The Socket.IO server instance.
    """
    global sio
    if sio is None:
        # Create async Socket.IO server
        sio = AsyncServer(
            async_mode="asgi",
            cors_allowed_origins=settings.socketio_cors_allowed_origins,
            ping_timeout=settings.socketio_ping_timeout,
            ping_interval=settings.socketio_ping_interval,
        )
        _register_event_handlers(sio)
        logger.info("[Socket.IO] Server created")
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


async def broadcast_order_event(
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
    server = get_socketio_server()

    # Broadcast to all clients
    # In production, you might want to target specific rooms (user_id)
    await server.emit(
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
    )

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
