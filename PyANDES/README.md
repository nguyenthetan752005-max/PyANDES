# PyANDES — Phần mềm Gia sư Thông minh Đa môn học (Mô hình Andes)

**PyANDES** là phần mềm gia sư thông minh (Intelligent Tutoring System) hỗ trợ giải bài tập từng bước theo kiến trúc **Andes Physics Tutor** (VanLehn et al.) trên nền tảng **Python + PyQt6 + CLIPSpy + SymPy**, được mở rộng theo kiến trúc **General Workbench đa môn học** (Vật lý, Toán, Hóa…) và **Gia sư đối thoại Socratic chống lộ đáp án**.

![PyANDES Workbench (Tiếng Việt)](pyandes/preview.png)

## Tính năng nổi bật

- **Giao diện General Workbench đa môn học (`SubjectProfile` — OCP):**
  - Một khung giao diện tổng quát tự động thích nghi theo môn học của bài tập (`physics`, `math`, `chemistry`; `general` là hồ sơ tổng quát dự phòng cho lựa chọn "Tất cả môn", không hiện thành mục riêng): tự bật/ẩn công cụ vẽ đặc thù (như Vectơ, Hệ trục $Oxy$), tự đổi thanh ký hiệu nhanh (`sin`/`cos`/`√`/`π`/`M`/`C`), tự đổi menu tra cứu chuyên ngành và gợi ý nhập phương trình mà không cần sửa UI. Chọn môn ở menu **Môn học** đổi **cả workbench** (công cụ, ký hiệu, menu tra cứu, nhãn môn) và lọc Thư viện — dữ liệu không lẫn giữa các môn.
- **Cơ sở tri thức phân tầng theo môn (`pyandes/kb/`) & Hệ chuyên gia (`CLIPSpy` + `SymPy` + Thứ nguyên SI):**
  - **Phân loại tập luật tách biệt hoàn toàn theo thư mục môn:** `kb/general/` (khuôn mẫu & luật dùng chung), `kb/physics/` (cơ học, chất lưu, điện–từ, sóng, quang), `kb/math/` (hình học & đại số), `kb/chemistry/` (hóa học & nồng độ) — 100% thuần tiếng Anh + khóa i18n, triệt tiêu hoàn toàn xung đột ký hiệu giữa các môn (`m`, `P`, `c`, `C`).
  - **Đặc tả chính thức Cơ sở tri thức:** xem **[`docs/KNOWLEDGE_BASE_SPEC.md`](docs/KNOWLEDGE_BASE_SPEC.md)** (biểu diễn tập luật, đặc điểm, Input/Output, định dạng CLIPS, bộ 5 tiêu chí đánh giá chất lượng tập luật, ứng dụng và kiến trúc Neuro-Symbolic kết hợp Model AI/LLM).
  - **Đa vật (multi-body, tùy chọn):** bài khai báo `(multi-body)` + `(force-on-body …)` để sinh id theo từng vật (`weight_b1`, `newton2_x_b1`…); luật đơn vật cũ được tắt bằng `(not (multi-body))` nên hành vi mặc định không đổi. Parser coi biến có chữ số cuối (`a1`, `P1`) là ký hiệu nguyên tử.
  - **Mạng N điện trở & matcher lỗi cấu trúc:** `resistor-network` cho mạch N phần tử (nối tiếp/song song); chẩn đoán lỗi dùng khớp **biểu thức con SymPy** (`engine/error_matching.py`) tránh dương tính giả tiền tố.
  - **Ánh xạ ký hiệu (`symbol_map`)**: bài JSON có thể dùng ký hiệu riêng (vd `F_net`, `a_net`) mà vẫn kích hoạt luật canonical; `SolutionGraph` hiển thị lại đúng ký hiệu của đề. Map rỗng = hành vi cũ.
  - **Phạm vi hoá theo ngữ cảnh (chống "bắn nhầm"):** công thức chuyên biệt (Atwood, va chạm đàn hồi/không đàn hồi, rơi tự do, nút Kirchhoff) gắn `(problem-scenario (kind …))`; định luật phổ quát (Newton, p=mv, W=F·s, K=½mv², U=IR, P=UI, kinematics…) vẫn giải theo ký hiệu. Kiểm thử: `tests/test_kb_guards.py`; "độ phủ 100/100" là **coverage**, không đồng nghĩa tổng quát hoá.
  - **Đại số ký hiệu (`SymPy`) được gia cố an toàn:** [`engine/algebra.py`](pyandes/engine/algebra.py) chấp nhận mọi biến đổi tương đương, gộp bước, chọn nhánh nghiệm dương hợp lý (như Pythagoras), tự chẩn đoán lỗi dấu (`+`/`−`), lỗi lượng giác (`sin` ↔ `cos`), đồng nhất thức tầm thường, đồng thời chặn biểu thức độc hại/lũy thừa quá lớn gây treo (DoS).
  - **Kiểm tra đơn vị & thứ nguyên SI 5 chiều (`core/units.py`):** phân tích thứ nguyên $[M, L, T, I, N]$ cho cả Vật lý (Cơ học + Điện học: `F = m + a`, `U = I + R`) và Hóa học (`C = m + V`, `n = m * M`), đồng thời tự quy đổi đơn vị ở ô đáp số (`500 cm/s^2` → `5 m/s²`, `2000 mA` → `2 A`, `500 mL` → `0.5 L`) và lọc an toàn `NaN`/`Inf`.
  - **Hộp thoại *Suy luận* (`ExpertTraceDialog`):** trực quan hóa sự kiện đầu vào, chuỗi luật CLIPSpy đã kích hoạt, hệ phương trình chuẩn và bộ kiểm thử nhanh biểu thức SymPy.
