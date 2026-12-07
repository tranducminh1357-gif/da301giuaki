"""Task 5 Comprehensive Test Suite (10 Test Cases + Independent 3-KPI Audit)."""

from __future__ import annotations

import csv
import shutil
import sys
import tempfile
import time
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skills.data_prep_skill import (
    SchemaValidationError,
    load_reference_tables,
    load_schema_mapping,
    run_data_prep,
)
from skills.orchestrator import run_full_pipeline, run_replay_idempotency_test

DATA_DIR = ROOT / "Du_lieu" / "De_01"


@pytest.fixture(scope="module")
def full_run():
    return run_full_pipeline(data_dir=DATA_DIR)


def test_01_standardization_dates_numbers_casing(full_run):
    """Test 1: Chuẩn hóa ngày (YYYY-MM-DD & DD/MM/YYYY), số có dấu phẩy, khoảng trắng/chữ hoa và ánh xạ source_B."""
    clean_by_id = {r["record_id"]: r for r in full_run["_clean_rows"]}

    # D01-000007 in source_A has store_id=' u014 '
    assert clean_by_id["D01-000007"]["store_id"] == "U014"
    # D01-000009 in source_A has unit_price='"2,950,000"'
    assert clean_by_id["D01-000009"]["unit_price"] == Decimal("2950000")
    # D01-000006 in source_B has src_record_date='17/09/2025'
    assert clean_by_id["D01-000006"]["record_date"] == "2025-09-17"
    # D01-000008 in source_B has src_status='completed'
    assert clean_by_id["D01-000008"]["status"] == "COMPLETED"


def test_02_exact_duplicate_dedup_and_conflict_guard(full_run):
    """Test 2: Khử 480 bản lặp chính xác có dấu vết + cách ly khi gặp trùng mã khác nội dung."""
    qr = full_run["quality_report"]
    assert qr["duplicate_rows"] == 480
    assert qr["conflicting_duplicate_ids"] == 0
    sample_dup = full_run["_duplicate_rows"][0]
    for col in ("source_file", "source_row", "kept_source_file", "kept_source_row", "reason"):
        assert sample_dup.get(col), f"Missing audit field {col} in duplicate row"

    # Conflict test: same record_id with different unit_price -> must NOT auto-pick, quarantine both
    conflict_csv = (
        "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_price,unit_cost,discount_rate,status,warranty_days\n"
        "CONFLICT-01,2025-05-01,U001,P001,C00001,STORE,1,2950000,2301000,0,COMPLETED,180\n"
        "CONFLICT-01,2025-05-01,U001,P001,C00001,STORE,1,3500000,2301000,0,COMPLETED,180\n"
    )
    res_c = run_data_prep(DATA_DIR, transaction_sources=[("conflict.csv", conflict_csv, True)])
    assert res_c["quality_report"]["clean_rows"] == 0
    assert res_c["quality_report"]["quarantine_rows"] == 2
    assert res_c["quality_report"]["conflicting_duplicate_ids"] == 1
    assert res_c["quality_report"]["gates"]["gate1_row_reconciliation"]["status"] == "STOP"


def test_03_quarantine_rules_and_row_reconciliation(full_run):
    """Test 3: Cách ly đúng 2,880 bản ghi vi phạm & đối soát 48,480 = 45,120 + 2,880 + 480."""
    qr = full_run["quality_report"]
    assert qr["raw_rows"] == 48480
    assert qr["clean_rows"] == 45120
    assert qr["quarantine_rows"] == 2880
    assert qr["duplicate_rows"] == 480
    assert qr["reconciliation_diff"] == 0
    assert qr["gates"]["gate1_row_reconciliation"]["status"] == "PASS"

    q_by_id = {q["record_id"].strip().upper(): q["reason"] for q in full_run["_quarantine_rows"]}
    assert "INVALID_PRODUCT_ID_FK" in q_by_id["D01-000001"]
    assert "NON_POSITIVE_QUANTITY" in q_by_id["D01-000002"]
    assert "INVALID_UNIT_PRICE_TYPE" in q_by_id["D01-000003"]
    assert "INVALID_DATE" in q_by_id["D01-000004"]
    assert "DISCOUNT_RATE_OUT_OF_RANGE" in q_by_id["D01-000005"]


