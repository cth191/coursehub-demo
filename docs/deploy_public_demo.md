# Hướng dẫn Public Demo miễn phí cho CourseHub (Điểm cộng Buổi 7)

Tài liệu này mô tả kiến trúc **hai origin** (Static Frontend + FastAPI Backend + PostgreSQL Cloud riêng) tuân thủ đầy đủ **Security Gate (Mục X & XIII)**:
- Chỉ sử dụng **100% dữ liệu giả lập** (`database/demo_public_init.sql`), tuyệt đối không đưa dữ liệu sinh viên thật lên Internet.
- Bắt buộc bật `DEMO_READ_ONLY=1` trên Backend public để chặn toàn bộ thao tác ghi (`POST`/`DELETE`/`PUT`/`PATCH` → HTTP `403`) ngay cả khi gọi trực tiếp bằng `curl`/Postman.
- Không commit mật khẩu/secret vào Git; cấu hình qua bảng Environment Variables của nhà cung cấp.

---

## Kiến trúc luồng request

```text
Browser (HTTPS)
  ├── Static Frontend (Render Static Site / Vercel) — VITE_API_BASE_URL nhúng lúc build
  └── FastAPI Backend (Render Web Service, DEMO_READ_ONLY=1, CORS_ORIGINS=<frontend-url>)
        └── PostgreSQL Demo riêng (Neon / Supabase, TLS sslmode=require)
```

---

## Bước 1. Tạo PostgreSQL demo riêng trên Neon (miễn phí, không cần thẻ)

1. Truy cập https://neon.tech → Đăng nhập bằng tài khoản **GitHub**.
2. Bấm **Create Project** (tên ví dụ: `coursehub-demo`, chọn region gần nhất như Singapore).
3. Mở tab **SQL Editor** trên Neon, copy toàn bộ nội dung tệp `database/demo_public_init.sql` và bấm **Run**.
   - Xác nhận kết quả cuối hiện 5 lớp (`DM-01` có `remaining = 0`, 4 lớp còn lại `remaining > 0`).
4. Quay lại trang **Connection Details**, copy chuỗi kết nối **Connection string** (dạng `postgresql://user:pass@ep-...neon.tech/neondb?sslmode=require`). Giữ bí mật, **không dán vào code hay README**.

---

## Bước 2. Deploy Backend + Frontend lặp lại được bằng Render Blueprint (`render.yaml`)

1. Push toàn bộ commit mới nhất lên GitHub (`cth191/coursehub-demo`, nhớ merge PR vào `main` trước hoặc chọn nhánh mong muốn).
2. Truy cập https://dashboard.render.com → Đăng nhập bằng **GitHub**.
3. Chọn **New + → Blueprint** → chọn repo `cth191/coursehub-demo` (Render tự đọc `render.yaml` ở thư mục gốc).
4. Trong màn hình tạo Blueprint, điền các biến `sync: false`:
   - Service `coursehub-api`:
     - `DATABASE_URL`: dán Connection String lấy từ Neon ở Bước 1.
     - `CORS_ORIGINS`: tạm để trống, sẽ điền ngay sau khi có URL của `coursehub-web`.
     - *(Đã cấu hình sẵn trong `render.yaml`: `DEMO_READ_ONLY=1`, `DB_SSLMODE=require`, startup `python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`).*
   - Service `coursehub-web`:
     - `VITE_API_BASE_URL`: tạm để trống, điền ngay sau khi có URL của `coursehub-api`.
5. Sau khi `coursehub-api` và `coursehub-web` được cấp URL HTTPS (ví dụ `https://coursehub-api-xxxx.onrender.com` và `https://coursehub-web-xxxx.onrender.com`):
   - Vào **coursehub-api → Environment**: cập nhật `CORS_ORIGINS=https://coursehub-web-xxxx.onrender.com` (không có dấu `/` ở cuối) → **Save & Deploy**.
   - Vào **coursehub-web → Environment**: cập nhật `VITE_API_BASE_URL=https://coursehub-api-xxxx.onrender.com` (không có dấu `/` ở cuối) → **Manual Deploy → Clear build cache & deploy** *(bắt buộc rebuild vì Vite nhúng `VITE_*` vào bundle tĩnh lúc build)*.

