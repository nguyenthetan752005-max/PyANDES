# PyANDES — Báo cáo Đánh giá Cơ sở Tri thức

- Thư mục KB: `pyandes/kb`
- Số bài đánh giá: **15**
- Số ca test bổ sung (coverage): **84**
- Sinh tự động bởi: `python -m pyandes.evaluate --write`

## 1. Năm tiêu chí chất lượng

| # | Tiêu chí | Điểm | Đạt | Chi tiết |
|---|---|---|---|---|
| 1 | Tính đúng đắn | 100% | ✅ | 15/15 bài khớp đáp số |
| 2 | Độ phủ | 100% | ✅ | 15/15 bài suy diễn được |
| 3 | Nhất quán & Dừng | 100% | ✅ | 15/15 đồ thị hợp lệ |
| 4 | Không dư thừa | 100% | ✅ | Không trùng tên luật/id |
| 5 | Mô-đun & Tách ngôn ngữ | 100% | ✅ | CLP thuần tiếng Anh; đủ khóa VI/EN |

## 2. Kết quả từng bài

| Bài | Môn | Suy diễn | Đáp số | Kỳ vọng | Đúng | Nhất quán |
|---|---|---|---|---|---|---|
| `chem_molarity` | chemistry | ✓ | 0.4 | 0.4 | ✓ | ✓ |
| `circuit_parallel` | physics | ✓ | 9 | 9 | ✓ | ✓ |
| `circuit_series` | physics | ✓ | 2 | 2 | ✓ | ✓ |
| `electrostatic_coulomb` | physics | ✓ | 1.8 | 1.8 | ✓ | ✓ |
| `energy_drop` | physics | ✓ | 9.899 | 9.9 | ✓ | ✓ |
| `fluid_buoyancy` | physics | ✓ | 19.6 | 19.6 | ✓ | ✓ |
| `fma` | physics | ✓ | 5 | 5 | ✓ | ✓ |
| `incline` | physics | ✓ | 4.9 | 4.9 | ✓ | ✓ |
| `magnetic_force` | physics | ✓ | 0.15 | 0.15 | ✓ | ✓ |
| `math_pythagoras` | math | ✓ | 5 | 5 | ✓ | ✓ |
| `momentum_collision` | physics | ✓ | 1 | 1 | ✓ | ✓ |
| `newton_friction` | physics | ✓ | 4.04 | 4.04 | ✓ | ✓ |
| `optics_snell` | physics | ✓ | 19.47 | 19.47 | ✓ | ✓ |
| `vec1ay` | physics | ✓ | 163.8 | 163.8 | ✓ | ✓ |
| `wave_speed` | physics | ✓ | 100 | 100 | ✓ | ✓ |

## 3. Độ phủ luật (bộ đề mẫu + test corpus)

- Tệp luật: **23**
- Tổng luật khai báo: **111** (phát vết: 100, chẩn đoán lỗi: 10)
- Luật phát vết đã kích hoạt trên bộ đề + 84 ca test: **100/100**
- Mọi luật phát vết đều đã được kiểm chứng (bộ đề mẫu + test corpus).

## 4. Diễn giải & giới hạn

- Điểm 100% đo trên **bộ đề mẫu + test corpus dùng chung** (không phải tập held-out độc lập). Đây là **độ phủ luật** (rule coverage), không đồng nghĩa đã chứng minh **tổng quát hoá** cho mọi bài mới.
- Các luật 'công thức chuyên biệt ngữ cảnh' (Atwood, va chạm đàn hồi/không đàn hồi, rơi tự do, nút Kirchhoff) được phạm vi hoá bằng `(problem-scenario (kind ...))`; bài phải khai báo đúng `scenario`. Định luật phổ quát (p=mv, J=F·dt, W=F·s, K=½mv², U=IR, P=UI, kinematics…) không bị guard để giữ khả năng giải theo ký hiệu.
- Kiểm thử chống 'bắn nhầm' nằm ở `tests/test_kb_guards.py`.

