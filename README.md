# Prophete - Kalshi WebSocket Streamer

A production-ready application for streaming real-time market data from Kalshi via WebSockets. Built with FastAPI backend and React frontend.

## 🤖 For Coding Agents

- **[Quick Context](.agent/CONTEXT.md)** - Start here for project overview
- **[Architecture](.agent/ARCHITECTURE.md)** - System design and data flow
- **[Workflows](.agent/WORKFLOWS.md)** - Common development tasks
- **[Changelog](CHANGELOG.md)** - Version history and changes

## Architecture

```
prophete/
├── backend/           # FastAPI WebSocket server
│   ├── app/
│   │   ├── core/      # Configuration and authentication
│   │   ├── services/  # Kalshi WebSocket client
│   │   ├── api/       # API endpoints (future)
│   │   └── main.py    # FastAPI application entry point
│   ├── tests/         # Backend unit tests
│   ├── .env           # Environment variables (gitignored)
│   └── kalshi_private_key.pem  # RSA private key (gitignored)
├── frontend/          # React + Vite + Tailwind UI
│   └── src/
│       ├── hooks/     # Custom React hooks
│       └── App.jsx    # Main application component
└── pyproject.toml     # Python dependencies (managed by uv)
```

## Features

- ✅ **Authenticated WebSocket Connection** to Kalshi API using RSA-PSS signing
- ✅ **Real-time Market Data Streaming** via ticker channel
- ✅ **Modern React Frontend** with custom hooks and Tailwind CSS
- ✅ **Type-safe Python Backend** with FastAPI and async/await
- ✅ **Comprehensive Unit Tests** with pytest and mocking
- ✅ **Clean Separation of Concerns** - auth, config, services, UI

## Prerequisites

- Python 3.11+
- Node.js 18+
- [uv](https://github.com/astral-sh/uv) for Python dependency management
- Kalshi API credentials (API key ID and RSA private key)

## Setup

### 1. Backend Setup

```bash
cd backend

# Copy environment template
cp .env.example .env

# Edit .env with your credentials:
# KALSHI_API_KEY_ID=your_key_id
# KALSHI_PRIVATE_KEY_PATH=kalshi_private_key.pem

# Place your Kalshi private key in backend/
# The file should be named: kalshi_private_key.pem

# Install dependencies (uv handles this automatically)
# Dependencies are defined in ../pyproject.toml
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

## Running the Application

### Start Backend (Terminal 1)

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

Backend will be available at `http://localhost:8000`

### Start Frontend (Terminal 2)

```bash
cd frontend
npm run dev
```

Frontend will be available at `http://localhost:5173`

## Usage

1. Open `http://localhost:5173` in your browser
2. Enter a Kalshi market ticker (e.g., `KXFEDCHAIRNOM-29`) or paste a full Kalshi market URL
3. Click **Connect**
4. Watch real-time market updates stream in the Live Feed

### Connection Status Indicators

- 🔴 **Disconnected** - Not connected
- 🟡 **Connected Server** - Connected to backend WebSocket
- 🔵 **Connected Kalshi** - Backend connected to Kalshi
- 🟢 **Subscribed** - Actively receiving market data

## Testing

### Backend Tests

```bash
cd backend
PYTHONPATH=. uv run pytest tests/ -v
```

All tests use mocks - no real network calls are made during testing.

## Configuration

### Backend Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `KALSHI_API_KEY_ID` | Your Kalshi API key ID | Required |
| `KALSHI_PRIVATE_KEY_PATH` | Path to RSA private key (relative to backend/) | `kalshi_private_key.pem` |
| `KALSHI_WS_URL` | Kalshi WebSocket endpoint | `wss://api.elections.kalshi.com/trade-api/ws/v2` |

### Frontend Configuration

WebSocket connection is hardcoded to `ws://localhost:8000/ws`. For production, update this in `frontend/src/hooks/useKalshiWebSocket.js`.

## Project Structure Details

### Backend

- **`app/core/auth.py`** - RSA-PSS signing implementation for Kalshi authentication
- **`app/core/config.py`** - Environment variable management and validation
- **`app/services/kalshi_client.py`** - WebSocket client for Kalshi API
- **`app/main.py`** - FastAPI application with WebSocket endpoint
- **`app/utils.py`** - Utility functions (e.g., ticker extraction from URLs)

### Frontend

- **`src/hooks/useKalshiWebSocket.js`** - Custom React hook for WebSocket management
- **`src/App.jsx`** - Main UI component with connection controls and live feed
- **`src/index.css`** - Tailwind CSS configuration

## Development Notes

### Adding New Channels

To subscribe to additional Kalshi channels (e.g., `orderbook_delta`, `trades`):

1. Update `KalshiWebSocketClient` in `backend/app/services/kalshi_client.py`
2. Add new subscription methods following the pattern of `subscribe_market_ticker`
3. Update frontend to handle new message types

### Authentication Flow

1. Backend loads RSA private key from file
2. For each WebSocket connection, generates timestamp-based signature
3. Includes `KALSHI-ACCESS-KEY`, `KALSHI-ACCESS-SIGNATURE`, `KALSHI-ACCESS-TIMESTAMP` headers
4. Kalshi validates signature and establishes authenticated connection

### Message Flow

```
User Input (Frontend)
  ↓
WebSocket to Backend (/ws)
  ↓
Backend authenticates with Kalshi
  ↓
Backend subscribes to ticker
  ↓
Kalshi streams updates
  ↓
Backend forwards to Frontend
  ↓
UI updates in real-time
```

## Troubleshooting

### "No such file or directory: kalshi_private_key.pem"

Ensure your private key is in `backend/kalshi_private_key.pem` and the path in `backend/.env` is correct.

### WebSocket connection fails

1. Check backend is running on port 8000
2. Verify `.env` credentials are correct
3. Check backend logs for authentication errors

### No messages appearing

The ticker channel is event-driven. If the market is quiet, you won't see many updates. Try a more active market or wait for market activity.

## License

MIT

## Contributing

This codebase prioritizes:
- **Simplicity** - Keep things as straightforward as possible
- **Cleanliness** - Every file has a single, clear purpose
- **Testability** - All business logic is unit tested
- **Type Safety** - Use type hints in Python, PropTypes in React
- **Documentation** - Code should be self-documenting with clear naming

When adding features, maintain these principles.
