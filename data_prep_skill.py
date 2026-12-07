"""Skill 1: Data Preparation, Validation, Deduplication, Quarantine & Safe Join.

Pure Python standard library implementation (0 third-party runtime dependencies)
so it runs identically locally and inside Vercel Serverless Functions.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REQUIRED_COLUMNS: Tuple[str, ...] = (
    "record_id",
    "record_date",
    "store_id",
    "product_id",
    "customer_id",
    "channel",
    "quantity",
    "unit_price",
    "unit_cost",
    "discount_rate",
    "status",
    "warranty_days",
)

VALID_CHANNELS = frozenset({"STORE", "WEB", "MARKETPLACE"})
VALID_STATUSES = frozenset({"COMPLETED", "CANCELLED", "RETURNED"})
ZERO = Decimal("0")
ONE = Decimal("1")


class SchemaValidationError(ValueError):
    """Raised when required columns are missing or schema cannot be mapped."""

    def __init__(self, message: str, missing_columns: Optional[List[str]] = None, source_file: str = ""):
        super().__init__(message)
        self.missing_columns = missing_columns or []
        self.source_file = source_file


class DataIntegrityError(ValueError):
    """Raised when a mandatory quality gate fails (e.g., conflicting duplicate keys)."""


def _round_half_up_int(val: Decimal) -> Decimal:
    return val.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _parse_date(raw: str) -> Optional[str]:
    s = (raw or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            parsed = dt.datetime.strptime(s, fmt)
            # Ensure strict 4-digit year and canonical format
            if fmt == "%Y-%m-%d" and len(s) == 10:
                return parsed.strftime("%Y-%m-%d")
            if fmt == "%d/%m/%Y" and len(s) == 10:
                return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _parse_decimal(raw: str) -> Optional[Decimal]:
    s = (raw or "").strip().replace(",", "")
    if not s:
        return None
    try:
        d = Decimal(s)
        if not d.is_finite():
            return None
        return d
    except InvalidOperation:
        return None


def _parse_int(raw: str) -> Optional[int]:
    d = _parse_decimal(raw)
    if d is None:
        return None
    if d != d.to_integral_value():
        return None
    return int(d)


def _norm_num_for_compare(raw: str) -> str:
    d = _parse_decimal(raw)
    if d is not None:
        return str(d.normalize())
    return (raw or "").strip()


def _read_csv_rows(path_or_text: Any, is_text: bool = False) -> Tuple[List[str], List[Dict[str, str]]]:
    if is_text:
        text = path_or_text.lstrip("\ufeff")
        fh = io.StringIO(text, newline="")
        reader = csv.DictReader(fh)
        headers = list(reader.fieldnames or [])
        rows = list(reader)
        return headers, rows
    with open(path_or_text, "r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = list(reader.fieldnames or [])
        rows = list(reader)
        return headers, rows


def load_schema_mapping(data_dir: Path) -> Dict[str, Dict[str, str]]:
    mapping_path = data_dir / "schema_mapping.json"
    with open(mapping_path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def resolve_column_map(headers: Sequence[str], schema_mapping: Dict[str, Dict[str, str]], source_name: str) -> Dict[str, str]:
    """Map raw CSV headers to standard column names using schema_mapping.json.

    Supports both source_A standard schema and source_B `src_*` schema automatically.
    Raises SchemaValidationError if any required column is missing.
    """
    clean_headers = [h.strip() for h in headers if h is not None]
    header_set = set(clean_headers)

    # Try exact source name first, then any schema definition that matches better
    candidates: List[Dict[str, str]] = []
    if source_name in schema_mapping:
        candidates.append(schema_mapping[source_name])
    for k, v in schema_mapping.items():
        if k != source_name:
            candidates.append(v)

    best_map: Optional[Dict[str, str]] = None
    best_missing: List[str] = list(REQUIRED_COLUMNS)

    for cmap in candidates:
        # cmap is {raw_col: std_col}
        std_to_raw: Dict[str, str] = {}
        for raw_col, std_col in cmap.items():
            if raw_col in header_set:
                std_to_raw[std_col] = raw_col
        missing = [c for c in REQUIRED_COLUMNS if c not in std_to_raw]
        if len(missing) < len(best_missing):
            best_missing = missing
            best_map = std_to_raw
        if not missing:
            return std_to_raw

    raise SchemaValidationError(
        f"Tệp '{source_name}' thiếu cột bắt buộc: {', '.join(best_missing)}. "
        f"Dừng xử lý và giữ nguyên kết quả hợp lệ trước đó.",
        missing_columns=best_missing,
        source_file=source_name,
    )


def load_reference_tables(data_dir: Path) -> Dict[str, Any]:
    """Load and validate uniqueness of units, items, parties, targets, context, events."""
    # Units
    _, unit_rows = _read_csv_rows(data_dir / "units.csv")
    units: Dict[str, Dict[str, str]] = {}
    for r in unit_rows:
        sid = (r["store_id"] or "").strip().upper()
        if sid in units:
            raise DataIntegrityError(f"Duplicate store_id in units.csv: {sid}")
        units[sid] = {
            "store_id": sid,
            "unit_name": (r["unit_name"] or "").strip(),
            "region": (r["region"] or "").strip().upper(),
        }

    # Items
    _, item_rows = _read_csv_rows(data_dir / "items.csv")
    items: Dict[str, Dict[str, Any]] = {}
    for r in item_rows:
        pid = (r["product_id"] or "").strip().upper()
        if pid in items:
            raise DataIntegrityError(f"Duplicate product_id in items.csv: {pid}")
        items[pid] = {
            "product_id": pid,
            "item_name": (r["item_name"] or "").strip(),
            "category": (r["category"] or "").strip().upper(),
            "standard_price": _parse_decimal(r["standard_price"]) or ZERO,
            "sla_days": _parse_int(r["sla_days"]) or 0,
        }

    # Parties
    _, party_rows = _read_csv_rows(data_dir / "parties.csv")
    parties: Dict[str, Dict[str, str]] = {}
    for r in party_rows:
        cid = (r["customer_id"] or "").strip().upper()
        if cid in parties:
            raise DataIntegrityError(f"Duplicate customer_id in parties.csv: {cid}")
        parties[cid] = {
            "customer_id": cid,
            "segment": (r["segment"] or "").strip().upper(),
        }

    # Targets
    _, target_rows = _read_csv_rows(data_dir / "targets.csv")
    targets: Dict[Tuple[str, str], Decimal] = {}
    for r in target_rows:
        m = (r["month"] or "").strip()
        sid = (r["store_id"] or "").strip().upper()
        key = (m, sid)
        if key in targets:
            raise DataIntegrityError(f"Duplicate key in targets.csv: {key}")
        targets[key] = _parse_decimal(r["revenue_target"]) or ZERO

    # Context
    _, ctx_rows = _read_csv_rows(data_dir / "context.csv")
    context: Dict[Tuple[str, str], Dict[str, int]] = {}
    for r in ctx_rows:
        m = (r["month"] or "").strip()
        sid = (r["store_id"] or "").strip().upper()
        key = (m, sid)
        if key in context:
            raise DataIntegrityError(f"Duplicate key in context.csv: {key}")
        context[key] = {
            "promo_index": _parse_int(r["promo_index"]) or 0,
            "operating_days": _parse_int(r["operating_days"]) or 0,
        }

    # Events aggregated to 1 row per record_id BEFORE joining
    events_agg: Dict[str, Dict[str, Any]] = {}
    event_rows_total = 0
    with open(data_dir / "events.csv", "r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            event_rows_total += 1
            rid = (r["record_id"] or "").strip().upper()
            etype = (r["event_type"] or "").strip().upper()
            score = _parse_decimal(r["event_score"])
            entry = events_agg.get(rid)
            if entry is None:
                entry = {"event_count": 0, "support_count": 0, "score_sum": ZERO, "score_n": 0}
                events_agg[rid] = entry
            entry["event_count"] += 1
            if etype == "SUPPORT":
                entry["support_count"] += 1
            if score is not None:
                entry["score_sum"] += score
                entry["score_n"] += 1

    for rid, entry in events_agg.items():
        if entry["score_n"] > 0:
            entry["event_score_mean"] = float(entry["score_sum"] / Decimal(entry["score_n"]))
        else:
            entry["event_score_mean"] = None

    return {
        "units": units,
        "items": items,
        "parties": parties,
        "targets": targets,
        "context": context,
        "events_agg": events_agg,
        "event_rows_total": event_rows_total,
    }


def _extract_standard_raw(row: Dict[str, str], std_to_raw: Dict[str, str], source_file: str, source_row: int) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "source_file": source_file,
        "source_row": source_row,
    }
    for col in REQUIRED_COLUMNS:
        raw_val = row.get(std_to_raw[col], "")
        out[col] = "" if raw_val is None else str(raw_val)
    return out


def _business_signature(rec: Dict[str, Any]) -> Tuple[str, ...]:
    d_norm = _parse_date(rec["record_date"]) or rec["record_date"].strip()
    return (
        d_norm,
        rec["store_id"].strip().upper(),
        rec["product_id"].strip().upper(),
        rec["customer_id"].strip().upper(),
        rec["channel"].strip().upper(),
        _norm_num_for_compare(rec["quantity"]),
        _norm_num_for_compare(rec["unit_price"]),
        _norm_num_for_compare(rec["unit_cost"]),
        _norm_num_for_compare(rec["discount_rate"]),
        rec["status"].strip().upper(),
        _norm_num_for_compare(rec["warranty_days"]),
    )


def _compute_iqr_threshold(values: List[float]) -> Tuple[float, float, float, float]:
    """Compute P25, P75, IQR, upper_fence using linear interpolation (same as pandas quantile)."""
    if not values:
        return 0.0, 0.0, 0.0, 0.0
    s = sorted(values)
    n = len(s)

    def _pct(p: float) -> float:
        pos = p * (n - 1)
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return s[lo]
        return s[lo] + (s[hi] - s[lo]) * (pos - lo)

    p25 = _pct(0.25)
    p75 = _pct(0.75)
    iqr = p75 - p25
    return p25, p75, iqr, p75 + 1.5 * iqr


def run_data_prep(
    data_dir: Path,
    transaction_sources: Optional[List[Tuple[str, Any, bool]]] = None,
    schema_mapping: Optional[Dict[str, Dict[str, str]]] = None,
    refs: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute Skill 1: Ingest -> Standardize -> Deduplicate -> Quarantine -> Safe Join.

    Args:
        data_dir: Path to Du_lieu/De_01 containing reference tables and schema_mapping.json.
        transaction_sources: List of (source_name, path_or_csv_text, is_text).
            Defaults to source_A.csv + source_B.csv from data_dir.
        schema_mapping: Optional pre-loaded schema_mapping dict.
        refs: Optional pre-loaded reference tables dict.
        output_dir: If provided, writes clean.csv, quarantine.csv, duplicates.csv, quality_report.json.
    """
    data_dir = Path(data_dir)
    if schema_mapping is None:
        schema_mapping = load_schema_mapping(data_dir)
    if refs is None:
        refs = load_reference_tables(data_dir)

    if transaction_sources is None:
        transaction_sources = [
            ("source_A.csv", data_dir / "source_A.csv", False),
            ("source_B.csv", data_dir / "source_B.csv", False),
        ]

    # Step 1: Read & Schema-Validate ALL sources before mutating anything (Gate 0: Fail-safe)
    raw_records: List[Dict[str, Any]] = []
    source_stats: Dict[str, int] = {}
    for src_name, src_obj, is_text in transaction_sources:
        headers, rows = _read_csv_rows(src_obj, is_text=is_text)
        std_to_raw = resolve_column_map(headers, schema_mapping, src_name)
        source_stats[src_name] = len(rows)
        for idx, row in enumerate(rows, start=1):
            raw_records.append(_extract_standard_raw(row, std_to_raw, src_name, idx))

    raw_rows_count = len(raw_records)

    # Step 2: Standardization & Deduplication by normalized record_id
    # Group non-empty record_ids to check conflicting duplicates per Rule 2
    seen_by_id: Dict[str, Dict[str, Any]] = {}
    seen_sig_by_id: Dict[str, Tuple[str, ...]] = {}
    conflicting_ids: set = set()
    all_by_id: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for rec in raw_records:
        rid = rec["record_id"].strip().upper()
        if rid:
            all_by_id[rid].append(rec)

    deduped_candidates: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []
    quarantine: List[Dict[str, Any]] = []
    reason_counter: Counter = Counter()

    for rec in raw_records:
        rid = rec["record_id"].strip().upper()
        if not rid:
            # Missing record_id goes directly to quarantine validation
            deduped_candidates.append(rec)
            continue

        sig = _business_signature(rec)
        if rid not in seen_by_id:
            seen_by_id[rid] = rec
            seen_sig_by_id[rid] = sig
        else:
            if sig != seen_sig_by_id[rid]:
                conflicting_ids.add(rid)

    # Resolve duplicates vs conflicting duplicates
    emitted_first: set = set()
    for rec in raw_records:
        rid = rec["record_id"].strip().upper()
        if not rid:
            # Already handled below in validation
            continue
        if rid in conflicting_ids:
            qrec = dict(rec)
            qrec["reason"] = "CONFLICTING_DUPLICATE_RECORD_ID"
            quarantine.append(qrec)
            reason_counter["CONFLICTING_DUPLICATE_RECORD_ID"] += 1
        elif rid not in emitted_first:
            emitted_first.add(rid)
            deduped_candidates.append(rec)
        else:
            drec = dict(rec)
            first_rec = seen_by_id[rid]
            drec["record_id"] = rid
            drec["kept_source_file"] = first_rec["source_file"]
            drec["kept_source_row"] = first_rec["source_row"]
            drec["reason"] = "EXACT_DUPLICATE_RECORD_ID"
            duplicates.append(drec)

    # Step 3: Rule-based Validation & Quarantine (Rule 3)
    units = refs["units"]
    items = refs["items"]
    parties = refs["parties"]
    events_agg = refs["events_agg"]

    clean_rows: List[Dict[str, Any]] = []
    for rec in deduped_candidates:
        reasons: List[str] = []

        rid = rec["record_id"].strip().upper()
        if not rid:
            reasons.append("MISSING_RECORD_ID")

        rdate = _parse_date(rec["record_date"])
        if rdate is None:
            reasons.append("INVALID_DATE")

        sid = rec["store_id"].strip().upper()
        if not sid:
            reasons.append("MISSING_STORE_ID")
        elif sid not in units:
            reasons.append("INVALID_STORE_ID_FK")

        pid = rec["product_id"].strip().upper()
        if not pid:
            reasons.append("MISSING_PRODUCT_ID")
        elif pid not in items:
            reasons.append("INVALID_PRODUCT_ID_FK")

        cid = rec["customer_id"].strip().upper()
        if not cid:
            reasons.append("MISSING_CUSTOMER_ID")
        elif cid not in parties:
            reasons.append("INVALID_CUSTOMER_ID_FK")

        channel = rec["channel"].strip().upper()
        if channel not in VALID_CHANNELS:
            reasons.append("INVALID_CHANNEL")

        status = rec["status"].strip().upper()
        if status not in VALID_STATUSES:
            reasons.append("INVALID_STATUS")

        qty = _parse_int(rec["quantity"])
        if qty is None:
            reasons.append("INVALID_QUANTITY_TYPE")
        elif qty <= 0:
            reasons.append("NON_POSITIVE_QUANTITY")

        uprice = _parse_decimal(rec["unit_price"])
        if uprice is None:
            reasons.append("INVALID_UNIT_PRICE_TYPE")
        elif uprice < ZERO:
            reasons.append("NEGATIVE_UNIT_PRICE")

        ucost = _parse_decimal(rec["unit_cost"])
        if ucost is None:
            reasons.append("INVALID_UNIT_COST_TYPE")
        elif ucost < ZERO:
            reasons.append("NEGATIVE_UNIT_COST")

        disc = _parse_decimal(rec["discount_rate"])
        if disc is None:
            reasons.append("INVALID_DISCOUNT_RATE_TYPE")
        elif disc < ZERO or disc > ONE:
            reasons.append("DISCOUNT_RATE_OUT_OF_RANGE")

        wdays = _parse_int(rec["warranty_days"])
        if wdays is None:
            reasons.append("INVALID_WARRANTY_DAYS_TYPE")
        elif wdays < 0:
            reasons.append("NEGATIVE_WARRANTY_DAYS")

        if reasons:
            qrec = dict(rec)
            qrec["reason"] = ";".join(reasons)
            quarantine.append(qrec)
            for rs in reasons:
                reason_counter[rs] += 1
            continue

        # Valid clean record -> compute exact financial metrics using Decimal ROUND_HALF_UP
        assert rdate is not None and qty is not None and uprice is not None and ucost is not None and disc is not None and wdays is not None
        month = rdate[:7]
        year = int(rdate[:4])
        m_num = int(rdate[5:7])
        quarter = f"{year}-Q{(m_num - 1) // 3 + 1}"

        if status == "COMPLETED":
            gross_list = Decimal(qty) * uprice
            rev = _round_half_up_int(gross_list * (ONE - disc))
            cogs = _round_half_up_int(Decimal(qty) * ucost)
            gp = rev - cogs
            gm = float(gp / rev) if rev > ZERO else None
        else:
            gross_list = ZERO
            rev = ZERO
            cogs = ZERO
            gp = ZERO
            gm = None

        clean_rows.append(
            {
                "record_id": rid,
                "record_date": rdate,
                "month": month,
                "quarter": quarter,
                "store_id": sid,
                "product_id": pid,
                "customer_id": cid,
                "channel": channel,
                "quantity": qty,
                "unit_price": uprice,
                "unit_cost": ucost,
                "discount_rate": disc,
                "status": status,
                "warranty_days": wdays,
                "gross_list_value": gross_list,
                "revenue": rev,
                "cogs": cogs,
                "gross_profit": gp,
                "gross_margin": gm,
                "source_file": rec["source_file"],
                "source_row": rec["source_row"],
            }
        )

    # Gate 1: Row reconciliation check
    clean_count = len(clean_rows)
    quarantine_count = len(quarantine)
    duplicate_count = len(duplicates)
    gate1_pass = raw_rows_count == (clean_count + quarantine_count + duplicate_count) and len(conflicting_ids) == 0

    # Pre-join metrics for Gate 2
    pre_join_rows = clean_count
    pre_join_rev = sum((r["revenue"] for r in clean_rows), ZERO)

    # Step 4: Flag valid outliers (Rule 4: KEEP them, never drop just because large)
    comp_revs = [float(r["revenue"]) for r in clean_rows if r["status"] == "COMPLETED"]
    p25_r, p75_r, iqr_r, upper_fence_r = _compute_iqr_threshold(comp_revs)
    outliers_retained: List[Dict[str, Any]] = []

    # Step 5: Safe Many-to-One Join with Reference Tables + Pre-Aggregated Events
    for r in clean_rows:
        u = units[r["store_id"]]
        it = items[r["product_id"]]
        pt = parties[r["customer_id"]]
        ev = events_agg.get(r["record_id"])

        r["unit_name"] = u["unit_name"]
        r["region"] = u["region"]
        r["item_name"] = it["item_name"]
        r["category"] = it["category"]
        r["standard_price"] = it["standard_price"]
        r["segment"] = pt["segment"]

        if ev is not None:
            r["event_count"] = ev["event_count"]
            r["support_count"] = ev["support_count"]
            r["has_support"] = 1 if ev["support_count"] > 0 else 0
            r["event_score_mean"] = ev["event_score_mean"]
        else:
            r["event_count"] = 0
            r["support_count"] = 0
            r["has_support"] = 0
            r["event_score_mean"] = None

        is_outlier = r["status"] == "COMPLETED" and float(r["revenue"]) > upper_fence_r
        r["is_revenue_outlier"] = is_outlier
        if is_outlier:
            outliers_retained.append(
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
                    "gross_margin": round(r["gross_margin"], 6) if r["gross_margin"] is not None else None,
                    "source_file": r["source_file"],
                    "source_row": r["source_row"],
                }
            )

    outliers_retained.sort(key=lambda x: x["revenue"], reverse=True)

    # Gate 2: Post-join integrity check (no row inflation, no revenue inflation, unique record_id)
    post_join_rows = len(clean_rows)
    post_join_rev = sum((r["revenue"] for r in clean_rows), ZERO)
    unique_clean_ids = len({r["record_id"] for r in clean_rows})
    gate2_pass = (
        post_join_rows == pre_join_rows
        and post_join_rev == pre_join_rev
        and unique_clean_ids == post_join_rows
    )

    # Count events on quarantined records (to prove they were NOT pulled back)
    quarantined_ids = {q["record_id"].strip().upper() for q in quarantine if q["record_id"].strip()}
    events_on_quarantined = sum(1 for qid in quarantined_ids if qid in events_agg)

    status_counts = Counter(r["status"] for r in clean_rows)
    quarantine_reason_breakdown = [
        {"reason": k, "count": v} for k, v in reason_counter.most_common()
    ]
    # Also exact combo breakdown
    combo_counter = Counter(q["reason"] for q in quarantine)
    quarantine_combo_breakdown = [
        {"reason_combo": k, "count": v} for k, v in combo_counter.most_common()
    ]

    quality_report = {
        "source_counts": source_stats,
        "raw_rows": raw_rows_count,
        "clean_rows": clean_count,
        "quarantine_rows": quarantine_count,
        "duplicate_rows": duplicate_count,
        "conflicting_duplicate_ids": len(conflicting_ids),
        "reconciliation_diff": raw_rows_count - (clean_count + quarantine_count + duplicate_count),
        "clean_status_counts": dict(status_counts),
        "pre_join_rows": pre_join_rows,
        "post_join_rows": post_join_rows,
        "pre_join_revenue": int(pre_join_rev),
        "post_join_revenue": int(post_join_rev),
        "join_revenue_diff": int(post_join_rev - pre_join_rev),
        "event_rows_raw": refs["event_rows_total"],
        "events_unique_record_ids": len(events_agg),
        "events_on_quarantined_excluded": events_on_quarantined,
        "outlier_rule": "IQR upper fence on COMPLETED revenue (P75 + 1.5*IQR), retained per Rule 4",
        "outlier_upper_fence": round(upper_fence_r, 2),
        "outliers_retained_count": len(outliers_retained),
        "top_outliers": outliers_retained[:15],
        "quarantine_reasons": quarantine_reason_breakdown,
        "quarantine_reason_combos": quarantine_combo_breakdown,
        "gates": {
            "gate1_row_reconciliation": {
                "status": "PASS" if gate1_pass else "STOP",
                "detail": f"{raw_rows_count:,} raw = {clean_count:,} clean + {quarantine_count:,} quarantine + {duplicate_count:,} duplicates (diff={raw_rows_count - (clean_count + quarantine_count + duplicate_count)})",
            },
            "gate2_join_integrity": {
                "status": "PASS" if gate2_pass else "STOP",
                "detail": f"Rows {pre_join_rows:,} -> {post_join_rows:,}; Revenue {int(pre_join_rev):,} -> {int(post_join_rev):,} VNĐ (diff={int(post_join_rev - pre_join_rev)} VNĐ)",
            },
        },
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        write_data_prep_outputs(output_dir, clean_rows, quarantine, duplicates, quality_report)

    return {
        "clean_rows": clean_rows,
        "quarantine_rows": quarantine,
        "duplicate_rows": duplicates,
        "quality_report": quality_report,
        "refs": refs,
    }


CLEAN_EXPORT_FIELDS = [
    "record_id", "record_date", "month", "quarter", "store_id", "unit_name", "region",
    "product_id", "item_name", "category", "customer_id", "segment", "channel",
    "quantity", "unit_price", "unit_cost", "discount_rate", "status", "warranty_days",
    "revenue", "cogs", "gross_profit", "gross_margin",
    "event_count", "support_count", "has_support", "event_score_mean",
    "is_revenue_outlier", "source_file", "source_row",
]


def write_data_prep_outputs(
    output_dir: Path,
    clean_rows: List[Dict[str, Any]],
    quarantine_rows: List[Dict[str, Any]],
    duplicate_rows: List[Dict[str, Any]],
    quality_report: Dict[str, Any],
) -> Dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    clean_path = output_dir / "clean.csv"
    with open(clean_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CLEAN_EXPORT_FIELDS)
        writer.writeheader()
        for r in clean_rows:
            writer.writerow(
                {
                    "record_id": r["record_id"],
                    "record_date": r["record_date"],
                    "month": r["month"],
                    "quarter": r["quarter"],
                    "store_id": r["store_id"],
                    "unit_name": r["unit_name"],
                    "region": r["region"],
                    "product_id": r["product_id"],
                    "item_name": r["item_name"],
                    "category": r["category"],
                    "customer_id": r["customer_id"],
                    "segment": r["segment"],
                    "channel": r["channel"],
                    "quantity": r["quantity"],
                    "unit_price": str(r["unit_price"]),
                    "unit_cost": str(r["unit_cost"]),
                    "discount_rate": str(r["discount_rate"]),
                    "status": r["status"],
                    "warranty_days": r["warranty_days"],
                    "revenue": int(r["revenue"]),
                    "cogs": int(r["cogs"]),
                    "gross_profit": int(r["gross_profit"]),
                    "gross_margin": "" if r["gross_margin"] is None else f"{r['gross_margin']:.6f}",
                    "event_count": r["event_count"],
                    "support_count": r["support_count"],
                    "has_support": r["has_support"],
                    "event_score_mean": "" if r["event_score_mean"] is None else f"{r['event_score_mean']:.4f}",
                    "is_revenue_outlier": r["is_revenue_outlier"],
                    "source_file": r["source_file"],
                    "source_row": r["source_row"],
                }
            )

    q_fields = ["source_file", "source_row", "reason"] + list(REQUIRED_COLUMNS)
    q_path = output_dir / "quarantine.csv"
    with open(q_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=q_fields, extrasaction="ignore")
        writer.writeheader()
        for q in quarantine_rows:
            writer.writerow(q)

    d_fields = ["source_file", "source_row", "kept_source_file", "kept_source_row", "reason"] + list(REQUIRED_COLUMNS)
    d_path = output_dir / "duplicates.csv"
    with open(d_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=d_fields, extrasaction="ignore")
        writer.writeheader()
        for d in duplicate_rows:
            writer.writerow(d)

    rep_path = output_dir / "quality_report.json"
    with open(rep_path, "w", encoding="utf-8") as fh:
        json.dump(quality_report, fh, ensure_ascii=False, indent=2)

    return {
        "clean.csv": clean_path,
        "quarantine.csv": q_path,
        "duplicates.csv": d_path,
        "quality_report.json": rep_path,
    }
