"""Webhook endpoints for receiving trading signals."""
import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.signal_parser import ParseError, parse_signal
from app.core.signal_validator import ValidationError, validate_signal
from app.models.signal import ParsedSignal, SignalCreate

router = APIRouter()
logger = logging.getLogger(__name__)


class WebhookSignalRequest(BaseModel):
    """Webhook request payload for trading signals."""
    message: str = Field(..., description="Raw signal text from webhook")


class WebhookErrorResponse(BaseModel):
    """Error response for invalid signals."""
    error: str
    details: str | None = None
    raw_message: str


@router.post("/receive-signal", response_model=dict)
async def receive_signal(
    request: Request,
    background_tasks: BackgroundTasks,
    webhook_data: WebhookSignalRequest,
):
    """
    Receive trading signal from webhook and process in background.

    Expected format:
        BUY EURUSD [@1.0860]

        SL 1.0850
        TP 1.0890

    The service responds immediately with 200 OK and processes
    the signal in the background via Celery.
    """
    raw_message = webhook_data.message
    signal_id = f"signal-{uuid4().hex[:12]}"

    logger.info(f"[WEBHOOK] Received signal {signal_id}: {raw_message[:50]}...")

    try:
        # Step 1: Parse the signal text
        parsed_signal = parse_signal(raw_message)
        logger.info(f"[WEBHOOK] Signal {signal_id} parsed successfully")

        # Step 2: Validate business rules
        validated_signal = validate_signal(parsed_signal)
        logger.info(f"[WEBHOOK] Signal {signal_id} validated")

        # Step 3: Extract user_id (from request - in production, from auth token)
        # For now, we'll use a default user ID or extract from headers
        user_id = request.headers.get("X-User-ID", "default-user")

        # Step 4: Queue Celery task for background processing
        from worker.tasks import process_signal_task

        process_signal_task.delay(
            signal_id=signal_id,
            action=validated_signal.action.value,
            instrument=validated_signal.instrument,
            entry_price=validated_signal.entry_price,
            stop_loss=validated_signal.stop_loss,
            take_profit=validated_signal.take_profit,
            user_id=user_id,
        )

        logger.info(f"[WEBHOOK] Signal {signal_id} queued for processing")

        return {
            "status": "received",
            "signal_id": signal_id,
            "message": "Signal received and queued for processing",
        }

    except ParseError as e:
        logger.warning(f"[WEBHOOK] Parse error for signal {signal_id}: {e.message}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Parse error",
                "details": e.message,
                "raw_message": raw_message,
            },
        )

    except ValidationError as e:
        logger.warning(f"[WEBHOOK] Validation error for signal {signal_id}: {e.message}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Validation error",
                "details": e.message,
                "raw_message": raw_message,
            },
        )

    except Exception as e:
        logger.error(f"[WEBHOOK] Unexpected error for signal {signal_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Internal server error",
                "details": str(e),
            },
        )


@router.post("/test-signal")
async def test_signal_endpoint(webhook_data: WebhookSignalRequest):
    """
    Test endpoint for signal parsing/validation without Celery.

    Useful for testing parsing and validation logic without
    queueing background tasks.
    """
    try:
        parsed = parse_signal(webhook_data.message)
        validated = validate_signal(parsed)

        return {
            "status": "valid",
            "parsed": {
                "action": validated.action.value,
                "instrument": validated.instrument,
                "entry_price": validated.entry_price,
                "stop_loss": validated.stop_loss,
                "take_profit": validated.take_profit,
            },
        }

    except (ParseError, ValidationError) as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": type(e).__name__,
                "message": str(e),
            },
        )