import os
import secrets
import sqlite3
import string
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DB_PATH = os.getenv("DB_PATH", "data/shorturl.db")
ALPHABET = string.ascii_letters + string.digits
SHORT_ID_LENGTH = 6


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                clicks INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )


def generate_short_id(length: int = SHORT_ID_LENGTH) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Short URL Service", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class UrlStats(BaseModel):
    short_id: str
    full_url: str
    clicks: int
    created_at: str


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten_url(payload: ShortenRequest, request: Request):
    full_url = str(payload.url)
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        for _ in range(10):
            short_id = generate_short_id()
            try:
                conn.execute(
                    "INSERT INTO urls (short_id, full_url, clicks, created_at) VALUES (?, ?, 0, ?)",
                    (short_id, full_url, created_at),
                )
                break
            except sqlite3.IntegrityError:
                continue
        else:
            raise HTTPException(status_code=500, detail="Failed to generate unique ID")

    base_url = str(request.base_url).rstrip("/")
    return ShortenResponse(
        short_id=short_id,
        short_url=f"{base_url}/{short_id}",
        full_url=full_url,
    )


@app.get("/stats/{short_id}", response_model=UrlStats)
def get_stats(short_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return UrlStats(
        short_id=row["short_id"],
        full_url=row["full_url"],
        clicks=row["clicks"],
        created_at=row["created_at"],
    )


@app.get("/{short_id}")
def redirect_to_url(short_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT full_url FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_id = ?", (short_id,)
        )
    return RedirectResponse(url=row["full_url"], status_code=307)
