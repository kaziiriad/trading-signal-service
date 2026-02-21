"""MongoDB service for activity logging."""
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings

logger = logging.getLogger(__name__)


class MongoService:
    """MongoDB service for activity logs."""

    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self) -> None:
        """Connect to MongoDB."""
        self.client = AsyncIOMotorClient(settings.mongo_url)
        self.db = self.client[settings.mongo_database]
        logger.info(f"[MongoDB] Connected to {settings.mongo_url}")

    async def disconnect(self) -> None:
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            logger.info("[MongoDB] Disconnected")

    async def create_indexes(self) -> None:
        """Create indexes for activity logs collection."""
        if self.db is None:
            return

        collection = self.db[settings.mongo_collection]

        # Index for user_id lookups
        await collection.create_index("user_id")

        # Index for order_id lookups
        await collection.create_index("order_id")

        # Compound index for user + timestamp (for user activity history)
        await collection.create_index([("user_id", 1), ("created_at", -1)])

        # TTL index - auto-delete logs after 90 days
        await collection.create_index("created_at", expireAfterSeconds=90 * 24 * 3600)

        logger.info("[MongoDB] Created indexes for activity_logs")

    async def log_activity(
        self,
        user_id: str,
        action: str,
        order_id: Optional[str] = None,
        details: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> str:
        """
        Log an activity event.

        Args:
            user_id: User who performed the action
            action: Action performed (e.g., "signal_received", "order_executed")
            order_id: Related order ID (if any)
            details: Human-readable details
            metadata: Additional structured data

        Returns:
            The inserted document ID
        """
        # Create a new client for each call to work with asyncio.run()
        # This avoids event loop issues when tasks use asyncio.run()
        client = AsyncIOMotorClient(settings.mongo_url)
        db = client[settings.mongo_database]
        collection = db[settings.mongo_collection]

        document = {
            "user_id": user_id,
            "action": action,
            "order_id": order_id,
            "details": details,
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc),
        }

        try:
            result = await collection.insert_one(document)
            logger.info(f"[MongoDB] Logged activity: {action} for user {user_id}")
            return str(result.inserted_id)
        finally:
            # Close the client to avoid connection leaks
            client.close()

    async def get_user_activities(
        self,
        user_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Get activity logs for a user."""
        if self.db is None:
            return []

        collection = self.db[settings.mongo_collection]

        cursor = (
            collection.find({"user_id": user_id})
            .sort("created_at", -1)
            .skip(offset)
            .limit(limit)
        )

        activities = await cursor.to_list(length=limit)
        return activities

    async def get_order_activities(
        self,
        order_id: str,
    ) -> list[dict[str, Any]]:
        """Get activity logs for an order."""
        if self.db is None:
            return []

        collection = self.db[settings.mongo_collection]

        cursor = (
            collection.find({"order_id": order_id})
            .sort("created_at", 1)
        )

        activities = await cursor.to_list(length=1000)
        return activities


# Global MongoDB service instance
mongo_service = MongoService()