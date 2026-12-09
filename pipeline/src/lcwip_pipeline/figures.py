"""Generate publication-ready 300-DPI PNG figures from verified refactored pipeline & benchmark outputs."""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 300,
    }
)


def make_fig1_benchmarks(bench_dir: Path, out_path: Path) -> None:
    ocr_path = bench_dir / "ocr_benchmark_summary.csv"
    llm_path = bench_dir / "llm_benchmark_summary.csv"
    if not (ocr_path.exists() and llm_path.exists()):
        return

    ocr = pd.read_csv(ocr_path)
    llm = pd.read_csv(llm_path)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2))

    # Panel A: OCR / PDF Benchmark (PCT hits & Tools vs elapsed time)
    label_map = {
        "pymupdf_raw": "PyMuPDF\n(text only)",
        "pypdf": "pypdf\n(legacy)",
        "pdfplumber": "pdfplumber\n(CPU)",
        "pymupdf4llm": "pymupdf4llm\n(layout)",
        "pymupdf_rapidocr": "PyMuPDF +\nRapidOCR\n(CPU)",
        "pymupdf_adaptive": "PyMuPDF +\nBasalt VLM\n(GPU)",
    }
    order = ["pymupdf_raw", "pypdf", "pdfplumber", "pymupdf4llm", "pymupdf_rapidocr", "pymupdf_adaptive"]
    ocr = ocr.set_index("engine").reindex([e for e in order if e in ocr["engine"].values]).reset_index()
    colors_a = ["#94a3b8", "#94a3b8", "#64748b", "#cbd5e1", "#38bdf8", "#0284c7"]
    x = np.arange(len(ocr))
    bars = ax1.bar(x, ocr["total_pct_hits"], color=colors_a[: len(ocr)], edgecolor="#0f172a", linewidth=0.7)
    ax1.set_xticks(x)
    ax1.set_xticklabels([label_map.get(e, e) for e in ocr["engine"]], fontsize=8.5)
    ax1.set_ylabel("Total PCT Mentions Recovered (8 Stratified PDFs)")
    ax1.set_title("A. PDF & Local OCR Recall on Stratified LCWIP Suite")
    ax1.set_ylim(0, max(ocr["total_pct_hits"]) * 1.25)
    for b, row in zip(bars, ocr.itertuples()):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 0.8,
            f"{int(row.total_pct_hits)} hits\n({row.total_elapsed_s:.1f}s)",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    # Panel B: LLM Benchmark (NVFP4 vs Q8 vs Regex)
    metrics = ["pct_f1", "doc_type_accuracy", "prio_accuracy", "scenarios_mean_f1", "quote_verified_mean"]
    m_labels = ["PCT\nF1", "Doc Type\nAcc.", "Prioritisation\nAcc.", "Scenario\nF1", "Quote\nVerified"]
    x2 = np.arange(len(metrics))
    w = 0.25
    palette = ["#94a3b8", "#0ea5e9", "#1e3a8a"]
    for i, row in enumerate(llm.itertuples()):
        vals = [getattr(row, m) for m in metrics]
        short_lbl = f"{row.config} ({row.mean_s_per_doc:.1f}s/doc, £{row.est_cost_gbp_per_250_docs:.2f}/250)"
        ax2.bar(x2 + (i - 1) * w, vals, width=w, label=short_lbl, color=palette[i % len(palette)], edgecolor="#0f172a", linewidth=0.6)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(m_labels, fontsize=8.5)
    ax2.set_ylim(0, 1.18)
    ax2.set_ylabel("Score (0.0 – 1.0)")
    ax2.set_title("B. Local LLM Extraction Accuracy on RTX 5060 Ti (10 Gold Docs)")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=1, fontsize=8.5, frameon=False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig2_england_map(repo_root: Path, exports_dir: Path, out_path: Path) -> None:
    gj_path = repo_root / "data" / "transport_authorities_2026.geojson"
    lta_path = exports_dir / "lta_summary.csv"
    if not (gj_path.exists() and lta_path.exists()):
        return

    gdf = gpd.read_file(gj_path)
    lta = pd.read_csv(lta_path)
    merged = gdf.merge(lta, left_on="name", right_on="lta_name", how="left")

    def depth_cat(row):
        if pd.isna(row.get("max_pct_depth")):
            return "No LCWIP assessed"
        d = int(row["max_pct_depth"])
        return {
            0: "0 - No PCT mention",
            1: "1 - Passing mention",
            2: "2 - Contextual evidence",
            3: "3 - Network design & mapping",
            4: "4 - Core prioritisation / BCR",
        }.get(d, "No LCWIP assessed")

    merged["depth_label"] = merged.apply(depth_cat, axis=1)
    color_map = {
        "No LCWIP assessed": "#e2e8f0",
        "0 - No PCT mention": "#fca5a5",
        "1 - Passing mention": "#fde68a",
        "2 - Contextual evidence": "#93c5fd",
        "3 - Network design & mapping": "#2563eb",
        "4 - Core prioritisation / BCR": "#1e3a8a",
    }
    merged["plot_color"] = merged["depth_label"].map(color_map)

    fig, ax = plt.subplots(figsize=(8.2, 9.2))
    merged.plot(ax=ax, color=merged["plot_color"], edgecolor="#334155", linewidth=0.45)

    # Overlay verified post-2020 built schemes if available
    built_path = repo_root / "pipeline" / "data" / "verified_built_schemes.csv"
    if built_path.exists():
        bdf = pd.read_csv(built_path)
        bdf = bdf[bdf["status"] == "VERIFIED_BUILT"]
        lats, lons = [], []
        for _, r in bdf.iterrows():
            val = str(r.get("approx_lat_lon") or "").split(" to ")[0].strip()
            if "," in val:
                try:
                    p = [float(x.strip()) for x in val.split(",")[:2]]
                    lats.append(p[0])
                    lons.append(p[1])
                except Exception:
                    pass
        if lats:
            pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(lons, lats), crs="EPSG:4326").to_crs(merged.crs)
            pts.plot(ax=ax, color="#f97316", edgecolor="white", markersize=46, marker="*", zorder=5)

    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    handles = [Patch(facecolor=c, edgecolor="#334155", label=k) for k, c in color_map.items()]
    handles.append(
        Line2D([0], [0], marker="*", color="w", markerfacecolor="#f97316", markeredgecolor="#0f172a", markersize=11, label="Verified post-2020 built scheme")
    )
    ax.legend(handles=handles, loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.5, title="Max PCT Depth (LTA)")
    ax.set_title("Propensity to Cycle Tool (PCT) Adoption Depth Across English LTAs\n(Refactored 2026 Local-GPU Pipeline + Verified Built Schemes)")
    ax.set_axis_off()
    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig3_tool_ecosystem(exports_dir: Path, out_path: Path) -> None:
    tpath = exports_dir / "tools_ecosystem.csv"
    if not tpath.exists():
        return
    tdf = pd.read_csv(tpath).head(20).iloc[::-1]
    if tdf.empty:
        return

    cat_colors = {
        "open_active_travel_tool": "#0284c7",
        "dft_or_ate_official_tool": "#0f766e",
        "design_or_audit_tool": "#7c3aed",
        "crowdsourced_or_sensor_data": "#ea580c",
        "gis_or_spatial_network": "#2563eb",
        "census_or_national_dataset": "#475569",
        "commercial_transport_model": "#dc2626",
        "consultancy_bespoke_tool": "#d97706",
        "other": "#94a3b8",
    }
    colors = [cat_colors.get(c, "#94a3b8") for c in tdf["category"]]

    fig, ax = plt.subplots(figsize=(10.5, 6.8))
    bars = ax.barh(tdf["tool_canonical"], tdf["n_ltas"], color=colors, edgecolor="#0f172a", linewidth=0.5)
    for b, row in zip(bars, tdf.itertuples()):
        ax.text(b.get_width() + 0.6, b.get_y() + b.get_height() / 2, f"{int(row.n_ltas)} LTAs ({int(row.n_docs)} docs)", va="center", fontsize=8.5)
    ax.set_xlabel("Number of Distinct English Local Transport Authorities (LTAs)")
    ax.set_title("Top 20 Planning Tools & Datasets Co-Occurring in English LCWIPs (Excluding PCT)")
    ax.set_xlim(0, max(tdf["n_ltas"]) * 1.28)
    ax.grid(axis="x", linestyle="--", alpha=0.35)

    from matplotlib.patches import Patch

    cat_labels = {
        "open_active_travel_tool": "Open Active Travel Tool",
        "dft_or_ate_official_tool": "DfT / ATE Official Tool",
        "design_or_audit_tool": "Design / Audit Tool",
        "crowdsourced_or_sensor_data": "Crowdsourced / Sensor Data",
        "gis_or_spatial_network": "GIS / Spatial Network",
        "census_or_national_dataset": "Census / National Dataset",
        "commercial_transport_model": "Commercial Transport Model",
        "consultancy_bespoke_tool": "Consultancy Bespoke Tool",
        "other": "Other",
    }
    seen_cats = list(dict.fromkeys(tdf["category"]))
    handles = [Patch(facecolor=cat_colors.get(c, "#94a3b8"), label=cat_labels.get(c, c)) for c in seen_cats]
    ax.legend(handles=handles, loc="lower right", fontsize=8, frameon=True, facecolor="white")
    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig4_depth_and_funding(exports_dir: Path, out_path: Path) -> None:
    lta_path = exports_dir / "lta_summary.csv"
    if not lta_path.exists():
        return
    lta = pd.read_csv(lta_path)
    assessed = lta[lta["n_docs_total"] > 0].copy()
    if assessed.empty:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    # Panel A: Depth distribution across assessed LTAs
    counts = assessed["max_pct_depth"].fillna(-1).astype(int).value_counts().reindex([0, 1, 2, 3, 4], fill_value=0)
    labels = ["0\nNone", "1\nPassing", "2\nContextual", "3\nNetwork\nDesign", "4\nCore\nPrioritisation"]
    colors = ["#fca5a5", "#fde68a", "#93c5fd", "#2563eb", "#1e3a8a"]
    bars = ax1.bar(labels, counts.values, color=colors, edgecolor="#0f172a", linewidth=0.7)
    for b in bars:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{int(b.get_height())}", ha="center", va="bottom", fontweight="bold")
    ax1.set_ylabel("Number of English LTAs")
    ax1.set_title(f"A. Maximum PCT Usage Depth Across Assessed LTAs (n = {len(assessed)}/78)")
    ax1.set_ylim(0, max(counts.values) * 1.2)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel B: Funding by PCT Depth group (Historical ATF + Future 2026-2030)
    assessed["depth_grp"] = assessed["max_pct_depth"].apply(
        lambda d: "No PCT / Passing\n(0–1)" if pd.isna(d) or d <= 1 else ("Contextual\n(2)" if d == 2 else ("Network Design\n(3)" if d == 3 else "Core Prioritisation\n(4)"))
    )
    grp_order = ["No PCT / Passing\n(0–1)", "Contextual\n(2)", "Network Design\n(3)", "Core Prioritisation\n(4)"]
    fagg = (
        assessed.groupby("depth_grp", as_index=False)
        .agg(
            n=("lta_name", "count"),
            hist_m=("atf_historical_total", lambda s: s.fillna(0).mean() / 1e6),
            fut_m=("total_over_4yr", lambda s: s.fillna(0).mean() / 1e6),
        )
        .set_index("depth_grp")
        .reindex(grp_order)
        .reset_index()
    )
    x = np.arange(len(fagg))
    w = 0.35
    ax2.bar(x - w / 2, fagg["hist_m"].fillna(0), width=w, label="Historical ATF (2020–25)", color="#0284c7", edgecolor="#0f172a", linewidth=0.6)
    ax2.bar(x + w / 2, fagg["fut_m"].fillna(0), width=w, label="Multi-Year Settlement (2026–30)", color="#0f766e", edgecolor="#0f172a", linewidth=0.6)
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{r.depth_grp}\n(n={int(r.n) if pd.notna(r.n) else 0})" for r in fagg.itertuples()], fontsize=8.5)
    ax2.set_ylabel("Mean Allocation per LTA (£ Millions)")
    ax2.set_title("B. Mean Active Travel Capital Allocations by PCT Depth")
    ax2.legend(frameon=False, fontsize=8.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig5_postbuild(repo_root: Path, out_path: Path) -> None:
    bpath = repo_root / "pipeline" / "data" / "verified_built_schemes.csv"
    if not bpath.exists():
        return
    df = pd.read_csv(bpath)
    built = df[df["status"] == "VERIFIED_BUILT"].copy()
    if built.empty:
        return

    built["cost_m"] = pd.to_numeric(built["cost_gbp"], errors="coerce").fillna(0) / 1e6
    built["len_km"] = pd.to_numeric(built["length_km"], errors="coerce").fillna(0)
    # Collapse parenthetical constituent councils to parent LTA for clean visual labels
    built["lta_short"] = (
        built["lta_name"]
        .astype(str)
        .str.replace(r"\s*\(.*?\)", "", regex=True)
        .str.replace("Combined Authority", "CA", regex=False)
        .str.replace("County Council", "", regex=False)
        .str.replace("City Council", "", regex=False)
        .str.replace("Borough Council", "", regex=False)
        .str.replace("Council", "", regex=False)
        .str.replace("D2N2 Partners", "East Midlands / D2N2", regex=False)
        .str.strip()
    )
    by_lta = (
        built.groupby("lta_short", as_index=False)
        .agg(n_schemes=("scheme_id", "count"), total_km=("len_km", "sum"), total_cost_m=("cost_m", "sum"))
        .sort_values("total_cost_m", ascending=True)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))
    b1 = ax1.barh(by_lta["lta_short"], by_lta["total_cost_m"], color="#0284c7", edgecolor="#0f172a", linewidth=0.6)
    for b, row in zip(b1, by_lta.itertuples()):
        s_word = "scheme" if int(row.n_schemes) == 1 else "schemes"
        lbl = f"cost n/a ({int(row.n_schemes)} {s_word})" if row.total_cost_m < 0.05 else f"£{row.total_cost_m:.1f}m ({int(row.n_schemes)} {s_word})"
        ax1.text(b.get_width() + 0.8, b.get_y() + b.get_height() / 2, lbl, va="center", fontsize=8.5)
    ax1.set_xlabel("Verified Capital Investment (£ Millions)")
    ax1.set_title("A. Verified Post-2020 Built Investment by LTA")
    ax1.set_xlim(0, max(by_lta["total_cost_m"]) * 1.42)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)

    by_km = by_lta.sort_values("total_km", ascending=True)
    b2 = ax2.barh(by_km["lta_short"], by_km["total_km"], color="#0f766e", edgecolor="#0f172a", linewidth=0.6)
    for b, row in zip(b2, by_km.itertuples()):
        ax2.text(b.get_width() + 0.25, b.get_y() + b.get_height() / 2, f"{row.total_km:.1f} km", va="center", fontsize=8.5)
    ax2.set_xlabel("Verified Built Cycle Infrastructure Length (km)")
    ax2.set_title("B. Verified Post-2020 Built Cycleway Length by LTA")
    ax2.set_xlim(0, max(by_km["total_km"]) * 1.28)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)

    plt.tight_layout(w_pad=3.0)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_all_figures(repo_root: Path) -> list[str]:
    img_dir = repo_root / "images" / "paper_2026"
    img_dir.mkdir(parents=True, exist_ok=True)
    bench_dir = repo_root / "pipeline" / "benchmarks"
    exports_dir = repo_root / "pipeline" / "data" / "exports"

    outputs = []
    for fn, args, name in [
        (make_fig1_benchmarks, (bench_dir, img_dir / "fig1_local_gpu_benchmarks.png"), "fig1_local_gpu_benchmarks.png"),
        (make_fig2_england_map, (repo_root, exports_dir, img_dir / "fig2_england_lta_pct_map.png"), "fig2_england_lta_pct_map.png"),
        (make_fig3_tool_ecosystem, (exports_dir, img_dir / "fig3_tool_ecosystem.png"), "fig3_tool_ecosystem.png"),
        (make_fig4_depth_and_funding, (exports_dir, img_dir / "fig4_pct_depth_and_funding.png"), "fig4_pct_depth_and_funding.png"),
        (make_fig5_postbuild, (repo_root, img_dir / "fig5_postbuild_schemes.png"), "fig5_postbuild_schemes.png"),
    ]:
        fn(*args)
        if (img_dir / name).exists():
            outputs.append(str(img_dir / name))
    return outputs


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    print("Generated figures:", generate_all_figures(root))
