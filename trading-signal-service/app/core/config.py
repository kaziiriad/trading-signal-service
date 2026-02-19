from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Trading Signal Service"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8080

    # PostgreSQL Database
    postgres_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/trading_signals"
    postgres_echo: bool = False

    # MongoDB (Activity Logs)
    mongo_url: str = "mongodb://localhost:27017"
    mongo_database: str = "trading_signals"
    mongo_collection: str = "activity_logs"

    # Redis (Celery broker + result backend)
    redis_url: str = "redis://localhost:6379/0"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    celery_task_track_started: bool = True
    celery_task_time_limit: int = 30 * 60  # 30 minutes

    # Socket.IO
    socketio_cors_allowed_origins: str = "*"
    socketio_ping_timeout: int = 60
    socketio_ping_interval: int = 25

    # Order Lifecycle (seconds)
    order_pending_to_executed_delay: float = 5.0

    # Logging
    log_level: str = "INFO"

    # Flower (Celery monitoring)
    flower_port: int = 5555


# Global settings instance
settings = Settings()