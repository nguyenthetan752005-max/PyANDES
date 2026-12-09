# Thuật ngữ PyANDES / PyANDES Glossary

Từ điển thuật ngữ ngắn, song ngữ VI/EN, dùng chung với `KB_CATALOG.md` (danh mục tệp luật) và `RULE_AUTHORING_GUIDE.md` (hướng dẫn thêm luật). Bản từ điển Andes gốc (`.docx`) là tài liệu tham chiếu riêng, không lặp lại ở đây.

---

## 1. Khái niệm cốt lõi / Core concepts

| Thuật ngữ | English | Định nghĩa (VI) | Definition (EN) | Nơi dùng / Andes |
|---|---|---|---|---|
| KB | Knowledge Base | Toàn bộ cơ sở tri thức: `pyandes/kb/` (template + luật). | Whole knowledge base: `pyandes/kb/`. | `kb/` |
| Tập luật | Rule set | Nhóm `defrule` cùng chủ đề, thường trong một tệp `.clp`. | Group of `defrule`s for one topic, usually one `.clp` file. | `kb/**/*.clp` |
| Luật | Rule | Một `defrule`: điều kiện → assert kết luận. | One `defrule`: conditions → assert conclusions. | `defrule` |
| Khuôn mẫu | Template | `deftemplate` khai báo kiểu sự kiện (fact). | `deftemplate` declaring a fact type. | `*templates.clp` |
| Suy diễn tiến | Forward chaining | CLIPSpy kích hoạt luật khi điều kiện khớp. | CLIPSpy fires rules when conditions match. | `engine/inference.py` |
| Đồ thị lời giải | Solution graph | Kết quả suy diễn: vectơ, phương trình, lỗi, vết. | Inference result: vectors, equations, errors, trace. | `engine/solution_graph.py` |
| OCP | Open-Closed Principle | Thêm chuyên đề bằng dữ liệu, không sửa engine. | Add topics via data, not engine edits. | loader, registry |

## 2. Sự kiện CLIPS chuẩn / Standard CLIPS facts

| Thuật ngữ | English | Định nghĩa (VI) | Definition (EN) |
|---|---|---|---|
| `problem-scenario` | Problem scenario | Kịch bản bài toán (subject, kind). | Problem scenario (subject, kind). |
| `given` | Given fact | Dữ kiện đã cho của bài. | A given quantity/value. |
| `goal` | Goal fact | Đại lượng cần tìm. | The sought quantity. |
| `equation-derived` | Derived equation | Phương trình do luật sinh ra (id, principle-key, expr, deps). | Equation produced by a rule (id, principle-key, expr, deps). |
| `vector-goal` | Vector requirement | Yêu cầu vẽ/vectơ (FBD). | Required vector (FBD). |
| `trace-step` | Trace step | Vết suy diễn để giải thích. | Explanatory inference trace. |
| `error-diagnosis` | Error diagnosis | Lỗi/misconception do luật lỗi phát hiện. | Misconception detected by error rules. |

## 3. Thuật ngữ Andes ↔ PyANDES

| Thuật ngữ Andes | English | PyANDES tương ứng | Ghi chú |
|---|---|---|---|
| PSM | Problem Solving Method | `defrule` sinh `equation-derived` | Đơn vị suy diễn sinh một phương trình. |
| PSM class / principle | Principle | `principle-key` + mục `core/catalog.py` | Tên nguyên lý để hiển thị/gợi ý. |
| Operator | Operator | (gộp trong `defrule`) | STRIPS-style: preconditions/effects/hint. |
| `eqn-contains` / `eqn` | contains / write equation | điều kiện + `assert equation-derived` | Có thể tách 2 luật nếu cần lọc sớm. |
| `def-qexp` | quantity expression | mục `core/catalog.py` + i18n | Đại lượng + đơn vị + ràng buộc. |
| Error class / `EntryTest` | Error class | luật trong `error_rules.clp` → `error-diagnosis` | Chẩn đoán lỗi người học. |
| Nogood | Nogood | `(not ...)` + kiểm tra trong `engine/algebra.py` | Ràng buộc cấm tổ hợp không hợp lệ. |
| Assumption | Assumption | điều kiện trong luật / kiểm tra algebra | Giả thiết của phương trình. |
| Bubble Graph / SGG | Solution graph generator | `SolutionGraph` + CLIPSpy | Đồ thị nối Qnode–Enode. |
| Qvar / Eqn / Qnode / Enode | Quantity/equation node | cấu trúc trong `solution_graph.py` | Nút đại lượng / phương trình. |

