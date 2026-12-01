"""Saves and loads an index so that an interrupted run cannot damage the last good one.

New data goes into new files. Replacing meta.json, which names those files, is the
single step that switches to them.
"""
import json
import os
import uuid
from pathlib import Path

import numpy as np


def read_meta(folder):
    return json.loads((Path(folder) / "meta.json").read_text(encoding="utf-8"))


def _read_chunks(folder, meta):
    with open(folder / meta.get("chunks_file", "chunks.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def read_chunks(folder):
    """Read indexed chunks without loading the embedding matrix."""
    folder = Path(folder)
    return _read_chunks(folder, read_meta(folder))


def read_index(folder):
    """Return (chunks, vectors, meta). Also reads indexes made by earlier versions."""
    folder = Path(folder)
    meta = read_meta(folder)
    chunks = _read_chunks(folder, meta)
    vectors = np.load(folder / meta.get("vectors_file", "vectors.npy"))
    if len(chunks) != len(vectors):
        raise ValueError(f"The index in {folder} is damaged. Run ingest.py again.")
    return chunks, vectors, meta


def save_index(folder, chunks, vectors, meta):
    if len(chunks) != len(vectors):
        raise ValueError("Every chunk needs exactly one vector.")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    previous = read_meta(folder) if (folder / "meta.json").exists() else None
    version = uuid.uuid4().hex[:8]
    meta = {**meta, "chunks_file": f"chunks-{version}.jsonl",
            "vectors_file": f"vectors-{version}.npy"}

    with open(folder / meta["vectors_file"], "wb") as f:
        np.save(f, vectors)
    with open(folder / meta["chunks_file"], "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk) + "\n")
    temporary = folder / "meta.json.tmp"
    temporary.write_text(json.dumps(meta), encoding="utf-8")
    os.replace(temporary, folder / "meta.json")  # the switch

    # Keep the new and the previous version (a reader may still be using it).
    keep = {meta["chunks_file"], meta["vectors_file"]}
    if previous:
        keep |= {previous.get("chunks_file", "chunks.jsonl"),
                 previous.get("vectors_file", "vectors.npy")}
    for old in [*folder.glob("chunks*.jsonl"), *folder.glob("vectors*.npy")]:
        if old.name not in keep:
            try:
                old.unlink()
            except OSError:
                pass  # in use on Windows; removed on a later run
