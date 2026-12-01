"""Clone (or update) a repository, chunk it and build a search index.

  python ingest.py https://github.com/pallets/click --dry-run   # free, no API calls
  python ingest.py https://github.com/pallets/click             # builds the index
"""
import argparse
import hashlib
import os
import subprocess
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

from chunker import chunk_file, failures
from history import commit_chunks, issue_chunks
from redact import redact
from repository import local_repository_id, validate_local_folder
from store import read_index, save_index

MODEL = "text-embedding-3-small"
PRICE_PER_MILLION = 0.02
# Every readable text file is indexed, except these.
SKIP_FOLDERS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "vendor",
    "dist", "build", "target", "bin", "obj", ".gradle", "__pycache__",
    ".tox", ".nox", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".cache",
    "site-packages", "__pypackages__", "coverage", "htmlcov", ".next", ".nuxt",
    ".turbo",
}
SKIP_ENDINGS = (".lock", ".min.js", ".min.css", ".map", ".svg")
SKIP_NAMES = {"package-lock.json", "pnpm-lock.yaml", "go.sum"}
# Likely secrets are never sent to the model.
SECRET_ENDINGS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")
SECRET_STARTS = (".env", "id_rsa", "id_ed25519", "credentials", "secrets.")
MAX_FILE_BYTES = 500_000
BATCH = 40


def git(*args, cwd=None):
    result = subprocess.run(["git", *args], cwd=cwd, check=True,
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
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


def wanted(path):
    parts = path.replace("\\", "/").lower().split("/")
    name = parts[-1]
    return not (set(parts[:-1]) & SKIP_FOLDERS or name in SKIP_NAMES
                or name.endswith(SKIP_ENDINGS + SECRET_ENDINGS)
                or name.startswith(SECRET_STARTS))


def local_paths(folder):
    for root, directories, files in os.walk(folder, followlinks=False):
        directories.sort()
        files.sort()
        relative = Path(root).relative_to(folder)
        directories[:] = [
            name for name in directories
            if not (Path(root) / name).is_symlink()
            and wanted((relative / name).as_posix() + "/placeholder")
        ]
        for name in files:
            path = relative / name
            if wanted(path.as_posix()):
                yield path.as_posix()


def collect_chunks(folder, include_untracked=False):
    chunks, redacted = [], 0
    failures.clear()
    try:
        arguments = ["ls-files", "-z"]
        if include_untracked:
            arguments += ["--cached", "--others", "--exclude-standard"]
        paths = git(*arguments, cwd=folder).split("\0")
    except subprocess.CalledProcessError:
        if not include_untracked:
            raise
        paths = local_paths(folder)

    root = Path(folder).resolve()
    for path in paths:
        if not path or not wanted(path):
            continue
        file = root / path
        if not path or file.is_symlink() or not file.is_file():
            continue
        try:
            if not file.resolve().is_relative_to(root) or file.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        try:
            source = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # binary, or text that is not UTF-8
        if "\0" in source:
            continue
        source, found = redact(source, path)
        redacted += found
        chunks.extend(chunk_file(path, source))
    if redacted:
        print(f"Redacted : {redacted} likely secrets")
    for path, reason in failures[:5]:
        print(f"Parsed as plain text: {path} ({reason})")
    if len(failures) > 5:
        print(f"...and {len(failures) - 5} more files parsed as plain text")
    return chunks


def collect_history(folder, repo_url, out):
    chunks = commit_chunks(git, folder, repo_url)
    try:
        chunks += issue_chunks(repo_url)
    except OSError as error:
        print(f"Issues not refreshed ({error}). Keeping the previous ones.")
        if (out / "meta.json").exists():
            old = read_index(out)[0]
            chunks += [c for c in old if c["kind"] in ("issue", "pull request")]
    return chunks


def embed_input(chunk):
    return f"File: {chunk['path']}\nSymbol: {chunk['symbol']}\n\n{chunk['text']}"


def load_cache(out):
    """Vectors from the last run, so unchanged chunks are never paid for twice."""
    if not (out / "meta.json").exists():
        return {}
    try:
        old, vectors, _ = read_index(out)
    except (OSError, ValueError):
        return {}  # unreadable: embed everything again
    return {c["hash"]: v for c, v in zip(old, vectors)}


def build_index(url, client=None, dry_run=False):
    folder, commit = sync(url)
    chunks = collect_chunks(folder)
    if not chunks:
        raise SystemExit("No supported files found in this repository.")
    history = collect_history(folder, url.rstrip("/").removesuffix(".git"),
                              Path("data") / repo_name(url))
    return _build_index(folder, repo_name(url), url.rstrip("/").removesuffix(".git"),
                        commit, history, client=client, dry_run=dry_run, chunks=chunks)


def build_local_index(path, client=None, dry_run=False):
    folder = validate_local_folder(str(path))
    repo = local_repository_id(folder)
    chunks = collect_chunks(folder, include_untracked=True)
    snapshot = hashlib.sha1()
    for chunk in chunks:
        snapshot.update(embed_input(chunk).encode("utf-8"))
        snapshot.update(b"\0")
    commit = snapshot.hexdigest()
    _build_index(folder, repo, "", commit, [], client=client, dry_run=dry_run,
                 local_path=folder, chunks=chunks)
    return repo


def _build_index(folder, repo, repo_url, commit, history, client=None, dry_run=False,
                 local_path=None, chunks=None):
    if chunks is None:
        chunks = collect_chunks(folder, include_untracked=local_path is not None)
    if not chunks:
        raise SystemExit("No supported files found in this repository.")
    out = Path("data") / repo
    print(f"History  : {sum(c['kind'] == 'commit' for c in history)} commits, "
          f"{sum(c['kind'] != 'commit' for c in history)} issues and pull requests")
    files = len({c["path"] for c in chunks})
    chunks += history
    for c in chunks:
        c["hash"] = hashlib.sha256(embed_input(c).encode()).hexdigest()

    cache = load_cache(out)
    new = [c for c in chunks if c["hash"] not in cache]
    estimate = sum(len(embed_input(c)) for c in new) / 4  # roughly 4 characters per token
    print(f"Commit   : {commit[:10]}")
    print(f"Files    : {files}")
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

    vectors = np.stack([cache[c["hash"]] for c in chunks])
    meta = {"url": repo_url, "commit": commit,
            "source_type": "local" if local_path is not None else "github"}
    if local_path is not None:
        meta.update({"local_path": str(local_path), "name": local_path.name})
    save_index(out, chunks, vectors, meta)
    print(f"Index saved to {out}")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("url", help="GitHub repository URL")
    args.add_argument("--dry-run", action="store_true", help="count chunks and cost only")
    options = args.parse_args()
    load_dotenv()
    build_index(options.url, dry_run=options.dry_run)
