"""Application settings loaded from the environment, failing fast on bad config."""

import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass

from dotenv import load_dotenv

DEV_ONLY_SECRET = "dev-only-secret-change-me-before-production"


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = "var/policydesk.db"
    llm_provider: str = "offline"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_api_url: str = ""
    embedding_provider: str = "offline"
    embedding_model: str = "gemini-embedding-2"
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5
    monthly_token_budget: int = 2_000_000
    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30
    max_question_chars: int = 500
    max_body_bytes: int = 64_000
    cache_ttl_seconds: int = 300
    metrics_token: str = ""
    offline_delay_ms: int = 0

    @property
    def is_prod(self) -> bool:
        return self.env.lower() in {"prod", "production"}


def _int(source: Mapping[str, str], key: str, default: int) -> int:
    raw = source.get(key, "").strip()
    return int(raw) if raw else default


def _float(source: Mapping[str, str], key: str, default: float) -> float:
    raw = source.get(key, "").strip()
    return float(raw) if raw else default


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Load and validate configuration from a mapping or process environment."""
    if env is None:
        load_dotenv()
        source: Mapping[str, str] = os.environ
    else:
        source = env

    app_env = source.get("APP_ENV", "dev").strip() or "dev"
    secret = source.get("SECRET_KEY", "").strip()
    is_prod = app_env.lower() in {"prod", "production"}
    if is_prod:
        if not secret or len(secret) < 32 or secret == DEV_ONLY_SECRET:
            raise RuntimeError("SECRET_KEY must be at least 32 random characters in production")
    elif not secret:
        secret = secrets.token_urlsafe(48)

    llm_provider = (source.get("LLM_PROVIDER", "offline").strip() or "offline").lower()
    llm_api_key = source.get("LLM_API_KEY", "").strip()
    llm_api_url = source.get("LLM_API_URL", "").strip()
    embedding_provider = (
        source.get("EMBEDDING_PROVIDER", "offline").strip() or "offline"
    ).lower()

    if llm_provider in {"gemini", "openai"} and not llm_api_key:
        raise RuntimeError("LLM_API_KEY is required when LLM_PROVIDER is not offline")
    if llm_provider == "openai" and not llm_api_url:
        raise RuntimeError("LLM_API_URL is required when LLM_PROVIDER is openai")
    if embedding_provider == "gemini" and not llm_api_key:
        raise RuntimeError("LLM_API_KEY is required when EMBEDDING_PROVIDER is gemini")

    return Settings(
        env=app_env,
        secret_key=secret,
        database_path=source.get("DATABASE_PATH", "var/policydesk.db").strip()
        or "var/policydesk.db",
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=source.get("LLM_MODEL", "gemini-3.5-flash-lite").strip()
        or "gemini-3.5-flash-lite",
        llm_api_url=llm_api_url,
        embedding_provider=embedding_provider,
        embedding_model=source.get("EMBEDDING_MODEL", "gemini-embedding-2").strip()
        or "gemini-embedding-2",
        price_input_per_million=_float(source, "PRICE_INPUT_PER_MILLION", 0.3),
        price_output_per_million=_float(source, "PRICE_OUTPUT_PER_MILLION", 2.5),
        monthly_token_budget=_int(source, "MONTHLY_TOKEN_BUDGET", 2_000_000),
        rate_limit_per_minute=_int(source, "RATE_LIMIT_PER_MINUTE", 30),
        login_limit_per_minute=_int(source, "LOGIN_LIMIT_PER_MINUTE", 10),
        session_minutes=_int(source, "SESSION_MINUTES", 30),
        max_question_chars=_int(source, "MAX_QUESTION_CHARS", 500),
        max_body_bytes=_int(source, "MAX_BODY_BYTES", 64_000),
        cache_ttl_seconds=_int(source, "CACHE_TTL_SECONDS", 300),
        metrics_token=source.get("METRICS_TOKEN", "").strip(),
        offline_delay_ms=_int(source, "OFFLINE_DELAY_MS", 0),
    )
