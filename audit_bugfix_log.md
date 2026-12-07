# Nhật ký Kiểm toán & Sửa lỗi (Audit & Bugfix Log — Task 5)

Tài liệu này ghi nhận các lỗi đã phát hiện trong quá trình xây dựng và kiểm toán 4 Skills (`data_prep_skill.py`, `eda_skill.py`, `kpi_skill.py`, `diagnosis_skill.py`), so sánh rõ kết quả **Trước khi sửa** và **Sau khi sửa**, cùng kết quả đối soát độc lập và benchmark 2 lần chạy liên tiếp trên toàn bộ bộ dữ liệu gốc Đề 01 (`Du_lieu/De_01/`).

## 1. Các lỗi đã phát hiện và khắc phục (Before / After)

### BUG-01 — Công thức phân rã Revenue Effect vs. Margin Effect phụ thuộc thứ tự mốc (Asymmetric Bridge)
- **Tệp ảnh hưởng:** `skills/diagnosis_skill.py`
- **Trước khi sửa:** Sử dụng phân rã bất đối xứng neo theo biên Q3 (`(R4 - R3) × GM3` và `R4 × (GM4 - GM3)`), cho kết quả:
  - Revenue Effect = `-3,912,505,491.58 VNĐ` (`42.27%`)
  - Margin Effect = `-5,343,993,158.42 VNĐ` (`57.73%`)
  - Hạn chế: Phần tương tác `ΔR × ΔGM` bị gán hoàn toàn vào một phía tùy theo chọn Q3 hay Q4 làm mốc.
- **Sau khi sửa:** Chuẩn hóa sang phân rã đối xứng **Shapley / Midpoint**:
  - $\text{Revenue Effect} = (R_4 - R_3) \times \frac{GM_3 + GM_4}{2} = -3,304,719,839.88\text{ VNĐ}\ (35.70\%)$
  - $\text{Margin Effect} = (GM_4 - GM_3) \times \frac{R_3 + R_4}{2} = -5,951,778,810.12\text{ VNĐ}\ (64.30\%)$
  - Tổng cầu nối = `-9,256,498,650.00 VNĐ`, sai lệch đối soát = `0.00 VNĐ`.

### BUG-02 — Không đồng nhất quy ước trọng số tỷ lệ chiết khấu gia quyền
- **Tệp ảnh hưởng:** `skills/diagnosis_skill.py`, `skills/kpi_skill.py`
- **Trước khi sửa:** Tính chiết khấu gia quyền theo giá niêm yết gộp (`SUM(gross_list - r) / SUM(gross_list)`), cho kết quả `MARKETPLACE` Q3 → Q4 là `7.07% → 21.00%` và `NAM × MARKETPLACE` Q4 là `20.97%`.
- **Sau khi sửa:** Thống nhất quy ước chiết khấu gia quyền theo doanh thu ghi nhận `SUM(discount_rate × r) / SUM(r)` ở cả `kpi_skill` và `diagnosis_skill`:
  - `MARKETPLACE` Q3 → Q4: `6.80% → 20.69%` (`+13.89 điểm %`)
  - `NAM × MARKETPLACE` Q4: `20.66%`
  - Kết quả thống nhất 100% giữa bảng KPI, bảng chẩn đoán, Web Agent và Báo cáo điều hành.

### BUG-03 — Tránh sai số làm tròn Banker's Rounding (`ROUND_HALF_EVEN`) của float mặc định
- **Tệp ảnh hưởng:** `skills/data_prep_skill.py`
- **Trước khi sửa:** Hàm `round()` chuẩn của Python trên kiểu `float` làm tròn nửa về số chẵn (`round(10.5) == 10`), có thể gây lệch 1 VNĐ trên các giao dịch có đuôi `.5` và vi phạm Mục 5 của `DATA_DICTIONARY.md`.
- **Sau khi sửa:** Chuyển toàn bộ phép tính tài chính sang `decimal.Decimal` với `quantize(Decimal('1'), rounding=ROUND_HALF_UP)`. Kiểm chứng qua `TC-06` (`1 × 21 × (1 - 0.5) = 10.5 -> 11 VNĐ`) và đối soát độc lập sai lệch `0 VNĐ` trên toàn bộ `489,445,310,800 VNĐ`.

## 2. Đối soát độc lập 5 KPI trọng yếu (Tách rời khỏi 4 Skills)

| STT | Chỉ tiêu KPI | Kết quả từ 4 Skills | Kết quả mã độc lập (`clean.csv` + `events.csv`) | Sai lệch | Kết luận |
|---:|---|---:|---:|---:|:---:|
| 1 | Tổng doanh thu năm 2025 | `489,445,310,800 VNĐ` | `489,445,310,800 VNĐ` | `0 VNĐ` | **PASS** |
| 2 | Tổng lợi nhuận gộp năm 2025 | `74,006,516,800 VNĐ` | `74,006,516,800 VNĐ` | `0 VNĐ` | **PASS** |
| 3 | Biên lợi nhuận gộp năm 2025 | `15.1205%` | `15.1205%` | `0.0000%` | **PASS** |
| 4 | Tỷ lệ liên hệ bảo hành `SUPPORT` | `75.07%` (`29,835 / 39,745`) | `75.07%` (`29,835 / 39,745`) | `0.00%` | **PASS** |
| 5 | Biến động lợi nhuận gộp Q3 → Q4/2025 | `-9,256,498,650 VNĐ` | `-9,256,498,650 VNĐ` | `0 VNĐ` | **PASS** |

## 3. Kết quả kiểm thử tự động & Benchmark 2 lần chạy liên tiếp
- Bộ kiểm thử `tests/test_agent_pipeline.py`: **10/10 test case PASS** (chuẩn hóa, khử trùng + chặn xung đột, cách ly + Gate 1, giữ ngoại lai hợp lệ, nối bảng an toàn + tiền tổng hợp 72.202 sự kiện, làm tròn `ROUND_HALF_UP` + mẫu số `0 -> NA`, đối soát độc lập, `replay_batch.csv` x2 idempotency, fail-safe thiếu cột `unit_price`, đối soát 0 VNĐ trên 7 chiều phân rã).
- Bằng chứng chi tiết thời gian chạy 2 lần liên tiếp và kết quả JSON được xuất tự động tại `outputs/task5/test_evidence.json`.
