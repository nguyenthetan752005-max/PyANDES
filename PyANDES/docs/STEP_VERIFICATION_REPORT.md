# Step Verification Benchmark — Kết quả đánh giá

- Bộ dữ liệu: `PyANDES mechanics step-verification benchmark`
- Tổng số mẫu: **250** (đúng: 100, sai: 150)
- Nhãn chuẩn (`ground_truth`) là quy ước độc lập với engine; báo cáo đo hành vi `check_student_equation` hiện tại.
- Ghi chú: Baseline trước khi sửa (cùng bộ mẫu): Accuracy 0.900, Macro-F1 0.899, FAR 0.167 (25/150), FRR 0.000.

## 1. Chỉ số tổng thể

| Chỉ số | Giá trị |
|---|---:|
| Accuracy | 1.000 |
| Macro-F1 | 1.000 |
| F1 (Valid) | 1.000 |
| F1 (Invalid) | 1.000 |
| False Acceptance Rate (FAR ↓) | 0.000 (0/150) |
| False Rejection Rate (FRR ↓) | 0.000 (0/100) |
| True Accept | 100 |
| True Reject | 150 |

## 2. Kết quả theo loại biểu thức

| Loại | n | Đúng | Sai chấp nhận (FA) | Sai từ chối (FR) | Accuracy |
|---|---:|---:|---:|---:|---:|
| correct | 25 | 25 | 0 | 0 | 1.000 |
| equivalent | 50 | 50 | 0 | 0 | 1.000 |
| numeric_substitution | 25 | 25 | 0 | 0 | 1.000 |
| sign_error | 25 | 25 | 0 | 0 | 1.000 |
| wrong_operation | 25 | 25 | 0 | 0 | 1.000 |
| dimensional_error | 25 | 25 | 0 | 0 | 1.000 |
| coincidence | 25 | 25 | 0 | 0 | 1.000 |
| wrong_principle | 25 | 25 | 0 | 0 | 1.000 |
| trivial | 25 | 25 | 0 | 0 | 1.000 |

## 3. Phân bố `error_kind` dự đoán

| error_kind | Số mẫu |
|---|---:|
| valid | 100 |
| dim_add | 40 |
| wrong | 34 |
| dim_eq | 29 |
| trivial | 25 |
| sign_error | 22 |

## 4. False Acceptance (0 mẫu sai bị chấm Đúng)

Không có.

## 5. False Rejection (0 mẫu đúng bị chấm Sai)

Không có.

