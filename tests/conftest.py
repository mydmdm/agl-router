import pytest
import httpx
from fastapi import FastAPI

from agl_router.server.app import create_app
from agl_router.config import AppConfig

proxy_url = "https://proxy.example.com"
backend_url = "https://backend.example.com"


@pytest.fixture(scope="session")
def app() -> FastAPI:
    """Setup FastAPI app with YAML-configured model mapping for tests.
    The YAML content defines a mapping from "model-a" (to the service) to "model-b" (backend).
    """
    config_yaml_str = f"""\
model_list:
  - model_name: model-a
    litellm_params:
      model: model-b
      api_base: {backend_url}
      api_key: "DUMMY_API_KEY"
"""
    return create_app(AppConfig.from_yaml_str(config_yaml_str))


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=proxy_url) as ac:
        yield ac
