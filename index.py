"""Vercel Python Serverless Entrypoint (Pure-Stdlib PEP-3333 WSGI `app`).

100% Python standard library — ZERO third-party runtime dependencies.
Directly invokes the 4 verified Skills in `skills/` (zero hardcoded numbers).
Serves all `/api/*` endpoints AND includes static fallback for `/`, `/app.js`, `/styles.css`
so it works seamlessly regardless of Vercel CDN vs Function routing.
"""

from __future__ import annotations

import io
import json
import mimetypes
import sys
import tempfile
import traceback
import urllib.parse
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


def _search_roots() -> List[Path]:
    here = Path(__file__).resolve().parent
    raw = [here, here.parent, Path.cwd(), Path("/var/task")]
    uniq: List[Path] = []
    for p in raw:
        try:
            rp = p.resolve()
        except Exception:
            rp = p
        if rp not in uniq:
            uniq.append(rp)
    return uniq


def _find_first_existing(rel_paths: Tuple[str, ...]) -> Optional[Path]:
    for base in _search_roots():
        for rel in rel_paths:
            cand = base / rel
            if cand.exists():
                return cand
    return None


def _find_data_dir() -> Path:
    hit = _find_first_existing(
        (
            "Du_lieu/De_01/source_A.csv",
            "De_01/source_A.csv",
            "source_A.csv",
        )
    )
    if hit is not None:
        return hit.parent
    return Path(__file__).resolve().parent / "Du_lieu" / "De_01"


def _find_skills_parent() -> Path:
    hit = _find_first_existing(("skills/orchestrator.py", "orchestrator.py"))
    if hit is not None:
        return hit.parent.parent if hit.parent.name == "skills" else hit.parent
    return Path(__file__).resolve().parent


SKILLS_ROOT = _find_skills_parent()
DATA_DIR = _find_data_dir()
ROOT = SKILLS_ROOT

