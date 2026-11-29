"""Compare ranking settings without fooling ourselves.

  python tune.py pallets__click

The best setting is chosen on half of the questions, then checked on the other half,
which played no part in the choice.
"""
import json
import sys

from dotenv import load_dotenv
from openai import OpenAI

from evaluate import matches
from search import TUNING, search

BASELINE = {"rrf": 60, "vector_weight": 1.0, "docs_weight": 1.0}
OPTIONS = [
    ("Baseline", {}),
    ("Favour embeddings", {"vector_weight": 2.0}),
    ("Sharper top ranks", {"rrf": 10}),
    ("Docs slightly lower", {"docs_weight": 0.8}),
    ("Docs lower", {"docs_weight": 0.6}),
    ("Embeddings + docs slightly lower", {"vector_weight": 2.0, "docs_weight": 0.8}),
    ("Sharper + docs slightly lower", {"rrf": 10, "docs_weight": 0.8}),
]


class RememberingClient:
    """Embeds each question once, however many settings are compared."""

    def __init__(self, client):
        self.client, self.seen, self.embeddings = client, {}, self

    def create(self, model, input):
        if input not in self.seen:
            self.seen[input] = self.client.embeddings.create(model=model, input=input)
        return self.seen[input]


def score(ranks):
    total = len(ranks)
    return (sum(r is not None and r <= 5 for r in ranks) / total,
            sum(r is not None for r in ranks) / total,
            sum(1 / r for r in ranks if r) / total)


def compare(repo, cases, client):
    rows = []
    for name, change in OPTIONS:
        setting = {**BASELINE, **change}
        ranks = []
        for case in cases:
            results = search(repo, case["question"], k=10, client=client, tuning=setting)
            ranks.append(next((n for n, r in enumerate(results, 1)
                               if matches(r, case["expected"])), None))
        rows.append({"name": name, "setting": setting, "choose": score(ranks[0::2]),
                     "check": score(ranks[1::2]), "all": score(ranks)})
        print(f"Finished: {name}")
    return rows


def report(rows):
    show = lambda s: f"{s[0]:.0%} | {s[1]:.0%} | {s[2]:.2f}"
    lines = []
    for key, title in [("choose", "Half used to choose"), ("check", "Half held back to check"),
                       ("all", "All questions")]:
        lines += [f"\n## {title}", "| Setting | Hit@5 | Hit@10 | MRR@10 |", "|---|---|---|---|"]
        lines += [f"| {r['name']} | {show(r[key])} |" for r in rows]
    base = rows[0]
    # Highest Hit@5 on the choosing half; MRR breaks ties; the baseline wins equal scores.
    best = max(rows, key=lambda r: (r["choose"][0], r["choose"][2]))
    held = all(new >= old - 1e-9 for new, old in zip(best["check"], base["check"]))
    better = any(new > old + 1e-9 for new, old in zip(best["check"], base["check"]))
    if best is base or not (held and better):
        verdict = (f"Keep the baseline. '{best['name']}' did not clearly improve "
                   "on the held-back questions." if best is not base else
                   "Keep the baseline. No setting beat it on the choosing half.")
    else:
        verdict = (f"Use '{best['name']}'. In search.py set:\n\n"
                   f"    TUNING = {json.dumps(best['setting'])}")
    return "\n".join(lines) + f"\n\n## Recommendation\n{verdict}\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tune.py <repo_folder>")
    load_dotenv()
    with open("eval_click.jsonl", encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    cases = [c for c in cases if c["expected"]]
    text = f"# Ranking comparison\n\nCurrent setting: {json.dumps(TUNING)}\n" + report(
        compare(sys.argv[1], cases, RememberingClient(OpenAI())))
    with open("tuning_report.md", "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text)
