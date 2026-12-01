"""Hybrid search: meaning (embeddings) combined with keywords (BM25).

  python search.py pallets__click "How are command line options parsed?"
"""
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from ingest import MODEL
from store import read_index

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
    return read_index(folder)


HISTORY = ("commit", "issue", "pull request")

# How the two ranked lists are combined. Compare other values with: python tune.py
TUNING = {"rrf": 60, "vector_weight": 1.0, "docs_weight": 0.6}


def search(repo, question, k=5, client=None, mode="hybrid", expand=0, history=0,
           tuning=None):
    """mode is 'hybrid', 'vector' or 'keyword', so their accuracy can be compared.
    Code and docs are ranked on their own; 'history' adds that many commits and issues."""
    chunks, vectors, meta = load_index(repo)
    query = None
    if mode in ("hybrid", "vector"):
        client = client or OpenAI()
        query = np.array(client.embeddings.create(model=MODEL, input=question).data[0].embedding)

    code = [i for i, c in enumerate(chunks) if c["kind"] not in HISTORY]
    tuning = {**TUNING, **(tuning or {})}
    picked = rank(chunks, vectors, code, question, query, mode, tuning)[:k]
    if expand:
        picked += called_functions(chunks, picked, expand)
        # Follow Java dependencies across files.
        picked += called_java_types(chunks, picked, expand)
    if history:
        past = [i for i, c in enumerate(chunks) if c["kind"] in HISTORY]
        if re.search(r"\b(recent|recently|latest|newest|last)\b", question.lower()):
            picked += [i for i in past if chunks[i]["kind"] == "commit"][:history]
        found = rank(chunks, vectors, past, question, query, mode, tuning)
        picked += [i for i in found if i not in picked][:history]

    results = []
    for i in picked:
        c = chunks[i]
        if meta.get("source_type") == "local":
            base = link = ""
        elif "url" in c:
            base = link = c["url"]
        else:
            base = f"{meta['url']}/blob/{meta['commit']}/{c['path']}"
            link = f"{base}#L{c['start']}-L{c['end']}"
        results.append({**c, "base": base, "link": link})
    return results


def rank(chunks, vectors, pool, question, query, mode, tuning):
    """Order the chunks in 'pool' by relevance and return their positions."""
    if not pool:
        return []
    rankings, weights = [], []
    if mode in ("hybrid", "vector"):
        rows = vectors[pool]
        scores = rows @ query / (np.linalg.norm(rows, axis=1) * np.linalg.norm(query))
        rankings.append([pool[j] for j in np.argsort(-scores)[:50]])
        weights.append(tuning["vector_weight"])
    if mode in ("hybrid", "keyword"):
        documents = [tokenize(f"{c['path']} {c['symbol']} {c['symbol']} {c['text']}")
                     for c in (chunks[i] for i in pool)]
        scores = bm25(documents, tokenize(question))
        rankings.append([pool[j] for j in np.argsort(-scores)[:50] if scores[j] > 0])
        weights.append(1.0)

    # Reciprocal rank fusion: a chunk ranked high in either list rises to the top.
    fused = Counter()
    for ranking, weight in zip(rankings, weights):
        for position, i in enumerate(ranking):
            fused[int(i)] += weight / (tuning["rrf"] + position)
    for i in fused:
        if chunks[i]["kind"] == "doc" or chunks[i]["path"].endswith((".md", ".rst")):
            fused[i] *= tuning["docs_weight"]
    if "test" not in question.lower():
        for i in fused:
            if chunks[i]["path"].startswith("tests/"):
                fused[i] *= 0.5

    return [i for i, _ in fused.most_common()]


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


def called_java_types(chunks, picked, limit):
    """
    Follow Java type references across files.

    Example:
    OwnerController -> OwnerService -> OwnerRepository

    Uses only types actually found in the indexed repository.
    """
    from collections import defaultdict

    by_owner = defaultdict(list)
    type_owner = {}

    for i, chunk in enumerate(chunks):
        if chunk.get("language") != "java":
            continue

        symbol = chunk.get("symbol", "")
        if not symbol:
            continue

        owner = symbol.split(".")[0]
        by_owner[owner].append(i)

        if chunk.get("kind") == "class":
            simple_name = symbol.split(".")[-1]
            type_owner[simple_name] = owner

    added = []
    seen = set(picked)
    queue = list(picked)

    for index in queue:
        if len(added) >= limit:
            break

        chunk = chunks[index]

        if chunk.get("language") != "java":
            continue

        if chunk["path"].startswith("tests/"):
            continue

        current_owner = chunk.get("symbol", "").split(".")[0]

        # Find references to classes that exist in this repository.
        names = re.findall(
            r"\b[A-Z][A-Za-z0-9_]*\b",
            chunk["text"]
        )

        for name in dict.fromkeys(names):
            target_owner = type_owner.get(name)

            if not target_owner or target_owner == current_owner:
                continue

            if target_owner not in by_owner:
                continue

            # Prefer the target class declaration/header.
            candidates = sorted(
                by_owner[target_owner],
                key=lambda i: (
                    chunks[i].get("kind") != "class",
                    chunks[i]["start"]
                )
            )

            # Include a small number of relevant chunks.
            for candidate in candidates[:3]:
                if candidate in seen:
                    continue

                seen.add(candidate)
                added.append(candidate)
                queue.append(candidate)

                if len(added) >= limit:
                    break

            if len(added) >= limit:
                break

    return added

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python search.py <repo_folder> "<question>"')
    load_dotenv()
    for r in search(sys.argv[1], sys.argv[2]):
        print(f"\n{r['path']}:{r['start']}-{r['end']}  {r['symbol']}")
        print(f"       {r['link']}")