> **Phương án thay thế cho Frontend (Vercel):** Nếu muốn host Frontend trên Vercel thay vì Render Static Site, vào https://vercel.com → Import repo `cth191/coursehub-demo` → đặt **Root Directory** là `frontend` (đã có `frontend/vercel.json`) → thêm Environment Variable `VITE_API_BASE_URL=https://<url-render-api>` → bấm **Deploy**, rồi dán URL `https://<ten-app>.vercel.app` vào `CORS_ORIGINS` của Render Backend.

---

## Bước 3. Kiểm chứng sau khi Deploy (ghi làm bằng chứng)

Chạy script smoke test kèm kiểm tra chặn ghi `403` từ máy local:

```powershell
python scripts/smoke_release.py `
  --base-url https://<url-render-api> `
  --api-prefix "" `
  --check-read-only
```

Kỳ vọng 3 dòng `PASS`:
1. `PASS GET /health (HTTP 200 + JSON object)`
2. `PASS GET /sections?available_only=true (4 lớp)`
3. `PASS POST /enrollments blocked with HTTP 403 ({'detail': 'Public demo: read-only mode'})`

Sau đó mở URL Frontend HTTPS trên trình duyệt → mở **DevTools (F12) → Network**:
- Xác nhận không có lỗi CORS hay mixed-content (cả Frontend và API đều HTTPS).
- Tick *"Chỉ hiện lớp còn chỗ"* → thấy request `GET https://<url-render-api>/sections?available_only=true` trả `200`, lớp `DM-01` (`remaining = 0`) biến mất.
- Bấm thử nút **Đăng ký** → Backend trả `HTTP 403: Public demo: read-only mode`, dữ liệu không đổi.

---

## Bước 4. Quy trình CI/CD, Rollback và Xử lý sự cố

- **CI/CD lặp lại được:**
  - Mọi PR/push chạy GitHub Actions `.github/workflows/ci.yml` (Backend `pytest`, Frontend `npm test` + `npm run build`, Docker Compose build).
  - Sau khi CI xanh và merge vào `main`, Render/Vercel tự động build & deploy từ đúng commit/tag (`v0.7.0-rc1`).
- **Rollback khi bản mới lỗi:**
  - Trên Render Dashboard → mở **Events / Deploys** → chọn bản deploy ổn định trước đó → bấm **Rollback to this deploy** (hoặc `git revert <commit>` rồi push lên `main`).
- **Thu hồi khẩn cấp khi gặp sự cố bảo mật / lạm dụng:**
  1. Kiểm tra `DEMO_READ_ONLY=1` còn bật trên Backend; nếu lộ mật khẩu DB → **Rotate / Reset password** ngay trên Neon Dashboard và cập nhật lại `DATABASE_URL` trên Render.
  2. Có thể bấm **Suspend Service** trên Render để ngắt public access ngay lập tức.

---

## Giới hạn gói miễn phí & Tóm tắt bảo vệ (Mục XIII.3)

| Thành phần | Ghi chú kỹ thuật cần trình bày khi bảo vệ |
| --- | --- |
| **Frontend static** | Build bằng `npm ci && npm run build`, xuất ra `frontend/dist`. `VITE_API_BASE_URL` được nhúng cứng lúc build — đổi env phải rebuild. |
| **Backend FastAPI** | Chạy `python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`. Gói Render Free sẽ **sleep sau ~15 phút không có traffic**, request đầu tiên bị **cold start (~30–50s)**. |
| **PostgreSQL demo** | Nằm trên Neon/Supabase riêng biệt, chỉ chứa dữ liệu giả (`demo01@example.invalid`), kết nối qua TLS (`sslmode=require`). |
| **Domain / HTTPS** | Subdomain + chứng chỉ TLS được provider cấp sẵn, tránh lỗi mixed-content trên trình duyệt. |
| **Bảo mật demo** | Chưa có Authentication/Authorization nên **bắt buộc** bật `DEMO_READ_ONLY=1` ở Backend (`403`) và chỉ dùng dữ liệu giả. CORS chỉ áp dụng cho browser, không thay thế kiểm soát ghi ở server. |
