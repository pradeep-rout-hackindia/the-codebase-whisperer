"""Hides likely secrets before text is stored or sent to an AI model.

Line numbers are preserved, so citations stay correct. Pattern matching cannot find
every secret: only index repositories you are allowed to share.
"""
import re

MARK = "[REDACTED]"

TOKENS = re.compile(
    r"sk-(?:proj-|ant-|svcacct-)?[A-Za-z0-9_\-]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{35}"
    r"|xox[baprs]-[A-Za-z0-9\-]{10,}"
    r"|eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}")
URL_PASSWORD = re.compile(r"([a-z][a-z0-9+.\-]*://[^/\s:@'\"]+:)([^@\s'\"/]+)(@)", re.I)
NAMES = r"(?:password|passwd|pwd|secret|token|api[_\-]?key|access[_\-]?key|client[_\-]?secret)"
# name = "value"   or   "name": "value"
QUOTED = re.compile(
    rf"""((?:{NAMES})[A-Za-z0-9_\-]*["']?\s*(?::=|[:=])\s*)(["'])([^"'\s]{{6,}})\2""", re.I)
# name=value or name: value, only in configuration files
PLAIN = re.compile(
    rf"""^(\s*(?:-\s+)?(?:export\s+|ENV\s+)?[\w.\-]*{NAMES}[ \t]*[:=][ \t]*)(?!(?:true|false|null|none|read|write)\b)([^\s"'#$<{{\[][^\s#]*)""", re.I)
XML = re.compile(rf"(<([\w.\-]*{NAMES})>)([^<$]+)(</\2>)", re.I)
KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S)
CONFIG_SUFFIXES = (".properties", ".yml", ".yaml", ".ini", ".cfg", ".conf", ".toml",
                   ".env", "dockerfile")


def redact(text, path=""):
    """Return (clean text, number of replacements)."""
    count = 0

    def run(pattern, replacement, value):
        nonlocal count
        value, found = pattern.subn(replacement, value)
        count += found
        return value

    text = run(KEY_BLOCK, lambda m: "\n".join([MARK] * (m.group(0).count("\n") + 1)), text)
    text = run(TOKENS, MARK, text)
    text = run(URL_PASSWORD, rf"\g<1>{MARK}\g<3>", text)
    text = run(QUOTED, rf"\g<1>\g<2>{MARK}\g<2>", text)
    text = run(XML, rf"\g<1>{MARK}\g<4>", text)
    if path.lower().endswith(CONFIG_SUFFIXES):
        text = "\n".join(run(PLAIN, rf"\g<1>{MARK}", line) for line in text.split("\n"))
    return text, count
