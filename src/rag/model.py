"""OpenAI-compatible LLM client supporting local Ollama and API-based providers."""
from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.common import config


class AnswerGenerationError(RuntimeError):
    """Raised when the configured LLM service cannot be reached or returns an invalid reply."""


def request_completion(system_prompt: str, user_payload: str) -> str:
    """Send a deterministic (temperature=0) chat-completion request to the configured LLM."""
    try:
        llm_cfg = config.validate_llm_config()
    except ValueError as exc:
        raise AnswerGenerationError(str(exc)) from exc

    body = {
        "model": llm_cfg.model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
    }
    request = Request(
        f"{llm_cfg.base_url}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {llm_cfg.api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=llm_cfg.timeout_seconds) as response:
            completion = json.load(response)
        content = completion["choices"][0]["message"]["content"]
    except (HTTPError, URLError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise AnswerGenerationError(
            f"Could not read a reply from LLM provider '{llm_cfg.provider}'."
        ) from exc
    return content if isinstance(content, str) else ""
