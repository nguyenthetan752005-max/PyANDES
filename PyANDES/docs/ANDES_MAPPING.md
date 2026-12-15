# Bảng Ánh xạ Kiến trúc: Andes Physics Tutor (Gốc) → PyANDES

Tài liệu này mô tả chi tiết cách các thành phần, mô-đun và cơ chế hoạt động của **Andes Physics Tutor** gốc (VanLehn et al., nguồn tham chiếu tại `bvds/andes`) được ánh xạ và tái thiết kế sang **PyANDES** (Python + PyQt6 + CLIPSpy + SymPy).

---

## 1. So sánh kiến trúc tổng thể

```mermaid
flowchart LR
    subgraph ANDES["Andes gốc (Lisp + C++ + Web/MySQL)"]
        A1["web-UI (Dojo/HTML/CSS)<br/>hoặc Desktop fbd-tcp.exe"]
        A2["JSON-RPC / andes3.smd<br/>(Help/API.cl)"]
        A3["Help System (SBCL Lisp)<br/>IEA.cl · grade.cl · NextStepHelp.cl"]
        A4["KB/*.cl + Knowledge/*.cl<br/>SGG/GraphGenerator.cl"]
        A5["Algebra/src (C++ Solver)"]
        A6["MySQL (LogProcessing)"]
        A1 <--> A2 <--> A3
        A3 <--> A4
        A3 <--> A5
        A3 <--> A6
    end

    subgraph PYANDES["PyANDES (Python 3 + PyQt6 + CLIPSpy + SymPy)"]
        P1["ui/ (PyQt6 Workbench)<br/>MainWindow · Canvas · Panels · Dialogs"]
        P2["core/protocol.py<br/>ITutorService · TutorResponse"]
        P3["tutor/ (Tutor Layer)<br/>LocalTutorService · ExpertTutorService"]
        P4["kb/*.clp + engine/inference.py<br/>CLIPSpy → SolutionGraph"]
        P5["engine/algebra.py + core/units.py<br/>SymPy + Phân tích thứ nguyên SI"]
        P6["storage/ (JSON + SQLite)"]
        P1 <--> P2 <--> P3
        P3 <--> P4
        P3 <--> P5
        P3 <--> P6
    end
```

---

## 2. Ánh xạ công nghệ nền tảng

| Lớp hệ thống | Andes gốc (`bvds/andes`) | PyANDES (`pyandes/`) | Lý do chuyển đổi |
|---|---|---|---|
| Ngôn ngữ lõi | Common Lisp (SBCL / Allegro CL) | **Python 3.12+** | Dễ triển khai, bảo trì, hệ sinh thái khoa học phong phú |
| Giao diện người dùng | Dojo 1.12 (`web-UI/`) hoặc MFC 32-bit (`fbd-tcp.exe`) | **PyQt6** (`Fusion` style) | Ứng dụng desktop đa nền tảng, vẽ FBD mượt, không cần Apache/browser |
| Máy suy diễn luật | Bộ suy diễn Lisp tùy biến (`SGG/` + `KB/*.cl`) | **CLIPSpy** (`kb/*.clp` + `engine/inference.py`) | Chuẩn hệ chuyên gia luật IF–THEN tốc độ cao (thuật toán Rete) |
| Bộ giải đại số | Bộ giải C++ biên dịch rời (`Algebra/src/solver-program`) | **SymPy** (`engine/algebra.py`) | Tương đương đại số ký hiệu trong cùng tiến trình, chẩn đoán lỗi dấu/lượng giác |
| Đơn vị & Thứ nguyên | `KB/Physics-Funcs.cl`, `Help/parse-andes.cl` | **`core/units.py`** | Phân tích thứ nguyên $[M, L, T]$ trên AST SymPy & quy đổi đơn vị SI |
| Định dạng đề bài | `.prb` nhị phân/Lisp đóng (repo `problems/` bản quyền) | **JSON mở song ngữ** (`data/problems/*.json`) | Dễ đọc, dễ mở rộng, giảng viên tự biên soạn ngay trong app |
| Lưu trữ lịch sử | MySQL + PHP (`Help/database.cl`, `LogProcessing/`) | **SQLite cục bộ** (`storage/history_repo.py`) | Không cần cài server CSDL rời, tự chứa 1 file `.db` |
| Giao tiếp UI ↔ Tutor | JSON-RPC qua HTTP (`web-UI/andes/andes3.smd`) | **Giao thức nội bộ `ITutorService`** (`core/protocol.py`) | Tách rời UI khỏi engine; hoán đổi `LocalTutorService` ↔ `ExpertTutorService` không sửa UI |

