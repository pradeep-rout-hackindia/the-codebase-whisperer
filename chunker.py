"""Splits repository files into chunks that remember their exact line numbers."""
import tree_sitter_python
from tree_sitter import Language, Parser

MAX_LINES = 120      # a chunk longer than this gets split
MAX_CHARS = 6000     # keeps every chunk under the embedding model's input limit

parser = Parser(Language(tree_sitter_python.language()))


def fits(lines, start, end):
    return end - start + 1 <= MAX_LINES and len("\n".join(lines[start - 1:end])) <= MAX_CHARS


def windows(lines, start, end, kind, symbol):
    """Turn a line range (1-based, inclusive) into one or more chunks."""
    while start <= end:
        stop = min(end, start + MAX_LINES - 1)
        while stop > start and not fits(lines, start, stop):
            stop -= 1
        text = "\n".join(lines[start - 1:stop])
        if text.strip():
            yield {"start": start, "end": stop, "kind": kind, "symbol": symbol,
                   "text": text[:MAX_CHARS]}
        start = stop + 1


def python_chunks(lines, nodes, start, end, kind="module", prefix=""):
    """One chunk per function or class; the code between them is kept too."""
    cursor = start
    for node in nodes:
        inner = node
        if node.type == "decorated_definition":
            inner = node.child_by_field_name("definition")
        if inner.type not in ("function_definition", "class_definition"):
            continue
        first, last = node.start_point[0] + 1, node.end_point[0] + 1
        if first < cursor:
            continue
        yield from windows(lines, cursor, first - 1, kind, prefix)
        name = inner.child_by_field_name("name").text.decode()
        symbol = f"{prefix}.{name}" if prefix else name
        node_kind = "class" if inner.type == "class_definition" else "function"
        if node_kind == "class" and not fits(lines, first, last):
            body = inner.child_by_field_name("body")
            yield from python_chunks(lines, body.named_children, first, last, "class", symbol)
        else:
            yield from windows(lines, first, last, node_kind, symbol)
        cursor = last + 1
    yield from windows(lines, cursor, end, kind, prefix)


def markdown_chunks(lines):
    """One chunk per heading section. A '#' inside a code block is not a heading."""
    start, title, fenced = 1, "", False
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            yield from windows(lines, start, number - 1, "doc", title)
            start, title = number, line.lstrip("#").strip()
    yield from windows(lines, start, len(lines), "doc", title)


def chunk_file(path, source):
    lines = source.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if path.endswith(".py"):
        tree = parser.parse(source.encode("utf-8"))
        chunks = python_chunks(lines, tree.root_node.named_children, 1, len(lines))
    elif path.endswith(".md"):
        chunks = markdown_chunks(lines)
    else:
        chunks = windows(lines, 1, len(lines), "text", "")
    return [{"path": path, **chunk} for chunk in chunks]
