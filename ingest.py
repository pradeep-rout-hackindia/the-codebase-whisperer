"""Clone (or update) a repository, chunk it and build a search index.

  python ingest.py https://github.com/pallets/click --dry-run   # free, no API calls
  python ingest.py https://github.com/pallets/click             # builds the index
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from chunker import chunk_file

MODEL = "text-embedding-3-small"
PRICE_PER_MILLION = 0.02
EXTENSIONS = {".py", ".md", ".rst", ".txt", ".toml", ".yml", ".yaml", ".cfg", ".ini"}
MAX_FILE_BYTES = 500_000
BATCH = 40


def git(*args, cwd=None):
    result = subprocess.run(["git", *args], cwd=cwd, check=True,
                            capture_output=True, text=True, encoding="utf-8")
    return result.stdout


def repo_name(url):
    owner, name = url.rstrip("/").removesuffix(".git").split("/")[-2:]
    return f"{owner}__{name}"


def sync(url):
    folder = Path("repos") / repo_name(url)
    if folder.exists():
        git("pull", "--ff-only", cwd=folder)
    else:
        git("clone", url, str(folder))
    return folder, git("rev-parse", "HEAD", cwd=folder).strip()


def collect_chunks(folder):
    chunks = []
    for path in git("ls-files", "-z", cwd=folder).split("\0"):
        file = folder / path
        if not path or file.is_symlink() or not file.is_file():
            continue
        if file.suffix not in EXTENSIONS or file.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            source = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        chunks.extend(chunk_file(path, source))
    return chunks


def embed_input(chunk):
    return f"File: {chunk['path']}\nSymbol: {chunk['symbol']}\n\n{chunk['text']}"


def load_cache(out):
    """Vectors from the last run, so unchanged chunks are never paid for twice."""
    if not (out / "chunks.jsonl").exists():
        return {}
    with open(out / "chunks.jsonl", encoding="utf-8") as f:
        old = [json.loads(line) for line in f]
    vectors = np.load(out / "vectors.npy")
    return {c["hash"]: v for c, v in zip(old, vectors)}


def build_index(url, client=None, dry_run=False):
    folder, commit = sync(url)
    chunks = collect_chunks(folder)
    if not chunks:
        raise SystemExit("No supported files found in this repository.")
    for c in chunks:
        c["hash"] = hashlib.sha256(embed_input(c).encode()).hexdigest()

    out = Path("data") / repo_name(url)
    cache = load_cache(out)
    new = [c for c in chunks if c["hash"] not in cache]
    estimate = sum(len(embed_input(c)) for c in new) / 4  # roughly 4 characters per token
    print(f"Commit   : {commit[:10]}")
    print(f"Files    : {len({c['path'] for c in chunks})}")
    print(f"Chunks   : {len(chunks)} ({len(new)} need embedding)")
    print(f"Est. cost: ${estimate / 1e6 * PRICE_PER_MILLION:.4f}")
    if dry_run:
        return

    if new:
        client = client or OpenAI()
        for i in range(0, len(new), BATCH):
            batch = new[i:i + BATCH]
            response = client.embeddings.create(model=MODEL, input=[embed_input(c) for c in batch])
            for chunk, item in zip(batch, response.data):
                cache[chunk["hash"]] = np.array(item.embedding, dtype=np.float32)
            print(f"Embedded {i + len(batch)}/{len(new)}")

    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "vectors.npy", np.stack([cache[c["hash"]] for c in chunks]))
    with open(out / "chunks.jsonl", "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c) + "\n")
    meta = {"url": url.rstrip("/").removesuffix(".git"), "commit": commit}
    (out / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print(f"Index saved to {out}")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("url", help="GitHub repository URL")
    args.add_argument("--dry-run", action="store_true", help="count chunks and cost only")
    options = args.parse_args()
    load_dotenv()
    build_index(options.url, dry_run=options.dry_run)
