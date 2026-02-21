"""Service for calculating trading performance statistics."""
import logging
from typing import Optional

from app.db.database import AsyncSessionLocal
from app.db.repository import OrderRepository
from app.models.analytics import TradingStats
from app.models.enums import TradeOutcome

logger = logging.getLogger(__name__)


async def calculate_trading_stats(user_id: str) -> TradingStats:
    """
    Calculate trading statistics for a user.

    Args:
        user_id: User ID to calculate stats for

    Returns:
        TradingStats: Performance statistics
    """
    async with AsyncSessionLocal() as db:
        # Get all closed orders with outcomes
        orders = await OrderRepository.get_closed_orders(db, user_id)

        # Initialize counters
        winning_trades = 0
        losing_trades = 0
        push_trades = 0
        total_profit = 0.0
        total_loss = 0.0
        best_trade = 0.0
        worst_trade = 0.0

        # Aggregate statistics
        for order in orders:
            if order.profit_loss is None:
                # Skip orders without profit_loss set
                continue

            if order.outcome == TradeOutcome.WIN:
                winning_trades += 1
                total_profit += order.profit_loss
                if order.profit_loss > best_trade:
                    best_trade = order.profit_loss
            elif order.outcome == TradeOutcome.LOSS:
                losing_trades += 1
                total_loss += abs(order.profit_loss)
                if order.profit_loss < worst_trade:
                    worst_trade = order.profit_loss
            elif order.outcome == TradeOutcome.PUSH:
                push_trades += 1

        total_trades = winning_trades + losing_trades + push_trades

        # Calculate derived metrics
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
        win_loss_ratio = (winning_trades / losing_trades) if losing_trades > 0 else (
            float(winning_trades) if winning_trades > 0 else 0.0
        )
        avg_win = (total_profit / winning_trades) if winning_trades > 0 else 0.0
        avg_loss = (total_loss / losing_trades) if losing_trades > 0 else 0.0
        profit_factor = (total_profit / total_loss) if total_loss > 0 else 0.0
        net_profit = total_profit - total_loss

        return TradingStats(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            push_trades=push_trades,
            win_rate=round(win_rate, 2),
            win_loss_ratio=round(win_loss_ratio, 2),
            total_profit=round(total_profit, 2),
            total_loss=round(total_loss, 2),
            net_profit=round(net_profit, 2),
            avg_win=round(avg_win, 2),
            avg_loss=round(avg_loss, 2),
            profit_factor=round(profit_factor, 2),
            best_trade=round(best_trade, 2),
            worst_trade=round(worst_trade, 2),
        )