import pytest

from app.core.mock_broker import MockBrokerError, execute_order, validate_broker_credentials
from app.models.enums import Action, OrderStatus
from app.models.order import Order


class TestMockBroker:
    """Tests for mock broker execution."""

    def test_execute_order_returns_broker_id(self):
        """Test that executing an order returns a broker order ID."""
        order = Order(
            order_id="order-123",
            signal_id="signal-456",
            user_id="user-789",
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
            status=OrderStatus.PENDING,
        )

        broker_order_id = execute_order(order)

        assert broker_order_id is not None
        assert isinstance(broker_order_id, str)
        assert broker_order_id.startswith("broker-")
        assert len(broker_order_id) == 19  # "broker-" + 12 hex chars

    def test_execute_order_without_entry_price(self):
        """Test executing order without entry price (market order)."""
        order = Order(
            order_id="order-124",
            signal_id="signal-456",
            user_id="user-789",
            action=Action.SELL,
            instrument="GBPJPY",
            entry_price=None,
            stop_loss=146.00,
            take_profit=144.50,
            status=OrderStatus.PENDING,
        )

        broker_order_id = execute_order(order)

        assert broker_order_id.startswith("broker-")

    def test_execute_order_with_invalid_instrument_fails(self):
        """Test that executing order with INVALID instrument fails."""
        order = Order(
            order_id="order-125",
            signal_id="signal-456",
            user_id="user-789",
            action=Action.BUY,
            instrument="INVALID",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
            status=OrderStatus.PENDING,
        )

        with pytest.raises(MockBrokerError) as exc:
            execute_order(order)

        assert "Invalid instrument" in str(exc.value)

    def test_execute_order_different_actions(self):
        """Test executing orders with BUY and SELL actions."""
        buy_order = Order(
            order_id="order-buy",
            signal_id="signal-1",
            user_id="user-1",
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
            status=OrderStatus.PENDING,
        )

        sell_order = Order(
            order_id="order-sell",
            signal_id="signal-2",
            user_id="user-1",
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0890,
            take_profit=1.0850,
            status=OrderStatus.PENDING,
        )

        buy_broker_id = execute_order(buy_order)
        sell_broker_id = execute_order(sell_order)

        assert buy_broker_id.startswith("broker-")
        assert sell_broker_id.startswith("broker-")
        assert buy_broker_id != sell_broker_id  # Different IDs

    def test_execute_order_different_instruments(self):
        """Test executing orders for different instruments."""
        instruments = ["EURUSD", "GBPJPY", "USDJPY", "AUDUSD"]

        broker_ids = []
        for instrument in instruments:
            order = Order(
                order_id=f"order-{instrument}",
                signal_id="signal-1",
                user_id="user-1",
                action=Action.BUY,
                instrument=instrument,
                entry_price=1.0,
                stop_loss=0.9,
                take_profit=1.1,
                status=OrderStatus.PENDING,
            )
            broker_id = execute_order(order)
            broker_ids.append(broker_id)

        # All should succeed with unique IDs
        assert len(broker_ids) == len(instruments)
        assert len(set(broker_ids)) == len(instruments)  # All unique

    def test_execute_order_returns_unique_ids(self):
        """Test that each execution returns a unique broker ID."""
        order = Order(
            order_id="order-123",
            signal_id="signal-456",
            user_id="user-789",
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
            status=OrderStatus.PENDING,
        )

        # Execute same order multiple times
        broker_ids = [execute_order(order) for _ in range(10)]

        # All IDs should be unique
        assert len(set(broker_ids)) == 10

    def test_execute_order_with_zero_price(self):
        """Test executing order with zero price (edge case)."""
        order = Order(
            order_id="order-zero",
            signal_id="signal-1",
            user_id="user-1",
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=0.0,
            stop_loss=0.0,
            take_profit=0.0,
            status=OrderStatus.PENDING,
        )

        broker_order_id = execute_order(order)

        assert broker_order_id.startswith("broker-")

    def test_execute_order_with_negative_price(self):
        """Test executing order with negative price (edge case)."""
        order = Order(
            order_id="order-neg",
            signal_id="signal-1",
            user_id="user-1",
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=-1.0860,
            stop_loss=-1.0850,
            take_profit=-1.0890,
            status=OrderStatus.PENDING,
        )

        broker_order_id = execute_order(order)

        assert broker_order_id.startswith("broker-")


class TestBrokerCredentialsValidation:
    """Tests for broker API key validation."""

    def test_validate_valid_api_key(self):
        """Test validating a valid API key."""
        assert validate_broker_credentials("valid-api-key-12345") is True

    def test_validate_empty_api_key_fails(self):
        """Test that empty API key fails validation."""
        assert validate_broker_credentials("") is False

    def test_validate_whitespace_api_key_fails(self):
        """Test that whitespace-only API key fails validation."""
        assert validate_broker_credentials("   ") is False

    def test_validate_none_api_key_fails(self):
        """Test that None API key fails validation."""
        assert validate_broker_credentials(None) is False

    def test_validate_api_key_with_special_chars(self):
        """Test validating API key with special characters."""
        # Mock validation accepts any non-empty string
        assert validate_broker_credentials("key-!@#$%^&*()_+") is True

    def test_validate_long_api_key(self):
        """Test validating a long API key."""
        long_key = "x" * 500
        assert validate_broker_credentials(long_key) is True