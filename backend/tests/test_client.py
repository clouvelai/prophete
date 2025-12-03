import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.kalshi_client import KalshiWebSocketClient
from app.core.auth import Auth

@pytest.fixture
def mock_auth():
    auth = MagicMock(spec=Auth)
    auth.request_headers.return_value = {"Header": "Value"}
    return auth

@pytest.fixture
def mock_websocket():
    ws = AsyncMock()
    # Mock the async iterator for 'async for message in websocket'
    ws.__aiter__.return_value = [
        json.dumps({"type": "subscribed"}),
        json.dumps({"type": "ticker", "msg": "data"})
    ]
    return ws

@pytest.mark.asyncio
async def test_client_connection(mock_auth, mock_websocket):
    with patch("websockets.connect", new=AsyncMock(return_value=mock_websocket)) as mock_connect:
        client = KalshiWebSocketClient(mock_auth)
        async with client:
            mock_connect.assert_called_once()
            # Verify headers were requested
            mock_auth.request_headers.assert_called_with("GET", "/trade-api/ws/v2")

@pytest.mark.asyncio
async def test_subscription(mock_auth, mock_websocket):
    with patch("websockets.connect", new=AsyncMock(return_value=mock_websocket)):
        client = KalshiWebSocketClient(mock_auth)
        async with client:
            await client.subscribe_market_ticker("TEST-MARKET")
            
            # Check if send was called with correct subscription message
            expected_msg = {
                "id": 1,
                "cmd": "subscribe",
                "params": {
                    "channels": ["ticker"],
                    "market_ticker": "TEST-MARKET"
                }
            }
            # We need to check the call args of send. 
            # Since send is awaited, we check await_args or call_args
            # mock_websocket.send is an AsyncMock
            mock_websocket.send.assert_called_with(json.dumps(expected_msg))

@pytest.mark.asyncio
async def test_listen(mock_auth, mock_websocket):
    # Setup mock websocket to yield specific messages
    messages = [
        json.dumps({"type": "subscribed"}),
        json.dumps({"type": "ticker", "price": 100})
    ]
    
    # Configure the mock to act as an async iterator
    async def async_iter():
        for msg in messages:
            yield msg
            
    mock_websocket.__aiter__.side_effect = async_iter

    with patch("websockets.connect", new=AsyncMock(return_value=mock_websocket)):
        client = KalshiWebSocketClient(mock_auth)
        async with client:
            received = []
            async for msg in client.listen():
                received.append(msg)
            
            assert len(received) == 2
            assert received[0]["type"] == "subscribed"
            assert received[1]["price"] == 100
