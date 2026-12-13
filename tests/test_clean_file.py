"""Uploading a CSV and getting the fixed version back.

No database is needed: an upload is cleaned in memory and never stored.
"""

import csv
import io
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from ha_catalogue.api import MAX_UPLOAD_BYTES, create_app
from ha_catalogue.clean_file import UnreadableFileError, clean_csv
from ha_catalogue.cleaning import Fix

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"
URL = "/api/v1/clean-file"


def _rows(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text.removeprefix("﻿"), newline="")))


def _clean_rows(text: str) -> list[list[str]]:
    return _rows(clean_csv(text.encode()).cleaned_csv)


# --- The cleaning itself ---


def test_fixes_bijoy_and_garbled_english_and_reports_both():
    result = clean_csv("ID,Title\n1,Kv‡e`yj Bmjvg\n2,জধলংযধযর টহরাবৎংরঃু\n".encode())

    assert _rows(result.cleaned_csv) == [
        ["ID", "Title"],
        ["1", "কাবেদুল ইসলাম"],
        ["2", "Rajshahi University"],
    ]
    assert result.row_count == 2
    assert [(c.row, c.column, c.before, c.after, c.fix) for c in result.changes] == [
        (2, "Title", "Kv‡e`yj Bmjvg", "কাবেদুল ইসলাম", Fix.BIJOY_CONVERTED),
        (3, "Title", "জধলংযধযর টহরাবৎংরঃু", "Rajshahi University", Fix.ENGLISH_RECOVERED),
    ]


@pytest.mark.parametrize(
    "cell",
    [
        "29A (471)\xa0\xa0 `",  # catalogue 1-35: a stray mark after the ID
        "PhD",  # catalogue 82
        "রাজশাহী",
        "-",  # an "empty" marker is still what the typist wrote
        "two  spaces ",
    ],
)
def test_cells_with_nothing_to_fix_are_returned_exactly(cell):
    result = clean_csv(f"Value,Other\n{cell},x\n".encode())
    assert _rows(result.cleaned_csv)[1] == [cell, "x"]
    assert result.changes == ()


def test_keeps_commas_line_breaks_and_uneven_rows():
    text = 'A,B\n"one, two","line 1\nline 2"\nshort\na,b,extra\n'
    assert _clean_rows(text) == [
        ["A", "B"],
        ["one, two", "line 1\nline 2"],
        ["short"],
        ["a", "b", "extra"],
    ]


def test_a_column_with_no_name_is_called_by_its_position():
    result = clean_csv("ID,\n1,Kv‡e`yj Bmjvg\n".encode())
    assert result.changes[0].column == "Column 2"


def test_a_cell_that_cannot_be_converted_is_kept_and_reported():
    # A reph sign with no letter before it: nothing to attach it to.
    result = clean_csv("Title\n©\nKv‡e`yj Bmjvg\n".encode())
    assert _rows(result.cleaned_csv)[1:] == [["©"], ["কাবেদুল ইসলাম"]]
    assert [(p.row, p.value) for p in result.problems] == [(2, "©")]


def test_result_starts_with_the_mark_excel_needs():
    assert clean_csv(b"A\n1\n").cleaned_csv.startswith("﻿")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "empty"),
        (b"\n , \n", "empty"),
        (b"Title\nK\x87\x86\n", "UTF-8"),  # saved as Windows-1252
        (b"PK\x03\x04\x00\x00", "not a text file"),  # an .xlsx renamed to .csv
    ],
)
def test_unreadable_files_are_refused_with_a_reason(data, message):
    with pytest.raises(UnreadableFileError, match=message):
        clean_csv(data)


@pytest.mark.parametrize("path", sorted(SAMPLE_DIR.glob("*.csv")), ids=lambda p: p.name)
def test_only_reported_cells_differ_in_real_files(path):
    before = _rows(path.read_text(encoding="utf-8-sig"))
    result = clean_csv(path.read_bytes())
    after = _rows(result.cleaned_csv)

    assert [len(row) for row in before] == [len(row) for row in after]
    differing = sum(
        old != new
        for old_row, new_row in zip(before, after, strict=True)
        for old, new in zip(old_row, new_row, strict=True)
    )
    assert differing == len(result.changes)


# --- The API ---


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    # An unconnected session factory: proves these routes need no database.
    with TestClient(create_app(sessionmaker())) as test_client:
        yield test_client


def test_upload_returns_the_fixed_file(client):
    path = SAMPLE_DIR / "catalogue-190-242.csv"
    response = client.post(URL, files={"file": (path.name, path.read_bytes(), "text/csv")})
    assert response.status_code == 200
    body = response.json()
    assert body["row_count"] == 93
    assert {change["fix"] for change in body["changes"]} == {"bijoy_converted"}
    assert "বাংলাদেশ সরকার" in body["cleaned_csv"]
    assert body["problems"] == []


def test_upload_of_an_unreadable_file_explains_why(client):
    response = client.post(URL, files={"file": ("a.csv", b"K\x87", "text/csv")})
    assert response.status_code == 400
    assert "UTF-8" in response.json()["detail"]


def test_upload_size_limit(client):
    response = client.post(URL, files={"file": ("big.csv", b"a" * (MAX_UPLOAD_BYTES + 1))})
    assert response.status_code == 413


def test_upload_without_a_file_is_rejected(client):
    assert client.post(URL).status_code == 422


def test_page_and_its_files_are_served(client):
    assert "clean-form" in client.get("/").text
    for name in ("app.js", "clean.js", "dom.js", "search.js", "text.js", "style.css"):
        assert client.get(f"/static/{name}").status_code == 200


def test_every_font_the_page_uses_is_served(client):
    fonts = re.findall(r'url\("(fonts/[^"]+)"\)', client.get("/static/style.css").text)
    assert fonts
    for font in fonts:
        assert client.get(f"/static/{font}").status_code == 200, font
