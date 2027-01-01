"""Turns PDF and Word files into plain text lines in the order a person reads them.

The resume reader only sees lines of text, so position has to be used here: which column a
line is in, what sits on the same row, and what is indented under a bullet.
"""
import re
from dataclasses import dataclass

import pymupdf
from docx.document import Document
from docx.table import Table

from app.ai.text_parts import BULLETS, DATES, comma_parts, is_place, word_set

# A wrapped bullet line starts at most this far (in points) to the right of its bullet.
MAX_BULLET_INDENT = 60
# Pieces of one row further apart than this (in points) are separate, such as a job and its date.
ROW_GAP = 14
# Words on the left of a two-column table that name what is on the right: "Role | Developer".
LABEL_WORDS = {
    "class", "client", "company", "course", "degree", "description", "designation", "domain",
    "duration", "environment", "frameworks", "institution", "languages", "location", "name",
    "organisation", "organization", "period", "project", "responsibilities", "role", "school",
    "size", "skills", "team", "technologies", "technology", "title", "tools", "used", "year",
}
PAGE_NUMBER = re.compile(r"(?:page\s*)?\d{1,2}(?:\s*(?:of|/)\s*\d{1,2})?", re.IGNORECASE)
_FIXES = str.maketrans(
    {
        "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
        "\u00a0": " ", "\u00ad": None, "\u200b": None, "\ufeff": None,
    }
)


@dataclass
class Piece:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str


def clean_characters(text: str) -> str:
    """Replaces joined letters and invisible characters that stop words from matching."""
    return re.sub(r"(?<=\s)-{2,3}(?=\s)|(?<=\d)-{2,3}(?=\d)", "–", text.translate(_FIXES))  # LaTeX "--"


# ---- PDF


def pdf_lines(doc: pymupdf.Document) -> list[str]:
    rows: list[Piece] = []
    for page in doc:
        for column in _reading_order(_pieces(page), page.rect.width):
            column_rows = _rows(column)
            # A page number is only ever the first or last row of a page.
            for end in (-1, 0):
                if column_rows and _is_page_number(column_rows[end], page.rect.height):
                    column_rows.pop(end)
            rows += column_rows
    return _join_wrapped_bullets(rows)


def _pieces(page: pymupdf.Page) -> list[Piece]:
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = clean_characters("".join(span["text"] for span in line["spans"])).strip()
            if text:
                found.append(Piece(*line["bbox"], text))
    return found


def _reading_order(pieces: list[Piece], page_width: float) -> list[list[Piece]]:
    """Groups pieces into blocks to read one after another: full-width parts, then each column."""
    gutter = _find_gutter(pieces, page_width)
    if gutter is None:
        return [pieces]
    groups: list[list[Piece]] = []
    left: list[Piece] = []
    right: list[Piece] = []
    for piece in sorted(pieces, key=lambda p: p.y0):
        if piece.x0 < gutter < piece.x1:  # a full-width line, such as the name at the top
            groups += [left, right, [piece]]
            left, right = [], []
        elif piece.x1 <= gutter:
            left.append(piece)
        else:
            right.append(piece)
    return [group for group in [*groups, left, right] if group]


def _find_gutter(pieces: list[Piece], page_width: float) -> float | None:
    """The x position of the empty strip between two columns, or None for a one-column page."""
    if len(pieces) < 12:
        return None
    total = sum(len(p.text) for p in pieces)
    best: tuple[int, float] | None = None
    for x in sorted({p.x0 - 2 for p in pieces if 0.25 * page_width < p.x0 < 0.75 * page_width}):
        crossing = sum(p.x0 < x < p.x1 for p in pieces)
        right = [p for p in pieces if p.x0 >= x]
        # Both sides need real text. Dates and places on the right edge are not a column.
        share = sum(len(p.text) for p in right) / total
        same_start = sum(abs(p.x0 - x - 2) < 3 for p in right)
        if crossing > 0.1 * len(pieces) or not 0.15 < share < 0.9 or same_start < 5:
            continue
        if best is None or crossing < best[0]:
            best = (crossing, x)
    return best[1] if best else None


def _group_rows(pieces: list[Piece]) -> list[list[Piece]]:
    rows: list[list[Piece]] = []
    for piece in sorted(pieces, key=lambda p: (p.y0 + p.y1) / 2):
        middle = (piece.y0 + piece.y1) / 2
        if rows and rows[-1][0].y0 < middle < rows[-1][0].y1:
            rows[-1].append(piece)
        else:
            rows.append([piece])
    for row in rows:
        row.sort(key=lambda p: p.x0)
    return rows


def reads_as_two_entries(left: list[str], right: list[str]) -> bool:
    """True when two columns hold separate entries, not a name and its date, place or value."""
    if len(left) < 2 or len(right) < 2:
        return False
    if any(text.endswith(":") or set() < word_set(text) <= LABEL_WORDS for text in left):
        return False
    if any(_is_value(b) and not _is_value(a) for a, b in zip(left, right)):
        return False
    # "2022 - 2023 (Full-time)" beside a school without a date is that school's own date.
    if any(DATES.search(b) and not DATES.search(a) for a, b in zip(left, right)):
        return False
    sizes = sorted([sum(map(len, left)), sum(map(len, right))])
    return sizes[0] >= 0.4 * sizes[1]


