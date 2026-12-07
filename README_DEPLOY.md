# Hướng dẫn Chạy cục bộ & Triển khai 1 lần lên Vercel — DA301 Đề 01

**Dự án:** Minh Quang Retail — Margin Diagnosis AI Agent (DA301 Đề 01)  
**URL Triển khai trực tuyến:** `https://da301giuaki.vercel.app`  
**Tài khoản đăng nhập:** Không yêu cầu đăng nhập (mở công khai cho giảng viên kiểm thử trực tiếp).

---

## 1. Kiến trúc tối ưu cho Vercel Serverless
- **Backend (`api/index.py` + `skills/`):** Thuần **100% thư viện chuẩn Python** chuẩn PEP-3333 WSGI (`app(environ, start_response)` dùng `csv`, `decimal.Decimal` với `ROUND_HALF_UP`, `math`, `json`, `io`, `zipfile`). Không cài `pandas`/`matplotlib` trên runtime Vercel → dung lượng triển khai siêu nhẹ (~10 MB, tránh lỗi giới hạn 250 MB) và chạy trọn `48,480` dòng giao dịch + `72,202` sự kiện trong **~3–4 giây**.
- **Frontend (`public/` & `web/`):** Giao diện 4 Tab responsive bằng HTML + Tailwind CDN + **Chart.js 4** vẽ biểu đồ tương tác trực tiếp từ JSON trả về của phiên chạy thật (không hardcode bất kỳ con số nào). Thư mục `public/` giúp Vercel phục vụ trực tiếp qua Edge CDN (có dự phòng trong `api/index.py`).
- **Lưu trữ phiên tải về:** Ghi vào `/tmp/da301_sessions/<session_id>/` (tương thích hệ thống tệp read-only của Vercel) kèm cơ chế dự phòng stateless khi container tái khởi động.

---

## 2. Chạy và kiểm thử cục bộ trên máy cá nhân

### Khởi động Web AI Agent tại local (không cần cài thêm thư viện nào)
```powershell
python scripts/run_local_web.py
```
Mở trình duyệt truy cập: `http://127.0.0.1:8000`

### Chạy lại toàn bộ pipeline Task 2–4 & sinh biểu đồ PNG (tùy chọn, cần `requirements-dev.txt`)
```powershell
pip install -r requirements-dev.txt
python scripts/run_all_tasks.py
python scripts/generate_charts.py
python scripts/generate_task5_evidence.py
```

### Chạy toàn bộ bộ kiểm thử tự động (10 test Task 5 + 6 test HTTP Web API)
```powershell
pytest -v
```

---

## 3. Triển khai lên Vercel trong 3 bước (Không cần cấu hình thủ công)

1. **Đẩy mã nguồn lên GitHub:**
   - Tạo 1 repository mới trên GitHub (ví dụ `da301-de01-minhquang-agent`), có thể để Public hoặc Private.
   - Chạy 4 lệnh Git từ thư mục gốc dự án:
     ```powershell
     git init
     git add .
     git commit -m "Complete DA301 De 01 AI Agent ready for Vercel"
     git branch -M main
     git remote add origin https://github.com/<TEN_GITHUB_CUA_BAN>/da301-de01-minhquang-agent.git
     git push -u origin main
     ```
2. **Import vào Vercel:**
   - Truy cập https://vercel.com/new → đăng nhập bằng GitHub → chọn repository `da301-de01-minhquang-agent` → bấm **Import**.
   - **Không cần sửa Framework Preset, Build Command hay Output Directory** vì `vercel.json` đã khai báo sẵn `excludeFiles` và `rewrites: /api/(.*) -> /api/index.py`, còn `public/` được Vercel tự động phục vụ tại `/`.
   - Bấm **Deploy** và chờ ~30–45 giây.
3. **Xác nhận sau khi Deploy:**
   - Mở URL dạng `https://<ten-du-an>.vercel.app`.
   - Kiểm tra trang tự động kích hoạt chạy bộ dữ liệu Đề 01 → hiện đủ `489,445,310,800 VNĐ`, `-9,256,498,650 VNĐ` và **4/4 Gates PASS**.
   - Dán URL này vào đầu file `README_DEPLOY.md` và Slide 12 trước khi nộp bài.

---

## 4. Hướng dẫn kiểm tra dành cho Giảng viên trên URL Vercel
1. **Tab 1 — Dữ liệu & Điều phối Agent:**
   - Bấm **"Chạy bộ dữ liệu gốc Đề 01 (48,480 dòng)"** hoặc chọn tệp CSV từ máy giảng viên (hỗ trợ cả `source_A` và `source_B`) rồi bấm **"Chạy Agent trên tệp tải lên"**.
   - Bấm **"Chạy thử Replay Idempotency (`replay_batch.csv` x2)"** để kiểm chứng Lần 1 = Lần 2 (`46,120` `record_id` hợp lệ, tổng doanh thu khớp 0 VNĐ, tháng `2026-01` hiện tỷ lệ hoàn thành chỉ tiêu = `NA`).
   - Bấm **"Giả lập lỗi thiếu cột bắt buộc (Fail-safe)"** để kiểm chứng hệ thống báo lỗi HTTP 400 (`SchemaValidationError`, thiếu `unit_price`) và giữ nguyên toàn bộ kết quả hợp lệ trước đó.
2. **Tab 2 — Chất lượng dữ liệu & EDA:** Xem đối soát `48,480 = 45,120 + 2,880 + 480`, lý do cách ly, ngoại lai hợp lệ được giữ lại (`max = 887.55 triệu VNĐ`) và 4 biểu đồ tương tác.
3. **Tab 3 — KPI & Chẩn đoán Q3 vs Q4/2025:** Xem 5 KPI chung + 1 KPI `SUPPORT` (`75.07%`), bấm chuyển đổi 4+ chiều phân rã độc lập (đối soát `0 VNĐ` mỗi chiều), xem bảng bảo hành và hộp cảnh báo giới hạn diễn giải.
4. **Tab 4 — Tải sản phẩm & Nhật ký kiểm thử:** Tải trực tiếp từng tệp CSV hoặc trọn bộ `all_outputs.zip` từ phiên chạy, xem 10 test case Task 5, đối soát độc lập 5 KPI và nhật ký sửa lỗi.
