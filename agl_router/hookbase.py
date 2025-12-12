from typing import Any, Optional, Dict, Callable
from pydantic import BaseModel, Field
from httpx import Request, Response
import functools

from .logging import logger
from .context import RouterContext


class HookBase:

    def __init__(self, params: Optional[Any] = None):
        self.params = params

    def run(self, ctx: RouterContext, data: Request | Response | bytes):
        """A method to do transformation on request, response, or streaming chunks
        """
        raise NotImplementedError


# optional: central registry for all hooks
HOOK_REGISTRY: Dict[str, type[HookBase]] = {}


class as_hook:
    """
    Decorator class for registering a function as a hook.

    Usage:
        @as_hook("preprocess")
        def my_hook(...):
            ...
    """

    def __init__(self, name: str):
        self.name = name

    def __call__(self, obj):
        # Register the function
        if self.name in HOOK_REGISTRY:
            logger.warning(f"hook function {self.name} already exists, replace it!!!")
        HOOK_REGISTRY[self.name] = obj

        # If decorating a class, do not wrap it — return original class
        if isinstance(obj, type):
            return obj

        # If decorating a function, wrap it properly
        @functools.wraps(obj)
        def wrapper(*args, **kwargs):
            return obj(*args, **kwargs)

        return wrapper


def get_hook(name) -> type[HookBase]:
    return HOOK_REGISTRY[name]