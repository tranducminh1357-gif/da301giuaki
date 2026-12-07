# BẢNG KIỂM TRA GÓI NỘP BÀI (SUBMISSION CHECKLIST — DA301 ĐỀ 01)

Bảng rà soát toàn bộ workspace theo đúng **3 gói sản phẩm bàn giao** quy định trong Đề thi thực hành giữa môn DA301 — Đề 01 (Công ty bán lẻ công nghệ Minh Quang).

---

## GÓI 1: AI AGENT, 4 SKILLS & TRIỂN KHAI TRỰC TUYẾN (VERCEL)

| STT | Hạng mục yêu cầu | Tệp / Bằng chứng trong Workspace | Trạng thái |
|---:|---|---|:---:|
| 1.1 | Thiết kế kiến trúc Agent, đầu vào/ra, 4 chốt kiểm tra & quy tắc dừng/tiếp tục (Task 1) | `docs/task1_agent_architecture.md` | `[PASS]` |
| 1.2 | Skill 1 — Chuẩn bị & hợp nhất dữ liệu (`data_prep`) | `skills/data_prep_skill.py` | `[PASS]` |
| 1.3 | Skill 2 — Khám phá dữ liệu EDA (`eda`) | `skills/eda_skill.py` | `[PASS]` |
| 1.4 | Skill 3 — Tính KPI chung & KPI bảo hành (`kpi`) | `skills/kpi_skill.py` | `[PASS]` |
| 1.5 | Skill 4 — Chẩn đoán & phân rã Q3 vs Q4 (`diagnosis`) | `skills/diagnosis_skill.py` | `[PASS]` |
| 1.6 | Bộ điều phối Agent & kiểm thử Replay Idempotency | `skills/orchestrator.py` | `[PASS]` |
| 1.7 | Web AI Agent chạy thật 4 Tab (chọn/tải CSV `source_A`/`source_B`, chạy 4 Skills live, tải file `/tmp/`, nút Replay x2 & Fail-safe thiếu cột) | `api/index.py`, `web/index.html`, `web/app.js`, `web/styles.css`, `scripts/run_local_web.py` | `[PASS]` |
| 1.8 | Cấu hình triển khai Vercel All-in-One nhẹ (100% Python stdlib, < 15 MB) | `vercel.json`, `requirements.txt`, `requirements-dev.txt`, `.gitignore` | `[PASS]` |
| 1.9 | Hướng dẫn chạy local, deploy Vercel & hướng dẫn truy cập cho giảng viên | `README_DEPLOY.md` | `[PASS]` |
| 1.10 | Giữ nguyên vẹn 100% dữ liệu gốc (khớp 9/9 SHA-256 trong `manifest.json`) & kết quả tách riêng | `Du_lieu/De_01/*` (SHA-256 PASS), `outputs/*` (tách riêng) | `[PASS]` |
| 1.11 | **URL Vercel trực tuyến sau khi push GitHub & bấm Deploy** | Dán URL thực tế vào `README_DEPLOY.md` và Slide 12 sau khi chạy lệnh Git push | `[CẦN BỔ SUNG]` *(sau khi bạn push GitHub & Deploy)* |

---

## GÓI 2: HỒ SƠ DỮ LIỆU, EDA, KPI, CHẨN ĐOÁN & KIỂM THỬ CÓ BẰNG CHỨNG

