"""What every parser shares. A parser turns (path, lines) into chunks."""
MAX_LINES = 120      # a chunk longer than this gets split
MAX_CHARS = 6000     # keeps every chunk under the embedding model's input limit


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


class Parser:
    language = "text"
    suffixes = ()

    def parse(self, lines, source):
        """Return chunks with 'start', 'end', 'kind', 'symbol' and 'text'."""
        raise NotImplementedError


class TextParser(Parser):
    """Fallback for any readable file: blocks of lines."""

    def parse(self, lines, source):
        return windows(lines, 1, len(lines), "text", "")
