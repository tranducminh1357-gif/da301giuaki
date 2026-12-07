# BÁO CÁO ĐIỀU HÀNH QUẢN TRỊ: CHẨN ĐOÁN SUY GIẢM BIÊN LỢI NHUẬN GỘP QUÝ III → QUÝ IV/2025

**Đơn vị:** Công ty bán lẻ công nghệ Minh Quang *(dữ liệu giả lập phục vụ bài thi DA301 — Đề 01)*  
**Đối tượng nhận báo cáo:** Ban Giám đốc, Giám đốc Kinh doanh, Trưởng phòng Tài chính  
**Phạm vi dữ liệu:** Toàn bộ lịch sử giao dịch năm 2025 (`48,480` dòng thô từ `source_A.csv` và `source_B.csv`, sau chuẩn hóa & khử trùng còn `45,120` dòng sạch, gồm `39,745` giao dịch `COMPLETED`, nối với `72,202` sự kiện `events.csv` đã tiền tổng hợp) — không lấy mẫu nhỏ, không cộng gộp lô kiểm thử `replay_batch.csv` (`2026-01`).

> **Phạm vi & Quy ước tài chính (`DATA_DICTIONARY.md`):** Doanh thu và giá vốn theo quy ước bài thi **không gồm VAT**; lợi nhuận phân tích là **lợi nhuận gộp** (chưa trừ chi phí cố định như lương, mặt bằng, vận hành). Mọi con số được trích trực tiếp từ các tệp kiểm chứng trong `outputs/task2..5/`, đạt **4/4 Quality Gates PASS** và sai lệch đối soát **0 VNĐ**.

---

## 1. TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY — CẤU TRÚC MINTO PYRAMID)

### Kết luận trả lời trực diện Ban Giám đốc
**Mâu thuẫn giữa Giám đốc Kinh doanh và Trưởng phòng Tài chính đã có câu trả lời định lượng rõ ràng:** Dù tỷ lệ hoàn thành chỉ tiêu doanh thu quý IV/2025 nhích nhẹ từ **`97.22%`** lên **`97.54%`** (`+0.31 điểm %`, nguồn: `outputs/task4/kpi_q3_vs_q4.csv`), điều này chủ yếu đến từ việc **hạ chỉ tiêu kế hoạch Q4 xuống `-18.79%`** (`134.98 tỷ` → `109.62 tỷ VNĐ`). Trên thực tế, **doanh thu giảm `-18.53%`** (`-24,319,789,650 VNĐ`) còn **lợi nhuận gộp rơi tự do `-43.84%`** — bốc hơi **`-9,256,498,650 VNĐ`** (từ `21,112,979,475 VNĐ` xuống `11,856,480,825 VNĐ`), kéo biên lợi nhuận gộp toàn công ty mất **`-5.00 điểm %`** (từ `16.09%` xuống `11.09%`, nguồn: `outputs/task4/kpi_q3_vs_q4.csv`).

Phân rã cầu nối đối xứng Shapley (`outputs/task4/diagnosis_summary.json`) chứng minh **sự bào mòn biên lợi nhuận (Margin Effect) là nguyên nhân chi phối chính, chiếm `64.30%`** (`-5.95 tỷ VNĐ`), trong khi **sụt giảm quy mô doanh thu (Revenue Effect) chiếm `35.70%`** (`-3.30 tỷ VNĐ`, sai lệch cầu nối `= 0.00 VNĐ`).

