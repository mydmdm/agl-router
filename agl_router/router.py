import asyncio
import fastapi
import httpx
from typing import AsyncGenerator, Dict, List, Any
from fastapi import HTTPException
from fastapi.responses import StreamingResponse, JSONResponse

from .context import RouterContext
from .hookbase import get_hook, HookBase
from .config import RoutingRule, HookConfig, HookStage
from .logging import logger


class Router:

    def __init__(self, entry: RoutingRule):
        # register itself
        routers[entry.model_name] = self
        self.provision = entry.litellm_params
        self.hooks: Dict[HookStage, List[HookBase]] = {e: [] for e in HookStage}
        self.add_hooks(entry.callbacks)

    def add_hooks(self, callbacks: List[HookConfig]):
        for h in callbacks:
            obj = get_hook(h.name)(h.params)
            self.hooks[h.stage].append(obj)

    async def _run_hooks(self, stage: HookStage, ctx: RouterContext, data: httpx.Request | httpx.Response | bytes):
        logger.debug(f"Running hooks at {stage} (num = {len(self.hooks[stage])})")
        if stage == HookStage.ON_FORWARD and len(self.hooks[stage]) == 0:
            obj = get_hook("copy_payload")()
            self.hooks[stage].append(obj)
            logger.debug(f"Hook {obj.__class__.__name__} is used to generate forwarded request if not specified.")

        for hook in self.hooks[stage]:
            logger.debug(f"Hook {hook.__class__.__name__} is called at {stage.value}")
            result = hook.run(ctx, data)
            if asyncio.iscoroutine(result):
                data = await result
            else:
                data = result
        # without return data, use inplace modification
        return


# --------------------------
# Routing handler
# --------------------------
async def route_handler(request: fastapi.Request, caller_api: str, client: httpx.AsyncClient):
    """
    Unified routing logic for:
    - /v1/completions
    - /v1/chat/completions
    - /v1/messages   (Anthropic)
    """
    logger.debug(f"request {request} is received")

    # 1. Parse incoming JSON
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON request body")

    # 2. Detect model
    model = body.get("model")
    if not model:
        raise HTTPException(status_code=400, detail="Field `model` is required")
    logger.debug(f"Incoming request of {model} is received.")

    # 3. Lookup ModelProvision
    router = routers.get(model)
    if router is None:
        raise HTTPException(status_code=404, detail=f"Unknown model `{model}`")
    logger.debug(f"Routing rule {router.provision.model} is found to forward the request.")

    # 4. Build forwarding context
    ctx = RouterContext(
        provision=router.provision,
        caller_method=request.method,
        caller_api=caller_api,
        caller_payload=body,
        caller_headers=dict(request.headers),
        is_stream=bool(body.get("stream")),
    )

    # 5. Construct the outgoing request that will be forwarded
    await router._run_hooks(HookStage.ON_FORWARD, ctx, body)
    outgoing = ctx.extra['request_to_forward'] # type: httpx.Request
    assert outgoing is not None
    logger.debug(f"New request generated for forwarding")

    # 6. ON_REQUEST hooks
    await router._run_hooks(HookStage.ON_REQUEST, ctx, outgoing)

    logger.info(
        f"[{caller_api}] Forwarding request model={model}, stream={ctx.is_stream}"
    )

    # ---------------------------------------------------------------
    # STREAMING FLOW
    # ---------------------------------------------------------------
    if ctx.is_stream:
        # 7. STREAM_START hooks
        await router._run_hooks(HookStage.ON_STREAM_START, ctx, outgoing)

        async def _stream():
            try:
                async with client.stream(
                    method=str(outgoing.method),
                    url=str(outgoing.url),
                    headers=outgoing.headers,
                    content=outgoing.content,
                ) as resp:

                    resp.raise_for_status()

                    async for chunk in resp.aiter_bytes():
                        # 4. STREAM_CHUNK hooks
                        await router._run_hooks(HookStage.ON_STREAM_CHUNK, ctx, chunk)
                        if isinstance(chunk, str):
                            yield chunk.encode("utf-8")
                        else:
                            yield chunk
            finally:
                # 8. STREAM_END hooks
                await router._run_hooks(HookStage.ON_STREAM_END, ctx, outgoing)

        return StreamingResponse(
            _stream(),
            media_type="text/event-stream",
        )

    # ---------------------------------------------------------------
    # NON-STREAMING FLOW
    # ---------------------------------------------------------------
    # Execute
    resp = await client.send(outgoing, stream=False)

    # 9. ON_RESPONSE hooks
    await router._run_hooks(HookStage.ON_RESPONSE, ctx, resp)

    try:
        content = resp.json()
    except Exception:
        raw = resp.text
        logger.error("Backend returned invalid JSON.")
        raise HTTPException(
            status_code=502,
            detail=f"Backend returned invalid JSON: {raw[:200]}"
        )

    return JSONResponse(
        status_code=resp.status_code,
        content=content
    )


routers: dict[str, Router] = {}