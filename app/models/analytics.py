"""Analytics models for performance statistics."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TradingStats(BaseModel):
    """Performance statistics for a user's trading activity."""

    # Trade counts
    total_trades: int = Field(description="Total number of closed trades")
    winning_trades: int = Field(description="Number of profitable trades")
    losing_trades: int = Field(description="Number of unprofitable trades")
    push_trades: int = Field(default=0, description="Number of breakeven trades")

    # Win rate metrics
    win_rate: float = Field(description="Win rate as percentage (0-100)")
    win_loss_ratio: float = Field(
        description="Ratio of wins to losses (wins / losses)"
    )

    # Profit/loss metrics (in pips or price units)
    total_profit: float = Field(default=0.0, description="Sum of all winning trade profits")
    total_loss: float = Field(default=0.0, description="Sum of all losing trade losses")
    net_profit: float = Field(default=0.0, description="Net profit (total_profit - total_loss)")

    # Average metrics
    avg_win: float = Field(default=0.0, description="Average profit per winning trade")
    avg_loss: float = Field(default=0.0, description="Average loss per losing trade")

    # Risk/reward metrics
    profit_factor: float = Field(
        default=0.0,
        description="Profit factor (total_profit / abs(total_loss))"
    )

    # Additional stats
    best_trade: float = Field(default=0.0, description="Highest single trade profit")
    worst_trade: float = Field(default=0.0, description="Highest single trade loss")

    # Timestamp
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


class StatsRequest(BaseModel):
    """Request for trading statistics."""

    user_id: str = Field(description="User ID to get statistics for")