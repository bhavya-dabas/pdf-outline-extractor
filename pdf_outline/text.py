"""Reads the lines of a PDF with their position, size and weight."""

import sys
from collections import Counter
from dataclasses import dataclass

import pypdfium2
import pytesseract
from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import LAParams, LTChar, LTTextBox, LTTextLine
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage

# A page with fewer characters than this is treated as a scan.
MIN_CHARS = 20
OCR_DPI = 200
OCR_MIN_CONFIDENCE = 40


@dataclass
class Line:
    text: str
    page: int
    size: float  # font size in points, or an estimate for OCR
    bold: bool  # true only when the whole line is bold
    x0: float
    x1: float
    top: float  # distance from the top of the page, in points
    bottom: float


def read_lines(path, ocr_language="eng"):
    """Return every line, page by page from top to bottom, using OCR on scans."""
    lines = []
    for number, layout in enumerate(_page_layouts(path)):
        page_lines = list(_text_lines(layout, number))
        if sum(len(line.text) for line in page_lines) < MIN_CHARS:
            page_lines = _ocr_lines(path, number, ocr_language) or page_lines
        lines += sorted(page_lines, key=lambda line: (round(line.top), line.x0))
    return lines


def _page_layouts(path):
    resources = PDFResourceManager()
    device = PDFPageAggregator(resources, laparams=None)
    interpreter = PDFPageInterpreter(resources, device)
    with open(path, "rb") as file:
        for page in PDFPage.get_pages(file):
            interpreter.process_page(page)
            layout = device.get_result()
            _drop_repeated_characters(layout)
            layout.analyze(LAParams())
            yield layout


def _drop_repeated_characters(layout):
    """Some PDFs fake bold or a shadow by printing a letter again slightly moved."""
    seen = {}
    kept = []
    for item in layout:
        if isinstance(item, LTChar) and item.get_text().strip():
            same = seen.setdefault((item.get_text(), round(item.size)), [])
            reach = item.size * 0.15
            if any(abs(item.x0 - x) < reach and abs(item.y0 - y) < reach for x, y in same):
                continue
            same.append((item.x0, item.y0))
        kept.append(item)
    layout._objs = kept


def _text_lines(layout, page):
    for box in layout:
        if not isinstance(box, LTTextBox):
            continue
        for line in box:
            if not isinstance(line, LTTextLine):
                continue
            text = " ".join(line.get_text().split())
            chars = [c for c in line if isinstance(c, LTChar) and c.get_text().strip()]
            if not text or not chars:
                continue
            yield Line(
                text=text,
                page=page,
                size=Counter(round(c.size, 1) for c in chars).most_common(1)[0][0],
                bold=all(_is_bold(c.fontname) for c in chars),
                x0=line.x0,
                x1=line.x1,
                top=layout.height - line.y1,
                bottom=layout.height - line.y0,
            )


def _is_bold(font_name):
    return any(word in font_name.lower() for word in ("bold", "black", "heavy"))


def _ocr_lines(path, number, language):
    document = pypdfium2.PdfDocument(path)
    try:
        image = document[number].render(scale=OCR_DPI / 72).to_pil()
    finally:
        document.close()
    try:
        data = pytesseract.image_to_data(
            image, lang=language, output_type=pytesseract.Output.DICT
        )
    except pytesseract.TesseractNotFoundError:
        print(f"{path}: page {number + 1} needs Tesseract to be read", file=sys.stderr)
        return []

    words_by_line = {}
    for i, text in enumerate(data["text"]):
        if text.strip() and float(data["conf"][i]) >= OCR_MIN_CONFIDENCE:
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            words_by_line.setdefault(key, []).append(i)

    points = 72 / OCR_DPI
    lines = []
    for words in words_by_line.values():
        top = min(data["top"][i] for i in words) * points
        bottom = max(data["top"][i] + data["height"][i] for i in words) * points
        lines.append(
            Line(
                text=" ".join(data["text"][i].strip() for i in words),
                page=number,
                # A line's ink height varies with its letters, so round coarsely.
                size=max(2.0, 2.0 * round((bottom - top) / 2)),
                bold=False,
                x0=min(data["left"][i] for i in words) * points,
                x1=max(data["left"][i] + data["width"][i] for i in words) * points,
                top=top,
                bottom=bottom,
            )
        )
    return lines
