# Prophete - Agent Context

## Project Purpose
Real-time Kalshi market data streaming application. Users input a market ticker/URL, we establish WebSocket connection to Kalshi, and stream live market updates to the frontend.

## Tech Stack
- **Backend**: Python 3.11, FastAPI, WebSockets, uv for deps
- **Frontend**: React 18, Vite, Tailwind CSS v3
- **Testing**: pytest with async support
- **Auth**: RSA-PSS signing for Kalshi API

## Key Files to Understand

### Backend
- `backend/app/core/auth.py` - RSA-PSS signing implementation
- `backend/app/services/kalshi_client.py` - WebSocket client for Kalshi
- `backend/app/main.py` - FastAPI app with WebSocket endpoint
- `backend/app/core/config.py` - Environment config management

### Frontend
- `frontend/src/hooks/useKalshiWebSocket.js` - WebSocket state management
- `frontend/src/App.jsx` - Main UI component

### Tests
- `backend/tests/test_client.py` - Unit tests for Kalshi client

## Development Commands

### Backend
```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm run dev
```

### Tests
```bash
cd backend
PYTHONPATH=. uv run pytest tests/ -v
```

## Architecture Flow

```
User Input → Frontend WebSocket → Backend (/ws) → Kalshi API
                ↑                                      ↓
                └──────── Real-time Updates ───────────┘
```

## Common Tasks

### Adding a New Kalshi Channel
1. Add method to `KalshiWebSocketClient` (e.g., `subscribe_orderbook`)
2. Update `backend/app/main.py` to handle new message types
3. Update frontend to display new data

### Modifying Authentication
- Edit `backend/app/core/auth.py`
- Auth uses RSA-PSS with SHA256
- Headers: KALSHI-ACCESS-KEY, KALSHI-ACCESS-SIGNATURE, KALSHI-ACCESS-TIMESTAMP

### Environment Setup
- `.env` lives in `backend/.env`
- Private key must be in `backend/kalshi_private_key.pem`
- See `backend/.env.example` for required variables

## Code Style Guidelines

### Python
- Use type hints everywhere
- Async/await for all I/O operations
- Keep functions small and focused
- Use descriptive variable names

### JavaScript/React
- Functional components only
- Custom hooks for reusable logic
- Tailwind for all styling (no inline styles)
- PropTypes or TypeScript for type safety

## Testing Philosophy
- Mock all external dependencies (WebSockets, file I/O)
- Test business logic, not implementation details
- Aim for fast, isolated unit tests
- Run tests before every commit

## Gotchas

1. **Import Paths**: Backend uses `from app.X` not `from backend.app.X`
2. **PYTHONPATH**: Tests need `PYTHONPATH=.` when run from backend/
3. **Private Key Path**: Must be relative to `backend/` directory
4. **WebSocket URL**: Frontend hardcoded to `ws://localhost:8000/ws`

## Next Steps / Roadmap

Potential features to add:
- [ ] Support for multiple simultaneous market subscriptions
- [ ] Historical data visualization
- [ ] Market search/autocomplete
- [ ] Orderbook depth chart
- [ ] Trade execution (requires additional Kalshi API integration)
- [ ] User authentication and session management
- [ ] Database for storing market snapshots
- [ ] Deployment configuration (Docker, cloud)

## Dependencies

### Python (pyproject.toml)
- websockets - WebSocket client
- cryptography - RSA signing
- python-dotenv - Environment variables
- fastapi - Web framework
- uvicorn - ASGI server

### JavaScript (frontend/package.json)
- react - UI framework
- vite - Build tool
- tailwindcss - Styling

## Debugging Tips

### Backend not connecting to Kalshi?
- Check `backend/.env` has correct KALSHI_API_KEY_ID
- Verify `kalshi_private_key.pem` exists in `backend/`
- Check backend logs for authentication errors

### Frontend not receiving messages?
- Verify backend is running on port 8000
- Check browser console for WebSocket errors
- Ensure market ticker is valid and active

### Tests failing?
- Run with `PYTHONPATH=.` from `backend/` directory
- Check that imports use `from app.X` not `from backend.app.X`
- Verify pytest-asyncio is installed