- **Gia sư đối thoại Socratic & Rào chắn chống lộ đáp án (`tutor/socratic.py`):**
  - Ngay khi mở bài, Gia sư chủ động hỏi người học đã hiểu đề bài yêu cầu gì và hướng thực hiện chưa, kèm hàng nút hỏi nhanh (*Chưa hiểu đề bài*, *Ý nghĩa các biến*, *Bắt đầu thế nào?*) và ô chat tự do **`Hỏi Gia sư...`**.
  - **Khóa chặt ngữ cảnh:** chỉ trả lời trong phạm vi **(bài tập hiện tại + các câu hỏi trước trong bài này + câu hỏi hiện tại)**; tự xóa sạch lịch sử khi chuyển bài.
  - **Chống lộ đáp án tuyệt đối (`AntiSpoilerGuard`):** từ chối yêu cầu xin đáp số, tự che hậu kiểm nếu có số đáp án lọt ra, và thiết kế sẵn `DialogueContext.to_safe_ai_payload()` (chủ động loại bỏ `answer`/`derived_answer`) sẵn sàng gắn Model AI/LLM theo kiến trúc Neuro-Symbolic.
- **Giao diện Workbench trực quan & tối giản (PyQt6):**
  - **Canvas vẽ sơ đồ đầy đủ thao tác:** vẽ và **đổi kích thước trực tiếp sau khi vẽ** cho mọi đối tượng (Vectơ, Hình chữ nhật/Elip, Đoạn thẳng, Phương trình & Chú thích), hệ trục $Oxy$ chuẩn chữ `+` có nút xoay/đổi cỡ **`↻`**, vectơ trục $z$ (**`⊙`** $+z$ / `⊗` $-z$), nhãn vectơ có nền mờ chống đè nét và kéo tay tự do.
  - **Menu mở rộng (Sửa · Sơ đồ · Xem) & xuất ảnh:** menu **`Sửa`** (Undo/Redo/Xoá/Nhân bản vectơ/Chọn tất cả), **`Sơ đồ`** (chèn nhanh hình/vectơ/hệ trục theo môn, **preset vectơ** Lực/Vận tốc/Gia tốc/Độ dời/Động lượng, **Xuất ảnh PNG**, **In**), **`Xem`** (ẩn/hiện cột phải, thanh công cụ, thanh thu phóng, lưới, phóng to/thu nhỏ/vừa khung). Đây là mở rộng riêng của PyANDES (Andes web chỉ có tên bài + Edit/Physics/Help + Submit); icon vẽ sắc nét trên màn HiDPI.
  - **Hoàn tác / Làm lại (`QUndoStack`), Zoom nổi & điều khiển nhanh:** nút Undo/Redo (`Ctrl+Z`/`Ctrl+Y`), Xoá chọn (`Delete`), Xoá sạch bảng vẽ (hoàn tác được), bật/tắt lưới, thanh `ZoomControlBar` nổi (nút **`1:1`** không trùng nhãn ô `%`), pan chuột giữa, tự khóa nút xoá biến `−` đối với dữ kiện đề bài.
  - **Cột phải 2 tầng gọn thoáng:** nửa trên là cụm Tab (**`Phương trình` | `Biến số` | `Kỹ năng`**), nửa dưới là khung **`Gia sư PyAndes`** (chiều cao mặc định rộng hơn, nhớ tỉ lệ khi mở lại) kèm nút hỏi nhanh Socratic, ô hỏi trực tiếp, ô nhập đáp số và nút **`Kiểm tra` / `? Gợi ý`** (`F1`). Tab **`Biến số`** có thêm bảng **Vectơ đã vẽ** (Hướng · X-Comp · Y-Comp); mỗi dòng phương trình có **nút trạng thái `?`/`✓`/`✗`** (bấm để chấm riêng) và **nút xoá dòng `✕`**; **thanh ký hiệu tự ưu tiên biến của đề** (vd `a`,`b`,`c` thay vì chỉ `x`,`y`).
  - **Trợ giúp & tra cứu:** menu **Help → Tài liệu dự án** (`Ctrl+Shift+D`) mở trực tiếp `GLOSSARY`/`KB_CATALOG`/`RULE_AUTHORING_GUIDE`/`KNOWLEDGE_BASE_SPEC`/`ANDES_MAPPING`/`KB_CHANGELOG`; hộp thoại tra cứu có **ô tìm kiếm** lọc mọi cột.
  - **Ghi nhớ trạng thái:** lưu/khôi phục kích thước cửa sổ, **tỉ lệ khung phải (Tab/Gia sư)**, bài đang mở, môn đang lọc vào `settings.json`, **và bản vẽ theo từng bài** (`data/workspaces/<id>.json`; nút *Làm lại bài này* sẽ xoá bản vẽ đã lưu).
