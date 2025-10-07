"""
Configuration management for Text2SQL Analytics System.
Loads environment variables and provides centralized configuration.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration from environment variables."""
    
    # Project paths
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    RAW_DATA_DIR = DATA_DIR / "raw"
    SCHEMA_DIR = BASE_DIR / "schema"
    LOG_DIR = BASE_DIR / "logs"
    
    # Database configuration
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    DB_NAME: str = os.getenv("DB_NAME", "northwind")
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_READONLY_USER: str = os.getenv("DB_READONLY_USER", "readonly_user")
    DB_READONLY_PASSWORD: str = os.getenv("DB_READONLY_PASSWORD", "")
    
    # Gemini API configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    
    # Query configuration
    QUERY_TIMEOUT: int = int(os.getenv("QUERY_TIMEOUT", "5"))
    MAX_RESULT_ROWS: int = int(os.getenv("MAX_RESULT_ROWS", "1000"))
    
    # Logging configuration
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/text2sql.log")
    
    @classmethod
    def get_db_url(cls, readonly: bool = False) -> str:
        """
        Generate database connection URL.
        
        Args:
            readonly: If True, use readonly user credentials
            
        Returns:
            PostgreSQL connection URL
        """
        user = cls.DB_READONLY_USER if readonly else cls.DB_USER
        password = cls.DB_READONLY_PASSWORD if readonly else cls.DB_PASSWORD
        return f"postgresql://{user}:{password}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
    
    @classmethod
    def validate(cls) -> bool:
        """
        Validate that all required configuration is present.
        
        Returns:
            True if configuration is valid
            
        Raises:
            ValueError: If required configuration is missing
        """
        if not cls.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is required but not set")
        
        if not cls.DB_PASSWORD:
            raise ValueError("DB_PASSWORD is required but not set")
        
        # Create necessary directories
        cls.LOG_DIR.mkdir(exist_ok=True)
        cls.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.SCHEMA_DIR.mkdir(exist_ok=True)
        
        return True


# Global config instance
config = Config()

