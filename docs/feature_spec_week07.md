#Feature Spec Week 07

## Feature: lọc danh sách lớp học phần

+) Contract:
- GET /sections: Giữ nguyên danh sách, tên trường và thứ tự như trước khi sửa (ORDER BY class_id); trả HTTP 200.
- GET /sections?available_only=true: Chỉ trả các lớp có remaining > 0; trả HTTP 200 (có thể trả [] nếu mọi lớp đều hết chỗ).
- GET /sections?course_code=INT2204: Chỉ trả các lớp thuộc học phần INT2204; chấp nhận chữ thường và khoảng trắng thừa ở đầu/cuối.
- GET /sections?course_code=INT2204&available_only=true: Thỏa mãn đồng thời cả hai điều kiện; giữ nguyên thứ tự và tên trường JSON.
- GET /sections?course_code=INT9999: Không có lớp phù hợp: trả HTTP 200 và [], không tự đổi thành 404.

+) Giả thuyết cách lọc:
- Giữ nguyên câu SQL lấy danh sách từ `v_section_summary ORDER BY class_id`, sau đó lọc trên danh sách `rows` bằng một hàm thuần Python ở Backend (`filter_sections`).
- Quy tắc xử lý:
  - Chuẩn hóa `course_code`: nếu `None` thì coi như rỗng `""` (không lọc theo mã); ngược lại cắt khoảng trắng đầu/cuối (`strip`) và viết hoa (`upper`) rồi so khớp với `row["course_code"]`.
  - Nếu `available_only=True`: chỉ giữ các lớp có `int(row["remaining"]) > 0`; nếu `False` thì giữ nguyên cả lớp `remaining == 0`.
  - Kết hợp cả hai điều kiện bằng phép `AND`.
- Ràng buộc bảo toàn: không `sort` lại để giữ thứ tự gốc, không sửa dữ liệu đầu vào (trả danh sách mới), không thay đổi `POST/DELETE`/transaction/`409`.
- Giới hạn CSDL: lọc bằng Python ở Backend vẫn phải đọc toàn bộ dòng từ PostgreSQL (chưa tối ưu truy vấn); với dữ liệu lớn cần đẩy `WHERE` + phân trang xuống SQL bằng parameterized query.

+) Ví dụ Input -> Expected Output (dữ liệu mẫu):
Input `ROWS`:
- WEB-01 (`course_code="INT2204"`, `remaining=0`)
- WEB-02 (`course_code="INT2204"`, `remaining=2`)
- DM-01  (`course_code="INT2205"`, `remaining=1`)

Expected outputs:
1. Không có tham số (`available_only=False, course_code=None`) -> `[WEB-01, WEB-02, DM-01]` (giữ nguyên thứ tự).
2. `available_only=True` -> `[WEB-02, DM-01]` (loại WEB-01 có `remaining=0`).
3. `course_code=" int2204 "` & `available_only=True` -> `[WEB-02]` (không phân biệt hoa/thường, bỏ khoảng trắng).
4. `course_code="INT9999"` -> `[]` (HTTP 200, không báo 404).
