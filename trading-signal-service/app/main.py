"""Main FastAPI application with Socket.IO support."""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import webhooks, orders, accounts
from app.core.config import settings
from app.services.socket_service import get_socketio_server

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend service that receives trading signals and executes trades via broker API",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(webhooks.router, prefix="/webhook", tags=["Webhooks"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])
app.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info(f"[STARTUP] {settings.app_name} v{settings.app_version} starting...")

    # Initialize MongoDB connection
    from app.db.mongo import mongo_service

    await mongo_service.connect()
    await mongo_service.create_indexes()

    # Initialize database tables
    from app.db.database import init_db

    await init_db()

    logger.info("[STARTUP] All services initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("[SHUTDOWN] Shutting down...")

    # Disconnect MongoDB
    from app.db.mongo import mongo_service

    await mongo_service.disconnect()

    logger.info("[SHUTDOWN] Shutdown complete")


# Mount Socket.IO
# In production, you'd use a proper ASGI server with Socket.IO
# For now, we'll add the WebSocket endpoint separately