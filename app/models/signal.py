from pydantic import BaseModel, Field, field_validator

from app.models.enums import Action


class SignalCreate(BaseModel):
    """Trading signal received from webhook."""
    action: Action
    instrument: str = Field(..., min_length=1, description="Trading instrument (e.g., EURUSD)")
    entry_price: float | None = Field(None, gt=0, description="Entry price, None for market order")
    stop_loss: float = Field(..., gt=0, description="Stop loss price")
    take_profit: float = Field(..., gt=0, description="Take profit price")

    @field_validator("instrument")
    @classmethod
    def uppercase_instrument(cls, v: str) -> str:
        """Normalize instrument to uppercase."""
        return v.upper()

    @field_validator("entry_price")
    @classmethod
    def validate_entry_price_digits(cls, v: float | None) -> float | None:
        """Validate entry price has reasonable precision (max 5 decimals)."""
        if v is not None:
            # Check for reasonable forex precision (typically 2-5 decimals)
            decimals = len(str(v).split(".")[-1]) if "." in str(v) else 0
            if decimals > 5:
                raise ValueError("Entry price cannot have more than 5 decimal places")
        return v

    @field_validator("stop_loss", "take_profit")
    @classmethod
    def validate_price_digits(cls, v: float) -> float:
        """Validate SL/TP have reasonable precision (max 5 decimals)."""
        decimals = len(str(v).split(".")[-1]) if "." in str(v) else 0
        if decimals > 5:
            raise ValueError("Price cannot have more than 5 decimal places")
        return v


class SignalResponse(BaseModel):
    """Signal representation after processing."""
    signal_id: str
    action: Action
    instrument: str
    entry_price: float | None
    stop_loss: float
    take_profit: float
    status: str


class ParsedSignal(BaseModel):
    """Raw parsed signal before validation."""
    raw_text: str
    action: str | None = None
    instrument: str | None = None
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None