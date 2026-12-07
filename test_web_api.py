"""Phase 1 Verification: End-to-End Local HTTP Tests for Vercel WSGI Web AI Agent API."""

from __future__ import annotations

import io
import json
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from wsgiref.simple_server import make_server

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.index import app
from scripts.run_local_web import ThreadingWSGIServer


@pytest.fixture(scope="module")
def web_server_url():
    server = make_server("127.0.0.1", 0, app, server_class=ThreadingWSGIServer)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}"
    server.shutdown()
    server.server_close()


def _http_json(url: str, method: str = "GET", body: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_web_static_and_health(web_server_url):
    with urllib.request.urlopen(f"{web_server_url}/", timeout=10) as resp:
        assert resp.status == 200
        html = resp.read().decode("utf-8")
        assert "Minh Quang Retail" in html
        assert "btnReplayDemo" in html
        assert "btnFailsafeDemo" in html

    with urllib.request.urlopen(f"{web_server_url}/styles.css", timeout=10) as resp:
        assert resp.status == 200
        assert "badge-pass" in resp.read().decode("utf-8")

    with urllib.request.urlopen(f"{web_server_url}/app.js", timeout=10) as resp:
        assert resp.status == 200
        assert "/api/run" in resp.read().decode("utf-8")

    status, j = _http_json(f"{web_server_url}/api/health")
    assert status == 200
    assert j["status"] == "ok"
    assert j["dataset_ready"] is True

    # Also verify exact Vercel rewrite format `/api/index.py?route=<subroute>`
    status2, j2 = _http_json(f"{web_server_url}/api/index.py?route=health")
    assert status2 == 200
    assert j2["status"] == "ok"
    assert j2["dataset_ready"] is True


def test_web_api_run_default_0_vnd_match(web_server_url):
    status, data = _http_json(f"{web_server_url}/api/run", method="POST", body={"mode": "default"})
    assert status == 200
    assert data["all_gates_pass"] is True

    qr = data["quality_report"]
    assert qr["raw_rows"] == 48480
    assert qr["clean_rows"] == 45120
    assert qr["quarantine_rows"] == 2880
    assert qr["duplicate_rows"] == 480
    assert qr["reconciliation_diff"] == 0

    ov = data["kpi"]["overall_2025"]
    assert ov["revenue"] == 489445310800
    assert ov["cogs"] == 415438794000
    assert ov["gross_profit"] == 74006516800
    assert ov["gross_margin_pct"] == 15.1205
    assert ov["support_completed_count"] == 29835
    assert ov["completed_count"] == 39745
    assert round(ov["support_contact_rate_pct"], 2) == 75.07

    cor = data["eda"]["correlation"]
    assert cor["n_pairs"] == 39745
    assert cor["spearman_rho"] == -0.8724

    dg = data["diagnosis"]
    assert dg["delta_gp"] == -9256498650
    assert dg["delta_gp_pct"] == -43.84
    assert dg["volume_margin_bridge"]["margin_effect_share_pct"] == 64.3
    assert dg["volume_margin_bridge"]["revenue_effect_share_pct"] == 35.7
    for dim_obj in dg["dimensions"].values():
        assert dim_obj["reconciliation_diff_vnd"] == 0

    sid = data["session_id"]
    with urllib.request.urlopen(f"{web_server_url}/api/download?session={sid}&file=kpi_q3_vs_q4.csv&mode=default", timeout=15) as r_csv:
        assert r_csv.status == 200
        csv_text = r_csv.read().decode("utf-8-sig")
        assert "-9256498650" in csv_text

    with urllib.request.urlopen(f"{web_server_url}/api/download?session={sid}&file=all_outputs.zip&mode=default", timeout=15) as r_zip:
        assert r_zip.status == 200
        zf = zipfile.ZipFile(io.BytesIO(r_zip.read()))
        names = set(zf.namelist())
        assert {"clean.csv", "quarantine.csv", "duplicates.csv", "kpi_q3_vs_q4.csv", "summary_report.txt"}.issubset(names)


def test_web_api_upload_source_b_schema(web_server_url):
    src_b_sample = (
        "src_record_id,src_record_date,src_store_id,src_product_id,src_customer_id,src_channel,src_quantity,src_unit_price,src_unit_cost,src_discount_rate,src_status,src_warranty_days\n"
        "UPB-001,15/11/2025,U014,P005,C00588,MARKETPLACE,2,4750000,3705000,0.20,completed,365\n"
    )
    status, data = _http_json(
        f"{web_server_url}/api/run",
        method="POST",
        body={"mode": "upload", "filename": "custom_source_B.csv", "csv_text": src_b_sample},
    )
    assert status == 200
    assert data["quality_report"]["clean_rows"] == 1
    assert data["kpi"]["overall_2025"]["revenue"] == 7600000


def test_web_api_replay_idempotency_x2(web_server_url):
    status, rep = _http_json(f"{web_server_url}/api/replay", method="POST", body={})
    assert status == 200
    assert rep["status"] == "PASS"
    assert rep["idempotent_keys_match"] is True
    assert rep["idempotent_revenue_match"] is True
    assert rep["run1"]["clean_rows"] == rep["run2"]["clean_rows"] == 46120
    assert rep["run1"]["total_revenue_all"] == rep["run2"]["total_revenue_all"] == 500382755425
    assert rep["run1"]["revenue_2025_only"] == 489445310800
    assert rep["month_2026_01_target_attainment"] == "NA"


def test_web_api_failsafe_missing_column(web_server_url):
    status, err = _http_json(f"{web_server_url}/api/failsafe", method="POST", body={})
    assert status == 400
    assert err["error"] == "SchemaValidationError"
    assert "unit_price" in err["missing_columns"]
    assert err["preserved_previous_state"] is True


def test_web_api_audit_endpoint(web_server_url):
    status, data = _http_json(f"{web_server_url}/api/audit")
    assert status == 200
    assert data["evidence"]["suite_summary"]["passed"] == 10
    assert "BUG-01" in data["audit_bugfix_log_md"]