| Chỉ tiêu trọng yếu (Toàn công ty) | Cả năm 2025 | Q3/2025 | Q4/2025 | Thay đổi (Δ) | % QoQ | Tệp nguồn kiểm chứng |
|---|---:|---:|---:|---:|---:|---|
| Tổng doanh thu (`COMPLETED`, VNĐ) | `489,445,310,800` | `131,236,421,475` | `106,916,631,825` | `-24,319,789,650` | `-18.53%` | `outputs/task4/kpi_q3_vs_q4.csv` |
| Tổng giá vốn (COGS, VNĐ) | `415,438,794,000` | `110,123,442,000` | `95,060,151,000` | `-15,063,291,000` | `-13.68%` | `outputs/task4/kpi_q3_vs_q4.csv` |
| Tổng lợi nhuận gộp (GP, VNĐ) | `74,006,516,800` | `21,112,979,475` | `11,856,480,825` | **`-9,256,498,650`** | **`-43.84%`** | `outputs/task4/kpi_q3_vs_q4.csv` |
| Biên lợi nhuận gộp (`SUM(g)/SUM(r)`) | `15.1205%` | `16.09%` | `11.09%` | `-5.00 điểm %` | `-31.07%` | `outputs/task4/kpi_q3_vs_q4.csv` |
| Giá trị giao dịch hoàn tất BQ (AOV, VNĐ) | `12,314,639` | `12,788,581` | `11,154,578` | `-1,634,003` | `-12.78%` | `outputs/task4/kpi_q3_vs_q4.csv` |
| Tỷ lệ hoàn thành chỉ tiêu | `97.32%` | `97.22%` | `97.54%` | `+0.31 điểm %` | `+0.32%` | `outputs/task4/kpi_q3_vs_q4.csv` |
| Tỷ lệ liên hệ bảo hành (`SUPPORT`) | `75.07%` (`29,835/39,745`) | `75.15%` | `75.70%` | `+0.56 điểm %` | `+0.74%` | `outputs/task4/kpi_q3_vs_q4.csv` |

**Ba nhóm đóng góp lớn nhất vào mức giảm `-9.26 tỷ VNĐ` trên từng chiều độc lập (sai lệch đối soát mỗi chiều = `0 VNĐ`):**
1. **Theo Kênh (`outputs/task4/decomp_channel.csv`):** `MARKETPLACE` đóng góp **`75.87%`** (`-7.02 tỷ VNĐ`) và chuyển sang **lỗ gộp `-76.38 triệu VNĐ`** (biên `-0.27%`).
2. **Theo Vùng / Cửa hàng (`outputs/task4/decomp_region.csv`, `outputs/task4/decomp_store.csv`):** Miền `NAM` đóng góp **`43.81%`** (`-4.06 tỷ VNĐ`), chiếm **7/10 cửa hàng giảm sâu nhất** (`U023`, `U020`, `U017`, `U002`, `U029`, `U008`, `U014`, bên cạnh `U025` miền `TRUNG`).
3. **Theo Nhóm sản phẩm (`outputs/task4/decomp_category.csv`):** `PHONE` đóng góp **`38.26%`** (`-3.54 tỷ VNĐ`) do doanh thu lao dốc `-46.53%` trên cả 3 kênh.

*(Lưu ý bắt buộc: Không cộng gộp `75.87% + 43.81% + 38.26%` vì đây là 3 chiều phân rã độc lập của cùng một tổng `-9.26 tỷ VNĐ`.)*

---

## 2. BA INSIGHT TRỌNG TÂM CÓ DẪN CHỨNG ĐỊNH LƯỢNG

### Insight 1 — Bẫy chiết khấu sâu trên kênh `MARKETPLACE` là "điểm chảy máu" số 1 (`75.87%` mức giảm GP)
- **Bằng chứng định lượng (`outputs/task4/decomp_channel.csv`, `outputs/task3/eda_summary.json`):**
  - Từ Q3 sang Q4/2025, tỷ lệ chiết khấu gia quyền theo doanh thu trên `MARKETPLACE` tăng vọt **`+13.89 điểm %`**, từ **`6.80%`** lên **`20.69%`**. Trong khi đó, `STORE` (`6.86% → 6.39%`) và `WEB` (`6.54% → 6.30%`) gần như không tăng chiết khấu.
  - Hệ quả trực tiếp: Lợi nhuận gộp `MARKETPLACE` rơi từ `+6,946,552,250 VNĐ` (biên `16.05%`) xuống **lỗ gộp `-76,384,000 VNĐ`** (biên **`-0.27%`**), đóng góp **`-7,022,936,250 VNĐ` (`75.87%` toàn bộ mức giảm GP công ty)** — trong đó riêng **Margin Effect trên `MARKETPLACE` là `-5.84 tỷ VNĐ`**.
  - Diễn biến này khớp tuyệt đối với phát hiện EDA trên toàn bộ **`n_pairs = 39,745`** giao dịch `COMPLETED` năm 2025: hệ số tương quan hạng **`Spearman ρ = -0.8724`** (`Pearson r = -0.8821`, `outputs/task3/eda_summary.json`). Ở mặt bằng giá vốn ~`78%–79%` giá niêm yết, bất kỳ mức chiết khấu nào vượt ngưỡng ~`21%` đều lập tức đẩy giao dịch về **biên lợi nhuận âm** (bán càng nhiều càng lỗ).
  - Ngược lại, `WEB` và `STORE` vẫn giữ vững biên gộp khỏe (`15.26%` và `15.09%`), chỉ đóng góp lần lượt `11.20%` và `12.93%` mức giảm GP chủ yếu do sản lượng sụt giảm.
