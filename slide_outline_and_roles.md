# DÀN Ý SLIDE THUYẾT TRÌNH (12 SLIDES), KỊCH BẢN DEMO VERCEL & BẢNG PHẦN VIỆC

**Môn học:** DA301 — Đề 01: Chẩn đoán biên lợi nhuận bán lẻ công nghệ (Công ty Minh Quang)  
**Thời lượng thuyết trình dự kiến:** 12–15 phút (trong đó 5–7 phút demo trực tiếp trên URL Vercel).

---

## PHẦN 1: DÀN Ý 12 SLIDE CHUẨN THUYẾT TRÌNH QUẢN TRỊ

### Slide 1 — Trang bìa: Chẩn đoán Suy giảm Biên Lợi nhuận Gộp Q3 → Q4/2025
- **Tiêu đề kết luận:** Minh Quang Retail Margin Diagnosis AI Agent — Giải mã cú rơi `-9.26 tỷ VNĐ` (`-43.84%`) lợi nhuận gộp Q4/2025.
- **Nội dung chính:**
  - Bối cảnh mâu thuẫn giữa Giám đốc Kinh doanh (mở rộng kênh số) và Trưởng phòng Tài chính (tăng doanh số có đi cùng tăng lợi nhuận gộp?).
  - Giới thiệu giải pháp: Hệ thống Data Analytics AI Agent 4 Skills chạy thật trên nền tảng Web Vercel.
  - Thông tin nhóm / cá nhân thực hiện & URL triển khai trực tuyến.
- **Hình ảnh/Biểu đồ chèn:** Ảnh chụp giao diện trang chủ Web AI Agent (`web/index.html` — Tab 1 Orchestrator).

### Slide 2 — Tóm tắt điều hành (Executive Summary): Đạt chỉ tiêu hơn nhưng Lợi nhuận gộp rơi `-43.84%`
- **Tiêu đề kết luận:** Chỉ tiêu Q4 nhích lên `97.54%` là do hạ kế hoạch; thực tế Lợi nhuận gộp mất `-9.26 tỷ VNĐ`, trong đó Margin Effect chiếm `64.30%`.
- **Nội dung chính:**
  - Doanh thu Q3 → Q4 giảm `-18.53%` (`131.24 tỷ → 106.92 tỷ VNĐ`); Lợi nhuận gộp giảm `-43.84%` (`21.11 tỷ → 11.86 tỷ VNĐ`).
  - Cầu nối Shapley: **Margin Effect = `64.30%`** (`-5.95 tỷ`) + **Revenue Effect = `35.70%`** (`-3.30 tỷ`), sai lệch `0 VNĐ`.
  - 3 điểm nóng độc lập: `MARKETPLACE` (`75.87%`), miền `NAM` (`43.81%`), và nhóm `PHONE` (`38.26%`) *(nhấn mạnh không cộng gộp 3 chiều)*.
- **Hình ảnh/Biểu đồ chèn:** `outputs/task4/charts/01_gp_bridge_q3_vs_q4.png`.

### Slide 3 — Kiến trúc AI Agent 4 Skills & 4 Chốt kiểm tra (Quality Gates)
- **Tiêu đề kết luận:** Kiến trúc 4 Skills tách bạch — tự động hóa tính toán bằng Python chuẩn, dừng tức thời khi dữ liệu vi phạm chốt kiểm tra.
- **Nội dung chính:**
  - Luồng dữ liệu: `source_A/B + 6 bảng danh mục` → **Skill 1 (`data_prep`)** → **Skill 2 (`eda`)** → **Skill 3 (`kpi`)** → **Skill 4 (`diagnosis`)**.
  - 4 Quality Gates bắt buộc: Gate 1 (đối soát dòng = 0), Gate 2 (an toàn phép nối = 0 VNĐ), Gate 3 (tổng hợp tháng–đơn vị trước khi nối chỉ tiêu), Gate 4 (phân rã 0 VNĐ mỗi chiều).
  - Nguyên tắc "Human-in-the-loop": Tự chạy tiếp khi `PASS`; dừng và báo lỗi tường minh khi thiếu cột bắt buộc hoặc trùng khóa khác nội dung.
- **Hình ảnh/Biểu đồ chèn:** Sơ đồ luồng 4 Skills & 4 Gates (từ `docs/task1_agent_architecture.md`).

