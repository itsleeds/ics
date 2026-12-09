"""Typer CLI for the refactored local-GPU LCWIP pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .aggregate import run_aggregation
from .basalt_client import BasaltClient, DEFAULT_BASE_URL, DEFAULT_MODEL
from .extract import extract_document
from .ingest import ingest_backfill_manifest, register_legacy_corpus
from .parse import ParserEngine, parse_document
from .store import PipelineStore
from .telemetry import GpuMonitor

app = typer.Typer(help="First-principles local-GPU LCWIP ingestion, OCR, extraction & benchmark CLI.")
console = Console()

REPO_ROOT = Path(__file__).resolve().parents[3]
PIPELINE_DATA = REPO_ROOT / "pipeline" / "data"
DB_PATH = PIPELINE_DATA / "lcwip.db"


@app.command()
def ingest(
    include_backfill: bool = typer.Option(True, help="Also download/ingest pipeline/data/backfill_urls.json if present."),
    backfill_file: Optional[Path] = typer.Option(None, help="Custom backfill manifest JSON path."),
):
    """Register legacy corpus and download any backfilled England LCWIP URLs."""
    with PipelineStore(DB_PATH) as store:
        leg_stats = register_legacy_corpus(REPO_ROOT, store)
        console.print("[bold green]Legacy corpus indexed:[/bold green]", leg_stats)
        bf_path = backfill_file or (PIPELINE_DATA / "backfill_urls.json")
        if include_backfill and bf_path.exists():
            bf_stats = ingest_backfill_manifest(bf_path, PIPELINE_DATA / "raw_backfill", store)
            console.print("[bold cyan]Backfill manifest ingested:[/bold cyan]", bf_stats)


@app.command()
def parse(
    engine: str = typer.Option("pymupdf_adaptive", help="Parser engine: pymupdf_adaptive, pymupdf4llm, pymupdf_rapidocr, pymupdf_raw, pypdf, pdfplumber."),
    model: str = typer.Option(DEFAULT_MODEL, help="Basalt VLM model for adaptive Vision OCR."),
    base_url: str = typer.Option(DEFAULT_BASE_URL, help="Basalt OpenAI-compatible base URL."),
    limit: Optional[int] = typer.Option(None, help="Optional max documents to parse."),
    doc_ids: Optional[str] = typer.Option(None, help="Comma-separated specific doc_ids."),
    force: bool = typer.Option(False, help="Re-parse even if already parsed with this engine."),
    max_ocr_pages: int = typer.Option(40, help="Max scanned pages to OCR per document."),
):
    """Parse valid raw PDF/HTML files into page-anchored Markdown with adaptive local GPU OCR."""
    parsed_dir = PIPELINE_DATA / "parsed" / engine
    parsed_dir.mkdir(parents=True, exist_ok=True)
    target_ids = set(x.strip() for x in doc_ids.split(",") if x.strip()) if doc_ids else None

    with PipelineStore(DB_PATH) as store, BasaltClient(base_url=base_url, model=model) as client:
        docs = store.get_valid_documents()
        if target_ids:
            docs = [d for d in docs if d["doc_id"] in target_ids]
        if limit:
            docs = docs[:limit]

        n_done = 0
        n_skipped = 0
        n_ocr_docs = 0
        for d in docs:
            doc_id = d["doc_id"]
            if not force:
                row = store.conn.execute(
                    "SELECT md_path FROM parses WHERE doc_id=? AND parser_engine=? AND error IS NULL",
                    (doc_id, engine),
                ).fetchone()
                if row and row["md_path"] and Path(row["md_path"]).exists():
                    n_skipped += 1
                    continue

            raw_path = Path(d["raw_path"])
            res = parse_document(
                raw_path,
                doc_id,
                engine=engine,  # type: ignore[arg-type]
                basalt_client=client if engine == "pymupdf_adaptive" else None,
                vlm_model=model,
                max_ocr_pages=max_ocr_pages,
            )
            md_path = parsed_dir / f"{doc_id}.md"
            md_path.write_text(res.markdown_text, encoding="utf-8")
            meta_path = parsed_dir / f"{doc_id}.meta.json"
            meta_path.write_text(
                json.dumps(
                    {
                        "doc_id": doc_id,
                        "source_path": res.source_path,
                        "true_file_kind": res.true_file_kind,
                        "parser_engine": res.parser_engine,
                        "n_pages": res.n_pages,
                        "digital_pages": res.digital_pages,
                        "ocr_pages": res.ocr_pages,
                        "empty_pages": res.empty_pages,
                        "total_chars": res.total_chars,
                        "chars_per_page": res.chars_per_page,
                        "quality_grade": res.quality_grade,
                        "elapsed_s": res.elapsed_s,
                        "ocr_page_numbers": res.ocr_page_numbers,
                        "ocr_telemetry": res.ocr_telemetry,
                        "error": res.error,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            store.upsert_parse(
                {
                    "doc_id": doc_id,
                    "parser_engine": engine,
                    "md_path": str(md_path),
                    "n_pages": res.n_pages,
                    "digital_pages": res.digital_pages,
                    "ocr_pages": res.ocr_pages,
                    "empty_pages": res.empty_pages,
                    "total_chars": res.total_chars,
                    "chars_per_page": res.chars_per_page,
                    "quality_grade": res.quality_grade,
                    "elapsed_s": res.elapsed_s,
                    "ocr_pages_json": json.dumps(res.ocr_page_numbers),
                    "error": res.error,
                }
            )
            n_done += 1
            if res.ocr_pages > 0:
                n_ocr_docs += 1
            console.print(
                f"[{n_done}] {doc_id} | {res.n_pages}p (dig={res.digital_pages}, ocr={res.ocr_pages}) | "
                f"{res.total_chars:,} chars | {res.quality_grade} | {res.elapsed_s:.2f}s"
            )

        console.print(f"[bold green]Parse complete.[/bold green] parsed={n_done}, skipped={n_skipped}, ocr_used_on={n_ocr_docs} docs.")


@app.command()
def extract(
    parser_engine: str = typer.Option("pymupdf_adaptive", help="Which parsed markdown set to extract from."),
    model: str = typer.Option(DEFAULT_MODEL, help="Basalt model ID."),
    base_url: str = typer.Option(DEFAULT_BASE_URL, help="Basalt API URL."),
    reasoning_effort: str = typer.Option("low", help="Reasoning effort: low, medium, high, or none."),
    limit: Optional[int] = typer.Option(None, help="Max docs to extract."),
    doc_ids: Optional[str] = typer.Option(None, help="Comma-separated specific doc_ids."),
    force: bool = typer.Option(False, help="Re-extract already completed docs."),
):
    """Run 3-pass KV-cached structured extraction via Basalt on all parsed documents."""
    out_dir = PIPELINE_DATA / "extracted" / model.replace("/", "__")
    out_dir.mkdir(parents=True, exist_ok=True)
    target_ids = set(x.strip() for x in doc_ids.split(",") if x.strip()) if doc_ids else None
    schema_version = "2026.4-local-basalt"
    effort = None if reasoning_effort.lower() == "none" else reasoning_effort

    with PipelineStore(DB_PATH) as store, BasaltClient(base_url=base_url, model=model) as client:
        docs = store.get_parsed_documents(parser_engine=parser_engine)
        if target_ids:
            docs = [d for d in docs if d["doc_id"] in target_ids]
        if limit:
            docs = docs[:limit]

        n_done = 0
        n_skip = 0
        n_err = 0
        with GpuMonitor() as gpu:
            for d in docs:
                doc_id = d["doc_id"]
                if not force and store.has_extraction(doc_id, model, schema_version):
                    n_skip += 1
                    continue

                md_text = Path(d["md_path"]).read_text(encoding="utf-8", errors="ignore")
                try:
                    ext = extract_document(
                        doc_id=doc_id,
                        markdown_text=md_text,
                        doc_hint=d,
                        client=client,
                        model=model,
                        reasoning_effort=effort,
                    )
                    out_path = out_dir / f"{doc_id}.json"
                    out_path.write_text(ext.model_dump_json(indent=2), encoding="utf-8")

                    q_tot = len(ext.quote_verification)
                    q_ver = sum(1 for q in ext.quote_verification if q.get("verified"))
                    n_pct_corr = sum(1 for c in ext.corridors.priority_corridors if c.pct_linked)
                    store.upsert_extraction(
                        {
                            "doc_id": doc_id,
                            "model_id": model,
                            "schema_version": schema_version,
                            "json_path": str(out_path),
                            "doc_type": ext.metadata.doc_type,
                            "publication_year": ext.metadata.publication_year,
                            "transport_authority": ext.metadata.transport_authority_name,
                            "mentions_pct": 1 if ext.pct_and_tools.mentions_pct else 0,
                            "pct_usage_depth": ext.pct_and_tools.pct_usage_depth,
                            "pct_in_prioritisation": (
                                1 if ext.pct_and_tools.pct_in_prioritisation else (0 if ext.pct_and_tools.pct_in_prioritisation is False else None)
                            ),
                            "n_tools": len(ext.pct_and_tools.other_tools_and_datasets),
                            "n_corridors": len(ext.corridors.priority_corridors),
                            "n_pct_corridors": n_pct_corr,
                            "quotes_verified": q_ver,
                            "quotes_total": q_tot,
                            "disagreement_flags_json": json.dumps(ext.disagreement_flags),
                            "elapsed_s": ext.telemetry["total_elapsed_s"],
                            "prompt_tokens": ext.telemetry["total_prompt_tokens"],
                            "cached_tokens": ext.telemetry["total_cached_tokens"],
                            "completion_tokens": ext.telemetry["total_completion_tokens"],
                        }
                    )
                    n_done += 1
                    console.print(
                        f"[{n_done}] {doc_id} | {ext.metadata.doc_type} | PCT={ext.pct_and_tools.mentions_pct}(d={ext.pct_and_tools.pct_usage_depth}) "
                        f"| tools={len(ext.pct_and_tools.other_tools_and_datasets)} | corr={len(ext.corridors.priority_corridors)}(pct={n_pct_corr}) "
                        f"| quotes={q_ver}/{q_tot} | cache={ext.telemetry['total_cached_tokens']:,}t | {ext.telemetry['total_elapsed_s']:.1f}s"
                    )
                except Exception as exc:
                    n_err += 1
                    console.print(f"[red]ERROR {doc_id}: {type(exc).__name__}: {exc}[/red]")

        console.print("[bold green]Extraction run summary:[/bold green]", {"done": n_done, "skipped": n_skip, "errors": n_err, "gpu": gpu.summary()})


@app.command()
def aggregate(
    model: str = typer.Option(DEFAULT_MODEL, help="Model ID to aggregate."),
):
    """Reconcile extracted documents to canonical English LTAs, join funding, and export CSV/JSON."""
    with PipelineStore(DB_PATH) as store:
        summary = run_aggregation(REPO_ROOT, store, model_id=model)
        console.print("[bold green]Aggregation complete:[/bold green]", summary)


@app.command()
def status():
    """Display pipeline database summary statistics."""
    if not DB_PATH.exists():
        console.print("[yellow]No pipeline DB yet. Run `lcwip ingest` first.[/yellow]")
        raise typer.Exit(0)
    with PipelineStore(DB_PATH) as store:
        t = Table(title="LCWIP Pipeline Status")
        t.add_column("Metric")
        t.add_column("Count", justify="right")
        for label, sql in [
            ("Total registered documents", "SELECT COUNT(*) FROM documents"),
            ("Valid unique documents", "SELECT COUNT(*) FROM documents WHERE is_valid_file = 1"),
            ("Legacy origin", "SELECT COUNT(*) FROM documents WHERE source_origin LIKE 'legacy%'"),
            ("Backfill origin", "SELECT COUNT(*) FROM documents WHERE source_origin = 'backfill'"),
            ("Parsed (pymupdf_adaptive)", "SELECT COUNT(*) FROM parses WHERE parser_engine='pymupdf_adaptive' AND error IS NULL"),
            ("Parsed with OCR pages > 0", "SELECT COUNT(*) FROM parses WHERE parser_engine='pymupdf_adaptive' AND ocr_pages > 0"),
            ("Extracted (Qwen4-35B-A3B)", "SELECT COUNT(*) FROM extractions WHERE model_id='Qwen/Qwen4-35B-A3B'"),
            ("PCT mentioned (extracted)", "SELECT COUNT(*) FROM extractions WHERE model_id='Qwen/Qwen4-35B-A3B' AND mentions_pct = 1"),
        ]:
            val = store.conn.execute(sql).fetchone()[0]
            t.add_row(label, str(val))
        console.print(t)


if __name__ == "__main__":
    app()