- **Kết luận giả thuyết H1:** **ĐƯỢC CHỨNG MINH.** Mở rộng kênh trực tuyến bằng cách xả chiết khấu trên sàn `MARKETPLACE` không những không kéo doanh số sàn tăng (doanh thu sàn vẫn giảm `-34.65%`) mà còn phá hủy toàn bộ lợi nhuận gộp của kênh.

### Insight 2 — Cú sốc kép giá vốn tại miền `NAM` (`+4.00 điểm %`) & điểm nóng lỗ gộp `NAM × MARKETPLACE`
- **Bằng chứng định lượng (`outputs/task4/decomp_region.csv`, `outputs/task4/decomp_store.csv`, `outputs/task4/decomp_region_x_channel.csv`, `outputs/task4/diagnosis_summary.json`):**
  - Xét theo vùng địa lý, miền **`NAM`** đóng góp **`43.81%`** mức giảm GP (`-4,055,588,850 VNĐ`, biên gộp rơi từ `16.26%` xuống `8.31%`), vượt xa `BAC` (`28.26%`, `-2.62 tỷ`) và `TRUNG` (`27.93%`, `-2.59 tỷ`).
  - Trong **Top 10 cửa hàng giảm GP sâu nhất** (`outputs/task4/decomp_store.csv`), có tới **7/10 cửa hàng thuộc miền `NAM`**: đứng đầu là `U023` (`-541.54 triệu`, biên `16.90% → 6.73%`), `U020` (`-505.62 triệu`), `U017` (`-464.57 triệu`, biên rơi sâu nhất còn `5.72%`), `U002` (`-452.99 triệu`), `U029` (`-437.82 triệu`), `U008` (`-421.95 triệu`), `U014` (`-369.65 triệu`), xen kẽ `U025` miền `TRUNG` (`-492.86 triệu`), `U021` miền `BAC` (`-383.06 triệu`) và `U022` miền `TRUNG` (`-374.24 triệu`).
  - **Bóc tách nguyên nhân gốc (loại trừ yếu tố nhiễu `promo_index`):** Chỉ số bối cảnh khuyến mại `promo_index` tại miền `NAM` chỉ nhích nhẹ từ **`4.40` lên `4.67`** (`+0.27`, thậm chí thấp hơn mức tăng `+0.50` của miền `TRUNG`: `4.43 → 4.93`). Nguyên nhân thực sự nằm ở **cú sốc giá vốn đặc thù tại miền `NAM`**: tỷ lệ giá vốn trên giá niêm yết (`cost_to_list`) tại miền `NAM` nhảy vọt **`+4.00 điểm %`** (từ **`77.96%` lên `81.96%`**), trong khi miền `BAC` (`77.98% → 77.89%`) và `TRUNG` (`78.17% → 77.89%`) giữ nguyên ổn định!
  - **Hiệu ứng cộng hưởng tại điểm nóng `NAM × MARKETPLACE`:** Khi cú sốc giá vốn miền `NAM` (`81.89%`) cộng hưởng với chiết khấu sàn `20.66%` (`outputs/task4/decomp_region_x_channel.csv`), tổ hợp **`NAM × MARKETPLACE`** rơi xuống **biên lợi nhuận gộp `-3.62%`** (lỗ gộp `-331.54 triệu VNĐ`), một mình chiếm tới **`26.97%`** (`-2.50 tỷ VNĐ`) tổng mức giảm GP của toàn công ty — trong khi `BAC × MARKETPLACE` (`+1.47%`) và `TRUNG × MARKETPLACE` (`+1.20%`) vẫn còn dương nhẹ.

