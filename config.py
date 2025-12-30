"""
Configuration & Secrets Management
Loads settings from environment variables for security hygiene
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # API Keys (never hardcoded)
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Database
    DATABASE_URL: str = "sqlite:///data/redteam.db"
    
    # App Settings
    APP_NAME: str = "LLM Red Team Framework"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = "change-me-in-production"
    API_TOKEN: Optional[str] = None  # Simple token auth
    
    # Defaults
    DEFAULT_MAX_TURNS: int = 5
    DEFAULT_TIMEOUT: int = 60
    
    # Model Defaults
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_MODEL: str = "claude-3-sonnet-20240229"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance"""
    return Settings()


# Quick access
settings = get_settings()
