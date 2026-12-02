# CourseHub Week 07 - Release Candidate

## Spec / Implementation
- Branch / PR / reviewer / commit: `week07-release-candidate` (điền link PR, reviewer và commit hash sau khi push/merge)
- Feature, AC1..AC6 (PASS/FAIL):
  - AC1 (Không tham số giữ nguyên kết quả & thứ tự): [PASS/FAIL]
  - AC2 (`available_only=true` chỉ giữ `remaining > 0`): [PASS/FAIL]
  - AC3 (`course_code` không phân biệt hoa/thường, trim khoảng trắng): [PASS/FAIL]
  - AC4 (Không có lớp khớp trả HTTP 200 và `[]`, không đổi sang 404): [PASS/FAIL]
  - AC5 (Không thay đổi schema, `POST`/`DELETE`, transaction, `FOR UPDATE`, `409`): [PASS/FAIL]
  - AC6 (Checkbox React gửi `available_only=true` qua HTTP, xác minh trong DevTools Network): [PASS/FAIL]
- Diff quan trọng và cách tự kiểm chứng:
  - `backend/app/section_filters.py`: hàm thuần Python `filter_sections`.
  - `backend/app/main.py`: tích hợp `filter_sections` vào `GET /sections`, đọc thêm `CORS_ORIGINS` từ env (không dùng `*`), giữ nguyên `POST`/`DELETE` và `demo_read_only_guard`.
  - `backend/app/database.py`: hỗ trợ `DATABASE_URL` và `DB_SSLMODE` cho PostgreSQL cloud, tương thích 100% với bộ biến `DB_*` local.
  - `frontend/src/App.jsx`: truyền `available_only=true` qua query param, thêm `onlyAvailable` vào dependency array, bỏ lọc local `onlyAvailable`.

## Testing
- `pytest backend/tests -q`: [điền kết quả thật sau khi chạy]
- `npm test` / `npm run build` (trong `frontend/`): [điền kết quả thật]
- Compose / smoke script (`python scripts/smoke_release.py`): [điền kết quả thật]
- Regression 201/204/404/409 và SQL (`v_section_summary`, `enrollments`, `enrollment_events`): [điền kết quả và truy vấn kiểm chứng]

## AI / Security
- 1 đề xuất AI đã sử dụng và test xác minh: [ví dụ: hàm `filter_sections` + 6 unit test + 3 unit test `demo_read_only_guard`]
- 1 đề xuất AI đã từ chối và vì sao: [ví dụ: không cho phép `allow_origins=["*"]`, không sửa `POST /enrollments` hoặc xóa `FOR UPDATE`, không để lộ mật khẩu thật trong `backend/.env.docker.example`]
- Demo có auth? read-only? dữ liệu có phải giả không?
  - Chưa có authentication/authorization.
  - Public demo bật `DEMO_READ_ONLY=1` ở Backend (chặn `POST`/`DELETE` bằng HTTP `403`, kiểm chứng bằng `python scripts/smoke_release.py --base-url <URL> --api-prefix "" --check-read-only`).
  - Database demo riêng dùng 100% dữ liệu giả lập từ `database/demo_public_init.sql`.

## Release / Demo
- URL local: `http://127.0.0.1:8080`
- Public URL (nếu đã deploy theo `docs/deploy_public_demo.md`):
  - Frontend HTTPS: [điền URL sau khi deploy]
  - Backend API HTTPS: [điền URL sau khi deploy]
- Known issues / giới hạn / lệnh dựng lại:
  - Local mode dùng PostgreSQL trên máy host; public demo miễn phí trên Render Free bị cold start (~30–50s) sau khi sleep.
  - Lệnh dựng local: `docker compose up --build` (cần `backend/.env.docker` local) và kiểm tra `python scripts/smoke_release.py`.
  - Rollback public demo: xem `docs/deploy_public_demo.md`.
