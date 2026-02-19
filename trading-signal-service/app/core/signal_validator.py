from app.models.enums import Action
from app.models.signal import ParsedSignal, SignalCreate


class ValidationError(Exception):
    """Raised when signal validation fails."""
    def __init__(self, message: str, signal: ParsedSignal | SignalCreate):
        self.message = message
        self.signal = signal
        super().__init__(message)


def validate_signal(signal: ParsedSignal | SignalCreate) -> SignalCreate:
    """
    Validate trading signal against business rules.

    Business Rules:
    1. Action must be BUY or SELL (enforced by Pydantic enum)
    2. Stop Loss and Take Profit must be present (enforced by Pydantic)
    3. For BUY: Stop Loss < Take Profit
    4. For SELL: Stop Loss > Take Profit
    5. Entry price (if provided) must be reasonable distance from SL/TP

    Args:
        signal: Parsed or partially validated signal.

    Returns:
        SignalCreate: Fully validated signal ready for processing.

    Raises:
        ValidationError: If signal violates business rules.
    """
    # Rule 3: For BUY, SL must be lower than TP
    if signal.action == Action.BUY:
        if signal.stop_loss >= signal.take_profit:
            raise ValidationError(
                f"For {Action.BUY} orders, Stop Loss ({signal.stop_loss}) "
                f"must be lower than Take Profit ({signal.take_profit})",
                signal
            )

        # Entry price should be between SL and TP for BUY
        if signal.entry_price is not None:
            if not (signal.stop_loss < signal.entry_price < signal.take_profit):
                raise ValidationError(
                    f"For {Action.BUY} orders, Entry Price ({signal.entry_price}) "
                    f"should be between Stop Loss ({signal.stop_loss}) "
                    f"and Take Profit ({signal.take_profit})",
                    signal
                )

    # Rule 4: For SELL, SL must be higher than TP
    elif signal.action == Action.SELL:
        if signal.stop_loss <= signal.take_profit:
            raise ValidationError(
                f"For {Action.SELL} orders, Stop Loss ({signal.stop_loss}) "
                f"must be higher than Take Profit ({signal.take_profit})",
                signal
            )

        # Entry price should be between TP and SL for SELL
        if signal.entry_price is not None:
            if not (signal.take_profit < signal.entry_price < signal.stop_loss):
                raise ValidationError(
                    f"For {Action.SELL} orders, Entry Price ({signal.entry_price}) "
                    f"should be between Take Profit ({signal.take_profit}) "
                    f"and Stop Loss ({signal.stop_loss})",
                    signal
                )

    # Convert to SignalCreate if it's a ParsedSignal
    if isinstance(signal, ParsedSignal):
        # This will trigger Pydantic's type validation
        return SignalCreate(
            action=Action(signal.action),  # Validate it's a valid Action enum
            instrument=signal.instrument,
            entry_price=signal.entry_price,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
        )

    return signal


def validate_instrument_format(instrument: str) -> None:
    """
    Validate forex instrument format.

    Common formats: EURUSD, GBP/JPY, EUR-USD, etc.

    Args:
        instrument: Instrument name (already uppercased).

    Raises:
        ValidationError: If instrument format is invalid.
    """
    if not instrument or len(instrument) < 6:
        raise ValidationError(
            f"Invalid instrument format: '{instrument}'. "
            "Expected format like 'EURUSD' (6+ characters).",
            instrument
        )

    # Basic check: should contain letters and maybe / or -
    if not all(c.isalpha() or c in '/-.' for c in instrument):
        raise ValidationError(
            f"Invalid instrument format: '{instrument}'. "
            "Instrument should only contain letters and optional separators (/, -, .).",
            instrument
        )