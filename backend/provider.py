"""OpenAI-compatible chat-completions provider configured through environment variables."""

import json
import os
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Protocol


@dataclass(frozen=True)
class ProviderResult:
    text: str
    model: str


class AIProvider(Protocol):
    @property
    def name(self) -> str: ...

    def generate(self, prompt: str) -> ProviderResult: ...


class ProviderNotConfigured(RuntimeError):
    """Raised when no real AI provider has been configured."""


class UnconfiguredProvider:
    @property
    def name(self) -> str:
        return "unconfigured"

    def generate(self, prompt: str) -> ProviderResult:
        raise ProviderNotConfigured(
            "No AI provider is configured. Set DSFGDL_AI_BASE_URL, "
            "DSFGDL_AI_API_KEY, and DSFGDL_AI_MODEL in the hosting environment."
        )


class OpenAICompatibleProvider:
    """Calls a provider exposing the OpenAI-compatible /chat/completions API."""

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    @property
    def name(self) -> str:
        return "openai-compatible"

    def generate(self, prompt: str) -> ProviderResult:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are DSFGDL, an assistant for decorating Geometry Dash levels. "
                        "Give practical, editable visual-decoration plans. Preserve all gameplay, "
                        "hitboxes, timing, and gameplay-affecting object positions. Do not claim "
                        "to edit or export a level; this service returns text plans only."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 700,
        }
        request = Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=45) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            # Avoid returning provider response bodies or credentials to clients/logs.
            raise RuntimeError("The configured AI provider request failed.") from exc

        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("The AI provider returned an unexpected response.") from exc

        if isinstance(content, list):
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("The AI provider returned an empty response.")

        return ProviderResult(text=content.strip(), model=self.model)


def provider_from_env() -> AIProvider:
    base_url = os.environ.get("DSFGDL_AI_BASE_URL", "").strip()
    api_key = os.environ.get("DSFGDL_AI_API_KEY", "").strip()
    model = os.environ.get("DSFGDL_AI_MODEL", "").strip()
    if not (base_url and api_key and model):
        return UnconfiguredProvider()
    return OpenAICompatibleProvider(base_url, api_key, model)
