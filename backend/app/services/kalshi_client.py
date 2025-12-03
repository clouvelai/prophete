import json
import logging
import websockets
import asyncio
from typing import List, Optional, AsyncGenerator, Dict, Any
from app.core.auth import Auth
from app.core.config import Config

logger = logging.getLogger(__name__)

class KalshiWebSocketClient:
    def __init__(self, auth: Auth, ws_url: str = Config.KALSHI_WS_URL):
        self.auth = auth
        self.ws_url = ws_url
        self.websocket = None
        self.message_id = 1

    async def connect(self):
        """
        Connects to the Kalshi WebSocket.
        This method is designed to be used as an async context manager or called directly.
        However, for context manager usage, use `async with client:` (implemented via __aenter__).
        """
        headers = self.auth.request_headers("GET", "/trade-api/ws/v2")
        logger.info(f"Connecting to {self.ws_url}")
        self.websocket = await websockets.connect(self.ws_url, additional_headers=headers)
        logger.info("Connected to Kalshi WebSocket")
        return self

    async def close(self):
        if self.websocket:
            await self.websocket.close()
            logger.info("Disconnected from Kalshi WebSocket")

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def subscribe_market_ticker(self, market_ticker: str):
        """
        Subscribe to the market ticker channel for a specific market.
        """
        if not self.websocket:
            raise RuntimeError("WebSocket is not connected")

        msg = {
            "id": self.message_id,
            "cmd": "subscribe",
            "params": {
                "channels": ["ticker"],
                "market_ticker": market_ticker
            }
        }
        self.message_id += 1
        logger.info(f"Subscribing to ticker for {market_ticker}")
        await self.websocket.send(json.dumps(msg))

    async def listen(self) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Yields messages from the WebSocket.
        """
        if not self.websocket:
            raise RuntimeError("WebSocket is not connected")

        async for message in self.websocket:
            try:
                data = json.loads(message)
                yield data
            except json.JSONDecodeError:
                logger.error(f"Failed to decode message: {message}")
