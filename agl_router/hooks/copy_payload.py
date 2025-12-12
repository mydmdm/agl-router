import httpx
from urllib.parse import urljoin

from ..hookbase import as_hook, HookBase
from ..context import RouterContext
from ..logging import logger


@as_hook("copy_payload")
class CopyPayload(HookBase):
    """Shallow copy the incoming request to create a request to be forwarded.
    The generated request will be saved in the ctx.extra["request_to_forward"]
    """

    def run(self, ctx: RouterContext, body: dict):
        provision = ctx.provision
        data = dict(**body)
        data['model'] = provision.model_name
        headers = dict(**provision.headers)
        for key, value in ctx.caller_headers.items():
            if key not in headers and not key.startswith("api_"):
                headers[key] = value
        new_req = httpx.Request(
            method=ctx.caller_method,
            url=urljoin(provision.api_base, ctx.caller_api),
            json=data,
            headers=headers,
        )
        ctx.extra["request_to_forward"] = new_req
        logger.debug(f"Copy payload {body} to new request {new_req} with {data} and headers {headers}")
