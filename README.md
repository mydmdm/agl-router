## Project Overview

`agl-router` is a Python project, which will function as a router (request proxy) for the project `Agent Lightning` (AGL). The router will handle incoming requests and route them to the appropriate backend services based on predefined rules and configurations. Meanwhile, it will also manage format conversions, request parameters changing (e.g., requiring tokens for training), exporting logs, and other functionalities as needed.

The allowed incoming request types include RESTful API calls in the form of:
- OpenAI-compatible API requests, such as `/v1/chat/completions` and `/v1/completions`.
- Anthropic-compatible API requests, such as `/v1/messages`

The router will forward these requests to the appropriate backend services, which may include:
- OpenAI API
- Anthropic API
- vLLM API that serves local models
- Computing services like Tinker

## Features
Key features of the `agl-router` include:
- Request Routing, supporting multiple backend services.
- Support normal http requests in both synchronous and asynchronous modes.
- Support streaming responses for compatible endpoints.
- Support hooks for pre-processing and post-processing requests and responses, allowing for customization and extension.
- Try to support `litellm` format configuration.

## Architecture
The `agl-router` is designed with modularity and extensibility in mind. The core components include:
1. The infrastructure layer, which handles HTTP server functionality, request parsing, and response formatting. It supports both synchronous and asynchronous request handling, and streaming responses. It is built using frameworks like FastAPI. It also includes middleware mechanisms for logging, authentication, and error handling.
2. The routing layer, which contains the logic for determining the appropriate backend service for each incoming request. It uses a set of routing rules and configurations to map requests to backend services.
3. The AI layer, which handles AI specific logic, such as format conversions, tokenization (stateful token management for training requests), and interaction with AI backend services.