"""Skill 2: Exploratory Data Analysis (EDA), Correlation & Hypothesis Formulation.

Pure Python standard library implementation. Computes:
- COMPLETED transaction revenue descriptive statistics (n, mean, median, std with ddof=1, min, P25, P75, max, IQR)
- Monthly Revenue & Gross Profit trend
- Category & Channel group comparison
- Exact Spearman rank correlation (with midrank ties) & Pearson correlation for discount_rate vs gross_margin
- Histogram bins & representative scatter sample for lightweight interactive charts
- Top retained valid outliers inspection
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ZERO = Decimal("0")


def _quantile_linear(sorted_vals: List[float], p: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    pos = p * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _pearson(xs: List[float], ys: List[float]) -> Optional[float]:
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = 0.0
    dx2 = 0.0
    dy2 = 0.0
    for x, y in zip(xs, ys):
        dx = x - mx
        dy = y - my
        num += dx * dy
        dx2 += dx * dx
        dy2 += dy * dy
    denom = math.sqrt(dx2 * dy2)
    if denom == 0.0:
        return None
    return num / denom


def _average_ranks(vals: List[float]) -> List[float]:
    n = len(vals)
    indexed = sorted(enumerate(vals), key=lambda t: t[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        v = indexed[i][1]
        while j + 1 < n and indexed[j + 1][1] == v:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _spearman(xs: List[float], ys: List[float]) -> Optional[float]:
    if len(xs) < 2:
        return None
    rx = _average_ranks(xs)
    ry = _average_ranks(ys)
    return _pearson(rx, ry)


def run_eda(
    clean_rows: List[Dict[str, Any]],
    output_dir: Optional[Path] = None,
    year_filter: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute Skill 2 on clean_rows (optionally filtered to a year prefix e.g. '2025')."""
    rows = clean_rows
    if year_filter:
        rows = [r for r in clean_rows if str(r["month"]).startswith(year_filter)]

    completed = [r for r in rows if r["status"] == "COMPLETED"]
    revs = [float(r["revenue"]) for r in completed]
    revs_sorted = sorted(revs)
    n_obs = len(revs_sorted)

    if n_obs > 0:
        mean_val = sum(revs_sorted) / n_obs
        median_val = _quantile_linear(revs_sorted, 0.5)
        p25_val = _quantile_linear(revs_sorted, 0.25)
        p75_val = _quantile_linear(revs_sorted, 0.75)
        min_val = revs_sorted[0]
        max_val = revs_sorted[-1]
        if n_obs > 1:
            var_sample = sum((x - mean_val) ** 2 for x in revs_sorted) / (n_obs - 1)
            std_val = math.sqrt(var_sample)
        else:
            std_val = 0.0
    else:
        mean_val = median_val = p25_val = p75_val = min_val = max_val = std_val = 0.0

    desc_stats = {
        "scope": "COMPLETED transactions",
        "unit": "VNĐ",
        "std_convention": "sample (ddof=1)",
        "n_completed": n_obs,
        "mean": round(mean_val, 2),
        "median": round(median_val, 2),
        "std_ddof1": round(std_val, 2),
        "min": round(min_val, 2),
        "p25": round(p25_val, 2),
        "p75": round(p75_val, 2),
        "iqr": round(p75_val - p25_val, 2),
        "max": round(max_val, 2),
        "mean_minus_median": round(mean_val - median_val, 2),
    }

    # Distribution histogram (capped at 40M VNĐ + overflow bucket for outliers so distribution is readable)
    bin_edges = [0, 2_500_000, 5_000_000, 7_500_000, 10_000_000, 12_500_000, 15_000_000, 17_500_000, 20_000_000, 25_000_000, 30_000_000, 40_000_000, float("inf")]
    bin_labels = ["0-2.5M", "2.5-5M", "5-7.5M", "7.5-10M", "10-12.5M", "12.5-15M", "15-17.5M", "17.5-20M", "20-25M", "25-30M", "30-40M", ">40M (Outlier)"]
    bin_counts = [0] * len(bin_labels)
    for v in revs:
        for bi in range(len(bin_labels)):
            if bin_edges[bi] <= v < bin_edges[bi + 1]:
                bin_counts[bi] += 1
                break

    # Monthly trend
    monthly_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"revenue": ZERO, "cogs": ZERO, "gross_profit": ZERO, "completed_count": 0, "total_count": 0, "gross_list": ZERO, "disc_amt": ZERO}
    )
    for r in rows:
        m = r["month"]
        e = monthly_map[m]
        e["total_count"] += 1
        if r["status"] == "COMPLETED":
            e["completed_count"] += 1
            e["revenue"] += r["revenue"]
            e["cogs"] += r["cogs"]
            e["gross_profit"] += r["gross_profit"]
            e["gross_list"] += r["gross_list_value"]
            e["disc_amt"] += r["gross_list_value"] - r["revenue"]

    monthly_trend = []
    for m in sorted(monthly_map.keys()):
        e = monthly_map[m]
        rev = e["revenue"]
        gp = e["gross_profit"]
        gl = e["gross_list"]
        monthly_trend.append(
            {
                "month": m,
                "total_rows": e["total_count"],
                "completed_count": e["completed_count"],
                "revenue": int(rev),
                "cogs": int(e["cogs"]),
                "gross_profit": int(gp),
                "gross_margin_pct": round(float(gp / rev) * 100, 4) if rev > ZERO else None,
                "weighted_discount_pct": round(float(e["disc_amt"] / gl) * 100, 4) if gl > ZERO else None,
            }
        )

    # Group comparison: Category and Channel
    def _group_summary(field: str) -> List[Dict[str, Any]]:
        gmap: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"revenue": ZERO, "cogs": ZERO, "gross_profit": ZERO, "completed_count": 0, "gross_list": ZERO, "disc_amt": ZERO}
        )
        for r in completed:
            k = r[field]
            e = gmap[k]
            e["completed_count"] += 1
            e["revenue"] += r["revenue"]
            e["cogs"] += r["cogs"]
            e["gross_profit"] += r["gross_profit"]
            e["gross_list"] += r["gross_list_value"]
            e["disc_amt"] += r["gross_list_value"] - r["revenue"]
        out = []
        for k, e in sorted(gmap.items(), key=lambda kv: kv[1]["revenue"], reverse=True):
            rev = e["revenue"]
            gp = e["gross_profit"]
            gl = e["gross_list"]
            out.append(
                {
                    field: k,
                    "completed_count": e["completed_count"],
                    "revenue": int(rev),
                    "cogs": int(e["cogs"]),
                    "gross_profit": int(gp),
                    "gross_margin_pct": round(float(gp / rev) * 100, 4) if rev > ZERO else None,
                    "weighted_discount_pct": round(float(e["disc_amt"] / gl) * 100, 4) if gl > ZERO else None,
                }
            )
        return out

    by_category = _group_summary("category")
    by_channel = _group_summary("channel")

    # Correlation: discount_rate vs gross_margin on all COMPLETED with both non-null
    disc_vals: List[float] = []
    gm_vals: List[float] = []
    scatter_all: List[Tuple[float, float, str, str]] = []
    for r in completed:
        if r["gross_margin"] is not None:
            d = float(r["discount_rate"])
            g = float(r["gross_margin"])
            disc_vals.append(d)
            gm_vals.append(g)
            scatter_all.append((d, g, r["channel"], r["quarter"]))

    n_pairs = len(disc_vals)
    spearman_r = _spearman(disc_vals, gm_vals)
    pearson_r = _pearson(disc_vals, gm_vals)

    # Deterministic stride sample (~1,200 points) for fast browser scatter plot rendering
    step = max(1, n_pairs // 1200)
    scatter_sample = [
        {"x": round(d * 100, 2), "y": round(g * 100, 2), "channel": ch, "quarter": q}
        for d, g, ch, q in scatter_all[::step]
    ]

    # Discount bucket summary (gives exact non-linear curve across ALL n_pairs)
    disc_buckets: Dict[str, List[float]] = defaultdict(list)
    for d, g in zip(disc_vals, gm_vals):
        if d == 0:
            b = "0%"
        elif d <= 0.05:
            b = "0-5%"
        elif d <= 0.10:
            b = "5-10%"
        elif d <= 0.15:
            b = "10-15%"
        elif d <= 0.20:
            b = "15-20%"
        else:
            b = ">20%"
        disc_buckets[b].append(g)

    bucket_order = ["0%", "0-5%", "5-10%", "10-15%", "15-20%", ">20%"]
    discount_margin_curve = []
    for b in bucket_order:
        vals = disc_buckets.get(b, [])
        if vals:
            discount_margin_curve.append(
                {
                    "bucket": b,
                    "count": len(vals),
                    "avg_gross_margin_pct": round(sum(vals) / len(vals) * 100, 2),
                }
            )

    correlation = {
        "x_variable": "discount_rate",
        "y_variable": "gross_margin",
        "n_pairs": n_pairs,
        "selected_method": "Spearman",
        "selection_rationale": "discount_rate phân bố rời rạc theo các bậc khuyến mại và quan hệ g/r = 1 - c/(p*(1-d)) là đơn điệu phi tuyến, đồng thời gross_margin có đuôi lệch khi chiết khấu sâu; Spearman đo quan hệ đơn điệu bền vững hơn Pearson.",
        "spearman_rho": round(spearman_r, 4) if spearman_r is not None else None,
        "pearson_r": round(pearson_r, 4) if pearson_r is not None else None,
        "direction": "Nghịch biến rất mạnh" if (spearman_r is not None and spearman_r <= -0.7) else "Nghịch biến",
        "limitation": "Hệ số tương quan chỉ phản ánh mức độ liên hệ đơn điệu theo từng giao dịch, không chứng minh quan hệ nhân quả độc lập với biến động giá vốn (unit_cost) và cơ cấu sản phẩm.",
        "discount_margin_curve": discount_margin_curve,
    }

    # Top retained outliers
    outliers = [
        {
            "record_id": r["record_id"],
            "record_date": r["record_date"],
            "store_id": r["store_id"],
            "region": r["region"],
            "product_id": r["product_id"],
            "category": r["category"],
            "channel": r["channel"],
            "quantity": r["quantity"],
            "unit_price": int(r["unit_price"]),
            "discount_rate": float(r["discount_rate"]),
            "revenue": int(r["revenue"]),
            "gross_profit": int(r["gross_profit"]),
            "gross_margin_pct": round(r["gross_margin"] * 100, 2) if r["gross_margin"] is not None else None,
            "explanation": "Giao dịch mua số lượng lớn (B2B/đơn hàng lô hợp lệ), đầy đủ khóa ngoại, đơn giá nằm trong khung niêm yết -> giữ lại theo Quy tắc 4.",
        }
        for r in completed
        if r.get("is_revenue_outlier")
    ]
    outliers.sort(key=lambda x: x["revenue"], reverse=True)

    hypotheses = [
        {
            "id": "H1",
            "title": "Giả thuyết 1 — Chiết khấu sâu trên kênh MARKETPLACE ăn mòn biên lợi nhuận gộp Q4/2025",
            "statement": "Việc đẩy mạnh chiết khấu trên kênh trực tuyến (đặc biệt MARKETPLACE trong Q4/2025) làm biên lợi nhuận gộp giảm mạnh và thậm chí âm ở các mức chiết khấu >20%, trở thành động lực chính kéo giảm lợi nhuận gộp toàn công ty.",
            "test_criteria": "Kiểm chứng mức thay đổi discount_rate gia quyền, biên lợi nhuận gộp và đóng góp ΔGP của từng kênh (STORE, WEB, MARKETPLACE) từ Q3 sang Q4/2025.",
        },
        {
            "id": "H2",
            "title": "Giả thuyết 2 — Sụt giảm cơ cấu nhóm PHONE kết hợp cú sốc giá vốn cục bộ làm trầm trọng suy giảm lợi nhuận gộp Q4/2025",
            "statement": "Thay đổi cơ cấu doanh thu theo nhóm sản phẩm (sụt giảm tỷ trọng nhóm PHONE) cùng biến động tỷ lệ giá vốn/giá niêm yết tại một số vùng cửa hàng làm giảm đồng thời quy mô doanh thu và biên gộp Q4/2025.",
            "test_criteria": "Phân rã ΔGP Q3->Q4 theo category và region/store, kiểm tra tỷ trọng doanh thu từng nhóm hàng và tỷ lệ unit_cost/unit_price giữa Q3 và Q4.",
        },
    ]

    result = {
        "descriptive_stats": desc_stats,
        "revenue_histogram": {
            "labels": bin_labels,
            "counts": bin_counts,
            "mean": desc_stats["mean"],
            "median": desc_stats["median"],
        },
        "monthly_trend": monthly_trend,
        "by_category": by_category,
        "by_channel": by_channel,
        "correlation": correlation,
        "scatter_sample": scatter_sample,
        "outliers_count": len(outliers),
        "top_outliers": outliers[:15],
        "hypotheses": hypotheses,
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        with open(output_dir / "eda_summary.json", "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)

    return result