### Insight 3 — Sụt giảm cơ cấu nhóm `PHONE` (`-46.53%` doanh thu) & đánh giá khách quan dịch vụ bảo hành `SUPPORT`
- **Bằng chứng định lượng (`outputs/task4/decomp_category.csv`, `outputs/task4/decomp_category_x_channel.csv`, `outputs/task4/warranty_by_category.csv`):**
  - Nhóm **`PHONE`** dẫn đầu mức giảm lợi nhuận gộp theo nhóm hàng: **`-3,541,160,725 VNĐ`** (**`38.26%`** tổng mức giảm), cao gần gấp đôi từng nhóm còn lại (`HOME_DEVICE` `21.23%`, `ACCESSORY` `20.42%`, `LAPTOP` `20.09%`).
  - Khác với `MARKETPLACE` (lỗi do biên), cú sụt của `PHONE` mang tính **đứt gãy doanh số diện rộng trên cả 3 kênh**: doanh thu `PHONE` giảm **`-46.53%`** (`35.50 tỷ → 18.98 tỷ VNĐ`), làm tỷ trọng doanh thu rơi **`-9.30 điểm %`** (từ **`27.05%` xuống `17.75%`**). Cụ thể theo `outputs/task4/decomp_category_x_channel.csv`, `PHONE` giảm mạnh doanh thu ở cả `MARKETPLACE` (`-59.67%`), `STORE` (`-40.04%`) và `WEB` (`-39.59%`). Trong khi đó, trên `WEB` và `STORE`, các nhóm `ACCESSORY`, `LAPTOP`, `HOME_DEVICE` vẫn duy trì doanh số ổn định (`-7.91%` đến `+4.75%`) và giữ biên gộp tốt (`14.75%–15.67%`).
  - **Kiểm tra giả thuyết khủng hoảng chất lượng sản phẩm qua KPI Mục 5 (`outputs/task4/warranty_by_category.csv`):** Toàn năm 2025 có **`75.07%`** giao dịch `COMPLETED` phát sinh ít nhất một liên hệ bảo hành `SUPPORT` (`29,835 / 39,745`). Tỷ lệ này **phân bố gần như đồng đều tuyệt đối** giữa cả 4 nhóm hàng: `PHONE` (`75.60%`, `event_score_mean = 3.0128`), `ACCESSORY` (`75.48%`, `2.9988`), `LAPTOP` (`74.61%`, `3.0131`), và `HOME_DEVICE` (`74.55%`, `2.9734`). Chênh lệch lớn nhất giữa các nhóm chỉ là `1.05 điểm %`.
  - **Hàm ý quản trị & giới hạn diễn giải:** Không có bằng chứng cho thấy cú sụt `PHONE` xuất phát từ một sự cố lỗi kỹ thuật cục bộ của riêng ngành hàng điện thoại. Đồng thời cần nhấn mạnh theo `DATA_DICTIONARY.md`: sự kiện `SUPPORT` bao gồm mọi tương tác sau bán (hỏi đáp, cài đặt, kích hoạt bảo hành), **không đồng nghĩa sản phẩm lỗi**, và `event_score` (1–5) là điểm giả lập, **không dùng để đánh giá nhân viên**.
- **Kết luận giả thuyết H2:** **ĐƯỢC CHỨNG MINH.** Cơ cấu `PHONE` thu hẹp sâu trên cả 3 kênh cộng hưởng với cú sốc giá vốn miền `NAM` đã khuếch đại mức suy giảm tổng thể.

---

## 3. GIẢI THÍCH HỆ THỐNG CHỈ SỐ BẰNG NGÔN NGỮ QUẢN TRỊ

