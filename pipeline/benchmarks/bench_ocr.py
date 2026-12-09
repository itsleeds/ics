"""Controlled Benchmark A: PDF & Local OCR Engines on RTX 5060 Ti + 32-Core CPU.

Compares 6 parsing/OCR engines across a stratified suite of real English LCWIP PDFs
(clean digital, large multi-table, map-heavy, and scanned/image-only PDFs):
  1. pypdf (legacy baseline)
  2. pdfplumber (table-aware CPU)
  3. pymupdf_raw (PyMuPDF CPU text layer)
  4. pymupdf4llm (PyMuPDF4LLM structural markdown)
  5. pymupdf_rapidocr (PyMuPDF + RapidOCR ONNX CPU)
  6. pymupdf_adaptive (PyMuPDF + Basalt Qwen4-35B-A3B NVFP4 Vision OCR on RTX 5060 Ti)

Outputs:
  - pipeline/benchmarks/ocr_benchmark_results.json
  - pipeline/benchmarks/ocr_benchmark_summary.csv
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pymupdf

from lcwip_pipeline.basalt_client import BasaltClient, DEFAULT_BASE_URL, DEFAULT_MODEL
from lcwip_pipeline.parse import ParserEngine, parse_document, _page_needs_ocr
from lcwip_pipeline.signals import scan_document_signals
from lcwip_pipeline.store import PipelineStore
from lcwip_pipeline.telemetry import GpuMonitor

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / "pipeline" / "data" / "lcwip.db"
OUT_DIR = REPO_ROOT / "pipeline" / "benchmarks"

ENGINES: list[ParserEngine] = [
    "pypdf",
    "pdfplumber",
    "pymupdf_raw",
    "pymupdf4llm",
    "pymupdf_rapidocr",
    "pymupdf_adaptive",
]


def select_stratified_pdfs(store: PipelineStore) -> list[dict]:
    """Automatically select a balanced 8-PDF benchmark suite from the real corpus."""
    docs = [d for d in store.get_valid_documents() if d["true_file_kind"] == "pdf"]
    scanned_candidates = []
    mixed_candidates = []
    clean_small = []
    clean_large = []

    for d in docs:
        p = Path(d["raw_path"])
        try:
            pdf = pymupdf.open(str(p))
            n = len(pdf)
            if n == 0 or n > 160:
                pdf.close()
                continue
            needs = 0
            tot_chars = 0
            sample_n = min(n, 25)
            for i in range(sample_n):
                txt = pdf[i].get_text("text")
                tot_chars += len(txt)
                if _page_needs_ocr(pdf[i], txt):
                    needs += 1
            pdf.close()
            ocr_frac = needs / max(sample_n, 1)
            cpp = tot_chars / max(sample_n, 1)
            info = {
                "doc_id": d["doc_id"],
                "raw_path": d["raw_path"],
                "title": d["title_hint"] or p.stem,
                "n_pages": n,
                "sample_ocr_frac": round(ocr_frac, 2),
                "sample_cpp": round(cpp, 1),
            }
            if ocr_frac >= 0.5:
                scanned_candidates.append({**info, "stratum": "scanned_or_image_heavy"})
            elif ocr_frac >= 0.12:
                mixed_candidates.append({**info, "stratum": "mixed_maps_and_text"})
            elif n <= 55:
                clean_small.append({**info, "stratum": "digital_medium"})
            else:
                clean_large.append({**info, "stratum": "digital_large"})
        except Exception:
            continue

    scanned_candidates.sort(key=lambda x: (x["n_pages"] > 35, -x["sample_ocr_frac"], x["n_pages"]))
    mixed_candidates.sort(key=lambda x: (x["n_pages"] > 60, -x["sample_ocr_frac"]))
    clean_small.sort(key=lambda x: abs(x["n_pages"] - 30))
    clean_large.sort(key=lambda x: abs(x["n_pages"] - 95))

    suite = (
        scanned_candidates[:3]
        + mixed_candidates[:2]
        + clean_small[:2]
        + clean_large[:1]
    )
    return suite


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with PipelineStore(DB_PATH) as store, BasaltClient(base_url=DEFAULT_BASE_URL, model=DEFAULT_MODEL) as client:
        suite = select_stratified_pdfs(store)
        print(f"Selected {len(suite)} stratified PDFs for OCR/PDF benchmark:")
        for s in suite:
            print(" ", s)

        rows = []
        for item in suite:
            doc_id = item["doc_id"]
            raw_path = Path(item["raw_path"])
            for eng in ENGINES:
                with GpuMonitor() as gpu:
                    res = parse_document(
                        raw_path,
                        doc_id,
                        engine=eng,
                        basalt_client=client if eng == "pymupdf_adaptive" else None,
                        vlm_model=DEFAULT_MODEL,
                        max_ocr_pages=25,
                    )
                gsum = gpu.summary()
                sig = scan_document_signals(res.markdown_text) if res.markdown_text else {}
                pct_hits = sig.get("explicit_pct_total", 0)
                n_tools_hit = len(sig.get("tool_counts", {}))
                pages_per_s = round(res.n_pages / max(res.elapsed_s, 1e-6), 2)
                row = {
                    "doc_id": doc_id,
                    "stratum": item["stratum"],
                    "title": item["title"][:60],
                    "n_pages": res.n_pages,
                    "engine": eng,
                    "elapsed_s": res.elapsed_s,
                    "pages_per_s": pages_per_s,
                    "digital_pages": res.digital_pages,
                    "ocr_pages": res.ocr_pages,
                    "empty_pages": res.empty_pages,
                    "total_chars": res.total_chars,
                    "chars_per_page": res.chars_per_page,
                    "pct_regex_hits": pct_hits,
                    "distinct_tools_regex": n_tools_hit,
                    "quality_grade": res.quality_grade,
                    "peak_vram_mib": gsum.get("peak_vram_mib"),
                    "mean_power_w": gsum.get("mean_power_w"),
                    "energy_wh": gsum.get("energy_wh"),
                    "error": res.error,
                }
                rows.append(row)
                print(
                    f"  [{doc_id} | {item['stratum']:22s}] {eng:18s} | {res.elapsed_s:6.2f}s "
                    f"({pages_per_s:6.1f} p/s) | chars={res.total_chars:7,d} | ocr={res.ocr_pages:2d} "
                    f"| pct_hits={pct_hits:2d} | tools={n_tools_hit:2d} | P={gsum.get('mean_power_w')}W"
                )

        df = pd.DataFrame(rows)
        df.to_csv(OUT_DIR / "ocr_benchmark_detailed.csv", index=False)

        agg = (
            df.groupby("engine", as_index=False)
            .agg(
                docs=("doc_id", "count"),
                total_pages=("n_pages", "sum"),
                total_elapsed_s=("elapsed_s", "sum"),
                mean_pages_per_s=("pages_per_s", "mean"),
                total_chars=("total_chars", "sum"),
                total_ocr_pages=("ocr_pages", "sum"),
                total_pct_hits=("pct_regex_hits", "sum"),
                mean_tools_detected=("distinct_tools_regex", "mean"),
                total_energy_wh=("energy_wh", "sum"),
                mean_power_w=("mean_power_w", "mean"),
            )
            .sort_values("total_elapsed_s")
        )
        agg.to_csv(OUT_DIR / "ocr_benchmark_summary.csv", index=False)
        (OUT_DIR / "ocr_benchmark_results.json").write_text(
            json.dumps({"suite": suite, "detailed": rows, "summary": agg.to_dict(orient="records")}, indent=2),
            encoding="utf-8",
        )
        print("\n=== SUMMARY BY ENGINE ===")
        print(agg.to_string(index=False))


if __name__ == "__main__":
    main()
