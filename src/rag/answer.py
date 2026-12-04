"""PLACEHOLDER - Member 3 owns this module. Replace with the real implementation.

Expected use of Member 2's retriever:
    result = retriever.search(standalone_question)
    if not result.confident:   -> return the fixed "not found in the approved documentation" reply
    else:                      -> prompt the LLM with result.relevant_hits ONLY, require citations
                                  (chunk.citation()), and validate that cited sources were really retrieved.
"""
from src.retrieval.retriever import RetrievalResult


def answer_from_docs(result: RetrievalResult) -> str:
    raise NotImplementedError("Member 3: implement grounded prompt, citations, not-found rule")
