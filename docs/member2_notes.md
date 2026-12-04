# Member 2 notes — be able to explain every line (viva / video prep)

## What I built
| File | What it does |
|---|---|
| `src/retrieval/embedder.py` | Turns text into 384-dim unit vectors (MiniLM). `HashingEmbedder` = offline stub for tests only. |
| `src/retrieval/index.py` | Builds a FAISS `IndexFlatIP`, saves/loads it with chunk metadata, detects stale/mismatched indexes. |
| `src/retrieval/retriever.py` | Validates the query, embeds it, searches, returns scored hits + `confident` flag (the "not found" signal). |
| `scripts/build_index.py`, `search_cli.py` | Build index; query it from the terminal (demo + evidence). |
| `scripts/eval_retrieval.py` | hit@k, MRR, model comparison, threshold calibration → `evidence/retrieval/`. |
| `tests/test_retrieval.py` | 34 unit tests incl. negative/edge inputs. |

## Design decisions + the justification to give
1. **Normalised vectors + inner product = cosine similarity.** Scores are in [-1,1] and comparable across queries → a single threshold can mean "not in docs".
2. **IndexFlatIP (exact) not IVF/HNSW.** A few thousand chunks → exact search is ~ms; approximate indexes add tuning and recall loss for nothing.
3. **Heading path prefixed to the embedded text.** "Authentication > Troubleshooting 401 errors" gives topical context to short chunks. Tested with/without via `--compare-section`.
4. **Fingerprint + model name saved with the index.** Prevents silently querying an index built from different docs or a different model.
5. **Threshold is calibrated, not guessed.** `eval_retrieval.py` sweeps thresholds on in-scope vs out-of-scope questions.
6. **Local embeddings, no API.** Free, private, reproducible, no rate limits; the LLM is only needed for generation (Member 3).

## Likely questions
- Why cosine and not Euclidean? Why normalise? Why 384 dims?
- What happens if two chunks tie / k > corpus size / query is empty? (tests show it)
- Why can the threshold be wrong? (a vague in-scope question scores low; an off-topic question that shares jargon scores high → limitation to document)
- What would change at 1M chunks? (IVF/HNSW, batching, persistent store)

## Technical challenge to report (pick a REAL one you hit)
Candidates: choosing the threshold; short chunks matching poorly until the heading prefix was added; follow-up questions retrieving junk (solved by standalone rewrite). Only claim what actually happened to you.
