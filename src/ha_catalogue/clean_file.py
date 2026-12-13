"""Clean any CSV file, cell by cell, and report every change.

The readers (readers/) know the layout of each catalogue file. This module
doesn't: it takes a CSV with any columns, fixes the text in each cell, and
gives back the same table. Nothing is stored.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass

from ha_catalogue.cleaning import Fix, clean_cell
from ha_catalogue.ids import parse_catalogue_id, parse_series_id

# Excel needs this mark at the start of a file to show Bengali correctly.
_BYTE_ORDER_MARK = "﻿"


class UnreadableFileError(ValueError):
    """The file is not a CSV we can read. The message is shown to the user."""


@dataclass(frozen=True)
class CellChange:
    row: int  # the header is row 1, as in Excel
    column: str
    before: str
    after: str
    fix: Fix


@dataclass(frozen=True)
class CellProblem:
    """A cell that looked like Bijoy but could not be converted."""

    row: int
    column: str
    value: str
    detail: str


@dataclass(frozen=True)
class CleanedFile:
    row_count: int  # data rows, without the header
    changes: tuple[CellChange, ...]
    problems: tuple[CellProblem, ...]
    cleaned_csv: str


def _read_rows(data: bytes) -> list[list[str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UnreadableFileError(
            "This file is not UTF-8 text. In Excel, save it as 'CSV UTF-8' and try again."
        ) from exc
    if "\x00" in text:
        raise UnreadableFileError("This is not a text file. Please upload a CSV.")
    try:
        rows = list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error as exc:
        raise UnreadableFileError(f"This file is not a valid CSV: {exc}") from exc
    if not any(cell.strip() for row in rows for cell in row):
        raise UnreadableFileError("This file is empty.")
    return rows


def _is_catalogue_id(cell: str) -> bool:
    """True for IDs such as "29A (471)", which must never be converted.

    A stray mark after an ID ("29A (471) `") is enough to make the whole
    cell look like Bijoy.
    """
    parsed = parse_catalogue_id(cell) or parse_series_id(cell)
    return (
        parsed is not None
        and parsed.number.isascii()
        and not any(char.isalnum() for char in parsed.leftover)
    )


def _column_name(header: list[str], index: int) -> str:
    name = header[index].strip() if index < len(header) else ""
    return name or f"Column {index + 1}"


def clean_csv(data: bytes) -> CleanedFile:
    """Clean every cell below the header row.

    A cell with no encoding problem is returned exactly as it was, so the
    list of changes is complete: anything not listed was not touched.
    """
    header, *rows = _read_rows(data)
    changes: list[CellChange] = []
    problems: list[CellProblem] = []
    cleaned_rows: list[list[str]] = [header]

    for row_number, row in enumerate(rows, start=2):
        cleaned_row: list[str] = []
        for index, cell in enumerate(row):
            if _is_catalogue_id(cell):
                cleaned_row.append(cell)
                continue
            result = clean_cell(cell)
            column = _column_name(header, index)
            if result.error:
                problems.append(CellProblem(row_number, column, cell, result.error))
            if result.fix is Fix.NONE or result.text is None:
                cleaned_row.append(cell)
                continue
            changes.append(CellChange(row_number, column, cell, result.text, result.fix))
            cleaned_row.append(result.text)
        cleaned_rows.append(cleaned_row)

    output = io.StringIO(newline="")
    csv.writer(output).writerows(cleaned_rows)
    return CleanedFile(
        row_count=len(rows),
        changes=tuple(changes),
        problems=tuple(problems),
        cleaned_csv=_BYTE_ORDER_MARK + output.getvalue(),
    )
