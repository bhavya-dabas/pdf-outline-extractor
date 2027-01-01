"""Finds the title, headings and sections of a PDF."""

from .headings import find_outline, find_sections
from .text import read_lines

__all__ = ["extract_outline", "extract_sections"]


def extract_outline(path, ocr_language="eng"):
    """Return {"title": str, "outline": [{"level", "text", "page"}, ...]}.

    Pages are counted from 0.
    """
    return find_outline(read_lines(path, ocr_language))


def extract_sections(path, ocr_language="eng"):
    """Return (title, [{"level", "heading", "page", "text"}, ...])."""
    return find_sections(read_lines(path, ocr_language))
