"""Find the code most relevant to a question.

  python search.py pallets__click "How are command line options parsed?"
"""
import json
import sys
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from ingest import MODEL


def search(repo, question, k=5, client=None):
    folder = Path("data") / repo
    if not (folder / "meta.json").exists():
        raise SystemExit(f"No index for '{repo}'. Run ingest.py first.")
    with open(folder / "chunks.jsonl", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    vectors = np.load(folder / "vectors.npy")
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))

    client = client or OpenAI()
    query = np.array(client.embeddings.create(model=MODEL, input=question).data[0].embedding)
    scores = vectors @ query / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(query))

    results = []
    for i in np.argsort(scores)[::-1][:k]:
        c = chunks[i]
        link = f"{meta['url']}/blob/{meta['commit']}/{c['path']}#L{c['start']}-L{c['end']}"
        results.append({**c, "score": float(scores[i]), "link": link})
    return results


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python search.py <repo_folder> "<question>"')
    load_dotenv()
    for r in search(sys.argv[1], sys.argv[2]):
        print(f"\n{r['score']:.3f}  {r['path']}:{r['start']}-{r['end']}  {r['symbol']}")
        print(f"       {r['link']}")
