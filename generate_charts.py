"""Generate publication-quality PNG charts for Task 3 (EDA) and Task 4 (KPI & Diagnosis).

Uses matplotlib locally to produce charts stored in outputs/task3/charts/ and outputs/task4/charts/
for the Executive Report and 12-slide presentation. Not imported by Vercel Serverless runtime.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skills.orchestrator import run_full_pipeline

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160

NAVY = "#0F172A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"


def _style_ax(ax) -> None:
    ax.set_facecolor(LIGHT_BG)
    ax.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def generate_all_charts() -> None:
    data_dir = ROOT / "Du_lieu" / "De_01"
    res = run_full_pipeline(data_dir=data_dir)
    eda = res["eda"]
    diag = res["diagnosis"]
    clean_rows = res["_clean_rows"]

    t3_dir = ROOT / "outputs" / "task3" / "charts"
    t4_dir = ROOT / "outputs" / "task4" / "charts"
    t3_dir.mkdir(parents=True, exist_ok=True)
    t4_dir.mkdir(parents=True, exist_ok=True)

    # --- TASK 3 CHART 1: Revenue Distribution (COMPLETED) ---
    desc = eda["descriptive_stats"]
    hist = eda["revenue_histogram"]
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    _style_ax(ax)
    bars = ax.bar(hist["labels"], hist["counts"], color=BLUE, alpha=0.85, edgecolor="white")
    bars[-1].set_color(AMBER)
    for b in bars:
        h = b.get_height()
        if h > 0:
            ax.text(b.get_x() + b.get_width() / 2, h + 180, f"{h:,}", ha="center", va="bottom", fontsize=8, color=NAVY)
    ax.set_title(
        f"Phân phối Doanh thu Giao dịch COMPLETED năm 2025 (n = {desc['n_completed']:,} đơn)",
        fontsize=12.5, fontweight="bold", color=NAVY, pad=12,
    )
    ax.set_xlabel("Khoảng doanh thu mỗi giao dịch (triệu VNĐ)", fontsize=10, color=NAVY)
    ax.set_ylabel("Số giao dịch COMPLETED", fontsize=10, color=NAVY)
    plt.xticks(rotation=25, ha="right", fontsize=8.5)
    stats_box = (
        f"Mean: {desc['mean']/1e6:.2f} tr VNĐ\n"
        f"Median: {desc['median']/1e6:.2f} tr VNĐ\n"
        f"Std (ddof=1): {desc['std_ddof1']/1e6:.2f} tr VNĐ\n"
        f"P25–P75: {desc['p25']/1e6:.2f} – {desc['p75']/1e6:.2f} tr\n"
        f"Max (Outlier giữ lại): {desc['max']/1e6:.2f} tr"
    )
    ax.text(
        0.98, 0.95, stats_box, transform=ax.transAxes, ha="right", va="top",
        fontsize=8.5, bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#CBD5E1"),
    )
    fig.tight_layout()
    fig.savefig(t3_dir / "01_revenue_distribution.png")
    plt.close(fig)

    # --- TASK 3 CHART 2: Monthly Revenue & Gross Profit Trend 2025 ---
    mt = eda["monthly_trend"]
    months = [m["month"][5:] + "/25" for m in mt]
    revs_b = [m["revenue"] / 1e9 for m in mt]
    gps_b = [m["gross_profit"] / 1e9 for m in mt]
    gms = [m["gross_margin_pct"] for m in mt]

    fig, ax1 = plt.subplots(figsize=(11, 5.4))
    _style_ax(ax1)
    x = list(range(len(months)))
    w = 0.38
    ax1.bar([i - w / 2 for i in x], revs_b, width=w, label="Doanh thu (tỷ VNĐ)", color=BLUE, alpha=0.88)
    ax1.bar([i + w / 2 for i in x], gps_b, width=w, label="Lợi nhuận gộp (tỷ VNĐ)", color=TEAL, alpha=0.9)
    ax1.axvspan(8.5, 11.5, color="#FEE2E2", alpha=0.45, label="Vùng suy giảm Q4/2025")
    ax1.set_xticks(x)
    ax1.set_xticklabels(months, fontsize=9)
    ax1.set_ylabel("Tỷ VNĐ", fontsize=10, color=NAVY)
    ax1.set_title("Xu hướng Doanh thu, Lợi nhuận gộp & Biên gộp theo 12 tháng năm 2025", fontsize=12.5, fontweight="bold", color=NAVY, pad=12)

    ax2 = ax1.twinx()
    ax2.plot(x, gms, color=RED, marker="o", linewidth=2.2, label="Biên lợi nhuận gộp (%)")
    ax2.set_ylabel("Biên lợi nhuận gộp (%)", fontsize=10, color=RED)
    ax2.set_ylim(0, max(gms) * 1.35)
    for i, gm in enumerate(gms):
        ax2.text(i, gm + 0.55, f"{gm:.1f}%", ha="center", va="bottom", fontsize=7.8, color=RED, fontweight="bold")
    ax2.spines["top"].set_visible(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8.5, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(t3_dir / "02_monthly_trend_2025.png")
    plt.close(fig)

    # --- TASK 3 CHART 3: Category & Channel Comparison ---
    cats = eda["by_category"]
    chs = eda["by_channel"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.0))
    _style_ax(ax1)
    _style_ax(ax2)

    cx = [c["category"] for c in cats]
    c_rev = [c["revenue"] / 1e9 for c in cats]
    c_gp = [c["gross_profit"] / 1e9 for c in cats]
    xi = list(range(len(cx)))
    ax1.bar([i - 0.2 for i in xi], c_rev, width=0.38, color=BLUE, label="Doanh thu (tỷ)")
    ax1.bar([i + 0.2 for i in xi], c_gp, width=0.38, color=TEAL, label="Lợi nhuận gộp (tỷ)")
    for i, c in enumerate(cats):
        ax1.text(i + 0.2, c["gross_profit"] / 1e9 + 2, f"{c['gross_margin_pct']:.1f}%", ha="center", fontsize=8.5, color=TEAL, fontweight="bold")
    ax1.set_xticks(xi)
    ax1.set_xticklabels(cx, fontsize=9)
    ax1.set_ylabel("Tỷ VNĐ")
    ax1.set_title("Theo Nhóm sản phẩm (Category) — Năm 2025", fontsize=11, fontweight="bold", color=NAVY)
    ax1.legend(fontsize=8.5)

    chx = [c["channel"] for c in chs]
    ch_rev = [c["revenue"] / 1e9 for c in chs]
    ch_gp = [c["gross_profit"] / 1e9 for c in chs]
    xj = list(range(len(chx)))
    ax2.bar([i - 0.2 for i in xj], ch_rev, width=0.38, color=BLUE, label="Doanh thu (tỷ)")
    ax2.bar([i + 0.2 for i in xj], ch_gp, width=0.38, color=TEAL, label="Lợi nhuận gộp (tỷ)")
    for i, c in enumerate(chs):
        ax2.text(i + 0.2, c["gross_profit"] / 1e9 + 2, f"{c['gross_margin_pct']:.1f}%", ha="center", fontsize=8.5, color=TEAL, fontweight="bold")
    ax2.set_xticks(xj)
    ax2.set_xticklabels(chx, fontsize=9)
    ax2.set_ylabel("Tỷ VNĐ")
    ax2.set_title("Theo Kênh bán (Channel) — Năm 2025", fontsize=11, fontweight="bold", color=NAVY)
    ax2.legend(fontsize=8.5)

    fig.suptitle("So sánh Doanh thu, Lợi nhuận gộp & Biên gộp (%) theo Nhóm hàng và Kênh", fontsize=12.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(t3_dir / "03_category_channel_comparison.png")
    plt.close(fig)

    # --- TASK 3 CHART 4: Scatter discount_rate vs gross_margin ---
    cor = eda["correlation"]
    comp_2025 = [r for r in clean_rows if r["month"].startswith("2025-") and r["status"] == "COMPLETED" and r["gross_margin"] is not None]
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    _style_ax(ax)
    ch_colors = {"STORE": BLUE, "WEB": TEAL, "MARKETPLACE": RED}
    for ch in ("STORE", "WEB", "MARKETPLACE"):
        sub = [r for r in comp_2025 if r["channel"] == ch][::6]
        xs = [float(r["discount_rate"]) * 100 for r in sub]
        ys = [float(r["gross_margin"]) * 100 for r in sub]
        ax.scatter(xs, ys, s=12, alpha=0.45, color=ch_colors[ch], label=ch)
    ax.axhline(0, color=NAVY, linestyle="--", linewidth=1.2, label="Hòa vốn gộp (0%)")
    ax.set_title(
        f"Quan hệ Tỷ lệ Chiết khấu vs. Biên Lợi nhuận Gộp từng giao dịch (Spearman ρ = {cor['spearman_rho']}, Pearson r = {cor['pearson_r']}, n = {cor['n_pairs']:,})",
        fontsize=11, fontweight="bold", color=NAVY, pad=12,
    )
    ax.set_xlabel("Tỷ lệ chiết khấu — discount_rate (%)", fontsize=10, color=NAVY)
    ax.set_ylabel("Biên lợi nhuận gộp từng giao dịch — gross_margin (%)", fontsize=10, color=NAVY)
    ax.legend(loc="upper right", fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(t3_dir / "04_discount_vs_margin_scatter.png")
    plt.close(fig)

    # --- TASK 4 CHART 1: GP Bridge Q3 -> Q4 (Revenue vs Margin Effect) ---
    br = diag["volume_margin_bridge"]
    q3_gp_b = diag["q3_gp"] / 1e9
    q4_gp_b = diag["q4_gp"] / 1e9
    rev_eff_b = br["revenue_effect_vnd"] / 1e9
    mar_eff_b = br["margin_effect_vnd"] / 1e9

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    _style_ax(ax)
    labels = ["GP Q3/2025", f"Revenue Effect\n({br['revenue_effect_share_pct']}%)", f"Margin Effect\n({br['margin_effect_share_pct']}%)", "GP Q4/2025"]
    bottoms = [0, q3_gp_b + rev_eff_b, q3_gp_b + rev_eff_b + mar_eff_b, 0]
    heights = [q3_gp_b, -rev_eff_b, -mar_eff_b, q4_gp_b]
    colors = [BLUE, AMBER, RED, TEAL]
    bars = ax.bar(labels, heights, bottom=bottoms, color=colors, width=0.52, edgecolor="white")
    val_texts = [f"{q3_gp_b:.2f} tỷ", f"{rev_eff_b:.2f} tỷ", f"{mar_eff_b:.2f} tỷ", f"{q4_gp_b:.2f} tỷ"]
    for idx, (b, txt) in enumerate(zip(bars, val_texts)):
        y_pos = bottoms[idx] + heights[idx] + 0.45
        ax.text(b.get_x() + b.get_width() / 2, y_pos, txt, ha="center", va="bottom", fontsize=10, fontweight="bold", color=NAVY)
    ax.set_ylim(0, q3_gp_b * 1.2)
    ax.set_ylabel("Tỷ VNĐ", fontsize=10)
    ax.set_title(
        f"Cầu nối Biến động Lợi nhuận gộp Q3 → Q4/2025 (ΔGP = {diag['delta_gp']/1e9:.2f} tỷ VNĐ | {diag['delta_gp_pct']}%)",
        fontsize=12, fontweight="bold", color=NAVY, pad=12,
    )
    fig.tight_layout()
    fig.savefig(t4_dir / "01_gp_bridge_q3_vs_q4.png")
    plt.close(fig)

    # --- TASK 4 CHART 2: Channel Decomposition & Discount Spike ---
    ch_rows = diag["dimensions"]["channel"]["rows"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.0))
    _style_ax(ax1)
    _style_ax(ax2)

    g_names = [r["group"] for r in ch_rows]
    d_gps = [r["delta_gp"] / 1e9 for r in ch_rows]
    c_cols = [RED if r["group"] == "MARKETPLACE" else SLATE for r in ch_rows]
    bars = ax1.barh(g_names, d_gps, color=c_cols, height=0.52)
    ax1.axvline(0, color=NAVY, linewidth=1)
    for b, r in zip(bars, ch_rows):
        ax1.text(b.get_width() - 0.15, b.get_y() + b.get_height() / 2,
                 f"{r['delta_gp']/1e9:.2f} tỷ ({r['contribution_to_total_delta_gp_pct']:.1f}%)",
                 ha="right", va="center", fontsize=9, fontweight="bold", color="white" if abs(b.get_width()) > 2.2 else NAVY)
    ax1.set_xlim(min(d_gps) * 1.25, 0.8)
    ax1.set_xlabel("Δ Lợi nhuận gộp (tỷ VNĐ)")
    ax1.set_title("Đóng góp ΔGP theo Kênh (Sai lệch = 0 VNĐ)", fontsize=11, fontweight="bold", color=NAVY)

    x = list(range(len(g_names)))
    ax2.bar([i - 0.18 for i in x], [r["discount_q3_pct"] for r in ch_rows], width=0.35, color=BLUE, label="Chiết khấu Q3 (%)")
    ax2.bar([i + 0.18 for i in x], [r["discount_q4_pct"] for r in ch_rows], width=0.35, color=RED, label="Chiết khấu Q4 (%)")
    for i, r in enumerate(ch_rows):
        ax2.text(i - 0.18, r["discount_q3_pct"] + 0.4, f"{r['discount_q3_pct']:.2f}%", ha="center", fontsize=8.5, color=BLUE, fontweight="bold")
        ax2.text(i + 0.18, r["discount_q4_pct"] + 0.4, f"{r['discount_q4_pct']:.2f}%", ha="center", fontsize=8.5, color=RED, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(g_names, fontsize=9.5)
    ax2.set_ylabel("Chiết khấu gia quyền (%)")
    ax2.set_title("Cú nhảy Chiết khấu gia quyền Q3 → Q4/2025", fontsize=11, fontweight="bold", color=NAVY)
    ax2.legend(fontsize=8.5)
    fig.suptitle("Insight 1: Bẫy chiết khấu trên kênh MARKETPLACE kéo 75.87% mức giảm GP", fontsize=12.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(t4_dir / "02_decomp_by_channel.png")
    plt.close(fig)

    # --- TASK 4 CHART 3: Region & Top 10 Store Drops ---
    reg_rows = diag["dimensions"]["region"]["rows"]
    top_stores = diag["dimensions"]["store"]["rows"][:10]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2))
    _style_ax(ax1)
    _style_ax(ax2)

    r_names = [r["group"] for r in reg_rows]
    r_dgp = [r["delta_gp"] / 1e9 for r in reg_rows]
    r_cols = [RED if r["group"] == "NAM" else BLUE for r in reg_rows]
    b1 = ax1.bar(r_names, r_dgp, color=r_cols, width=0.52)
    ax1.axhline(0, color=NAVY, linewidth=1)
    for b, r in zip(b1, reg_rows):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() - 0.18,
                 f"{r['delta_gp']/1e9:.2f} tỷ\n({r['contribution_to_total_delta_gp_pct']:.1f}%)\nC2L: {r['cost_to_list_q3_pct']:.1f}%→{r['cost_to_list_q4_pct']:.1f}%",
                 ha="center", va="top", fontsize=8.2, fontweight="bold", color=NAVY)
    ax1.set_ylim(min(r_dgp) * 1.38, 0.4)
    ax1.set_ylabel("Δ Lợi nhuận gộp (tỷ VNĐ)")
    ax1.set_title("Phân rã ΔGP theo Vùng & Tỷ lệ Giá vốn/Giá niêm yết", fontsize=10.5, fontweight="bold", color=NAVY)

    s_names = [s["group"] for s in reversed(top_stores)]
    s_dgp = [s["delta_gp"] / 1e6 for s in reversed(top_stores)]
    s_cols = [RED if "(NAM)" in n else AMBER for n in s_names]
    b2 = ax2.barh(s_names, s_dgp, color=s_cols, height=0.62)
    ax2.axvline(0, color=NAVY, linewidth=1)
    for b, v in zip(b2, s_dgp):
        ax2.text(v - 12, b.get_y() + b.get_height() / 2, f"{v:.0f} tr", ha="right", va="center", fontsize=8, fontweight="bold", color=NAVY)
    ax2.set_xlim(min(s_dgp) * 1.25, 40)
    ax2.set_xlabel("Δ Lợi nhuận gộp (triệu VNĐ)")
    ax2.set_title("Top 10 Cửa hàng giảm GP sâu nhất (7/10 thuộc miền NAM)", fontsize=10.5, fontweight="bold", color=NAVY)

    fig.suptitle("Insight 2: Cú sốc giá vốn tại miền NAM (+4.00 điểm %) & Điểm nóng cửa hàng", fontsize=12.5, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(t4_dir / "03_decomp_by_region_and_stores.png")
    plt.close(fig)

    # --- TASK 4 CHART 4: Category Decomposition & Warranty SUPPORT Rate ---
    cat_rows = diag["dimensions"]["category"]["rows"]
    war_rows = diag["warranty_by_category"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.1))
    _style_ax(ax1)
    _style_ax(ax2)

    cn = [r["group"] for r in cat_rows]
    cd = [r["delta_gp"] / 1e9 for r in cat_rows]
    cc = [RED if r["group"] == "PHONE" else BLUE for r in cat_rows]
    b1 = ax1.barh(cn, cd, color=cc, height=0.55)
    ax1.axvline(0, color=NAVY, linewidth=1)
    for b, r in zip(b1, cat_rows):
        ax1.text(b.get_width() - 0.1, b.get_y() + b.get_height() / 2,
                 f"{r['delta_gp']/1e9:.2f} tỷ ({r['contribution_to_total_delta_gp_pct']:.1f}%)",
                 ha="right", va="center", fontsize=8.5, fontweight="bold", color="white" if abs(b.get_width()) > 1.8 else NAVY)
    ax1.set_xlim(min(cd) * 1.35, 0.5)
    ax1.set_xlabel("Δ Lợi nhuận gộp (tỷ VNĐ)")
    ax1.set_title("Phân rã ΔGP theo Nhóm sản phẩm (Sai lệch = 0 VNĐ)", fontsize=10.5, fontweight="bold", color=NAVY)

    wn = [w["category"] for w in war_rows]
    wr = [w["support_contact_rate_pct"] for w in war_rows]
    ws = [w["event_score_mean"] for w in war_rows]
    b2 = ax2.bar(wn, wr, color=TEAL, width=0.52, alpha=0.88)
    ax2.set_ylim(0, 100)
    for b, rate, sc in zip(b2, wr, ws):
        ax2.text(b.get_x() + b.get_width() / 2, rate + 1.8, f"{rate:.2f}%\n(score={sc:.2f})", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.set_ylabel("Tỷ lệ giao dịch COMPLETED có SUPPORT (%)")
    ax2.set_title("KPI Mục 5: Tỷ lệ liên hệ bảo hành & event_score_mean (Đồng đều)", fontsize=10.5, fontweight="bold", color=NAVY)

    fig.suptitle("Insight 3: Sụt giảm cơ cấu PHONE (-46.53% doanh thu) & Bảo hành đồng đều 4 nhóm hàng", fontsize=12.2, fontweight="bold", color=NAVY)
    fig.tight_layout()
    fig.savefig(t4_dir / "04_decomp_by_category_and_warranty.png")
    plt.close(fig)

    print("Charts generated successfully in outputs/task3/charts and outputs/task4/charts!")


if __name__ == "__main__":
    generate_all_charts()
