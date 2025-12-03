import logging
import json
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import Config
from app.core.auth import Auth
from app.services.connection_manager import get_connection_manager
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
    
    connection_id = id(websocket)
    ticker = None
    callback = None
    subscription_type = "ticker"  # Default
    
    try:
        # Wait for the client to send the subscription request
        data = await websocket.receive_text()
        message = json.loads(data)
        
        # Support both ticker and trade subscriptions
        subscription_type = message.get("type", "ticker")  # "ticker" or "trade"
        target = message.get("target")  # Market ticker (optional for trades)
        
        if subscription_type == "ticker" and not target:
            await websocket.send_json({"type": "error", "message": "No target provided for ticker subscription"})
            return

        ticker = extract_ticker(target) if target else None
        logger.info(f"Client {connection_id}: Subscription type={subscription_type}, target={target}, ticker={ticker}")
        
        await websocket.send_json({"type": "status", "status": "connecting", "subscription_type": subscription_type, "ticker": ticker})

        # Get connection manager
        try:
            Config.validate()
            auth = Auth(
                access_key=Config.KALSHI_API_KEY_ID,
                private_key_path=Config.KALSHI_PRIVATE_KEY_PATH
            )
            connection_manager = get_connection_manager(auth)
            
            await websocket.send_json({"type": "status", "status": "connected_kalshi"})
            
            # Define callback for messages from Kalshi
            # Use a queue to handle async message sending
            message_queue = asyncio.Queue()
            subscription_confirmed = False
            
            def message_callback(msg: dict):
                """Callback to queue messages from Kalshi for this frontend client."""
                nonlocal subscription_confirmed
                # Put message in queue (non-blocking)
                try:
                    message_queue.put_nowait(msg)
                except asyncio.QueueFull:
                    logger.warning(f"Client {connection_id}: Message queue full, dropping message")
            
            callback = message_callback
            
            # Task to process messages from queue and send to client
            async def message_processor():
                nonlocal subscription_confirmed
                while True:
                    try:
                        msg = await message_queue.get()
                        msg_type = msg.get("type", "")
                        
                        # Handle subscription confirmation
                        if msg_type == "subscribed":
                            subscription_confirmed = True
                            logger.info(f"Client {connection_id}: Subscription confirmed for {ticker}")
                            await websocket.send_json({"type": "status", "status": "subscribed", "ticker": ticker})
                            await websocket.send_json({"type": "data", "payload": msg})
                        
                        # Handle ticker updates
                        elif msg_type == "ticker":
                            if not subscription_confirmed:
                                logger.warning(f"Client {connection_id}: Received ticker update before subscription confirmation")
                            await websocket.send_json({"type": "data", "payload": msg})
                        
                        # Handle trade updates
                        elif msg_type == "trade":
                            if not subscription_confirmed:
                                logger.warning(f"Client {connection_id}: Received trade update before subscription confirmation")
                            await websocket.send_json({"type": "data", "payload": msg})
                        
                        # Handle errors
                        elif msg_type == "error":
                            logger.error(f"Client {connection_id}: Kalshi error: {msg}")
                            await websocket.send_json({"type": "error", "message": f"Kalshi error: {msg.get('msg', 'Unknown error')}"})
                        
                        # Forward other message types
                        else:
                            logger.debug(f"Client {connection_id}: Forwarding message type '{msg_type}'")
                            await websocket.send_json({"type": "data", "payload": msg})
                            
                    except (WebSocketDisconnect, RuntimeError) as e:
                        logger.info(f"Client {connection_id}: Disconnected while sending message: {e}")
                        break
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"Client {connection_id}: Error processing message: {e}")
            
            processor_task = asyncio.create_task(message_processor())
            
            # Subscribe based on subscription type
            if subscription_type == "ticker":
                success = await connection_manager.subscribe(ticker, callback, channel="ticker")
                if not success:
                    await websocket.send_json({"type": "error", "message": "Failed to subscribe to ticker"})
                    return
                logger.info(f"Client {connection_id}: Successfully subscribed to ticker for {ticker}")
            elif subscription_type == "trade":
                success = await connection_manager.subscribe(ticker, callback, channel="trade")
                if not success:
                    await websocket.send_json({"type": "error", "message": "Failed to subscribe to trades"})
                    return
                trade_desc = f"for {ticker}" if ticker else "for all markets"
                logger.info(f"Client {connection_id}: Successfully subscribed to trades {trade_desc}")
            else:
                await websocket.send_json({"type": "error", "message": f"Unknown subscription type: {subscription_type}"})
                return
            
            # Keep connection alive - wait for disconnect
            try:
                while True:
                    # Wait for client messages (or disconnect)
                    data = await websocket.receive_text()
                    # Client can send ping or unsubscribe messages here if needed
                    logger.debug(f"Client {connection_id}: Received client message: {data}")
            except WebSocketDisconnect:
                logger.info(f"Client {connection_id}: Disconnected")
            finally:
                # Cancel message processor
                processor_task.cancel()
                try:
                    await processor_task
                except asyncio.CancelledError:
                    pass
                
        except Exception as e:
            logger.error(f"Client {connection_id}: Error: {e}", exc_info=True)
            try:
                await websocket.send_json({"type": "error", "message": str(e)})
            except:
                pass
            
    except WebSocketDisconnect:
        logger.info(f"Client {connection_id}: Disconnected early")
    except Exception as e:
        logger.error(f"Client {connection_id}: Unexpected error: {e}", exc_info=True)
    finally:
        # Unsubscribe on disconnect
        if callback and (ticker or subscription_type == "trade"):
            try:
                Config.validate()
                auth = Auth(
                    access_key=Config.KALSHI_API_KEY_ID,
                    private_key_path=Config.KALSHI_PRIVATE_KEY_PATH
                )
                connection_manager = get_connection_manager(auth)
                await connection_manager.unsubscribe(ticker, callback, channel=subscription_type)
                logger.info(f"Client {connection_id}: Unsubscribed from {subscription_type} {ticker or '(all)'}")
            except Exception as e:
                logger.error(f"Client {connection_id}: Error unsubscribing: {e}")
