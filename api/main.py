"""Read-only NYC 311 tracker with structured logs for each API request."""

import json
import logging
import os
import time
import uuid
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row

ENV = os.environ["ENVIRONMENT"]
RELEASE = os.environ["RELEASE"]
STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Service Request Tracker", version=RELEASE)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
log = logging.getLogger("tracker")
log.setLevel(logging.INFO)
log.addHandler(logging.StreamHandler())
log.propagate = False


def enable_file_logging(logger: logging.Logger, directory: str | None):
    """Mirror events to a rotating JSON Lines file when a log directory is configured."""
    if directory:
        logger.addHandler(
            RotatingFileHandler(
                Path(directory) / "requests.jsonl", maxBytes=10_000_000, backupCount=3
            )
        )


enable_file_logging(log, os.getenv("LOG_DIR"))


def connect():
    return psycopg.connect(connect_timeout=4, row_factory=dict_row)


def should_log(path: str) -> bool:
    """Skip container probes and static assets."""
    return path != "/health" and not path.startswith("/static/")


@app.middleware("http")
async def record(request: Request, call_next):
    start = time.monotonic()
    request_id = uuid.uuid4().hex
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers.update(
            {
                "X-Request-ID": request_id,
                "X-Environment": ENV,
                "X-Release": RELEASE,
                "Cache-Control": "no-store",
            }
        )
        return response
    finally:
        if should_log(request.url.path):
            route = request.scope.get("route")
            event = {
                "timestamp": datetime.now(UTC)
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z"),
                "environment": ENV,
                "version": RELEASE,
                "request_id": request_id,
                "method": request.method,
                "path": getattr(route, "path", "/unknown"),
                "status": status,
                "duration_ms": round((time.monotonic() - start) * 1000, 2),
            }
            log.info(json.dumps(event, separators=(",", ":")))


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    with connect() as conn:
        conn.execute("SELECT 1 FROM requests LIMIT 1").fetchone()
    return {"status": "ok", "environment": ENV, "version": RELEASE}


@app.get("/api/summary")
def summary():
    with connect() as conn:
        totals = conn.execute("""
            SELECT count(*) AS total, max(created_at) AS as_of,
                   array_agg(DISTINCT agency ORDER BY agency) AS agency,
                   array_agg(DISTINCT status ORDER BY status) AS status
            FROM requests
        """).fetchone()
    return {
        **totals,
        "agency": totals["agency"] or [],
        "status": totals["status"] or [],
        "environment": ENV,
        "version": RELEASE,
    }


FILTERS = """
    WHERE (%(id)s::text IS NULL OR id = %(id)s)
      AND (%(agency)s::text IS NULL OR agency = %(agency)s)
      AND (%(status)s::text IS NULL OR status = %(status)s)
"""
COUNT = "SELECT count(*) AS n FROM requests" + FILTERS
PAGE = (
    "SELECT * FROM requests"
    + FILTERS
    + """
    ORDER BY created_at DESC, id DESC LIMIT %(limit)s OFFSET %(offset)s
"""
)


@app.get("/api/requests")
def search(
    request_id: str = Query("", alias="id", max_length=24),
    status: str = Query("", max_length=40),
    agency: str = Query("", max_length=40),
    page: int = Query(1, ge=1, le=100000),
    limit: int = Query(20, ge=1, le=100),
):
    params = {
        "id": request_id.strip() or None,
        "agency": agency or None,
        "status": status or None,
        "limit": limit,
        "offset": (page - 1) * limit,
    }
    with connect() as conn:
        count = conn.execute(COUNT, params).fetchone()["n"]
        rows = conn.execute(PAGE, params).fetchall()
    return {"items": rows, "total": count, "page": page, "limit": limit}


@app.get("/api/requests/{request_id}")
def get_request(request_id: str):
    with connect() as conn:
        row = conn.execute("SELECT * FROM requests WHERE id = %s", (request_id,)).fetchone()
    if not row:
        raise HTTPException(404, "No matching request in this snapshot")
    return row
