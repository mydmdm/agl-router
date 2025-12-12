from pydantic import BaseModel, Field
from typing import Optional, Dict, Tuple
from .config import ModelProvision


class RouterContext(BaseModel):
    caller_method: str
    caller_api: str
    caller_payload: dict
    provision: ModelProvision
    caller_headers: dict = Field(default_factory=dict)
    is_stream: bool = False
    extra: dict = Field(default_factory=dict)
    response_content: Optional[dict] = None