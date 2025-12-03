# Prophete Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         Browser                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  React Frontend (localhost:5173)                     │   │
│  │  - App.jsx: Main UI                                  │   │
│  │  - useKalshiWebSocket: WebSocket hook               │   │
│  └──────────────────┬──────────────────────────────────┘   │
└─────────────────────┼──────────────────────────────────────┘
                      │ WebSocket
                      │ ws://localhost:8000/ws
                      ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI Backend (localhost:8000)                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  main.py: WebSocket endpoint                         │   │
│  │  - Accepts client connections                        │   │
│  │  - Extracts ticker from user input                   │   │
│  │  - Manages Kalshi client lifecycle                   │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼─────────────────────────────────┐   │
│  │  KalshiWebSocketClient                              │   │
│  │  - connect(): Establishes WS connection             │   │
│  │  - subscribe_market_ticker(): Subscribes to market  │   │
│  │  - listen(): Yields messages from Kalshi            │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                        │
│  ┌──────────────────▼─────────────────────────────────┐   │
│  │  Auth                                                │   │
│  │  - request_headers(): Generates signed headers      │   │
│  │  - Signer: RSA-PSS signature generation             │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────┼──────────────────────────────────────┘
                      │ WebSocket (authenticated)
                      │ wss://api.elections.kalshi.com/trade-api/ws/v2
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    Kalshi API                                │
│  - Validates authentication                                  │
│  - Streams market ticker updates                             │
│  - Sends: subscribed, ticker, orderbook_delta, etc.         │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Connection Establishment

```
User clicks "Connect"
  ↓
Frontend: useKalshiWebSocket.connect(target)
  ↓
WebSocket connection to backend /ws
  ↓
Backend: websocket_endpoint() accepts connection
  ↓
Backend: Receives {target: "KXFEDCHAIRNOM-29"}
  ↓
Backend: extract_ticker() parses input
  ↓
Backend: Creates Auth instance with credentials
  ↓
Backend: Creates KalshiWebSocketClient
  ↓
Backend: client.connect() → Kalshi API
  ↓
Backend: Sends status: "connected_kalshi"
  ↓
Frontend: Updates status indicator (blue)
```

### 2. Subscription

```
Backend: client.subscribe_market_ticker(ticker)
  ↓
Sends to Kalshi: {"id": 1, "cmd": "subscribe", "params": {...}}
  ↓
Kalshi: Validates and confirms subscription
  ↓
Kalshi → Backend: {"type": "subscribed", "msg": {...}}
  ↓
Backend → Frontend: {"type": "data", "payload": {...}}
  ↓
Frontend: Updates status to "subscribed" (green, pulsing)
  ↓
Frontend: Displays message in Live Feed
```

### 3. Live Updates

```
Market activity occurs on Kalshi
  ↓
Kalshi → Backend: {"type": "ticker", "msg": {price, volume, ...}}
  ↓
Backend: async for msg in client.listen()
  ↓
Backend → Frontend: {"type": "data", "payload": {...}}
  ↓
Frontend: Appends to messages array
  ↓
Frontend: Re-renders Live Feed with new message
  ↓
Frontend: Auto-scrolls to bottom
```

## Component Responsibilities

### Backend Components

#### `app/main.py`
- **Purpose**: FastAPI application entry point
- **Responsibilities**:
  - Define WebSocket endpoint `/ws`
  - Handle client connections/disconnections
  - Orchestrate Kalshi client lifecycle
  - Forward messages between frontend and Kalshi
- **Dependencies**: Config, Auth, KalshiWebSocketClient, utils

#### `app/core/auth.py`
- **Purpose**: Kalshi API authentication
- **Responsibilities**:
  - Load RSA private key from file
  - Generate RSA-PSS signatures
  - Create authentication headers
- **Algorithm**: RSA-PSS with SHA256, DIGEST_LENGTH salt

#### `app/core/config.py`
- **Purpose**: Environment configuration
- **Responsibilities**:
  - Load .env file
  - Provide config values as class attributes
  - Validate required variables
  - Resolve private key path

