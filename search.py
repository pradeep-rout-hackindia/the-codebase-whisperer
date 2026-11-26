"""Hybrid search: meaning (embeddings) combined with keywords (BM25).

  python search.py pallets__click "How are command line options parsed?"
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from ingest import MODEL

STOPWORDS = set("a an and are as at be by can do does for from how i in is it of on or "
                "that the this to what when where which why with".split())


def stem(word):
    """So that 'parsed', 'parsing', 'parses' and 'parse' all match each other."""
    for suffix in ("ing", "ed", "es", "s", "e"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)]
    return word


def tokenize(text):
    """'parse_args' and 'parseArgs' both give: the full name, 'parse' and 'args'."""
    tokens = []
    for word in re.findall(r"[A-Za-z0-9_]+", text):
        parts = [p.lower() for p in
                 re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+", word)]
        whole = word.lower().strip("_")
        tokens.extend(parts)
        if whole and parts != [whole]:
            tokens.append(whole)
    return [stem(t) for t in tokens if t not in STOPWORDS]


def bm25(documents, query, k1=1.5, b=0.75):
    counts = [Counter(d) for d in documents]
    average = sum(len(d) for d in documents) / len(documents) or 1
    scores = np.zeros(len(documents))
    for term in set(query):
        having = sum(term in c for c in counts)
        if not having:
            continue
        idf = math.log(1 + (len(documents) - having + 0.5) / (having + 0.5))
        for i, c in enumerate(counts):
            if term in c:
                length = k1 * (1 - b + b * len(documents[i]) / average)
                scores[i] += idf * c[term] * (k1 + 1) / (c[term] + length)
    return scores


def load_index(repo):
    folder = Path("data") / repo
    if not (folder / "meta.json").exists():
        raise SystemExit(f"No index for '{repo}'. Run ingest.py first.")
    with open(folder / "chunks.jsonl", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    return chunks, np.load(folder / "vectors.npy"), meta


def search(repo, question, k=5, client=None, mode="hybrid", expand=0):
    """mode is 'hybrid', 'vector' or 'keyword', so their accuracy can be compared."""
    chunks, vectors, meta = load_index(repo)
    rankings = []
    if mode in ("hybrid", "vector"):
        client = client or OpenAI()
        query = np.array(client.embeddings.create(model=MODEL, input=question).data[0].embedding)
        scores = vectors @ query / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(query))
        rankings.append(np.argsort(-scores)[:50])
    if mode in ("hybrid", "keyword"):
        documents = [tokenize(f"{c['path']} {c['symbol']} {c['symbol']} {c['text']}")
                     for c in chunks]
        scores = bm25(documents, tokenize(question))
        rankings.append([i for i in np.argsort(-scores)[:50] if scores[i] > 0])

    # Reciprocal rank fusion: a chunk ranked high in either list rises to the top.
    fused = Counter()
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            fused[int(i)] += 1 / (60 + rank)
    if "test" not in question.lower():
        for i in fused:
            if chunks[i]["path"].startswith("tests/"):
                fused[i] *= 0.5

    picked = [i for i, _ in fused.most_common(k)]
    if expand:
        picked += called_functions(chunks, picked, expand)

    results = []
    for i in picked:
        c = chunks[i]
        link = f"{meta['url']}/blob/{meta['commit']}/{c['path']}"
        results.append({**c, "base": link, "link": f"{link}#L{c['start']}-L{c['end']}"})
    return results


def called_functions(chunks, picked, limit):
    """Follow the code: add functions that the retrieved functions call in the same file."""
    by_name = {}
    for i, c in enumerate(chunks):
        if c["kind"] == "function":
            by_name.setdefault((c["path"], c["symbol"].split(".")[-1]), []).append(i)
    added, queue = [], list(picked)
    for i in queue:  # the queue grows, so calls are followed more than one step
        c = chunks[i]
        if c["path"].startswith("tests/") or not c["path"].endswith(".py"):
            continue
        for name in re.findall(r"(?:self\.|(?<![.\w]))([A-Za-z_]\w*)\(", c["text"]):
            matches = by_name.get((c["path"], name), [])
            if len(matches) == 1 and matches[0] not in queue and len(added) < limit:
                added.append(matches[0])
                queue.append(matches[0])
    return added


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python search.py <repo_folder> "<question>"')
    load_dotenv()
    for r in search(sys.argv[1], sys.argv[2]):
        print(f"\n{r['path']}:{r['start']}-{r['end']}  {r['symbol']}")
        print(f"       {r['link']}")