1. **Mean (`12.31 triệu VNĐ`) vs. Median (`10.64 triệu VNĐ`) & Độ lệch chuẩn `std (ddof=1)` (`18.94 triệu VNĐ`) — nguồn `outputs/task3/eda_summary.json`:**
   - Trên tập `n = 39,745` giao dịch `COMPLETED` năm 2025 (đơn vị: VNĐ, không VAT), **trung bình (`Mean = 12,314,639 VNĐ`) cao hơn trung vị (`Median = 10,643,325 VNĐ`) khoảng `1.67 triệu VNĐ`**. Nguyên nhân trực tiếp từ dữ liệu: phần lớn khách lẻ có đơn hàng tập trung trong khoảng `P25–P75` (`5.80 – 16.10 triệu VNĐ`), nhưng tồn tại nhóm **đơn hàng lô/B2B hợp lệ số lượng lớn** (ngoại lai hợp lệ được giữ lại theo Quy tắc 4, lớn nhất đạt `887,550,000 VNĐ`) kéo đuôi phải lên cao.
   - **Độ lệch chuẩn mẫu (`ddof=1`, `18.94 triệu VNĐ`) lớn hơn cả giá trị trung bình**, cho thấy giá trị đơn hàng phân tán rất rộng giữa đơn bán lẻ thông thường và đơn mua lô. Khi hoạch định chính sách giá cho khách lẻ, lãnh đạo nên tham chiếu **Median (`10.64 triệu`) và dải `P25–P75`** thay vì chỉ nhìn Mean để tránh bị các đơn lô lớn làm méo nhận định.
2. **Hệ số tương quan `Spearman ρ = -0.8724` (`n_pairs = 39,745`) — nguồn `outputs/task3/eda_summary.json`:**
   - Cho biết khi tỷ lệ chiết khấu tăng lên, biên lợi nhuận gộp giao dịch giảm xuống theo chiều **nghịch biến rất mạnh**. Chúng tôi chọn **Spearman** thay vì Pearson vì chiết khấu được áp theo các bậc rời rạc và công thức biên $g/r = 1 - \frac{c}{p(1-d)}$ là hàm đơn điệu phi tuyến; Spearman đo mối quan hệ thứ hạng bền vững trước ngoại lai. *Giới hạn:* tương quan cao không thay thế cho việc phân tích độc lập biến động giá vốn đầu vào (`unit_cost`) như tại miền `NAM`.
3. **5 KPI chung & 1 KPI riêng Mục 5 (`outputs/task4/kpi_q3_vs_q4.csv`):**
   - **Doanh thu (`SUM(r)`)** & **Lợi nhuận gộp (`SUM(g)`)**: đo quy mô bán ròng sau chiết khấu và phần tiền tạo ra trước chi phí cố định (mọi đơn `CANCELLED`/`RETURNED` ghi nhận `0`, làm tròn `ROUND_HALF_UP`).
   - **Biên lợi nhuận gộp (`SUM(g)/SUM(r)`)** & **Tỷ lệ hoàn thành chỉ tiêu (`SUM(r)/SUM(revenue_target)` tại cấp tháng–cửa hàng)**: luôn tính theo **tỷ số của tổng**, tuyệt đối không lấy trung bình cộng tỷ lệ của từng cửa hàng/đơn hàng. Khi mẫu số bằng `0` hoặc thiếu chỉ tiêu (như tháng `2026-01` của `replay_batch.csv`), hệ thống trả về **`NA`** thay vì gán `0%` gây hiểu nhầm "không đạt".
   - **AOV (`SUM(r)/COUNT(COMPLETED)`)**: giá trị bình quân mỗi đơn hàng thành công (giảm `-12.78%` trong Q4 do chiết khấu sâu và thiếu hụt đơn `PHONE`).
   - **Tỷ lệ liên hệ bảo hành `SUPPORT` (`29,835 / 39,745 = 75.07%`)**: đo tỷ lệ đơn hoàn tất có phát sinh chăm sóc/bảo hành sau bán — phục vụ hoạch định tải tổng đài CSKH, không dùng để quy kết tỷ lệ lỗi kỹ thuật.
4. **Quy tắc không cộng gộp phân rã 2 chiều khác nhau:**
   - Tổng chênh lệch theo Kênh (`-9.26 tỷ`), theo Vùng (`-9.26 tỷ`), theo Nhóm sản phẩm (`-9.26 tỷ`) và theo Phân khúc (`-9.26 tỷ`) đều độc lập khớp `0 VNĐ` với biến động tổng công ty. Mỗi chiều là một "lát cắt 100%" khác nhau của cùng một chiếc bánh — không được cộng đóng góp của `MARKETPLACE` (`75.87%`) với `NAM` (`43.81%`) hay `PHONE` (`38.26%`). Muốn biết giao điểm giữa 2 chiều, phải dùng bảng phân rã chéo `Vùng × Kênh` (`NAM × MARKETPLACE = 26.97%`).

---

