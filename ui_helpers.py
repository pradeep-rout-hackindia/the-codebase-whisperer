"""Small helpers for repository context and answer presentation."""
import re
import subprocess
import uuid
from html import escape
from pathlib import Path

from ingest import MAX_FILE_BYTES, local_paths, wanted

HISTORY_KINDS = {"commit", "issue", "pull request"}
LANGUAGE_NAMES = {
    "java": "Java",
    "python": "Python",
}
EXTENSION_LANGUAGES = {".java": "java", ".py": "python"}


def _programming_language(chunk):
    language = (chunk.get("language") or "").lower()
    if language in LANGUAGE_NAMES:
        return language
    return EXTENSION_LANGUAGES.get(Path(chunk.get("path", "")).suffix.lower())


def repository_statistics(chunks):
    source = [chunk for chunk in chunks if chunk.get("kind") not in HISTORY_KINDS]
    code = [chunk for chunk in source if _programming_language(chunk)]
    languages = {
        LANGUAGE_NAMES[_programming_language(chunk)]
        for chunk in code
    }
    return {
        "files": len({chunk["path"] for chunk in source}),
        "chunks": len(code),
        "languages": sorted(languages),
    }


def suggested_questions(chunks):
    code = [
        chunk for chunk in chunks
        if chunk.get("kind") not in HISTORY_KINDS
        and _programming_language(chunk)
        and not ({"test", "tests"} & {
            part.lower() for part in Path(chunk.get("path", "")).parts})
        and not Path(chunk.get("path", "")).name.lower().startswith("test_")
    ]
    corpus = " ".join(
        f"{chunk.get('path', '')} {chunk.get('symbol', '')} {chunk.get('text', '')}"
        for chunk in code
    ).lower()
    questions = [
        "Explain the overall architecture of this project.",
        "Where does the application start?",
        "Explain the main execution flow.",
    ]
    database_indicators = (
        r"\b(sqlite3|sqlalchemy|psycopg2?|asyncpg|pymysql|mysql\.connector|"
        r"pymongo|mongoclient|jdbc|jpa|hibernate|jparepository|crudrepository|"
        r"entitymanager|datasource|data source)\b"
    )
    if re.search(database_indicators, corpus):
        questions.append("Which modules handle database operations?")
    auth_path_and_symbols = " ".join(
        f"{chunk.get('path', '')} {chunk.get('symbol', '')}" for chunk in code)
    auth_indicators = (
        r"\b(oauth|jwt|login_required|check_password|verify_password|"
        r"authenticate_user|authorization|auth0|spring security)\b"
    )
    if (re.search(auth_indicators, corpus)
            or re.search(r"\b(auth|authentication|security|login)\b",
                         auth_path_and_symbols, re.IGNORECASE)):
        questions.append("Where is authentication implemented?")
    questions.append("How can I add a new feature to this project?")
    return questions


def create_chat(messages=None):
    messages = list(messages or [])
    title = _chat_title(messages[0][0]) if messages else "New chat"
    return {"id": uuid.uuid4().hex, "title": title, "messages": messages}


def add_chat_message(chat, question, reply):
    if not chat["messages"]:
        chat["title"] = _chat_title(question)
    chat["messages"].append((question, reply))


def repository_chat_state(chat_sessions, active_chat_ids, repo):
    chats = chat_sessions.setdefault(repo, [])
    active_chat = next(
        (chat for chat in chats if chat["id"] == active_chat_ids.get(repo)), None)
    if active_chat is None and chats:
        active_chat = chats[-1]
        active_chat_ids[repo] = active_chat["id"]
    return chats, active_chat


def migrate_legacy_chats(chat_sessions, active_chat_ids, histories, active_chats):
    for repo in set(histories) | set(active_chats):
        if repo in chat_sessions:
            continue
        messages = histories.get(repo) or active_chats.get(repo, [])
        if messages:
            chat = create_chat(messages)
            chat_sessions[repo] = [chat]
            active_chat_ids[repo] = chat["id"]


def _chat_title(question):
    title = " ".join(question.split())
    return title if len(title) <= 55 else title[:52].rstrip() + "..."


def indexing_status(indexed, operation=None, refresh_required=False):
    if operation == "indexing":
        return "Indexing in progress"
    if operation == "failed":
        return "Indexing failed"
    if not indexed:
        return "Not indexed"
    if refresh_required:
        return "Refresh required"
    return "Successfully indexed"


def indexing_status_tone(status):
    return {
        "Successfully indexed": "success",
        "Refresh required": "warning",
        "Indexing in progress": "info",
        "Indexing failed": "error",
        "Not indexed": "muted",
    }.get(status, "muted")


