"""Corpus ingestion, SHA-256 deduplication, magic-byte validation, and resilient PDF backfilling."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .parse import sniff_file_kind
from .store import PipelineStore

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def slugify(text: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s[:max_len] or "doc"


def register_legacy_corpus(repo_root: Path, store: PipelineStore) -> dict:
    """Index all existing documents from scripts/documents.json and data-govuk-2026-raw/."""
    docs_json = repo_root / "scripts" / "documents.json"
    raw_dir = repo_root / "data-govuk-2026-raw"
    seen_hashes: dict[str, str] = {}
    stats = {"indexed": 0, "valid_pdf": 0, "valid_html": 0, "html_as_pdf": 0, "missing_raw": 0, "duplicates": 0}

    legacy_entries: list[dict] = []
    if docs_json.exists():
        legacy_entries = json.loads(docs_json.read_text(encoding="utf-8"))

    indexed_raw_paths: set[str] = set()

    for entry in legacy_entries:
        idx = entry.get("idx")
        doc_id = f"leg_{int(idx):04d}" if idx is not None else f"leg_{slugify(entry.get('url') or 'unknown')}"
        raw_rel = entry.get("raw_file") or entry.get("raw_path") or ""
        raw_path = (repo_root / raw_rel) if raw_rel and not Path(raw_rel).is_absolute() else (Path(raw_rel) if raw_rel else None)
        # Fallback: match by basename inside repo_root/data-govuk-2026-raw
        if raw_path and not raw_path.exists():
            alt = raw_dir / raw_path.name
            if alt.exists():
                raw_path = alt

        if raw_path and raw_path.exists() and raw_path.is_file():
            indexed_raw_paths.add(str(raw_path.resolve()))
            kind = sniff_file_kind(raw_path)
            size = raw_path.stat().st_size
            digest = sha256_file(raw_path)

            is_dup = digest in seen_hashes
            dup_note = f"duplicate_of:{seen_hashes[digest]}" if is_dup else None
            if not is_dup:
                seen_hashes[digest] = doc_id
            else:
                stats["duplicates"] += 1

            is_html_as_pdf = kind == "html" and raw_path.suffix.lower() == ".pdf"
            if is_html_as_pdf:
                stats["html_as_pdf"] += 1
            elif kind == "pdf":
                stats["valid_pdf"] += 1
            elif kind in ("html", "text"):
                stats["valid_html"] += 1

            is_valid = 1 if (kind in ("pdf", "html", "text") and not is_html_as_pdf and not is_dup and size >= 256) else 0
            status = "html_saved_as_pdf" if is_html_as_pdf else ("duplicate" if is_dup else "ok")

            store.upsert_document(
                {
                    "doc_id": doc_id,
                    "sha256": digest,
                    "source_origin": "legacy",
                    "legacy_idx": idx,
                    "url": entry.get("url"),
                    "raw_path": str(raw_path),
                    "true_file_kind": kind,
                    "is_valid_file": is_valid,
                    "file_size_bytes": size,
                    "lta_hint": entry.get("transport_authority") or entry.get("combined_authority"),
                    "local_authority_hint": entry.get("local_authority") or entry.get("authority"),
                    "title_hint": entry.get("title") or entry.get("report_name") or raw_path.stem,
                    "doc_role_hint": entry.get("doc_type"),
                    "download_status": status,
                    "notes": dup_note or entry.get("note"),
                }
            )
            stats["indexed"] += 1
        else:
            stats["missing_raw"] += 1
            store.upsert_document(
                {
                    "doc_id": doc_id,
                    "source_origin": "legacy",
                    "legacy_idx": idx,
                    "url": entry.get("url"),
                    "raw_path": str(raw_path) if raw_path else None,
                    "true_file_kind": "missing",
                    "is_valid_file": 0,
                    "file_size_bytes": 0,
                    "lta_hint": entry.get("transport_authority") or entry.get("combined_authority"),
                    "local_authority_hint": entry.get("local_authority") or entry.get("authority"),
                    "title_hint": entry.get("title") or entry.get("report_name"),
                    "download_status": "missing_raw_file",
                    "notes": entry.get("status") or entry.get("note"),
                }
            )
            stats["indexed"] += 1

    # Also catch any orphan files in data-govuk-2026-raw/ not listed in documents.json
    if raw_dir.exists():
        orphan_n = 0
        for p in sorted(raw_dir.iterdir()):
            if not p.is_file() or str(p.resolve()) in indexed_raw_paths:
                continue
            orphan_n += 1
            doc_id = f"leg_orphan_{orphan_n:03d}"
            kind = sniff_file_kind(p)
            size = p.stat().st_size
            digest = sha256_file(p)
            is_dup = digest in seen_hashes
            if not is_dup:
                seen_hashes[digest] = doc_id
            else:
                stats["duplicates"] += 1
            is_html_as_pdf = kind == "html" and p.suffix.lower() == ".pdf"
            is_valid = 1 if (kind in ("pdf", "html", "text") and not is_html_as_pdf and not is_dup and size >= 256) else 0
            store.upsert_document(
                {
                    "doc_id": doc_id,
                    "sha256": digest,
                    "source_origin": "legacy_orphan",
                    "raw_path": str(p),
                    "true_file_kind": kind,
                    "is_valid_file": is_valid,
                    "file_size_bytes": size,
                    "title_hint": p.stem,
                    "download_status": "duplicate" if is_dup else ("html_saved_as_pdf" if is_html_as_pdf else "ok"),
                    "notes": f"orphan_file:{p.name}",
                }
            )
            stats["indexed"] += 1

    return stats


def _find_best_lcwip_pdf_link(html_text: str, base_url: str) -> Optional[str]:
    """If a council URL returns an HTML landing page, sniff for the primary LCWIP PDF link."""
    soup = BeautifulSoup(html_text, "lxml")
    scored: list[tuple[int, str]] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("mailto:"):
            continue
        full = urljoin(base_url, href)
        text = (a.get_text(" ", strip=True) + " " + href).lower()
        is_pdf = ".pdf" in full.lower() or "download" in full.lower() or "document" in full.lower()
        if not is_pdf:
            continue
        score = 0
        if ".pdf" in full.lower():
            score += 5
        if "lcwip" in text or "local cycling and walking" in text:
            score += 10
        if any(k in text for k in ("final", "adopted", "main", "strategy", "report", "2024", "2025", "2026")):
            score += 4
        if any(k in text for k in ("appendix", "annex", "equality", "eqia", "consultation response", "map only")):
            score -= 5
        if score >= 8:
            scored.append((score, full))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


def ingest_backfill_manifest(
    manifest_path: Path,
    raw_backfill_dir: Path,
    store: PipelineStore,
    timeout_s: float = 45.0,
) -> dict:
    """Download and validate newly discovered England LCWIP URLs into pipeline/data/raw_backfill/."""
    raw_backfill_dir.mkdir(parents=True, exist_ok=True)
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(entries, dict) and "documents" in entries:
        entries = entries["documents"]

    # Load existing hashes to prevent duplicating already-downloaded PDFs
    existing_hashes = {
        r["sha256"]: r["doc_id"]
        for r in store.conn.execute("SELECT sha256, doc_id FROM documents WHERE sha256 IS NOT NULL").fetchall()
    }

    stats = {"total": len(entries), "downloaded_pdf": 0, "downloaded_html": 0, "skipped_existing": 0, "duplicate": 0, "failed": 0}

    with httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html,*/*;q=0.8"},
        follow_redirects=True,
        timeout=httpx.Timeout(timeout_s, connect=15.0),
    ) as client:
        for i, item in enumerate(entries, start=1):
            url = (item.get("url") or "").strip()
            if not url:
                continue
            lta = item.get("lta_name") or item.get("transport_authority") or "unknown"
            doc_id = item.get("doc_id") or f"bf_{i:04d}_{slugify(lta, 24)}"

            # Skip if already downloaded and valid
            existing = store.conn.execute(
                "SELECT is_valid_file, raw_path FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
            if existing and existing["is_valid_file"] == 1 and existing["raw_path"] and Path(existing["raw_path"]).exists():
                stats["skipped_existing"] += 1
                continue

            try:
                resp = client.get(url)
                http_status = resp.status_code
                if http_status >= 400:
                    stats["failed"] += 1
                    store.upsert_document(
                        {
                            "doc_id": doc_id,
                            "source_origin": "backfill",
                            "url": url,
                            "lta_hint": lta,
                            "local_authority_hint": item.get("local_authority"),
                            "title_hint": item.get("title"),
                            "doc_role_hint": item.get("doc_role"),
                            "download_status": f"http_{http_status}",
                            "http_status": http_status,
                            "is_valid_file": 0,
                            "notes": item.get("reason"),
                        }
                    )
                    continue

                content = resp.content
                final_url = str(resp.url)
                is_pdf = content.lstrip()[:5] == b"%PDF-"

                # If HTML landing page, attempt one smart PDF link sniff
                sniffed_from = None
                if not is_pdf and b"<html" in content[:4096].lower():
                    pdf_link = _find_best_lcwip_pdf_link(resp.text, final_url)
                    if pdf_link and pdf_link != final_url:
                        try:
                            r2 = client.get(pdf_link)
                            if r2.status_code < 400 and r2.content.lstrip()[:5] == b"%PDF-":
                                content = r2.content
                                sniffed_from = final_url
                                final_url = str(r2.url)
                                http_status = r2.status_code
                                is_pdf = True
                        except Exception:
                            pass

                ext = ".pdf" if is_pdf else ".html"
                out_path = raw_backfill_dir / f"{doc_id}{ext}"
                out_path.write_bytes(content)

                kind = sniff_file_kind(out_path)
                digest = sha256_file(out_path)
                is_dup = digest in existing_hashes
                if is_dup:
                    stats["duplicate"] += 1
                else:
                    existing_hashes[digest] = doc_id
                    if kind == "pdf":
                        stats["downloaded_pdf"] += 1
                    else:
                        stats["downloaded_html"] += 1

                is_valid = 1 if (kind in ("pdf", "html", "text") and not is_dup and len(content) >= 500) else 0
                notes = item.get("reason") or ""
                if sniffed_from:
                    notes = f"{notes}; sniffed_pdf_from:{sniffed_from}".strip("; ")
                if is_dup:
                    notes = f"{notes}; duplicate_of:{existing_hashes[digest]}".strip("; ")

                store.upsert_document(
                    {
                        "doc_id": doc_id,
                        "sha256": digest,
                        "source_origin": "backfill",
                        "url": final_url,
                        "raw_path": str(out_path),
                        "true_file_kind": kind,
                        "is_valid_file": is_valid,
                        "file_size_bytes": len(content),
                        "lta_hint": lta,
                        "local_authority_hint": item.get("local_authority"),
                        "title_hint": item.get("title"),
                        "doc_role_hint": item.get("doc_role"),
                        "download_status": "duplicate" if is_dup else "ok",
                        "http_status": http_status,
                        "notes": notes,
                    }
                )
            except Exception as exc:
                stats["failed"] += 1
                store.upsert_document(
                    {
                        "doc_id": doc_id,
                        "source_origin": "backfill",
                        "url": url,
                        "lta_hint": lta,
                        "local_authority_hint": item.get("local_authority"),
                        "title_hint": item.get("title"),
                        "doc_role_hint": item.get("doc_role"),
                        "download_status": f"error:{type(exc).__name__}",
                        "is_valid_file": 0,
                        "notes": str(exc)[:300],
                    }
                )

    return stats
