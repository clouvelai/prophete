"""
Connection Manager for Kalshi WebSocket connections.
Manages shared connections and pub/sub to multiple frontend clients.
"""
import logging
import asyncio
from typing import Dict, Set, Optional, Callable, Any
from collections import defaultdict
from app.services.kalshi_client import KalshiWebSocketClient
from app.core.auth import Auth

logger = logging.getLogger(__name__)


class KalshiConnectionManager:
    """
    Manages shared Kalshi WebSocket connections with pub/sub pattern.
    
    Architecture:
    - One Kalshi connection per market (or all markets on one connection)
    - Multiple frontend clients can subscribe to the same market
    - Messages from Kalshi are broadcast to all subscribed clients
    """
    
    def __init__(self, auth: Auth):
        self.auth = auth
        # Map: market_ticker -> KalshiWebSocketClient
        self.kalshi_connections: Dict[str, KalshiWebSocketClient] = {}
        # Map: market_ticker -> Set[callback_function]
        # Each callback is called when a message arrives for that market
        self.subscribers: Dict[str, Set[Callable[[Dict[str, Any]], None]]] = defaultdict(set)
        # Map: market_ticker -> asyncio.Task (the listen loop)
        self.listen_tasks: Dict[str, asyncio.Task] = {}
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
        
    async def subscribe(
        self, 
        market_ticker: str, 
        callback: Callable[[Dict[str, Any]], None],
        channel: str = "ticker"
    ) -> bool:
        """
        Subscribe a callback to a market ticker or trades channel.
        channel can be "ticker" or "trade".
        For trades, market_ticker can be None to subscribe to all trades.
        Returns True if subscription successful, False otherwise.
        """
        # Create subscription key: "ticker:{market}" or "trade:{market}" or "trade:all"
        if channel == "trade" and not market_ticker:
            subscription_key = "trade:all"
        else:
            subscription_key = f"{channel}:{market_ticker}"
        
        async with self._lock:
            # Add callback to subscribers
            self.subscribers[subscription_key].add(callback)
            logger.info(f"Client subscribed to {subscription_key} (total subscribers: {len(self.subscribers[subscription_key])})")
            
            # If no Kalshi connection exists for this subscription, create one
            if subscription_key not in self.kalshi_connections:
                try:
                    await self._create_connection(subscription_key, channel, market_ticker)
                except Exception as e:
                    logger.error(f"Failed to create Kalshi connection for {subscription_key}: {e}")
                    self.subscribers[subscription_key].discard(callback)
                    return False
            else:
                # Connection already exists, subscription successful
                logger.info(f"Reusing existing Kalshi connection for {subscription_key}")
                
            return True
    
    async def unsubscribe(
        self, 
        market_ticker: str, 
        callback: Callable[[Dict[str, Any]], None],
        channel: str = "ticker"
    ):
        """Unsubscribe a callback from a market ticker or trades."""
        # Create subscription key
        if channel == "trade" and not market_ticker:
            subscription_key = "trade:all"
        else:
            subscription_key = f"{channel}:{market_ticker}"
            
        async with self._lock:
            if subscription_key in self.subscribers:
                self.subscribers[subscription_key].discard(callback)
                logger.info(f"Client unsubscribed from {subscription_key} (remaining subscribers: {len(self.subscribers[subscription_key])})")
                
                # If no more subscribers, close the Kalshi connection
                if not self.subscribers[subscription_key]:
                    await self._close_connection(subscription_key)
    
    async def _create_connection(self, subscription_key: str, channel: str, market_ticker: Optional[str] = None):
        """Create and start a Kalshi connection for a market or trades."""
        logger.info(f"Creating new Kalshi connection for {subscription_key}")
        
        # Create Kalshi client
        kalshi_client = KalshiWebSocketClient(self.auth)
        
        # Connect with timeout
        try:
            await asyncio.wait_for(kalshi_client.connect(), timeout=10.0)
        except asyncio.TimeoutError:
            raise Exception("Timeout connecting to Kalshi WebSocket")
        
        # Subscribe based on channel type
        if channel == "ticker":
            await kalshi_client.subscribe_market_ticker(market_ticker)
        elif channel == "trade":
            await kalshi_client.subscribe_public_trades(market_ticker)
        else:
            raise ValueError(f"Unknown channel: {channel}")
        
        # Store connection
        self.kalshi_connections[subscription_key] = kalshi_client
        
        # Start listen task
        task = asyncio.create_task(self._listen_loop(subscription_key, kalshi_client, channel))
        self.listen_tasks[subscription_key] = task
        
        logger.info(f"Kalshi connection established and listening for {subscription_key}")
    
    async def _listen_loop(self, subscription_key: str, kalshi_client: KalshiWebSocketClient, channel: str):
        """Listen loop for a Kalshi connection, broadcasting to subscribers."""
        try:
            async for msg in kalshi_client.listen():
                msg_type = msg.get("type", "")
                
                # Determine which subscriptions should receive this message
                target_keys = []
                
                if msg_type == "ticker" and channel == "ticker":
                    # Ticker messages go to ticker subscribers
                    market = msg.get("msg", {}).get("market_ticker")
                    if market:
                        target_keys.append(f"ticker:{market}")
                
                elif msg_type == "trade" and channel == "trade":
                    # Trade messages: send to specific market subscribers AND all-trades subscribers
                    market = msg.get("msg", {}).get("market_ticker")
                    if market:
                        target_keys.append(f"trade:{market}")
                    target_keys.append("trade:all")
                
                elif msg_type in ["subscribed", "error"]:
                    # Subscription confirmations and errors go to the original subscription
                    target_keys.append(subscription_key)
                
                # Broadcast to relevant subscribers
                async with self._lock:
                    all_callbacks = set()
                    for key in target_keys:
                        if key in self.subscribers:
                            all_callbacks.update(self.subscribers[key])
                
                if all_callbacks:
                    for callback in all_callbacks:
                        try:
                            callback(msg)
                        except Exception as e:
                            logger.error(f"Error calling subscriber callback for {subscription_key}: {e}")
                else:
                    logger.debug(f"Message received for {subscription_key} but no matching subscribers")
                    
        except Exception as e:
            logger.error(f"Listen loop error for {subscription_key}: {e}")
        finally:
            # Clean up on exit
            async with self._lock:
                if subscription_key in self.kalshi_connections:
                    await self._close_connection(subscription_key)
    
    async def _close_connection(self, subscription_key: str):
        """Close a Kalshi connection for a subscription."""
        logger.info(f"Closing Kalshi connection for {subscription_key}")
        
        # Cancel listen task
        if subscription_key in self.listen_tasks:
            task = self.listen_tasks[subscription_key]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self.listen_tasks[subscription_key]
        
        # Close Kalshi connection
        if subscription_key in self.kalshi_connections:
            kalshi_client = self.kalshi_connections[subscription_key]
            try:
                await kalshi_client.close()
            except Exception as e:
                logger.error(f"Error closing Kalshi connection for {subscription_key}: {e}")
            del self.kalshi_connections[subscription_key]
        
        # Clean up subscribers
        if subscription_key in self.subscribers:
            del self.subscribers[subscription_key]
        
        logger.info(f"Kalshi connection closed for {subscription_key}")
    
    async def shutdown(self):
        """Shutdown all connections (for graceful shutdown)."""
        logger.info("Shutting down connection manager")
        async with self._lock:
            # Close all connections
            market_tickers = list(self.kalshi_connections.keys())
            for market_ticker in market_tickers:
                await self._close_connection(market_ticker)


# Global connection manager instance
_connection_manager: Optional[KalshiConnectionManager] = None


def get_connection_manager(auth: Auth) -> KalshiConnectionManager:
    """Get or create the global connection manager."""
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = KalshiConnectionManager(auth)
    return _connection_manager

