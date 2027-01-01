# PDF outline extractor

[![CI](https://github.com/bhavya-dabas/pdf-outline-extractor/actions/workflows/ci.yml/badge.svg)](https://github.com/bhavya-dabas/pdf-outline-extractor/actions/workflows/ci.yml)

Many PDFs have no bookmarks. This tool finds the title and headings from the page layout and returns them as JSON. It works offline, uses no machine learning model, and reads scanned pages with OCR.

The first version was built for Round 1A of the Adobe India Hackathon 2025. This is a rewrite.

```console
$ pdf-outline examples/E0CCG5S312.pdf
{
  "title": "Overview Foundation Level Extensions",
  "outline": [
    ...
    { "level": "H1", "text": "1. Introduction to the Foundation Level Extensions", "page": 5 },
    { "level": "H2", "text": "2.1 Intended Audience", "page": 6 },
    ...
```

*The output is shortened here. Page numbers start at 0.*

## How it works

```mermaid
flowchart LR
    PDF --> Q{Does the page<br/>have text?}
    Q -- yes --> P[pdfminer.six reads text,<br/>font size and weight]
    Q -- no --> O[Tesseract reads the<br/>page image]
    P --> C[Remove repeated<br/>headers and footers]
    O --> C
    C --> H[Pick lines that<br/>stand out]
    H --> L[Set H1, H2, H3<br/>by size]
    L --> JSON
```

1. **Read the lines.** Each line keeps its position, font size and weight. A page with almost no text is treated as a scan.
2. **Find the body size.** This is the size that most characters have.
3. **Find the title.** It is made of the largest lines on the first page.
4. **Pick the headings.** A heading is larger than the body text, or bold on a line of its own. Sentences, dates, addresses, bullets and repeated page headers are removed.
5. **Set the levels.** Larger text gets a higher level. A number such as `2.1` means level 2 or lower.

| File | Purpose |
| --- | --- |
| [`pdf_outline/text.py`](pdf_outline/text.py) | Reads lines from the PDF or with OCR |
| [`pdf_outline/headings.py`](pdf_outline/headings.py) | Finds the title, headings and sections |
| [`pdf_outline/__main__.py`](pdf_outline/__main__.py) | The `pdf-outline` command |
| [`evaluation/`](evaluation) | Hand-labelled headings and the accuracy script |

## Run it

You need Python 3.11 or later. Scanned pages also need [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html).

```bash
git clone https://github.com/bhavya-dabas/pdf-outline-extractor.git
cd pdf-outline-extractor
python3 -m venv .venv
source .venv/bin/activate
pip install .

pdf-outline examples/E0CCG5S312.pdf        # print one outline
pdf-outline examples --output output       # write one JSON file per PDF
```

Or with Docker, which includes Tesseract for English:

```bash
docker build -t pdf-outline .
docker run --rm -v "$PWD/examples:/pdfs:ro" pdf-outline /pdfs
```

From Python:

```python
from pdf_outline import extract_outline, extract_sections

outline = extract_outline("examples/E0CCG5S312.pdf")
title, sections = extract_sections("examples/E0CCG5S312.pdf")  # headings with their text
```

## Accuracy

The headings of the five example PDFs are labelled by hand. `python evaluation/evaluate.py` compares them with the output:

| Document | Expected | Reported | Correct | Correct level |
| --- | ---: | ---: | ---: | ---: |
| Application form | 0 | 0 | 0 | 0 |
| Numbered course syllabus | 17 | 17 | 17 | 17 |
| Request for proposal | 28 | 27 | 16 | 6 |
| School flyer | 6 | 12 | 6 | 1 |
| Party invitation | 0 | 3 | 0 | 0 |
| **Total** | **51** | **59** | **39** | **24** |

Overall, 66% of the reported headings are correct and 76% of the real headings are found. The first version scored 64% and 41% on the same labels. The same five files were used to write the rules, so expect lower scores on new documents.

## Limits

- It works best on reports with consistent heading styles. Flyers and posters use large text for other reasons.
- Headings that differ from the body only by colour or spacing are missed.
- OCR only estimates the text size, so heading levels in scans are less reliable.
- Some PDFs space their letters oddly, which can split a word, such as "R equest".

## Development

```bash
pip install -e ".[dev]"
pytest
```

The OCR test needs Tesseract.

## Credits and licence

The code is under the [MIT licence](LICENSE). The PDFs in `examples/` came with the hackathon task. They belong to their publishers and are not covered by that licence.
