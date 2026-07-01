"""Application configuration — 默认使用阿里云千问。"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI效率工具箱"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production-please"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/app.db"

    # LLM — 阿里云千问 DashScope
    CUSTOM_API_KEY: str = None
    CUSTOM_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    CUSTOM_MODEL: str = "qwen-max"

    # 默认模型
    DEFAULT_MODEL: str = "qwen-max"
    DEFAULT_PROVIDER: str = "custom"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 512

    # Admin
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    # 知识库
    TOP_K: int = 3
    SIMILARITY_THRESHOLD: float = 0.75

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
