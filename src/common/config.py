"""Central configuration loaded from environment variables and optional .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_PATH = Path(os.getenv("CHUNKS_PATH", PROJECT_ROOT / "data" / "processed" / "chunks.jsonl"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", PROJECT_ROOT / "data" / "index"))

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
TOP_K = int(os.getenv("TOP_K", "4"))

# Cosine-similarity cut-off below which a query is treated as out of scope.
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.40"))

# Lexical grounding guard: rejects queries whose content terms never appear in the corpus.
GROUNDING_GUARD = os.getenv("GROUNDING_GUARD", "1") not in {"0", "false", "False", ""}
MAX_UNKNOWN_RATIO = float(os.getenv("MAX_UNKNOWN_RATIO", "0.5"))

# Provider presets for OpenAI-compatible chat completions endpoints.
LLM_PROVIDER_DEFAULTS: dict[str, dict[str, str]] = {
    "ollama": {
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:7b",
        "api_key": "ollama",
        "key_env": "",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.1-8b-instant",
        "api_key": "",
        "key_env": "GROQ_API_KEY",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "api_key": "",
        "key_env": "OPENAI_API_KEY",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.1-8b-instruct:free",
        "api_key": "",
        "key_env": "OPENROUTER_API_KEY",
    },
    "custom": {
        "base_url": "",
        "model": "",
        "api_key": "",
        "key_env": "",
    },
}

_PLACEHOLDER_KEYS = {"", "your-api-key-here", "changeme", "replace-me", "sk-..."}


@dataclass(frozen=True)
class LLMConfig:
    """Resolved and validated LLM connection settings."""

    provider: str
    base_url: str
    model: str
    api_key: str
    timeout_seconds: int = 120


def resolve_llm_config() -> LLMConfig:
    """Resolve LLM settings from environment variables with provider-specific defaults."""
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    if provider not in LLM_PROVIDER_DEFAULTS:
        supported = ", ".join(sorted(LLM_PROVIDER_DEFAULTS))
        raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Choose one of: {supported}.")

    preset = LLM_PROVIDER_DEFAULTS[provider]
    base_url = os.getenv("LLM_BASE_URL", preset["base_url"]).strip().rstrip("/")
    model = os.getenv("LLM_MODEL", preset["model"]).strip()

    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key and preset["key_env"]:
        api_key = os.getenv(preset["key_env"], "").strip()
    if not api_key:
        api_key = preset["api_key"]

    timeout_raw = os.getenv("LLM_TIMEOUT_SECONDS", "120").strip()
    try:
        timeout_seconds = int(timeout_raw)
    except ValueError as exc:
        raise ValueError("LLM_TIMEOUT_SECONDS must be a positive integer.") from exc

    return LLMConfig(
        provider=provider,
        base_url=base_url,
        model=model,
        api_key=api_key,
        timeout_seconds=timeout_seconds,
    )


def validate_llm_config(cfg: LLMConfig | None = None) -> LLMConfig:
    """Validate resolved LLM settings before issuing a network request."""
    resolved = cfg if cfg is not None else resolve_llm_config()
    if resolved.provider not in LLM_PROVIDER_DEFAULTS:
        supported = ", ".join(sorted(LLM_PROVIDER_DEFAULTS))
        raise ValueError(f"Unsupported LLM_PROVIDER '{resolved.provider}'. Choose one of: {supported}.")
    if not resolved.base_url or not resolved.base_url.startswith(("http://", "https://")):
        raise ValueError("LLM_BASE_URL must be a valid http:// or https:// URL.")
    if not resolved.model:
        raise ValueError("LLM_MODEL must be a non-empty model identifier.")
    if resolved.timeout_seconds <= 0:
        raise ValueError("LLM_TIMEOUT_SECONDS must be greater than zero.")
    if resolved.provider != "ollama":
        if resolved.api_key.lower() in _PLACEHOLDER_KEYS or resolved.api_key == "ollama":
            raise ValueError(
                f"LLM_API_KEY (or provider key env) must be set to a valid key for provider '{resolved.provider}'."
            )
    elif not resolved.api_key:
        raise ValueError("LLM_API_KEY must be non-empty (use 'ollama' for local Ollama).")
    return resolved


# Module-level defaults for convenient inspection; request_completion resolves dynamically
# via resolve_llm_config() so runtime environment changes and .env overrides take effect.
_initial_llm = resolve_llm_config()
LLM_PROVIDER = _initial_llm.provider
LLM_BASE_URL = _initial_llm.base_url
LLM_MODEL = _initial_llm.model
LLM_API_KEY = _initial_llm.api_key
LLM_TIMEOUT_SECONDS = _initial_llm.timeout_seconds