### Slide 4 — Chất lượng dữ liệu & Hợp nhất an toàn (Task 2)
- **Tiêu đề kết luận:** Xử lý 100% `48,480` dòng thô & `72,202` sự kiện với sai lệch đối soát `0` dòng và `0 VNĐ`.
- **Nội dung chính:**
  - Đối soát Gate 1: `48,480` thô = **`45,120` sạch** + **`2,880` cách ly** + **`480` bản lặp** (mọi bản ghi lỗi/lặp đều lưu dấu vết `source_file`, `source_row`, `reason`).
  - Quy tắc chuẩn hóa: gộp `source_A` & `source_B` qua `schema_mapping.json`, làm tròn `Decimal ROUND_HALF_UP`, giữ lại toàn bộ ngoại lai hợp lệ (`max = 887.55 triệu VNĐ`).
  - Đối soát Gate 2: Tiền tổng hợp `events.csv` (`72,202` → 1 dòng/`record_id`) trước khi nối; số dòng (`45,120`) và doanh thu (`489,445,310,800 VNĐ`) bất biến trước/sau nối.
- **Hình ảnh/Biểu đồ chèn:** Bảng thẻ đối soát từ `outputs/task2/quality_report.json` (hoặc ảnh chụp Tab 2 Web Agent).

### Slide 5 — EDA: Phân phối Doanh thu & Xu hướng 12 tháng năm 2025 (Task 3)
- **Tiêu đề kết luận:** Đơn hàng lẻ tập trung `5.8–16.1 triệu VNĐ`, nhưng đuôi phải kéo Mean (`12.31 tr`) > Median (`10.64 tr`); biên gộp gãy mạnh từ tháng 10/2025.
- **Nội dung chính:**
  - Trên `n = 39,745` đơn `COMPLETED`: `Mean = 12.31 tr`, `Median = 10.64 tr`, `Std (ddof=1) = 18.94 tr`, `P25–P75 = 5.80–16.10 tr`, `Max = 887.55 tr` (đơn lô B2B hợp lệ).
  - Xu hướng 12 tháng 2025: 9 tháng đầu duy trì biên gộp ổn định `~16%`; từ Q4 (tháng 10–12/2025) biên rơi xuống `~11%`.
  - Diễn giải quản trị: Dùng Median & IQR khi định giá bán lẻ đại chúng thay vì chỉ nhìn Mean.
- **Hình ảnh/Biểu đồ chèn:** `outputs/task3/charts/01_revenue_distribution.png` và `outputs/task3/charts/02_monthly_trend_2025.png`.

### Slide 6 — EDA: So sánh Nhóm & Tương quan Chiết khấu – Biên lợi nhuận (`Spearman = -0.8724`)
- **Tiêu đề kết luận:** Tương quan nghịch biến rất mạnh (`Spearman ρ = -0.8724`, `n = 39,745`) cho thấy vượt mốc chiết khấu ~`21%` là bán lỗ gộp.
- **Nội dung chính:**
  - Chọn Spearman (`-0.8724`) thay vì Pearson (`-0.8821`) vì quan hệ $g/r = 1 - c/[p(1-d)]$ phi tuyến và chiết khấu phân bậc rời rạc.
  - Biểu đồ so sánh theo Kênh & Nhóm hàng năm 2025 cho thấy doanh thu phân bổ tương đối cân bằng cả năm, nhưng biên `MARKETPLACE` tụt mạnh do cú sốc Q4.
  - Hình thành 2 giả thuyết kiểm chứng ở Task 4: **H1** (bẫy chiết khấu sàn `MARKETPLACE`) và **H2** (suy giảm cơ cấu `PHONE` + cú sốc giá vốn cục bộ).
- **Hình ảnh/Biểu đồ chèn:** `outputs/task3/charts/03_category_channel_comparison.png` và `outputs/task3/charts/04_discount_vs_margin_scatter.png`.

### Slide 7 — Insight 1: Bẫy chiết khấu trên `MARKETPLACE` chiếm `75.87%` mức giảm Lợi nhuận gộp
- **Tiêu đề kết luận:** Xả chiết khấu sàn từ `6.80%` lên `20.69%` kéo `MARKETPLACE` xuống lỗ gộp `-76.38 triệu VNĐ` (biên `-0.27%`).
- **Nội dung chính:**
  - `MARKETPLACE` giảm `-7.02 tỷ VNĐ` GP (`75.87%` tổng mức giảm), trong khi doanh thu sàn vẫn giảm `-34.65%` — chứng minh chiến lược xả giá đã thất bại kép.
  - `WEB` (`15.26%`) và `STORE` (`15.09%`) giữ biên gộp ổn định, chiết khấu thậm chí giảm nhẹ (`~6.3–6.4%`).
  - Xác nhận **Giả thuyết H1 ĐÚNG** với đối soát chiều Kênh sai lệch `0 VNĐ` (`outputs/task4/decomp_channel.csv`).