- **2 chế độ chấm bài, Đa ngôn ngữ Việt–Anh & Kho bài tập mở JSON:**
  - Mặc định **Chấm khi bấm Kiểm tra (Thủ công)**; tùy chọn **Chấm tức thời từng bước (chuẩn Andes)** trong Cài đặt (⚙️); chống chấm trùng đầu vào (`WorkspaceSnapshot.fingerprint()`) và gợi ý 3 mức có giới hạn sạch (không lộ đáp số cuối).
  - Hot-switch 100% giao diện, đề bài, phản hồi gia sư và nút chuẩn Qt (`vi` ↔ `en`).
  - **15 bài mẫu** song ngữ đa môn (cơ học, chất lưu, tĩnh điện, từ học, sóng, quang học, Toán, Hóa), trình soạn bài JSON tích hợp kiểm tra hợp lệ và lịch sử học tập **SQLite**.

![PyANDES Workbench (English)](pyandes/preview_en.png)

## Cài đặt & Chạy ứng dụng

```powershell
pip install -r requirements.txt
python -m pyandes.main
```

## Chạy kiểm thử tự động

```powershell
python -m pytest pyandes/tests -v
```

*(Hiện có **198 test tự động** kiểm chứng suy diễn CLIPSpy đa môn học & biến tùy biến, toàn bộ chuyên đề Vật lý (cơ học, chất lưu, điện–từ, sóng, quang) và luật lỗi KB, tương đương đại số SymPy & bảo mật biểu thức, phân tích thứ nguyên SI 5 chiều `[M, L, T, I, N]`, mô hình người học **Bayesian Knowledge Tracing (BKT)** + **cây nguyên lý 2 cấp** (BKT theo nguyên lý cha), Gia sư Socratic & rào chắn chống lộ đáp án, chống spam gợi ý/kiểm tra trùng, lưu trữ JSON/SQLite, giao diện PyQt6 headless thích ứng theo `SubjectProfile`, cô lập giữa các môn, i18n/định danh KB, golden test cho mọi bài mẫu, **đánh giá 5 tiêu chí chất lượng KB + độ phủ luật**, **cải tiến UX (menu Sửa/Sơ đồ/Xem, xuất ảnh, kiểm tra từng công thức, bảng Vectơ, lưu bản vẽ theo bài, icon HiDPI)**, và rào chắn kiến trúc SOLID + kiểm tra AST tĩnh.)*

## Đánh giá chất lượng Cơ sở Tri thức

```powershell
python -m pyandes.evaluate           # in báo cáo 5 tiêu chí ra màn hình
python -m pyandes.evaluate --write   # ghi docs/KB_EVALUATION.md
python -m pyandes.evaluate --held-out  # đo bộ held-out (tổng quát hoá)
```

Công cụ chấm **Tính đúng đắn · Độ phủ · Nhất quán & Dừng · Không dư thừa · Mô-đun & Tách ngôn ngữ** trên toàn bộ bộ đề mẫu, kết hợp **bộ ca test dùng chung** (`engine/coverage_cases.py`, 84 ca) để đo độ phủ luật — hiện **100/100 luật phát vết đã được kiểm chứng**. Xem kết quả tại **[`docs/KB_EVALUATION.md`](docs/KB_EVALUATION.md)**.

**Kỳ thi held-out (M1):** 20 đề mới viết **trước** khi sửa luật và **commit trước** khi đo (không sửa luật để đối phó) — hiện **20/20 = 100%** (ngưỡng 90%). Xem **[`docs/KB_HELDOUT.md`](docs/KB_HELDOUT.md)**.

## Cấu trúc thư mục

