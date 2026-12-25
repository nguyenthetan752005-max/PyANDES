# Nhật ký Rà soát & Sửa lỗi PyANDES (`ERROR_LOG.md`)

> **Ngày rà soát & cập nhật:** 2026-12-16  
> **Phạm vi:** Giao diện (`ui/`), Gia sư (`tutor/`), Bộ suy luận & Đại số (`engine/`), Đóng gói (`PyANDES/`).

---

## 1. Tổng hợp các lỗi đã sửa trong đợt này

| ID | Nhóm | Mô tả lỗi / Hiện tượng | Vị trí sửa | Giải pháp đã áp dụng | Trạng thái |
|---|---|---|---|---|---|
| **ERR-01** | Engine / Tutor | **Dương tính giả `fluid_buoyancy`:** Nhập đúng `F_A = rho * g * V` nhưng bị tô đỏ `✗` và báo lỗi *"cần nhân thêm g ... không phải ρ.V"* do `Mul(rho,g,V).has(Mul(rho,V))` trả `True` và `buggy_rules` chạy trước khi kiểm tra SymPy. | `engine/error_matching.py`, `tutor/expert_service.py` | 1) Thêm `_expr_contains_exact_mul` so khớp đúng tập thừa số của `Mul`.<br>2) Trong `evaluate_entry` & `_evaluate_workspace`, chỉ chạy chẩn đoán `eq_contains` trên phương trình **không hợp lệ** (`not res.valid`). |  Đã sửa |
| **ERR-02** | UI Canvas | **Vệt rác / bóng ma (Ảnh 1 & 2):** Vẽ nháp hoặc kéo đổi cỡ hình (`DiagramRectItem`, `DiagramEllipseItem`, `DiagramLineItem`) để lại hàng loạt đường viền cũ trên lưới. | `ui/canvas/view.py` | 1) Gọi `prepareGeometryChange()` + `update()` trước khi đổi kích thước `_draft` trong `mouseMoveEvent`.<br>2) Đổi `MinimalViewportUpdate` → `FullViewportUpdate`. |  Đã sửa |
| **ERR-03** | UI Theme | **Chữ đen trên nền đen (Ảnh 3):** Dropdown `QComboBox` và các ô `:disabled` (`QDoubleSpinBox`, `QComboBox`) bị nền đen chữ đen khi Windows bật Dark Mode. | `ui/theme.py`, `ui/main_window.py` | 1) Thêm `is_system_dark_mode()` + QSS động cho `QComboBox`, `QComboBox QAbstractItemView`, `QAbstractSpinBox`, `:disabled` (chữ trắng/xám sáng trên nền tối khi Dark Mode, chữ đen trên nền trắng khi Light Mode).<br>2) Lắng nghe `colorSchemeChanged` để hot-switch. |  Đã sửa |
| **ERR-04** | Engine Algebra | **Từ chối phương trình trung gian đã thay số:** `_is_satisfied_numerically` bắt buộc `target` phải xuất hiện, nên từ chối bước trung gian như `P = 2 * 9.8` khi `target = a`. | `engine/algebra.py` | Cho phép miễn có ít nhất 1 biến thuộc hệ phương trình (`free & (set(sym_solution.keys()) \| {target_sym})`) và vẫn chặn gán số trần `unknown = Number`. |  Đã sửa |
| **ERR-05** | Engine Inference | **Va chạm `symbol_map` tuần tự:** `_displayize_graph` thay thế từng cặp một nên `{"a": "b", "b": "a"}` bị ghi đè dây chuyền. | `engine/inference.py` | Thay thế **một lượt (single-pass)** bằng regex gộp + bảng tra `lookup`. |  Đã sửa |
| **ERR-06** | Tutor Socratic | **`AntiSpoilerGuard` che nhầm số nhỏ:** `tol = max(0.01, ...)` che nhầm số `0` / `0.01` khi đáp án nhỏ (vd `0.005`). | `tutor/socratic.py` | Thu hẹp `tol = max(1e-6, abs(t) * 0.005)`. |  Đã sửa |
| **ERR-07** | Tutor Socratic | **Nhận diện biến 1 chữ cái cứng nhắc:** Gõ `"f là gì?"` không khớp được biến `F` trong bài `fma`. | `tutor/socratic.py` | Cho phép khớp không phân biệt hoa/thường khi chữ cái đó là duy nhất trong tập biến của bài. |  Đã sửa |
| **ERR-08** | Tutor Base | **`reload_problems()` văng `KeyError`:** Nếu file JSON bài đang mở bị xóa trên đĩa, `reload_problems()` bị crash. | `tutor/base.py` | Bọc `try/except KeyError` và fallback về `_first_problem()`. |  Đã sửa |
| **ERR-09** | UI MainWindow | **Mất bộ lọc "Tất cả môn" & Lịch sử sai ngôn ngữ:** `_load_problem` ghi đè `_subject_filter`; `history_repo` lưu tiêu đề tiếng Việt gốc khi đang dùng tiếng Anh. | `ui/main_window.py` | Chỉ đồng bộ `_subject_filter` khi khác `None`; lưu `get_title(lang)` và `get_topic(lang)` vào SQLite. |  Đã sửa |
| **ERR-10** | Engine Algebra | **Chấp nhận nhầm công thức sai trùng đáp số (false acceptance):** `_is_satisfied_numerically` chỉ thay số tại một điểm nên chấp nhận `a = F - m` (F=4, m=2), `a = m + 3` (F=10, m=2)… sai nguyên lý/thứ nguyên nhưng trùng giá trị số. | `engine/algebra.py` | Thêm `_is_derivable_numeric_substitution`: nhánh thay số chỉ hợp lệ khi phương trình là biến thể thay số của phương trình chuẩn/nghiệm ký hiệu (thử mọi tập con dữ kiện, so khớp tỉ lệ, chấp nhận làm tròn); chặn gán đáp số trần/trá hình (`a = 5`, `v = sqrt(98)`). Kết quả: bộ chính 250 mẫu đạt 1.000 (FAR 0, FRR 0; baseline 0.900/0.167) và **held-out 10 dạng bài mới 100 mẫu đạt 100/100** (`docs/STEP_VERIFICATION_REPORT.md`, `docs/STEP_VERIFICATION_HELDOUT.md`). |  Đã sửa |

