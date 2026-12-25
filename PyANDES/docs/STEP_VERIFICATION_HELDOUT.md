# Step Verification Benchmark — Kết quả đánh giá

- Bộ dữ liệu: `PyANDES mechanics step-verification HELD-OUT set`
- Tổng số mẫu: **100** (đúng: 40, sai: 60)
- Nhãn chuẩn (`ground_truth`) là quy ước độc lập với engine; báo cáo đo hành vi `check_student_equation` hiện tại.
- Ghi chú: Tập held-out: 10 dạng bài Cơ học chưa xuất hiện trong bộ chính (chuyển động quay, Hooke, lưu lượng, đa vật).

## 1. Chỉ số tổng thể

| Chỉ số | Giá trị |
|---|---:|
| Accuracy | 1.000 |
| Macro-F1 | 1.000 |
| F1 (Valid) | 1.000 |
| F1 (Invalid) | 1.000 |
| False Acceptance Rate (FAR ↓) | 0.000 (0/60) |
| False Rejection Rate (FRR ↓) | 0.000 (0/40) |
| True Accept | 40 |
| True Reject | 60 |

## 2. Kết quả theo loại biểu thức

| Loại | n | Đúng | Sai chấp nhận (FA) | Sai từ chối (FR) | Accuracy |
|---|---:|---:|---:|---:|---:|
| correct | 10 | 10 | 0 | 0 | 1.000 |
| equivalent | 20 | 20 | 0 | 0 | 1.000 |
| numeric_substitution | 10 | 10 | 0 | 0 | 1.000 |
| sign_error | 10 | 10 | 0 | 0 | 1.000 |
| wrong_operation | 10 | 10 | 0 | 0 | 1.000 |
| dimensional_error | 10 | 10 | 0 | 0 | 1.000 |
| coincidence | 10 | 10 | 0 | 0 | 1.000 |
| wrong_principle | 10 | 10 | 0 | 0 | 1.000 |
| trivial | 10 | 10 | 0 | 0 | 1.000 |

## 3. Phân bố `error_kind` dự đoán

| error_kind | Số mẫu |
|---|---:|
| valid | 40 |
| wrong | 22 |
| dim_add | 18 |
| sign_error | 10 |
| trivial | 10 |

## 4. False Acceptance (0 mẫu sai bị chấm Đúng)

Không có.

## 5. False Rejection (0 mẫu đúng bị chấm Sai)

Không có.

