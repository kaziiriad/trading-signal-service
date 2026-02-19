import re
from typing import Pattern

from app.models.signal import ParsedSignal


# Valid actions - must be exactly BUY or SELL
VALID_ACTIONS = {"BUY", "SELL"}

# Pre-compile patterns for performance
# Action must be BUY or SELL, instrument is 2-10 characters (forex pairs like EURUSD, GBPJPY)
# Price can be negative (edge case - validated later)
FIRST_LINE_PATTERN: Pattern = re.compile(
    r'^(BUY|SELL)\s+([A-Z]{2,10})(?:\s+@(-?\d+\.?\d*))?$',
    re.IGNORECASE
)
SL_PATTERN: Pattern = re.compile(r'^SL[:\s]+(-?\d+\.?\d*)$', re.IGNORECASE)
TP_PATTERN: Pattern = re.compile(r'^TP[:\s]+(-?\d+\.?\d*)$', re.IGNORECASE)


class ParseError(Exception):
    """Raised when signal parsing fails."""
    def __init__(self, message: str, raw_text: str):
        self.message = message
        self.raw_text = raw_text
        super().__init__(message)


def parse_signal(raw_text: str) -> ParsedSignal:
    """
    Parse multi-line trading signal into structured data.

    Expected format:
        BUY EURUSD [@1.0860]

        SL 1.0850
        TP 1.0890

    Args:
        raw_text: Raw signal text from webhook.

    Returns:
        ParsedSignal with extracted fields.

    Raises:
        ParseError: If the signal format is invalid.
    """
    if not raw_text or not raw_text.strip():
        raise ParseError("Empty signal received", raw_text or "")

    # Split into lines and filter empty ones
    lines = [line.strip() for line in raw_text.strip().split('\n') if line.strip()]

    if len(lines) < 3:
        raise ParseError(
            f"Signal must have at least 3 lines (action, SL, TP), got {len(lines)}",
            raw_text
        )

    # Parse first line: ACTION INSTRUMENT [@price]
    first_line_match = FIRST_LINE_PATTERN.match(lines[0])
    if not first_line_match:
        raise ParseError(
            f"Invalid signal format: '{lines[0]}'. Expected: ACTION INSTRUMENT [@price]",
            raw_text
        )

    action_str, instrument, price_str = first_line_match.groups()

    # Convert price if present
    entry_price = None
    if price_str:
        try:
            entry_price = float(price_str)
        except ValueError:
            raise ParseError(f"Invalid entry price: '{price_str}'", raw_text)

    # Parse remaining lines for SL and TP
    stop_loss = None
    take_profit = None

    for line in lines[1:]:
        # Try SL pattern
        sl_match = SL_PATTERN.match(line)
        if sl_match:
            try:
                stop_loss = float(sl_match.group(1))
            except ValueError:
                raise ParseError(f"Invalid stop loss value: '{sl_match.group(1)}'", raw_text)
            continue

        # Try TP pattern
        tp_match = TP_PATTERN.match(line)
        if tp_match:
            try:
                take_profit = float(tp_match.group(1))
            except ValueError:
                raise ParseError(f"Invalid take profit value: '{tp_match.group(1)}'", raw_text)
            continue

        # Unknown line
        raise ParseError(f"Unknown line in signal: '{line}'", raw_text)

    # Validate required fields were found
    if stop_loss is None:
        raise ParseError("Missing stop loss (SL) line", raw_text)

    if take_profit is None:
        raise ParseError("Missing take profit (TP) line", raw_text)

    return ParsedSignal(
        raw_text=raw_text,
        action=action_str.upper(),
        instrument=instrument.upper(),
        entry_price=entry_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
    )