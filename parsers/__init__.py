"""Parser registry: picks a parser by file type and isolates its failures.

To add a language, write a Parser subclass and add one line to REGISTRY.
"""
import importlib

from .base import TextParser

# suffix -> (module, class). Imported only when first needed.
REGISTRY = {
    ".py": ("python", "PythonParser"),
    ".java": ("java", "JavaParser"),
    ".md": ("markdown", "MarkdownParser"),
}
_loaded = {}
failures = []  # (path, reason) for files that fell back to plain text blocks


def parser_for(suffix):
    if suffix not in REGISTRY:
        return TextParser()
    if suffix not in _loaded:
        module, name = REGISTRY[suffix]
        _loaded[suffix] = getattr(importlib.import_module(f".{module}", __name__), name)()
    return _loaded[suffix]


def chunk_file(path, source):
    lines = source.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    suffix = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    try:
        parser = parser_for(suffix)
        chunks, language = list(parser.parse(lines, source)), parser.language
    except Exception as error:  # one bad file or parser must not stop the whole run
        failures.append((path, f"{type(error).__name__}: {error}"))
        chunks, language = list(TextParser().parse(lines, source)), "text"
    return [{"path": path, "language": language, **chunk} for chunk in chunks]
