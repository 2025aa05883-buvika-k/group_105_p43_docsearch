"""Unit tests for LLM provider configuration, validation, and model client error handling."""
from __future__ import annotations

import json
import os
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from src.common import config
from src.rag.model import AnswerGenerationError, request_completion


class TestLLMConfig(unittest.TestCase):
    def test_default_provider_is_ollama(self) -> None:
        env = {"LLM_PROVIDER": "ollama"}
        with patch.dict(os.environ, env, clear=False):
            for key in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY"):
                os.environ.pop(key, None)
            cfg = config.validate_llm_config()
        self.assertEqual(cfg.provider, "ollama")
        self.assertEqual(cfg.base_url, "http://127.0.0.1:11434/v1")
        self.assertEqual(cfg.model, "qwen2.5:7b")
        self.assertEqual(cfg.api_key, "ollama")

    def test_groq_provider_accepts_provider_specific_key(self) -> None:
        env = {
            "LLM_PROVIDER": "groq",
            "GROQ_API_KEY": "gsk_test_key_12345",
        }
        with patch.dict(os.environ, env, clear=False):
            for key in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY"):
                os.environ.pop(key, None)
            cfg = config.validate_llm_config()
        self.assertEqual(cfg.provider, "groq")
        self.assertEqual(cfg.base_url, "https://api.groq.com/openai/v1")
        self.assertEqual(cfg.api_key, "gsk_test_key_12345")

    def test_remote_provider_rejects_missing_or_placeholder_key(self) -> None:
        for bad_key in ("", "ollama", "your-api-key-here"):
            with self.subTest(bad_key=bad_key):
                env = {"LLM_PROVIDER": "openai", "LLM_API_KEY": bad_key}
                with patch.dict(os.environ, env, clear=False):
                    os.environ.pop("OPENAI_API_KEY", None)
                    with self.assertRaises(ValueError):
                        config.validate_llm_config()

    def test_rejects_invalid_base_url_and_unsupported_provider(self) -> None:
        with patch.dict(os.environ, {"LLM_PROVIDER": "unknown_provider"}, clear=False):
            with self.assertRaises(ValueError):
                config.validate_llm_config()

        with patch.dict(os.environ, {"LLM_PROVIDER": "custom", "LLM_BASE_URL": "ftp://bad", "LLM_MODEL": "m", "LLM_API_KEY": "k"}, clear=False):
            with self.assertRaises(ValueError):
                config.validate_llm_config()

    def test_request_completion_parses_response_and_wraps_http_errors(self) -> None:
        fake_resp = MagicMock()
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.read.return_value = json.dumps(
            {"choices": [{"message": {"content": '{"excerpts": [{"passage_id": "P1"}]}'}}]}
        ).encode("utf-8")

        with patch.dict(os.environ, {"LLM_PROVIDER": "ollama", "LLM_API_KEY": "ollama"}, clear=False):
            with patch("src.rag.model.urlopen", return_value=fake_resp):
                reply = request_completion("sys", "user")
        self.assertIn("P1", reply)

        with patch.dict(os.environ, {"LLM_PROVIDER": "ollama", "LLM_API_KEY": "ollama"}, clear=False):
            with patch("src.rag.model.urlopen", side_effect=HTTPError("http://x", 503, "Unavailable", {}, None)):
                with self.assertRaises(AnswerGenerationError):
                    request_completion("sys", "user")


if __name__ == "__main__":
    unittest.main()