- **Hình ảnh/Biểu đồ chèn:** `outputs/task4/charts/02_decomp_by_channel.png`.

### Slide 8 — Insight 2: Cú sốc giá vốn miền `NAM` (`+4.00 điểm %`) & Điểm nóng `NAM × MARKETPLACE`
- **Tiêu đề kết luận:** Miền `NAM` chịu cú sốc giá vốn/giá niêm yết (`77.96% → 81.96%`), chiếm `43.81%` mức giảm GP và `7/10` cửa hàng giảm sâu nhất.
- **Nội dung chính:**
  - Loại trừ nguyên nhân `promo_index` (`NAM` chỉ nhích `4.40 → 4.67`, thấp hơn mức tăng của `TRUNG`).
  - Cụm cửa hàng điểm nóng: `U023` (`-541.5 tr`), `U020` (`-505.6 tr`), `U017` (`-464.6 tr`), `U002` (`-453.0 tr`), cùng `U025` miền `TRUNG` (`-492.9 tr`).
  - Cộng hưởng tại **`NAM × MARKETPLACE`**: giá vốn `81.89%` + chiết khấu sàn `20.66%` → **lỗ gộp `-331.54 triệu` (biên `-3.62%`)**, đóng góp **`26.97%`** mức giảm toàn công ty.
- **Hình ảnh/Biểu đồ chèn:** `outputs/task4/charts/03_decomp_by_region_and_stores.png`.

### Slide 9 — Insight 3: Đứt gãy doanh số `PHONE` (`-46.53%`) & Đánh giá dịch vụ bảo hành `SUPPORT`
- **Tiêu đề kết luận:** `PHONE` mất `-9.30 điểm %` tỷ trọng trên cả 3 kênh (`38.26%` mức giảm GP), nhưng KHÔNG xuất phát từ khủng hoảng bảo hành cục bộ.
- **Nội dung chính:**
  - Doanh thu `PHONE` giảm `-46.53%` (`35.50 → 18.98 tỷ VNĐ`), tỷ trọng rơi `27.05% → 17.75%`, kéo giảm trên cả `MARKETPLACE` (`-59.67%`), `STORE` (`-40.04%`) và `WEB` (`-39.59%`).
  - KPI Mục 5 (`SUPPORT`): toàn công ty **`75.07%`** (`29,835/39,745`), đồng đều cả 4 nhóm (`74.55%–75.60%`, `event_score_mean` quanh `2.97–3.01`).
  - Giới hạn diễn giải bắt buộc: `SUPPORT ≠ lỗi kỹ thuật sản phẩm`; `event_score` giả lập không dùng chấm điểm nhân viên.
- **Hình ảnh/Biểu đồ chèn:** `outputs/task4/charts/04_decomp_by_category_and_warranty.png`.

### Slide 10 — Hai Hành động quản trị: Khóa trần chiết khấu sàn & Tái cấu trúc danh mục `PHONE + ACCESSORY`
- **Tiêu đề kết luận:** Hành động 1 chặn lỗ tức thời trên `MARKETPLACE` (ưu tiên miền `NAM`); Hành động 2 phục hồi `PHONE` kèm bán chéo biên cao trên `STORE`/`WEB`.
- **Nội dung chính:**
  - **Hành động 1 (Chiết khấu):** Hard Cap động trên OMS theo công thức $d_{\max} = 1 - \frac{c}{p(1-\text{GM}_{\text{floor}})}$ (khóa chiết khấu sàn miền `NAM` ở `10–13%`, biên mục tiêu `≥ 9%` toàn sàn & `≥ 6%` tại `NAM × MARKETPLACE`).
  - **Hành động 2 (Danh mục):** Gói Combo `PHONE + ACCESSORY` chiết khấu ròng `≤ 8%` trên `STORE`/`WEB` cho khách `PRIORITY`/`REGULAR` (mục tiêu `PHONE` hồi `+25–35%`, tỷ lệ đính kèm phụ kiện `≥ 35%`, giữ biên `≥ 14%`).
  - Nêu rõ KPI bảo vệ (Guardrail), chu kỳ đo (ngày/tuần/tháng) và giới hạn (phí sàn chưa tách, yếu tố nguồn cung model mới).
