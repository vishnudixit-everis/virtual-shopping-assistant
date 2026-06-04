"""
Application Configuration Module

Centralized configuration management using Pydantic Settings.
Supports environment variables, .env files, and secrets.
"""
from typing import Any, Dict, List, Optional, Union
from functools import lru_cache

from pydantic import AnyHttpUrl, PostgresDsn, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    # ============== Application ==============
    APP_NAME: str = "Virtual Shopping Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development, staging, production
    
    # ============== API Settings ==============
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # ============== CORS ==============
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
    ]
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v
    
    # ============== Database ==============
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "virtual_shopping"
    DATABASE_URL: Optional[str] = None
    
    @model_validator(mode="after")
    def assemble_db_url(self) -> "Settings":
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        return self
    
    # ============== Redis ==============
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    REDIS_URL: Optional[str] = None
    
    @model_validator(mode="after")
    def assemble_redis_url(self) -> "Settings":
        if not self.REDIS_URL:
            password_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
            self.REDIS_URL = f"redis://{password_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return self
    
    # ============== Vector Database ==============
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_PRODUCTS: str = "products"
    QDRANT_COLLECTION_OUTFITS: str = "outfits"
    
    # ============== Celery ==============
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # ============== AI/ML Models ==============
    # Model paths
    MODELS_DIR: str = "./ml-models"
    CLIP_MODEL_NAME: str = "openai/clip-vit-base-patch32"
    BLIP_MODEL_NAME: str = "Salesforce/blip-image-captioning-base"
    SAM_MODEL_PATH: str = "./ml-models/sam_vit_h_4b8939.pth"
    YOLO_MODEL_PATH: str = "./ml-models/yolov8n.pt"
    
    # Stable Diffusion
    SD_MODEL_ID: str = "runwayml/stable-diffusion-v1-5"
    CONTROLNET_MODEL_ID: str = "lllyasviel/control_v11p_sd15_openpose"
    
    # LLM Settings
    LLM_PROVIDER: str = "openai"  # openai, anthropic, local
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    LOCAL_LLM_URL: str = "http://localhost:11434"
    LLM_MODEL_NAME: str = "gpt-4"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2048
    
    # ============== Image Processing ==============
    MAX_IMAGE_SIZE_MB: int = 10
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/webp"]
    UPLOAD_DIR: str = "./uploads"
    PROCESSED_DIR: str = "./processed"
    
    # ============== Try-On Settings ==============
    TRYON_MAX_RESOLUTION: int = 1024
    TRYON_BATCH_SIZE: int = 4
    TRYON_USE_GPU: bool = True
    
    # ============== Recommendation Engine ==============
    REC_EMBEDDING_DIM: int = 512
    REC_TOP_K: int = 20
    REC_MIN_SIMILARITY: float = 0.5
    REC_USER_HISTORY_LIMIT: int = 100
    
    # ============== Rate Limiting ==============
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    # ============== Logging ==============
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    LOG_FILE: Optional[str] = None
    
    # ============== Monitoring ==============
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    SENTRY_DSN: Optional[str] = None


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
