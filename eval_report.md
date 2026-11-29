# Accuracy report: pallets__click

Commit `08b803cf32`, 32 search questions.

| Setup | Hit@5 | Hit@10 | MRR@10 | Found anywhere in results |
|---|---|---|---|---|
| Keyword only | 66% | 75% | 0.52 | 75% |
| Embeddings only | 81% | 88% | 0.65 | 88% |
| Hybrid | 75% | 91% | 0.60 | 91% |
| Hybrid, 16 results | 75% | 91% | 0.60 | 97% |
| Hybrid + follow calls | 75% | 91% | 0.60 | 97% |

## Missed by the final setup
- How do I test a command and capture its output and exit code?

## Answers
| Answer check | Result |
|---|---|
| Answers citing an expected file | 9/10 |
| Claims with a verified quote | 68/68 |
| Unanswerable questions refused | 4/5 |
