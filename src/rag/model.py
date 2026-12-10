import json
import os
from urllib.request import Request, urlopen

from src.common import config  # loads the local .env file when available


class AnswerGenerationError(RuntimeError):
    """The model service could not be used. The chat layer can show an error."""


def request_completion(system_prompt: str, user_payload: str) -> str:

    base_url = config.LLM_BASE_URL
    model = config.LLM_MODEL
    key = config.LLM_API_KEY

    if not all((base_url, model, key)):
        raise AnswerGenerationError("Set LLM_BASE_URL, LLM_MODEL, and LLM_API_KEY in .env.")
    
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=120) as response:
            completion = json.load(response)
        content = completion["choices"][0]["message"]["content"]
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise AnswerGenerationError("Could not read a reply from the model service.") from exc
    return content if isinstance(content, str) else ""