- **Hình ảnh/Biểu đồ chèn:** Bảng tóm tắt 4 trụ cột (Đối tượng | Cách làm | KPI chính + Guardrail | Giới hạn) trích từ `docs/executive_report.md`.

### Slide 11 — Kiểm thử hệ thống, Đối soát độc lập & Nhật ký sửa lỗi (Task 5)
- **Tiêu đề kết luận:** `10/10` test case tự động PASS, đối soát độc lập `5/5` KPI lệch `0 VNĐ`, Idempotency & Fail-safe đã chứng minh thực tế.
- **Nội dung chính:**
  - 10 test case (`tests/test_agent_pipeline.py`) + 6 test API live (`tests/test_web_api.py`): chuẩn hóa, khử trùng + chặn xung đột, cách ly, ngoại lai, nối bảng, `ROUND_HALF_UP`, `0 -> NA`, `replay_batch.csv` x2, thiếu cột `unit_price`.
  - Nhật ký sửa lỗi (`outputs/audit_bugfix_log.md`): chuyển Asymmetric Bridge (`42.27%/57.73%`) sang Shapley đối xứng (`35.70%/64.30%`), đồng nhất chiết khấu gia quyền doanh thu (`6.80% → 20.69%`), dùng `Decimal ROUND_HALF_UP`.
  - Benchmark 2 lần chạy full `48,480` dòng + `72,202` sự kiện: `~3.65s` và `~3.76s`, kết quả khớp 100%.
- **Hình ảnh/Biểu đồ chèn:** Ảnh chụp Tab 4 Web Agent (bảng 10 test case & bảng đối soát 0 VNĐ).

### Slide 12 — Demo trực tuyến trên URL Vercel & Q&A
- **Tiêu đề kết luận:** Trải nghiệm AI Agent chạy thật 100% trực tuyến — Giảng viên tự chọn/tải dữ liệu và kiểm chứng 0 VNĐ trong 4 giây.
- **Nội dung chính:**
  - Mã QR / Đường dẫn URL Vercel: `[DÁN URL VERCEL SAU KHI DEPLOY]`
  - Tóm tắt 4 bước demo live (5–7 phút) sẽ trình diễn ngay sau slide này.
  - Cảm ơn Ban Giám khảo / Giảng viên & Mở phần hỏi đáp theo bảng phân công.
- **Hình ảnh/Biểu đồ chèn:** QR Code dẫn đến URL Vercel triển khai.

---

## PHẦN 2: KỊCH BẢN DEMO TRỰC TIẾP TRÊN URL VERCEL (5–7 PHÚT)

| Bước | Thời lượng | Thao tác trực tiếp trên URL Vercel | Điểm cần nhấn mạnh với Giảng viên |
|---:|---:|---|---|
| **Bước 1** | 1.5 phút | Mở URL Vercel → tại **Tab 1**, bấm **"Chạy bộ dữ liệu gốc Đề 01 (48,480 dòng)"** (hoặc tải 1 tệp CSV bất kỳ chuẩn `source_A`/`source_B`). | Chỉ rõ thanh tiến trình 4 Skills chạy thật trong ~3–4 giây (thuần Python stdlib, không hardcode). Đối chiếu ngay số chuẩn: `48,480 = 45,120 + 2,880 + 480`, Doanh thu `489,445,310,800 VNĐ`, **4/4 Gates PASS**. |
| **Bước 2** | 2.0 phút | Chuyển sang **Tab 2** (xem 4 biểu đồ tương tác + Mean `12.31 tr` vs Median `10.64 tr`, `Spearman = -0.8724`, Top ngoại lai `887.55 tr` được giữ lại) → chuyển **Tab 3**, bấm chuyển qua lại 4 chiều (**Kênh**, **Nhóm SP**, **Vùng**, **Top 10 Cửa hàng**, **Phân khúc**, **Vùng × Kênh**). | Chỉ rõ `ΔGP = -9,256,498,650 VNĐ (-43.84%)`, cầu nối Shapley `64.30% Margin / 35.70% Revenue`, huy hiệu **"Sai lệch đối soát = 0 VNĐ"** ở mọi chiều, cảnh báo **không cộng gộp 2 chiều**, và hộp cảnh báo `SUPPORT ≠ lỗi sản phẩm`. |
| **Bước 3** | 1.5 phút | Quay lại **Tab 1**, bấm nút **"Chạy thử Replay Idempotency (`replay_batch.csv` x2)"**. | Chỉ bảng đối chiếu Lần 1 vs Lần 2: cùng `46,120` `record_id` hợp lệ, cùng tổng doanh thu `500,382,755,425 VNĐ`, lịch sử 2025 bất biến (`489,445,310,800 VNĐ`), và tháng `2026-01` hiện tỷ lệ hoàn thành chỉ tiêu = **`NA`** (không phải `0%`). |
| **Bước 4** | 1.5 phút | Bấm nút **"Giả lập lỗi thiếu cột bắt buộc (Fail-safe)"** → sau đó mở **Tab 4** bấm tải xuống `kpi_q3_vs_q4.csv` / `all_outputs.zip` và cho xem bảng 10 Test Cases + Nhật ký sửa lỗi. | Chứng minh hệ thống trả về **HTTP 400 `SchemaValidationError`** (chỉ rõ thiếu `unit_price`), chặn xuất kết quả hỏng VÀ **giữ nguyên 100% bảng/biểu đồ hợp lệ trước đó** trên màn hình; chứng minh nút tải file `/tmp/` hoạt động thật. |