## 4. Vận hành PyANDES / Runtime

| Thuật ngữ | English | Định nghĩa (VI) | Definition (EN) |
|---|---|---|---|
| `scenario` | Scenario | Kịch bản bài, ánh xạ fact mặc định trong `data/scenarios.json`. | Scenario mapping to default facts in `data/scenarios.json`. |
| `SubjectProfile` | Subject profile | Cấu hình UI/công cụ theo môn (physics/math/chemistry). | Per-subject UI/tool configuration. |
| `principle-key` | Principle key | Khóa i18n tên nguyên lý. | i18n key for the principle name. |
| `hint-key` | Hint key | Khóa gốc gợi ý, resolve thành `.1/.2/.3`. | Hint key root, resolved as `.1/.2/.3`. |
| Mức gợi ý | Hint level | Point/Teach/Apply/Bottom-Out (Andes) → 3 mức ở PyANDES. | Andes hint tiers adapted to 3 levels. |
| i18n key | i18n key | Khóa dịch `kb.*`; `.clp` chỉ chứa khóa, không chứa văn bản. | `kb.*` translation key; `.clp` is text-free. |
| Catalog | Catalog | Danh mục nguyên lý/đại lượng/hằng số/đơn vị cho menu. | Menu registry of principles/quantities/constants/units. |
| Registry scenario | Scenario registry | `data/scenarios.json`: scenario → facts mặc định. | Scenario → default facts. |
| Quality gate | Quality gate | Test chặn thiếu i18n, trùng id, lỗi nạp KB. | Tests guarding i18n coverage, id uniqueness, KB load. |
| Bộ chọn môn | Subject selector | Menu chọn môn: đổi cả workbench (công cụ, ký hiệu, menu tra cứu, nhãn môn) và lọc Thư viện. | Subject menu: switches the whole workbench (tools, symbols, catalog, badge) and filters the library. |
| Thư viện bài tập | Problem browser | Nguồn duy nhất để chọn bài (menu Bài toán không liệt kê từng bài); lọc theo môn đang chọn. | Single place to pick problems (the Problem menu no longer lists each one); filtered by current subject. |
| BKT | Bayesian Knowledge Tracing | Mô hình xác suất nắm kỹ năng theo 4 tham số P(L0), P(T), P(S), P(G) trong `tutor/bkt.py`. | Per-skill mastery model with 4 parameters P(L0), P(T), P(S), P(G) in `tutor/bkt.py`. |
| Đánh giá KB | KB evaluation | Chấm 5 tiêu chí chất lượng và sinh `docs/KB_EVALUATION.md` qua `python -m pyandes.evaluate`. | Scores 5 quality criteria and writes `docs/KB_EVALUATION.md` via `python -m pyandes.evaluate`. |
| Ca coverage | Coverage case | Bài synthetic tối giản trong `engine/coverage_cases.py` dùng chung cho golden test và đo độ phủ luật. | Minimal synthetic problem in `engine/coverage_cases.py`, shared by golden tests and rule-coverage reporting. |

## 5. Viết tắt / Abbreviations

| Viết tắt | Nghĩa |
|---|---|
| KB | Knowledge Base |
| PSM | Problem Solving Method |
| SGG | Solution Graph Generator |
| FBD | Free-Body Diagram |
| OCP | Open-Closed Principle |
| i18n | Internationalization |
| SI | Système International (hệ đơn vị) |

---

*Xem thêm:* `KB_CATALOG.md` (tệp/luật), `RULE_AUTHORING_GUIDE.md` (quy trình thêm luật), `KNOWLEDGE_BASE_SPEC.md` (đặc tả), `ANDES_MAPPING.md` (ánh xạ Andes).