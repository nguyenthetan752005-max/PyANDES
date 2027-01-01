# Phase 0 Audit và Baseline — Tái thiết kế PyANDES

> Ngày thực hiện: 2027-01-01  
> Căn cứ: `Thiết kế lại PyAndes.md` (v1.0, §13 Phase 0, §18 Hướng dẫn triển khai, §19 Quyết định cần xác nhận)  
> Nhánh cơ sở: `tien_dev` / `main` (commit `dbbed51`)

---

## 1. Kết quả baseline đo trực tiếp

| Kiểm tra | Lệnh | Kết quả |
|---|---|---|
| Bộ kiểm thử tự động (`pytest` + `pytest-qt`) | `python -m pytest pyandes/tests -q --tb=short` | **205 passed, 1 xfailed, 1 warning** (85.29s) |
| Đánh giá chất lượng KB | `python -m pyandes.evaluate` | **5/5 tiêu chí 100%** (15 bài mẫu + 84 ca coverage; 23 tệp luật, 111 `defrule`, 100/100 độ phủ luật phát vết) |
| Kiểm tra tĩnh (`ruff`) | `python -m ruff check pyandes --statistics` | **76 lỗi**: 28 `I001`, 23 `W292`, 21 `F401`, 2 `E741`, 2 `F841` (72 lỗi auto-fixable) |

### Tình trạng công cụ kiểm tra tự động trên môi trường hiện tại

| Công cụ | Trạng thái | Ghi chú |
|---|---|---|
| `PyQt6`, `clipspy`, `sympy`, `pytest`, `pytest-qt`, `ruff` | Đã cài | Sẵn sàng chạy ngay |
| `mypy`, `pyright`, `import-linter`, `pre-commit` | Chưa cài | Đã khai báo trong `requirements-dev.txt` và cấu hình sẵn trong `pyproject.toml` / `.pre-commit-config.yaml` |

---

## 2. Inventory hiện trạng theo 6 nhóm chuẩn kỹ thuật

| # | Nhóm chuẩn | Hiện trạng | Khoảng trống cần xử lý |
|---|---|---|---|
| 1 | **Architecture** (Modular Monolith + Layered) | Đã tách `core/`, `engine/`, `tutor/`, `storage/`, `ui/` | Chưa có lớp `application/` (use case / điều phối) và `pedagogy/` (chính sách giai đoạn/gợi ý). `MainWindow` đang giữ nhiều logic điều phối UI ↔ Tutor ↔ Repository. |
| 2 | **OOP / SOLID** | `ui/` không import `engine/`; `LocalTutorService` và `ExpertTutorService` kế thừa ngang hàng từ `BaseTutorService`; `SubjectProfile` theo OCP | `MainWindow` quá lớn (~1340 dòng). Một số hành vi gọi `getattr(self.tutor, ...)` nên thay bằng Protocol rõ ràng. |
| 3 | **Separation of Concerns** | `.clp` thuần tiếng Anh; i18n tách `vi.json`/`en.json`; `core/options.py` tách khỏi `ui/` | `BaseTutorService.reset_session()` gộp cả reset phiên bài làm lẫn reset BKT người học. Canvas chưa được mô hình hóa như artifact/task trong Problem Definition. |
| 4 | **Code Quality** (DRY, KISS, YAGNI) | Cấu trúc rõ, ít phụ thuộc ngoài | 76 cảnh báo Ruff (chưa chạy format/lint chuẩn hóa). Hai biến không dùng (`scene_pos` trong `view.py:551`, `ctrl_hover` trong `theme.py:58`). |
| 5 | **Dependency Injection** | `ExpertTutorService`, `MainWindow`, `BaseTutorService` nhận dependencies qua constructor | `ClipsInferenceEngine` được khởi tạo mặc định trong `ExpertTutorService`; `SettingsRepository` vẫn có fallback tự tạo trong `MainWindow`. |
| 6 | **Interface Contracts + Type Hinting** | Có `ITutorService`, `IInspectableTutor`, `IConversationalTutor` (`typing.Protocol`) | Chưa có kiểm tra `mypy`/`pyright` tự động; chưa có contract cho `ILLMProvider`, `IStudentModelStore`, `IAdaptiveTutorEngine`. |