def source_reference(label, link, number=None):
    label = str(label or "")
    link = str(link or "")
    if link.startswith("https://"):
        safe_link = escape(link, quote=True)
        safe_label = escape(label)
        return (
            f'<a class="cw-source-ref" href="{safe_link}" '
            f'title="{safe_label}" target="_blank" '
            f'rel="noopener noreferrer">{safe_label}</a>')
    return (
        f'<span class="cw-source-ref" title="{escape(label, quote=True)}">'
        f'{escape(label)}</span>')


def source_needs_refresh(repo, meta, meta_file, chunks):
    if meta.get("source_type") != "local":
        checkout = Path("repos") / repo
        if not checkout.is_dir():
            return False
        try:
            head = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=checkout, check=True,
                capture_output=True, text=True, timeout=10).stdout.strip()
            changes = subprocess.run(
                ["git", "status", "--porcelain", "--untracked-files=all"],
                cwd=checkout, check=True, capture_output=True,
                text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            return True
        return head != meta.get("commit") or bool(changes.strip())

    local_path = meta.get("local_path")
    if not local_path:
        return True
    folder = Path(local_path)
    if not folder.is_dir():
        return True
    try:
        indexed_at = meta_file.stat().st_mtime_ns
        indexed_files = {
            chunk["path"] for chunk in chunks
            if chunk.get("kind") not in HISTORY_KINDS
        }
        source_files = set()
        try:
            result = subprocess.run(
                ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                cwd=folder, check=True, capture_output=True, timeout=10)
            paths = result.stdout.decode("utf-8", errors="replace").split("\0")
        except (OSError, subprocess.SubprocessError):
            paths = local_paths(folder)
        for relative in paths:
            if not wanted(relative):
                continue
            path = folder / relative
            if path.name.lower() in {
                    ".git", ".hg", ".svn"} or path.is_symlink() or not path.is_file():
                continue
            info = path.stat()
            if info.st_size > MAX_FILE_BYTES:
                continue
            source_files.add(relative.replace("\\", "/"))
            if info.st_mtime_ns > indexed_at:
                return True
        return bool(indexed_files - source_files)
    except OSError:
        return True


def answer_markdown(question, reply):
    claims = reply.get("claims", [])
    supported = [claim for claim in claims if claim.get("status") == "quote_found"
                 or ("status" not in claim and claim.get("verified"))]
    inferred = [claim for claim in claims if claim.get("status") == "inference"
                or ("status" not in claim and not claim.get("verified"))]
    unknown = [claim for claim in claims if claim.get("status") == "unknown"]

    def format_claim(claim, label_type=False):
        citations = []
        for citation in claim.get("citations", []):
            label, link = citation.get("label", "Source"), citation.get("link", "")
            citations.append(f"[{label}]({link})" if link else label)
        suffix = f" — {'; '.join(citations)}" if citations else ""
        prefix = ""
        status = claim.get("status")
        if label_type and (status == "inference" or
                           (status is None and not claim.get("verified"))):
            prefix = "**Inferred from code:** "
        elif label_type and status == "unknown":
            prefix = "**Not established:** "
        return f"- {prefix}{claim['text']}{suffix}"

    lines = [
        "# Codebase Whisperer answer",
        "",
        "## Original question",
        question,
        "",
        "## Summary",
        reply.get("summary") or next(
            (claim["text"] for claim in claims
             if claim.get("status") == "quote_found" or
             ("status" not in claim and claim.get("verified"))),
            "No answer was established from the retrieved code."),
        "",
        "## Execution flow",
    ]
    lines.extend(format_claim(claim, label_type=True) for claim in claims)
    if not claims:
        lines.append("No supported answer was found.")

    lines += ["", "## Quote found"]
    lines.extend(format_claim(claim) for claim in supported)
    if not supported:
        lines.append("- None.")

    lines += ["", "## Inferred from code"]
    lines.extend(format_claim(claim) for claim in inferred)
    if not inferred:
        lines.append("- None.")

    lines += ["", "## Not established"]
    lines.extend(format_claim(claim) for claim in unknown)
    if reply.get("missing"):
        lines.append(reply["missing"])
    if not unknown and not reply.get("missing"):
        lines.append("No additional limits were reported.")

    lines += ["", "## Sources"]
    sources = reply.get("sources", [])
    for source in sources:
        label = source.get("path", "Source")
        if "url" not in source and "start" in source and "end" in source:
            label += f":{source['start']}-{source['end']}"
        link = source.get("link", "")
        lines.append(f"- [{label}]({link})" if link else f"- {label}")
    if not sources:
        lines.append("- None.")

    return "\n".join(lines) + "\n"
