import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from src.common.schema import Chunk
from src.rag.answer import AnswerGenerationError, NOT_FOUND, answer_from_docs


class GroundedAnswerTests(unittest.TestCase):
    def setUp(self):
        self.chunk = Chunk(
            "timeouts#1", "Set a read timeout. Keep the connect timeout separate.",
            "httpx_timeouts.md", "Read timeout", "https://www.python-httpx.org/advanced/timeouts/",
        )
        self.result = SimpleNamespace(
            query="How do I configure read timeouts?",
            confident=True,
            relevant_hits=[SimpleNamespace(chunk=self.chunk)],
            hits=[SimpleNamespace(chunk=self.chunk), SimpleNamespace(
                chunk=Chunk("other#1", "Excluded lower-scoring text.", "other.md")
            )],
        )

    def test_uses_only_relevant_hits_and_renders_citation_from_metadata(self):
        complete = Mock(return_value=json.dumps({
            "excerpts": [{"passage_id": "P1"}]
        }))
        self.assertEqual(
            answer_from_docs(self.result, complete=complete),
            f"{self.chunk.text}\n\n{self.chunk.citation()} {self.chunk.url}",
        )
        _, payload = complete.call_args.args
        self.assertEqual(json.loads(payload), {
            "question": self.result.query,
            "passages": [{"id": "P1", "text": self.chunk.text}],
        })

    def test_multiple_passage_ids_return_their_original_text_and_urls(self):
        second = Chunk(
            "exceptions#1",
            "A read timeout raises ReadTimeout.",
            "httpx_exceptions.md",
            "Exception classes",
            "https://www.python-httpx.org/exceptions/",
        )
        self.result.relevant_hits.append(SimpleNamespace(chunk=second))
        complete = Mock(return_value='{"excerpts": [{"passage_id": "P1"}, {"passage_id": "P2"}]}')

        self.assertEqual(
            answer_from_docs(self.result, complete=complete),
            f"{self.chunk.text}\n\n{self.chunk.citation()} {self.chunk.url}\n\n"
            f"{second.text}\n\n{second.citation()} {second.url}",
        )

    def test_code_fenced_json_is_accepted(self):
        reply = '```json\n{"excerpts": [{"passage_id": "P1"}]}\n```'
        self.assertIn(self.chunk.text, answer_from_docs(self.result, complete=Mock(return_value=reply)))

    def test_low_confidence_skips_model(self):
        self.result.confident = False
        self.result.relevant_hits = []
        complete = Mock()
        self.assertEqual(answer_from_docs(self.result, complete=complete), NOT_FOUND)
        complete.assert_not_called()

    def test_invalid_or_unsupported_replies_fail_closed(self):
        supported = {"passage_id": "P1"}
        for reply in (
            "bad JSON",
            '{"excerpts": []}',
            json.dumps({"excerpts": [{**supported, "passage_id": "P2"}]}),
            json.dumps({"excerpts": [{"passage_id": 1}]}),
            json.dumps({"excerpts": [supported, {}]}),
            json.dumps({"excerpts": [supported], "answer": "Unverified prose"}),
        ):
            with self.subTest(reply=reply):
                self.assertEqual(answer_from_docs(self.result, complete=Mock(return_value=reply)), NOT_FOUND)

    def test_service_error_propagates_to_chat_layer(self):
        complete = Mock(side_effect=AnswerGenerationError("service unavailable"))
        with self.assertRaises(AnswerGenerationError):
            answer_from_docs(self.result, complete=complete)


if __name__ == "__main__":
    unittest.main()
