"""Main FastAPI application with Socket.IO support."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from socketio import ASGIApp

from app.api import webhooks, orders, accounts, analytics
from app.core.config import settings
from app.db.mongo import mongo_service
from app.db.database import init_db
from app.services.socket_service import get_socketio_server, start_redis_listener

logger = logging.getLogger(__name__)

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent


# ============================================
# Lifespan (FastAPI's built-in)
# ============================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events using FastAPI's built-in lifespan."""
    # Startup
    logger.info(f"[STARTUP] {settings.app_name} v{settings.app_version} initializing...")

    import asyncio

    # Retry logic for MongoDB connection
    max_retries = 5
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            await mongo_service.connect()
            await mongo_service.create_indexes()
            logger.info("[STARTUP] MongoDB connected")
            break
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"[STARTUP] MongoDB connection attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s...")
                await asyncio.sleep(retry_delay)
            else:
                logger.error(f"[STARTUP] MongoDB connection failed after {max_retries} attempts: {e}")

    # Initialize database tables
    try:
        await init_db()
        logger.info("[STARTUP] Database tables initialized")
    except Exception as e:
        logger.warning(f"[STARTUP] Database initialization deferred: {e}")

    # Start Redis listener for WebSocket broadcasts (background task)
    redis_listener_task = asyncio.create_task(start_redis_listener())
    logger.info("[STARTUP] Redis listener started for WebSocket broadcasts")

    logger.info("[STARTUP] All services initialized, ready to accept requests")

    yield

    # Shutdown
    logger.info("[SHUTDOWN] Closing connections...")
    redis_listener_task.cancel()
    try:
        await redis_listener_task
    except asyncio.CancelledError:
        pass
    await mongo_service.disconnect()
    logger.info("[SHUTDOWN] Shutdown complete")


# ============================================
# FastAPI App with Socket.IO
# ============================================

# Create FastAPI app with built-in lifespan
fastapi_app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend service that receives trading signals and executes trades via broker API",
    lifespan=lifespan,  # ← Built-in lifespan
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fastapi_app.include_router(webhooks.router, prefix="/webhook", tags=["Webhooks"])
fastapi_app.include_router(orders.router, prefix="/orders", tags=["Orders"])
fastapi_app.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])
fastapi_app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])


@fastapi_app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@fastapi_app.get("/socket-info")
async def socket_info():
    """Debug endpoint to check Socket.IO configuration."""
    sio = get_socketio_server()
    return {
        "socket_configured": sio is not None,
        "redis_url": settings.redis_url,
        "cors_origins": settings.socketio_cors_allowed_origins,
    }


@fastapi_app.get("/listener")
async def ws_listener():
    """Serve the WebSocket listener HTML page."""
    html_file = PROJECT_ROOT / "static" / "ws_listener.html"
    if html_file.exists():
        return FileResponse(html_file, media_type="text/html")
    return {"error": "Listener page not found"}


@fastapi_app.get("/dashboard")
async def dashboard():
    """Serve the real-time analytics dashboard."""
    html_file = PROJECT_ROOT / "static" / "dashboard.html"
    if html_file.exists():
        return FileResponse(html_file, media_type="text/html")
    return {"error": "Dashboard not found"}


# ============================================
# Socket.IO + FastAPI Composition
# ============================================

# Create Socket.IO server
sio = get_socketio_server()
logger.info("[MAIN] Socket.IO server created")

# Create Socket.IO ASGI app with FastAPI as the other app
# This follows the same pattern as the working examples
socketio_app = ASGIApp(
    socketio_server=sio,
    other_asgi_app=fastapi_app,
    socketio_path="/ws",
)

# Export socketio_app as the main app
app = socketio_app

logger.info("[MAIN] Trading Signal ASGI app initialized")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
    )