---

## 3. Ánh xạ chi tiết từng mô-đun & tệp nguồn

### 3.1. Cơ sở tri thức & Biểu diễn bài toán (`KB/`, `Knowledge/`)

| Thành phần Andes gốc | Tệp / Lớp tương ứng trong PyANDES | Vai trò & ghi chú ánh xạ |
|---|---|---|
| `KB/Ontology.cl`, `Knowledge/Ontology.cl`, `Knowledge/qvar.cl`, `Knowledge/nlg.cl` | [`pyandes/kb/general/templates.clp`](../pyandes/kb/general/templates.clp), [`pyandes/kb/physics/physics_templates.clp`](../pyandes/kb/physics/physics_templates.clp), [`pyandes/core/schemas.py`](../pyandes/core/schemas.py), [`pyandes/data/i18n/`](../pyandes/data/i18n/) | Định nghĩa cấu trúc sự kiện (`deftemplate`) phân tầng (`general` + chuyên ngành) thuần ký hiệu tiếng Anh + mã khóa i18n; tách hoàn toàn văn bản hiển thị ra `vi.json`/`en.json`. |
| `KB/dynamics.cl`, `KB/kinematics.cl`, `KB/vectors.cl`, `KB/work-energy.cl`, `KB/circuits.cl`, `KB/errors.cl` | [`kb/general/general_rules.clp`](../pyandes/kb/general/general_rules.clp), [`kb/physics/mechanics/kinematics.clp`](../pyandes/kb/physics/mechanics/kinematics.clp), [`vectors.clp`](../pyandes/kb/physics/mechanics/vectors.clp), [`dynamics.clp`](../pyandes/kb/physics/mechanics/dynamics.clp), [`work_energy.clp`](../pyandes/kb/physics/mechanics/work_energy.clp), [`circuits.clp`](../pyandes/kb/physics/electricity/circuits.clp), [`error_rules.clp` (cơ học)](../pyandes/kb/physics/mechanics/error_rules.clp), [`error_rules.clp` (điện)](../pyandes/kb/physics/electricity/error_rules.clp), [`kb/math/geometry_algebra.clp`](../pyandes/kb/math/geometry_algebra.clp), [`kb/chemistry/stoichiometry.clp`](../pyandes/kb/chemistry/stoichiometry.clp) | Các tập luật IF–THEN 100% thuần tiếng Anh + khóa i18n, tổng quát hóa theo biến (variable-agnostic), tách theo thư mục môn học để tránh xung đột ký hiệu và tự động nạp theo `problem.subject` (OCP). Đã bổ sung **scenario guard**, **`symbol_map`**, **đa vật** và **mạng N điện trở** (xem §4 mục 10). Xem chi tiết tại [`KNOWLEDGE_BASE_SPEC.md`](KNOWLEDGE_BASE_SPEC.md). |
| `KB/principles.cl`, `KB/quantities.cl`, `KB/constants.cl` | [`pyandes/core/catalog.py`](../pyandes/core/catalog.py) | Danh mục tra cứu Nguyên lý/Định luật, Đại lượng, Đơn vị và Hằng số song ngữ, **tách theo môn** (Vật lý/Toán/Hóa); menu tra cứu đổi theo môn đang chọn. |
| `KB/Physics-Funcs.cl`, `KB/circuit-ontology.cl` | [`pyandes/core/units.py`](../pyandes/core/units.py) | Biểu diễn thứ nguyên SI 5 chiều $[M, L, T, I, N]$ phủ Cơ học, Điện học (`A`, `V`, `Ω`, `C`, `F`) và Hóa học (`mol`, `L`, `g/mol`, `mol/L`), kiểm tra AST & quy đổi tự động. |
| `KB/errors.cl`, `Knowledge/ErrorClass.cl` | [`pyandes/kb/physics/mechanics/error_rules.clp`](../pyandes/kb/physics/mechanics/error_rules.clp) và [`pyandes/kb/physics/electricity/error_rules.clp`](../pyandes/kb/physics/electricity/error_rules.clp) (`error-diagnosis` → `ErrorRuleNode`), `BuggyRuleSpec` ([`schemas.py`](../pyandes/core/schemas.py)), [`algebra.py`](../pyandes/engine/algebra.py), [`error_matching.py`](../pyandes/engine/error_matching.py) & [`units.py`](../pyandes/core/units.py) | Luật chẩn đoán lỗi khai báo trong CLIPS (`error_rules.clp`) + lỗi riêng từng bài trong JSON + bộ bắt lỗi tổng quát; matcher **cấu trúc** (`error_matching.py`) khớp biểu thức con SymPy, tránh dương tính giả. |
| `Knowledge/Problem.cl`, `KB/makeprob.cl`, `solutions/*.prb` | [`pyandes/storage/problem_repo.py`](../pyandes/storage/problem_repo.py), [`pyandes/data/problems/`](../pyandes/data/problems/) | Nạp, kiểm tra hợp lệ và lưu bài tập JSON (`fma.json`, `incline.json`, `vec1ay.json`, `newton_friction.json`) kèm bản dịch `"i18n"`. |
| `Knowledge/BubbleGraph.cl`, `Knowledge/Solution.cl`, `Help/SolutionGraph.cl` | [`pyandes/engine/solution_graph.py`](../pyandes/engine/solution_graph.py) | `SolutionGraph` chứa `VectorNode`, `EquationNode`, `RuleTrace`, `input_facts`, `symbolic_solutions` và `derived_answer`. |

