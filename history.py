"""Turns commit history and GitHub issues into searchable chunks."""
import json
import os
import urllib.request

from redact import redact

MAX_COMMITS = 300
ISSUE_PAGES = 3          # 100 issues and pull requests per page, newest updates first
MAX_TEXT = 5000


def make_chunk(path, kind, symbol, text, url):
    text = redact(text.replace("\r", ""))[0][:MAX_TEXT].strip()
    symbol = redact(symbol)[0]
    return {"path": path, "start": 1, "end": text.count("\n") + 1, "kind": kind,
            "symbol": symbol, "text": text, "url": url}


def commit_chunks(git, folder, repo_url):
    log = git("log", "--no-merges", f"-n{MAX_COMMITS}", "--name-only",
              "--format=%x1e%H%x1f%an%x1f%as%x1f%B%x1f", cwd=folder)
    chunks = []
    for record in log.split("\x1e")[1:]:
        sha, author, date, message, files = record.split("\x1f")
        message = message.strip()
        subject = message.split("\n")[0] if message else "(no message)"
        text = (f"Commit {sha[:10]} by {author} on {date}\n{message}\n"
                "Files changed:\n" + "\n".join(files.strip().splitlines()[:50]))
        chunks.append(make_chunk(f"commit {sha[:10]}", "commit", subject, text,
                                 f"{repo_url}/commit/{sha}"))
    return chunks


def issue_chunks(repo_url):
    """Raises OSError if GitHub cannot be reached or the rate limit is used up."""
    if "github.com/" not in repo_url:
        return []
    slug = repo_url.split("github.com/")[1]
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "codebase-whisperer"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.getenv('GITHUB_TOKEN')}"
    chunks = []
    for page in range(1, ISSUE_PAGES + 1):
        url = (f"https://api.github.com/repos/{slug}/issues"
               f"?state=all&sort=updated&per_page=100&page={page}")
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers),
                                    timeout=30) as response:
            items = json.load(response)
        for item in items:
            kind = "pull request" if "pull_request" in item else "issue"
            labels = ", ".join(label["name"] for label in item["labels"])
            text = (f"{kind.title()} #{item['number']}: {item['title']}\n"
                    f"State: {item['state']}  Labels: {labels or 'none'}  "
                    f"Updated: {item['updated_at'][:10]}\n\n{item.get('body') or ''}")
            chunks.append(make_chunk(f"{kind} #{item['number']}", kind, item["title"],
                                     text, item["html_url"]))
        if len(items) < 100:
            break
    return chunks
