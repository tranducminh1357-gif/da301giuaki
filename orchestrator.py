"""Agent Orchestrator: Runs the 4 Skills sequentially with 4 Quality Gates and timing."""

from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from skills.data_prep_skill import (
        SchemaValidationError,
        load_reference_tables,
        load_schema_mapping,
        run_data_prep,
        write_data_prep_outputs,
    )
    from skills.diagnosis_skill import run_diagnosis, write_diagnosis_outputs
    from skills.eda_skill import run_eda
    from skills.kpi_skill import run_kpi, write_kpi_outputs
except ImportError:
    from data_prep_skill import (  # type: ignore[no-redef]
        SchemaValidationError,
        load_reference_tables,
        load_schema_mapping,
        run_data_prep,
        write_data_prep_outputs,
    )
    from diagnosis_skill import run_diagnosis, write_diagnosis_outputs  # type: ignore[no-redef]
    from eda_skill import run_eda  # type: ignore[no-redef]
    from kpi_skill import run_kpi, write_kpi_outputs  # type: ignore[no-redef]


def run_full_pipeline(
    data_dir: Path,
    transaction_sources: Optional[List[Tuple[str, Any, bool]]] = None,
    output_root: Optional[Path] = None,
    export_session_dir: Optional[Path] = None,
    refs_cache: Optional[Dict[str, Any]] = None,
    schema_cache: Optional[Dict[str, Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Run all 4 Skills end-to-end with strict Gate 1-4 checks and exact timing."""
    data_dir = Path(data_dir)
    t_total0 = time.perf_counter()

    if schema_cache is None:
        schema_cache = load_schema_mapping(data_dir)
    if refs_cache is None:
        refs_cache = load_reference_tables(data_dir)

    timings: Dict[str, float] = {}

    # Skill 1: Data Prep
    t0 = time.perf_counter()
    prep_out_dir = (Path(output_root) / "task2") if output_root else None
    prep = run_data_prep(
        data_dir=data_dir,
        transaction_sources=transaction_sources,
        schema_mapping=schema_cache,
        refs=refs_cache,
        output_dir=prep_out_dir,
    )
    timings["data_prep_sec"] = round(time.perf_counter() - t0, 4)

    clean_rows = prep["clean_rows"]
    qr = prep["quality_report"]

    # Skill 2: EDA
    t0 = time.perf_counter()
    eda_out_dir = (Path(output_root) / "task3") if output_root else None
    # If dataset has 2025 rows, run primary EDA on 2025; otherwise run on all clean rows
    has_2025 = any(r["month"].startswith("2025-") for r in clean_rows)
    eda = run_eda(
        clean_rows=clean_rows,
        output_dir=eda_out_dir,
        year_filter="2025-" if has_2025 else None,
    )
    timings["eda_sec"] = round(time.perf_counter() - t0, 4)

    # Skill 3: KPI
    t0 = time.perf_counter()
    kpi_out_dir = (Path(output_root) / "task4") if output_root else None
    kpi = run_kpi(
        clean_rows=clean_rows,
        refs=refs_cache,
        output_dir=kpi_out_dir,
    )
    timings["kpi_sec"] = round(time.perf_counter() - t0, 4)

    # Skill 4: Diagnosis
    t0 = time.perf_counter()
    diag_out_dir = (Path(output_root) / "task4") if output_root else None
    diagnosis = run_diagnosis(
        clean_rows=clean_rows,
        refs=refs_cache,
        output_dir=diag_out_dir,
    )
    timings["diagnosis_sec"] = round(time.perf_counter() - t0, 4)

    # Optional flat session export dir (for /tmp/ downloads on Vercel)
    exported_files: List[str] = []
    if export_session_dir is not None:
        sdir = Path(export_session_dir)
        sdir.mkdir(parents=True, exist_ok=True)
        f1 = write_data_prep_outputs(sdir, prep["clean_rows"], prep["quarantine_rows"], prep["duplicate_rows"], qr)
        f2 = write_kpi_outputs(sdir, kpi)
        f3 = write_diagnosis_outputs(sdir, diagnosis)
        exported_files = sorted(set(list(f1.keys()) + list(f2.keys()) + list(f3.keys())))

    timings["total_sec"] = round(time.perf_counter() - t_total0, 4)

    gates = [
        {
            "gate": "Gate 1 — Đối soát số dòng & Khử trùng",
            "skill": "data_prep_skill",
            "status": qr["gates"]["gate1_row_reconciliation"]["status"],
            "detail": qr["gates"]["gate1_row_reconciliation"]["detail"],
        },
        {
            "gate": "Gate 2 — An toàn phép nối (Không nhân dòng / doanh thu)",
            "skill": "data_prep_skill",
            "status": qr["gates"]["gate2_join_integrity"]["status"],
            "detail": qr["gates"]["gate2_join_integrity"]["detail"],
        },
        {
            "gate": "Gate 3 — Tổng hợp KPI tháng–đơn vị trước khi nối chỉ tiêu",
            "skill": "kpi_skill",
            "status": kpi["gate3_kpi_aggregation"]["status"],
            "detail": kpi["gate3_kpi_aggregation"]["detail"],
        },
        {
            "gate": "Gate 4 — Đối soát phân rã ΔGP Q3 vs Q4 (0 VNĐ mỗi chiều)",
            "skill": "diagnosis_skill",
            "status": diagnosis["gate4_diagnosis_reconciliation"]["status"],
            "detail": diagnosis["gate4_diagnosis_reconciliation"]["detail"],
        },
    ]

    return {
        "timings": timings,
        "gates": gates,
        "all_gates_pass": all(g["status"] == "PASS" for g in gates),
        "quality_report": qr,
        "eda": eda,
        "kpi": {k: v for k, v in kpi.items() if k != "monthly_store_table"},
        "diagnosis": diagnosis,
        "exported_files": exported_files,
        "_clean_rows": clean_rows,
        "_quarantine_rows": prep["quarantine_rows"],
        "_duplicate_rows": prep["duplicate_rows"],
    }


def run_replay_idempotency_test(
    data_dir: Path,
    refs_cache: Optional[Dict[str, Any]] = None,
    schema_cache: Optional[Dict[str, Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Run replay_batch.csv TWICE on a copy of the state (source_A + source_B + replay_batch x1 vs x2).

    Proves idempotency:
    - Run 1 (base + replay x1) and Run 2 (base + replay x2) produce identical clean row count,
      identical valid record_id set, identical total revenue, and identical 2026-01 metrics.
    - Month 2026-01 has target_attainment_pct = None ('NA'), never 0%.
    """
    data_dir = Path(data_dir)
    if schema_cache is None:
        schema_cache = load_schema_mapping(data_dir)
    if refs_cache is None:
        refs_cache = load_reference_tables(data_dir)

    base_sources = [
        ("source_A.csv", data_dir / "source_A.csv", False),
        ("source_B.csv", data_dir / "source_B.csv", False),
    ]
    replay_src = ("replay_batch.csv", data_dir / "replay_batch.csv", False)

    t1 = time.perf_counter()
    res1 = run_full_pipeline(
        data_dir=data_dir,
        transaction_sources=base_sources + [replay_src],
        refs_cache=refs_cache,
        schema_cache=schema_cache,
    )
    dur1 = round(time.perf_counter() - t1, 4)

    t2 = time.perf_counter()
    res2 = run_full_pipeline(
        data_dir=data_dir,
        transaction_sources=base_sources + [replay_src, ("replay_batch_run2.csv", data_dir / "replay_batch.csv", False)],
        refs_cache=refs_cache,
        schema_cache=schema_cache,
    )
    dur2 = round(time.perf_counter() - t2, 4)

    ids1 = {r["record_id"] for r in res1["_clean_rows"]}
    ids2 = {r["record_id"] for r in res2["_clean_rows"]}
    rev1 = res1["quality_report"]["post_join_revenue"]
    rev2 = res2["quality_report"]["post_join_revenue"]

    m2026_1 = next((m for m in res1["kpi"]["monthly_kpis"] if m["month"] == "2026-01"), None)
    m2026_2 = next((m for m in res2["kpi"]["monthly_kpis"] if m["month"] == "2026-01"), None)

    idempotent_pass = (
        ids1 == ids2
        and len(res1["_clean_rows"]) == len(res2["_clean_rows"])
        and rev1 == rev2
        and m2026_1 is not None
        and m2026_2 is not None
        and m2026_1["target_attainment_pct"] is None
        and m2026_2["target_attainment_pct"] is None
        and res1["kpi"]["overall_2025"]["revenue"] == 489445310800
        and res2["kpi"]["overall_2025"]["revenue"] == 489445310800
    )

    return {
        "status": "PASS" if idempotent_pass else "FAIL",
        "idempotent_keys_match": ids1 == ids2,
        "idempotent_revenue_match": rev1 == rev2,
        "historical_2025_unchanged": (
            res1["kpi"]["overall_2025"]["revenue"] == res2["kpi"]["overall_2025"]["revenue"]
        ),
        "month_2026_01_target_attainment": "NA" if (m2026_1 and m2026_1["target_attainment_pct"] is None) else str(m2026_1["target_attainment_pct"]),
        "run1": {
            "label": "Lần 1 (Lịch sử + replay_batch.csv x1)",
            "raw_rows": res1["quality_report"]["raw_rows"],
            "clean_rows": res1["quality_report"]["clean_rows"],
            "quarantine_rows": res1["quality_report"]["quarantine_rows"],
            "duplicate_rows": res1["quality_report"]["duplicate_rows"],
            "unique_valid_record_ids": len(ids1),
            "total_revenue_all": rev1,
            "revenue_2025_only": res1["kpi"]["overall_2025"]["revenue"],
            "month_2026_01_completed": m2026_1["completed_count"] if m2026_1 else 0,
            "month_2026_01_revenue": m2026_1["revenue"] if m2026_1 else 0,
            "month_2026_01_target_attainment": "NA" if (m2026_1 and m2026_1["target_attainment_pct"] is None) else m2026_1["target_attainment_pct"],
            "duration_sec": dur1,
        },
        "run2": {
            "label": "Lần 2 (Lịch sử + replay_batch.csv x2)",
            "raw_rows": res2["quality_report"]["raw_rows"],
            "clean_rows": res2["quality_report"]["clean_rows"],
            "quarantine_rows": res2["quality_report"]["quarantine_rows"],
            "duplicate_rows": res2["quality_report"]["duplicate_rows"],
            "unique_valid_record_ids": len(ids2),
            "total_revenue_all": rev2,
            "revenue_2025_only": res2["kpi"]["overall_2025"]["revenue"],
            "month_2026_01_completed": m2026_2["completed_count"] if m2026_2 else 0,
            "month_2026_01_revenue": m2026_2["revenue"] if m2026_2 else 0,
            "month_2026_01_target_attainment": "NA" if (m2026_2 and m2026_2["target_attainment_pct"] is None) else m2026_2["target_attainment_pct"],
            "duration_sec": dur2,
        },
    }
