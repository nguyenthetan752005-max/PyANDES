# Bộ đề held-out (kiểm chứng tổng quát hoá)

Thư mục này chứa **bộ đề held-out độc lập** dùng để đo khả năng tổng quát hoá của KB,
tách khỏi bộ đề mẫu huấn luyện (`../problems/`) và test corpus (`engine/coverage_cases.py`).

## Giao thức chống gian lận

1. 20 đề dưới đây được viết **trước** khi sửa bất kỳ luật nào, và được **commit trước** khi đo.
2. **Không** chỉnh sửa luật KB để làm đề held-out pass. Nếu một đề fail, ghi nhận đó là
   khoảng trống tổng quát hoá thật, không "vá" bằng cách thêm luật khớp đề.
3. Chỉ chạy đo **sau** khi commit bộ đề: `python -m pyandes.evaluate --held-out`.

## Cách chạy

```powershell
cd D:\ANDES\PyANDES
python -m pyandes.evaluate --held-out            # in báo cáo + tỉ lệ đúng
python -m pyandes.evaluate --held-out --write    # ghi docs/KB_HELDOUT.md
```

- Ngưỡng đạt mặc định: **≥ 90%** (`--threshold`).
- Mỗi đề là một `ProblemData` JSON; được nạp qua `validate_problem_dict` + `ProblemData.from_dict`.

## Phạm vi & giới hạn

Bộ này chủ yếu là **biến thể số học của các dạng bài đã có luật** (kinematics, work-energy,
momentum, dao động/sóng, quang, chất lưu, toán tuyến tính, hoá nồng độ). Vì vậy nó đo
**tổng quát hoá theo giá trị/ngữ cảnh mới** trên các dạng đã dạy, **không** chứng minh khả năng
giải các **khái niệm vật lý hoàn toàn mới**. Đây là bước đầu; các bộ held-out khó hơn có thể
được thêm sau, vẫn theo nguyên tắc "viết trước, commit trước, không sửa luật để đối phó".