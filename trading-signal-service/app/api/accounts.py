"""Account management API endpoints."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.repository import AccountRepository
from app.models.account import AccountCreate, AccountListResponse, AccountResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=AccountResponse, status_code=201)
async def create_account(
    account_data: AccountCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Add a broker account for a user.

    The account is used to execute trades via the broker API.
    """
    # Check if user already has an active account
    existing = await AccountRepository.get_active_by_user(db, account_data.user_id)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"User {account_data.user_id} already has an active account",
        )

    # Create account
    account = await AccountRepository.create(db, account_data)

    logger.info(f"[API] Created account {account.account_id} for user {account.user_id}")

    return AccountResponse(
        account_id=account.account_id,
        user_id=account.user_id,
        broker_name=account.broker_name,
        account_number=account.account_number,
        # Note: api_key intentionally excluded from response
        is_active=account.is_active,
        created_at=account.created_at,
        updated_at=account.updated_at,
    )


@router.get("", response_model=AccountListResponse)
async def get_accounts(
    db: AsyncSession = Depends(get_db),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    """
    Get all broker accounts with optional user filtering.

    If user_id is provided, returns only that user's accounts.
    Otherwise, returns all accounts (admin access).
    """
    # TODO: Add authentication/authorization for admin access
    # when user_id is not provided
    #
    # Guidance:
    # - Check if requester has admin role when user_id is None
    # - Return 403 Forbidden if not admin
    # - Consider using FastAPI Depends() for auth dependency

    if user_id:
        # Get accounts for specific user
        offset = (page - 1) * page_size
        accounts = await AccountRepository.get_by_user(db, user_id)
        # Apply pagination after fetching
        paginated = accounts[offset : offset + page_size]
        total = len(accounts)
    else:
        # Get all accounts (admin only)
        # For now, return empty list - implement with auth
        paginated = []
        total = 0

    account_responses = [
        AccountResponse(
            account_id=a.account_id,
            user_id=a.user_id,
            broker_name=a.broker_name,
            account_number=a.account_number,
            is_active=a.is_active,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )
        for a in paginated
    ]

    return AccountListResponse(
        accounts=account_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific broker account."""
    account = await AccountRepository.get_by_id(db, account_id)

    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")

    return AccountResponse(
        account_id=account.account_id,
        user_id=account.user_id,
        broker_name=account.broker_name,
        account_number=account.account_number,
        is_active=account.is_active,
        created_at=account.created_at,
        updated_at=account.updated_at,
    )


@router.delete("/{account_id}", status_code=204)
async def delete_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a broker account.

    This will remove the account from the system.
    """
    # Todo: Add check to prevent deleting active accounts
    #
    # Guidance:
    # - Check if account.is_active is True
    # - If active, return 400 Bad Request with error message
    # - Only allow deletion of inactive accounts
    # - This prevents accidental deletion of active trading accounts

    deleted = await AccountRepository.delete(db, account_id)

    if not deleted:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")

    logger.info(f"[API] Deleted account {account_id}")

    return None