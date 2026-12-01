# PyANDES — Phần mềm Gia sư Hỗ trợ Giải Bài tập Vật lý

**PyANDES** là phần mềm gia sư thông minh hỗ trợ giải bài tập Vật lý theo từng bước, kế thừa mô hình **Andes Physics Tutor** (VanLehn et al.) trên nền tảng **Python + PyQt6**.

![PyANDES Workbench](pyandes/preview.png)

## Tính năng hiện có

- **Giao diện Workbench chuẩn Andes gốc (PyQt6):**
  - Thanh công cụ biểu tượng dọc bên trái (`Line`, `Rect`, `Ellipse`, `Text`, `Equation`, `Vector`, `Axes`, `Select`, `Zoom`).
  - Không gian Canvas vẽ sơ đồ phân tích lực (FBD), hệ trục xoay được góc, hộp thoại thuộc tính Vectơ/Hệ trục.
  - 3 khung bên phải chuẩn Andes Desktop: **Biến & Đại lượng**, **Phương trình nhiều dòng** (kèm thanh chèn nhanh ký hiệu Vật lý) và **Gia sư PyAndes** (`Điểm %`, mức nắm kỹ năng, đáp số, gợi ý 3 mức độ).
- **2 chế độ chấm bài (chuyển đổi trong Cài đặt):**
  - Mặc định: **Chỉ chấm khi bấm nút Kiểm tra / Submit**.
  - Tùy chọn: **Chấm tức thời từng thao tác** (giống Andes gốc).
- **Cài đặt hệ thống (nút bánh răng) & Đa ngôn ngữ Anh – Việt tức thời:**
  - Chuyển đổi trực tiếp **Tiếng Việt ↔ English** qua hệ thống i18n JSON (`pyandes/data/i18n/vi.json`, `en.json`), tự động lưu cấu hình vào `pyandes/data/settings.json`.
- **Bộ bài tập mở JSON & Trình biên soạn cho giảng viên:**
  - Nạp/kiểm tra hợp lệ/lưu bài tập định dạng `.json` trong `pyandes/data/problems/`.
- **Lịch sử & Tiến trình học tập:** Lưu trữ cục bộ bằng **SQLite**.
- **Kiến trúc tách tầng sạch (`core/protocol.py`):** Tách hoàn toàn giao diện khỏi bộ suy luận (`ITutorService`), sẵn sàng tích hợp **CLIPSpy** + **SymPy**.

## Cài đặt & Chạy ứng dụng

```powershell
pip install -r requirements.txt
python -m pyandes.main
```

## Chạy kiểm thử tự động

```powershell
python -m pytest pyandes/tests -v
```

## Cấu trúc thư mục

```text
pyandes/
├── main.py                  # Điểm khởi chạy ứng dụng
├── core/                    # Schemas, hợp đồng ITutorService, i18n, danh mục Vật lý
├── storage/                 # Kho bài tập JSON, SQLite lịch sử, lưu cấu hình
├── tutor/                   # Bộ gia sư cục bộ (hỗ trợ 2 chế độ chấm & gợi ý 3 mức)
├── ui/                      # Giao diện PyQt6 (Workbench, Canvas, Panels, Dialogs, Icons)
├── data/
│   ├── i18n/                # Từ điển đa ngôn ngữ vi.json / en.json
│   └── problems/            # Bộ bài tập mẫu định dạng JSON mở
└── tests/                   # Kiểm thử tự động domain + UI headless
```
