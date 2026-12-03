"""Validation and connection helpers for user-provided repositories."""
import hashlib
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit


_REPOSITORY_PART = re.compile(r"[A-Za-z0-9_.-]+")


def local_folder_toggle_allowed():
    value = os.getenv("CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE")
    return value is not None and value.strip().lower() in {"1", "true", "yes", "on"}


def local_folders_enabled(ui_enabled=None):
    if ui_enabled is not None:
        return local_folder_toggle_allowed() and ui_enabled
    value = os.getenv("CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS")
    return value is not None and value.strip().lower() in {"0", "false", "no", "off"}


def validate_local_folder(value):
    if not value or not value.strip():
        raise ValueError("Enter a folder path.")
    try:
        folder = Path(value).expanduser().resolve(strict=True)
        if not folder.is_dir():
            raise ValueError
        with os.scandir(folder) as entries:
            next(entries, None)
    except (OSError, RuntimeError, ValueError):
        raise ValueError("The folder does not exist, is not a directory, or is unreadable.") from None
    return folder


def local_repository_id(folder):
    canonical = os.path.normcase(str(Path(folder).resolve()))
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return f"local__{fingerprint}"


def validate_github_url(value):
    try:
        parsed = urlsplit(value.strip())
        path = parsed.path.strip("/").split("/")
        if (parsed.scheme != "https" or parsed.netloc.lower() != "github.com"
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or len(path) != 2):
            raise ValueError
        owner, name = path
        if name.endswith(".git"):
            name = name[:-4]
        if (not owner or not name or owner in (".", "..") or name in (".", "..")
                or not _REPOSITORY_PART.fullmatch(owner)
                or not _REPOSITORY_PART.fullmatch(name)):
            raise ValueError
    except (AttributeError, ValueError):
        raise ValueError("Enter a GitHub URL in the form https://github.com/owner/repository.") from None
    return f"https://github.com/{owner}/{name}"


def connect_github_repository(value, client=None):
    url = validate_github_url(value)
    try:
        remote = subprocess.run(["git", "ls-remote", url, "HEAD"], check=True,
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise ValueError(
            "GitHub could not access this repository. Check the URL and your Git credentials."
        ) from None
    if not remote.stdout.strip():
        raise ValueError("The GitHub repository is empty or has no default branch.")

    from ingest import build_index

    try:
        build_index(url, client=client)
    except SystemExit as error:
        raise ValueError(str(error)) from None
    owner, name = url.removeprefix("https://github.com/").split("/")
    return f"{owner}__{name}"


def connect_local_repository(value, client=None, ui_enabled=None):
    if not local_folders_enabled(ui_enabled):
        raise ValueError(
            "Local folder access is disabled by default. To enable it on a trusted local "
            "run, enable the in-app control or set "
            "CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS=0. Never enable it on an "
            "untrusted hosted app."
        )
    folder = validate_local_folder(value)

    from ingest import build_local_index

    try:
        return build_local_index(folder, client=client)
    except SystemExit as error:
        raise ValueError(str(error)) from None


def repository_label(repo, meta):
    if meta.get("source_type") == "local":
        name = meta.get("name") or "connected folder"
        return f"Local folder: {name}"
    return repo


def remove_repository(repo):
    """Remove only this app's saved index; leave all source and checkout folders intact."""
    index_root = Path("data").resolve()
    index_folder = (index_root / repo).resolve(strict=True)
    if index_folder.parent != index_root or index_folder == index_root:
        raise ValueError("The selected index folder is outside the data directory.")
    import shutil

    shutil.rmtree(index_folder)