### 3.2. Bộ suy diễn & Đại số ký hiệu (`SGG/`, `Algebra/`)

| Thành phần Andes gốc | Tệp / Lớp tương ứng trong PyANDES | Vai trò & ghi chú ánh xạ |
|---|---|---|
| `SGG/GraphGenerator.cl`, `SGG/ProblemSolver.cl`, `SGG/Exec.cl`, `SGG/Qsolver.cl` | [`pyandes/engine/inference.py`](../pyandes/engine/inference.py) (`ClipsInferenceEngine`) | Nạp bài toán thành các `fact` CLIPS, chạy suy diễn tiến (`env.run()`), ghi vết luật đã kích hoạt và dùng SymPy giải hệ phương trình để dựng `SolutionGraph`. |
| `Algebra/src/*` (`solver-program` / `libSolver.so`), `Help/algebra.cl`, `Help/interpret-equation.cl`, `Help/physics-algebra-rules.cl`, `Help/parse-andes.cl` | [`pyandes/engine/algebra.py`](../pyandes/engine/algebra.py) (`check_student_equation`, `solve_equation_system`) | Phân tích biểu thức phương trình sinh viên nhập, kiểm tra tương đương đại số ký hiệu & kiểm tra gộp nhiều bước (ví dụ `a = (F - mu*m*g)/m`), kiểm tra thứ nguyên và phân loại lỗi. |

### 3.3. Hệ thống Gia sư & Mô hình người học (`Help/`, `HelpStructs/`)

| Thành phần Andes gốc | Tệp / Lớp tương ứng trong PyANDES | Vai trò & ghi chú ánh xạ |
|---|---|---|
| `Help/API.cl`, `Help/Entry-API.cl`, `Help/Commands.cl`, `web-UI/andes/andes3.smd` | [`pyandes/core/protocol.py`](../pyandes/core/protocol.py) (`ITutorService`, `IInspectableTutor`, `IConversationalTutor`, `TutorResponse`, `HintResponse`, `DialogueResponse`) | Hợp đồng chuẩn tách nhỏ theo ISP & DIP giữa giao diện và bộ gia sư (bao gồm đối thoại Socratic). UI không bao giờ import trực tiếp `pyandes/engine/`. |
| `Help/IEA.cl`, `Help/grade.cl`, `Help/whatswrong.cl`, `Help/State.cl`, `Help/sessions.cl` | [`pyandes/tutor/base.py`](../pyandes/tutor/base.py) (`BaseTutorService`), [`service.py`](../pyandes/tutor/service.py), [`expert_service.py`](../pyandes/tutor/expert_service.py), [`socratic.py`](../pyandes/tutor/socratic.py) (`RuleBasedSocraticAdvisor`, `AntiSpoilerGuard`) | `LocalTutorService` và `ExpertTutorService` kế thừa ngang hàng từ `BaseTutorService` (LSP); tích hợp Gia sư đối thoại Socratic giới hạn ngữ cảnh theo bài hiện tại & chống lộ đáp án tuyệt đối. |
| `Help/NextStepHelp.cl`, `Help/HelpMessages.cl` | `BaseTutorService._deliver_hint()`, `ExpertTutorService.request_hint()` | Hệ thống gợi ý tăng dần 3 mức (định hướng nguyên lý → công thức → hướng dẫn cụ thể), có cờ `exhausted` để dừng sạch khi hết gợi ý. |
| `Help/model.cl` | `StudentModel` trong [`pyandes/tutor/bkt.py`](../pyandes/tutor/bkt.py) | Theo dõi mức độ nắm vững kỹ năng (Skill Mastery) bằng **Bayesian Knowledge Tracing** 4 tham số (P(L0), P(T), P(S), P(G)) theo từng kỹ năng thành phần; thay bộ cập nhật kinh nghiệm thủ công trước đây. |

