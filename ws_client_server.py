#!/usr/bin/env python3
"""WebSocket client server that connects to the trading signal service
and listens for order updates via Socket.IO.

This server:
1. Connects to the trading signal service's WebSocket endpoint
2. Listens for order_update events
3. Logs all received events

Run with:
    uv run --with python-socketio python ws_client_server.py
"""
import asyncio
import logging
import os
import signal
import sys
from datetime import datetime

import socketio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [WS-CLIENT] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class WebSocketClient:
    """Socket.IO client that connects to the trading signal service."""

    def __init__(self, server_url: str):
        self.server_url = server_url
        self.sio = socketio.AsyncClient(logger=True, engineio_logger=False)
        self._register_handlers()
        self._running = False

    def _register_handlers(self):
        """Register Socket.IO event handlers."""

        @self.sio.event
        async def connect():
            """Called when connected to server."""
            logger.info(f"✓ Connected to {self.server_url}")
            logger.info(f"  SID: {self.sio.sid}")

        @self.sio.event
        async def disconnect():
            """Called when disconnected from server."""
            logger.info("✗ Disconnected from server")

        @self.sio.event
        async def order_update(data):
            """Called when an order event is broadcast."""
            event_type = data.get("type", "unknown")
            order_id = data.get("order_id", "unknown")
            status = data.get("status", "unknown")
            instrument = data.get("instrument", "unknown")
            action = data.get("action", "unknown")

            logger.info(f"📦 Order Update:")
            logger.info(f"   Type: {event_type}")
            logger.info(f"   Order ID: {order_id}")
            logger.info(f"   Status: {status}")
            logger.info(f"   Instrument: {instrument}")
            logger.info(f"   Action: {action}")
            if data.get("entry_price"):
                logger.info(f"   Entry Price: {data['entry_price']}")
            if data.get("broker_order_id"):
                logger.info(f"   Broker Order ID: {data['broker_order_id']}")

        @self.sio.event
        async def connect_error(error):
            """Called when connection fails."""
            logger.error(f"✗ Connection failed: {error}")

    async def start(self):
        """Start the client connection."""
        self._running = True
        logger.info(f"Starting WebSocket client...")
        logger.info(f"Target: {self.server_url}")
        logger.info(f"WebSocket path: /ws")

        try:
            await self.sio.connect(
                self.server_url,
                socketio_path="/ws",
                transports=["websocket"],
                wait_timeout=10,
            )
            logger.info("Connection established, listening for events...")
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            raise

    async def stop(self):
        """Stop the client connection."""
        self._running = False
        await self.sio.disconnect()
        logger.info("Client stopped")

    async def run_forever(self):
        """Keep the client running and listening."""
        while self._running:
            await asyncio.sleep(1)


async def main():
    """Main entry point."""
    # Get server URL from environment or use default
    server_url = os.getenv(
        "SIGNAL_SERVER_URL", "http://127.0.0.1:8080"
    )

    client = WebSocketClient(server_url)

    # Setup graceful shutdown
    loop = asyncio.get_running_loop()

    def signal_handler(sig):
        logger.info(f"Received signal {sig}, shutting down...")
        asyncio.create_task(client.stop())

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda s=sig: signal_handler(s))

    try:
        await client.start()
        await client.run_forever()
    except asyncio.CancelledError:
        logger.info("Shutdown requested")
    finally:
        await client.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(0)