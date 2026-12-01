"""Shared Gemini-first, Groq-second LangChain model router."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any, Callable

from app.config import Settings, get_settings


class ProviderError(RuntimeError):
    pass


class NoProviderKeysError(ProviderError):
    pass


class AllProvidersExhaustedError(ProviderError):
    def __init__(self, diagnostics: list[str]):
        self.diagnostics = diagnostics
        super().__init__(
            "All configured Gemini and Groq keys are unavailable. "
            + ("; ".join(diagnostics) if diagnostics else "Configure an API key.")
        )


@dataclass
class KeyState:
    failures: int = 0
    unavailable_until: float = 0.0
    last_error: str = ""


def _safe_error(exc: Exception, keys: list[str]) -> str:
    message = str(exc)
    for key in keys:
        if key:
            message = message.replace(key, "[redacted]")
    message = re.sub(r"(?i)(key|token)[=: ]+[^\s,;]+", r"\1=[redacted]", message)
    return message[:240]


def is_capacity_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    response = getattr(exc, "response", None)
    if status is None and response is not None:
        status = getattr(response, "status_code", None)
    if status in (408, 409, 429, 500, 502, 503, 504):
        return True
    text = str(exc).lower()
    markers = (
        "quota", "rate limit", "rate_limit", "resource_exhausted",
        "too many requests", "capacity", "overloaded", "temporarily unavailable",
        "service unavailable", "try again later", "429",
    )
    return any(marker in text for marker in markers)


class LLMRouter:
    """All agents share this instance so exhausted keys are not retried per agent."""

    PROVIDERS = ("gemini", "groq")

    def __init__(
        self,
        settings: Settings | None = None,
        model_factory: Callable[[str, str, str, float], Any] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.settings = settings or get_settings()
        self.model_factory = model_factory or self._default_model_factory
        self.clock = clock
        self.states: dict[tuple[str, int], KeyState] = {}

    @staticmethod
    def _default_model_factory(provider: str, key: str, model: str, temperature: float):
        if provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model=model, google_api_key=key, temperature=temperature, max_retries=0
            )
        from langchain_groq import ChatGroq
        return ChatGroq(model=model, api_key=key, temperature=temperature, max_retries=0)

    def _keys(self, provider: str) -> list[str]:
        return self.settings.provider_keys(provider)

    def _candidates(self) -> list[tuple[str, int, str]]:
        now = self.clock()
        candidates = []
        for provider in self.PROVIDERS:
            for index, key in enumerate(self._keys(provider)):
                state = self.states.setdefault((provider, index), KeyState())
                if state.unavailable_until <= now:
                    candidates.append((provider, index, key))
        return candidates

    def available_summary(self) -> dict[str, dict[str, int]]:
        now = self.clock()
        summary = {}
        for provider in self.PROVIDERS:
            keys = self._keys(provider)
            available = sum(
                self.states.setdefault((provider, i), KeyState()).unavailable_until <= now
                for i in range(len(keys))
            )
            summary[provider] = {"configured": len(keys), "available": available}
        return summary

    def invoke(self, messages: Any, **kwargs: Any) -> Any:
        configured_keys = self._keys("gemini") + self._keys("groq")
        if not configured_keys:
            raise NoProviderKeysError(
                "No API keys configured. Set GEMINI_API_KEYS and/or GROQ_API_KEYS."
            )

        candidates = self._candidates()
        if not candidates:
            details = []
            for provider in self.PROVIDERS:
                for index in range(len(self._keys(provider))):
                    state = self.states.get((provider, index), KeyState())
                    details.append(
                        f"{provider}[{index + 1}] cooling down ({state.last_error or 'unavailable'})"
                    )
            raise AllProvidersExhaustedError(details)

        diagnostics = []
        for provider, index, key in candidates:
            state = self.states[(provider, index)]
            try:
                model = self.model_factory(
                    provider, key, getattr(self.settings, f"{provider}_model"),
                    self.settings.llm_temperature
                )
                result = model.invoke(messages, **kwargs)
                state.failures = 0
                state.unavailable_until = 0.0
                state.last_error = ""
                return result
            except Exception as exc:
                safe = _safe_error(exc, configured_keys)
                state.failures += 1
                state.last_error = safe
                diagnostics.append(f"{provider}[{index + 1}]: {safe}")

                status = getattr(exc, "status_code", None)
                if status in (400, 404):
                    raise ProviderError(
                        f"{provider} rejected the request ({safe}). Check model and prompt."
                    ) from exc

                # Quota/rate limits, expired keys, and transient network errors
                # advance to the next key. Only request/model errors fail fast.
                if is_capacity_error(exc) or status in (401, 403):
                    cooldown = self.settings.key_cooldown_seconds
                else:
                    cooldown = min(60, 5 * state.failures)
                state.unavailable_until = self.clock() + cooldown

        raise AllProvidersExhaustedError(diagnostics)

    def get_chat_model(self):
        return RoutedChatModel(self)


class RoutedChatModel:
    """LangChain-compatible invoke adapter shared by all agents."""

    def __init__(self, router: LLMRouter):
        self.router = router

    def invoke(self, messages: Any, **kwargs: Any):
        return self.router.invoke(messages, **kwargs)


_router: LLMRouter | None = None


def get_llm_router() -> LLMRouter:
    global _router
    if _router is None:
        _router = LLMRouter()
    return _router