---

## PHẦN 3: BẢNG PHÂN CÔNG PHẦN VIỆC & TRÁCH NHIỆM GIẢI TRÌNH KHI HỎI ĐÁP

*(Điền tên thành viên thực tế của nhóm hoặc tên cá nhân nếu làm độc lập trước khi nộp bài.)*

| Thành viên | Phần việc chính | Skill & Tệp phụ trách | Chỉ số & Phép kiểm tra sẽ trực tiếp giải thích khi giảng viên hỏi |
|---|---|---|---|
| `[ĐIỀN TÊN THÀNH VIÊN 1 / CÁ NHÂN]` | Thiết kế kiến trúc Agent (Task 1) & Chuẩn bị, hợp nhất dữ liệu (Task 2) | `skills/data_prep_skill.py`, `skills/orchestrator.py`, `docs/task1_agent_architecture.md`, `outputs/task2/*` | Quy tắc ánh xạ `schema_mapping.json`, đối soát Gate 1 (`48,480 = 45,120 + 2,880 + 480`), cách giữ ngoại lai hợp lệ (`max = 887.55 tr`), tiền tổng hợp `72,202` dòng `events.csv` trước nối (Gate 2 = 0 VNĐ), làm tròn `ROUND_HALF_UP`. |
| `[ĐIỀN TÊN THÀNH VIÊN 2 / CÁ NHÂN]` | Khám phá dữ liệu EDA & Hình thành giả thuyết (Task 3) | `skills/eda_skill.py`, `scripts/generate_charts.py`, `outputs/task3/*` | Giải thích Mean (`12.31 tr`) > Median (`10.64 tr`), `std (ddof=1) = 18.94 tr`, lý do chọn `Spearman = -0.8724` (`n_pairs = 39,745`) thay vì Pearson, diễn giải 4 biểu đồ EDA và 2 giả thuyết H1/H2. |
| `[ĐIỀN TÊN THÀNH VIÊN 3 / CÁ NHÂN]` | Tính KPI & Chẩn đoán Q3 vs Q4 (Task 4) + Báo cáo điều hành | `skills/kpi_skill.py`, `skills/diagnosis_skill.py`, `outputs/task4/*`, `docs/executive_report.md` | 5 KPI chung + KPI Mục 5 (`SUPPORT = 75.07%`), xử lý mẫu số `0 -> NA`, Gate 3 & Gate 4 (`0 VNĐ`), Shapley Bridge (`64.30%` Margin / `35.70%` Revenue), 3 Insight định lượng, quy tắc không cộng 2 chiều & 2 Hành động quản trị. |
| `[ĐIỀN TÊN THÀNH VIÊN 4 / CÁ NHÂN]` | Kiểm thử Task 5, Đóng gói Web AI Agent & Triển khai Vercel | `tests/test_agent_pipeline.py`, `tests/test_web_api.py`, `api/index.py`, `web/*`, `vercel.json`, `outputs/audit_bugfix_log.md` | Demo trực tiếp URL Vercel, giải thích 10 test case, đối soát độc lập 5 KPI (`0 VNĐ`), cơ chế `replay_batch.csv` x2 Idempotency, Fail-safe thiếu cột `unit_price`, nhật ký sửa lỗi `BUG-01..03` và benchmark 2 lần chạy. |
