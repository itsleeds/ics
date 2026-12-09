"""Adaptive PDF & HTML parser with per-page scan detection and pluggable local OCR engines.

Supports engines for both production extraction and controlled benchmarks:
  - 'pymupdf_adaptive' (default): PyMuPDF digital text + automatic Basalt VLM OCR on scanned/low-text pages
  - 'pymupdf4llm': PyMuPDF4LLM structural markdown (CPU)
  - 'pymupdf_rapidocr': PyMuPDF digital text + RapidOCR ONNX (CPU) on scanned pages
  - 'pymupdf_raw': PyMuPDF digital text only (CPU baseline)
  - 'pypdf': Legacy pypdf baseline (CPU)
  - 'pdfplumber': Table-aware pdfplumber baseline (CPU)
"""

from __future__ import annotations

import io
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional

import numpy as np
import pymupdf
from bs4 import BeautifulSoup
from PIL import Image

from .basalt_client import BasaltClient, DEFAULT_MODEL

ParserEngine = Literal[
    "pymupdf_adaptive",
    "pymupdf4llm",
    "pymupdf_rapidocr",
    "pymupdf_raw",
    "pypdf",
    "pdfplumber",
]

# Lazy singleton for RapidOCR so we don't re-init ONNX models on every page
_RAPID_OCR = None


def _get_rapid_ocr():
    global _RAPID_OCR
    if _RAPID_OCR is None:
        from rapidocr_onnxruntime import RapidOCR

        _RAPID_OCR = RapidOCR()
    return _RAPID_OCR


def sniff_file_kind(path: Path) -> str:
    """Determine true file type from magic bytes, NOT filename extension."""
    try:
        head = path.read_bytes()[:4096]
    except Exception:
        return "unreadable"
    if not head:
        return "empty"
    if head.lstrip()[:5] == b"%PDF-":
        return "pdf"
    if head[:4] == b"PK\x03\x04":
        return "zip_or_office"
    lower = head.lstrip()[:512].lower()
    if any(tok in lower for tok in (b"<!doctype html", b"<html", b"<head", b"<?xml", b"<body")):
        return "html"
    # Check if plain UTF-8 text
    try:
        head.decode("utf-8")
        return "text"
    except UnicodeDecodeError:
        return "binary_unknown"


def _cid_garbage_ratio(text: str) -> float:
    """Detect broken ToUnicode CMap fonts like (cid:123), Unicode PUA glyphs, or control-char garbage."""
    if not text:
        return 1.0
    cid_hits = len(re.findall(r"\(cid:\d+\)", text))
    if cid_hits >= 10:
        return min(1.0, (cid_hits * 8) / max(len(text), 1))
    # Detect Unicode Private Use Area (\uE000-\uF8FF), replacement char (\uFFFD), or non-printable ctrl chars
    bad_chars = sum(
        1
        for c in text
        if (ord(c) < 32 and c not in "\n\r\t")
        or (0xE000 <= ord(c) <= 0xF8FF)
        or ord(c) == 0xFFFD
    )
    return bad_chars / max(len(text), 1)


def _page_needs_ocr(page: pymupdf.Page, text: str, min_clean_chars: int = 120) -> bool:
    """Decide whether a single PDF page is scanned / image-only / garbled-font and needs OCR."""
    clean = re.sub(r"\s+", " ", text).strip()
    if _cid_garbage_ratio(clean) > 0.08:
        return True
    if len(clean) >= min_clean_chars:
        return False
    # Check if the page actually contains images or vector graphics worth OCRing
    images = page.get_images(full=False)
    if images:
        return True
    drawings = page.get_drawings()
    if len(drawings) > 25 and len(clean) < 60:
        return True
    return False


@dataclass
class ParseResult:
    doc_id: str
    source_path: str
    true_file_kind: str
    parser_engine: str
    markdown_text: str
    n_pages: int = 0
    digital_pages: int = 0
    ocr_pages: int = 0
    empty_pages: int = 0
    total_chars: int = 0
    chars_per_page: float = 0.0
    quality_grade: str = "unknown"  # high, medium, low, failed
    elapsed_s: float = 0.0
    ocr_page_numbers: list[int] = field(default_factory=list)
    ocr_telemetry: list[dict] = field(default_factory=list)
    error: Optional[str] = None


def parse_html_file(path: Path, doc_id: str) -> ParseResult:
    t0 = time.perf_counter()
    raw = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(raw, "lxml")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
        tag.decompose()
    lines = [ln.strip() for ln in soup.get_text("\n").splitlines() if ln.strip()]
    body = "\n".join(lines)
    md = f"<!-- PAGE 1 -->\n{body}\n"
    dt = time.perf_counter() - t0
    grade = "high" if len(body) >= 1000 else ("medium" if len(body) >= 250 else "low")
    return ParseResult(
        doc_id=doc_id,
        source_path=str(path),
        true_file_kind="html",
        parser_engine="beautifulsoup_lxml",
        markdown_text=md,
        n_pages=1,
        digital_pages=1,
        ocr_pages=0,
        total_chars=len(body),
        chars_per_page=float(len(body)),
        quality_grade=grade,
        elapsed_s=round(dt, 3),
    )