for _p in (SKILLS_ROOT, DATA_DIR, Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# Import 4 Skills supporting BOTH structured `skills/` package and flat Vercel root
try:
    from skills.data_prep_skill import (
        SchemaValidationError,
        load_reference_tables,
        load_schema_mapping,
    )
    from skills.orchestrator import run_full_pipeline, run_replay_idempotency_test
    _SKILLS_IMPORT_OK = True
except ImportError:
    try:
        from data_prep_skill import (  # type: ignore[no-redef]
            SchemaValidationError,
            load_reference_tables,
            load_schema_mapping,
        )
        from orchestrator import run_full_pipeline, run_replay_idempotency_test  # type: ignore[no-redef]
        _SKILLS_IMPORT_OK = True
    except ImportError:
        _SKILLS_IMPORT_OK = False
TMP_SESSIONS_ROOT = Path(tempfile.gettempdir()) / "da301_sessions"

# Warm-container cache for immutable reference tables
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
    bad_csv = (
        "record_id,record_date,store_id,product_id,customer_id,channel,quantity,unit_cost,discount_rate,status,warranty_days\n"
        "FAILSAFE-001,2025-11-15,U014,P005,C00588,MARKETPLACE,2,3705000,0.20,COMPLETED,365\n"
        "FAILSAFE-002,2025-11-16,U023,P019,C03512,STORE,1,2301000,0.05,COMPLETED,180\n"
    )
    return _handle_run({"mode": "upload", "filename": "demo_missing_unit_price.csv", "csv_text": bad_csv})


def _handle_audit() -> Tuple[int, Dict[str, Any]]:
    ev_path = _find_first_existing(
        ("outputs/task5/test_evidence.json", "task5/test_evidence.json", "test_evidence.json")
    )
    log_path = _find_first_existing(("outputs/audit_bugfix_log.md", "audit_bugfix_log.md"))
    evidence = json.loads(ev_path.read_text(encoding="utf-8")) if ev_path else {}
    log_md = log_path.read_text(encoding="utf-8") if log_path else ""
    return 200, {"evidence": evidence, "audit_bugfix_log_md": log_md}


def _resolve_download_bytes(session_id: str, filename: str, mode: str) -> Tuple[int, bytes, str]:
    safe_name = Path(filename).name
    session_dir = TMP_SESSIONS_ROOT / Path(session_id).name if session_id else TMP_SESSIONS_ROOT / "_stateless"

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


def _try_serve_static(path: str) -> Optional[Tuple[int, bytes, str]]:
    rel = path.lstrip("/") or "index.html"
    if ".." in rel:
        return None
    for root_cand in _search_roots():
        for folder in ("public", "web", "."):
            base = (root_cand / folder).resolve()
            target = (base / rel).resolve()
            if str(target).startswith(str(base)) and target.exists() and target.is_file():
                ctype, _ = mimetypes.guess_type(str(target))
                if not ctype:
                    ctype = "application/octet-stream"
                elif ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                    ctype = f"{ctype}; charset=utf-8"
                return 200, target.read_bytes(), ctype
    return None


STATUS_TEXT = {
    200: "200 OK",
    204: "204 No Content",
    400: "400 Bad Request",
    404: "404 Not Found",
    405: "405 Method Not Allowed",
    500: "500 Internal Server Error",
}


def _respond(
    start_response: Callable,
    status: int,
    body: bytes,
    content_type: str,
    extra_headers: Optional[List[Tuple[str, str]]] = None,
) -> Iterable[bytes]:
    headers = [
        ("Content-Type", content_type),
        ("Access-Control-Allow-Origin", "*"),
        ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
        ("Access-Control-Allow-Headers", "Content-Type"),
        ("Content-Length", str(len(body))),
    ]
    if extra_headers:
        headers.extend(extra_headers)
    start_response(STATUS_TEXT.get(status, f"{status} Error"), headers)
    return [body]


def _respond_json(start_response: Callable, status: int, data: Dict[str, Any]) -> Iterable[bytes]:
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    return _respond(
        start_response,
        status,
        raw,
        "application/json; charset=utf-8",
        extra_headers=[("Cache-Control", "no-store")],
    )


def app(environ: Dict[str, Any], start_response: Callable) -> Iterable[bytes]:
    """PEP-3333 WSGI application entrypoint for Vercel Python Runtime & Local Dev."""
    try:
        method = (environ.get("REQUEST_METHOD") or "GET").upper()
        path = environ.get("PATH_INFO") or "/"
        query_str = environ.get("QUERY_STRING") or ""
        qs = urllib.parse.parse_qs(query_str)

        # Support Vercel rewrite `/api/(.*) -> /api/index.py?route=$1` as well as direct `/api/<route>`
        q_route = (qs.get("route") or [""])[0].strip("/")
        if q_route:
            route = f"/api/{q_route}"
        else:
            route = path.rstrip("/") or "/"

        if method == "OPTIONS":
            return _respond(start_response, 204, b"", "text/plain; charset=utf-8")

        # Non-API paths: serve frontend static assets (index.html, app.js, styles.css)
        if not route.startswith("/api"):
            static_res = _try_serve_static(route)
            if static_res is not None:
                st, raw, ctype = static_res
                return _respond(start_response, st, raw, ctype)
            return _respond_json(start_response, 404, {"error": "NotFound", "path": route})

        if method == "GET":
            if route in ("/api", "/api/index", "/api/health") or route.endswith("/health"):
                return _respond_json(
                    start_response,
                    200,
                    {
                        "status": "ok",
                        "service": "DA301 De 01 — Minh Quang Margin Diagnosis AI Agent",
                        "runtime": f"Python {sys.version.split()[0]} WSGI (100% stdlib)",
                        "dataset_ready": (DATA_DIR / "source_A.csv").exists() and (DATA_DIR / "source_B.csv").exists(),
                        "skills_ready": _SKILLS_IMPORT_OK,
                        "data_dir": str(DATA_DIR),
                    },
                )

            if route.endswith("/audit"):
                st, data = _handle_audit()
                return _respond_json(start_response, st, data)

            if route.endswith("/download"):
                session_id = (qs.get("session") or [""])[0]
                filename = (qs.get("file") or ["summary_report.txt"])[0]
                mode = (qs.get("mode") or ["default"])[0]
                st, raw, ctype = _resolve_download_bytes(session_id, filename, mode)
                extra = [("Content-Disposition", f'attachment; filename="{Path(filename).name}"')] if st == 200 else None
                return _respond(start_response, st, raw, ctype, extra_headers=extra)

            return _respond_json(start_response, 404, {"error": "NotFound", "path": route})

        if method == "POST":
            try:
                content_length = int(environ.get("CONTENT_LENGTH") or "0")
            except ValueError:
                content_length = 0
            raw_body = environ["wsgi.input"].read(content_length) if content_length > 0 else b"{}"
            try:
                body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            except json.JSONDecodeError:
                return _respond_json(start_response, 400, {"error": "InvalidJSON", "message": "Request body phải là JSON hợp lệ."})

            if route.endswith("/run"):
                st, data = _handle_run(body)
                return _respond_json(start_response, st, data)

            if route.endswith("/replay"):
                st, data = _handle_replay()
                return _respond_json(start_response, st, data)

            if route.endswith("/failsafe"):
                st, data = _handle_failsafe()
                return _respond_json(start_response, st, data)

            return _respond_json(start_response, 404, {"error": "NotFound", "path": route})

        return _respond_json(start_response, 405, {"error": "MethodNotAllowed", "method": method})

    except Exception as exc:
        return _respond_json(
            start_response,
            500,
            {
                "error": type(exc).__name__,
                "message": str(exc),
                "trace": traceback.format_exc(),
            },
        )


# Standard WSGI alias
application = app
