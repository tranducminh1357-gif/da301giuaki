"""Skill 3: KPI Calculation Engine (5 Common KPIs + 1 Custom Warranty SUPPORT KPI).

Pure Python standard library implementation with exact Decimal arithmetic.
Enforces:
- Aggregate revenue by (month, store_id) BEFORE joining targets.csv / context.csv
- Never average ratios to replace ratio of sums
- Return None ('NA') when denominator is 0 or missing (e.g., 2026-01 has no target)
- Gate 3 reconciliation against clean transaction totals
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ZERO = Decimal("0")


def _safe_div_pct(num: Decimal, den: Decimal) -> Optional[float]:
    if den is None or den == ZERO:
        return None
    return float(num / den) * 100.0


def _safe_div(num: Decimal, den: Decimal) -> Optional[float]:
    if den is None or den == ZERO:
        return None
    return float(num / den)


def _compute_period_kpis(
    rows: List[Dict[str, Any]],
    targets: Dict[Tuple[str, str], Decimal],
) -> Dict[str, Any]:
    """Compute the 5 common KPIs + 1 custom SUPPORT KPI on a slice of clean rows."""
    completed = [r for r in rows if r["status"] == "COMPLETED"]
    total_rev = sum((r["revenue"] for r in completed), ZERO)
    total_cogs = sum((r["cogs"] for r in completed), ZERO)
    total_gp = sum((r["gross_profit"] for r in completed), ZERO)
    total_gl = sum((r["gross_list_value"] for r in completed), ZERO)
    total_disc_x_rev = sum((r["discount_rate"] * r["revenue"] for r in completed), ZERO)
    completed_cnt = len(completed)
    support_cnt = sum(1 for r in completed if r["has_support"] == 1)

    # Aggregate by (month, store_id) BEFORE joining targets
    ms_rev: Dict[Tuple[str, str], Decimal] = defaultdict(lambda: ZERO)
    ms_keys_present = set()
    for r in rows:
        k = (r["month"], r["store_id"])
        ms_keys_present.add(k)
        if r["status"] == "COMPLETED":
            ms_rev[k] += r["revenue"]

    # Sum targets strictly on matched (month, store_id) pairs in this slice
    matched_target_sum = ZERO
    matched_rev_for_target = ZERO
    missing_target_pairs = 0
    for k in sorted(ms_keys_present):
        if k in targets:
            matched_target_sum += targets[k]
            matched_rev_for_target += ms_rev[k]
        else:
            missing_target_pairs += 1

    # Target attainment: if ALL pairs lack targets or target sum == 0 -> NA
    if matched_target_sum > ZERO and missing_target_pairs == 0:
        target_att = _safe_div_pct(total_rev, matched_target_sum)
        target_total_out: Optional[int] = int(matched_target_sum)
    elif matched_target_sum > ZERO and missing_target_pairs > 0:
        # Mixed slice (e.g., 2025 + 2026-01): only months with targets have attainment; overall for full slice is NA unless filtered
        target_att = None
        target_total_out = None
    else:
        target_att = None
        target_total_out = None

    gm_pct = _safe_div_pct(total_gp, total_rev)
    aov = _safe_div(total_rev, Decimal(completed_cnt))
    support_rate = _safe_div_pct(Decimal(support_cnt), Decimal(completed_cnt))
    weighted_disc = _safe_div_pct(total_disc_x_rev, total_rev)
    cost_to_list = _safe_div_pct(total_cogs, total_gl)

    return {
        "total_clean_rows": len(rows),
        "completed_count": completed_cnt,
        "revenue": int(total_rev),
        "cogs": int(total_cogs),
        "gross_profit": int(total_gp),
        "gross_margin_pct": round(gm_pct, 4) if gm_pct is not None else None,
        "avg_completed_order_value": round(aov, 2) if aov is not None else None,
        "revenue_target": target_total_out,
        "target_attainment_pct": round(target_att, 4) if target_att is not None else None,
        "support_completed_count": support_cnt,
        "support_contact_rate_pct": round(support_rate, 4) if support_rate is not None else None,
        "weighted_discount_pct": round(weighted_disc, 4) if weighted_disc is not None else None,
        "cost_to_list_pct": round(cost_to_list, 4) if cost_to_list is not None else None,
        "missing_target_month_store_pairs": missing_target_pairs,
    }


def _build_monthly_store_table(
    rows: List[Dict[str, Any]],
    targets: Dict[Tuple[str, str], Decimal],
    context: Dict[Tuple[str, str], Dict[str, int]],
    units: Dict[str, Dict[str, str]],
) -> Tuple[List[Dict[str, Any]], int]:
    """Aggregate clean rows to (month, store_id) BEFORE joining targets & context."""
    agg: Dict[Tuple[str, str], Dict[str, Any]] = defaultdict(
        lambda: {
            "total_rows": 0,
            "completed_count": 0,
            "revenue": ZERO,
            "cogs": ZERO,
            "gross_profit": ZERO,
            "support_count": 0,
        }
    )
    for r in rows:
        k = (r["month"], r["store_id"])
        e = agg[k]
        e["total_rows"] += 1
        if r["status"] == "COMPLETED":
            e["completed_count"] += 1
            e["revenue"] += r["revenue"]
            e["cogs"] += r["cogs"]
            e["gross_profit"] += r["gross_profit"]
            e["support_count"] += r["has_support"]

    table: List[Dict[str, Any]] = []
    sum_rev = ZERO
    for (m, sid) in sorted(agg.keys()):
        e = agg[(m, sid)]
        rev = e["revenue"]
        gp = e["gross_profit"]
        sum_rev += rev
        tgt = targets.get((m, sid))
        ctx = context.get((m, sid))
        u = units.get(sid, {"unit_name": "", "region": ""})
        att = _safe_div_pct(rev, tgt) if (tgt is not None and tgt > ZERO) else None
        table.append(
            {
                "month": m,
                "store_id": sid,
                "unit_name": u["unit_name"],
                "region": u["region"],
                "total_rows": e["total_rows"],
                "completed_count": e["completed_count"],
                "revenue": int(rev),
                "cogs": int(e["cogs"]),
                "gross_profit": int(gp),
                "gross_margin_pct": round(float(gp / rev) * 100, 4) if rev > ZERO else None,
                "avg_completed_order_value": round(float(rev / Decimal(e["completed_count"])), 2) if e["completed_count"] > 0 else None,
                "revenue_target": int(tgt) if tgt is not None else None,
                "target_attainment_pct": round(att, 4) if att is not None else None,
                "support_completed_count": e["support_count"],
                "support_contact_rate_pct": round(e["support_count"] / e["completed_count"] * 100, 4) if e["completed_count"] > 0 else None,
                "promo_index": ctx["promo_index"] if ctx is not None else None,
                "operating_days": ctx["operating_days"] if ctx is not None else None,
            }
        )
    return table, int(sum_rev)


def _delta_pct(q3: Optional[float], q4: Optional[float]) -> Tuple[Optional[float], Optional[float]]:
    if q3 is None or q4 is None:
        return None, None
    diff = q4 - q3
    pct = (diff / q3 * 100.0) if q3 != 0 else None
    return diff, pct


def run_kpi(
    clean_rows: List[Dict[str, Any]],
    refs: Dict[str, Any],
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute Skill 3: Overall 2025 KPIs, Monthly-Store table, Q3 vs Q4 2025 comparison, Gate 3."""
    targets = refs["targets"]
    context = refs["context"]
    units = refs["units"]

    # Partition by year (historical 2025 vs any other months e.g., 2026-01 replay)
    rows_2025 = [r for r in clean_rows if r["month"].startswith("2025-")]
    rows_other = [r for r in clean_rows if not r["month"].startswith("2025-")]

    # If uploaded dataset doesn't have 2025 rows, compute overall on all clean_rows
    primary_rows = rows_2025 if rows_2025 else clean_rows
    overall = _compute_period_kpis(primary_rows, targets)

    # Monthly summary across ALL months present (including 2026-01 showing target_attainment_pct = None -> 'NA')
    by_month_rows: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in clean_rows:
        by_month_rows[r["month"]].append(r)

    monthly_kpis = []
    for m in sorted(by_month_rows.keys()):
        mk = _compute_period_kpis(by_month_rows[m], targets)
        mk["month"] = m
        monthly_kpis.append(mk)

    # Monthly-Store pre-aggregated join table
    monthly_store_table, ms_sum_rev = _build_monthly_store_table(clean_rows, targets, context, units)
    all_clean_rev = int(sum((r["revenue"] for r in clean_rows if r["status"] == "COMPLETED"), ZERO))
    gate3_pass = (ms_sum_rev == all_clean_rev)

    # Q3 vs Q4 2025 comparison
    q3_rows = [r for r in clean_rows if r["quarter"] == "2025-Q3"]
    q4_rows = [r for r in clean_rows if r["quarter"] == "2025-Q4"]
    q3_kpi = _compute_period_kpis(q3_rows, targets)
    q4_kpi = _compute_period_kpis(q4_rows, targets)

    def _compare_metric(
        key: str,
        label: str,
        unit: str,
        formula: str,
        level: str,
        is_rate_pp: bool = False,
    ) -> Dict[str, Any]:
        v3 = q3_kpi.get(key)
        v4 = q4_kpi.get(key)
        diff, pct = _delta_pct(
            float(v3) if v3 is not None else None,
            float(v4) if v4 is not None else None,
        )
        return {
            "kpi_key": key,
            "kpi_name": label,
            "unit": unit,
            "formula": formula,
            "level": level,
            "q3_2025": v3,
            "q4_2025": v4,
            "delta": round(diff, 4) if diff is not None else None,
            "delta_unit": "điểm %" if is_rate_pp else unit,
            "qoq_pct": round(pct, 2) if pct is not None else None,
            "zero_denom_rule": "Trả về NA khi mẫu số = 0 hoặc thiếu chỉ tiêu",
        }

    q3_vs_q4_table = [
        _compare_metric("revenue", "Tổng doanh thu (Revenue)", "VNĐ", "SUM(r) trên COMPLETED", "Quý / Tháng–Đơn vị"),
        _compare_metric("cogs", "Tổng giá vốn (COGS)", "VNĐ", "SUM(c) trên COMPLETED", "Quý / Tháng–Đơn vị"),
        _compare_metric("gross_profit", "Tổng lợi nhuận gộp (Gross Profit)", "VNĐ", "SUM(g) = SUM(r - c)", "Quý / Tháng–Đơn vị"),
        _compare_metric("gross_margin_pct", "Biên lợi nhuận gộp (Gross Margin)", "%", "SUM(g) / SUM(r) × 100%", "Tổng hợp (ratio of sums)", is_rate_pp=True),
        _compare_metric("avg_completed_order_value", "Giá trị giao dịch hoàn tất bình quân (AOV)", "VNĐ/đơn", "SUM(r) / COUNT(COMPLETED)", "Giao dịch COMPLETED"),
        _compare_metric("revenue_target", "Chỉ tiêu doanh thu (Target)", "VNĐ", "SUM(revenue_target) theo (month, store_id)", "Tháng–Đơn vị"),
        _compare_metric("target_attainment_pct", "Tỷ lệ hoàn thành chỉ tiêu", "%", "SUM(r) / SUM(revenue_target) × 100%", "Tháng–Đơn vị (ratio of sums)", is_rate_pp=True),
        _compare_metric("support_contact_rate_pct", "Tỷ lệ liên hệ bảo hành (KPI Mục 5)", "%", "COUNT(COMPLETED có ≥1 SUPPORT) / COUNT(COMPLETED) × 100%", "Giao dịch COMPLETED", is_rate_pp=True),
        _compare_metric("weighted_discount_pct", "Chiết khấu gia quyền", "%", "SUM(gross_list - r) / SUM(gross_list) × 100%", "Tổng hợp (ratio of sums)", is_rate_pp=True),
    ]

    result = {
        "overall_2025": overall,
        "has_non_2025_rows": len(rows_other) > 0,
        "non_2025_months": sorted({r["month"] for r in rows_other}),
        "monthly_kpis": monthly_kpis,
        "monthly_store_count": len(monthly_store_table),
        "monthly_store_table": monthly_store_table,
        "q3_2025": q3_kpi,
        "q4_2025": q4_kpi,
        "q3_vs_q4_table": q3_vs_q4_table,
        "gate3_kpi_aggregation": {
            "status": "PASS" if gate3_pass else "STOP",
            "detail": f"Tổng doanh thu cấp tháng–đơn vị = {ms_sum_rev:,} VNĐ khớp clean = {all_clean_rev:,} VNĐ (sai lệch = {ms_sum_rev - all_clean_rev} VNĐ)",
        },
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        write_kpi_outputs(output_dir, result)

    return result


def write_kpi_outputs(output_dir: Path, kpi_result: Dict[str, Any]) -> Dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # kpi_q3_vs_q4.csv
    q_path = output_dir / "kpi_q3_vs_q4.csv"
    q_fields = ["kpi_key", "kpi_name", "unit", "q3_2025", "q4_2025", "delta", "delta_unit", "qoq_pct", "formula", "level", "zero_denom_rule"]
    with open(q_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=q_fields)
        writer.writeheader()
        for row in kpi_result["q3_vs_q4_table"]:
            writer.writerow({k: ("NA" if row[k] is None else row[k]) for k in q_fields})

    # kpi_monthly.csv
    m_path = output_dir / "kpi_monthly.csv"
    m_fields = [
        "month", "total_clean_rows", "completed_count", "revenue", "cogs", "gross_profit",
        "gross_margin_pct", "avg_completed_order_value", "revenue_target", "target_attainment_pct",
        "support_completed_count", "support_contact_rate_pct", "weighted_discount_pct",
    ]
    with open(m_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=m_fields)
        writer.writeheader()
        for row in kpi_result["monthly_kpis"]:
            writer.writerow({k: ("NA" if row.get(k) is None else row.get(k)) for k in m_fields})

    # kpi_monthly_store.csv
    ms_path = output_dir / "kpi_monthly_store.csv"
    ms_fields = [
        "month", "store_id", "unit_name", "region", "total_rows", "completed_count",
        "revenue", "cogs", "gross_profit", "gross_margin_pct", "avg_completed_order_value",
        "revenue_target", "target_attainment_pct", "support_completed_count",
        "support_contact_rate_pct", "promo_index", "operating_days",
    ]
    with open(ms_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=ms_fields)
        writer.writeheader()
        for row in kpi_result["monthly_store_table"]:
            writer.writerow({k: ("NA" if row.get(k) is None else row.get(k)) for k in ms_fields})

    # kpi_summary.json (without giant monthly_store_table duplicated if not needed, keep full cleanly)
    s_path = output_dir / "kpi_summary.json"
    summary_payload = {k: v for k, v in kpi_result.items() if k != "monthly_store_table"}
    with open(s_path, "w", encoding="utf-8") as fh:
        json.dump(summary_payload, fh, ensure_ascii=False, indent=2)

    return {
        "kpi_q3_vs_q4.csv": q_path,
        "kpi_monthly.csv": m_path,
        "kpi_monthly_store.csv": ms_path,
        "kpi_summary.json": s_path,
    }
