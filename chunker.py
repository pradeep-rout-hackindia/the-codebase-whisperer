"""Splits repository files into chunks that remember their exact line numbers.

The work is done by the parsers in the 'parsers' folder.
"""
from parsers import chunk_file, failures

__all__ = ["chunk_file", "failures"]
