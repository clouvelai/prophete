# Development Workflows

## Running the Full Stack

```bash
# Terminal 1 - Backend
cd backend
uv run uvicorn app.main:app --reload --port 8000

# Terminal 2 - Frontend  
cd frontend
npm run dev

# Open http://localhost:5173
```

## Testing Workflow

```bash
# Run all tests
cd backend
PYTHONPATH=. uv run pytest tests/ -v

# Run specific test
PYTHONPATH=. uv run pytest tests/test_client.py::test_subscription -v

# Run with coverage
PYTHONPATH=. uv run pytest tests/ --cov=app --cov-report=html
```

## Adding a New Feature

1. **Write tests first** in `backend/tests/`
2. **Implement backend logic** in appropriate module
3. **Update frontend** if UI changes needed
4. **Run tests** to verify
5. **Manual test** in browser
6. **Commit** with descriptive message

## Code Quality Checks

```bash
# Python formatting (if using)
cd backend
uv run black app/ tests/

# Python linting (if using)
uv run ruff check app/ tests/

# Frontend linting
cd frontend
npm run lint
```

## Debugging

### Backend Debugging
```bash
# Add breakpoints with:
import pdb; pdb.set_trace()

# Or use logging:
import logging
logger = logging.getLogger(__name__)
logger.info("Debug message")
```

### Frontend Debugging
- Use React DevTools browser extension
- Check browser console for errors
- Add `console.log()` statements
- Use Network tab to inspect WebSocket messages

## Deployment Preparation

```bash
# Build frontend for production
cd frontend
npm run build

# Test production build locally
npm run preview

# Backend production server
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Environment Management

### Backend
```bash
# Add new dependency
uv add package-name

# Add dev dependency
uv add --dev package-name

# Update dependencies
uv lock --upgrade
```

### Frontend
```bash
# Add dependency
npm install package-name

# Add dev dependency
npm install -D package-name

# Update dependencies
npm update
```

## Common Issues & Solutions

### "Module not found: app"
- Ensure you're running from `backend/` directory
- Use `PYTHONPATH=.` when running tests

### WebSocket connection refused
- Check backend is running on port 8000
- Verify no firewall blocking localhost connections

### Tailwind styles not applying
- Ensure `tailwind.config.js` content paths are correct
- Check `postcss.config.js` is properly configured
- Restart dev server after config changes

## Git Workflow

```bash
# Before starting work
git pull origin main

# Create feature branch (optional)
git checkout -b feature/your-feature-name

# Make changes, then:
git add -A
git status  # Review changes
git commit -m "feat: descriptive message"

# Push to remote
git push origin main
```

## Performance Monitoring

### Backend
- Monitor WebSocket connection count
- Track message throughput
- Watch for memory leaks in long-running connections

### Frontend
- Use React DevTools Profiler
- Monitor WebSocket message queue
- Check for unnecessary re-renders
