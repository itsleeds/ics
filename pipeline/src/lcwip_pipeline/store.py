"""SQLite provenance store for documents, parses, extractions, and benchmarks."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


SCHEMA_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    sha256 TEXT,
    source_origin TEXT NOT NULL,         -- 'legacy' or 'backfill'
    legacy_idx INTEGER,
    url TEXT,
    raw_path TEXT,
    true_file_kind TEXT,
    is_valid_file INTEGER DEFAULT 0,
    file_size_bytes INTEGER DEFAULT 0,
    lta_hint TEXT,
    local_authority_hint TEXT,
    title_hint TEXT,
    doc_role_hint TEXT,
    download_status TEXT,
    http_status INTEGER,
    notes TEXT,
    updated_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_documents_sha256 ON documents(sha256);
CREATE INDEX IF NOT EXISTS idx_documents_lta ON documents(lta_hint);

CREATE TABLE IF NOT EXISTS parses (
    doc_id TEXT NOT NULL,
    parser_engine TEXT NOT NULL,
    md_path TEXT,
    n_pages INTEGER DEFAULT 0,
    digital_pages INTEGER DEFAULT 0,
    ocr_pages INTEGER DEFAULT 0,
    empty_pages INTEGER DEFAULT 0,
    total_chars INTEGER DEFAULT 0,
    chars_per_page REAL DEFAULT 0.0,
    quality_grade TEXT,
    elapsed_s REAL DEFAULT 0.0,
    ocr_pages_json TEXT,
    error TEXT,
    parsed_at TEXT,
    PRIMARY KEY (doc_id, parser_engine)
);

CREATE TABLE IF NOT EXISTS extractions (
    doc_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    json_path TEXT,
    doc_type TEXT,
    publication_year INTEGER,
    transport_authority TEXT,
    mentions_pct INTEGER,
    pct_usage_depth INTEGER,
    pct_in_prioritisation INTEGER,
    n_tools INTEGER DEFAULT 0,
    n_corridors INTEGER DEFAULT 0,
    n_pct_corridors INTEGER DEFAULT 0,
    quotes_verified INTEGER DEFAULT 0,
    quotes_total INTEGER DEFAULT 0,
    disagreement_flags_json TEXT,
    elapsed_s REAL DEFAULT 0.0,
    prompt_tokens INTEGER DEFAULT 0,
    cached_tokens INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    extracted_at TEXT,
    PRIMARY KEY (doc_id, model_id, schema_version)
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class PipelineStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "PipelineStore":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def upsert_document(self, rec: dict[str, Any]) -> None:
        rec = dict(rec)
        rec.setdefault("updated_at", utcnow())
        cols = [
            "doc_id", "sha256", "source_origin", "legacy_idx", "url", "raw_path",
            "true_file_kind", "is_valid_file", "file_size_bytes", "lta_hint",
            "local_authority_hint", "title_hint", "doc_role_hint", "download_status",
            "http_status", "notes", "updated_at",
        ]
        vals = [rec.get(c) for c in cols]
        placeholders = ",".join(["?"] * len(cols))
        updates = ",".join([f"{c}=excluded.{c}" for c in cols[1:]])
        self.conn.execute(
            f"INSERT INTO documents ({','.join(cols)}) VALUES ({placeholders}) "
            f"ON CONFLICT(doc_id) DO UPDATE SET {updates}",
            vals,
        )
        self.conn.commit()

    def upsert_parse(self, rec: dict[str, Any]) -> None:
        rec = dict(rec)
        rec.setdefault("parsed_at", utcnow())
        cols = [
            "doc_id", "parser_engine", "md_path", "n_pages", "digital_pages",
            "ocr_pages", "empty_pages", "total_chars", "chars_per_page",
            "quality_grade", "elapsed_s", "ocr_pages_json", "error", "parsed_at",
        ]
        vals = [rec.get(c) for c in cols]
        placeholders = ",".join(["?"] * len(cols))
        updates = ",".join([f"{c}=excluded.{c}" for c in cols[2:]])
        self.conn.execute(
            f"INSERT INTO parses ({','.join(cols)}) VALUES ({placeholders}) "
            f"ON CONFLICT(doc_id, parser_engine) DO UPDATE SET {updates}",
            vals,
        )
        self.conn.commit()

    def upsert_extraction(self, rec: dict[str, Any]) -> None:
        rec = dict(rec)
        rec.setdefault("extracted_at", utcnow())
        cols = [
            "doc_id", "model_id", "schema_version", "json_path", "doc_type",
            "publication_year", "transport_authority", "mentions_pct",
            "pct_usage_depth", "pct_in_prioritisation", "n_tools", "n_corridors",
            "n_pct_corridors", "quotes_verified", "quotes_total",
            "disagreement_flags_json", "elapsed_s", "prompt_tokens",
            "cached_tokens", "completion_tokens", "extracted_at",
        ]
        vals = [rec.get(c) for c in cols]
        placeholders = ",".join(["?"] * len(cols))
        updates = ",".join([f"{c}=excluded.{c}" for c in cols[3:]])
        self.conn.execute(
            f"INSERT INTO extractions ({','.join(cols)}) VALUES ({placeholders}) "
            f"ON CONFLICT(doc_id, model_id, schema_version) DO UPDATE SET {updates}",
            vals,
        )
        self.conn.commit()

    def get_valid_documents(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM documents WHERE is_valid_file = 1 ORDER BY doc_id"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_parsed_documents(self, parser_engine: str = "pymupdf_adaptive") -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT d.*, p.md_path, p.n_pages, p.digital_pages, p.ocr_pages,
                   p.total_chars, p.chars_per_page, p.quality_grade
            FROM documents d
            JOIN parses p ON d.doc_id = p.doc_id
            WHERE p.parser_engine = ? AND p.total_chars >= 150
            ORDER BY d.doc_id
            """,
            (parser_engine,),
        ).fetchall()
        return [dict(r) for r in rows]

    def has_extraction(self, doc_id: str, model_id: str, schema_version: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM extractions WHERE doc_id=? AND model_id=? AND schema_version=?",
            (doc_id, model_id, schema_version),
        ).fetchone()
        return row is not None
