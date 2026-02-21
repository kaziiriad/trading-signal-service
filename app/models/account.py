from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class BrokerAccount(BaseModel):
    """User's broker account details."""
    account_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    broker_name: str = Field(..., description="Broker name (e.g., MetaTrader, Interactive Brokers)")
    account_number: str = Field(..., description="Account number or identifier")
    api_key: str = Field(..., description="API key for broker authentication")
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AccountCreate(BaseModel):
    """Request to create/add a broker account."""
    user_id: str
    broker_name: str
    account_number: str
    api_key: str
    # Optional: account_id will be auto-generated if not provided
    account_id: str | None = None
    is_active: bool = True


class AccountResponse(BaseModel):
    """Broker account API response."""
    account_id: str
    user_id: str
    broker_name: str
    account_number: str
    # Note: api_key is intentionally excluded from responses for security
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AccountListResponse(BaseModel):
    """Paginated list of user accounts."""
    accounts: list[AccountResponse]
    total: int
    page: int
    page_size: int