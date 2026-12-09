# Refactored Local-GPU LCWIP Pipeline (`lcwip_pipeline`)

First-principles, 100% local, reproducible pipeline for English Local Cycling and Walking Infrastructure Plan (LCWIP) ingestion, adaptive local GPU Vision OCR, 3-pass structured extraction via Basalt (`Qwen/Qwen4-35B-A3B` on an NVIDIA GeForce RTX 5060 Ti 16 GB), benchmarking, and 78-LTA impact aggregation.

## Architecture

```
pipeline/
├── pyproject.toml                  # uv/pip installable package (Python 3.11+)
├── src/lcwip_pipeline/
│   ├── schemas.py                  # Strict Pydantic v2 3-pass schemas (metadata, PCT+tools, corridors)
│   ├── basalt_client.py            # OpenAI-compatible Basalt client (strict JSON schema + Vision OCR)
│   ├── ingest.py                   # SHA-256 dedup, magic-byte validation, resilient backfill downloader
│   ├── parse.py                    # Multi-column PyMuPDF (sort=False) + PUA/scan detector + hybrid VLM/RapidOCR
│   ├── signals.py                  # Transparent 40+ tool deterministic scanner & verbatim quote verifier
│   ├── extract.py                  # 3-pass structured extractor (no regex skipping!) + disagreement flagging
│   ├── store.py                    # Resumable SQLite provenance store (lcwip.db)
│   ├── aggregate.py                # 78 canonical English LTA reconciliation + ATF/multi-year funding join
│   ├── telemetry.py                # NVML GPU VRAM, utilization, power (W), and energy (Wh) sampler
│   ├── figures.py                  # 300-DPI publication figure generator (images/paper_2026/)
│   └── cli.py                      # Typer CLI (`lcwip ingest|parse|extract|aggregate|status`)
├── benchmarks/
│   ├── bench_ocr.py                # Benchmark A: 6 PDF/OCR engines on 8 stratified LCWIPs
│   ├── bench_llm.py                # Benchmark B: regex vs Qwen4-35B-A3B NVFP4 vs Q8 on 10 gold docs
│   └── gold_standard.json          # Hand-verified 10-document evaluation set
├── data/
│   ├── backfill_urls.json          # 75 verified backfill URLs across 29 English LTAs
│   ├── verified_built_schemes.csv  # 25 audited PCT-prioritised corridors (18 verified post-2020 builds)
│   └── exports/                    # Analysis-ready CSV/JSON tables (documents, 78 LTAs, tools, corridors, limitations)
└── tests/
    └── test_pipeline.py            # Unit tests (magic bytes, signals, quote verification, windowing, store)
```

## Quick Start

```bash
cd pipeline
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[dev]" matplotlib seaborn geopandas

# Run unit tests
.venv/bin/pytest -v

# 1. Index legacy corpus + download verified backfill PDFs
.venv/bin/lcwip ingest --include-backfill

# 2. Adaptive PDF/HTML parsing + local RTX 5060 Ti Vision OCR on scanned/garbled pages
.venv/bin/lcwip parse --engine pymupdf_adaptive --max-ocr-pages 60

# 3. 3-pass structured extraction on ALL valid documents (zero regex skipping)
.venv/bin/lcwip extract --model Qwen/Qwen4-35B-A3B --reasoning-effort low

# 4. Canonical 78-LTA aggregation, tool ecosystem & corridor exports
.venv/bin/lcwip aggregate --model Qwen/Qwen4-35B-A3B

# 5. Reproduce Benchmarks A & B and generate all 5 publication figures
.venv/bin/python benchmarks/bench_ocr.py
.venv/bin/python benchmarks/bench_llm.py
.venv/bin/python -m lcwip_pipeline.figures
```

## Key First-Principles Improvements over Legacy `scripts/`

1. **Content-addressed provenance (`doc_id` + SHA-256):** Eliminates mutable integer-index cross-contamination (33 corrupted records in legacy `results.json`).
2. **Magic-byte validation (`%PDF-`):** Catches HTML 404/WAF pages saved with `.pdf` extensions and deduplicates 15 byte-identical files.
3. **Multi-column reading order (`sort=False`) + PUA/scan Vision OCR:** Fixes column-shredding and rescues zero-text scanned PDFs (Portsmouth 58p, Isles of Scilly 39p) and custom-glyph font-garbled PDFs (Brentwood 45p).
4. **Zero regex skipping:** Runs structured extraction on every valid document, capturing 2,063 distinct tool/dataset mentions, 618 practitioner-noted PCT limitations, and 2,551 named corridors (953 PCT-linked).
5. **131K-context + signal-anchored windowing:** Eliminates 200k/120k-char truncation false negatives (e.g., West of England LCWIP `0119` at char 224,678).
6. **78 canonical English LTAs:** Fixes the 4 missing East Midlands/Lincolnshire LTAs omitted from `transport_authorities_2026.geojson` and splits pre-2023 Cumbria LCWIPs cleanly across Cumberland and Westmorland & Furness.
7. **Automated verbatim quote grounding:** Achieves **98.6%** verified quote fidelity across 273 extracted documents for **~£0.13** in local electricity.
