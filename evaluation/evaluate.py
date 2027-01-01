"""Compares the extractor's headings with the ones labelled by hand in expected/.

A heading counts as found when its text and page match. Case, spaces and
punctuation are ignored. Run from the repository root:

    python evaluation/evaluate.py
"""

import json
import re
from pathlib import Path

from pdf_outline import extract_outline

ROOT = Path(__file__).resolve().parent.parent


def keys(result):
    return {
        (re.sub(r"\W+", "", h["text"]).lower(), h["page"]): h["level"]
        for h in result["outline"]
    }


def main():
    totals = [0, 0, 0, 0]
    print(f"{'Document':<40}{'Expected':>9}{'Reported':>9}{'Correct':>9}{'Level OK':>9}")
    for file in sorted((ROOT / "evaluation/expected").glob("*.json")):
        expected = keys(json.loads(file.read_text(encoding="utf-8")))
        reported = keys(extract_outline(ROOT / "examples" / f"{file.stem}.pdf"))
        correct = expected.keys() & reported.keys()
        levels = sum(expected[k] == reported[k] for k in correct)
        row = [len(expected), len(reported), len(correct), levels]
        totals = [a + b for a, b in zip(totals, row)]
        print(f"{file.stem:<40}" + "".join(f"{n:>9}" for n in row))
    expected, reported, correct, levels = totals
    print(f"{'Total':<40}" + "".join(f"{n:>9}" for n in totals))
    print(f"\nPrecision {correct / reported:.0%}, recall {correct / expected:.0%}")


if __name__ == "__main__":
    main()
