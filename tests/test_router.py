from app.config import Settings
from app.providers.router import LLMRouter, AllProvidersExhaustedError


class QuotaError(Exception):
    status_code = 429


class FakeModel:
    def __init__(self, result):
        self.result = result

    def invoke(self, messages, **kwargs):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_gemini_keys_are_tried_before_groq():
    settings = Settings(
        gemini_api_keys="g1,g2", groq_api_keys="r1,r2", key_cooldown_seconds=100
    )
    calls = []

    def factory(provider, key, model, temperature):
        calls.append((provider, key))
        if provider == "gemini":
            return FakeModel(QuotaError("429 quota exhausted"))
        return FakeModel("ok")

    router = LLMRouter(settings, model_factory=factory, clock=lambda: 10.0)
    assert router.invoke("prompt") == "ok"
    assert calls == [("gemini", "g1"), ("gemini", "g2"), ("groq", "r1")]


def test_no_keys_is_clear():
    router = LLMRouter(Settings(gemini_api_keys="", groq_api_keys=""))
    try:
        router.invoke("prompt")
    except Exception as exc:
        assert "No API keys configured" in str(exc)
    else:
        raise AssertionError("Expected missing-key error")


def test_all_keys_exhausted():
    settings = Settings(gemini_api_keys="g1", groq_api_keys="r1")
    router = LLMRouter(
        settings,
        model_factory=lambda *args: FakeModel(QuotaError("quota exhausted")),
        clock=lambda: 10.0,
    )
    try:
        router.invoke("prompt")
    except AllProvidersExhaustedError:
        pass
    else:
        raise AssertionError("Expected provider exhaustion")


def test_numbered_env_keys(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY_2", "second")
    monkeypatch.setenv("GEMINI_API_KEY_1", "first")
    settings = Settings(gemini_api_keys="")
    assert settings.provider_keys("gemini") == ["first", "second"]
