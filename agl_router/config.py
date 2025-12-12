import os
import yaml
from enum import Enum
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, Field


class HookStage(Enum):

    ON_FORWARD = "on_forward"           # Constructing the real forwarded request
    ON_REQUEST = "on_request"           # Apply on the constructed forwarding request
    ON_RESPONSE = "on_response"         # Backend response received, before returning to caller
    ON_STREAM_START = "on_stream_start" # Before streaming starts
    ON_STREAM_CHUNK = "on_stream_chunk" # For each streaming chunk
    ON_STREAM_END = "on_stream_end"     # After streaming ends


class HookConfig(BaseModel):
    name: str
    params: Optional[list|dict] = None
    stage: HookStage = HookStage.ON_REQUEST


class ModelProvision(BaseModel, extra="allow"):
    model: str
    api_base: str
    api_key: Optional[str] = None
    api_version: Optional[str] = None
    # Additional parameters that can be added as needed
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    extra_headers: Optional[Dict[str, str]] = None

    @property
    def model_name(self):
        if "/" in self.model:
            return self.model.split("/", 1)[1]
        return self.model

    @property
    def headers(self) -> Dict[str, str]:
        headers = {}
        if self.api_key:
            api_key = self.api_key
            if api_key.startswith("os.environ/"):
                api_key = os.getenv(api_key[len("os.environ/"):])
            headers["Authorization"] = f"Bearer {api_key}"
        if self.extra_headers:
            headers.update(self.extra_headers)
        if "Content-Type" not in headers:
            headers["Content-Type"] = "application/json"
        return headers


class RoutingRule(BaseModel):
    model_name: str
    litellm_params: ModelProvision
    # hooks (model-specific callbacks)
    callbacks: list[HookConfig] = Field(default_factory=list)

class Settings(BaseModel):
    ENABLE_SWAGGER: bool = True
    ENABLE_CORS: bool = True
    CORS_ORIGINS: list[str] = ["*"]


class AppConfig(BaseModel):
    model_list: List[RoutingRule] = Field(default_factory=list)
    server_settings: Settings = Field(default_factory=Settings)
    general_callbacks: List[HookConfig] = Field(default_factory=list)

    @classmethod
    def from_yaml_file(cls, path: str) -> "AppConfig":
        with open(path, "r") as f:
            return cls.from_yaml_str(f.read())

    @classmethod
    def from_yaml_str(cls, yaml_str: str) -> "AppConfig":
        raw_yaml_obj = yaml.safe_load(yaml_str)
        return cls.model_validate(raw_yaml_obj)