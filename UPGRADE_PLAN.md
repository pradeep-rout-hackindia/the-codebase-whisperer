# Codebase Whisperer: upgrade plan

**Recommendation:** build a small, tested part of the spec before the deadline, and present the rest as a roadmap. The full spec is far more work than the time available.

Reviewed at commit `a4ae198` on 29 November 2026. Submission closes at 00:00 IST on 5 December.

## Current architecture

```
ingest.py -> chunker.py + history.py -> data/<repo>/ (chunks.jsonl, vectors.npy, meta.json)
search.py (embeddings + BM25 + rank fusion) -> answer.py (quote check) -> Chat.py
                                            -> onboard.py, actions.py (GitHub MCP, approval)
sync.py re-runs ingestion; evaluate.py and tune.py measure search
```

About 1,460 lines of Python. The repository contains **no automated tests**.

## Gap against the spec

| Spec area | Exists now | Missing | Rough effort |
|---|---|---|---|
| 1. Parsers | Python (tree-sitter), Markdown, line blocks | Registry, other language adapters, failure isolation | 3–5 days |
| 2. Knowledge model | Flat list of chunks | Entities, relationships, branch identity | 2–3 days |
| 3. Relationships | Same-file calls, Python imports | Cross-file graph with evidence and confidence | 5–10 days |
| 4. Retrieval | Hybrid search | Symbol, path and relationship lookup | 2–4 days |
| 5. Onboarding | Guide with Python module table | Language-independent architecture view | 2–3 days |
| 6. Evidence | Quote existence check | Atomic claims and support checking | 3–4 days |
| 7. Sync | Re-embeds only changed chunks, drops deleted files | Safe writes, branches, incremental parsing | 2–3 days |
| 8. Evaluation | Click only, 37 questions | Three stacks, held-out sets, more measures | 4–6 days |
| 9. Security | Skips secret file names, approval fingerprint | Content redaction, approval expiry, recovery | 2–3 days |
| UI (section 12) | Chat, onboarding, actions | Connect, progress, file types, architecture pages | 2–3 days |

Total: roughly **27–44 focused days**. These are estimates, not measurements.

## Reuse and risks

- **Reuse:** hybrid search, rank fusion, quote checking, approval gate and evaluator.
- **Search scores:** changing chunking changes results. Python chunking should stay as it is.
- **Stored index:** a new data model would require re-indexing every repository.
- **Existing weakness:** `ingest.py` writes vectors, chunks and metadata one after another. An interrupted run could leave them mismatched.
- **Existing weakness:** a secret written inside an ordinary file is still sent to OpenAI.

## Recommended scope before the deadline

| Order | Change | Done when | Estimate |
|---|---|---|---|
| 1 | Tests for current behaviour | Chunking, quote check and approval tests pass | 0.5 day |
| 2 | Safe index writes | A simulated failure keeps the previous index usable | 0.25 day |
| 3 | Redact likely secrets | Test secrets never reach the embedding or model input | 0.25 day |
| 4 | Parser registry and Java adapter | Spring Petclinic splits by class and method; a parser error falls back safely | 0.75 day |
| 5 | Small Java check | About 10 questions with measured results | 0.5 day |

| Date | Goal |
|---|---|
| Sun 29 Nov – Tue 1 Dec | Changes 1–5, about 2.25 days of work |
| Wed 2 Dec | Feature freeze, regression run, README update |
| Thu 3 Dec | Record demo |
| Fri 4 Dec | Submit by 6 PM |

If a change is not tested by the end of 1 December, leave it out of the submission.

## Roadmap after the hackathon

1. TypeScript, XML, YAML, JSON, SQL and Dockerfile adapters.
2. Unified knowledge model, then evidence-backed relationship discovery.
3. Relationship-based retrieval and architecture views.
4. Atomic claim checking, branch-aware sync and three-stack evaluation.
5. Approval expiry and recovery from partial actions.
