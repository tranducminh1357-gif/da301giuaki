# TASK 1: THIẾT KẾ KIẾN TRÚC DATA ANALYTICS AI AGENT & ĐẶC TẢ 4 SKILLS

## 1. Kiến trúc tổng thể từ Dữ liệu thô đến Báo cáo & Web Vercel

```mermaid
flowchart LR
  IN["Du_lieu/De_01 (12 files)\nhoac CSV Upload (source_A / source_B)"] --> G0{"Gate 0: Schema Check\n(12 cot bat buoc)"}
  G0 -- "Thieu cot" --> STOP0["STOP + HTTP 400\nGiu nguyen ket qua cu"]
  G0 -- "PASS" --> S1["Skill 1: data_prep_skill.py\nChuan hoa, khu trung, cach ly,\nnoi danh muc & tien tong hop events"]
  S1 --> G1{"Gate 1 & Gate 2\nDoi soat dong = 0\nAn toan phep noi = 0 VND"}
  G1 -- "Xung dot khoa / Lech" --> STOP1["STOP + Canh bao\nCon nguoi kiem tra"]
  G1 -- "PASS" --> S2["Skill 2: eda_skill.py\nThong ke ddof=1, xu huong,\nSpearman/Pearson, ngoai lai"]
  S2 --> S3["Skill 3: kpi_skill.py\n5 KPI chung + KPI SUPPORT\nGop thang-don vi -> targets"]
  S3 --> G3{"Gate 3\nTong doanh thu thang-don vi\n= clean (0 VND)"}
  G3 -- "PASS" --> S4["Skill 4: diagnosis_skill.py\nPhan ra Q3 vs Q4 (7 chieu),\nShapley Bridge, bao hanh"]
  S4 --> G4{"Gate 4\nSai lech moi chieu = 0 VND"}
  G4 -- "PASS" --> OUT["Web Agent 4 Tab (Vercel)\n+ outputs/task2..5/ + docs/"]
```

## 2. Đặc tả 4 Skills cốt lõi

| Skill | Mục tiêu | Input | Output | Cách gọi | Điều kiện kiểm tra (Gate) |
|---|---|---|---|---|---|
| **Skill 1:** `skills/data_prep_skill.py` | Chuẩn hóa schema `source_A`/`source_B`, khử bản lặp, cách ly lỗi có dấu vết, đánh dấu & giữ ngoại lai hợp lệ, tiền tổng hợp `events.csv` trước khi nối danh mục. | `Du_lieu/De_01/` (hoặc CSV tải lên) + `schema_mapping.json` + bảng danh mục. | `clean.csv`, `quarantine.csv`, `duplicates.csv`, `quality_report.json`. | `run_data_prep(data_dir, transaction_sources, output_dir)` | **Gate 0:** Đủ 12 cột bắt buộc.<br>**Gate 1:** `raw = clean + quarantine + duplicates`, không trùng mã khác nội dung.<br>**Gate 2:** Số dòng & doanh thu trước/sau nối lệch `0 VNĐ`. |
| **Skill 2:** `skills/eda_skill.py` | Tính thống kê mô tả doanh thu `COMPLETED` (`ddof=1`), phân phối, xu hướng 12 tháng, so sánh nhóm, tương quan `discount_rate` vs `gross_margin` (Spearman/Pearson) & kiểm tra ngoại lai. | `clean_rows` (đầu ra Skill 1). | `eda_summary.json` + 4 biểu đồ PNG (`outputs/task3/charts/`) & Chart.js live. | `run_eda(clean_rows, output_dir, year_filter)` | `n_pairs` công bố rõ trên toàn bộ `COMPLETED` hợp lệ (`39,745`), ghi rõ `ddof=1`, giữ nguyên ngoại lai hợp lệ. |
| **Skill 3:** `skills/kpi_skill.py` | Tính 5 KPI chung + 1 KPI riêng Mục 5 (`SUPPORT`), tổng hợp theo `(month, store_id)` trước khi nối `targets.csv` & `context.csv`, so sánh Q3 vs Q4/2025. | `clean_rows` + `refs` (`targets`, `context`, `units`). | `kpi_q3_vs_q4.csv`, `kpi_monthly.csv`, `kpi_monthly_store.csv`, `kpi_summary.json`. | `run_kpi(clean_rows, refs, output_dir)` | **Gate 3:** Tổng doanh thu cấp `(month, store_id)` khớp `clean` sai lệch `0 VNĐ`; mẫu số `0` hoặc thiếu chỉ tiêu (`2026-01`) trả về `NA`. |
| **Skill 4:** `skills/diagnosis_skill.py` | Phân rã biến động `ΔGP` Q3 → Q4/2025 theo cầu nối Shapley và 7 chiều độc lập (`channel`, `category`, `region`, `store`, `segment`, `region×channel`, `category×channel`), phân tích bảo hành `SUPPORT` theo nhóm hàng. | `clean_rows` + `refs`. | `decomp_*.csv`, `warranty_by_category.csv`, `diagnosis_summary.json` + 4 biểu đồ PNG (`outputs/task4/charts/`). | `run_diagnosis(clean_rows, refs, output_dir)` | **Gate 4:** Tổng `ΔGP` của từng chiều độc lập khớp tổng công ty `-9,256,498,650 VNĐ` với sai lệch `0 VNĐ`; kèm cảnh báo không cộng gộp 2 chiều. |

## 3. Quy tắc Agent được tiếp tục vs. Phải dừng để con người kiểm tra
- **Agent tự động tiếp tục khi:** Tất cả Gate 0–4 trả về `PASS` (đủ 12 cột, không có trùng mã xung đột nội dung, sai lệch đối soát dòng = 0, sai lệch nối bảng & phân rã = 0 VNĐ).
- **Agent bắt buộc DỪNG (`STOP`) và yêu cầu con người kiểm tra khi:**
  1. Tệp giao dịch thiếu bất kỳ cột nào trong 12 cột bắt buộc (`SchemaValidationError`, HTTP 400) — tuyệt đối giữ nguyên kết quả hợp lệ trước đó.
  2. Xuất hiện trùng `record_id` nhưng nội dung nghiệp vụ khác nhau (`CONFLICTING_DUPLICATE_RECORD_ID`) — cách ly toàn bộ nhóm mã xung đột, không tự ý chọn dòng.
  3. Khóa bảng danh mục (`units`, `items`, `parties`, `targets`, `context`) bị trùng khóa chính (`DataIntegrityError`).
  4. Sai lệch đối soát ở Gate 1, Gate 2, Gate 3 hoặc Gate 4 khác `0`.