### 3.4. Giao diện Workbench (`web-UI/` & Desktop Workbench)

| Thành phần Andes gốc | Tệp / Lớp tương ứng trong PyANDES | Vai trò & ghi chú ánh xạ |
|---|---|---|
| `web-UI/index.html`, `web-UI/andes/main.js`, `web-UI/andes/menu.js`, `web-UI/css/andes.css` | [`pyandes/ui/main_window.py`](../pyandes/ui/main_window.py), [`pyandes/core/subject_profile.py`](../pyandes/core/subject_profile.py), [`pyandes/ui/theme.py`](../pyandes/ui/theme.py), [`pyandes/ui/icons.py`](../pyandes/ui/icons.py) | General Workbench tự thích nghi công cụ vẽ, thanh ký hiệu và menu tra cứu theo `SubjectProfile` (`physics`, `math`, `chemistry`, `general`). **Lưu ý nguồn:** menubar thực tế của `andes-master` gồm *tên bài + Edit(Options) + Physics(Principles/Quantities/Units/Constants) + Help(Intro/Video/Slides/Manual) + Submit + timer*, còn `web-UI/andes/menu.js` chỉ dựng **context menu chuột phải**. Vì vậy các menu **`Sửa`/`Sơ đồ`/`Xem`** của PyANDES là **mở rộng riêng** (không có trong Andes web); bản mô tả `motagiaodienandesgoc.txt` thuộc **Andes desktop cũ** (kiến trúc khác) và chỉ dùng để tham khảo. |
| `web-UI/andes/drawing.js`, `web-UI/andes/Combo.js`, `web-UI/andes/defaults.js` (`zAxis`) | Gói [`pyandes/ui/canvas/`](../pyandes/ui/canvas/) (`base.py`, `physics_items.py`, `diagram_items.py`, `view.py`), [`commands.py`](../pyandes/ui/commands.py), [`zoom_bar.py`](../pyandes/ui/zoom_bar.py) | Bảng vẽ FBD tách mô-đun theo SRP (`VectorItem`, `AxesItem`, hình minh họa đổi kích thước trực tiếp), vectơ trục $z$ (`⊙`/`⊗`), Undo/Redo và thanh Zoom nổi. |
| `web-UI/andes/help.js`, `web-UI/andes/variablename.js` | [`pyandes/ui/panels.py`](../pyandes/ui/panels.py) (`EquationPanel`, `VariablePanel`, `SkillPanel`, `TutorPanel`) | Cột phải 2 tầng gọn thoáng: cụm Tab (`Phương trình` \| `Biến số` \| `Kỹ năng`) ở trên và khung `Gia sư PyAndes` + ô đáp số ở dưới. |
| `web-UI/andes/options.js`, `web-UI/andes/PreferenceRegistry.js`, `web-UI/andes/principles.js` | Gói [`pyandes/ui/dialogs/`](../pyandes/ui/dialogs/) (`options.py`, `properties.py`, `catalog.py`, `problem_browser.py`, `problem_author.py`, `history.py`, `expert_trace.py`, `help_viewer.py`), [`settings_repo.py`](../pyandes/storage/settings_repo.py) | Các hộp thoại tách riêng từng tệp theo SRP (kèm `help_viewer` xem tài liệu dự án), giao tiếp soi vết KB thuần qua `IInspectableTutor`; `settings_repo` lưu trạng thái UI (kích thước cửa sổ, bài đang mở, môn đang lọc). |
| `web-UI/andes/timer.js` | `QTimer` trong [`pyandes/ui/main_window.py`](../pyandes/ui/main_window.py) | Đồng hồ đếm thời gian làm bài hiển thị trên thanh trên và lưu vào lịch sử SQLite. |

