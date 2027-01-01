import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pdf_outline import extract_outline, extract_sections
from pdf_outline.__main__ import main
from pdf_outline.headings import find_outline
from pdf_outline.text import Line

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def page(*rows, number=0):
    """Lines stacked on a page, each given as (text, size) or (text, size, bold)."""
    lines, top = [], 50
    for text, size, *bold in rows:
        lines.append(Line(text, number, size, bool(bold), 50, 400, top, top + size))
        top += size * 2
    return lines


BODY = ("This is ordinary body text that ends with a full stop.", 10)


def headings(lines):
    return [(h["level"], h["text"]) for h in find_outline(lines)["outline"]]


def test_size_sets_title_and_levels():
    lines = page(("My Report", 24), BODY, BODY, ("Results", 16), BODY, ("Method", 12), BODY)
    assert find_outline(lines)["title"] == "My Report"
    assert headings(lines) == [("H1", "Results"), ("H2", "Method")]


def test_bold_text_at_body_size_is_a_heading():
    assert headings(page(("Title", 24), BODY, ("Scope", 10, True), BODY)) == [("H1", "Scope")]


def test_numbering_lowers_the_level():
    lines = page(("Title", 24), BODY, ("2.1 Audience", 14), BODY)
    assert headings(lines) == [("H2", "2.1 Audience")]


def test_repeated_page_headers_are_ignored():
    lines = []
    for number in range(3):
        lines += page(("Company Handbook", 14), BODY, number=number)
    assert headings(lines) == []


def test_chapters_at_the_same_height_are_kept():
    lines = []
    for number in range(4):
        body = (f"Text that is {'very ' * number}different on every page.", 10)
        rows = [(f"Page {number + 1} of 4", 8), (f"Chapter {number + 1}", 20), body]
        lines += page(*rows, number=number)
    assert headings(lines) == [("H1", f"Chapter {n}") for n in (2, 3, 4)]


def test_empty_document():
    assert find_outline([]) == {"title": "", "outline": []}


def test_sections_hold_the_text_below_each_heading():
    _, sections = extract_sections(EXAMPLES / "E0H1CM114.pdf")
    milestones = next(s for s in sections if s["heading"] == "Milestones")
    assert "The business plan must be completed" in milestones["text"]


def test_example_document():
    result = extract_outline(EXAMPLES / "E0CCG5S312.pdf")
    expected = EXAMPLES.parent / "evaluation/expected/E0CCG5S312.json"
    assert result["outline"] == json.loads(expected.read_text())["outline"]


def test_scanned_page_is_read_with_ocr(tmp_path):
    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    rows = [("Annual Report", 90), ("Introduction", 55)] + [("The year went well for us.", 28)] * 6
    top = 120
    for text, size in rows:
        draw.text((120, top), text, "black", ImageFont.load_default(size))
        top += size * 2
    image.save(tmp_path / "scan.pdf", resolution=150)

    result = extract_outline(tmp_path / "scan.pdf")
    assert result["title"] == "Annual Report"
    assert [h["text"] for h in result["outline"]] == ["Introduction"]


def test_blank_page_without_tesseract_is_skipped(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("pytesseract.pytesseract.tesseract_cmd", "missing-tesseract")
    Image.new("RGB", (600, 800), "white").save(tmp_path / "blank.pdf")
    assert extract_outline(tmp_path / "blank.pdf") == {"title": "", "outline": []}
    assert "needs Tesseract" in capsys.readouterr().err


def test_command_continues_after_a_broken_file(tmp_path, capsys):
    (tmp_path / "a.pdf").write_text("not a pdf")
    (tmp_path / "b.pdf").write_bytes((EXAMPLES / "E0CCG5S239.pdf").read_bytes())
    assert main([str(tmp_path), "--output", str(tmp_path / "out")]) == 1
    assert "a.pdf" in capsys.readouterr().err
    assert (tmp_path / "out/b.json").exists()
