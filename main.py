import asyncio
import logging
import signal
from src.auth import Auth
from src.client import KalshiWebSocketClient
from src.config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return

    # Initialize Auth
    auth = Auth(
        access_key=Config.KALSHI_API_KEY_ID,
        private_key_path=Config.KALSHI_PRIVATE_KEY_PATH
    )

    # Initialize Client
    client = KalshiWebSocketClient(auth)

    # Handle graceful shutdown
    stop_signal = asyncio.Event()
    
    def handle_signal():
        logger.info("Received exit signal")
        stop_signal.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, handle_signal)

    try:
        async with client:
            # Subscribe to a market ticker
            # Example ticker, user can change this or we can make it configurable
            # Using a known ticker or just a placeholder. 
            # The user's request said "subscribing to the market ticker".
            # I'll use a placeholder or a common one if I knew one, but I'll use "KXHARRIS24-LSV" from docs as example.
            ticker = "KXFEDCHAIRNOM-29" 
            await client.subscribe_market_ticker(ticker)
            
            logger.info(f"Listening for updates on {ticker}...")
            
            # Create a task to listen so we can also wait for stop_signal
            listen_task = asyncio.create_task(listen_loop(client))
            
            await stop_signal.wait()
            listen_task.cancel()
            try:
                await listen_task
            except asyncio.CancelledError:
                pass
                
    except Exception as e:
        logger.error(f"An error occurred: {e}")

async def listen_loop(client):
    async for msg in client.listen():
        logger.info(f"Received: {msg}")

if __name__ == "__main__":
    asyncio.run(main())