def test_04_valid_outliers_retained(full_run):
    """Test 4: Ngoại lai hợp lệ (đơn hàng lớn) phải được đánh dấu và giữ lại, không xóa vì lớn."""
    outliers = [r for r in full_run["_clean_rows"] if r["is_revenue_outlier"]]
    assert len(outliers) > 0
    max_rev = max(int(r["revenue"]) for r in outliers)
    assert max_rev == 887550000
    assert full_run["eda"]["descriptive_stats"]["max"] == 887550000.0


def test_05_safe_joins_and_events_pre_aggregation(full_run):
    """Test 5: Nối bảng danh mục & events (72,202 dòng) không làm tăng số dòng/doanh thu và không kéo bản ghi cách ly về."""
    qr = full_run["quality_report"]
    assert qr["event_rows_raw"] == 72202
    assert qr["pre_join_rows"] == 45120
    assert qr["post_join_rows"] == 45120
    assert qr["pre_join_revenue"] == 489445310800
    assert qr["post_join_revenue"] == 489445310800
    assert qr["join_revenue_diff"] == 0
    assert qr["events_on_quarantined_excluded"] > 0
    assert qr["gates"]["gate2_join_integrity"]["status"] == "PASS"


def test_06_kpi_formulas_round_half_up_and_zero_denom_na(full_run):
    """Test 6: Kiểm chứng công thức KPI, làm tròn ROUND_HALF_UP (10.5 -> 11), CANCELLED/RETURNED = 0, mẫu số 0 -> NA."""
    # Synthetic test for ROUND_HALF_UP (1 * 21 * (1 - 0.5) = 10.5 -> 11) and zero-denom NA
    synth_csv = (
        "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_price,unit_cost,discount_rate,status,warranty_days\n"
        "RHU-01,2026-02-01,U001,P001,C00001,STORE,1,21,5,0.5,COMPLETED,180\n"
        "RHU-02,2026-02-02,U001,P001,C00001,STORE,2,1000000,800000,0,CANCELLED,180\n"
        "RHU-03,2026-02-03,U001,P001,C00001,STORE,2,1000000,800000,0,RETURNED,180\n"
    )
    res_s = run_full_pipeline(DATA_DIR, transaction_sources=[("synth.csv", synth_csv, True)])
    by_id = {r["record_id"]: r for r in res_s["_clean_rows"]}
    assert by_id["RHU-01"]["revenue"] == Decimal("11")
    assert by_id["RHU-02"]["revenue"] == Decimal("0")
    assert by_id["RHU-03"]["revenue"] == Decimal("0")
    # 2026-02 has no targets -> target_attainment_pct MUST be None (NA), not 0%
    assert res_s["kpi"]["overall_2025"]["target_attainment_pct"] is None

    # All cancelled dataset -> revenue=0 -> gross_margin_pct=None (NA), AOV=None (NA)
    zero_csv = (
        "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_price,unit_cost,discount_rate,status,warranty_days\n"
        "Z-01,2026-02-01,U001,P001,C00001,STORE,1,1000000,800000,0,CANCELLED,180\n"
    )
    res_z = run_full_pipeline(DATA_DIR, transaction_sources=[("zero.csv", zero_csv, True)])
    assert res_z["kpi"]["overall_2025"]["gross_margin_pct"] is None
    assert res_z["kpi"]["overall_2025"]["avg_completed_order_value"] is None
    assert res_z["kpi"]["overall_2025"]["support_contact_rate_pct"] is None


