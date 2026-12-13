"""HTTP API for searching the catalogue (FastAPI).

Run:  uvicorn ha_catalogue.api:create_app --factory --reload
Docs: http://127.0.0.1:8000/docs

Every data route lives under /api/v1. The version is in the path so a
future /api/v2 can change the responses without breaking the website.
/health stays at the root: it checks the server, not the API version.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from ha_catalogue.clean_file import UnreadableFileError, clean_csv
from ha_catalogue.db import make_engine, make_session_factory
from ha_catalogue.search import SearchQuery, find_by_id, issue_counts, search_items
from ha_catalogue.settings import get_settings

API_PREFIX = "/api/v1"
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20
MAX_QUERY_LENGTH = 200
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # the largest catalogue file is 1.3 MB
STATIC_DIR = Path(__file__).parent / "static"


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_id: str
    catalogue: str
    number: str
    title: str
    subject: str | None
    publisher: str | None
    notes: str | None
    fixes: list[str]
    title_original: str
    id_original: str
    source: str
    source_row: int


class SearchOut(BaseModel):
    total: int
    limit: int
    offset: int
    subject_catalogues: list[str]
    items: list[ItemOut]


class CellChangeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row: int
    column: str
    before: str
    after: str
    fix: str


class CellProblemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row: int
    column: str
    value: str
    detail: str


class CleanedFileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_count: int
    changes: list[CellChangeOut]
    problems: list[CellProblemOut]
    cleaned_csv: str


class HealthOut(BaseModel):
    status: str


def get_session(request: Request) -> Iterator[Session]:
    """One database session per request, closed when the request ends."""
    session_factory: sessionmaker = request.app.state.session_factory
    with session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def create_app(session_factory: sessionmaker | None = None) -> FastAPI:
    """Build the app. Tests pass their own session factory."""
    if session_factory is None:
        session_factory = make_session_factory(make_engine(get_settings().database_url))

    app = FastAPI(
        title="Heritage Archives Catalogue",
        description="Search the cleaned catalogue of Heritage Archives Bangladesh.",
        version="0.1.0",
    )

    app.state.session_factory = session_factory

    @app.get("/health")
    def health(session: SessionDep) -> HealthOut:
        session.execute(text("SELECT 1"))
        return HealthOut(status="ok")

    api = APIRouter(prefix=API_PREFIX)

    @api.get("/items")
    def search(
        session: SessionDep,
        q: Annotated[str | None, Query(max_length=MAX_QUERY_LENGTH)] = None,
        catalogue: Annotated[str | None, Query(max_length=30)] = None,
        limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> SearchOut:
        page = search_items(
            session, SearchQuery(text=q, catalogue=catalogue, limit=limit, offset=offset)
        )
        return SearchOut(
            total=page.total,
            limit=limit,
            offset=offset,
            subject_catalogues=list(page.subject_catalogues),
            items=[ItemOut.model_validate(item) for item in page.items],
        )

    @api.get("/items/{catalogue}/{number}")
    def get_item(session: SessionDep, catalogue: str, number: str) -> list[ItemOut]:
        items = find_by_id(session, catalogue, number)
        if not items:
            raise HTTPException(status_code=404, detail=f"No item {catalogue}/{number}")
        return [ItemOut.model_validate(item) for item in items]

    @api.get("/issues/summary")
    def issues_summary(session: SessionDep) -> dict[str, int]:
        return issue_counts(session)

    # A plain `def`, not `async def`: cleaning is CPU work, so FastAPI runs it
    # in a worker thread and the server can still answer other requests.
    @api.post("/clean-file")
    def clean_file(file: UploadFile) -> CleanedFileOut:
        """Clean an uploaded CSV and return it. Nothing is saved."""
        data = file.file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="The file is larger than 5 MB.")
        try:
            return CleanedFileOut.model_validate(clean_csv(data))
        except UnreadableFileError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    app.include_router(api)

    @app.get("/", include_in_schema=False)
    def demo_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
