# Accuracy report: pallets__click

Commit `08b803cf32`, 32 search questions.

| Setup | Hit@5 | Hit@10 | MRR@10 | Found anywhere in results |
|---|---|---|---|---|
| Keyword only | 66% | 75% | 0.52 | 75% |
| Embeddings only | 81% | 88% | 0.64 | 88% |
| Hybrid | 75% | 88% | 0.60 | 88% |
| Hybrid, 16 results | 75% | 88% | 0.60 | 97% |
| Hybrid + follow calls | 75% | 88% | 0.60 | 94% |

## Missed by the final setup
- How do I test a command and capture its output and exit code?
- How are tab completion requests from the shell handled?

## Answers
| Answer check | Result |
|---|---|
| Answers citing an expected file | 9/10 |
| Claims with a verified quote | 64/65 |
| Unanswerable questions refused | 4/5 |
