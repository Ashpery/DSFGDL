"""Provider abstraction; deliberately makes no external model calls yet."""

from dataclasses import dataclass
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
    """Honest API-free provider used until a real provider is selected."""

    @property
    def name(self) -> str:
        return "unconfigured"

    def generate(self, prompt: str) -> ProviderResult:
        raise ProviderNotConfigured(
            "No AI provider is configured. The backend is running, but AI generation is not available yet."
        )
