"""Execute full Task 2-4 pipeline, verify 0 VND benchmarks, and generate PNG charts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skills.orchestrator import run_full_pipeline, run_replay_idempotency_test


def main() -> None:
    data_dir = ROOT / "Du_lieu" / "De_01"
    out_root = ROOT / "outputs"

    res = run_full_pipeline(data_dir=data_dir, output_root=out_root)
    qr = res["quality_report"]
    ov = res["kpi"]["overall_2025"]
    cor = res["eda"]["correlation"]
    dg = res["diagnosis"]
    desc = res["eda"]["descriptive_stats"]

    print("=== TIMINGS ===", res["timings"])
    print(
        f"=== ROW RECON === {qr['raw_rows']:,} = {qr['clean_rows']:,} clean + "
        f"{qr['quarantine_rows']:,} quarantine + {qr['duplicate_rows']:,} duplicates (diff={qr['reconciliation_diff']})"
    )
    print("=== 2025 OVERALL ===")
    print(f"  Revenue      : {ov['revenue']:,} VND")
    print(f"  COGS         : {ov['cogs']:,} VND")
    print(f"  Gross Profit : {ov['gross_profit']:,} VND")
    print(f"  Gross Margin : {ov['gross_margin_pct']:.4f}%")
    print(f"  AOV          : {ov['avg_completed_order_value']:,.2f} VND")
    print(f"  Target Att   : {ov['target_attainment_pct']:.4f}%")
    print(f"  SUPPORT KPI  : {ov['support_completed_count']:,} / {ov['completed_count']:,} = {ov['support_contact_rate_pct']:.2f}%")
    print("=== DESCRIPTIVE STATS (COMPLETED, ddof=1) ===")
    print(json.dumps(desc, ensure_ascii=False, indent=2))
    print("=== CORRELATION ===")
    print(f"  n_pairs={cor['n_pairs']:,} | Spearman={cor['spearman_rho']} | Pearson={cor['pearson_r']}")
    print("=== Q3 vs Q4 2025 ===")
    print(f"  Q3 Rev={dg['q3_revenue']:,} | Q4 Rev={dg['q4_revenue']:,} | dRev={dg['delta_revenue']:,} ({dg['delta_revenue_pct']}%)")
    print(f"  Q3 GP={dg['q3_gp']:,} | Q4 GP={dg['q4_gp']:,} | dGP={dg['delta_gp']:,} ({dg['delta_gp_pct']}%)")
    print(f"  Q3 GM={dg['q3_gm_pct']}% | Q4 GM={dg['q4_gm_pct']}%")
    print(f"  Q3 Att={res['kpi']['q3_2025']['target_attainment_pct']}% | Q4 Att={res['kpi']['q4_2025']['target_attainment_pct']}%")
    print("  Bridge:", dg["volume_margin_bridge"])
    print("=== GATES ===")
    for g in res["gates"]:
        print(f"  [{g['status']}] {g['gate']}: {g['detail']}")

    for dim_name in ("channel", "category", "region", "segment", "region_x_channel"):
        dim = dg["dimensions"][dim_name]
        print(f"=== DECOMP: {dim_name} (diff={dim['reconciliation_diff_vnd']} VND) ===")
        for r in dim["rows"]:
            print(
                f"  {r['group']:22s} | dGP={r['delta_gp']:14,d} ({r['contribution_to_total_delta_gp_pct']:6.2f}%) "
                f"| GM: {r['gm_q3_pct']}%->{r['gm_q4_pct']}% | Disc: {r['discount_q3_pct']}%->{r['discount_q4_pct']}% "
                f"| C2L: {r['cost_to_list_q3_pct']}%->{r['cost_to_list_q4_pct']}% | Share: {r['revenue_share_q3_pct']}%->{r['revenue_share_q4_pct']}%"
            )

    print("=== TOP 10 STORE DROPS ===")
    for r in dg["dimensions"]["store"]["rows"][:10]:
        print(f"  {r['group']:16s} | dGP={r['delta_gp']:13,d} ({r['contribution_to_total_delta_gp_pct']:5.2f}%) | GM: {r['gm_q3_pct']}%->{r['gm_q4_pct']}%")

    print("=== PROMO INDEX BY REGION ===")
    print(json.dumps(dg["promo_index_by_region"], ensure_ascii=False, indent=2))

    print("=== WARRANTY BY CATEGORY ===")
    for w in dg["warranty_by_category"]:
        print(w)

    print("=== REPLAY x2 ===")
    rep = run_replay_idempotency_test(data_dir)
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