def _rapidocr_page(page: pymupdf.Page, dpi: int = 180) -> str:
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    ocr = _get_rapid_ocr()
    res, _elapse = ocr(np.array(img))
    if not res:
        return ""
    return "\n".join(item[1] for item in res if item and len(item) >= 2)


def parse_document(
    path: Path,
    doc_id: str,
    *,
    engine: ParserEngine = "pymupdf_adaptive",
    basalt_client: Optional[BasaltClient] = None,
    vlm_model: str = DEFAULT_MODEL,
    max_ocr_pages: int = 80,
    ocr_dpi: int = 150,
    min_clean_chars: int = 120,
) -> ParseResult:
    """Parse any PDF or HTML document into page-anchored Markdown (`<!-- PAGE N -->`)."""
    t0 = time.perf_counter()
    kind = sniff_file_kind(path)

    if kind == "html":
        res = parse_html_file(path, doc_id)
        if path.suffix.lower() == ".pdf":
            res.quality_grade = "failed_html_saved_as_pdf"
            res.error = "File has .pdf extension but contains HTML (likely 404/bot/redirect page)."
        return res

    if kind == "text":
        txt = path.read_text(encoding="utf-8", errors="ignore")
        return ParseResult(
            doc_id=doc_id,
            source_path=str(path),
            true_file_kind="text",
            parser_engine="plaintext",
            markdown_text=f"<!-- PAGE 1 -->\n{txt}\n",
            n_pages=1,
            digital_pages=1,
            total_chars=len(txt),
            chars_per_page=float(len(txt)),
            quality_grade="high" if len(txt) > 500 else "low",
            elapsed_s=round(time.perf_counter() - t0, 3),
        )

    if kind != "pdf":
        return ParseResult(
            doc_id=doc_id,
            source_path=str(path),
            true_file_kind=kind,
            parser_engine=engine,
            markdown_text="",
            quality_grade="failed",
            elapsed_s=round(time.perf_counter() - t0, 3),
            error=f"Unsupported or corrupt file magic: {kind}",
        )

    # --- PDF Engines ---
    try:
        if engine == "pypdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            parts = []
            digital = 0
            empty = 0
            for idx, pg in enumerate(reader.pages, start=1):
                txt = (pg.extract_text() or "").strip()
                if len(txt) >= 30:
                    digital += 1
                else:
                    empty += 1
                parts.append(f"<!-- PAGE {idx} -->\n{txt}")
            md = "\n\n".join(parts)
            n = len(reader.pages)
            tot = sum(len(p) for p in parts)
            cpp = tot / max(n, 1)
            return ParseResult(
                doc_id=doc_id,
                source_path=str(path),
                true_file_kind="pdf",
                parser_engine="pypdf",
                markdown_text=md,
                n_pages=n,
                digital_pages=digital,
                empty_pages=empty,
                total_chars=tot,
                chars_per_page=round(cpp, 1),
                quality_grade="high" if cpp >= 400 else ("medium" if cpp >= 120 else "low"),
                elapsed_s=round(time.perf_counter() - t0, 3),
            )

        if engine == "pdfplumber":
            import pdfplumber

            parts = []
            digital = 0
            empty = 0
            with pdfplumber.open(str(path)) as pdf:
                n = len(pdf.pages)
                for idx, pg in enumerate(pdf.pages, start=1):
                    txt = (pg.extract_text() or "").strip()
                    tables = pg.extract_tables() or []
                    tbl_md = []
                    for tbl in tables:
                        rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in tbl if r]
                        if rows:
                            header = "| " + " | ".join(rows[0]) + " |"
                            sep = "| " + " | ".join(["---"] * len(rows[0])) + " |"
                            body_rows = ["| " + " | ".join(r) + " |" for r in rows[1:]]
                            tbl_md.append("\n".join([header, sep] + body_rows))
                    combined = txt + ("\n\n" + "\n\n".join(tbl_md) if tbl_md else "")
                    if len(combined.strip()) >= 30:
                        digital += 1
                    else:
                        empty += 1
                    parts.append(f"<!-- PAGE {idx} -->\n{combined.strip()}")
            md = "\n\n".join(parts)
            tot = len(md)
            cpp = tot / max(n, 1)
            return ParseResult(
                doc_id=doc_id,
                source_path=str(path),
                true_file_kind="pdf",
                parser_engine="pdfplumber",
                markdown_text=md,
                n_pages=n,
                digital_pages=digital,
                empty_pages=empty,
                total_chars=tot,
                chars_per_page=round(cpp, 1),
                quality_grade="high" if cpp >= 400 else ("medium" if cpp >= 120 else "low"),
                elapsed_s=round(time.perf_counter() - t0, 3),
            )

        if engine == "pymupdf4llm":
            import pymupdf4llm

            doc = pymupdf.open(str(path))
            n = len(doc)
            doc.close()
            chunks = pymupdf4llm.to_markdown(str(path), page_chunks=True)
            parts = []
            digital = 0
            empty = 0
            for idx, ch in enumerate(chunks, start=1):
                txt = (ch.get("text") or "").strip() if isinstance(ch, dict) else str(ch).strip()
                if len(txt) >= 30:
                    digital += 1
                else:
                    empty += 1
                parts.append(f"<!-- PAGE {idx} -->\n{txt}")
            md = "\n\n".join(parts)
            tot = len(md)
            cpp = tot / max(n, 1)
            return ParseResult(
                doc_id=doc_id,
                source_path=str(path),
                true_file_kind="pdf",
                parser_engine="pymupdf4llm",
                markdown_text=md,
                n_pages=n,
                digital_pages=digital,
                empty_pages=empty,
                total_chars=tot,
                chars_per_page=round(cpp, 1),
                quality_grade="high" if cpp >= 400 else ("medium" if cpp >= 120 else "low"),
                elapsed_s=round(time.perf_counter() - t0, 3),
            )

        # PyMuPDF raw / rapidocr / adaptive VLM OCR
        doc = pymupdf.open(str(path))
        n = len(doc)
        parts: list[str] = []
        digital = 0
        ocr_count = 0
        empty = 0
        ocr_pages: list[int] = []
        ocr_telem: list[dict] = []

        # Pre-scan document to distinguish truly scanned/garbled PDFs from mostly digital PDFs
        page_texts: list[str] = [doc[i].get_text("text", sort=False).strip() for i in range(n)]
        ocr_flags: list[bool] = [
            _page_needs_ocr(doc[i], page_texts[i], min_clean_chars=min_clean_chars)
            for i in range(n)
        ]
        n_flagged = sum(ocr_flags)
        is_scanned_or_garbled_doc = (n_flagged / max(n, 1)) >= 0.30 or (
            sum(len(t) for t in page_texts) / max(n, 1) < 150
        )
        # Allocate generous VLM OCR budget (up to max_ocr_pages, e.g. 60) to genuinely scanned/garbled docs,
        # and fast RapidOCR on occasional sparse map/photo divider pages inside predominantly digital PDFs!
        effective_vlm_cap = max_ocr_pages if is_scanned_or_garbled_doc else min(4, max_ocr_pages)

        for idx in range(n):
            page = doc[idx]
            pnum = idx + 1
            raw_txt = page_texts[idx]

            needs_ocr = (
                engine in ("pymupdf_adaptive", "pymupdf_rapidocr")
                and ocr_flags[idx]
                and ocr_count < max_ocr_pages
            )

            if needs_ocr:
                ocr_txt = ""
                use_vlm = (
                    engine == "pymupdf_adaptive"
                    and basalt_client is not None
                    and ocr_count < effective_vlm_cap
                )
                if use_vlm:
                    pix = page.get_pixmap(dpi=ocr_dpi)
                    png_bytes = pix.tobytes("png")
                    try:
                        ocr_txt, telem = basalt_client.ocr_page_image(
                            png_bytes, page_num=pnum, model=vlm_model
                        )
                        ocr_telem.append(telem)
                    except Exception as vlm_err:
                        ocr_txt = _rapidocr_page(page, dpi=ocr_dpi)
                        ocr_telem.append({"page": pnum, "fallback": "rapidocr", "error": str(vlm_err)})
                else:
                    t_ocr = time.perf_counter()
                    ocr_txt = _rapidocr_page(page, dpi=ocr_dpi)
                    ocr_telem.append({"page": pnum, "engine": "rapidocr", "elapsed_s": round(time.perf_counter() - t_ocr, 3)})

                merged = ocr_txt.strip()
                if raw_txt and _cid_garbage_ratio(raw_txt) <= 0.25 and len(raw_txt) > 30:
                    merged = f"{raw_txt}\n\n[OCR]\n{merged}" if merged else raw_txt
                if merged:
                    ocr_count += 1
                    ocr_pages.append(pnum)
                else:
                    empty += 1
                parts.append(f"<!-- PAGE {pnum} -->\n{merged}")
            else:
                if len(raw_txt) >= 30:
                    digital += 1
                else:
                    empty += 1
                parts.append(f"<!-- PAGE {pnum} -->\n{raw_txt}")

        doc.close()
        md = "\n\n".join(parts)
        tot = len(md)
        cpp = tot / max(n, 1)
        grade = "high" if cpp >= 400 else ("medium" if cpp >= 120 else "low")
        return ParseResult(
            doc_id=doc_id,
            source_path=str(path),
            true_file_kind="pdf",
            parser_engine=engine,
            markdown_text=md,
            n_pages=n,
            digital_pages=digital,
            ocr_pages=ocr_count,
            empty_pages=empty,
            total_chars=tot,
            chars_per_page=round(cpp, 1),
            quality_grade=grade,
            elapsed_s=round(time.perf_counter() - t0, 3),
            ocr_page_numbers=ocr_pages,
            ocr_telemetry=ocr_telem,
        )

    except Exception as exc:
        return ParseResult(
            doc_id=doc_id,
            source_path=str(path),
            true_file_kind=kind,
            parser_engine=engine,
            markdown_text="",
            quality_grade="failed",
            elapsed_s=round(time.perf_counter() - t0, 3),
            error=f"{type(exc).__name__}: {exc}",
        )