---

## 3. Bảng ánh xạ `Yêu cầu mới -> Module hiện tại -> Thay đổi cần thiết -> Test`

| Mã | Yêu cầu (`Thiết kế lại PyAndes.md`) | Module hiện tại | Thay đổi cần thiết (theo giai đoạn) | Test dự kiến |
|---|---|---|---|---|
| **R-001** | Stage/task workflow | `core/schemas.py` (`ProblemData`, `StepSpec`) | Bổ sung `StageSpec`, `TaskSpec`, `TaskStatus`, `VerificationStatus` tương thích ngược với `steps` v1.0 | Unit test schema + migration v1 -> v2 |
| **R-002** | Learning Mode UI | `ui/main_window.py`, `ui/panels.py` | Thêm bộ điều hướng stage gọn nhẹ, ẩn công cụ không dùng, tách Learning Mode vs Expert Mode | `pytest-qt` test chuyển stage & ẩn/hiện công cụ |
| **R-003** | Workspace persistence đầy đủ | `storage/workspace_repo.py` | Mở rộng lưu cả phương trình, biến bổ sung, đáp số, stage/task hiện tại, hint level, `schema_version` | Integration test save/load/reset |
| **R-004** | Hint policy theo task | `tutor/base.py`, `tutor/expert_service.py` | Tách chính sách gợi ý theo mức hỗ trợ 0–4 và gắn với task/evidence hiện tại | Policy unit tests |
| **R-005** | Ẩn/hiện công cụ theo bài | `core/subject_profile.py`, `ui/main_window.py`, `ui/panels.py` | Dùng `required_tools` ở cấp bài (fallback về `SubjectProfile`); ẩn bảng Vectơ trống khi bài không cần vectơ | `pytest-qt` test với bài Toán/Hóa/Vật lý |
| **R-006** | BKT persistence | `tutor/bkt.py`, `storage/history_repo.py` | Tách `reset_problem_state()` khỏi `reset_student_model()`, lưu `StudentPrincipleState` và `KnowledgeEvidence` vào SQLite | Unit + persistence migration tests |
| **R-007** | Diagnostic taxonomy | `engine/algebra.py`, `engine/error_matching.py`, `kb/**/error_rules.clp` | Chuẩn hóa `DiagnosticRecord` (category, evidence, confidence, source) | Regression tests cho các nhóm lỗi |
| **R-008** | AdaptiveTutoringEngine | `tutor/expert_service.py` | Thêm lớp điều phối `pedagogy/` / `AdaptiveTutoringEngine` nhận snapshot + evidence -> `TutorAction` | Bộ 11 tình huống sư phạm (§12.2) |
| **R-009** | Knowledge Graph | `core/principle_tree.py` | Mở rộng tree 2 cấp thành graph nhẹ (JSON/SQLite) với quan hệ `prerequisite_of`, `commonly_confused_with` | Unit test truy vấn prerequisite |
| **R-010** | Intent Router | `tutor/socratic.py` | Chuẩn hóa taxonomy intent (§8.3), tách `AMBIGUOUS` và `OFF_TOPIC` | Intent routing unit tests |
| **R-011** | LLM Adapter | `tutor/socratic.py` (`IConversationalAdvisor`) | Thêm `ILLMProvider` adapter (timeout, retry, offline fallback, fake provider cho test) | Fake-provider + timeout + fallback tests |
| **R-012** | Response Validation & Anti-spoiler | `tutor/socratic.py` (`AntiSpoilerGuard`) | Nâng cấp từ lọc số gần đáp số sang kiểm tra mức tiết lộ `D0..D5` và cấu trúc phản hồi | Adversarial anti-spoiler tests |