Repo gồm hai thư mục cấp cao: **`PyANDES/`** (bản Python đang phát triển + tài liệu tự tạo) và **`ANDES_Origin/`** (Andes gốc: `source/`, `references/`, `scripts/`). Phần dưới mô tả bên trong `PyANDES/`.

```text
docs/
├── ANDES_MAPPING.md             # Bảng ánh xạ kiến trúc chi tiết Andes gốc → PyANDES
├── KNOWLEDGE_BASE_SPEC.md       # Đặc tả chính thức Cơ sở tri thức, đánh giá chất lượng & tích hợp Model AI
├── RULE_AUTHORING_GUIDE.md      # Hướng dẫn thêm/bảo trì tập luật CLIPS
├── KB_CATALOG.md                # Danh mục tập luật song ngữ (VI/EN) theo từng tệp
├── GLOSSARY.md                  # Thuật ngữ PyANDES song ngữ (VI/EN)
├── KB_EVALUATION.md             # Báo cáo đánh giá 5 tiêu chí chất lượng KB (sinh tự động)
└── KB_CHANGELOG.md              # Nhật ký thay đổi cơ sở tri thức
pyandes/
├── main.py                      # Điểm khởi chạy ứng dụng (PyQt6 Fusion + ExpertTutorService)
├── evaluate.py                  # CLI đánh giá KB (python -m pyandes.evaluate)
├── core/                        # Schemas (subject, QuantityKind, fingerprint), protocols (ITutorService, IInspectableTutor, IConversationalTutor), SubjectProfile, i18n, SI units, catalog đa môn
├── kb/                          # Cơ sở tri thức CLIPS phân tầng theo môn (100% thuần tiếng Anh + khóa i18n)
│   ├── general/                 # templates.clp + general_rules.clp (dùng chung mọi môn)
│   ├── physics/                 # physics_templates.clp + mechanics/ (vectors, kinematics, dynamics, work_energy, momentum_impulse, circular_motion, gravitation, hooke, rotational, error_rules) + fluids/ + electricity/ (circuits, electrostatics, magnetism, error_rules) + waves/ + optics/
│   ├── math/                    # geometry_algebra.clp (Pythagoras, phương trình bậc nhất)
│   └── chemistry/               # stoichiometry.clp (số mol, nồng độ mol)
├── engine/                      # ClipsInferenceEngine (cache mtime + fact validator), SolutionGraph (dịch động VI/EN), SymPy algebra (hardened), evaluation.py (đánh giá 5 tiêu chí KB), coverage_cases.py (ca test dùng chung)
├── tutor/                       # BaseTutorService, LocalTutorService, ExpertTutorService, bkt.py (Bayesian Knowledge Tracing), socratic.py (RuleBasedSocraticAdvisor + AntiSpoilerGuard)
├── storage/                     # Kho bài tập JSON, lịch sử SQLite, lưu cấu hình settings.json, bản vẽ theo bài (workspace_repo.py)
├── ui/
│   ├── main_window.py           # General Workbench tự thích nghi theo SubjectProfile (menu Bài toán/Môn học/Sửa/Sơ đồ/Xem/Trợ giúp)
│   ├── canvas/                  # Gói bảng vẽ FBD (base, physics_items, diagram_items, view) + serialize khôi phục bản vẽ
│   ├── dialogs/                 # Gói 9 hộp thoại tách riêng theo SRP (options, properties, catalog, browser, author, history, expert_trace, help_viewer)
│   ├── panels.py                # Cột phải 2 tầng (Tab Phương trình | Biến số + bảng Vectơ | Kỹ năng + Gia sư Socratic & ô hỏi trực tiếp)
│   └── commands.py / zoom_bar.py / icons.py / theme.py / qt_translator.py
├── data/
│   ├── i18n/                    # Từ điển đa ngôn ngữ vi.json / en.json (100% khớp khóa)
│   ├── scenarios.json           # Registry scenario → fact mặc định (scope theo môn)
│   ├── workspaces/              # Bản vẽ Canvas theo từng bài (sinh tự động khi có thao tác vẽ)
│   └── problems/                # 15 bài tập mẫu JSON đa môn
└── tests/                       # 198 kiểm thử tự động (expert engine, units, tutor/storage, UI workbench, UI improvements, SOLID + AST, socratic & hardening, KB expansion, KB quality, KB guards, KB symbol map, KB error taxonomy, KB matcher, multi-body, multi-body ext, KB network, physics extended, problems golden, subject isolation, BKT, KB evaluation)
```

## Ánh xạ kiến trúc Andes gốc → PyANDES

PyANDES giữ nguyên tinh thần kiến trúc hệ chuyên gia của **Andes Physics Tutor** nhưng thay thế toàn bộ chuỗi công nghệ cũ (Common Lisp + C++ + Dojo + MySQL) bằng hệ sinh thái Python hiện đại:

