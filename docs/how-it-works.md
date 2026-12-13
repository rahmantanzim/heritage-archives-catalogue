# How the code works

This page follows two real records from a messy CSV file to a search result.

```
CSV file -> reader -> clean_cell() -> record -> PostgreSQL -> search -> API -> web page
                                        |
                                        +-> problems, listed by file and row
```

Each stage does one job. The cleaning rules don't know about files, the database or the
web, so they can be tested alone.

## Record 1: "Nestle NIDO"

Row 10 of `catalogue-256-posters.csv` says:

```
9,ঘবংঃষব ঘওউঙ,ঘবংঃষব,,
```

The text was English once. Someone ran the whole file through a Bengali converter, so every
English letter became a Bengali one.

**1. A reader finds the columns.**
[`ingest.py`](../src/ha_catalogue/ingest.py) matches each file name to a reader. Posters use
[`numbered_list.py`](../src/ha_catalogue/readers/numbered_list.py), which knows that column 1
is the number and column 2 is the topic.

**2. `clean_cell()` picks the right fix.**
[`cleaning.py`](../src/ha_catalogue/cleaning.py) is the one function every reader calls. It
tries the garbled-English fix first, then the Bijoy fix. If neither applies, the text stays as
it is.

**3. The letters are mapped back.**
[`garbled_english.py`](../src/ha_catalogue/garbled_english.py) runs the mistake backwards, then
asks two questions. Does the result look like English
([`english.py`](../src/ha_catalogue/english.py))? And does the Bengali look garbled?

| Cell | Mapped back | Looks like English? | Looks garbled? | Result |
|---|---|---|---|---|
| `ঘবংঃষব ঘওউঙ` | `Nestle NIDO` | Yes | Yes | Use `Nestle NIDO` |
| `রাজশাহী` (real Bengali) | `ivRkvnx` | No | No | Leave it alone |
| `উৎসব` (real Bengali) | `Drme` | Yes | No | Leave it alone |

Both checks are needed. The main signs of garbling are spellings that are impossible in Bengali,
such as a vowel sign after `ং`, and longer words with no vowel signs at all. When unsure, the code
leaves the text alone.

**4. It becomes a record.**
[`models.py`](../src/ha_catalogue/models.py) defines `CatalogueItem`. It holds the new text
**and** the original, with the file, the row and the fix used:

```
item 256/9   title: Nestle NIDO   original: ঘবংঃষব ঘওউঙ   fix: english_recovered   row: 10
```

**5. It is saved.**
[`load.py`](../src/ha_catalogue/load.py) replaces all the data in one *transaction*: either
everything is saved or nothing is. It also builds one line of lower-case text to search in:
`256/9 nestle nido nestle`.

**6. It can be found.**
[`search.py`](../src/ha_catalogue/search.py) looks for every search word in that line.

## Record 2: an old Bengali title

Item `231.113/1` was typed with the Bijoy keyboard. The file holds Latin letters that only look
Bengali in one special font:

```
evsjv‡`k GbwRI dvD‡Ûkb, evwl©K cÖwZ‡e`b, 2015-2016|
বাংলাদেশ এনজিও ফাউন্ডেশন, বার্ষিক প্রতিবেদন, ২০১৫-২০১৬।
```

[`encoding.py`](../src/ha_catalogue/encoding.py) does this in three steps.

1. **Detect.** `is_bijoy()` looks for symbols such as `‡` and `©`, which English catalogue text
   almost never has, and for capitals in the middle of words.
2. **Split.** One cell can hold both languages, so it is split at `, ; :` and only the Bijoy
   parts are converted. English names inside a Bijoy part (`Madan Gopal Saha (m¤úv.)`) are kept
   when at least two capitalised English words stand together.
3. **Convert.** The open-source library `bijoy2unicode` does most of the work. `to_unicode()`
   corrects what the library gets wrong.

The clearest example is the *reph*, a small sign written above a letter but stored before it:

| | `evwl©K` ("annual") |
|---|---|
| Library alone | বাষির্ক (wrong) |
| This project | বার্ষিক (right) |

The code swaps the sign for a marker, lets the library convert the rest, then puts the sign in
front of the right letter group.

## IDs

[`ids.py`](../src/ha_catalogue/ids.py) turns many ways of writing an ID into one:

| In the file | Standard ID |
|---|---|
| `189.13 (527)` | `189.13/527` |
| `189.1.(29A)` | `189.1/29a` |
| `36 RAB (1)` | `36rab/1` |

## Problems are listed, not hidden

One bad row never stops a load. The reader records the problem and carries on.
[`quality.py`](../src/ha_catalogue/quality.py) then looks for repeated IDs across all files.
Both copies are kept, because only the archive's staff can say which one is right.

## Search

[`search.py`](../src/ha_catalogue/search.py) lists results in three groups:

1. items with the exact phrase
2. items with every word, in any order
3. items from the archive's own subject index ("Posters" means catalogue 256)

The database uses a *trigram index*. It stores every three-letter piece of the text, so
PostgreSQL can find matches without reading every row.

## The web page and the API

[`api.py`](../src/ha_catalogue/api.py) uses FastAPI. Each endpoint is a short function that calls
the code above.

- **Search** (`GET /api/v1/items`) calls `search.py`.
- **Fix a file** (`POST /api/v1/clean-file`) calls
  [`clean_file.py`](../src/ha_catalogue/clean_file.py). An upload can have any columns, so it
  cleans cell by cell with the same `clean_cell()`, and skips anything that is an ID. Nothing is
  stored.

The page is plain HTML, CSS and JavaScript in [`static/`](../src/ha_catalogue/static/). It shows
file contents as plain text only, so a cell with HTML in it can't run as code.

## How we know it works

- **Tests** use real lines from the catalogue. GitHub Actions runs them with a real PostgreSQL.
- **Accuracy** is measured on 200 random cells, checked by hand: 98.0% are right, and 96.0% of
  the Bijoy ones. A test fails if any score drops below the saved one.

## Known limits

- **A single English word inside Bijoy** is still converted, because it can't be told apart from
  Bijoy: `Ges` is এবং. So are short forms such as `HIV/AIDS`.
- **Some garbled English is left as it is.** The check for garbling is strict on purpose, so about
  20 cells such as `ঝরফধ` ("Sida") are not recovered. A few rare Bengali words, such as `হযবরল`,
  could still be changed by mistake if they are alone in a cell.
- **Spelling.** Search needs the exact spelling: `রাজশাহি` does not find `রাজশাহী`.
- **Uploads** are fixed and returned, not added to the catalogue. They must be CSV, and IDs are
  left as written.
- **The accuracy figure** covers text conversion only, not IDs or search. 200 cells can also
  miss cases. `PhD` was once converted by mistake, and real dates with `জুন` (June) were turned into
  "Ryb". The 200 cells had no example of either, and cells under four letters were left out.
