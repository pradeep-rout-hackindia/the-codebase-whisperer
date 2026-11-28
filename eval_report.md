# Accuracy report: pallets__click

Commit `08b803cf32`, 32 search questions.

| Setup | Hit@5 | Hit@10 | MRR@10 | Found anywhere in results |
|---|---|---|---|---|
| Keyword only | 56% | 66% | 0.38 | 66% |
| Embeddings only | 62% | 72% | 0.37 | 72% |
| Hybrid | 53% | 78% | 0.37 | 78% |
| Hybrid, 16 results | 53% | 78% | 0.37 | 84% |
| Hybrid + follow calls | 53% | 78% | 0.37 | 84% |

## Missed by the final setup
- What is the top-level entry point that runs a command as an application and exits?
- How can one command call another and pass along its own parameters?
- How is the help text line for a single option built, including its default and environment variable?
- How do I test a command and capture its output and exit code?
- How are tab completion requests from the shell handled?

## Answers
| Answer check | Result |
|---|---|
| Answers citing an expected file | 8/10 |
| Claims with a verified quote | 60/60 |
| Unanswerable questions refused | 5/5 |