| Thành phần trong Andes gốc | Ánh xạ sang PyANDES |
|---|---|
| `KB/*.cl` + `Knowledge/Ontology.cl` (Luật & Bản thể luận Lisp) | `pyandes/kb/{general,physics,math,chemistry}/*.clp` (CLIPS phân tầng theo môn) + `pyandes/core/schemas.py` |
| `SGG/GraphGenerator.cl`, `Knowledge/BubbleGraph.cl` (Sinh đồ thị lời giải) | `pyandes/engine/inference.py` (`ClipsInferenceEngine`) → `solution_graph.py` (`SolutionGraph`) |
| `Algebra/src/*` (C++ Solver) + `Help/interpret-equation.cl` | `pyandes/engine/algebra.py` (**SymPy**) + `pyandes/core/units.py` (Thứ nguyên & đơn vị SI) |
| `Help/API.cl`, `web-UI/andes/andes3.smd` (Giao thức UI ↔ Tutor) | `pyandes/core/protocol.py` (`ITutorService`, `TutorResponse`, `HintResponse`) |
| `Help/IEA.cl`, `grade.cl`, `NextStepHelp.cl`, `model.cl` (Gia sư & Gợi ý) | `pyandes/tutor/service.py` (`LocalTutorService`), `bkt.py` (`StudentModel` + Bayesian Knowledge Tracing) & `expert_service.py` (`ExpertTutorService`) |
| `web-UI/` (Dojo/HTML) & `fbd-tcp.exe` (Workbench vẽ FBD) | `pyandes/ui/` (**PyQt6**: `main_window.py`, `canvas.py`, `panels.py`, `dialogs.py`, `zoom_bar.py`) |
| `problems/*.prb` + `Help/database.cl` (Đề đóng & MySQL) | `pyandes/data/problems/*.json` (JSON mở song ngữ) + `pyandes/storage/history_repo.py` (**SQLite**) |

> Xem bảng ánh xạ chi tiết từng tệp nguồn tại **[`docs/ANDES_MAPPING.md`](docs/ANDES_MAPPING.md)** và đặc tả chi tiết Cơ sở tri thức + hướng tích hợp AI tại **[`docs/KNOWLEDGE_BASE_SPEC.md`](docs/KNOWLEDGE_BASE_SPEC.md)**.

---

# Chạy Andes gốc — bản WEB (Lisp server + web-UI)

**Kết quả đã kiểm chứng:** dựng được **server + web-UI** (biên dịch sạch, build solver,
JSON-RPC chạy); riêng `open-problem` **còn lỗi** — xem "Troubleshooting".

**Environment đã thử:** WSL2 **Ubuntu 26.04**, `SBCL 2.6.0`, `g++ 15.2`,
`make 4.4.1`, `mysql 8.4.13`.
Ghi chú: `Ubuntu` là **tên distro WSL** của bạn (kiểm tra `wsl -l -v`); `/mnt/d`
giả định ổ D của Windows được mount (mặc định của WSL); thay `tan` bằng user WSL.

## 0. Toolchain (trong Ubuntu/WSL)
```bash
sudo apt update
sudo apt install -y build-essential sbcl unzip curl mysql-server libmysqlclient-dev
```

