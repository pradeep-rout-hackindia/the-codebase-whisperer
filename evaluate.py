"""Measure accuracy against a test set.

  python evaluate.py pallets__click             # search accuracy (costs almost nothing)
  python evaluate.py pallets__click --answers   # also tests answers (about 15 model calls)
"""
import argparse
import json

from dotenv import load_dotenv

from answer import ask
from search import load_index, search

SETUPS = [  # name, options passed to search()
    ("Keyword only", {"mode": "keyword", "k": 10}),
    ("Embeddings only", {"mode": "vector", "k": 10}),
    ("Hybrid", {"mode": "hybrid", "k": 10}),
    ("Hybrid, 16 results", {"mode": "hybrid", "k": 16}),
    ("Hybrid + follow calls", {"mode": "hybrid", "k": 10, "expand": 6}),
]


def matches(chunk, targets):
    for target in targets:
        path, symbol = target.split("::")
        if chunk["path"] == path and (chunk["symbol"] == symbol
                                      or chunk["symbol"].startswith(symbol + ".")):
            return True
    return False


def report_name(stem, repo, extension):
    """Click keeps the original file names; other repositories get their own files."""
    suffix = "" if repo == "pallets__click" else f"_{repo}"
    return f"{stem}{suffix}.{extension}"


def evaluate_search(repo, cases):
    lines = ["| Setup | Hit@5 | Hit@10 | MRR@10 | Found anywhere in results |",
             "|---|---|---|---|---|"]
    misses = []
    for name, options in SETUPS:
        ranks = []
        for case in cases:
            results = search(repo, case["question"], **options)
            rank = next((n for n, r in enumerate(results, 1)
                         if matches(r, case["expected"])), None)
            ranks.append(rank)
            if rank is None and name == SETUPS[-1][0]:
                misses.append(case["question"])
        total = len(cases)
        hit = lambda k: sum(r is not None and r <= k for r in ranks) / total
        mrr = sum(1 / r for r in ranks if r and r <= 10) / total
        found = sum(r is not None for r in ranks) / total
        lines.append(f"| {name} | {hit(5):.0%} | {hit(10):.0%} | {mrr:.2f} | {found:.0%} |")
        print(f"Finished: {name}")
    return "\n".join(lines), misses


def evaluate_answers(repo, answerable, unanswerable):
    refused, right_file, verified, total = 0, 0, 0, 0
    review = []
    for case in answerable + unanswerable:
        reply = ask(repo, case["question"])
        review.append({"question": case["question"], "found": reply["found"],
                       "claims": reply["claims"], "missing": reply["missing"]})
        if case["expected"]:
            files = {t.split("::")[0] for t in case["expected"]}
            cited = {c["label"].rsplit(":", 1)[0] for cl in reply["claims"] for c in cl["citations"]}
            right_file += bool(files & cited)
            verified += sum(cl["verified"] for cl in reply["claims"])
            total += len(reply["claims"])
        else:
            refused += not reply["found"]
        print(f"Answered: {case['question']}")
    with open(report_name("eval_answers", repo, "json"), "w", encoding="utf-8") as f:
        json.dump(review, f, indent=2, ensure_ascii=False)
    return "\n".join([
        "| Answer check | Result |", "|---|---|",
        f"| Answers citing an expected file | {right_file}/{len(answerable)} |",
        f"| Claims with a verified quote | {verified}/{total} |",
        f"| Unanswerable questions refused | {refused}/{len(unanswerable)} |"])


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("repo")
    args.add_argument("--tests", default="eval_click.jsonl")
    args.add_argument("--answers", action="store_true")
    options = args.parse_args()
    load_dotenv()

    with open(options.tests, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    answerable = [c for c in cases if c["expected"]]
    unanswerable = [c for c in cases if not c["expected"]]

    chunks, _, meta = load_index(options.repo)
    for case in answerable:
        if not any(matches(c, case["expected"]) for c in chunks):
            raise SystemExit(f"Expected code is not in the index: {case['expected']}")

    table, misses = evaluate_search(options.repo, answerable)
    report = (f"# Accuracy report: {options.repo}\n\nCommit `{meta['commit'][:10]}`, "
              f"{len(answerable)} search questions.\n\n{table}\n\n"
              "## Missed by the final setup\n" + "".join(f"- {q}\n" for q in misses))
    if options.answers:
        report += "\n## Answers\n" + evaluate_answers(options.repo, answerable[::3][:10], unanswerable) + "\n"
    with open(report_name("eval_report", options.repo, "md"), "w", encoding="utf-8") as f:
        f.write(report)
    print("\n" + report)
