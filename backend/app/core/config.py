import os
from dotenv import load_dotenv

# Load .env from current directory (backend/)
load_dotenv()

class Config:
    KALSHI_API_KEY_ID = os.getenv("KALSHI_API_KEY_ID")
    KALSHI_PRIVATE_KEY_PATH = os.getenv("KALSHI_PRIVATE_KEY_PATH", "kalshi_private_key.pem")
    KALSHI_WS_URL = os.getenv("KALSHI_WS_URL", "wss://api.elections.kalshi.com/trade-api/ws/v2")

    @classmethod
    def validate(cls):
        if not cls.KALSHI_API_KEY_ID:
            raise ValueError("KALSHI_API_KEY_ID environment variable is not set")
        if not cls.KALSHI_PRIVATE_KEY_PATH:
            raise ValueError("KALSHI_PRIVATE_KEY_PATH environment variable is not set")
