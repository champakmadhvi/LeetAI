from functools import lru_cache
import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_keys: str = ""
    groq_api_keys: str = ""
    gemini_model: str = "gemini-3.8-flash"
    groq_model: str = "openai/gpt-oss-120b"
    llm_temperature: float = 0.0
    key_cooldown_seconds: int = 900
    manim_render_enabled: bool = False
    manim_quality: str = "m"
    output_dir: str = "output"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    @staticmethod
    def _split(value: str) -> list[str]:
        return [part.strip() for part in value.split(",") if part.strip()]

    def provider_keys(self, provider: str) -> list[str]:
        configured = getattr(self, f"{provider.lower()}_api_keys", "")
        if configured.strip():
            return self._split(configured)
        prefix = f"{provider.upper()}_API_KEY_"
        numbered: list[tuple[int, str]] = []
        for variable, value in os.environ.items():
            suffix = variable[len(prefix):] if variable.startswith(prefix) else ""
            if suffix.isdigit() and value.strip():
                numbered.append((int(suffix), value.strip()))
        numbered.sort(key=lambda pair: pair[0])
        return [value for _, value in numbered]


@lru_cache
def get_settings() -> Settings:
    return Settings()
