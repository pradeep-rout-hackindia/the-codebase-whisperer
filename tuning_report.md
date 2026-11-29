# Ranking comparison

Current setting: {"rrf": 60, "vector_weight": 1.0, "docs_weight": 0.6}

## Half used to choose
| Setting | Hit@5 | Hit@10 | MRR@10 |
|---|---|---|---|
| Baseline | 62% | 88% | 0.45 |
| Favour embeddings | 69% | 81% | 0.47 |
| Sharper top ranks | 69% | 81% | 0.44 |
| Docs slightly lower | 81% | 88% | 0.69 |
| Docs lower | 88% | 94% | 0.73 |
| Embeddings + docs slightly lower | 81% | 94% | 0.76 |
| Sharper + docs slightly lower | 75% | 94% | 0.62 |

## Half held back to check
| Setting | Hit@5 | Hit@10 | MRR@10 |
|---|---|---|---|
| Baseline | 44% | 69% | 0.29 |
| Favour embeddings | 44% | 62% | 0.36 |
| Sharper top ranks | 56% | 75% | 0.34 |
| Docs slightly lower | 56% | 75% | 0.43 |
| Docs lower | 62% | 81% | 0.47 |
| Embeddings + docs slightly lower | 56% | 75% | 0.47 |
| Sharper + docs slightly lower | 62% | 81% | 0.48 |

## All questions
| Setting | Hit@5 | Hit@10 | MRR@10 |
|---|---|---|---|
| Baseline | 53% | 78% | 0.37 |
| Favour embeddings | 56% | 72% | 0.41 |
| Sharper top ranks | 62% | 78% | 0.39 |
| Docs slightly lower | 69% | 81% | 0.56 |
| Docs lower | 75% | 88% | 0.60 |
| Embeddings + docs slightly lower | 69% | 84% | 0.62 |
| Sharper + docs slightly lower | 69% | 88% | 0.55 |

## Recommendation
Use 'Docs lower'. In search.py set:

    TUNING = {"rrf": 60, "vector_weight": 1.0, "docs_weight": 0.6}
