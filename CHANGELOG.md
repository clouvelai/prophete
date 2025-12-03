# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Support for multiple simultaneous market subscriptions
- Historical data visualization
- Market search/autocomplete
- Orderbook depth chart
- Trade execution capabilities
- User authentication and session management
- Database for storing market snapshots
- Docker deployment configuration

## [0.1.0] - 2025-12-03

### Added
- Initial MVP release
- FastAPI backend with WebSocket endpoint
- React frontend with Tailwind CSS
- Kalshi WebSocket client with RSA-PSS authentication
- Real-time market ticker streaming
- Custom React hook for WebSocket state management
- Unit tests for core functionality
- Comprehensive documentation (README, ARCHITECTURE, CONTEXT, WORKFLOWS)
- Environment-based configuration
- URL and ticker parsing utilities

### Technical Details
- Backend: Python 3.11, FastAPI, websockets, cryptography
- Frontend: React 18, Vite, Tailwind CSS v3
- Testing: pytest with async support
- Dependency Management: uv for Python, npm for JavaScript
- Authentication: RSA-PSS with SHA256 for Kalshi API

### Verified
- End-to-end connection flow working
- Authentication with Kalshi API successful
- Real-time message streaming functional
- All unit tests passing (3/3)