### 3.5. Lưu trữ & Nhật ký học tập (`LogProcessing/`, `Help/database.cl`)

| Thành phần Andes gốc | Tệp / Lớp tương ứng trong PyANDES | Vai trò & ghi chú ánh xạ |
|---|---|---|
| `Help/database.cl`, `LogProcessing/database/*.sql` | [`pyandes/storage/history_repo.py`](../pyandes/storage/history_repo.py) | Lưu lịch sử làm bài (`problem_id`, thời gian, điểm `%`, trạng thái hoàn thành, số gợi ý, số lần kiểm tra) và thống kê theo chủ đề bằng SQLite. |

---

## 4. Điểm cải tiến & mở rộng riêng của PyANDES

So với Andes gốc, PyANDES bổ sung các cải tiến thiết thực cho giảng dạy và nghiên cứu:

1. **Hai chế độ chấm linh hoạt:** Mặc định chấm khi bấm **Kiểm tra (Thủ công)** để sinh viên tự tư duy trọn vẹn bài toán; vẫn cho phép bật lại **Chấm tức thời từng bước** (chuẩn Andes gốc) trong Cài đặt.
2. **Đa ngôn ngữ Việt – Anh tức thời (hot-switch):** Toàn bộ UI, đề bài JSON, phản hồi gia sư và nút chuẩn Qt (`ui/qt_translator.py`) đổi ngôn ngữ ngay lập tức không cần khởi động lại.
3. **Trình soi vết suy diễn hệ chuyên gia (`ExpertTraceDialog`):** Cho phép giảng viên/sinh viên kiểm chứng trực tiếp sự kiện đầu vào, luật CLIPSpy kích hoạt, hệ phương trình chuẩn và thử nghiệm biểu thức SymPy ngay trong ứng dụng.
4. **Trình biên soạn bài tập JSON tích hợp (`ProblemAuthorDialog`):** Khắc phục hạn chế đóng/bản quyền của kho `problems/` trong Andes gốc.
5. **Trải nghiệm vẽ hiện đại & chống spam:** Đổi kích thước trực tiếp mọi đối tượng trên Canvas (có Undo/Redo), hệ trục $Oxy$ chữ `+` có chốt xoay **`↻`** tách ngoài, nhãn vectơ kéo tự do có nền mờ, giới hạn gợi ý (`exhausted`) và chống chấm trùng đầu vào (`duplicate_submission`).
6. **General Workbench đa môn học & Cơ sở tri thức phân tầng (`SubjectProfile` + `kb/{general,physics,math,chemistry}/`):** Hỗ trợ mở rộng từ Vật lý sang Toán, Hóa… bằng hồ sơ cấu hình UI và thư mục tập luật riêng biệt, kèm tài liệu đặc tả chính thức [`KNOWLEDGE_BASE_SPEC.md`](KNOWLEDGE_BASE_SPEC.md).
7. **Gia sư đối thoại Socratic chống lộ đáp án & sẵn sàng tích hợp AI (`tutor/socratic.py`):** Hỏi kiểm tra mức độ hiểu đề ngay khi mở bài, hỗ trợ hỏi đáp tự do giới hạn trong bài hiện tại, chặn lộ đáp án xác định (`AntiSpoilerGuard`) và xuất gói ngữ cảnh an toàn (`to_safe_ai_payload()`) để gắn LLM theo kiến trúc Neuro-Symbolic.
8. **Mô hình người học BKT & đánh giá định lượng KB:** `tutor/bkt.py` cài đặt Bayesian Knowledge Tracing 4 tham số thay cho cập nhật thống kê; `engine/evaluation.py` hiện thực hóa 5 tiêu chí chất lượng của `KNOWLEDGE_BASE_SPEC.md` §4 và sinh báo cáo `docs/KB_EVALUATION.md` qua `python -m pyandes.evaluate`.
9. **Mở rộng UX riêng của PyANDES (không phải parity Andes):** Workbench thêm các menu **`Sửa`** (Undo/Redo/Xoá/Nhân bản vectơ/Chọn tất cả), **`Sơ đồ`** (chèn nhanh hình/vectơ/hệ trục theo môn, **preset vectơ** Lực/Vận tốc/Gia tốc/Độ dời/Động lượng, **Xuất ảnh PNG**, **In**) và **`Xem`** (ẩn/hiện cột phải – thanh công cụ – thanh thu phóng, lưới, phóng to/thu nhỏ/vừa khung). Thêm **bảng Vectơ đã vẽ** (Hướng · X-Comp · Y-Comp) trong tab `Biến số`, **nút ✓/? kiểm tra riêng từng công thức + nút xoá dòng**, **thanh ký hiệu thích ứng theo biến của đề**, icon vẽ **HiDPI**, và **lưu/khôi phục bản vẽ theo từng bài** (`storage/workspace_repo.py` + `CanvasView.serialize_state/restore_state`). Đây là các cải tiến tự định hướng, tham khảo — không sao chép menubar của Andes web.
10. **Củng cố tầng KB (tham khảo khái niệm Andes, không port Lisp):** **scenario guard** (`(problem-scenario (kind …))`) chống bắn nhầm — tương ứng việc Andes tách PSM theo tình huống; **`symbol_map`** biến-agnostic hóa ký hiệu; **đa vật** (`multi-body`, id theo vật) và **mạng N điện trở** (`resistor-network`) — tương ứng xử lý entity/danh sách của Andes; **matcher lỗi cấu trúc** (`engine/error_matching.py`) tương ứng taxonomy/nogood của Andes. Chi tiết ở `KNOWLEDGE_BASE_SPEC.md` §2.1, `RULE_AUTHORING_GUIDE.md` §6/§10, `KB_CHANGELOG.md` 2026-12-13.

