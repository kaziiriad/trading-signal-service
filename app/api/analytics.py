"""Analytics API endpoints for trading statistics."""
import logging

from fastapi import APIRouter, HTTPException, Query

from app.models.analytics import StatsRequest, TradingStats
from app.services.analytics_service import calculate_trading_stats

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/stats", response_model=TradingStats)
async def get_trading_stats(
    user_id: str = Query(..., description="User ID to get statistics for"),
) -> TradingStats:
    """
    Get trading performance statistics for a user.

    Calculates:
    - Total trades, winning trades, losing trades
    - Win rate percentage
    - Win/loss ratio
    - Total profit, total loss, net profit
    - Average win/loss per trade
    - Profit factor
    - Best/worst trade

    Args:
        user_id: User ID to calculate statistics for

    Returns:
        TradingStats: Performance statistics
    """
    try:
        stats = await calculate_trading_stats(user_id)
        logger.info(f"[ANALYTICS] Generated stats for user {user_id}")
        return stats
    except Exception as e:
        logger.error(f"[ANALYTICS] Error generating stats for user {user_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate trading statistics: {str(e)}",
        )


@router.get("/health")
async def health_check():
    """Health check for analytics service."""
    return {"status": "healthy", "service": "analytics"}