## 1. Lấy mã nguồn (nhánh stable)
```bash
cd ~
# Cách A — từ GitHub (cần mạng):
git clone -b stable https://github.com/bvds/andes.git andes-stable

# Cách B — dùng zip cục bộ (offline):
# unzip -q /mnt/d/ANDES/ANDES_Origin/references/archives/bvds_andes_stable.zip   # -> ~/andes-stable
```
> Nhánh `stable` **có sẵn trên GitHub** (`git clone -b stable ...`). Repo còn nhiều
> nhánh khác: `master`, `stable-with-logging`, `ubuntu-help-server`, `Andes2`...
> (xem https://api.github.com/repos/bvds/andes/branches). Zip cục bộ chỉ để dùng offline.

## 2. Đưa bộ đề `.prb` vào `solutions/` (+ ảnh đề)
```bash
mkdir -p ~/andes-stable/solutions
cp /mnt/d/ANDES/ANDES_Origin/references/problems/Andes1311/Problems/*.prb ~/andes-stable/solutions/

# Ảnh đề bài: client đọc từ images/ (vd Graphic "amp1.gif" -> /images/amp1.gif).
# Repo stable đã có nhiều ảnh; copy thêm từ bộ đề cho chắc:
cp /mnt/d/ANDES/ANDES_Origin/references/problems/Andes1311/Problems/*.gif ~/andes-stable/images/ 2>/dev/null || true
cp /mnt/d/ANDES/ANDES_Origin/references/problems/Andes1311/Problems/*.jpg ~/andes-stable/images/ 2>/dev/null || true
```
> `.prb` chứa **đề + đồ thị lời giải**, đọc từ `solutions/`.
> ⚠️ **Đừng** copy `ANDES_Origin\references\problems\Andes1311\KB\*.tsv` vào `andes-stable/KB/`
> — đó là dữ liệu DB (features/principles/scalars), **khác** `KB/*.cl` (mã Lisp) của repo.
> Repo `problems/` (định nghĩa đề) có bản quyền, không có.

## 3. Stub hệ `problems` (vì thiếu repo gốc)
Tạo `~/andes-stable/problems/problems.asd`:
```lisp
;;;; -*- Lisp -*-
(in-package :cl-user)
(defpackage :problems-asd (:use :cl :asdf))
(in-package :problems-asd)
(defsystem :problems :name "problems" :components ())
```

## 4. Quicklisp
```bash
cd ~
curl -O https://beta.quicklisp.org/quicklisp.lisp
sbcl --noinform --disable-debugger --load quicklisp.lisp \
     --eval '(quicklisp-quickstart:install)' --quit
```

## 5. Vá 1 dòng cho SBCL mới
Trong `~/andes-stable/Help/model.cl`, thêm **ngay trước** dòng `(use-package :andes-database)`:
```lisp
(shadowing-import (find-symbol "CREATE" :andes-database))
```
> Lý do: SBCL ≥ 2.x export `SB-EXT:CREATE` → xung đột tên với `ANDES-DATABASE:CREATE`.

## 6. Build solver C++
```bash
cd ~/andes-stable/Algebra/src
make executable        # -> ../../solver-program và ../../libSolver.so
```
> **Vì sao không nên dùng `make install-solver` ở thư mục gốc:** bản thân target
> `install-solver` **không sai**; lỗi là **Makefile gốc bị parse lỗi** — mục
> `configure-httpd` (dòng ~35–38) dùng **8 space thay vì TAB**, mà GNU make parse
> **toàn bộ** Makefile trước khi chạy bất kỳ target nào.
> Sửa 3 dòng đó thành TAB rồi mới dùng make ở root:
> ```bash
> sed -i -E 's/^[[:space:]]+a2enmod/\ta2enmod/' ~/andes-stable/Makefile
> ```

## 7. Chạy help server (chế độ KHÔNG cần DB)
Dùng file sẵn có **`ANDES_Origin\scripts\start_server.lisp`** (đã tự dò `$HOME`):
```bash
cp /mnt/d/ANDES/ANDES_Origin/scripts/start_server.lisp ~/start_server.lisp
sbcl --noinform --disable-debugger --script ~/start_server.lisp
```
> `*skip-db*` bỏ qua MySQL. Bỏ dòng đó nếu đã cấu hình DB đúng (xem "Còn thiếu").

## 8. Phục vụ web-UI (static + proxy tới 8080)
Cần **Dojo 1.12** (zip stable không kèm):
```bash
cd /tmp
curl -sL -O https://download.dojotoolkit.org/release-1.12.2/dojo-release-1.12.2.zip
unzip -q -o dojo-release-1.12.2.zip
cp -r dojo-release-1.12.2/{dojo,dijit,dojox} ~/andes-stable/web-UI/
```
Dùng file sẵn có **`ANDES_Origin\scripts\serve_andes.py`** (bind `127.0.0.1`, dùng `ThreadingTCPServer`
để UI không bị treo khi help server chậm):
```bash
cp /mnt/d/ANDES/ANDES_Origin/scripts/serve_andes.py ~/serve_andes.py
python3 ~/serve_andes.py     # web-UI=~/andes-stable/web-UI, upstream=8080, port=8000
```
> Tham số tuỳ chọn: `serve_andes.py [webui_dir] [upstream] [port]`.

## 9. Mở giao diện (từ Windows)
- **http://localhost:8000/login.html** — nhập section / user / problem (vd `s2e`, `kt1a`, `vec1ay`) — gọn nhất
- hoặc thẳng: **http://localhost:8000/index.html?u=joe1&p=s2e&s=54321**
  (thiếu `s` sẽ mặc định `1234`)

Dừng:
```powershell
wsl -d Ubuntu -u root -- pkill -f sbcl
wsl -d Ubuntu -u root -- pkill -f serve_andes.py
```

---

# Chạy Andes desktop 2011 (trong máy ảo)

App 2011 **tự chứa** (workbench + help + solver), không cần server:
- `fbd-tcp.exe` = Andes Physics Workbench (giao diện vẽ)
- `Helpsys.dxl` (13.5 MB) = Help System (ảnh Allegro Lisp)
- `solver.dll` = bộ giải; kèm `Problems\`, `KB\`, `Review\`

**Chỉ cần copy 1 file** vào VM:
```
D:\ANDES\ANDES_Origin\references\installer\Andes1311.exe   (26.5 MB)
```
→ chạy trong VM → tự giải nén → `Setup.exe` → mở Andes từ Start menu.

- Bản **32-bit**; `AndesLicense.txt` (đi kèm installer) ghi **2004** →
  hợp với **Win10 x32 / Windows XP / 7 32-bit**.
- Có sẵn: VMware Workstation 17 + `Win10_21H2_English_x32.iso` (thiếu ISO XP/7).
- **Không cần** copy cả `D:\ANDES` (724 MB) — `ANDES_Origin/` chứa toàn bộ tài nguyên gốc (`source/`, `references/`, `archives/`...).

---

# Trạng thái: chạy được gì / còn thiếu gì

| Hạng mục | Trạng thái |
|---|---|
| Web-UI + server trên WSL | ✅ Chạy, mở được ở `http://localhost:8000` |
| Nạp hệ lõi `:andes` (SGG/KB) | ✅ Biên dịch sạch |
| Nạp `:andes-help` | ✅ Biên dịch sạch (sau patch bước 5) |
| Build solver C++ | ✅ `solver-program` + `libSolver.so` |
| Help server + JSON-RPC | ✅ (Hunchentoot, port 8080) |
| `open-problem` (mở đề + chạy solver) | ⚠️ Nạp `.prb`, chạy solver, dựng đồ thị → **lỗi `TYPE-ERROR: NIL not CONS`** |
| PyANDES (PyQt6 + CLIPSpy + SymPy) | ✅ Chạy ngay (`python -m pyandes.main`), 196/196 pass (+2 xfail) |
| Andes desktop 2011 | ⚠️ **Chưa kiểm chứng** (mới xác nhận installer tự chứa) |

## Còn thiếu / cần xử lý
1. **Repo `problems/` (định nghĩa đề) — KHÔNG công khai, có bản quyền.**
   Là nguyên nhân chính của lỗi `open-problem`. Muốn đủ: xin SSH qua `help@andestutor.org`.
   `.prb` có **đề + đồ thị lời giải**, nhưng thiếu **metadata KB** (phrases/keywords/entry-tests).
2. **MySQL 8.4 không tương thích schema 2011** — `create_REVIEWED_PROBLEMS.sql`
   lỗi foreign key. Nên dùng **MariaDB / MySQL cũ**, hoặc chạy `*skip-db*` (mất log học sinh).
3. **Apache + cấu hình web-UI đầy đủ** — hiện dùng proxy Python thay cho Apache.
4. Nhánh `stable` **vẫn có trên GitHub** (`git clone -b stable`); zip cục bộ chỉ là bản offline.
5. Cảnh báo: **đừng nhầm** `docs.andes.app` / `CURENT/andes` (thư viện hệ thống điện) với Andes gia sư Vật lý.

---

# Troubleshooting

**`open-problem` trả `TYPE-ERROR: NIL is not of type CONS` (tại `SG-PSMG->SYSENTS`)**
- Kiểm tra `~/andes-stable/solutions/` có `.prb` (vd `KT1A.prb`); nếu rỗng → làm lại bước 2.
- Dùng đúng tên problem như gợi ý trong `web-UI/login.html` (`s2e`, `kt1a`, `vec1ay`...).
- Xem log Hunchentoot: `~/andes-stable/help-server.log`.
- Thử trong SBCL: nạp `:andes` rồi gọi `(test-load-prbs)` (định nghĩa ở `KB/makeprob.cl:355`)
  để kiểm tra việc nạp đề.
- Nguyên nhân gốc: **thiếu repo `problems/`** → vài trường KB là NIL. Chưa có repo thì khó tránh.

**Trang web trắng / không load**
- F12 → Console xem lỗi JS; kiểm tra đã copy `dojo/dojo.js` (bước 8).
- Kiểm tra proxy:
  `curl -s -X POST -H 'Content-Type: application/json' --data '{}' http://localhost:8000/andes-help`

**MySQL lỗi khi tạo schema**
- Dùng **MariaDB / MySQL cũ**, hoặc chạy `*skip-db*` (bước 7).

**`make` ở thư mục gốc báo `missing separator`**
- Do `configure-httpd` dùng space thay TAB (xem bước 6) — sửa bằng `sed`, hoặc tránh `make` ở root.

---

# Nguồn trên mạng cho project Andes

Chú thích: ✅ dùng được · ❌ chết/không truy cập · ⚠️ cảnh báo/không liên quan.
(Trạng thái kiểm tra ngày 2026-11-20.)

## 1. Mã nguồn chính thức
- ✅ https://github.com/bvds/andes — repo chính (thứ mình chạy). `default_branch = master`
  nhưng **có nhiều nhánh khác, gồm `stable`** (và `stable-with-logging`, `ubuntu-help-server`,
  `Andes2`...). Commit cuối 2018-05-30; license **LGPL-3.0** (kèm GPL-3.0 trong repo).
  Danh sách nhánh: https://api.github.com/repos/bvds/andes/branches ·
  `git clone -b stable https://github.com/bvds/andes.git`
- ✅ https://github.com/bvds/AndysComet — "Branch for Andes Physics Tutor"
- ✅ https://github.com/mnguyen4/AndysComet — fork sinh viên (whiteboard/chat, CometD)
- ✅ https://github.com/MattSmithASU/Andyscomet — bản AndysComet đầy đủ (Maven + CometD)

## 2. Trang chính thức
- ⚠️ http://www.andestutor.org/ — site chính; khi kiểm tra **không truy cập được**.
  Thử lưu trữ: https://web.archive.org/web/*/andestutor.org
- ❌ https://www.bvds.be/web-UI/ — server demo cũ; trả **503**
- ✅ Problem chooser (link trong `web-UI/login.html`): http://www.andestutor.org/sets/

## 3. Bộ đề (bản quyền — KHÔNG công khai)
- ❌ `problems/`, `solutions/` **không có** trên GitHub. Tìm `Andes-problems` chỉ ra
  các repo đại học không liên quan.
- ❌ Token `"Andes2Problem"` (đặc trưng của file `.prb`) **không được index công khai**.
- ✉️ Xin quyền: `help@andestutor.org` (truy cập SSH, theo `documentation/install.md`).
- Thay thế cục bộ: **583 file `.prb`** trong `references\problems\Andes1311\Problems\`.

## 4. Toolchain tải về
- ✅ SBCL — https://www.sbcl.org/ · bảng tải: https://www.sbcl.org/platform-table.html ·
  SourceForge: https://sourceforge.net/projects/sbcl/files/sbcl/ ·
  git: `git clone git://git.code.sf.net/p/sbcl/sbcl`
  - Windows x64: https://prdownloads.sourceforge.net/sbcl/sbcl-2.6.10-x86-64-windows-binary.msi
- ✅ Quicklisp — https://www.quicklisp.org/beta/ · file cài: https://beta.quicklisp.org/quicklisp.lisp
- ✅ Dojo 1.12 — https://download.dojotoolkit.org/release-1.12.2/dojo-release-1.12.2.zip ·
  git: https://github.com/dojo/dojo (tag `1.12`)
- ✅ Thư viện Lisp (Quicklisp tự tải): `hunchentoot`, `cl-json`, `usocket`, `bordeaux-threads`...
- ✅ MySQL/MariaDB, Apache, PHP (qua `apt`).

## 5. Tài liệu nghiên cứu
- ✅ VanLehn 2005 — *The Andes Physics Tutoring System: Five Years of Evaluations*
  (bản PDF cục bộ: `references\papers\VanLehn_2005_Andes_Five_Years.pdf`)
- ✅ DTIC ADA524093 — *An Assessment of the Andes Tutor* — https://archive.org/details/DTIC_ADA524093
- ✅ *Andes: A Coached Problem Solving Environment for Physics* —
  https://www.researchgate.net/publication/225129001_Andes_A_Coached_Problem_Solving_Environment_for_Physics
- ✅ *The Andes Physics Tutoring System: Lessons Learned* —
  https://www.researchgate.net/publication/220049813_The_Andes_Physics_Tutoring_System_Lessons_Learned
- ✅ Springer chapter — https://link.springer.com/chapter/10.1007/3-540-45108-0_17

## 6. ⚠️ CẢNH BÁO — nguồn KHÔNG liên quan (đừng nhầm)
- https://docs.andes.app/ và https://github.com/CURENT/andes — **ANDES là thư viện Python
  mô phỏng hệ thống điện**, KHÔNG phải gia sư Vật lý.
- https://andesapp.github.io/ — case study điện lực.

## 7. Đường dẫn nội bộ quan trọng (trong repo)
- Tài liệu: `documentation/install.md`, `documentation/server.md`,
  `documentation/develop.md`, `documentation/sgg.txt`, `documentation/data_structures.html`
- Lõi giải: `Knowledge/BubbleGraph.cl`, `KB/*.cl`, `Algebra/src/*.cpp`
- API web: `web-UI/andes/andes3.smd` (mô tả JSON-RPC, target `/andes-help`)
- Schema DB: `LogProcessing/database/*.sql`