---

## 5. Thành phần của Andes gốc chưa ánh xạ (Hướng phát triển)

| Thành phần Andes gốc | Trạng thái tại PyANDES | Hướng mở rộng dự kiến |
|---|---|---|
| Mạng Bayes đánh giá xác suất nắm kiến thức (`Help/fade.cl` / Bayesian Network) | ✅ Đã triển khai **Bayesian Knowledge Tracing** ([`pyandes/tutor/bkt.py`](../pyandes/tutor/bkt.py)) thay cho bộ cập nhật thống kê | Mở rộng tùy chọn sang BKT đa kỹ năng đầy đủ (EM ước lượng tham số) hoặc mạng Bayes `pgmpy` nếu cần |
| Đánh giá chất lượng KB theo 5 tiêu chí (`docs/KNOWLEDGE_BASE_SPEC.md` §4) | ✅ [`pyandes/engine/evaluation.py`](../pyandes/engine/evaluation.py) + CLI `python -m pyandes.evaluate` → [`docs/KB_EVALUATION.md`](KB_EVALUATION.md) | Đã đo độ phủ luật trên **test corpus dùng chung** (`engine/coverage_cases.py`): **100/100 luật phát vết** (111 luật khai báo, 84 ca) |
| Các miền Vật lý nâng cao (`KB/circuits.cl`, `KB/electromagnetism.cl`, `KB/optics.cl`, `KB/work-energy.cl`, `KB/momentum-impulse.cl`, `KB/waves.cl`, `KB/fluids.cl`) | Đã có đủ miền cốt lõi: cơ học, chất lưu, điện–từ, sóng, quang (`kb/physics/{mechanics,fluids,electricity,waves,optics}/`) | Đã bổ sung chiều sâu (song song/Kirchhoff, chuyển động tròn, quay, Hooke, hấp dẫn, giao thoa, gương cầu) bằng tệp `.clp` mới, không sửa UI |
| Hệ thống đa người dùng / tích hợp LMS (`help-server/`, `lon-capa/`, `dashboard/`) | Ứng dụng desktop đơn người dùng cục bộ | Có thể bọc `ExpertTutorService` sau FastAPI/WebSocket nhờ đã tách chuẩn `ITutorService` |

