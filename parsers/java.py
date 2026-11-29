"""Java: one chunk per method or constructor, plus each type's header and fields."""
import tree_sitter_java
from tree_sitter import Language, Parser as TreeSitter

from .base import Parser, windows

TYPES = ("class_declaration", "interface_declaration", "enum_declaration",
         "record_declaration", "annotation_type_declaration")
METHODS = ("method_declaration", "constructor_declaration",
           "compact_constructor_declaration")
COMMENTS = ("block_comment", "line_comment")


def members(type_node):
    body = type_node.child_by_field_name("body")
    found = []
    for child in body.named_children if body else []:
        # Methods of an enum sit one level deeper.
        found += child.named_children if child.type == "enum_body_declarations" else [child]
    return found


def code(lines, start, end, kind, symbol):
    """Like windows(), but drops pieces that hold only braces."""
    for chunk in windows(lines, start, end, kind, symbol):
        if any(ch.isalnum() for ch in chunk["text"]):
            yield chunk


class JavaParser(Parser):
    language = "java"
    suffixes = (".java",)

    def __init__(self):
        self.tree_sitter = TreeSitter(Language(tree_sitter_java.language()))

    def parse(self, lines, source):
        tree = self.tree_sitter.parse(source.encode("utf-8"))
        return list(self.split(lines, tree.root_node.named_children, 1, len(lines)))

    def split(self, lines, nodes, start, end, kind="module", prefix=""):
        cursor, comment = start, None
        for node in nodes:
            first, last = node.start_point[0] + 1, node.end_point[0] + 1
            if node.type in COMMENTS:
                comment = comment or (first, last)
                comment = (comment[0], last)
                continue
            # A comment directly above a declaration belongs to it.
            if comment and comment[1] >= first - 1 and comment[0] >= cursor:
                first = comment[0]
            comment = None
            if node.type not in TYPES + METHODS or first < cursor:
                continue
            yield from code(lines, cursor, first - 1, kind, prefix)
            name = node.child_by_field_name("name").text.decode()
            symbol = f"{prefix}.{name}" if prefix else name
            if node.type in METHODS:
                yield from code(lines, first, last, "function", symbol)
            else:
                inside = members(node)
                own_line = node.start_point[0]
                if any(m.type in TYPES + METHODS and m.start_point[0] > own_line for m in inside):
                    yield from self.split(lines, inside, first, last, "class", symbol)
                else:
                    yield from code(lines, first, last, "class", symbol)
            cursor = last + 1
        yield from code(lines, cursor, end, kind, prefix)
