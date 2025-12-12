from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from httpx import AsyncClient

from .middleware import register_middleware
from ..config import AppConfig
from ..router import Router, route_handler, routers
from ..logging import logger
import agl_router.hooks # load the prebuilt hooks


def create_app(config: AppConfig | str) -> FastAPI:
    """
    Build and configure the main FastAPI application.
    This entrypoint is used by tests (`create_app()`) and by uvicorn
    (`uvicorn agl_router.main:app`) for production.
    Args:
        config: AppConfig instance.
    Returns:
        Configured FastAPI app instance.
    """
    if isinstance(config, str):
        config = AppConfig.from_yaml_file(config)

    settings = config.server_settings

    #
    # ------------------------------------------------------
    # Parse configuration for model routing
    # ------------------------------------------------------
    #
    for i, entry in enumerate(config.model_list):
        r = Router(entry) # register the routing rules
        r.add_hooks(config.general_callbacks) # add common callbacks
        logger.info(f"Routing rule: {entry.model_name} -> {entry.litellm_params.model} loaded.")
    logger.info(f"Total {len(routers)} routing rules loaded.")

    app = FastAPI(
        title="AGL Router",
        version="0.1.0",
        description="Routing, proxying, and AI-request multiplexing for Agent Lightning.",
        docs_url="/docs" if settings.ENABLE_SWAGGER else None,
        redoc_url="/redoc" if settings.ENABLE_SWAGGER else None,
        openapi_url="/openapi.json" if settings.ENABLE_SWAGGER else None,
    )

    #
    # ------------------------------------------------------
    # CORS configuration
    # ------------------------------------------------------
    #
    if settings.ENABLE_CORS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_methods=["*"],
            allow_headers=["*"],
            allow_credentials=True,
        )

    #
    # ------------------------------------------------------
    # Middleware (auth, logging, error handling)
    # ------------------------------------------------------
    #
    register_middleware(app)

    #
    # ------------------------------------------------------
    # Register API routes
    # ------------------------------------------------------
    #
    # register_routes(app)
    @app.post("/v1/chat/completions")
    async def openai_chat_completions(request: Request):
        return await route_handler(request, "/v1/chat/completions", AsyncClient())

    @app.post("/v1/completions")
    async def openai_completions(request: Request):
        logger.debug(f"request {request} is received")
        return await route_handler(request, "/v1/completions", AsyncClient())

    @app.post("/v1/messages")
    async def anthropic_messages(request: Request):
        logger.debug(f"request {request} is received")
        return await route_handler(request, "/v1/messages", AsyncClient())

    #
    # ------------------------------------------------------
    # Healthcheck endpoint
    # ------------------------------------------------------
    #
    @app.get("/health")
    async def healthcheck():
        return {"status": "ok"}

    return app
