# Accuracy report: spring-projects__spring-petclinic

Commit `6b2ad3e46f`, 12 search questions.

| Setup | Hit@5 | Hit@10 | MRR@10 | Found anywhere in results |
|---|---|---|---|---|
| Keyword only | 58% | 75% | 0.39 | 75% |
| Embeddings only | 83% | 100% | 0.81 | 100% |
| Hybrid | 92% | 100% | 0.53 | 100% |
| Hybrid, 16 results | 92% | 100% | 0.53 | 100% |
| Hybrid + follow calls | 92% | 100% | 0.53 | 100% |

## Missed by the final setup

## Answers
| Answer check | Result |
|---|---|
| Answers citing an expected file | 4/4 |
| Claims with a verified quote | 15/15 |
| Unanswerable questions refused | 3/3 |
