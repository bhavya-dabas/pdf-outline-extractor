"""Decides which lines are the title and headings, using layout rules."""

import re
from collections import Counter, defaultdict

MAX_HEADING_LENGTH = 150
MAX_HEADING_LINES = 3
# How much larger than the body text a line must be when it is not bold.
LARGER = 1.05
# A first page with less text than this, in a longer document, is a cover.
COVER_CHARS = 600
# Lines at least this big, relative to the largest one, can belong to the title.
TITLE_RATIO = 0.7

NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+\D")
BULLET = re.compile(r"^[•●▪○◦\-–*+]")
DATE = re.compile(
    r"^(?:\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}"
    r"|(?:\d{1,2}\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
    r"\s+(?:\d{1,2},?\s+)?\d{4})$",
    re.IGNORECASE,
)


def find_outline(lines):
    """Return the title, and the level, text and page of every heading."""
    title, sections = find_sections(lines)
    outline = [
        {"level": s["level"], "text": s["heading"], "page": s["page"]} for s in sections
    ]
    return {"title": title, "outline": outline}


def find_sections(lines):
    """Return the title, and every heading with the text that follows it."""
    lines = _without_running_headers(lines)
    if not lines:
        return "", []

    body_size = _body_size(lines)
    title, title_lines = _find_title(lines, body_size)
    cover = _cover_page(lines)
    rest = [line for line in lines if id(line) not in title_lines and line.page != cover]
    shares_row = _lines_sharing_a_row(rest)
    candidates = [
        line
        for line in rest
        if _stands_out(line, body_size, id(line) in shares_row)
    ]
    groups = [
        group for group in _join_wrapped(candidates, rest) if _reads_like_heading(_text(group))
    ]
    starts = {id(group[0]): i for i, group in enumerate(groups)}
    in_heading = {id(line) for group in groups for line in group}
    body = [[] for _ in groups]
    current = None
    for line in rest:
        current = starts.get(id(line), current)
        if current is not None and id(line) not in in_heading:
            body[current].append(line.text)
    return title, [
        {
            "level": level,
            "heading": _text(group),
            "page": group[0].page,
            "text": "\n".join(text),
        }
        for group, level, text in zip(groups, _levels(groups), body)
    ]


def _text(group):
    return " ".join(line.text for line in group)


def _without_running_headers(lines):
    """Drop page headers and footers: the same text at the same height on 3+ pages.

    Page numbers may differ, but "Chapter 1" and "Chapter 2" in large text are headings.
    """
    if not lines:
        return []
    body_size = _body_size(lines)

    def key(line):
        text = re.sub(r"\d+", "#", line.text) if line.size <= body_size else line.text
        return text, round(line.top / 5)

    pages = defaultdict(set)
    for line in lines:
        pages[key(line)].add(line.page)
    return [line for line in lines if len(pages[key(line)]) < 3]


def _cover_page(lines):
    """The number of the cover page, or None. Its text is not part of the outline."""
    first = lines[0].page
    length = sum(len(line.text) for line in lines if line.page == first)
    return first if length < COVER_CHARS and lines[-1].page > first + 1 else None


def _body_size(lines):
    """The size that most of the document's characters have."""
    counts = Counter()
    for line in lines:
        counts[line.size] += len(line.text)
    return counts.most_common(1)[0][0]


def _find_title(lines, body_size):
    """Join the largest lines at the start of the first page."""
    first = [
        line
        for line in lines
        if line.page == lines[0].page and _has_words(line.text) and not _is_address(line.text)
    ]
    if not first:
        return "", set()
    largest = max(line.size for line in first)
    start = next(i for i, line in enumerate(first) if line.size == largest)
    chosen = [first[start]]
    for line in first[start + 1 :]:
        gap = line.top - chosen[-1].bottom
        if line.size < max(largest * TITLE_RATIO, body_size * LARGER) or gap > largest * 1.5:
            break
        chosen.append(line)
    return " ".join(line.text for line in chosen), {id(line) for line in chosen}


def _lines_sharing_a_row(lines):
    """Lines with something beside them, such as table cells and bold labels."""
    rows = defaultdict(list)
    for line in lines:
        rows[line.page, round(line.top / 3)].append(line)
    return {id(line) for row in rows.values() if len(row) >= 2 for line in row}


def _stands_out(line, body_size, shares_row):
    if line.size >= body_size * LARGER:
        return True
    return line.bold and line.size >= body_size and not shares_row


def _join_wrapped(candidates, all_lines):
    """Group the lines of a heading that runs over several lines.

    A run of more than MAX_HEADING_LINES lines is a large paragraph, not a heading.
    """
    position = {id(line): i for i, line in enumerate(all_lines)}
    groups = []
    for line in candidates:
        previous = groups[-1][-1] if groups else None
        if (
            previous
            and position[id(line)] == position[id(previous)] + 1
            and line.page == previous.page
            and line.size == previous.size
            and _continues(previous, line)
            and not NUMBERED.match(line.text)
            and not BULLET.match(line.text)
        ):
            groups[-1].append(line)
        else:
            groups.append([line])
    return [group for group in groups if len(group) <= MAX_HEADING_LINES]


def _continues(previous, line):
    """True if line is just below previous, or close beside it on the same row."""
    below = (line.top - previous.bottom) / line.size
    beside = (line.x0 - previous.x1) / line.size
    return -0.5 < below < 0.6 or (below <= -0.5 and 0 <= beside < 3)


def _has_words(text):
    letters = sum(c.isalpha() for c in text)
    return letters >= 3 and letters >= len(text) / 2


def _is_address(text):
    return bool(re.search(r"https?:|www\.|\S@\S", text, re.IGNORECASE))


def _reads_like_heading(text):
    return (
        _has_words(text)
        and len(text) <= MAX_HEADING_LENGTH
        and not text.endswith((".", ",", ";"))
        and "...." not in text
        and not BULLET.match(text)
        and not DATE.match(text)
        and not _is_address(text)
        and not text[0].islower()
    )


def _levels(groups):
    """Larger text gets a higher level, and "2.1" is never above level 2."""
    sizes = sorted({group[0].size for group in groups}, reverse=True)
    for group in groups:
        level = sizes.index(group[0].size) + 1
        number = NUMBERED.match(group[0].text)
        if number:
            level = max(level, number.group(1).count(".") + 1)
        yield f"H{min(level, 3)}"