| STT | Hạng mục yêu cầu | Tệp / Bằng chứng trong Workspace | Trạng thái |
|---:|---|---|:---:|
| 2.1 | Bảng dữ liệu sạch, cách ly (có dấu vết + lý do), bản dư trùng lặp & báo cáo chất lượng | `outputs/task2/clean.csv` (`45,120` dòng), `outputs/task2/quarantine.csv` (`2,880`), `outputs/task2/duplicates.csv` (`480`), `outputs/task2/quality_report.json` (`48,480` khớp `diff = 0`) | `[PASS]` |
| 2.2 | Kết quả EDA (`ddof=1`, `Mean = 12.31 tr`, `Median = 10.64 tr`, `Spearman = -0.8724`, `n_pairs = 39,745`, `108` ngoại lai hợp lệ được giữ lại) | `outputs/task3/eda_summary.json` | `[PASS]` |
| 2.3 | 4 biểu đồ EDA chuẩn báo cáo & slide (phân phối, xu hướng tháng, so sánh nhóm, quan hệ 2 biến) | `outputs/task3/charts/01_revenue_distribution.png`, `02_monthly_trend_2025.png`, `03_category_channel_comparison.png`, `04_discount_vs_margin_scatter.png` | `[PASS]` |
| 2.4 | Bảng 5 KPI chung + 1 KPI riêng `SUPPORT` (`75.07%`), tổng hợp tháng–đơn vị trước khi nối chỉ tiêu, Q3 vs Q4 (`0 -> NA`) | `outputs/task4/kpi_q3_vs_q4.csv`, `outputs/task4/kpi_monthly.csv`, `outputs/task4/kpi_monthly_store.csv`, `outputs/task4/kpi_summary.json` | `[PASS]` |
| 2.5 | Bảng phân rã biến động `ΔGP = -9,256,498,650 VNĐ` trên 7 chiều độc lập (sai lệch `0 VNĐ` mỗi chiều) + bảng bảo hành theo nhóm hàng | `outputs/task4/decomp_channel.csv`, `decomp_category.csv`, `decomp_region.csv`, `decomp_store.csv`, `decomp_segment.csv`, `decomp_region_x_channel.csv`, `decomp_category_x_channel.csv`, `warranty_by_category.csv`, `diagnosis_summary.json` | `[PASS]` |
| 2.6 | 4 biểu đồ Chẩn đoán Q3 vs Q4 & Bảo hành | `outputs/task4/charts/01_gp_bridge_q3_vs_q4.png`, `02_decomp_by_channel.png`, `03_decomp_by_region_and_stores.png`, `04_decomp_by_category_and_warranty.png` | `[PASS]` |
| 2.7 | Bộ kiểm thử tự động ≥ 8 test case + kiểm thử HTTP Web API + đối soát độc lập 5 KPI (`0 VNĐ`) | `tests/test_agent_pipeline.py` (**10/10 PASS**), `tests/test_web_api.py` (**6/6 PASS**), `outputs/task5/test_evidence.json` | `[PASS]` |
| 2.8 | Nhật ký lỗi đã sửa Trước/Sau + Benchmark 2 lần chạy cùng dữ liệu (`3.65s` & `3.76s`) | `outputs/audit_bugfix_log.md`, `outputs/task5/test_evidence.json` | `[PASS]` |

---

## GÓI 3: BÁO CÁO QUẢN TRỊ, DÀN Ý SLIDE & BẢNG PHÂN CÔNG

| STT | Hạng mục yêu cầu | Tệp / Bằng chứng trong Workspace | Trạng thái |
|---:|---|---|:---:|
| 3.1 | Báo cáo điều hành Minto Pyramid: 3 Insight định lượng, giải thích hệ thống chỉ số, 2 Hành động quản trị đủ 4 trụ cột & tuân thủ mọi giới hạn `DATA_DICTIONARY.md` | `docs/executive_report.md` | `[PASS]` |
| 3.2 | Dàn ý 12 Slide thuyết trình (chỉ định rõ từng tệp PNG) + Kịch bản demo Vercel 5–7 phút + Bảng phân công phần việc | `docs/slide_outline_and_roles.md` | `[PASS]` |
| 3.3 | **Điền tên thành viên thực tế & dựng file trình chiếu `.pptx` / Google Slides từ dàn ý 12 slide** | Cập nhật mục `[ĐIỀN TÊN THÀNH VIÊN / CÁ NHÂN]` trong `docs/slide_outline_and_roles.md` và chèn 8 biểu đồ PNG đã xuất sẵn | `[CẦN BỔ SUNG]` *(thao tác cá nhân hóa trước khi nộp)* |

---

## TỔNG KẾT KIỂM ĐỊNH SỐ CHUẨN (0 VNĐ DISCREPANCY)
- **Đối soát dòng:** `48,480` thô = `45,120` sạch + `2,880` cách ly + `480` trùng lặp (`diff = 0`)
- **Năm 2025:** Doanh thu `489,445,310,800 VNĐ` | Giá vốn `415,438,794,000 VNĐ` | Lợi nhuận gộp `74,006,516,800 VNĐ` | Biên gộp `15.1205%` | `Spearman = -0.8724` (`n_pairs = 39,745`) | `SUPPORT = 75.07%` (`29,835 / 39,745`)
- **Q3 → Q4/2025:** `ΔGP = -9,256,498,650 VNĐ` (`-43.84%`) | Shapley: Margin Effect `64.30%` / Revenue Effect `35.70%` | Sai lệch đối soát trên cả 7 chiều độc lập = `0 VNĐ`
- **Kiểm thử tự động:** **16/16 PASS** (`10` Task 5 core tests + `6` Web API live tests)
