# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

agl-router is an API request router/proxy for the Agent Lightning (AGL) project. It routes incoming requests to appropriate backend services, handling format conversions, token management, and logging.

**Supported incoming request formats:**
- OpenAI-compatible: `/v1/chat/completions`, `/v1/completions`
- Anthropic-compatible: `/v1/messages`

**Supported backends:**
- OpenAI API
- Anthropic API
- vLLM API (local models)
- Computing services (Tinker)

## Architecture

Three-layer design:

1. **Infrastructure Layer** - FastAPI-based HTTP server with sync/async request handling, streaming responses, and middleware (logging, auth, error handling)
2. **Routing Layer** - Request-to-backend mapping based on routing rules and configurations
3. **AI Layer** - Format conversions, tokenization, stateful token management for training requests, backend service interaction

## Development Setup

- Package manager: uv
- Testing: pytest with `pytest-asyncio` for async tests; must support mocking streaming responses
- Linting: mypy, black

## Commands

- `pip install -e .` - Install package in development mode
- `pytest` - Run tests
