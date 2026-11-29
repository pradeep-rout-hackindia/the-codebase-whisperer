import unittest
from unittest import mock

import parsers
from parsers import chunk_file

PYTHON = '''import os


@decorator
def first():
    return 1


class Small:
    def method(self):
        return 2
'''

JAVA = '''package demo;

import java.util.List;

@Controller
public class OwnerController {

    private final OwnerRepository owners;

    public OwnerController(OwnerRepository owners) {
        this.owners = owners;
    }

    /** Shows the search form. */
    @GetMapping("/owners/find")
    public String initFindForm() {
        return "owners/findOwners";
    }

    static class Inner {
        void run() { }
    }
}

interface Finder {
    List<String> find(String name);
}

record Pair(int a, int b) { }

enum Colour {
    RED, GREEN;

    String lower() { return name().toLowerCase(); }
}
'''


def by_symbol(chunks):
    return {c["symbol"]: c for c in chunks}


class ParserTests(unittest.TestCase):
    def assert_lines_match(self, source, chunks):
        lines = source.split("\n")
        for c in chunks:
            self.assertEqual(c["text"], "\n".join(lines[c["start"] - 1:c["end"]]))

    def test_python_functions_and_classes(self):
        chunks = chunk_file("a.py", PYTHON)
        symbols = by_symbol(chunks)
        self.assertEqual((symbols["first"]["start"], symbols["first"]["end"]), (4, 6))
        self.assertEqual(symbols["Small"]["kind"], "class")
        self.assert_lines_match(PYTHON, chunks)

    def test_markdown_ignores_hash_inside_code(self):
        chunks = chunk_file("a.md", "# One\n```\n# not a heading\n```\n## Two\ntext\n")
        self.assertEqual([c["symbol"] for c in chunks], ["One", "Two"])

    def test_java_splits_by_class_and_method(self):
        chunks = chunk_file("OwnerController.java", JAVA)
        symbols = by_symbol(chunks)
        for name in ("OwnerController", "OwnerController.OwnerController",
                     "OwnerController.initFindForm", "OwnerController.Inner.run",
                     "Finder.find", "Pair", "Colour.lower"):
            self.assertIn(name, symbols)
        method = symbols["OwnerController.initFindForm"]
        self.assertTrue(method["text"].lstrip().startswith("/** Shows"))
        self.assertIn("@GetMapping", method["text"])
        self.assertEqual(method["kind"], "function")
        self.assertEqual(method["language"], "java")
        self.assert_lines_match(JAVA, chunks)

    def test_java_loses_no_meaningful_line(self):
        covered = set()
        for c in chunk_file("A.java", JAVA):
            covered.update(range(c["start"], c["end"] + 1))
        for number, line in enumerate(JAVA.split("\n"), 1):
            if any(ch.isalnum() for ch in line):
                self.assertIn(number, covered, line)

    def test_broken_java_still_produces_chunks(self):
        self.assertTrue(chunk_file("B.java", "public class B { void x( {"))

    def test_unknown_type_uses_text_blocks(self):
        chunk = chunk_file("query.sql", "SELECT 1;\n")[0]
        self.assertEqual((chunk["kind"], chunk["language"]), ("text", "text"))

    def test_parser_failure_is_isolated(self):
        parsers.failures.clear()
        with mock.patch.object(parsers, "parser_for", side_effect=ImportError("missing")):
            chunks = chunk_file("C.java", "class C {}\n")
        self.assertEqual(chunks[0]["language"], "text")
        self.assertEqual(parsers.failures[0][0], "C.java")