def test_07_independent_kpi_verification_3_kpis(full_run):
    """Test 7: Kiểm tra độc lập 3+ KPI bằng mã đọc thẳng clean.csv & events.csv tách rời hoàn toàn khỏi Skills."""
    clean_csv_path = ROOT / "outputs" / "task2" / "clean.csv"
    assert clean_csv_path.exists(), "Run scripts/run_all_tasks.py before pytest to generate outputs/task2/clean.csv"

    # Independent read of events.csv for SUPPORT record_ids
    support_ids = set()
    with open(DATA_DIR / "events.csv", "r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["event_type"].strip().upper() == "SUPPORT":
                support_ids.add(row["record_id"].strip().upper())

    ind_rev = Decimal("0")
    ind_cogs = Decimal("0")
    ind_comp = 0
    ind_sup = 0
    q3_gp = Decimal("0")
    q4_gp = Decimal("0")

    with open(clean_csv_path, "r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["status"] != "COMPLETED":
                continue
            ind_comp += 1
            qty = Decimal(row["quantity"])
            up = Decimal(row["unit_price"])
            uc = Decimal(row["unit_cost"])
            dr = Decimal(row["discount_rate"])
            r = (qty * up * (Decimal("1") - dr)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            c = (qty * uc).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            g = r - c
            ind_rev += r
            ind_cogs += c
            if row["record_id"] in support_ids:
                ind_sup += 1
            if row["quarter"] == "2025-Q3":
                q3_gp += g
            elif row["quarter"] == "2025-Q4":
                q4_gp += g

    ind_gp = ind_rev - ind_cogs
    ind_gm = round(float(ind_gp / ind_rev) * 100.0, 4)
    ind_sup_rate = round(ind_sup / ind_comp * 100.0, 4)

    ov = full_run["kpi"]["overall_2025"]
    assert int(ind_rev) == ov["revenue"] == 489445310800
    assert int(ind_cogs) == ov["cogs"] == 415438794000
    assert int(ind_gp) == ov["gross_profit"] == 74006516800
    assert ind_gm == ov["gross_margin_pct"] == 15.1205
    assert ind_sup == ov["support_completed_count"] == 29835
    assert ind_comp == ov["completed_count"] == 39745
    assert ind_sup_rate == ov["support_contact_rate_pct"]
    assert int(q4_gp - q3_gp) == full_run["diagnosis"]["delta_gp"] == -9256498650


def test_08_replay_batch_idempotency_x2():
    """Test 8: Nạp replay_batch.csv 2 lần liên tiếp không tăng trùng khóa, 2026-01 target attainment = NA."""
    rep = run_replay_idempotency_test(DATA_DIR)
    assert rep["status"] == "PASS"
    assert rep["idempotent_keys_match"] is True
    assert rep["idempotent_revenue_match"] is True
    assert rep["historical_2025_unchanged"] is True
    assert rep["run1"]["clean_rows"] == rep["run2"]["clean_rows"] == 46120
    assert rep["run1"]["total_revenue_all"] == rep["run2"]["total_revenue_all"]
    assert rep["run1"]["revenue_2025_only"] == 489445310800
    assert rep["run2"]["revenue_2025_only"] == 489445310800
    assert rep["month_2026_01_target_attainment"] == "NA"


def test_09_missing_required_column_failsafe():
    """Test 9: Thiếu cột bắt buộc (unit_price) phải báo lỗi rõ ràng và bảo toàn kết quả hợp lệ trước đó."""
    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = Path(tmpdir) / "session_out"
        # First, produce a valid output
        valid_csv = (
            "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_price,unit_cost,discount_rate,status,warranty_days\n"
            "OK-01,2025-05-01,U001,P001,C00001,STORE,2,2950000,2301000,0.05,COMPLETED,180\n"
        )
        run_data_prep(DATA_DIR, transaction_sources=[("ok.csv", valid_csv, True)], output_dir=out_dir)
        before_content = (out_dir / "clean.csv").read_text(encoding="utf-8-sig")

        # Now run with missing unit_price
        bad_csv = (
            "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_cost,discount_rate,status,warranty_days\n"
            "BAD-01,2025-05-01,U001,P001,C00001,STORE,2,2301000,0.05,COMPLETED,180\n"
        )
        with pytest.raises(SchemaValidationError) as exc_info:
            run_data_prep(DATA_DIR, transaction_sources=[("bad.csv", bad_csv, True)], output_dir=out_dir)

        assert "unit_price" in exc_info.value.missing_columns
        # Verify previous valid output file is completely untouched
        after_content = (out_dir / "clean.csv").read_text(encoding="utf-8-sig")
        assert after_content == before_content


def test_10_q3_q4_decomposition_0_vnd_reconciliation(full_run):
    """Test 10: Đối soát 0 VNĐ trên toàn bộ chiều phân rã độc lập + Shapley Revenue/Margin Effect."""
    dg = full_run["diagnosis"]
    assert dg["delta_gp"] == -9256498650
    assert dg["delta_gp_pct"] == -43.84
    assert dg["gate4_diagnosis_reconciliation"]["status"] == "PASS"

    br = dg["volume_margin_bridge"]
    assert br["revenue_effect_share_pct"] == 35.7
    assert br["margin_effect_share_pct"] == 64.3
    assert abs(br["bridge_diff_vnd"]) < 1e-4

    for dim_name, dim_obj in dg["dimensions"].items():
        assert dim_obj["reconciled"] is True, f"Dimension {dim_name} failed 0 VND reconciliation"
        assert dim_obj["reconciliation_diff_vnd"] == 0
