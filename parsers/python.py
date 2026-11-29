"""One chunk per function or class; the code between them is kept too."""
import tree_sitter_python
from tree_sitter import Language, Parser as TreeSitter

from .base import Parser, fits, windows


class PythonParser(Parser):
    language = "python"
    suffixes = (".py",)

    def __init__(self):
        self.tree_sitter = TreeSitter(Language(tree_sitter_python.language()))

    def parse(self, lines, source):
        tree = self.tree_sitter.parse(source.encode("utf-8"))
        return list(self.split(lines, tree.root_node.named_children, 1, len(lines)))

    def split(self, lines, nodes, start, end, kind="module", prefix=""):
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
                yield from self.split(lines, body.named_children, first, last, "class", symbol)
            else:
                yield from windows(lines, first, last, node_kind, symbol)
            cursor = last + 1
        yield from windows(lines, cursor, end, kind, prefix)
