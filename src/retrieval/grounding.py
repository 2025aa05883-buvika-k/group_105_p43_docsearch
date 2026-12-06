"""Lexical grounding guard (Member 2).

WHY THIS EXISTS
A dense embedding score measures "is this chunk about a similar TOPIC?", not "does this chunk
ANSWER the question?". The query "Why do we use gRPC over FastAPI in microservices?" mentions
FastAPI, which the corpus covers, so FastAPI chunks score above the threshold even though the docs
say nothing about gRPC or microservices. Raising the threshold to catch this would also reject
legitimate paraphrased questions, so a single score threshold cannot fix it.

WHAT IT DOES
It checks the query's own words against the vocabulary of the approved corpus. This check does not
use the embedding model, so it is deterministic and cheap. A question is flagged as "unsupported" when:
  (a) it contains an identifier-like term (gRPC, GraphQL, k8s, OAuth2, my_func ...) that never
      appears anywhere in the approved docs, or
  (b) at least `max_unknown_ratio` of its content words never appear in the approved docs.
A flagged question gets the normal "not found" reply, and `unknown_terms` tells the answer layer
which terms the docs do not mention.

KNOWN LIMITS (put these in the report)
  * It only catches terms that are absent from the WHOLE corpus. An out-of-scope question made only
    of words that exist somewhere in the corpus still passes (the score threshold is the only defence).
  * A user who spells a term differently from the docs ("http2" vs "HTTP/2") can be rejected.
  * Stemming is a crude suffix stripper, English only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.common.schema import Chunk

_WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

# Common English + question/troubleshooting filler. These never carry the topic of a question.
STOPWORDS = frozenset(
    """
    a about above after again all also am an and any are aren't as at be because been before being below
    between both but by can can't cannot could couldn't did didn't do does doesn't doing don't down during
    each few for from further had has hasn't have haven't having he her here hers him his how i if in into
    is isn't it its itself just let me more most my myself no nor not now of off on once only or other our
    ours out over own same she should so some such than that the their them then there these they this
    those through to too under until up us very was wasn't we were weren't what when where which while who
    whom whose why will with won't would you your yours yourself
    use used using uses want need get gets getting got make makes making way ways please help thing things
    one two like new good best better work works working worked wrong fix fixed issue issues problem
    problems error errors question explain tell show example examples possible able anything something
    still keep keeps try trying tried instead versus vs via
    """.split()
)


def stem(word: str) -> str:
    """Very small English suffix stripper so 'errors'/'error' and 'timeouts'/'timeout' match."""
    w = word.lower().strip("_")
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if len(w) > len(suffix) + 3 and w.endswith(suffix):
            return w[: -len(suffix)]
    return w


def is_identifier_like(original: str) -> bool:
    """gRPC, GraphQL, k8s, OAuth2, my_func  -> True.   Django, error, CORS, FASTAPI -> False."""
    if any(ch.isdigit() for ch in original) or "_" in original:
        return True
    return re.search(r"[a-z][A-Z]", original) is not None  # internal capital letter


def build_vocabulary(chunks: list[Chunk]) -> frozenset[str]:
    vocab: set[str] = set()
    for c in chunks:
        for field in (c.text, c.section, c.source.rsplit(".", 1)[0]):
            for w in _WORD.findall(field):
                vocab.add(stem(w))
                # also index the parts of snake_case / dotted names: "extra_forbidden" -> extra, forbidden
                for part in w.split("_"):
                    if part:
                        vocab.add(stem(part))
    return frozenset(vocab)


@dataclass(frozen=True)
class GroundingReport:
    ok: bool
    unknown_terms: tuple[str, ...]   # query words that never appear in the approved docs
    content_terms: int               # how many content words the query had
    reason: str                      # "ok" | "unsupported_identifier" | "mostly_unknown_terms"


def check_query(query: str, vocab: frozenset[str], max_unknown_ratio: float = 0.5) -> GroundingReport:
    seen: set[str] = set()
    content: list[tuple[str, str]] = []  # (original, stem)
    for w in _WORD.findall(query):
        low = w.lower()
        if low in STOPWORDS or len(low) < 3:
            continue
        s = stem(w)
        if s in seen:
            continue
        seen.add(s)
        content.append((w, s))

    unknown = [(w, s) for w, s in content if s not in vocab]
    unknown_terms = tuple(w for w, _ in unknown)
    if not content:
        return GroundingReport(True, (), 0, "ok")  # nothing to check; the score threshold decides
    if any(is_identifier_like(w) for w, _ in unknown):
        return GroundingReport(False, unknown_terms, len(content), "unsupported_identifier")
    if len(unknown) / len(content) >= max_unknown_ratio:
        return GroundingReport(False, unknown_terms, len(content), "mostly_unknown_terms")
    return GroundingReport(True, unknown_terms, len(content), "ok")
