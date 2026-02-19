import pytest

from app.core.signal_validator import ValidationError, validate_signal
from app.models.enums import Action
from app.models.signal import ParsedSignal, SignalCreate


class TestSignalValidator:
    """Tests for signal validator."""

    def test_validate_valid_buy_signal(self):
        """Test validating valid BUY signal."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
        )
        result = validate_signal(signal)

        assert result.action == Action.BUY
        assert result.stop_loss < result.take_profit

    def test_validate_valid_sell_signal(self):
        """Test validating valid SELL signal."""
        signal = SignalCreate(
            action=Action.SELL,
            instrument="GBPJPY",
            entry_price=145.50,
            stop_loss=146.00,
            take_profit=144.50,
        )
        result = validate_signal(signal)

        assert result.action == Action.SELL
        assert result.stop_loss > result.take_profit

    def test_validate_buy_without_entry_price(self):
        """Test validating BUY signal without entry price."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=None,
            stop_loss=1.0850,
            take_profit=1.0890,
        )
        result = validate_signal(signal)

        assert result.entry_price is None

    def test_validate_parsed_signal_converts_to_signal_create(self):
        """Test that ParsedSignal is converted to SignalCreate."""
        parsed = ParsedSignal(
            raw_text="BUY EURUSD\nSL 1.0850\nTP 1.0890",
            action="BUY",
            instrument="EURUSD",
            entry_price=1.0860,
            stop_loss=1.0850,
            take_profit=1.0890,
        )
        result = validate_signal(parsed)

        assert isinstance(result, SignalCreate)
        assert result.action == Action.BUY

    def test_validate_buy_sl_greater_than_tp_raises_error(self):
        """Test BUY signal with SL > TP raises error."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0900,
            stop_loss=1.0890,  # SL > TP
            take_profit=1.0850,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Stop Loss" in str(exc.value)
        assert "must be lower" in str(exc.value)

    def test_validate_buy_sl_equals_tp_raises_error(self):
        """Test BUY signal with SL == TP raises error."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=None,
            stop_loss=1.0850,
            take_profit=1.0850,  # SL == TP
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Stop Loss" in str(exc.value)

    def test_validate_sell_sl_lower_than_tp_raises_error(self):
        """Test SELL signal with SL < TP raises error."""
        signal = SignalCreate(
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=1.0800,
            stop_loss=1.0840,  # SL < TP
            take_profit=1.0860,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Stop Loss" in str(exc.value)
        assert "must be higher" in str(exc.value)

    def test_validate_buy_entry_above_tp_raises_error(self):
        """Test BUY signal with entry above TP raises error."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0900,  # Entry > TP
            stop_loss=1.0850,
            take_profit=1.0890,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Entry Price" in str(exc.value)
        assert "between" in str(exc.value)

    def test_validate_buy_entry_below_sl_raises_error(self):
        """Test BUY signal with entry below SL raises error."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0840,  # Entry < SL
            stop_loss=1.0850,
            take_profit=1.0890,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Entry Price" in str(exc.value)

    def test_validate_sell_entry_below_tp_raises_error(self):
        """Test SELL signal with entry below TP raises error."""
        signal = SignalCreate(
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=1.0830,  # Entry < TP
            stop_loss=1.0860,
            take_profit=1.0840,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Entry Price" in str(exc.value)

    def test_validate_sell_entry_above_sl_raises_error(self):
        """Test SELL signal with entry above SL raises error."""
        signal = SignalCreate(
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=1.0870,  # Entry > SL
            stop_loss=1.0860,
            take_profit=1.0840,
        )

        with pytest.raises(ValidationError) as exc:
            validate_signal(signal)

        assert "Entry Price" in str(exc.value)

    def test_validate_buy_entry_between_sl_and_tp_succeeds(self):
        """Test BUY signal with entry between SL and TP succeeds."""
        signal = SignalCreate(
            action=Action.BUY,
            instrument="EURUSD",
            entry_price=1.0870,  # SL < Entry < TP
            stop_loss=1.0850,
            take_profit=1.0890,
        )
        result = validate_signal(signal)

        assert result.entry_price == 1.0870

    def test_validate_sell_entry_between_tp_and_sl_succeeds(self):
        """Test SELL signal with entry between TP and SL succeeds."""
        signal = SignalCreate(
            action=Action.SELL,
            instrument="EURUSD",
            entry_price=1.0850,  # TP < Entry < SL
            stop_loss=1.0860,
            take_profit=1.0840,
        )
        result = validate_signal(signal)

        assert result.entry_price == 1.0850