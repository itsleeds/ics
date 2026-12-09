"""Generate high-impact econometric & Theory-of-Change figures (Figs. 6, 7, 8) for paper.qmd."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def make_fig6_mediation_capability(econ_dir: Path, out_path: Path) -> None:
    lta = pd.read_csv(econ_dir / "lta_master_panel.csv")
    res = json.loads((econ_dir / "econometric_results.json").read_text())
    med = res["analysis2_per_capita_funding"]["bootstrap_mediation_pct_ate_future_pc"]
    c_mod = res["analysis3_cycling_uptake"]["ols_dft_log_chg_1719_2325"]["terms"]["log_hist_pc"]

    df = lta[(lta["n_docs_total"] > 0) & lta["ate_rating_2025"].notna()].copy()
    df["pct_depth"] = df["max_pct_depth"].fillna(0).astype(int)

    fig = plt.figure(figsize=(14.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.82, 1.18], hspace=0.36, wspace=0.26)

    # --- Top spanning Panel A: Empirical Theory-of-Change Mediation Diagram ---
    ax0 = fig.add_subplot(gs[0, :])
    ax0.set_xlim(0, 100)
    ax0.set_ylim(0, 34)
    ax0.axis("off")
    ax0.set_title("A. Empirical Theory of Change: Full Institutional Mediation from Open Tool Adoption to Capital & Cycling Uptake", pad=8)

    boxes = [
        (2, 11, 20, 15, "#e0f2fe", "#0284c7", "1. Open Planning Tool\n(PCT Depth 0–4 &\nTool Ecosystem)", "73/78 LTAs adopt PCT\n(65 at Depth 3–4)"),
        (28, 11, 20, 15, "#dbeafe", "#1d4ed8", "2. Local Institutional\nCapability\n(ATE Rating 2025)", "8/8 (100%) upgrades\nin PCT adopters"),
        (54, 11, 20, 15, "#ccfbf1", "#0f766e", "3. Per-Capita Capital\nInvestment\n(£/cap ATF & 2026–30)", "£914m aligned;\n2.26× per ATE level"),
        (80, 11, 18.5, 15, "#fef3c7", "#d97706", "4. Physical Delivery &\nCycling Uptake\n(DfT AADF 2015–25)", "37 built schemes (88 km);\n+9.2 idx pts (Top 1/3)"),
    ]
    for x, y, w, h, fc, ec, title, sub in boxes:
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.5", facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax0.add_patch(rect)
        ax0.text(x + w / 2, y + h * 0.67, title, ha="center", va="center", fontsize=9.2, fontweight="bold", color="#0f172a")
        ax0.text(x + w / 2, y + h * 0.22, sub, ha="center", va="center", fontsize=8.0, color="#334155")

    # Arrows between boxes
    arrow_kw = dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", lw=2.0, color="#0f172a")
    ax0.annotate("", xy=(27.6, 18.5), xytext=(22.4, 18.5), arrowprops=arrow_kw)
    ax0.text(25.0, 26.8, f"Path a = +{med['path_a_pct_to_ate']:.3f}\nDepth β = +0.164* (p=0.021)\nTools ρ = +0.315** (p=0.005)", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#1d4ed8")

    ax0.annotate("", xy=(53.6, 18.5), xytext=(48.4, 18.5), arrowprops=arrow_kw)
    ax0.text(51.0, 26.8, f"Path b = +{med['path_b_ate_to_log_fut_pc']:.3f}***\nR² = 0.873, p < 10⁻⁶\n(2.26× £/cap per level)", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0f766e")

    ax0.annotate("", xy=(79.6, 18.5), xytext=(74.4, 18.5), arrowprops=arrow_kw)
    ax0.text(77.0, 26.8, f"Path d = +{c_mod['coef']:.3f}*\n(HC3 p = {c_mod['p']:.3f})\n21–25 ρ = +0.317**", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#b45309")

    # Curved dashed direct paths showing NULL direct effects (full mediation!)
    ax0.annotate(
        "",
        xy=(64.0, 10.6),
        xytext=(12.0, 10.6),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.3", lw=1.3, ls="--", color="#64748b", connectionstyle="arc3,rad=0.14"),
    )
    ax0.text(
        38.0,
        2.3,
        f"Direct path c' = {med['direct_effect_c_prime']:.3f} (p = 0.41, n.s.)  |  Bootstrap Indirect (a×b) = +{med['indirect_effect_ab']:.3f}* (95% CI [{med['indirect_ci95'][0]:.3f}, {med['indirect_ci95'][1]:.3f}], p = {med['indirect_boot_p']:.3f} → +12.9%/step)",
        ha="center",
        va="center",
        fontsize=8.3,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8fafc", edgecolor="#94a3b8", lw=0.9),
    )

    # --- Bottom-left Panel B: Per-Capita Multi-Year Funding (2026-30) by ATE Capability Rating ---
    ax1 = fig.add_subplot(gs[1, 0])
    df_f = df.dropna(subset=["future_4yr_per_capita"]).copy()
    # Cap display only for extreme Isles of Scilly tiny-pop outlier (2,200 people -> £60.9/cap) with annotation
    levels = [1, 2, 3]
    data_box = [df_f[df_f["ate_rating_2025"] == lv]["future_4yr_per_capita"].clip(upper=35).values for lv in levels]
    bp = ax1.boxplot(data_box, positions=levels, widths=0.45, patch_artist=True, showfliers=False, medianprops=dict(color="#0f172a", lw=2.0))
    box_cols = ["#fee2e2", "#dbeafe", "#ccfbf1"]
    for patch, c in zip(bp["boxes"], box_cols):
        patch.set_facecolor(c)
        patch.set_edgecolor("#334155")

    rng = np.random.default_rng(7)
    for lv in levels:
        sub = df_f[df_f["ate_rating_2025"] == lv]
        jit = rng.normal(0, 0.08, size=len(sub))
        yvals = sub["future_4yr_per_capita"].clip(upper=35)
        pct_hi = sub["pct_depth"] >= 3
        ax1.scatter(lv + jit[pct_hi], yvals[pct_hi], color="#1d4ed8", alpha=0.82, s=38, edgecolor="white", lw=0.5, label="PCT Depth 3–4" if lv == 1 else None, zorder=4)
        ax1.scatter(lv + jit[~pct_hi], yvals[~pct_hi], color="#f97316", alpha=0.82, s=38, marker="s", edgecolor="white", lw=0.5, label="PCT Depth 0–2" if lv == 1 else None, zorder=4)
        med_v = sub["future_4yr_per_capita"].median()
        ax1.text(lv + 0.27, med_v, f"Med:\n£{med_v:.2f}", va="center", fontsize=8.3, fontweight="bold", color="#0f172a")

    ax1.set_xticks(levels)
    ax1.set_xticklabels([f"ATE Level 1\n(n={(df_f['ate_rating_2025']==1).sum()})", f"ATE Level 2\n(n={(df_f['ate_rating_2025']==2).sum()})", f"ATE Level 3\n(n={(df_f['ate_rating_2025']==3).sum()})"])
    ax1.set_ylabel("2026–30 Active Travel Allocation (£/capita)", fontsize=9.5)
    rho_ate_fut = res["analysis2_per_capita_funding"]["spearman_ate2025_vs_future_pc"]["rho"]
    ax1.set_title(f"B. ATE Capability Rating Multiplies Per-Capita Funding (ρ = {rho_ate_fut:.3f}***)", pad=10)
    ax1.set_ylim(0, 38)
    ax1.annotate("Isles of Scilly (£60.9/cap,\npop. 2,280) clipped at £35", xy=(1.02, 34.8), xytext=(1.42, 31.0), fontsize=7.6, color="#475569", arrowprops=dict(arrowstyle="->", color="#64748b", lw=0.8))
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.3)
    ax1.grid(axis="y", ls="--", alpha=0.35)

    # --- Bottom-right Panel C: ATE Capability Tier Shares by PCT Usage Depth ---
    ax2 = fig.add_subplot(gs[1, 1])
    df["depth_grp"] = df["pct_depth"].apply(lambda d: "Depth 0–1\n(None/Passing)" if d <= 1 else ("Depth 2\n(Contextual)" if d == 2 else ("Depth 3\n(Network Design)" if d == 3 else "Depth 4\n(Core Prioritisation)")))
    g_order = ["Depth 0–1\n(None/Passing)", "Depth 2\n(Contextual)", "Depth 3\n(Network Design)", "Depth 4\n(Core Prioritisation)"]
    ct = pd.crosstab(df["depth_grp"], df["ate_rating_2025"], normalize="index").reindex(g_order).fillna(0) * 100.0
    ns = df.groupby("depth_grp").size().reindex(g_order).fillna(0).astype(int)
    ups = df.groupby("depth_grp")["ate_upgraded_24_25"].sum().reindex(g_order).fillna(0).astype(int)

    x = np.arange(len(g_order))
    b1 = ax2.bar(x, ct.get(1.0, 0), color="#fca5a5", edgecolor="#0f172a", lw=0.6, label="ATE Level 1")
    b2 = ax2.bar(x, ct.get(2.0, 0), bottom=ct.get(1.0, 0), color="#60a5fa", edgecolor="#0f172a", lw=0.6, label="ATE Level 2")
    b3 = ax2.bar(x, ct.get(3.0, 0), bottom=ct.get(1.0, 0) + ct.get(2.0, 0), color="#0f766e", edgecolor="#0f172a", lw=0.6, label="ATE Level 3")

    for i, g in enumerate(g_order):
        hi_pct = ct.get(2.0, pd.Series(0, index=g_order)).iloc[i] + ct.get(3.0, pd.Series(0, index=g_order)).iloc[i]
        ax2.text(i, 102.5, f"L2–3: {hi_pct:.0f}%\n(+{ups.iloc[i]} up)", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0f172a")

    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{g}\n(n={ns.iloc[i]})" for i, g in enumerate(g_order)], fontsize=8.3)
    ax2.set_ylabel("Share of English LTAs (%)")
    ax2.set_ylim(0, 122)
    ax2.set_title("C. ATE Capability Levels & 2024→25 Upgrades by PCT Depth")
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.3)
    ax2.grid(axis="y", ls="--", alpha=0.35)

    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig7_dft_trajectories(econ_dir: Path, out_path: Path) -> None:
    lta = pd.read_csv(econ_dir / "lta_master_panel.csv")
    ann = pd.read_csv(econ_dir / "dft_annual_panel.csv")

    valid = lta.dropna(subset=["atf_hist_per_capita"]).copy()
    valid["fund_tertile"] = pd.qcut(valid["atf_hist_per_capita"], 3, labels=["Bottom Third (<£6.0/cap)", "Middle Third (£6.2–£11.9/cap)", "Top Third (>£12.2/cap)"])
    m = ann.merge(valid[["lta_name", "fund_tertile"]], on="lta_name", how="inner")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2), sharey=True)

    # Panel A: By Historical ATF £/capita Tertile
    pal_a = {
        "Bottom Third (<£6.0/cap)": ("#dc2626", "--", "o"),
        "Middle Third (£6.2–£11.9/cap)": ("#64748b", "-.", "s"),
        "Top Third (>£12.2/cap)": ("#0f766e", "-", "D"),
    }
    for grp, (col, ls, mk) in pal_a.items():
        sub = m[m["fund_tertile"] == grp]
        g = sub.groupby("year")["cycle_index_2017_100"].agg(med="median", q25=lambda s: np.percentile(s.dropna(), 25), q75=lambda s: np.percentile(s.dropna(), 75)).reset_index()
        ax1.plot(g["year"], g["med"], color=col, ls=ls, marker=mk, lw=2.3, ms=5.5, label=grp)
        if grp != "Middle Third (£6.2–£11.9/cap)":
            ax1.fill_between(g["year"], g["q25"], g["q75"], color=col, alpha=0.10)

    ax1.axvspan(2019.7, 2021.3, color="#f1f5f9", zorder=0)
    ax1.text(2020.5, 146, "COVID\nspike", ha="center", va="top", fontsize=8.0, color="#64748b")
    ax1.axvline(2017, color="#334155", ls=":", lw=1.0)
    ax1.axhline(100, color="#94a3b8", ls=":", lw=1.0)
    ax1.annotate("+9.2 pts\n(104.0 vs 94.8)", xy=(2025, 104.0), xytext=(2022.4, 121.0), fontsize=8.5, fontweight="bold", color="#0f766e", arrowprops=dict(arrowstyle="->", color="#0f766e", lw=1.2))
    ax1.set_title("A. DfT Pedal-Cycle Traffic by Per-Capita ATF Investment (2020–25)")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Fixed-Station Pedal-Cycle Volume Index (2017 = 100)")
    ax1.set_xticks(range(2015, 2026))
    ax1.set_xticklabels(range(2015, 2026), fontsize=8.5)
    ax1.set_ylim(82, 152)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.5)
    ax1.grid(axis="y", ls="--", alpha=0.35)

    # Panel B: By ATE Capability Rating 2025
    ann_ate = ann.dropna(subset=["ate_rating_2025"])
    n_by_lv = ann_ate.drop_duplicates("lta_name")["ate_rating_2025"].value_counts().to_dict()
    pal_b = {
        1.0: (f"ATE Level 1 (n={int(n_by_lv.get(1.0, 0))})", "#dc2626", "--", "o"),
        2.0: (f"ATE Level 2 (n={int(n_by_lv.get(2.0, 0))})", "#2563eb", "-", "s"),
        3.0: (f"ATE Level 3 (n={int(n_by_lv.get(3.0, 0))})", "#0f766e", "-", "D"),
    }
    for lv, (lbl, col, ls, mk) in pal_b.items():
        sub = ann_ate[ann_ate["ate_rating_2025"] == lv]
        g = sub.groupby("year")["cycle_index_2017_100"].agg(med="median", q25=lambda s: np.percentile(s.dropna(), 25), q75=lambda s: np.percentile(s.dropna(), 75)).reset_index()
        ax2.plot(g["year"], g["med"], color=col, ls=ls, marker=mk, lw=2.3, ms=5.5, label=lbl)
        if lv in (1.0, 3.0):
            ax2.fill_between(g["year"], g["q25"], g["q75"], color=col, alpha=0.10)

    ax2.axvspan(2019.7, 2021.3, color="#f1f5f9", zorder=0)
    ax2.text(2020.5, 146, "COVID\nspike", ha="center", va="top", fontsize=8.0, color="#64748b")
    ax2.axvline(2017, color="#334155", ls=":", lw=1.0)
    ax2.axhline(100, color="#94a3b8", ls=":", lw=1.0)
    ax2.annotate("+7.4 pts\n(103.6 vs 96.2)", xy=(2025, 103.6), xytext=(2022.4, 121.0), fontsize=8.5, fontweight="bold", color="#0f766e", arrowprops=dict(arrowstyle="->", color="#0f766e", lw=1.2))
    ax2.set_title("B. DfT Pedal-Cycle Traffic by Active Travel England Capability Rating")
    ax2.set_xlabel("Year")
    ax2.set_xticks(range(2015, 2026))
    ax2.set_xticklabels(range(2015, 2026), fontsize=8.5)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.5)
    ax2.grid(axis="y", ls="--", alpha=0.35)

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig8_investment_and_measurement(econ_dir: Path, out_path: Path) -> None:
    lta = pd.read_csv(econ_dir / "lta_master_panel.csv")
    df = lta.dropna(subset=["atf_hist_per_capita", "dft_cycle_pct_chg_1719_2325", "ate_rating_2025"]).copy()
    df["log_hist_pc"] = np.log1p(df["atf_hist_per_capita"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2))

    # Panel A: Per-Capita Historical ATF vs Long-Run DfT Cycling Growth
    ate_colors = {1.0: "#ef4444", 2.0: "#2563eb", 3.0: "#0f766e"}
    for lv, col in ate_colors.items():
        sub = df[df["ate_rating_2025"] == lv]
        ax1.scatter(sub["atf_hist_per_capita"], sub["dft_cycle_pct_chg_1719_2325"], color=col, s=52, alpha=0.82, edgecolor="white", lw=0.6, label=f"ATE Level {int(lv)}")

    # Log-linear regression line
    xs = np.linspace(df["atf_hist_per_capita"].min(), df["atf_hist_per_capita"].max(), 200)
    slope, intercept = np.polyfit(np.log1p(df["atf_hist_per_capita"]), df["dft_cycle_pct_chg_1719_2325"], 1)
    ax1.plot(xs, intercept + slope * np.log1p(xs), color="#0f172a", lw=2.0, ls="-", label="Log-linear trend (OLS β=+0.062*, p=0.019)")
    ax1.axhline(0, color="#94a3b8", ls=":", lw=1.0)
    ax1.set_xscale("log")
    ax1.set_xlabel("Historical Active Travel Fund Allocation 2020–25 (£/capita, log scale)")
    ax1.set_ylabel("Fixed-Station DfT Pedal-Cycle Change 2017–19 → 2023–25 (%)")
    ax1.set_title("A. Per-Capita Capital Investment vs Long-Run DfT Cycling Growth")

    # Annotate standout LTAs cleanly
    highlights = [
        ("Liverpool City Region Combined Authority", "Liverpool CR CA", (6, 2)),
        ("Telford and Wrekin", "Telford & Wrekin", (-88, -2)),
        ("Oxfordshire", "Oxfordshire", (8, -12)),
        ("West Midlands Combined Authority", "West Midlands CA", (-92, 6)),
        ("Cambridgeshire and Peterborough Combined Authority", "Cambs & P'boro CA", (8, 4)),
        ("Portsmouth", "Portsmouth", (8, -10)),
    ]
    for full, short, offset in highlights:
        row = df[df["lta_name"] == full]
        if not row.empty:
            ax1.annotate(
                short,
                xy=(float(row["atf_hist_per_capita"].iloc[0]), float(row["dft_cycle_pct_chg_1719_2325"].iloc[0])),
                xytext=offset,
                textcoords="offset points",
                fontsize=7.8,
                color="#1e293b",
                arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.7),
            )
    ax1.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.0)
    ax1.grid(True, ls="--", alpha=0.3)

    # Panel B: The Measurement Paradox (Dedicated Cycleway Sensors vs Motor-Road DfT AADF)
    res_all = json.loads((econ_dir / "econometric_results.json").read_text())
    did_sum = res_all["analysis4_corridor_aadf_did"]["summary"]
    n_did_schemes = int(did_sum["n_schemes_with_aadf_within_750m"])
    did_pct = float(did_sum["within_lta_fe_pct_lift"])
    items = [
        ("Coventry Binley Cycleway\n(Dedicated VivaCity AI Sensors)", 125.0, "#0f766e"),
        ("Gloucestershire B4063 Spine\n(Dedicated Cycle Counters, Mar 2026)", 100.0, "#0f766e"),
        ("Bennerley Viaduct Greenway\n(DfT AADF Recounted Site)", 82.5, "#0ea5e9"),
        ("Greater Manchester Chorlton\n(TfGM Dedicated Corridor Counters)", 62.0, "#0f766e"),
        ("Solihull Blossomfield Rd\n(Dedicated Corridor Counters)", 41.0, "#0f766e"),
        (f"{n_did_schemes} Built Corridors (235 sites)\n(Within-LTA Motor-Road AADF DiD)", did_pct, "#f59e0b" if did_pct >= 0 else "#dc2626"),
        ("Coventry Binley Corridor\n(Adjacent Motor-Road DfT AADF)", -5.6, "#ef4444"),
    ]
    labels = [x[0] for x in items][::-1]
    vals = [x[1] for x in items][::-1]
    cols = [x[2] for x in items][::-1]
    y = np.arange(len(labels))
    bars = ax2.barh(y, vals, color=cols, edgecolor="#0f172a", lw=0.7, height=0.58)
    ax2.axvline(0, color="#0f172a", lw=1.0)
    for b, v in zip(bars, vals):
        xpos = v + 2.5 if v >= 0 else v - 2.5
        ha = "left" if v >= 0 else "right"
        ax2.text(xpos, b.get_y() + b.get_height() / 2, f"{v:+.1f}%", va="center", ha=ha, fontsize=8.8, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=8.5)
    ax2.set_xlim(-28, 152)
    ax2.set_xlabel("Observed Post-Build Change in Cycling Volume (%)")
    ax2.set_title("B. The Measurement Paradox: Dedicated Counters vs Motor-Road AADF")
    ax2.grid(axis="x", ls="--", alpha=0.35)

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    econ_dir = root / "pipeline" / "data" / "econometrics"
    img_dir = root / "images" / "paper_2026"
    img_dir.mkdir(parents=True, exist_ok=True)
    make_fig6_mediation_capability(econ_dir, img_dir / "fig6_theory_of_change_mediation.png")
    make_fig7_dft_trajectories(econ_dir, img_dir / "fig7_dft_cycling_trajectories.png")
    make_fig8_investment_and_measurement(econ_dir, img_dir / "fig8_investment_and_measurement.png")
    print("Generated econometric figures 6, 7, 8 successfully!")


if __name__ == "__main__":
    main()
