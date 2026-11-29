"""Stand-ins so tests need no API key and no network."""
import contextlib
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace


class FakeClient:
    """Records every text sent for embedding."""

    def __init__(self, fail=False):
        self.sent, self.fail, self.embeddings = [], fail, self

    def create(self, model, input):
        if self.fail:
            raise ConnectionError("simulated API failure")
        texts = [input] if isinstance(input, str) else input
        self.sent += texts
        return SimpleNamespace(data=[SimpleNamespace(embedding=[1.0, float(len(t) % 7), 0.5])
                                     for t in texts])


def quietly(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


@contextlib.contextmanager
def temporary_folder():
    """Work inside a throwaway folder, so real data/ and repos/ are never touched."""
    before, folder = os.getcwd(), tempfile.mkdtemp()
    os.chdir(folder)
    try:
        yield Path(folder)
    finally:
        os.chdir(before)
        shutil.rmtree(folder, ignore_errors=True)


def commit(folder, files, message="change"):
    """Write files (None deletes one) into a Git repository and commit them."""
    folder.mkdir(parents=True, exist_ok=True)
    run = lambda *a: subprocess.run(["git", *a], cwd=folder, check=True, capture_output=True)
    if not (folder / ".git").exists():
        run("init", "-q")
    for name, text in files.items():
        path = folder / name
        if text is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    run("add", "-A", "-f")
    run("-c", "user.name=Test", "-c", "user.email=test@example.com",
        "-c", "commit.gpgsign=false", "commit", "-q", "-m", message)
