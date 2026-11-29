"""One chunk per heading section. A '#' inside a code block is not a heading."""
from .base import Parser, windows


class MarkdownParser(Parser):
    language = "markdown"
    suffixes = (".md",)

    def parse(self, lines, source):
        start, title, fenced = 1, "", False
        for number, line in enumerate(lines, 1):
            if line.lstrip().startswith(("```", "~~~")):
                fenced = not fenced
            elif not fenced and line.startswith("#"):
                yield from windows(lines, start, number - 1, "doc", title)
                start, title = number, line.lstrip("#").strip()
        yield from windows(lines, start, len(lines), "doc", title)