## 4. HAI HÀNH ĐỘNG QUẢN TRỊ CỤ THỂ (CHIẾT KHẤU & CƠ CẤU DANH MỤC)

### Hành động 1 — Thiết lập Trần Chiết khấu Động theo Sàn Biên Lợi nhuận Gộp trên `MARKETPLACE` (Ưu tiên khóa lỗ tức thời tại cụm cửa hàng miền `NAM`)

1. **Đối tượng áp dụng cụ thể:**
   - Toàn bộ gian hàng thuộc kênh **`MARKETPLACE`**, áp dụng chế độ kiểm soát khẩn cấp bậc 1 ngay lập tức cho **10 cửa hàng miền `NAM`** (đặc biệt cụm giảm sâu nhất: `U023`, `U020`, `U017`, `U002`, `U029`, `U008`, `U014` — nơi `NAM × MARKETPLACE` đang âm biên `-3.62%`), sau đó đồng bộ sang `TRUNG` (ưu tiên `U025`, `U022`) và `BAC` (ưu tiên `U021`).
2. **Cách thực hiện trên hệ thống bán lẻ số:**
   - Cài đặt quy tắc **Hard Cap chiết khấu tự động** trực tiếp trên cổng đồng bộ giá/khuyến mại (OMS/Pricing Engine) kết nối sàn TMĐT: tính công thức trần chiết khấu tối đa theo từng SKU và vùng dựa trên giá vốn cập nhật thực tế:
     $$d_{\max} = 1 - \frac{\text{unit\_cost}}{\text{unit\_price} \times (1 - \text{GM}_{\text{floor}})}$$
   - Đặt ngưỡng sàn biên gộp tối thiểu $\text{GM}_{\text{floor}} = 8\%$ cho chiến dịch thường và $\ge 5\%$ cho flash-sale (với miền `NAM` có `cost_to_list = 81.96%`, trần chiết khấu tối đa tự động khóa quanh **`10%–13%`**, chặn hoàn toàn các mức xả `20%–29%` gây lỗ gộp).
   - Thiết lập quy trình duyệt 2 cấp (Tài chính + Kinh doanh) cho mọi voucher sàn vượt trần; song song đàm phán lại giá nhập/chi phí vận chuyển nội vùng tại miền `NAM` để kéo tỷ lệ `cost_to_list` từ `81.96%` về ngưỡng chuẩn `~78%` của miền `BAC`/`TRUNG`.
3. **KPI theo dõi:**
   - **KPI chính:** Biên lợi nhuận gộp kênh `MARKETPLACE` (mục tiêu phục hồi từ `-0.27%` lên **`≥ 9.0%`**, riêng `NAM × MARKETPLACE` từ `-3.62%` lên **`≥ 6.0%`**); Chiết khấu gia quyền `MARKETPLACE` giảm từ `20.69%` về **`≤ 12.0%`**.
   - **KPI bảo vệ (Guardrail):** Tỷ lệ đơn hàng hủy (`CANCELLED`) trên `MARKETPLACE` không tăng quá `+2 điểm %`; tốc độ giảm doanh thu sàn sau khi siết chiết khấu không vượt quá `-15%` so với Q4 (đảm bảo lợi nhuận gộp tuyệt đối vẫn tăng ròng mạnh); tỷ lệ `cost_to_list` miền `NAM` giảm về `≤ 79.0%`.
   - **Chu kỳ đo:** Cảnh báo tự động **hằng ngày** cho các đơn có biên `< 5%`, rà soát điều hành **hằng tuần** và tổng kết **hằng tháng** tại cấp `(month, store_id)`.
4. **Giới hạn & Rủi ro:**
   - Giảm chiết khấu đột ngột trên sàn có thể làm giảm thứ hạng hiển thị (algorithmic ranking) và sản lượng ngắn hạn trong 2–4 tuần đầu.
   - Dữ liệu hiện tại chưa tách phí sàn/hoa hồng/phí vận chuyển cố định trong `unit_cost`, do đó mức sàn biên gộp `≥ 8%–9%` cần được Phòng Tài chính rà soát thêm với định phí thực tế của từng sàn trước khi chốt ngưỡng lâu dài.

---

### Hành động 2 — Tái cấu trúc Danh mục & Kích cầu có chọn lọc nhóm `PHONE` kết hợp Bán chéo `ACCESSORY` trên kênh `STORE` và `WEB`