def _is_value(text: str) -> bool:
    """True for text that only adds to what is beside it: a date, a place or a mark."""
    rest = DATES.sub("", text)
    letters = sum(ch.isalpha() for ch in rest)
    in_place = all(is_place(p) or re.fullmatch(r"[A-Z]{2}", p) for p in comma_parts(rest))
    return in_place or not word_set(rest) or (letters < 8 and any(ch.isdigit() for ch in rest))


def _split_side_by_side(rows: list[list[Piece]]) -> list[list[Piece]]:
    """Two entries next to each other are read one after the other instead of row by row."""
    out: list[list[Piece]] = []
    i = 0
    while i < len(rows):
        end = i
        while end < len(rows) and _is_pair_like(rows[i], rows[end], rows[end - 1] if end > i else None):
            end += 1
        block = rows[i:end]
        if reads_as_two_entries([r[0].text for r in block], [r[-1].text for r in block]):
            out += [[r[0]] for r in block] + [[r[1]] for r in block]
            i = end
        else:
            out.append(rows[i])
            i += 1
    return out


def _is_pair_like(first: list[Piece], row: list[Piece], above: list[Piece] | None) -> bool:
    """True when row has two far-apart pieces that line up with the pieces of first."""
    if len(first) != 2 or len(row) != 2 or row[1].x0 - row[0].x1 <= ROW_GAP:
        return False
    if row[0].text in BULLETS:
        return False
    close = above is None or row[0].y0 - above[0].y1 < 1.5 * (row[0].y1 - row[0].y0)
    return close and all(abs(a.x0 - b.x0) < 3 for a, b in zip(first, row))


def _rows(pieces: list[Piece]) -> list[Piece]:
    """Joins pieces on the same row from left to right, wherever they are stored in the file."""
    joined = []
    for row in _split_side_by_side(_group_rows(pieces)):
        text = row[0].text
        for before, after in zip(row, row[1:]):
            gap = after.x0 - before.x1
            is_marker = before is row[0] and before.text in BULLETS
            text += " " if is_marker else " | " if gap > ROW_GAP else " " if gap > 1 else ""
            text += after.text
        joined.append(
            Piece(row[0].x0, min(p.y0 for p in row), row[-1].x1, max(p.y1 for p in row), text)
        )
    return joined


def _is_page_number(row: Piece, page_height: float) -> bool:
    at_edge = row.y0 > 0.9 * page_height or row.y1 < 0.08 * page_height
    return PAGE_NUMBER.fullmatch(row.text) is not None and (
        at_edge or row.text.lower().startswith("page")
    )


def _join_wrapped_bullets(rows: list[Piece]) -> list[str]:
    """Wrapped bullet lines are indented past the bullet; names and headings are not."""
    out: list[str] = []
    bullet_x: float | None = None  # where the current bullet starts, if we are inside one
    for row in rows:
        if row.text.startswith(BULLETS):
            out.append(row.text)
            bullet_x = row.x0
        elif bullet_x is not None and 3 < row.x0 - bullet_x < MAX_BULLET_INDENT:
            out[-1] += row.text if out[-1].endswith("-") else f" {row.text}"
        else:
            out.append(row.text)
            bullet_x = None
    return out


# ---- Word


def docx_lines(doc: Document) -> list[str]:
    return _container_lines(doc)


def _container_lines(container) -> list[str]:
    """Paragraphs and tables in document order. Works for a document or a table cell."""
    out: list[str] = []
    for item in container.iter_inner_content():
        if isinstance(item, Table):
            out += _table_lines(item)
            continue
        text = clean_characters(item.text).replace("\t", " | ").strip(" |")
        if not text:
            continue
        # Word keeps list bullets in the formatting, not in the text.
        numbered = item._p.pPr is not None and item._p.pPr.numPr is not None
        in_list = numbered or (item.style.name or "").startswith("List")
        if in_list and not text.startswith(BULLETS):
            text = f"• {text}"
        out += text.split("\n")
    return out


def _table_lines(table: Table) -> list[str]:
    rows: list[list[list[str]]] = []
    for row in table.rows:
        cells, seen = [], set()
        for cell in row.cells:
            if cell._tc not in seen:  # a merged cell is listed once for each column it covers
                seen.add(cell._tc)
                cells.append(_container_lines(cell))
        rows.append(cells)

    singles = [[c[0] for c in cells] for cells in rows if all(len(c) == 1 for c in cells)]
    if len(singles) == len(rows) and all(len(cells) == 2 for cells in singles):
        left, right = [c[0] for c in singles], [c[1] for c in singles]
        if reads_as_two_entries(left, right):
            return left + right

    out: list[str] = []
    for cells in rows:
        filled = [c for c in cells if c]
        if all(len(c) == 1 for c in filled):
            if filled:
                out.append(" | ".join(c[0] for c in filled))
        else:  # the table is used for page layout, so read one cell after another
            for cell in filled:
                out += cell
    return out