---

## 4. Tái sử dụng vs Refactor vs Viết mới

- **Tái sử dụng trực tiếp:** `engine/inference.py` (CLIPSpy), `engine/algebra.py` (SymPy + `_is_derivable_numeric_substitution`), `engine/error_matching.py`, `core/units.py`, `core/i18n.py`, `core/protocol.py`, `kb/**/*.clp`, `storage/problem_repo.py`, `storage/settings_repo.py`.
- **Refactor có kiểm soát:**
  - `tutor/base.py`: tách reset phiên bài và reset BKT người học.
  - `storage/workspace_repo.py`: mở rộng lưu trọn vẹn workspace (backward compatible với file bản vẽ cũ).
  - `ui/panels.py` & `ui/main_window.py`: ẩn bảng vectơ/công cụ theo yêu cầu từng bài, chuẩn bị chỗ cho Learning Mode.
- **Viết mới (theo vertical slice, không tạo class rỗng):**
  - `domain` schema cho `StageSpec`/`TaskSpec` (Phase 1).
  - `student` evidence & BKT SQLite repository (Phase 2).
  - `pedagogy` policy engine & `DiagnosticRecord` (Phase 2).
  - `ai` `ILLMProvider` adapter + `D0..D5` disclosure validator (Phase 3).

---

## 5. Lỗi và công việc Phase 0 đã thiết lập

Đã thêm bộ cấu hình kiểm tra tự động (chưa sửa logic ứng dụng ở Phase 0):
- `PyANDES/pyproject.toml`: cấu hình `ruff`, `mypy`, `pytest`, và 4 hợp đồng dependency cho `import-linter` (`ui` không import `engine`; `core` độc lập; `storage` không import `ui`/`tutor`/`engine`; `engine` không import `ui`/`tutor`).
- `PyANDES/requirements-dev.txt`: khai báo bộ công cụ phát triển (`ruff`, `mypy`, `pyright`, `import-linter`, `pytest-qt`, `pre-commit`).
- `PyANDES/.pre-commit-config.yaml`: chạy tự động `ruff`, `pytest test_architecture.py` và `lint-imports` trước khi commit.
- `AGENTS.md` §13: cập nhật 6 nhóm chuẩn kỹ thuật, quy trình kiểm tra trước khi sửa và cổng kiểm tra tự động.

---

## 6. Quyết định cần xác nhận trước khi bắt đầu Phase 1

Theo `Thiết kế lại PyAndes.md` §16 và §19, trước khi triển khai Phase 1 (vertical slice đầu tiên), cần xác nhận các điểm sau:

1. **Hồ sơ người học:** Giai đoạn 1 dùng 1 profile cục bộ duy nhất hay hỗ trợ nhiều profile trên cùng máy?
2. **Phạm vi vertical slice đầu tiên (Phase 1):** Xác nhận chọn 3 bài Vật lý đại diện: `fma` (cơ bản), `newton_friction` (nhiều bước có ma sát), `vec1ay` (phân tích vectơ).
3. **Tương thích workspace cũ:** File `data/workspaces/<id>.json` hiện chỉ lưu danh sách `items` (bản vẽ). Khi mở rộng để lưu thêm `equations`, `variables`, `answer_text`, `stage_id`, đề xuất giữ khóa `items` và bump `schema_version` lên `"2.0"` để đọc mượt cả file v1.0 cũ.
4. **Cài đặt công cụ dev còn thiếu:** Có muốn cài bổ sung `mypy`, `import-linter`, `pre-commit` từ `requirements-dev.txt` vào môi trường hiện tại hay không?
5. **Dọn lỗi Ruff hiện có:** Có muốn thực hiện một commit riêng dọn 72 lỗi `ruff --fix` + 2 biến thừa (`view.py`, `theme.py`) trước khi vào Phase 1 hay không?
