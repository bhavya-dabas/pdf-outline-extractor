"""Command line: python -m pdf_outline <pdf or folder> [--output <folder>]"""

import argparse
import json
import sys
from pathlib import Path

from . import extract_outline


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pdf-outline", description="Extract PDF outlines as JSON.")
    parser.add_argument("source", type=Path, help="a PDF, or a folder of PDFs")
    parser.add_argument("-o", "--output", type=Path, help="write <name>.json files to this folder")
    parser.add_argument(
        "--ocr-language", default="eng", help="Tesseract languages for scans, such as eng+jpn"
    )
    args = parser.parse_args(argv)

    files = sorted(args.source.glob("*.pdf")) if args.source.is_dir() else [args.source]
    if not files:
        parser.error(f"no PDF files in {args.source}")

    failed = False
    for file in files:
        try:
            result = extract_outline(file, args.ocr_language)
        except Exception as error:  # one unreadable file must not stop the others
            print(f"{file}: {error or type(error).__name__}", file=sys.stderr)
            failed = True
            continue
        text = json.dumps(result, indent=2, ensure_ascii=False)
        if args.output:
            args.output.mkdir(parents=True, exist_ok=True)
            target = args.output / f"{file.stem}.json"
            target.write_text(text + "\n", encoding="utf-8")
            print(f"{file} -> {target} ({len(result['outline'])} headings)")
        else:
            print(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
