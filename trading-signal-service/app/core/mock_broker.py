import logging
from uuid import uuid4

from app.models.enums import Action
from app.models.order import Order

logger = logging.getLogger(__name__)


class MockBrokerError(Exception):
    """Exception raised when mock broker operations fail."""
    pass


def execute_order(order: Order) -> str:
    """
    Execute a trading order via the mock broker.

    This simulates broker execution by logging the trade and returning
    a fake order ID. In production, this would connect to a real broker
    API like MetaTrader.

    Args:
        order: The order to execute.

    Returns:
        The broker's order ID (fake).

    Raises:
        MockBrokerError: If the order execution fails.
    """
    try:
        # Simulate broker validation
        if order.instrument == "INVALID":
            raise MockBrokerError(f"Invalid instrument: {order.instrument}")

        # Generate fake broker order ID
        broker_order_id = f"broker-{uuid4().hex[:12]}"

        # Log the execution (simulated)
        logger.info(
            f"[MOCK BROKER] Executed {order.action.value} {order.instrument} "
            f"order_id={order.order_id} "
            f"entry={order.entry_price or 'MARKET'} "
            f"sl={order.stop_loss} "
            f"tp={order.take_profit} "
            f"broker_order_id={broker_order_id}"
        )

        return broker_order_id

    except Exception as e:
        logger.error(f"[MOCK BROKER] Failed to execute order {order.order_id}: {e}")
        raise MockBrokerError(f"Broker execution failed: {e}") from e


def validate_broker_credentials(api_key: str) -> bool:
    """
    Validate broker API credentials.

    In production, this would make a test request to the broker API.
    For mock purposes, we just check the key exists and is not empty.

    Args:
        api_key: The API key to validate.

    Returns:
        True if credentials are valid, False otherwise.
    """
    # Mock validation - just check key is not empty
    if not api_key or not api_key.strip():
        logger.warning("[MOCK BROKER] Empty API key provided")
        return False

    logger.info(f"[MOCK BROKER] Validated API key: {api_key[:8]}...")
    return True