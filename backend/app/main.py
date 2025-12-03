import logging
import json
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import Config
from app.core.auth import Auth
from app.services.kalshi_client import KalshiWebSocketClient
from app.utils import extract_ticker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Prophete Kalshi Streamer")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP, allow all. In prod, restrict to frontend URL.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Prophete Backend is running"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("Client connected to WebSocket")
    
    kalshi_client = None
    
    try:
        # Wait for the client to send the target ticker/url
        data = await websocket.receive_text()
        message = json.loads(data)
        target = message.get("target")
        
        if not target:
            await websocket.send_json({"type": "error", "message": "No target provided"})
            return

        ticker = extract_ticker(target)
        logger.info(f"Target: {target} -> Ticker: {ticker}")
        
        await websocket.send_json({"type": "status", "status": "connecting", "ticker": ticker})

        # Initialize Kalshi Client
        try:
            Config.validate()
            auth = Auth(
                access_key=Config.KALSHI_API_KEY_ID,
                private_key_path=Config.KALSHI_PRIVATE_KEY_PATH
            )
            kalshi_client = KalshiWebSocketClient(auth)
            
            await kalshi_client.connect()
            await websocket.send_json({"type": "status", "status": "connected_kalshi"})
            
            await kalshi_client.subscribe_market_ticker(ticker)
            await websocket.send_json({"type": "status", "status": "subscribed", "ticker": ticker})
            
            # Stream messages
            async for msg in kalshi_client.listen():
                await websocket.send_json({"type": "data", "payload": msg})
                
        except Exception as e:
            logger.error(f"Error connecting to Kalshi: {e}")
            await websocket.send_json({"type": "error", "message": str(e)})
            
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        if kalshi_client:
            await kalshi_client.close()
