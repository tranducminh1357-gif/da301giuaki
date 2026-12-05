"""Vercel Serverless API Backend for DA301 De 01 Web AI Agent.

100% Python standard library (zero third-party runtime dependencies).
Directly invokes the 4 verified Skills in `skills/` — zero hardcoded numbers.
Writes session exports into `/tmp/da301_sessions/<session_id>/` (Vercel read-only FS safe)
with stateless fallback for default De_01 downloads across cold containers.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import urllib.parse
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from skills.data_prep_skill import (
    SchemaValidationError,
    load_reference_tables,
    load_schema_mapping,
)
from skills.orchestrator import run_full_pipeline, run_replay_idempotency_test

DATA_DIR = ROOT / "Du_lieu" / "De_01"
TMP_SESSIONS_ROOT = Path(tempfile.gettempdir()) / "da301_sessions"

# Warm-container cache for immutable reference tables (units, items, parties, targets, context, events)
_REFS_CACHE: Optional[Dict[str, Any]] = None
_SCHEMA_CACHE: Optional[Dict[str, Dict[str, str]]] = None


def _get_cached_refs():
    global _REFS_CACHE, _SCHEMA_CACHE
    if _SCHEMA_CACHE is None:
        _SCHEMA_CACHE = load_schema_mapping(DATA_DIR)
    if _REFS_CACHE is None:
        _REFS_CACHE = load_reference_tables(DATA_DIR)
    return _SCHEMA_CACHE, _REFS_CACHE


def _write_summary_text(session_dir: Path, payload: Dict[str, Any]) -> None:
    qr = payload["quality_report"]
    ov = payload["kpi"]["overall_2025"]
    dg = payload["diagnosis"]
    cor = payload["eda"]["correlation"]
    lines = [
        "=== BAO CAO TOM TAT PHIEN CHAY AI AGENT — DA301 DE 01 (MINH QUANG) ===",
        f"Thoi gian thuc thi: {payload['timings']['total_sec']}s",
        f"Doi soat dong: {qr['raw_rows']:,} tho = {qr['clean_rows']:,} sach + {qr['quarantine_rows']:,} cach ly + {qr['duplicate_rows']:,} trung lap (diff={qr['reconciliation_diff']})",
        f"Doanh thu 2025: {ov['revenue']:,} VND",
        f"Gia von 2025: {ov['cogs']:,} VND",
        f"Loi nhuan gop 2025: {ov['gross_profit']:,} VND",
        f"Bien loi nhuan gop 2025: {ov['gross_margin_pct']}%",
        f"Tuong quan discount_rate vs gross_margin: Spearman={cor['spearman_rho']}, Pearson={cor['pearson_r']} (n_pairs={cor['n_pairs']:,})",
        f"KPI Bao hanh SUPPORT: {ov['support_completed_count']:,} / {ov['completed_count']:,} = {ov['support_contact_rate_pct']}%",
        f"Bien dong GP Q3 -> Q4/2025: {dg['delta_gp']:,} VND ({dg['delta_gp_pct']}%)",
        f"Bridge Shapley: Revenue Effect = {dg['volume_margin_bridge']['revenue_effect_share_pct']}% | Margin Effect = {dg['volume_margin_bridge']['margin_effect_share_pct']}%",
        "Trang thai 4 Chot kiem tra:",
    ]
    for g in payload["gates"]:
        lines.append(f"  [{g['status']}] {g['gate']}: {g['detail']}")
    (session_dir / "summary_report.txt").write_text("\n".join(lines), encoding="utf-8")


def _handle_run(body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    schema_cache, refs_cache = _get_cached_refs()
    mode = body.get("mode", "default")
    session_id = uuid.uuid4().hex[:12]
    session_dir = TMP_SESSIONS_ROOT / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    if mode == "upload":
        csv_text = body.get("csv_text", "")
        filename = (body.get("filename") or "uploaded.csv").strip()
        if not csv_text or not csv_text.strip():
            return 400, {
                "error": "ValidationError",
                "message": "Tệp CSV tải lên đang rỗng. Vui lòng chọn tệp có dữ liệu hợp lệ.",
                "missing_columns": [],
            }
        tx_sources = [(filename, csv_text, True)]
    else:
        mode = "default"
        tx_sources = None

    try:
        res = run_full_pipeline(
            data_dir=DATA_DIR,
            transaction_sources=tx_sources,
            export_session_dir=session_dir,
            refs_cache=refs_cache,
            schema_cache=schema_cache,
        )
    except SchemaValidationError as exc:
        return 400, {
            "error": "SchemaValidationError",
            "message": str(exc),
            "missing_columns": exc.missing_columns,
            "source_file": exc.source_file,
            "preserved_previous_state": True,
        }
    except Exception as exc:
        return 500, {
            "error": type(exc).__name__,
            "message": f"Lỗi thực thi pipeline: {exc}",
        }

    # Build clean response payload (strip private internal lists)
    payload = {
        "session_id": session_id,
        "mode": mode,
        "timings": res["timings"],
        "gates": res["gates"],
        "all_gates_pass": res["all_gates_pass"],
        "quality_report": res["quality_report"],
        "eda": res["eda"],
        "kpi": res["kpi"],
        "diagnosis": res["diagnosis"],
        "exported_files": sorted(res["exported_files"] + ["summary_report.txt"]),
    }
    _write_summary_text(session_dir, payload)
    return 200, payload


def _handle_replay() -> Tuple[int, Dict[str, Any]]:
    schema_cache, refs_cache = _get_cached_refs()
    rep = run_replay_idempotency_test(
        data_dir=DATA_DIR,
        refs_cache=refs_cache,
        schema_cache=schema_cache,
    )
    return 200, rep


def _handle_failsafe() -> Tuple[int, Dict[str, Any]]:
    """Run an actual pipeline call with a CSV missing `unit_price` to trigger real SchemaValidationError."""
    bad_csv = (
        "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_cost,discount_rate,status,warranty_days\n"
        "FAILSAFE-001,2025-11-15,U014,P005,C00588,MARKETPLACE,2,3705000,0.20,COMPLETED,365\n"
        "FAILSAFE-002,2025-11-16,U023,P019,C03512,STORE,1,2301000,0.05,COMPLETED,180\n"
    )
    return _handle_run({"mode": "upload", "filename": "demo_missing_unit_price.csv", "csv_text": bad_csv})


def _handle_audit() -> Tuple[int, Dict[str, Any]]:
    ev_path = ROOT / "outputs" / "task5" / "test_evidence.json"
    log_path = ROOT / "outputs" / "audit_bugfix_log.md"
    evidence = json.loads(ev_path.read_text(encoding="utf-8")) if ev_path.exists() else {}
    log_md = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
    return 200, {"evidence": evidence, "audit_bugfix_log_md": log_md}


def _resolve_download_bytes(session_id: str, filename: str, mode: str) -> Tuple[int, bytes, str]:
    safe_name = Path(filename).name
    session_dir = TMP_SESSIONS_ROOT / Path(session_id).name if session_id else TMP_SESSIONS_ROOT / "_stateless"

    # Stateless fallback on Vercel when /api/download hits a fresh serverless container for default dataset
    if not session_dir.exists() or (safe_name != "all_outputs.zip" and not (session_dir / safe_name).exists()):
        if mode == "default":
            schema_cache, refs_cache = _get_cached_refs()
            session_dir.mkdir(parents=True, exist_ok=True)
            res = run_full_pipeline(
                data_dir=DATA_DIR,
                export_session_dir=session_dir,
                refs_cache=refs_cache,
                schema_cache=schema_cache,
            )
            payload = {
                "timings": res["timings"],
                "gates": res["gates"],
                "quality_report": res["quality_report"],
                "eda": res["eda"],
                "kpi": res["kpi"],
                "diagnosis": res["diagnosis"],
            }
            _write_summary_text(session_dir, payload)
        else:
            return 404, b"Session expired on serverless container. Please re-run analysis.", "text/plain; charset=utf-8"

    if safe_name == "all_outputs.zip":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(session_dir.iterdir()):
                if p.is_file():
                    zf.write(p, arcname=p.name)
        return 200, buf.getvalue(), "application/zip"

    target = session_dir / safe_name
    if not target.exists() or not target.is_file():
        return 404, f"File not found: {safe_name}".encode("utf-8"), "text/plain; charset=utf-8"

    if safe_name.endswith(".csv"):
        ctype = "text/csv; charset=utf-8"
    elif safe_name.endswith(".json"):
        ctype = "application/json; charset=utf-8"
    else:
        ctype = "text/plain; charset=utf-8"
    return 200, target.read_bytes(), ctype


class handler(BaseHTTPRequestHandler):
    """Vercel Python Serverless Function HTTP entrypoint."""

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, status: int, raw: bytes, content_type: str, download_name: Optional[str] = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path.rstrip("/")
        qs = urllib.parse.parse_qs(parsed.query)

        if route.endswith("/health") or route == "/api" or route == "/api/index":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "service": "DA301 De 01 — Minh Quang Margin Diagnosis AI Agent",
                    "runtime": f"Python {sys.version.split()[0]} (100% stdlib)",
                    "dataset_ready": (DATA_DIR / "source_A.csv").exists() and (DATA_DIR / "source_B.csv").exists(),
                },
            )
            return

        if route.endswith("/audit"):
            status, data = _handle_audit()
            self._send_json(status, data)
            return

        if route.endswith("/download"):
            session_id = (qs.get("session") or [""])[0]
            filename = (qs.get("file") or ["summary_report.txt"])[0]
            mode = (qs.get("mode") or ["default"])[0]
            status, raw, ctype = _resolve_download_bytes(session_id, filename, mode)
            self._send_bytes(status, raw, ctype, download_name=Path(filename).name if status == 200 else None)
            return

        self._send_json(404, {"error": "NotFound", "path": route})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path.rstrip("/")
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except json.JSONDecodeError:
            self._send_json(400, {"error": "InvalidJSON", "message": "Request body phải là JSON hợp lệ."})
            return

        if route.endswith("/run"):
            status, data = _handle_run(body)
            self._send_json(status, data)
            return

        if route.endswith("/replay"):
            status, data = _handle_replay()
            self._send_json(status, data)
            return

        if route.endswith("/failsafe"):
            status, data = _handle_failsafe()
            self._send_json(status, data)
            return

        self._send_json(404, {"error": "NotFound", "path": route})