#### `app/services/kalshi_client.py`
- **Purpose**: Kalshi WebSocket client
- **Responsibilities**:
  - Establish authenticated WebSocket connection
  - Subscribe to market channels
  - Yield messages from Kalshi
  - Handle connection lifecycle
- **State**: websocket, message_id

#### `app/utils.py`
- **Purpose**: Utility functions
- **Responsibilities**:
  - Extract ticker from URL or raw input
  - Parse Kalshi market URLs

### Frontend Components

#### `src/App.jsx`
- **Purpose**: Main UI component
- **Responsibilities**:
  - Render input field and connect button
  - Display connection status
  - Show live message feed
  - Auto-scroll to latest message
- **State**: target (user input)

#### `src/hooks/useKalshiWebSocket.js`
- **Purpose**: WebSocket state management
- **Responsibilities**:
  - Manage WebSocket connection
  - Track connection status
  - Store received messages
  - Provide connect/disconnect functions
- **State**: status, messages, ws (ref)

## Authentication Flow

```
1. Backend loads private key from file
   ↓
2. Generate timestamp (milliseconds)
   ↓
3. Create message: timestamp + "GET" + "/trade-api/ws/v2"
   ↓
4. Sign message with RSA-PSS (SHA256)
   ↓
5. Base64 encode signature
   ↓
6. Create headers:
   - KALSHI-ACCESS-KEY: <api_key_id>
   - KALSHI-ACCESS-SIGNATURE: <signature>
   - KALSHI-ACCESS-TIMESTAMP: <timestamp>
   ↓
7. Include headers in WebSocket handshake
   ↓
8. Kalshi validates signature
   ↓
9. Connection established (or rejected)
```

## Message Types

### Frontend → Backend
```json
{
  "target": "KXFEDCHAIRNOM-29"  // or full URL
}
```

### Backend → Frontend

**Status Update:**
```json
{
  "type": "status",
  "status": "connecting" | "connected_kalshi" | "subscribed",
  "ticker": "KXFEDCHAIRNOM-29"
}
```

**Data Message:**
```json
{
  "type": "data",
  "payload": {
    "type": "subscribed" | "ticker" | "orderbook_delta",
    "msg": { /* Kalshi message payload */ }
  }
}
```

**Error:**
```json
{
  "type": "error",
  "message": "Error description"
}
```

## Error Handling

### Backend
- Try/catch around Kalshi connection
- Send error messages to frontend
- Clean up resources in finally block
- Log errors for debugging

### Frontend
- Display errors in message feed
- Allow reconnection after errors
- Handle WebSocket disconnections gracefully
- Show connection status visually

## State Management

### Backend
- Stateless per-request (each WebSocket connection is independent)
- No shared state between connections
- Each connection has its own KalshiWebSocketClient instance

### Frontend
- Local component state (useState)
- WebSocket ref (useRef) to prevent re-renders
- Messages array grows unbounded (future: add pagination/limits)
- Status string for connection state

## Security Considerations

1. **Private Key**: Never commit to git, stored in backend/ only
2. **CORS**: Currently allows all origins (development only)
3. **Authentication**: RSA-PSS ensures request integrity
4. **Environment Variables**: Sensitive data in .env (gitignored)
5. **WebSocket**: No authentication on backend WebSocket (add in production)

## Performance Characteristics

- **Backend**: Async I/O, handles multiple concurrent connections
- **Frontend**: React re-renders on new messages (optimize with virtualization if needed)
- **WebSocket**: Persistent connection, low latency
- **Message Rate**: Depends on market activity (typically low for ticker channel)

## Scalability Notes

Current architecture is suitable for:
- Single user or small team
- Development and testing
- Low to moderate message volume

For production scale:
- Add Redis for pub/sub between backend instances
- Implement connection pooling for Kalshi
- Add rate limiting
- Use message queue for high-volume channels
- Consider serverless WebSocket (AWS API Gateway, etc.)
