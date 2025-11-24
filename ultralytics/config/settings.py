# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Enterprise-grade configuration management with Pydantic.
Provides type-safe, validated configuration with environment variable support.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import BaseSettings, Field, validator, AnyHttpUrl


class DatabaseSettings(BaseSettings):
    """Database configuration."""

    connection_string: str = Field(
        default="sqlite:///yolov10.db",
        env="DATABASE_URL",
        description="Database connection string"
    )
    pool_size: int = Field(default=10, env="DB_POOL_SIZE", ge=1, le=100)
    pool_timeout: int = Field(default=30, env="DB_POOL_TIMEOUT", ge=1)
    echo: bool = Field(default=False, env="DB_ECHO")

    class Config:
        env_prefix = "DB_"


class APISettings(BaseSettings):
    """API server configuration."""

    host: str = Field(default="0.0.0.0", env="API_HOST")
    port: int = Field(default=8000, env="API_PORT", ge=1, le=65535)
    workers: int = Field(default=4, env="API_WORKERS", ge=1)
    reload: bool = Field(default=False, env="API_RELOAD")
    cors_origins: List[str] = Field(
        default=["*"],
        env="CORS_ORIGINS",
        description="Allowed CORS origins"
    )
    rate_limit: str = Field(
        default="100/minute",
        env="API_RATE_LIMIT",
        description="Rate limit (e.g., '100/minute')"
    )
    enable_docs: bool = Field(default=True, env="API_ENABLE_DOCS")
    docs_url: str = Field(default="/api/docs", env="API_DOCS_URL")

    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    class Config:
        env_prefix = "API_"


class SecuritySettings(BaseSettings):
    """Security configuration."""

    enable_auth: bool = Field(default=True, env="ENABLE_AUTH")
    api_key_header: str = Field(default="X-API-Key", env="API_KEY_HEADER")
    secret_key: str = Field(
        default="change-me-in-production",
        env="SECRET_KEY",
        min_length=32
    )
    access_token_expire_minutes: int = Field(
        default=30,
        env="ACCESS_TOKEN_EXPIRE_MINUTES",
        ge=1
    )
    key_vault_url: Optional[str] = Field(None, env="KEY_VAULT_URL")
    allowed_ips: List[str] = Field(default=[], env="ALLOWED_IPS")

    @validator("secret_key")
    def validate_secret_key(cls, v):
        if v == "change-me-in-production":
            import warnings
            warnings.warn(
                "Using default SECRET_KEY is insecure. "
                "Set a strong secret key in production!",
                UserWarning
            )
        return v

    @validator("allowed_ips", pre=True)
    def parse_allowed_ips(cls, v):
        if isinstance(v, str):
            return [ip.strip() for ip in v.split(",") if ip.strip()]
        return v

    class Config:
        env_prefix = "SECURITY_"


class ModelSettings(BaseSettings):
    """Model configuration."""

    model_path: str = Field(
        default="yolov10n.pt",
        env="MODEL_PATH",
        description="Path to model weights"
    )
    device: str = Field(default="cuda:0", env="DEVICE")
    batch_size: int = Field(default=16, env="BATCH_SIZE", ge=1)
    conf_threshold: float = Field(default=0.25, env="CONF_THRESHOLD", ge=0, le=1)
    iou_threshold: float = Field(default=0.45, env="IOU_THRESHOLD", ge=0, le=1)
    max_det: int = Field(default=300, env="MAX_DET", ge=1)
    imgsz: int = Field(default=640, env="IMGSZ", ge=32)
    half: bool = Field(default=False, env="HALF_PRECISION")

    @validator("conf_threshold", "iou_threshold")
    def validate_threshold(cls, v, field):
        if not 0 <= v <= 1:
            raise ValueError(f"{field.name} must be between 0 and 1")
        return v

    class Config:
        env_prefix = "MODEL_"


class ObservabilitySettings(BaseSettings):
    """Observability and monitoring configuration."""

    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")  # json or text
    log_file: Optional[str] = Field(None, env="LOG_FILE")

    # OpenTelemetry
    enable_tracing: bool = Field(default=False, env="ENABLE_TRACING")
    otlp_endpoint: Optional[str] = Field(None, env="OTLP_ENDPOINT")
    service_name: str = Field(default="yolov10", env="SERVICE_NAME")

    # Prometheus
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    prometheus_port: int = Field(default=9090, env="PROMETHEUS_PORT", ge=1, le=65535)

    # Health checks
    health_check_interval: int = Field(default=30, env="HEALTH_CHECK_INTERVAL", ge=1)

    @validator("log_level")
    def validate_log_level(cls, v):
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    @validator("log_format")
    def validate_log_format(cls, v):
        if v not in ["json", "text"]:
            raise ValueError("log_format must be 'json' or 'text'")
        return v

    class Config:
        env_prefix = "OBSERVABILITY_"


class CacheSettings(BaseSettings):
    """Caching configuration."""

    enable_cache: bool = Field(default=True, env="ENABLE_CACHE")
    cache_backend: str = Field(default="memory", env="CACHE_BACKEND")  # memory, redis
    redis_url: Optional[str] = Field(None, env="REDIS_URL")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL", ge=0)
    max_cache_size: int = Field(default=1000, env="MAX_CACHE_SIZE", ge=1)

    @validator("cache_backend")
    def validate_cache_backend(cls, v, values):
        if v not in ["memory", "redis"]:
            raise ValueError("cache_backend must be 'memory' or 'redis'")
        if v == "redis" and not values.get("redis_url"):
            raise ValueError("redis_url required when cache_backend='redis'")
        return v

    class Config:
        env_prefix = "CACHE_"


class Settings(BaseSettings):
    """Main application settings."""

    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    app_name: str = Field(default="YOLOv10 Enterprise", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")

    # Sub-configurations
    api: APISettings = Field(default_factory=APISettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    model: ModelSettings = Field(default_factory=ModelSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
    cache: CacheSettings = Field(default_factory=CacheSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)

    @validator("environment")
    def validate_environment(cls, v):
        valid_envs = ["development", "staging", "production"]
        if v not in valid_envs:
            raise ValueError(f"environment must be one of {valid_envs}")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"

    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: Application settings

    Example:
        >>> settings = get_settings()
        >>> print(settings.api.port)
        8000
    """
    return Settings()


# Convenience exports
settings = get_settings()
