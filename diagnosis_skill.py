"""Skill 4: Q3 vs Q4 2025 Gross Profit Variance Diagnosis & Contribution Decomposition.

Pure Python standard library implementation with exact Decimal reconciliation (0 VNĐ diff).
Computes:
- Revenue Effect vs Margin Effect decomposition of ΔGP (Q4 - Q3)
- Independent non-overlapping dimension breakdowns:
  1. channel (STORE, WEB, MARKETPLACE)
  2. category (PHONE, LAPTOP, ACCESSORY, HOME_DEVICE)
  3. region (BAC, TRUNG, NAM) + store_id (all 30 stores, top 10 drops)
  4. segment (NEW, REGULAR, PRIORITY)
  5. Cross-cut hotspot: region × channel (for NAM × MARKETPLACE deep-dive)
- Root cause metrics: weighted discount rate, cost-to-list-price ratio, promo_index Q3 vs Q4
- Warranty SUPPORT contact rate & event_score_mean by category (with interpretation warnings)
- Gate 4 reconciliation check (0 VNĐ diff on EVERY independent dimension)
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ZERO = Decimal("0")


def _decompose_dimension(
    q3_rows: List[Dict[str, Any]],
    q4_rows: List[Dict[str, Any]],
    key_fn,
    dim_name: str,
    total_delta_gp: Decimal,
) -> Dict[str, Any]:
    """Decompose Q3 -> Q4 GP variance across non-overlapping groups defined by key_fn."""
    agg3: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"rev": ZERO, "cogs": ZERO, "gp": ZERO, "gl": ZERO, "disc_x_rev": ZERO, "cnt": 0}
    )
    agg4: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"rev": ZERO, "cogs": ZERO, "gp": ZERO, "gl": ZERO, "disc_x_rev": ZERO, "cnt": 0}
    )

    for r in q3_rows:
        if r["status"] != "COMPLETED":
            continue
        k = key_fn(r)
        e = agg3[k]
        e["rev"] += r["revenue"]
        e["cogs"] += r["cogs"]
        e["gp"] += r["gross_profit"]
        e["gl"] += r["gross_list_value"]
        e["disc_x_rev"] += r["discount_rate"] * r["revenue"]
        e["cnt"] += 1

    for r in q4_rows:
        if r["status"] != "COMPLETED":
            continue
        k = key_fn(r)
        e = agg4[k]
        e["rev"] += r["revenue"]
        e["cogs"] += r["cogs"]
        e["gp"] += r["gross_profit"]
        e["gl"] += r["gross_list_value"]
        e["disc_x_rev"] += r["discount_rate"] * r["revenue"]
        e["cnt"] += 1

    all_keys = sorted(set(agg3.keys()) | set(agg4.keys()))
    total_rev3 = sum((v["rev"] for v in agg3.values()), ZERO)
    total_rev4 = sum((v["rev"] for v in agg4.values()), ZERO)

    rows_out: List[Dict[str, Any]] = []
    sum_delta_gp = ZERO

    for k in all_keys:
        e3 = agg3[k]
        e4 = agg4[k]
        r3, gp3, c3, gl3 = e3["rev"], e3["gp"], e3["cogs"], e3["gl"]
        r4, gp4, c4, gl4 = e4["rev"], e4["gp"], e4["cogs"], e4["gl"]
        d_rev = r4 - r3
        d_gp = gp4 - gp3
        sum_delta_gp += d_gp

        gm3 = float(gp3 / r3) * 100.0 if r3 > ZERO else None
        gm4 = float(gp4 / r4) * 100.0 if r4 > ZERO else None
        disc3 = float(e3["disc_x_rev"] / r3) * 100.0 if r3 > ZERO else None
        disc4 = float(e4["disc_x_rev"] / r4) * 100.0 if r4 > ZERO else None
        c2l3 = float(c3 / gl3) * 100.0 if gl3 > ZERO else None
        c2l4 = float(c4 / gl4) * 100.0 if gl4 > ZERO else None
        share3 = float(r3 / total_rev3) * 100.0 if total_rev3 > ZERO else None
        share4 = float(r4 / total_rev4) * 100.0 if total_rev4 > ZERO else None

        # Symmetric Shapley / Midpoint decomposition:
        # Revenue effect = (R4 - R3) * (GM3 + GM4) / 2
        # Margin effect  = (GM4 - GM3) * (R3 + R4) / 2
        if r3 > ZERO and r4 > ZERO:
            gm3_dec = gp3 / r3
            gm4_dec = gp4 / r4
            rev_eff = (r4 - r3) * (gm3_dec + gm4_dec) / Decimal("2")
            margin_eff = (gm4_dec - gm3_dec) * (r3 + r4) / Decimal("2")
        else:
            rev_eff = d_gp
            margin_eff = ZERO

        contrib_pct = float(d_gp / total_delta_gp) * 100.0 if total_delta_gp != ZERO else None
        rev_qoq_pct = float(d_rev / r3) * 100.0 if r3 > ZERO else None
        gp_qoq_pct = float(d_gp / gp3) * 100.0 if gp3 != ZERO else None

        rows_out.append(
            {
                "group": k,
                "completed_q3": e3["cnt"],
                "completed_q4": e4["cnt"],
                "revenue_q3": int(r3),
                "revenue_q4": int(r4),
                "delta_revenue": int(d_rev),
                "revenue_qoq_pct": round(rev_qoq_pct, 2) if rev_qoq_pct is not None else None,
                "revenue_share_q3_pct": round(share3, 2) if share3 is not None else None,
                "revenue_share_q4_pct": round(share4, 2) if share4 is not None else None,
                "revenue_share_delta_pp": round(share4 - share3, 2) if (share3 is not None and share4 is not None) else None,
                "gp_q3": int(gp3),
                "gp_q4": int(gp4),
                "delta_gp": int(d_gp),
                "gp_qoq_pct": round(gp_qoq_pct, 2) if gp_qoq_pct is not None else None,
                "contribution_to_total_delta_gp_pct": round(contrib_pct, 2) if contrib_pct is not None else None,
                "gm_q3_pct": round(gm3, 2) if gm3 is not None else None,
                "gm_q4_pct": round(gm4, 2) if gm4 is not None else None,
                "gm_delta_pp": round(gm4 - gm3, 2) if (gm3 is not None and gm4 is not None) else None,
                "discount_q3_pct": round(disc3, 2) if disc3 is not None else None,
                "discount_q4_pct": round(disc4, 2) if disc4 is not None else None,
                "discount_delta_pp": round(disc4 - disc3, 2) if (disc3 is not None and disc4 is not None) else None,
                "cost_to_list_q3_pct": round(c2l3, 2) if c2l3 is not None else None,
                "cost_to_list_q4_pct": round(c2l4, 2) if c2l4 is not None else None,
                "cost_to_list_delta_pp": round(c2l4 - c2l3, 2) if (c2l3 is not None and c2l4 is not None) else None,
                "revenue_effect": round(float(rev_eff), 2),
                "margin_effect": round(float(margin_eff), 2),
            }
        )

    # Sort by most negative delta_gp first (largest negative impact on GP)
    rows_out.sort(key=lambda x: x["delta_gp"])
    reconcil_diff = int(sum_delta_gp - total_delta_gp)

    return {
        "dimension": dim_name,
        "rows": rows_out,
        "sum_delta_gp": int(sum_delta_gp),
        "total_delta_gp": int(total_delta_gp),
        "reconciliation_diff_vnd": reconcil_diff,
        "reconciled": reconcil_diff == 0,
    }


def _compute_promo_index_by_region(
    refs: Dict[str, Any],
) -> Dict[str, Dict[str, float]]:
    context = refs["context"]
    units = refs["units"]
    q3_months = {"2025-07", "2025-08", "2025-09"}
    q4_months = {"2025-10", "2025-11", "2025-12"}
    reg_vals: Dict[str, Dict[str, List[int]]] = defaultdict(lambda: {"q3": [], "q4": []})
    for (m, sid), ctx in context.items():
        if sid not in units:
            continue
        reg = units[sid]["region"]
        if m in q3_months:
            reg_vals[reg]["q3"].append(ctx["promo_index"])
        elif m in q4_months:
            reg_vals[reg]["q4"].append(ctx["promo_index"])
    out: Dict[str, Dict[str, float]] = {}
    for reg, d in sorted(reg_vals.items()):
        m3 = sum(d["q3"]) / len(d["q3"]) if d["q3"] else 0.0
        m4 = sum(d["q4"]) / len(d["q4"]) if d["q4"] else 0.0
        out[reg] = {
            "promo_index_q3_mean": round(m3, 2),
            "promo_index_q4_mean": round(m4, 2),
            "delta": round(m4 - m3, 2),
        }
    return out


def _compute_warranty_by_category(clean_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows_2025 = [r for r in clean_rows if r["month"].startswith("2025-")]
    target_rows = rows_2025 if rows_2025 else clean_rows
    completed = [r for r in target_rows if r["status"] == "COMPLETED"]

    cat_agg: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"completed": 0, "support": 0, "score_sum": 0.0, "score_n": 0, "q3_comp": 0, "q3_sup": 0, "q4_comp": 0, "q4_sup": 0}
    )
    for r in completed:
        c = r["category"]
        e = cat_agg[c]
        e["completed"] += 1
        e["support"] += r["has_support"]
        if r["event_score_mean"] is not None:
            e["score_sum"] += r["event_score_mean"]
            e["score_n"] += 1
        if r["quarter"] == "2025-Q3":
            e["q3_comp"] += 1
            e["q3_sup"] += r["has_support"]
        elif r["quarter"] == "2025-Q4":
            e["q4_comp"] += 1
            e["q4_sup"] += r["has_support"]

    out = []
    for c in sorted(cat_agg.keys()):
        e = cat_agg[c]
        rate = e["support"] / e["completed"] * 100.0 if e["completed"] > 0 else None
        q3_rate = e["q3_sup"] / e["q3_comp"] * 100.0 if e["q3_comp"] > 0 else None
        q4_rate = e["q4_sup"] / e["q4_comp"] * 100.0 if e["q4_comp"] > 0 else None
        score_mean = e["score_sum"] / e["score_n"] if e["score_n"] > 0 else None
        out.append(
            {
                "category": c,
                "completed_count": e["completed"],
                "support_completed_count": e["support"],
                "support_contact_rate_pct": round(rate, 2) if rate is not None else None,
                "q3_support_rate_pct": round(q3_rate, 2) if q3_rate is not None else None,
                "q4_support_rate_pct": round(q4_rate, 2) if q4_rate is not None else None,
                "event_score_mean": round(score_mean, 4) if score_mean is not None else None,
                "records_with_score": e["score_n"],
            }
        )
    out.sort(key=lambda x: (x["support_contact_rate_pct"] or 0), reverse=True)
    return out


def run_diagnosis(
    clean_rows: List[Dict[str, Any]],
    refs: Dict[str, Any],
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute Skill 4: Q3 vs Q4 2025 GP variance decomposition & hypothesis verification."""
    q3_rows = [r for r in clean_rows if r["quarter"] == "2025-Q3"]
    q4_rows = [r for r in clean_rows if r["quarter"] == "2025-Q4"]

    q3_comp = [r for r in q3_rows if r["status"] == "COMPLETED"]
    q4_comp = [r for r in q4_rows if r["status"] == "COMPLETED"]

    rev3 = sum((r["revenue"] for r in q3_comp), ZERO)
    rev4 = sum((r["revenue"] for r in q4_comp), ZERO)
    gp3 = sum((r["gross_profit"] for r in q3_comp), ZERO)
    gp4 = sum((r["gross_profit"] for r in q4_comp), ZERO)
    total_delta_gp = gp4 - gp3
    total_delta_rev = rev4 - rev3

    # Overall Revenue Effect vs Margin Effect (Symmetric Shapley/Midpoint identity)
    if rev3 > ZERO and rev4 > ZERO and total_delta_gp != ZERO:
        gm3_dec = gp3 / rev3
        gm4_dec = gp4 / rev4
        rev_effect = (rev4 - rev3) * (gm3_dec + gm4_dec) / Decimal("2")
        margin_effect = (gm4_dec - gm3_dec) * (rev3 + rev4) / Decimal("2")
        rev_effect_share = float(rev_effect / total_delta_gp) * 100.0
        margin_effect_share = float(margin_effect / total_delta_gp) * 100.0
    else:
        rev_effect = ZERO
        margin_effect = ZERO
        rev_effect_share = None
        margin_effect_share = None

    by_channel = _decompose_dimension(q3_rows, q4_rows, lambda r: r["channel"], "channel", total_delta_gp)
    by_category = _decompose_dimension(q3_rows, q4_rows, lambda r: r["category"], "category", total_delta_gp)
    by_region = _decompose_dimension(q3_rows, q4_rows, lambda r: r["region"], "region", total_delta_gp)
    by_store = _decompose_dimension(q3_rows, q4_rows, lambda r: f"{r['store_id']} ({r['region']})", "store", total_delta_gp)
    by_segment = _decompose_dimension(q3_rows, q4_rows, lambda r: r["segment"], "segment", total_delta_gp)
    by_region_channel = _decompose_dimension(q3_rows, q4_rows, lambda r: f"{r['region']} × {r['channel']}", "region_x_channel", total_delta_gp)
    by_category_channel = _decompose_dimension(q3_rows, q4_rows, lambda r: f"{r['category']} × {r['channel']}", "category_x_channel", total_delta_gp)

    all_reconciled = all(
        d["reconciled"]
        for d in (by_channel, by_category, by_region, by_store, by_segment, by_region_channel, by_category_channel)
    )

    promo_by_region = _compute_promo_index_by_region(refs)
    warranty_by_category = _compute_warranty_by_category(clean_rows)

    result = {
        "q3_revenue": int(rev3),
        "q4_revenue": int(rev4),
        "delta_revenue": int(total_delta_rev),
        "delta_revenue_pct": round(float(total_delta_rev / rev3) * 100.0, 2) if rev3 > ZERO else None,
        "q3_gp": int(gp3),
        "q4_gp": int(gp4),
        "delta_gp": int(total_delta_gp),
        "delta_gp_pct": round(float(total_delta_gp / gp3) * 100.0, 2) if gp3 != ZERO else None,
        "q3_gm_pct": round(float(gp3 / rev3) * 100.0, 4) if rev3 > ZERO else None,
        "q4_gm_pct": round(float(gp4 / rev4) * 100.0, 4) if rev4 > ZERO else None,
        "volume_margin_bridge": {
            "revenue_effect_vnd": round(float(rev_effect), 2),
            "margin_effect_vnd": round(float(margin_effect), 2),
            "revenue_effect_share_pct": round(rev_effect_share, 2) if rev_effect_share is not None else None,
            "margin_effect_share_pct": round(margin_effect_share, 2) if margin_effect_share is not None else None,
            "bridge_diff_vnd": round(float((rev_effect + margin_effect) - total_delta_gp), 6),
        },
        "dimensions": {
            "channel": by_channel,
            "category": by_category,
            "region": by_region,
            "store": by_store,
            "segment": by_segment,
            "region_x_channel": by_region_channel,
            "category_x_channel": by_category_channel,
        },
        "promo_index_by_region": promo_by_region,
        "warranty_by_category": warranty_by_category,
        "interpretation_warnings": [
            "Không cộng gộp phân rã của 2 chiều phân tích khác nhau (ví dụ: không cộng đóng góp của MARKETPLACE + NAM + PHONE) vì mỗi chiều đều phân rã độc lập 100% biến động tổng ΔGP.",
            "Doanh thu và giá vốn theo quy ước giả lập không bao gồm VAT; lợi nhuận gộp chưa trừ chi phí cố định (mặt bằng, lương, vận hành).",
            "Sự kiện SUPPORT ghi nhận liên hệ sau bán (hỏi đáp, cài đặt, tra cứu bảo hành...), KHÔNG đồng nghĩa lỗi kỹ thuật sản phẩm.",
            "event_score là điểm giả lập mã hóa 1–5; KHÔNG dùng để đánh giá hiệu suất cá nhân nhân viên.",
        ],
        "gate4_diagnosis_reconciliation": {
            "status": "PASS" if all_reconciled else "STOP",
            "detail": (
                f"Toàn bộ 7 chiều phân rã độc lập (Kênh, Nhóm SP, Vùng, Cửa hàng, Phân khúc, Vùng×Kênh, NhómSP×Kênh) "
                f"đều khớp ΔGP = {int(total_delta_gp):,} VNĐ với sai lệch = 0 VNĐ."
                if all_reconciled
                else "Phát hiện sai lệch đối soát giữa tổng các nhóm và biến động tổng ΔGP!"
            ),
        },
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        write_diagnosis_outputs(output_dir, result)

    return result


def write_diagnosis_outputs(output_dir: Path, diag_result: Dict[str, Any]) -> Dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    written: Dict[str, Path] = {}

    dim_fields = [
        "group", "completed_q3", "completed_q4", "revenue_q3", "revenue_q4", "delta_revenue", "revenue_qoq_pct",
        "revenue_share_q3_pct", "revenue_share_q4_pct", "revenue_share_delta_pp",
        "gp_q3", "gp_q4", "delta_gp", "gp_qoq_pct", "contribution_to_total_delta_gp_pct",
        "gm_q3_pct", "gm_q4_pct", "gm_delta_pp",
        "discount_q3_pct", "discount_q4_pct", "discount_delta_pp",
        "cost_to_list_q3_pct", "cost_to_list_q4_pct", "cost_to_list_delta_pp",
        "revenue_effect", "margin_effect",
    ]
    for dim_key, dim_obj in diag_result["dimensions"].items():
        fname = f"decomp_{dim_key}.csv"
        fpath = output_dir / fname
        with open(fpath, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=dim_fields)
            writer.writeheader()
            for r in dim_obj["rows"]:
                writer.writerow({k: ("NA" if r.get(k) is None else r.get(k)) for k in dim_fields})
        written[fname] = fpath

    w_path = output_dir / "warranty_by_category.csv"
    w_fields = [
        "category", "completed_count", "support_completed_count", "support_contact_rate_pct",
        "q3_support_rate_pct", "q4_support_rate_pct", "event_score_mean", "records_with_score",
    ]
    with open(w_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=w_fields)
        writer.writeheader()
        for r in diag_result["warranty_by_category"]:
            writer.writerow({k: ("NA" if r.get(k) is None else r.get(k)) for k in w_fields})
    written["warranty_by_category.csv"] = w_path

    j_path = output_dir / "diagnosis_summary.json"
    with open(j_path, "w", encoding="utf-8") as fh:
        json.dump(diag_result, fh, ensure_ascii=False, indent=2)
    written["diagnosis_summary.json"] = j_path

    return written
