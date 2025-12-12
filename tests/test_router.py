import os
import json
import pytest
import httpx
import respx
import logging
from .conftest import backend_url, proxy_url
from agl_router.logging import set_logging_level

set_logging_level(logging.DEBUG)


def dynamic_response(request):
    model = json.loads(request.content).get("model")
    # Non-streaming response
    return httpx.Response(
        status_code=200,
        json={"id": "mocked-dynamic", "choices": [{"text": f"Hello, I am {model}"}]}
    )


async def dynamic_stream(request, num_chunks: int=3):
    model = json.loads(request.content).get("model")
    for i in range(num_chunks):
        yield f"data: Hello, I am {model} - chunk {i+1}\n".encode()
    yield b"data: [DONE]\n\n"


@pytest.mark.asyncio
async def test_healthy(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
@respx.mock
async def test_openai_nonstream(client):
    """
    End-to-end sync test using a YAML-configured model mapping
    and dynamic mocked backend response.
    """
    with respx.mock(base_url=backend_url) as respx_mock:
        respx_mock.post("/v1/chat/completions").mock(side_effect=dynamic_response)

        payload = {"model": "model-a", "messages": [{"role": "user", "content": "hi"}]}
        resp = await client.post("/v1/chat/completions", json=payload)

        assert resp.status_code == 200
        data = resp.json()
        # Verify the backend model is used in response
        assert "Hello, I am model-b" in data["choices"][0]["text"]

        assert respx_mock.calls.call_count == 1
        req = json.loads(respx_mock.calls.last.request.content)
        assert req['model'] == "model-b"


@pytest.mark.asyncio
async def test_model_routing_stream_dynamic_with_yaml(client):
    """
    Streaming end-to-end test using YAML-configured model mapping.
    """
    with respx.mock(base_url=backend_url) as mock:
        mock.post("/v1/chat/completions").mock(side_effect=dynamic_stream)

        payload = {"model": "model-a", "messages": [{"role": "user", "content": "hi"}]}
        resp = await client.post("/openai/v1/chat/completions?stream=true", json=payload)

        received = []
        async for chunk in resp.aiter_bytes():
            received.append(chunk)

        assert b"Hello, I am model-b" in received[0]
        assert b"[DONE]" in received[-1]
