"""Configuration management for the Restaurant Agent."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file at project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    """Application configuration with environment variable handling."""

    # API Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Model Configuration
    PRIMARY_MODEL: str = "gemini-2.0-flash-exp"
    FALLBACK_MODEL: str = "gemini-2.5-flash"

    # Paths
    BASE_DIR: Path = Path(__file__).parent
    DATA_DIR: Path = BASE_DIR / "data"
    MEMORY_FILE: Path = DATA_DIR / "memory.json"

    # Debug mode
    DEBUG: bool = os.getenv("DEBUG", "0") == "1"

    # Rate limiting
    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 1.0  # seconds

    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration is present."""
        if not cls.GEMINI_API_KEY:
            return False
        return True

    @classmethod
    def get_api_key(cls) -> str:
        """Get the API key, raising an error if not configured."""
        if not cls.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY environment variable is not set. "
                "Please set it in your environment or .env file."
            )
        return cls.GEMINI_API_KEY

    @classmethod
    def ensure_data_dir(cls) -> None:
        """Ensure the data directory exists."""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)


# Create a singleton config instance
config = Config()