---

## 2. Các vấn đề còn tồn đọng / Cần thao tác thủ công

| ID | Nhóm | Mô tả | Ghi chú / Hướng xử lý |
|---|---|---|---|
| **OPEN-01** | Đóng gói | Thư mục gói bên trong `PyANDES (current)/` đang viết hoa là `PyANDES/` thay vì `pyandes/`, gây `ModuleNotFoundError: No module named 'pyandes'` trên Python 3.12 (Windows). | Đổi tên thư mục `PyANDES (current)\PyANDES` → `PyANDES (current)\pyandes` (chữ thường). |
| **OPEN-02** | Algebra | Các biến thể gán đáp số trần kiểu `2*a = 10` hoặc `a - 5 = 0` hiện vẫn qua được `_is_satisfied_numerically` (do `parse_expr("10 / 2")` và `parse_expr("5")` cho cùng SymPy AST). | Đã ghi nhận bằng ca `@pytest.mark.xfail` trong `tests/test_audit_regression.py`. |
| **OPEN-03** | Tutor BKT | `BaseTutorService.reset_session()` vẫn gọi `student.reset()` & `principle_model.reset()` khi đổi bài (giữ tương thích với các test hiện tại). | Nếu muốn tích lũy BKT xuyên suốt nhiều bài, tách `reset_problem_state()` khỏi `reset_student_model()`. |
| **OPEN-04** | UI / Authoring | 1) `ProblemAuthorDialog` chưa có dropdown chọn `subject` (`physics`/`math`/`chemistry`).<br>2) `WorkspaceRepository` mới lưu hình vẽ Canvas, chưa lưu nội dung đã gõ ở tab Phương trình.<br>3) Tab *Biến số* vẫn hiện bảng Vectơ trống ở bài Toán/Hóa. | Có thể bổ sung ở vòng cải tiến UX tiếp theo. |

---

## 3. Kiểm tra sau chỉnh sửa
* **Kiểm tra cú pháp (`py_compile`):** Tất cả 10 tệp Python đã sửa/tạo (`view.py`, `theme.py`, `main_window.py`, `error_matching.py`, `algebra.py`, `inference.py`, `expert_service.py`, `socratic.py`, `base.py`, `test_audit_regression.py`) đều biên dịch sạch (`COMPILE_EXIT=0`).
* **Kiểm thử tự động (`pytest`):** Trong môi trường sandbox hiện chưa cài `clipspy`, cần chạy lại toàn bộ bộ test trên máy cục bộ sau khi đổi tên thư mục `PyANDES` → `pyandes`:
  ```powershell
  cd "PyANDES (current)"
  python -m pytest pyandes/tests -v
  ```