1. **Đối tượng áp dụng cụ thể:**
   - Nhóm sản phẩm **`PHONE`** (đang giảm `-46.53%` doanh thu và mất `-9.30 điểm %` tỷ trọng) kết hợp nhóm **`ACCESSORY`** và **`HOME_DEVICE`** biên ổn định (`~15%`), tập trung triển khai trước trên 2 kênh chủ lực sinh lời cao là **`STORE`** (biên Q4 `15.09%`) và **`WEB`** (biên Q4 `15.26%`), hướng tới tập khách hàng **`PRIORITY`** và **`REGULAR`** (chiếm `67.63%` mức giảm GP theo phân khúc trong `outputs/task4/decomp_segment.csv`).
2. **Cách thực hiện trên hệ thống bán lẻ số:**
   - **Thay giảm giá sâu bằng gói Combo/Bundle giữ biên:** Trên `WEB` và POS tại `STORE`, triển khai gói "Mua `PHONE` kèm `ACCESSORY`" (ốp lưng, sạc nhanh, tai nghe) với ưu đãi quy đổi tương đương chiết khấu ròng `≤ 8%` trên tổng giỏ hàng thay vì giảm giá trực tiếp `20%+` lên máy lẻ.
   - **Tái phân bổ ngân sách khuyến mại & hiển thị:** Dịch chuyển ngân sách trợ giá từ các mã giảm giá lỗ trên `MARKETPLACE` sang chương trình khách hàng thân thiết (`PRIORITY`/`REGULAR`) trên `WEB`/`STORE` (thu cũ đổi mới, trả góp 0% chi phí chia sẻ với đối tác ngân hàng, tặng gói cài đặt tận nơi).
   - **Tối ưu trải nghiệm sau bán đi kèm gói bán:** Vì `75.07%` khách hàng liên hệ `SUPPORT` đồng đều ở cả 4 nhóm hàng, gắn mã QR hướng dẫn cài đặt & kích hoạt bảo hành tự động ngay trên hóa đơn `WEB`/`STORE` để chuyển hóa tương tác `SUPPORT` thành điểm chạm bán chéo phụ kiện cho khách hàng quay lại.
3. **KPI theo dõi:**
   - **KPI chính:** Doanh thu nhóm `PHONE` phục hồi tăng **`+25% đến +35%`** so với nền Q4 (`18.98 tỷ` → `24–26 tỷ VNĐ/quý`); tỷ trọng doanh thu `PHONE` quay lại mốc **`≥ 22%`**; lợi nhuận gộp kênh `STORE` + `WEB` tăng ròng tối thiểu **`+1.5 tỷ VNĐ/quý`**.
   - **KPI bảo vệ (Guardrail):** Biên lợi nhuận gộp nhóm `PHONE` trên `STORE`/`WEB` duy trì **`≥ 14.0%`** (không đánh đổi biên lấy doanh số); tỷ lệ đính kèm `ACCESSORY` trên mỗi đơn `PHONE` đạt **`≥ 35%`**; AOV toàn công ty phục hồi từ `11.15 triệu` lên **`≥ 12.2 triệu VNĐ/đơn`**.
   - **Chu kỳ đo:** Theo dõi doanh số & tỷ lệ bán chéo **hằng tuần**, đánh giá cơ cấu danh mục và biên ròng theo nhóm khách hàng **hằng tháng / hằng quý**.
4. **Giới hạn & Rủi ro:**
   - Dữ liệu Đề 01 chỉ phản ánh lịch sử 1 năm (`2025`) và không có biến tồn kho hay lịch ra mắt model điện thoại mới của hãng — nếu cú sụt `PHONE` Q4 chịu tác động từ thiếu nguồn hàng hoặc chu kỳ sản phẩm, gói combo chỉ giải quyết được phần cầu chứ không giải quyết được tắc nghẽn cung ứng.
   - Khách hàng nhạy cảm giá quen mua săn deal trên `MARKETPLACE` khó chuyển đổi hoàn toàn sang `WEB`/`STORE` trong ngắn hạn; cần theo dõi chặt tỷ lệ rời bỏ (`churn`) và không dùng `event_score` giả lập để ép KPI nhân viên cửa hàng.
