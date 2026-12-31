# AGENTS.md — Hướng dẫn cho AI agent làm việc trong repo này

> File này là **nguồn sự thật duy nhất** để một agent (Claude Code, Kilo, Codex, …) nắm đủ ngữ cảnh
> trước khi đọc/sửa code. Đọc hết file này **trước khi** làm bất cứ thay đổi nào.
> Ngôn ngữ repo: tài liệu VI (chính) + EN; **code `.clp` phải 100% tiếng Anh thuần ký hiệu**.
> Cập nhật lần cuối: 2026-12-15, đo trực tiếp từ code + công cụ của dự án.

---

## 0. TL;DR (đọc nếu chỉ có 30 giây)

- **Đây là gì:** `D:\ANDES` chứa **PyANDES** — hệ gia sư thông minh (Intelligent Tutoring System) mô phỏng
  Andes Physics Tutor, viết bằng **Python 3.12 + PyQt6 + CLIPSpy + SymPy**. Kèm `ANDES_Origin/` là mã Andes gốc (tham khảo, không sửa).
- **Andes gốc:** chỉ đọc ở `ANDES_Origin/`; tài liệu gốc chi tiết ở `PyANDES/docs/reference/*.docx`
  (KB Dictionary + Phân tích tập luật) và `ANDES_Origin/source/andes-master/documentation/` — tóm tắt đầy đủ ở **§1.1**.
- **Chạy app:** `cd D:\ANDES\PyANDES` → `pip install -r requirements.txt` → `python -m pyandes.main`
- **Chạy test:** `python -m pytest pyandes/tests -q` → **204 passed + 1 xfailed** (headless, `QT_QPA_PLATFORM=offscreen`).
- **Đánh giá KB:** `python -m pyandes.evaluate` (in báo cáo) · `--write` (ghi `docs/KB_EVALUATION.md`).
- **Đánh giá bước giải:** `python -m pyandes.evaluate_steps` (benchmark 250 mẫu) · `--benchmark pyandes/data/benchmark/steps_mechanics_heldout.json` (held-out 100 mẫu) · `--write`.
- **Định hướng & tổ hợp lựa chọn (2026-12-29):** xem **§1.2** — đề xuất **E4 + R3 (+R4)**; KB phát triển theo lát cắt tại `docs/KB_PARITY_PLAN.md`.
- **5 bất biến không được phá:**
  1. `pyandes/ui/**` **KHÔNG được import** `pyandes.engine` (chỉ nói qua protocol trong `core/protocol.py`).
  2. File `.clp` **chỉ chứa ký hiệu + key i18n**, **không** chứa chữ Việt/Anh hiển thị.
  3. Mọi luật sinh kết luận phải có **anti-loop guard** `(not (equation-derived (id "...")))`.
  4. Thêm chủ đề KB = **chỉ thêm file `.clp`** dưới `pyandes/kb/<subject>/…`, **không sửa engine** (OCP).
  5. Mọi key `kb.*` / `tr("...")` phải tồn tại **đồng thời** trong `vi.json` và `en.json`.
- **Sau khi sửa:** chạy `python -m pytest pyandes/tests -q`; cập nhật `docs/KB_CATALOG.md` + `docs/KB_CHANGELOG.md` nếu đụng KB; chạy `python -m pyandes.evaluate_steps` nếu đụng `engine/algebra.py`.

---

## 1. Repo này là gì

Repo gồm **2 thư mục cấp cao**:

| Thư mục | Vai trò | Được sửa? |
|---|---|---|
| `PyANDES/` | **Sản phẩm chính**: bản Python đang phát triển (code, test, tài liệu tự viết) | ✅ Có |
| `ANDES_Origin/` | **Andes gốc** để tham chiếu (`source/andes-master` Lisp/C++, `scripts/`, `references/`) | ❌ Không (chỉ đọc) |

PyANDES giữ tinh thần kiến trúc hệ chuyên gia Andes (VanLehn et al.) nhưng thay toàn bộ stack cũ
(Lisp + C++ + Dojo + MySQL) bằng Python hiện đại. Nó **mở rộng** Andes từ Vật lý sang **đa môn**
(Vật lý, Toán, Hóa) và thêm **gia sư Socratic chống lộ đáp án**.

> ⚠️ **Đừng nhầm:** "ANDES" trong repo này là **Andes Physics Tutor**. KHÔNG liên quan
> `CURENT/andes` / `docs.andes.app` (thư viện mô phỏng **hệ thống điện**). Tuyệt đối không trộn.

### Đơn đăng ký NCKH (không phải code)
`Đơn đăng ký NCKH ANDES.pdf`, `Đơn đăng ký NCKH PAKMA.pdf` ở gốc repo là tài liệu hành chính, **không** đụng tới.

### 1.1 Andes gốc — kiến trúc KB & tài liệu tham chiếu (chỉ đọc, KHÔNG sửa)

PyANDES được thiết kế bằng cách **ánh xạ** hệ chuyên gia Andes gốc. Muốn hiểu vì sao code PyANDES
được tổ chức như hiện tại, phải đọc phần này. Toàn bộ nguồn gốc nằm ở `ANDES_Origin/` — **chỉ đọc**.

#### A. Tài liệu gốc quan trọng (đọc khi cần đào sâu)
| Tài liệu | Vị trí | Nội dung |
|---|---|---|
| Cẩm nang KB Dictionary | `PyANDES/docs/reference/Andes-KnowledgeBase-Dictionary.docx` | Giải thích ngôn ngữ viết tập luật `.cl`: ký hiệu, từ khóa, sơ đồ giải phẫu 1 quy tắc, từ điển đầy đủ `defoperator`/`def-qexp`/`def-psmclass`/`def-error-class`… |
| Phân tích tập luật Andes | `PyANDES/docs/reference/phan_tich_tap_luat_Andes.docx` | Phân tích KB Andes gốc (từng tầng) + đề xuất kiến trúc/tổ chức KB cho PyANDES |
| SGG (Solution Graph Generator) | `ANDES_Origin/source/andes-master/documentation/sgg.txt` | Cách Bubble Graph/ SGG nạp, giải, in đồ thị, bộ phương trình, switch debug |
| Develop với Andes | `.../documentation/develop.md` | Lệnh Lisp: `(rkb)`, `(s kt1a)`, `(ps)`, `(pg)`, `(pe)`, `(pep N)`, `(ra)`… |
| Install / Server / Research | `.../documentation/{install,server,research}.md`, `data_structures.html` | Cài đặt, cấu hình server, nghiên cứu, cấu trúc dữ liệu |
| Mã gốc Lisp/C++ | `ANDES_Origin/source/andes-master/{KB,Knowledge,SGG,Algebra,Help,HelpStructs,web-UI,LogProcessing,…}` | Nguồn tham chiếu chính |
| Bộ đề `.prb` | `ANDES_Origin/references/problems/Andes1311/Problems/` | **Bản quyền** — chỉ đối chiếu, KHÔNG copy vào PyANDES |
| Review HTML | `.../problems/Andes1311/Review/` | Trang trợ giúp/`principles.tsv` hiển thị gốc |

#### B. KB Andes gốc — thư mục `KB/` phẳng, viết bằng Common Lisp (`.cl`)
Gốc không chia thư mục con theo chuyên đề; tách theo **vai trò chức năng**. Các tầng:

1. **Tầng nền tảng tri thức**
   - `Ontology.cl` — trung tâm: định nghĩa **~70 `def-qexp`** (biểu thức đại lượng vô hướng/vectơ), ký hiệu gốc,
     đơn vị, miền ràng buộc giá trị, mẫu câu tiếng Anh; tự chuyển đổi tên Vật lý ↔ Kỹ thuật.
     Nhóm: chuyển động tịnh tiến (vị trí, độ dời, vận tốc, gia tốc, động lượng), lực (trọng lực, phản lực,
     ma sát, căng, đàn hồi, điện/từ, hợp lực), chuyển động quay (góc, vận tốc góc, gia tốc góc, mô-men),
     hình học vectơ (thành phần trục, độ lớn, hướng/góc), đại lượng vô hướng (thời gian, quãng đường,
     công, động năng, thế năng, công suất, hệ số ma sát, độ cứng, bán kính, góc, nhiệt độ, điện tích…).
   - `Quantities.cl` — chỉ có `*quantity-list*` (HTML help): hướng dẫn người học nhập đại lượng đúng cú pháp;
     **không tham gia suy diễn**.
   - `Constants.cl` — `*phys-constants*`: `G`, `c`, `pi`, `epsilon0`, `kelec`, `hbar`… Bộ giải nhận diện là hằng,
     không coi là ẩn cần lập phương trình.

2. **Tầng điều phối suy luận**
   - `Physics-Funcs.cl` — hàm xử lý điểm/khoảng thời gian: `tintersect`, `time-pointp`, `time-intervalp`,
     `tinsidep`, `tbeforep`…
   - `principles.cl` — cây nguyên lý `*principle-tree*` (khóa `:label`, `:items`, `:psm`, `:bindings`, `:eqnformat`)
     + `*sets*`, `*set-kcs*`, `*times-scores*` phục vụ hiển thị/định dạng công thức.
   - `problem-solving.cl` — bộ khung **PSM** viết bằng `defoperator`; SGG dùng để tìm kiếm và lập hệ phương trình.

3. **Tập luật chuyên đề** (mỗi chủ đề một tệp)
   - Cơ học: `vectors.cl`, `kinematics.cl`, `dynamics.cl`, `work-energy.cl`, `momentum-impulse.cl`.
   - Chất lưu: `fluids.cl`.
   - Điện–Từ: `circuit-ontology.cl` (khai báo U, R, I — nạp **trước** `circuits.cl`), `circuits.cl`
     (Ohm, nối tiếp/song song, Kirchhoff nút/vòng, tụ), `electromagnetism.cl`.
   - Sóng/Quang: `waves.cl`, `optics.cl`.

4. **Tầng lõi `Knowledge/`** (hạ tầng dùng chung)
   - `Operators.cl` — toán tử kiểu **STRIPS** kèm gợi ý nhiều mức, index bằng hash table.
   - `qvar.cl` (Qnode), `eqn.cl` (Enode), `Solution.cl` (gom tập phương trình/đại lượng giải cho đích),
     `BubbleGraph.cl` (**SGG** — dựng/duyệt đồ thị Qnode↔Enode), `Problem.cl` (nạp `.prb`),
     `ErrorClass.cl` + `errors.cl` (lớp lỗi), `Nogood.cl`/`NewtonsNogoods.cl` (ràng buộc cấm),
     `nlg.cl` (sinh câu tiếng Anh), `all-quantities.cl` (mở rộng Ontology).

5. **Tầng chẩn đoán lỗi & ràng buộc**
   - `errors.cl` — lớp lỗi phổ biến (vẽ vectơ, đặt biến, thiếu đơn vị, sai dấu, nhầm công thức…).
   - `NewtonsNogoods.cl` — cấm ghép phương trình mâu thuẫn hoặc từ hệ trục không trực giao.

6. **Công cụ nạp/quản lý** (không chứa luật vật lý)
   - `makeprob.cl` — chạy hàng loạt, sinh `.prb`/HTML để kiểm tra.
   - `reset-KB.cl` — xoá sạch tri thức đã nạp rồi nạp lại; phải nạp **trước** mọi ontology.

#### C. Cấu trúc dữ liệu & macro cốt lõi của Andes
- **Operator**: `name`, `arguments`, `preconditions`, `effects`, `hint` (**Point / Teach / Apply / Bottom-Out**),
  `hintvars`, `description`, `variables`, `features`, `cogload`.
- **EntryTest**: `name`, `arguments`, `preconditions`, `apply`, `state`, `hint`, `order`.
- **Macro**: `defoperator`, `def-psmclass`, `def-psmgroup`, `def-qexp`, `def-error-class`, `defnogood`.
- **PSM class** (`def-psmclass`): `:complexity` (major/minor), `:english`, `:ExpFormat`, `:EqnFormat`.
  PSM **major** được coi là "principle".
- **Bubble graph**: `<Qnodes> <Enodes> <Vars> <Eqns>`; trạng thái `+given`, `+sought`, `+nogood`,
  `+answer-var`, `+parameter`, `+optimal-path`.
- **EqnSet**: `Symbol`, `ID`, `Algebra`, `Assumptions`, `Subeqns`, `Subvars`…
- **Load order trong `andes.asd`**: Physics-Funcs → makeprob → reset-KB → principles → quantities →
  constants → errors → Ontology → circuit-ontology → problem-solving → các tệp chuyên đề.

#### D. Quy trình thêm kiến thức kiểu Andes (để đối chiếu với PyANDES)
1. **Thêm tệp luật**: Andes phải đăng ký trong `AMFile.cl` + `AMFile-helpsys.cl`; khuyến nghị **mỗi chủ đề một tệp**,
   khai báo ontology gần luật dùng nó.
2. **Thêm đại lượng**: `def-qexp` với slot `:units`, `:restrictions` (positive/nonnegative), `:english`,
   `:fromWorkbench`; luật định nghĩa biến cần cả `(variable …)` + `(define-var …)`; đăng ký hiển thị ở
   `scalars.tsv` + nhóm `features.tsv`.
3. **Thêm phương trình**: `def-psmclass` (`:complexity`, `:english`, `:ExpFormat`, `:EqnFormat`); luật đề xuất với
   `(eqn-contains ?psm-id ?sought)` (dùng `any-member`); luật sinh `(eqn ?algebra ?psm-id)`; đăng ký `LEAF` trong
   `principles.tsv` (GROUP/LEAF/END_GROUP) + trang `.html` trong `Review/`.
4. **Thêm bài toán**: `defproblem` với `:statement` (có ô đáp số `[ … ]`), `:times`, `:choices`
   (bodies/branches/positions), `:graphic`, `:features`; dùng `.prb` + autolayout (khuyến nghị) thay `.fbd`.
5. **Thêm gợi ý**: gắn gợi ý nhiều mức Point/Teach/Apply/Bottom-Out.

#### E. Từ điển KB gốc — số liệu tham chiếu
Theo `Andes-KnowledgeBase-Dictionary.docx` (mục lục): **948 `defoperator`** (chia theo 11 tệp chuyên đề),
**149 `def-qexp`**, **30 `def-goalprop`**, **224 `def-psmclass`** (nguyên lý/định luật),
**119 `def-error-class`** (mẫu lỗi), **105 nhãn `:keyword`**. Các nhóm từ khóa: logic/so sánh/kiểm tra kiểu;
điều khiển/gán ô trống/lặp; xử lý danh sách/tập hợp; toán/chuỗi/ghép câu; và nhóm riêng Andes
(quy tắc, thời gian, gợi ý, bắt lỗi).

#### F. Ánh xạ Andes gốc → PyANDES (tóm tắt; chi tiết ở `docs/ANDES_MAPPING.md`)
| Andes gốc | PyANDES |
|---|---|
| `KB/*.cl` + `Knowledge/Ontology.cl` (Lisp) | `pyandes/kb/{general,physics,math,chemistry}/**.clp` + `core/schemas.py` |
| `def-qexp` (đại lượng) | Entry trong `core/catalog.py` + key i18n |
| `def-psmclass` (nguyên lý) | `principle-key` + entry catalog + `defrule` |
| `eqn-contains` operator | Điều kiện "đề xuất" trong `defrule` (có thể tách luật riêng) |
| `eqn` operator | `(assert (equation-derived …))` |
| `def-error-class` / `EntryTest` | `error_rules.clp` → `error-diagnosis` (+ `error_matching.py`) |
| `defnogood` | `(not …)` trong luật + kiểm tra trong `engine/algebra.py` |
| `scalars.tsv` / `features.tsv` / `principles.tsv` | `core/catalog.py` + menu UI |
| `defproblem` / `.prb` | `data/problems/*.json` |
| `AMFile.cl` (đăng ký tệp) | **Tự động nạp theo thư mục** (OCP) |
| `SGG/BubbleGraph` + `Algebra` C++ | `engine/inference.py` (CLIPSpy) + `engine/algebra.py` (SymPy) |
| `Help/API.cl`, `andes3.smd` JSON-RPC | `core/protocol.py` (ITutorService…) |
| `Help/IEA.cl`, `grade.cl`, `NextStepHelp.cl`, `model.cl` | `tutor/*` (BaseTutorService, Expert/Local, BKT, Socratic) |
| `web-UI/` Dojo + `fbd-tcp.exe` | `ui/` (PyQt6) |
| MySQL `LogProcessing/` | `storage/history_repo.py` (SQLite) |

#### G. Điều PyANDES **giữ tinh thần** Andes vs. **thay thế/mở rộng**
- **Giữ**: tên gọi/thuật ngữ Andes; cấu trúc Operator (name/args/preconditions/effects/hint…); EntryTest;
  các macro (`defoperator`, `def-psmclass`, `def-psmgroup`, `def-qexp`, `def-error-class`, `defnogood`);
  cây nguyên lý; định dạng bubble graph; cấu trúc Problem/`.prb` (để đối chiếu); các danh sách tĩnh
  (`*quantity-list*`, `*phys-constants*`…); ngữ nghĩa hàm thời gian; thứ tự nạp; bộ bài `.prb` mẫu.
- **Thay/mở rộng**: Lisp→Python, C++ solver→SymPy, Dojo/MySQL→PyQt6/SQLite; KB phẳng→phân tầng theo môn;
  thêm **đa môn**, **General Workbench (`SubjectProfile`)**, **đặc tả KB + 5 tiêu chí**, **gia sư Socratic
  chống lộ đáp án**, **BKT**; thêm cơ chế opt-in `scenario guard`, `symbol_map`, `multi-body`,
  `resistor-network`, matcher lỗi cấu trúc.
- **Không port**: không sao chép `.prb`/`problems/` (bản quyền); không cần `AMFile.cl` (auto-load);
  không dùng `.fbd` authormode (dùng JSON + autolayout).

#### H. Lệnh SGG gốc (khi cần đối chiếu hành vi)
Theo `documentation/develop.md` / `sgg.txt` (Lisp/SBCL, chỉ tham khảo):
- `(rkb)` — nạp/reload KB + bài tập; `(s kt1a)` — giải bài tên `kt1a`.
- `(ps)` báo cáo lời giải · `(pg)` in bubble graph · `(pgn N)` in node N · `(pgv)`/`(pge)` in chỉ mục biến/phương trình.
- `(pe)` in các bộ phương trình của lời giải · `(pep N)` in nội dung bộ N.
- `(ra)` recompile-all · `(spf)` ghi `.prb` · `(make-prbs …)` sinh loạt `.prb`/HTML.
- Debug: `*actions*`, `*debug*`, `*s-print-steps*`, `*solver-logging*` (sinh `Solver.log`).
- Cách dựng web-UI (WSL + SBCL + Dojo + MySQL) và Andes desktop 2011 nằm ở `PyANDES/README.md` §"Chạy Andes gốc".

---

### 1.2 Định hướng phát triển & lựa chọn kiến trúc (tổng hợp 2026-12-29)

**Mục tiêu dài hạn (AndesNext):** hệ gia sư STEM giải/dạy từng bước như Andes cho Vật lý + hiện đại hoá + nghiên cứu. Phân biệt hai mức:
- **Functional parity** (mục tiêu các lát cắt; đo bằng bộ test đại diện) — khả thi.
- **Structural parity** (KHÔNG đặt mục tiêu): ontology đối tượng–thời điểm–hệ trục, SGG bubble graph, 948 toán tử.
- **Không copy bộ đề `.prb`** (bản quyền — chỉ đối chiếu; đề/benchmark tự soạn).
- **Không port 1-1 `defoperator`**; **CLIPS KHÔNG phải "Lisp nâng cấp"** (CLIPS là production-rule engine; Andes KB là Common Lisp với macro `defoperator`/`def-psmclass`/`def-qexp` + operator/PSM/bubble-graph; không dịch máy móc `.cl` → `.clp`).

**Số đo hiện trạng (2026-12-29):**
- Andes gốc: `KB/` 23 file (21 `.cl`, 32.621 dòng, TB 1.553 dòng/file) + `Knowledge/` 11 `.cl` (5.439 dòng) = **34 file (32 `.cl`), 38.060 dòng**; ~948 `defoperator`, ~224 `def-psmclass`, ~119 `def-error-class`, ~149 `def-qexp`. Lớn nhất: `kinematics.cl` 4.014 dòng/150 ops/12 psmclass; `dynamics.cl` 3.284/132/3 (nguyên lý tịnh tiến Newton nằm ở `Ontology.cl` 53 psmclass); `vectors.cl` 2.617/106/18.
- PyANDES: **25 `.clp`** (2 template + 23 luật), **2.802 dòng**, **111 `defrule`**; cơ học **47 luật** phát vết (kinematics 5, dynamics 16, vectors 1, work_energy 6, momentum 5, circular 5, gravitation 4, hooke 1, rotational 4) + 4 error rules.
- Chất lượng (đo 2026-12-29): `pytest` 204 passed + 1 xfailed; `evaluate` 5/5 tiêu chí, 100/100 độ phủ; step benchmark 250 + held-out 100: FAR 0,167 → 0 (Accuracy 0,900 → 1,000).

**Các lựa chọn (phân tích đầy đủ: `PyANDES/docs/KB_PARITY_PLAN.md` + `D:\GIOI_THIEU_ANDES_VA_GOAL.md`):**
- Nghiên cứu: **R1** so sánh KB/context-aware KB; **R2** compact & generalizable KB (`R=(miền, điều kiện, đại lượng, phương trình, gợi ý)`, một nguyên lý phục vụ nhiều đích); **R3** Context-Aware Symbolic Step Verification — CASV (context constraints + symbolic + counterfactual; FAR là metric chính) — **ưu tiên 1**; **R4** structural misconception diagnosis (gộp vào R3); **R5** neuro-symbolic Socratic (để sau).
- Kiến trúc: **E1** giữ KB gốc + mở rộng trực tiếp (Lisp); **E2** chỉ adapter Lisp↔Python; **E3** tiếp tục PyANDES (Python+CLIPS+SymPy); **E4** lai — Andes Lisp/C++ làm PhysicsProvider qua service nền + Python làm mọi thứ khác + NativeProvider theo lát cắt.
- **Tổ hợp chọn: `E4 + R3 (+R4)`; R2 sau; R1 làm nền đo; R5 sau.** Dự phòng nếu không muốn Lisp dù giai đoạn đầu: `E3 + R3 (+R4)` — hạ parity xuống vật lý phổ thông/đại cương, dùng Andes làm **oracle offline**.
- Lý do: có năng lực Andes ngay mà không viết lại KB; giữ ~80–90% PyANDES hiện tại (UI/protocol/verification/benchmark/204 test — chỉ thêm lớp provider + adapter); R3 đã có bằng chứng benchmark (FAR 0); E4 cho đường thoát khỏi Lisp dần; công nghệ hiện tại đủ — ràng buộc thật là công sức chuyển ngữ nghĩa + parity test + bản quyền `.prb` + đánh giá người học.

**Nguyên tắc kiến trúc (khi triển khai E4):**
- Giao thức trung tâm `IKnowledgeProvider` (`solve`, `verify_step`, `hints`, `trace`); provider thay thế được: `AndesProvider` (Lisp+C++ service, **JSON-RPC**, chạy nền nạp KB 1 lần — **không** gọi subprocess mỗi request), `NativeProvider` (Python theo lát cắt), `Math/ChemProvider` (CLIPS/SymPy).
- Tầng kiểm chứng (SymPy + thứ nguyên + substitution-derivability) **độc lập** provider.
- **Parity gate:** mỗi lát cắt chỉ thay mặc định khi vượt bộ parity test so với AndesProvider; **oracle offline** (fixture sinh từ Andes) để CI không cần Lisp.
- Schema `SolutionGraph` chuẩn hoá phải giữ đủ ngữ nghĩa: equations, steps, alternatives (nhiều hướng giải), hints 4 mức, error-class, trace — tránh mất chi tiết khi map từ Lisp.
- Chưa có lớp provider này trong code hiện tại — mọi thay đổi theo hướng E4 phải giữ tương thích ngược và thêm dần (test xanh).

**Khoảng cách cấu trúc phải ghi nhớ (lát cắt KHÔNG tự giải quyết):** ontology đối tượng–thời điểm–khoảng thời gian–hệ trục của Andes; SGG nhiều hướng giải; 119 error-class; gợi ý 4 mức Point/Teach/Apply/Bottom-Out; nogood (`NewtonsNogoods.cl`); bộ đề ~1.311 `.prb` (bản quyền). PyANDES hiện: ký hiệu phẳng, forward-chaining + SymPy một hệ, 10 error rules, hint 3 mức, thiếu chaining nhiều bước và đổi đích. **Không claim "bằng Andes" nếu không có parity test + số đo.**

**Quy ước làm KB theo lát cắt:**
- Kế hoạch/DoD/6 lát cắt: **`PyANDES/docs/KB_PARITY_PLAN.md`**. Mỗi lát cắt: inventory `def-psmclass`→công thức → luật theo nguyên lý → **đổi đích bất kỳ** (dùng `(or …)` trong LHS; SymPy đã giải cho mọi biến) → i18n VI+EN → catalog → ca coverage + test → `pytest` + `evaluate` → cập nhật `KB_CATALOG`/`KB_CHANGELOG` → ghi rõ gap còn lại.
- Lát cắt 1 = **Động học 1D** (mọi đích `{v0,v,a,t,s}`, `s=v·t`, vận tốc trung bình, tương đối, động học góc — chi tiết §5 của `KB_PARITY_PLAN.md`); sau đó vectơ → động lực → năng lượng → động lượng → điện–từ/sóng/quang/chất lưu.
- **Chaining** (biến suy diễn dùng làm đầu vào luật khác) và **nogood/kiểm tra nhất quán** là việc lõi cần làm sớm khi triển khai E4/native; engine hiện chủ yếu khớp `(given …)`.

**Nghiên cứu (khuyến nghị từ bản chat tham khảo):**
- Không lấy việc Lisp→Python làm đóng góp khoa học chính; không đầu tư nhiều UI trước khi xong phương pháp/đánh giá; làm baseline trước rồi mới đề xuất phương pháp (đã có benchmark 250 + held-out 100).
- R3 CASV cần: benchmark độc lập/lớn hơn (thêm Toán/Hóa), baseline (pattern matching, SymPy-only, STACK-like), ablation từng thành phần, counterfactual module; FAR là metric chính. Tránh overclaim "giảm 97,1% tri thức" (chỉ đo module kinematics).
- Paper phải nêu giới hạn: benchmark tự soạn, ngưỡng làm tròn heuristic, chưa có user study.

---

## 2. Cấu trúc thư mục

```text
D:\ANDES\
├── AGENTS.md                 # file này
├── .gitignore                # ignore references/, source/ (trừ ANDES_Origin/source), data runtime, pyc…
├── PyANDES\
│   ├── README.md             # tổng quan đầy đủ + hướng dẫn chạy Andes gốc
│   ├── requirements.txt      # PyQt6, clipspy, sympy, pytest
│   ├── docs\                 # tài liệu chính thức (xem §11) + docs/reference/*.docx (Andes gốc)
│   ├── pyandes\
│   │   ├── main.py           # entry point GUI
│   │   ├── evaluate.py       # CLI đánh giá KB
│   │   ├── evaluate_steps.py # CLI đánh giá benchmark kiểm chứng bước giải (step verification)
│   │   ├── core\             # contracts: protocol, schemas, units, i18n, catalog, subject_profile, errors
│   │   ├── engine\           # inference (CLIPSpy), solution_graph, algebra (SymPy), error_matching, evaluation, coverage_cases
│   │   ├── kb\               # cơ sở tri thức CLIPS, phân tầng theo môn (xem §5)
│   │   ├── tutor\            # base/service/expert_service, bkt, socratic
│   │   ├── storage\          # problem_repo, history_repo (SQLite), settings_repo, workspace_repo
│   │   ├── ui\               # PyQt6: main_window, canvas/, panels, dialogs/, commands, zoom_bar, theme, icons, i18n Qt
│   │   ├── data\             # problems/*.json, benchmark/*.json, i18n/{vi,en}.json, scenarios.json, (runtime: settings.json, workspaces/, history.db)
│   │   └── tests\            # 204 passed + 1 xfailed
│   └── .pytest_cache\        # ignore
└── ANDES_Origin\             # Andes gốc — chỉ đọc
    ├── source\{andes-master, AndysComet-master}
    ├── scripts\              # start_server.lisp, serve_andes.py…
    └── references\           # papers, installer, problems (bản quyền — KHÔNG public)
```

---

## 3. Quick start / lệnh thường dùng

```powershell
cd D:\ANDES\PyANDES
pip install -r requirements.txt

python -m pyandes.main                 # mở app GUI (PyQt6 Fusion)
python -m pytest pyandes/tests -q      # 204 passed + 1 xfailed
python -m pyandes.evaluate             # in báo cáo 5 tiêu chí KB
python -m pyandes.evaluate --write     # ghi docs/KB_EVALUATION.md
python -m pyandes.evaluate --held-out  # đo bộ held-out (tổng quát hoá)
python -m pyandes.evaluate_steps       # benchmark kiểm chứng bước giải (250 mẫu)
python -m pyandes.evaluate_steps --write  # ghi docs/STEP_VERIFICATION_REPORT.md
python -m pyandes.evaluate_steps --benchmark pyandes/data/benchmark/steps_mechanics_heldout.json --write --out docs/STEP_VERIFICATION_HELDOUT.md
```

- Python **3.12.0**. Deps: `PyQt6>=6.5.0`, `clipspy>=1.0.0`, `sympy>=1.12.0`, `pytest>=7.0.0`.
- Test chạy **headless**: `tests/conftest.py` đặt `QT_QPA_PLATFORM=offscreen` và giữ 1 `QApplication` cho cả session.
- Package name giữ **chữ thường** `pyandes` để import ổn định.
- Benchmark bước giải: `pyandes/data/benchmark/steps_mechanics.json` (25 bài × 10 biểu thức = 250 mẫu) + `steps_mechanics_heldout.json` (10 dạng bài mới × 10 = 100 mẫu).

---

## 4. Kiến trúc & luồng dữ liệu

```text
UI (PyQt6)  ──►  core/protocol.py (ITutorService, IInspectableTutor, IConversationalTutor)
   │                      ▲
   │              tutor/  (BaseTutorService → LocalTutorService | ExpertTutorService)
   │                      │        ├─ bkt.py (StudentModel)
   │                      │        └─ socratic.py (RuleBasedSocraticAdvisor + AntiSpoilerGuard)
   │                      ▼
   │              engine/ (ClipsInferenceEngine → SolutionGraph)
   │                      ├─ kb/**.clp (CLIPSpy forward chaining)
   │                      ├─ algebra.py (SymPy, hardened)
   │                      ├─ units.py (thứ nguyên SI 5 chiều)
   │                      └─ error_matching.py (khớp lỗi cấu trúc)
   └────────────► storage/ (problem_repo JSON · history_repo SQLite · settings_repo · workspace_repo)
```

- **Wiring production** (`main.py:28`): `QApplication` → `SettingsRepository` → `ProblemRepository` → `HistoryRepository`
  → **`ExpertTutorService`** (KHÔNG phải `LocalTutorService`) → `MainWindow`.
- **Luồng giải 1 bài:** `open_problem(id)` → `ClipsInferenceEngine.solve(problem)`:
  1. Load KB `general/**` + `kb/<subject>/**` (cache theo **mtime**).
  2. Assert facts (`problem-scenario`, `given`, `goal`, scenario defaults, `problem.facts`).
  3. `env.run()` (Rete) → sinh `equation-derived` / `vector-goal` / `trace-step` / `error-diagnosis`.
  4. SymPy giải hệ phương trình → `SolutionGraph` (có `symbolic_solutions`, `derived_answer`).
  5. `_displayize_graph` đổi ký hiệu canonical → ký hiệu hiển thị (nếu có `symbol_map`).
- **Layering (DIP):** `core/` không phụ thuộc Qt/CLIPSpy; `ui/` chỉ nói qua protocol, **không** import engine.
- **Chấm bài:** mặc định **Thủ công** (bấm Kiểm tra) hoặc **Tức thời** (chọn trong Cài đặt). Chống chấm trùng bằng
  `WorkspaceSnapshot.fingerprint()` + ngôn ngữ hiện tại.

---

## 5. Cơ sở tri thức (KB) — phần quan trọng nhất khi sửa

### 5.1 Tổ chức 2 tầng + thứ tự nạp
```text
pyandes/kb/
├── general/                 # LUÔN nạp: templates.clp (fact chung) + general_rules.clp
├── physics/
│   ├── physics_templates.clp
│   ├── mechanics/{vectors,kinematics,dynamics,work_energy,momentum_impulse,
│   │              circular_motion,gravitation,hooke,rotational,error_rules}.clp
│   ├── fluids/{fluids,error_rules}.clp
│   ├── electricity/{circuits,electrostatics,magnetism,error_rules}.clp
│   ├── waves/{waves,error_rules}.clp
│   └── optics/{optics,error_rules}.clp
├── math/geometry_algebra.clp
└── chemistry/stoichiometry.clp
```
- Engine nạp: `general/**/*template*.clp` → `general/**/*.clp` → `kb/<subject>/**/*template*.clp` → `kb/<subject>/**/*.clp`.
- Quét **đệ quy** (`rglob`), sort theo đường dẫn, **template luôn trước rule**. Subject lấy từ `problem.subject` (mặc định `physics`).
- **Thêm chủ đề mới = thêm `.clp` đúng thư mục môn → không sửa Python** (OCP). Trừ khi cần fact mới, khi đó thêm vào `*templates.clp`.

### 5.2 Biểu diễn luật
- `deftemplate` khai báo fact. Các fact chuẩn: `problem-scenario`, `given`, `goal`, `equation-derived`,
  `vector-goal`, `trace-step`, `error-diagnosis`, `multi-body`, `force-on-body`, `solved-body`,
  `resistor-network`, `solved-network`.
- `equation-derived` slots: `id` (duy nhất, chống trùng), `principle-key` (i18n), `expr` (chuỗi biểu thức cho SymPy),
  `rule`, `deps` (multislot biến phụ thuộc), `hint-key` (gốc 3 mức `.1/.2/.3`), `hint-params`.
- **Mỗi `defrule` sinh kết luận BẮT BUỘC có** `(not (equation-derived (id "...")))` (hoặc tương đương cho vector)
  để **idempotent** — mỗi node chỉ sinh 1 lần, suy diễn dừng.
- Không hardcode đáp số trong luật. Không đặt văn bản hiển thị trong `.clp`.

Ví dụ khung `defrule` (rút gọn):
```clips
(defrule r-example
   (problem-scenario (subject physics) (kind horizontal-pull))
   (given (symbol "F")) (given (symbol "m")) (goal (symbol "a"))
   (not (equation-derived (id "mech_newton2_h")))
   =>
   (assert (equation-derived (id "mech_newton2_h")
              (principle-key "kb.p.newton2") (expr "a = F / m")
              (rule "r-example") (deps "a" "F" "m")
              (hint-key "kb.hint.newton2")))
   (assert (trace-step (rule "r-example") (principle-key "kb.p.newton2")
              (detail-key "kb.trace.eq_derived") (detail-params "eq=a = F / m"))))
```

### 5.3 Scenario guard (phạm vi hoá theo ngữ cảnh — chống "bắn nhầm")
- **Luật công thức chuyên biệt** (Atwood, va chạm đàn hồi/không đàn hồi, rơi tự do, nút Kirchhoff…)
  **phải** có `(problem-scenario (kind …))`; bài/coverage case phải khai báo đúng `scenario`.
- **Định luật phổ quát** (Newton, p=mv, W=F·s, K=½mv², U=IR, P=UI, kinematics…) **không** guard
  để vẫn giải được theo ký hiệu.
- Test chống bắn nhầm: `tests/test_kb_guards.py`.

### 5.4 Cơ chế nâng cao (opt-in, không phá hành vi cũ)
- **`symbol_map`** (`ProblemData.symbol_map`, canonical → display): engine assert `given/goal` theo ký hiệu canonical,
  `SolutionGraph` hiển thị lại ký hiệu của đề (vd `F_net`, `a_net`). Map rỗng = hành vi cũ.
- **Đa vật (`multi-body`)**: khai báo `(multi-body)` + `(body …)` + `(force-on-body …)`; luật `*-multi` sinh id theo vật
  (`weight_b1`, `newton2_x_b1`…); luật đơn vật cũ bị tắt bằng `(not (multi-body))`. Biến có chữ số cuối (`a1`, `P1`)
  được coi là **ký hiệu nguyên tử** (không phải `P*2`).
- **Mạng N điện trở**: `(resistor-network (kind series|parallel) (name …) (sum "…"))` (tác giả tự cung cấp chuỗi tổng)
  → `r-series/parallel-network-equivalent`, `r-network-current`. Không đụng mạch 2 điện trở cũ.
- **Matcher lỗi cấu trúc** (`engine/error_matching.py::pattern_matches`): khớp `needle` qua biểu thức con SymPy
  (`lhs`, `rhs`, `lhs−rhs`) trước, fallback substring — tránh dương tính giả tiền tố (`p=m` không khớp `p=m*g`).

### 5.5 Phân loại lỗi (6 nhóm, trong các `error_rules.clp`)
1. Sai dấu `+`/`−` · 2. Nhầm công thức nối tiếp ↔ song song · 3. Nhầm `sin` ↔ `cos` ·
4. Sai hướng/đại lượng · 5. Nhầm khối lượng ↔ trọng lượng · 6. `N = P` khi ở mặt phẳng nghiêng.

### 5.6 Checklist thêm/bảo trì một tập luật (bắt buộc)
- [ ] File đúng thư mục môn/chuyên đề; nạp không lỗi.
- [ ] Mọi luật sinh kết luận có anti-loop guard.
- [ ] Luật chuyên biệt có `(problem-scenario (kind …))`; bài/coverage khai báo đúng `scenario`.
- [ ] `id` / `principle-key` / `rule` **duy nhất**.
- [ ] Có đủ key i18n cho **tên nguyên lý**, **gợi ý 3 mức** (`<hint-key>.1/.2/.3`), **trace** — trong **cả** `vi.json` & `en.json`.
- [ ] Có ≥ 1 test phủ luật mới (thường qua `engine/coverage_cases.py`).
- [ ] Chạy toàn bộ test, không hồi quy.
- [ ] Cập nhật `docs/KB_CATALOG.md` và `docs/KB_CHANGELOG.md`.

---

## 6. Định dạng dữ liệu

### 6.1 Bài tập `pyandes/data/problems/*.json` (15 bài mẫu)
`ProblemData` (`core/schemas.py`). Các key (dấu `?` = tuỳ chọn):

| Key | Kiểu | Ghi chú |
|---|---|---|
| `id` | str | regex `^[a-zA-Z0-9_-]{2,40}$` (bắt buộc) |
| `subject` | str? | `physics` (mặc định) \| `math` \| `chemistry` \| `general` |
| `title`, `statement` | str | bắt buộc |
| `topic`?, `difficulty`? | str | mặc định `Mechanics` / `Basic` |
| `intro`? | str | |
| `givens`? | list | `{name, value, unit, description}` |
| `target` | str | ký hiệu đích (bắt buộc) |
| `unit`? | str | đơn vị đích |
| `answer` | float | đáp số (bắt buộc) |
| `tolerance`? | float | mặc định `0.05` |
| `steps`? | list | `{key, title, hints:[...]}` (3 mức gợi ý) |
| `vector_specs`? | list | `{label, direction, angle_deg?, angle_tolerance?, quantity_kind?, min_mag?, optional?}` |
| `equation_patterns`? | list[str] | mẫu phương trình chấp nhận |
| `equation_required_tokens`? | list[str] | fallback theo token |
| `buggy_rules`? | list | `{key, step_key, kind: answer_near\|eq_contains\|vector_direction, message, params}` |
| `scenario`? | str | kind của CLIPS scenario |
| `facts`? | list[str] | chuỗi fact CLIPS thô, vd `(body (name "block") (mass-var "m"))` |
| `symbol_map`? | object | `{canonical: display}` |
| `i18n`? | object | `{ "en": { title, statement, givens:{}, steps:{}, buggy_rules:{} } }` |

### 6.2 `pyandes/data/scenarios.json`
```json
{ "defaults": { "<subject>": [ {"when_given": "<sym>", "fact": "<CLIPS fact>"} ] },
  "scenarios": { "<subject>": { "<kind>": [ {"fact": "<CLIPS fact>"} ] } } }
```
- **Scope theo môn** (`scenarios.<subject>.<kind>`) — fact không rò rỉ giữa môn. Placeholder `{fric}` (yes/no theo có `mu`), `{direction}`.
- Bài có `facts` riêng thì **bỏ qua** registry.

### 6.3 i18n `pyandes/data/i18n/{vi,en}.json`
- Object phẳng `{ "key": "text" }`, **685 key mỗi file**, **bộ key khớp tuyệt đối** (test bắt buộc).
- Namespace: `alg.*`, `app.*`, `btn.*`, `canvas.*`, `dlg.*`, `error.*`, `kb.p.*`, `kb.hint.<ten>.<level>`, `kb.trace.*`,
  `kb.err.*`, `menu.*`, `panel.*`, `qty.*`, `settings.*`, `socratic.*`, `status.*`, `subject.*`, `tool.*`, `tutor.*`, `unit.*`, `zoom.*`.
- Fallback tra cứu: ngôn ngữ hiện tại → `vi` → `en` → key.

### 6.4 Dữ liệu runtime (KHÔNG commit, tự sinh)
`data/settings.json`, `data/workspaces/<id>.json`, `data/history.db`, `data/pyandes_errors.log` — đều bị `.gitignore`.

---

## 7. Bản đồ module (file → vai trò)

| File / package | Vai trò | API chính |
|---|---|---|
| `main.py` | Launch GUI, wiring `ExpertTutorService` | `main()` |
| `evaluate.py` | CLI đánh giá KB | `main(argv)`; `--write`, `--out` |
| `core/protocol.py` | Hợp đồng UI↔Tutor (DIP/ISP) | `ITutorService`, `IInspectableTutor`, `IConversationalTutor`, `TutorResponse`, `HintResponse`, `DialogueResponse` |
| `core/schemas.py` | Model bài tập + entry workspace | `ProblemData`, `GivenData`, `VectorSpec`, `BuggyRuleSpec`, `WorkspaceSnapshot`, `EntryStatus`, `CheckMode`, `QuantityKind` |
| `core/units.py` | Thứ nguyên SI `[M,L,T,I,N]`, quy đổi đơn vị | `Dimension`, `UnitSpec`, `parse_unit`, `parse_quantity_answer`, `check_equation_dimensions` |
| `core/subject_profile.py` | Hồ sơ UI theo môn (OCP) | `SubjectProfile`, `register_subject_profile`, `get_subject_profile`, `available_subjects` |
| `core/i18n.py` | i18n hot-switch | `I18nManager`, `i18n`, `tr()` |
| `core/catalog.py` | Bảng tra cứu nguyên lý/đại lượng/đơn vị/hằng số theo môn | `rows_for(section, lang)` |
| `core/principle_tree.py` | Cây nguyên lý 2 cấp (nhóm cha → `principle-key`) + tổng hợp BKT | `PRINCIPLE_TREE`, `group_of`, `aggregate_group`, `display_rows` |
| `core/errors.py` | Exception + log lỗi | `PyAndesError`, `record_exception` |
| `engine/inference.py` | **Nạp KB + chạy CLIPSpy** | `ClipsInferenceEngine.solve(problem)`, `.rule_files(subject)`, `_order_clp_files`, scenario cache mtime |
| `engine/solution_graph.py` | Đồ thị lời giải | `SolutionGraph`, `VectorNode`, `EquationNode`, `TraceEntry`, `ErrorRuleNode`, `has_inferred_solution` |
| `engine/algebra.py` | SymPy: kiểm tra tương đương, giải hệ, chẩn đoán lỗi, **chặn DoS** | `check_student_equation`, `solve_equation_system`, `parse_equation`, `preprocess_expression` |
| `engine/error_matching.py` | Khớp lỗi cấu trúc | `pattern_matches(student_eq, needle)` |
| `engine/evaluation.py` | Chấm 5 tiêu chí KB | `KnowledgeBaseEvaluator.evaluate`, `EvaluationReport` |
| `engine/coverage_cases.py` | Corpus test dùng chung cho golden + coverage | `CASES`, `CASE_SCENARIOS`, `coverage_problems()`, `make_problem()` |
| `tutor/base.py` | Template Method dùng chung + gợi ý 3 mức + chống trùng | `BaseTutorService` |
| `tutor/service.py` | Gia sư theo pattern JSON (không CLIPSpy) | `LocalTutorService` |
| `tutor/expert_service.py` | Gia sư CLIPSpy+SymPy (production) | `ExpertTutorService` |
| `tutor/bkt.py` | Mô hình người học BKT 4 tham số | `BKTParams`, `BayesianKnowledgeTracing`, `StudentModel` |
| `tutor/socratic.py` | Đối thoại Socratic + chống lộ đáp án | `RuleBasedSocraticAdvisor`, `AntiSpoilerGuard`, `DialogueContext.to_safe_ai_payload()` |
| `storage/problem_repo.py` | Nạp/validate/lưu bài JSON | `ProblemRepository`, `validate_problem_dict` |
| `storage/history_repo.py` | Lịch sử SQLite | `HistoryRepository` (bảng `session_history`) |
| `storage/settings_repo.py` | Lưu `settings.json` | `SettingsRepository` (dùng `AppOptions` ở `core/options.py`) |
| `storage/workspace_repo.py` | Bản vẽ canvas theo bài | `WorkspaceRepository` |
| `ui/main_window.py` | Workbench thích nghi theo `SubjectProfile` | `MainWindow` (`_load_problem`, `_check_all`, `_request_hint`, `_open_kb_trace`, `retranslate_ui`) |
| `ui/panels.py` | Cột phải: Equation/Variable/Skill/Tutor | `EquationPanel`, `VariablePanel`, `SkillPanel`, `TutorPanel` |
| `ui/canvas/` | Bảng vẽ FBD + serialize | `CanvasView`, `CanvasScene`, `VectorItem`, `AxesItem`, `Tool` |
| `ui/dialogs/` | 9 hộp thoại (SRP) | `OptionsDialog`, `CatalogDialog`, `ProblemBrowserDialog`, `ProblemAuthorDialog`, `HistoryDialog`, `ExpertTraceDialog`, `HelpViewerDialog`, … |

**Không có package `kb-loading` riêng** — việc nạp nằm trong `engine/inference.py`.

---

## 8. Quy ước, bất biến & bẫy đã biết

1. **UI không import engine.** Test `tests/test_architecture.py` quét `pyandes/ui/**` chặn `import pyandes.engine`.
   `ExpertTraceDialog` nhận `IInspectableTutor`, không đụng engine.
2. **`.clp` thuần tiếng Anh** — test quét ký tự Việt; `evaluation.py::_check_language` cũng chặn.
3. **i18n parity:** mọi key `kb.*` trong `.clp` và mọi `tr("...")` literal trong code phải có trong **cả** `vi.json` + `en.json`
   (test AST tĩnh + test parity). Hint key kiểm tra dạng `<key>.1`.
4. **Anti-loop:** mỗi luật sinh kết luận phải có `(not …)` guard; nếu không → node trùng / suy diễn không dừng.
5. **Chặn DoS đại số:** `_MAX_EXPR_LEN = 240`, cấm token nguy hiểm (`__`, `;`, ngoặc, quote, `import/eval/exec/lambda/open`…),
   cấm số mũ khổng lồ; bắt `Exception/RecursionError/MemoryError`. Đơn vị từ chối `nan`/`inf`.
6. **Fact CLIPS hỏng không được làm sập:** lỗi assert được gom thành warning + trace `fact-validator`.
7. **Chống chấm trùng:** fingerprint = `(ngôn ngữ hiện tại, snapshot.fingerprint())`; đổi ngôn ngữ làm mới fingerprint.
8. **Cô lập môn:** luật dưới `kb/<subject>/`; `general/` dùng chung; scenario scope theo môn; `available_subjects()` **loại** `general`
   (chỉ là hồ sơ dự phòng cho "Tất cả môn").
9. **`SubjectProfile` là điểm mở rộng OCP:** thêm môn bằng `register_subject_profile` / `_PROFILES`, không sửa `MainWindow`.
10. **Lưu trạng thái UI chỉ khi có `settings_repo`** (`_persist_state = settings_repo is not None`) — để test không ghi đè `settings.json` thật.
11. **`symbol_map` chỉ để hiển thị, opt-in**; map rỗng = hành vi cũ.
12. **Đơn vị đáp số:** số trần dùng đơn vị của đề; có đơn vị thì quy đổi thứ nguyên; sai thứ nguyên → `unit_mismatch`.
13. **BKT:** tham số phải `0 < p < 1`; gợi ý là bằng chứng yếu (không áp bước học).
14. **AntiSpoilerGuard:** chỉ che đáp án cuối/derived khi chưa giải; `to_safe_ai_payload()` **không bao giờ** chứa `answer`/`derived_answer`.
15. **`ProblemRepository.get`:** id lạ **ném `KeyError`** (đã bỏ fallback trả bài đầu — đóng nợ M0, 2026-12-15).
16. **Layering:** `AppOptions` nay ở `core/options.py`; `ui/options.py` chỉ re-export (đã sửa phụ thuộc ngược storage→ui — đóng nợ M0, 2026-12-15).
17. **`solve()` không cache hệ SymPy** → mỗi lần gợi ý/chấm có thể giải lại; tối ưu nếu cần nhưng giữ đúng hành vi.
18. **`schema_version` chỉ ghi, không validate** khi nạp.
19. **Test hygiene:** đã gỡ test trùng tên và sửa call `MainWindow(...)` sai tham số trong
    `tests/test_socratic_and_hardening.py` (đóng nợ M0, 2026-12-15).
20. **Không commit** `__pycache__/`, `*.pyc`, `.pytest_cache/`, `data/settings.json`, `data/workspaces/`, `data/*.db`, `*.log`.
21. **KB parity theo lát cắt:** mọi thay đổi KB phải theo `docs/KB_PARITY_PLAN.md` (DoD 8 điểm); ưu tiên luật **đổi-đích-bất-kỳ** (`(or …)` ở LHS); không port 1-1 `defoperator`; không coi CLIPS là "Lisp nâng cấp".
22. **Không copy `.prb`** (bản quyền): chỉ đối chiếu/đo nội bộ với file người dùng tự cung cấp; đề mẫu/benchmark phải tự soạn. Ghi rõ gap khi chưa đạt functional parity — không claim "bằng Andes" khi chưa có parity test + số đo.
23. **Provider boundary (định hướng E4):** khi thêm engine/provider mới (Andes Lisp, native, Toán/Hóa) phải đi qua `IKnowledgeProvider` / `core/protocol.py`, không nhét logic provider vào UI; **không** gọi subprocess mỗi request (service nền nạp KB 1 lần); parity gate trước khi đổi mặc định; `ANDES_Origin/` chỉ dùng làm provider/oracle, không sửa.
24. **Bằng chứng bước giải:** nếu đụng `engine/algebra.py`, chạy `python -m pyandes.evaluate_steps` và `--benchmark pyandes/data/benchmark/steps_mechanics_heldout.json` — FAR/FRR không được xấu đi (baseline 250 mẫu: Accuracy 0,900/FAR 0,167 trước sửa → 1,000/FAR 0 sau sửa; held-out 100/100).

---

## 9. Kiểm thử

- **204 passed + 1 xfailed** (2026-12-29), chạy headless: `python -m pytest pyandes/tests -q` (~3 phút do test benchmark/held-out).
- Nhóm test tiêu biểu:
  - `test_architecture.py` — rào chắn SOLID/DIP + AST (UI↔engine, i18n key, `.clp` tiếng Anh).
  - `test_expert_engine.py` — CLIPSpy+SymPy giải fma/incline/vec1ay/newton_friction, chẩn đoán lỗi.
  - `test_*_kb_*` — `test_kb_quality`, `test_kb_guards`, `test_kb_error_taxonomy`, `test_kb_symbol_map`,
    `test_kb_network`, `test_kb_evaluation`, `test_multi_body`, `test_multi_body_ext`.
  - `test_physics_extended_rules.py` — golden tham số hoá trên `coverage_cases.CASES` (84 ca).
  - `test_step_verification_baseline.py` — cấu trúc/nhãn benchmark 250 + held-out 100, công thức metrics, chặn công thức sai trùng đáp số, chấp nhận thay số hợp lệ, đánh giá tổng quát hoá.
  - `test_units.py`, `test_bkt.py`, `test_socratic_and_hardening.py`, `test_subject_isolation.py`.
  - `test_ui_workbench.py`, `test_ui_improvements.py`, `test_tutor_and_storage.py`, `test_problems_golden.py`.
- `tests/conftest.py`: `QT_QPA_PLATFORM=offscreen`, fixture `qapp` dùng chung.
- **1 xfail còn lại** là OPEN-02 có chủ đích trong `test_audit_regression.py` (`2*a = 10`, `a - 5 = 0` — biến thể đáp số trần vẫn được chấp nhận; ngoài phạm vi step benchmark).

---

## 10. Trạng thái hiện tại (đo mới nhất, 2026-12-29)

- **204 passed + 1 xfailed** (`python -m pytest pyandes/tests -q`).
- **15 bài mẫu** (`data/problems/*.json`), **84 ca coverage** (`engine/coverage_cases.py`).
- **23 file luật** (25 `.clp` gồm 2 template), **111 luật khai báo** (100 phát vết + 10 chẩn đoán lỗi), **2.802 dòng**, **độ phủ 100/100** trên bộ đề + coverage.
- **5/5 tiêu chí chất lượng KB đạt 100%** (`python -m pyandes.evaluate`).
- **Held-out (M1): 20/20 = 100%** (ngưỡng 90%) — `python -m pyandes.evaluate --held-out`; báo cáo `docs/KB_HELDOUT.md`.
- **Kiểm chứng bước giải (2026-12-29):** `evaluate_steps.py` + benchmark `data/benchmark/steps_mechanics.json` (25 bài × 10 = 250 mẫu, 9 loại) + `steps_mechanics_heldout.json` (10 dạng bài mới × 10 = 100 mẫu). Baseline trước sửa: Accuracy 0,900 / FAR 0,167 (25/150, toàn bộ ở loại `coincidence`); sau sửa `engine/algebra.py` (`_is_derivable_numeric_substitution` + chặn gán đáp số trần): Accuracy 1,000 / FAR 0 / FRR 0; held-out 100/100. Báo cáo `docs/STEP_VERIFICATION_REPORT.md`, `docs/STEP_VERIFICATION_HELDOUT.md`; chi tiết lỗi ở `docs/ERROR_LOG.md` (ERR-10).
- **Kế hoạch lát cắt KB:** `docs/KB_PARITY_PLAN.md` (DoD, lộ trình 6 lát cắt cơ học→điện–từ, chi tiết lát cắt 1 động học 1D).
- **Cây nguyên lý 2 cấp (M2):** `core/principle_tree.py` (14 nhóm, 85 nguyên lý) + BKT theo nguyên lý cha trong tab Kỹ năng.
- **UX polish (M3):** badge trạng thái phương trình (✓ xanh / ✗ đỏ / ? xám, có viền), viền thẻ chấm bài đúng/sai, timer có icon ⏱ + tooltip, nút zoom `1:1`, nhãn `+ Phương trình`; **chat bubble Gia sư/Bạn**, **empty-state canvas**, **thanh tiến độ** (phương trình đã kiểm tra · vectơ đã vẽ).
- **Theo review UI:** top bar gọn (mã bài thay tiêu đề dài, tooltip đầy đủ), placeholder trung tính (không lộ đáp án), empty-hint theo môn (vectơ vs. vẽ nháp), mặc định **2 dòng** phương trình, toạ độ chỉ hiện khi có hệ trục/đang vẽ.
- **Hướng dẫn nhanh (menu Trợ giúp → Hướng dẫn nhanh):** `QuickTourDialog` dẫn 6 bước giải bài (giảm rào cản tiếp cận).
- **Port từ `tien_dev`:** algebra nhận phương trình đã thay số, matcher lỗi `Mul` chính xác, `symbol_map` single-pass, Socratic/theme (dark mode)/canvas fixes; thêm `docs/ERROR_LOG.md` + `test_audit_regression.py` (1 xfail có chủ đích).
- Git: nhánh `main`; commit `03f3188` (step verification benchmark + fix algebra) đã push `origin/main`; các thay đổi M0/M1 trước đó đã commit sạch (không tự ý commit thêm). Phần docs/KB_PARITY_PLAN hiện có thể chưa commit.
- ⚠️ **Số liệu trong tài liệu cũ có thể lệch** (vd README/`KNOWLEDGE_BASE_SPEC` từng ghi 91/91, 140, 177 test;
  `KB_CATALOG` ghi 106 luật). **Nguồn chuẩn = chạy `python -m pyandes.evaluate` + `pytest`**, không tin số trong doc cũ.

---

## 11. Tài liệu chi tiết (đọc khi cần đào sâu)

> Đây là **chỉ mục đầy đủ** các tài liệu của repo. AGENTS.md **tóm tắt phần cốt lõi** (xem §1.1, §5, §8),
> **không sao chép nguyên văn** toàn bộ (Dictionary 5.300+ dòng, PDF, .doc nhị phân). Khi cần chi tiết,
> mở đúng file gốc ở bảng dưới.

| File | Nội dung |
|---|---|
| `PyANDES/README.md` | Tổng quan đầy đủ, tính năng, chạy Andes gốc (WSL/Lisp), troubleshooting |
| `docs/ANDES_MAPPING.md` | Bảng ánh xạ chi tiết Andes gốc → PyANDES (từng file/lớp) |
| `docs/KNOWLEDGE_BASE_SPEC.md` | Đặc tả chính thức KB, hợp đồng I/O, 5 tiêu chí, kiến trúc Neuro-Symbolic + AI |
| `docs/RULE_AUTHORING_GUIDE.md` | Quy trình 5 bước thêm kiến thức, quy ước, checklist, registry scenario, quality gates |
| `docs/KB_CATALOG.md` | Danh mục từng file luật (rule id → Andes source) |
| `docs/KB_EVALUATION.md` | Báo cáo 5 tiêu chí + độ phủ (tự sinh) |
| `docs/KB_HELDOUT.md` | Báo cáo kỳ thi held-out 20 bài (tự sinh bởi `--held-out --write`) |
| `docs/STEP_VERIFICATION_REPORT.md` | Báo cáo benchmark kiểm chứng bước giải 250 mẫu (tự sinh bởi `python -m pyandes.evaluate_steps --write`) |
| `docs/STEP_VERIFICATION_HELDOUT.md` | Báo cáo held-out 100 mẫu (10 dạng bài mới, tự sinh bởi `evaluate_steps --benchmark ... --write --out ...`) |
| `docs/KB_PARITY_PLAN.md` | Kế hoạch lát cắt KB: DoD 8 điểm, lộ trình 6 lát cắt, chi tiết lát cắt 1 (động học 1D), số đo Andes gốc ↔ PyANDES (2026-12-29) |
| `docs/ERROR_LOG.md` | Nhật ký lỗi/audit (port từ `tien_dev`, 2026-12-16) |
| `docs/KB_CHANGELOG.md` | Nhật ký thay đổi KB theo ngày |
| `docs/GLOSSARY.md` | Thuật ngữ VI/EN + fact CLIPS chuẩn |
| `docs/reference/Andes-KnowledgeBase-Dictionary.docx` | **Tài liệu Andes gốc**: cẩm nang ngôn ngữ viết luật `.cl`, giải phẫu 1 quy tắc, từ điển 948 `defoperator` / 149 `def-qexp` / 224 `def-psmclass` / 119 `def-error-class` / 105 nhãn `:keyword` |
| `docs/reference/phan_tich_tap_luat_Andes.docx` | **Tài liệu Andes gốc**: phân tích KB theo 6 tầng, cấu trúc Operator/EntryTest/macro, quy trình thêm kiến thức, tiêu chí đánh giá 3 tầng, đề xuất kiến trúc PyANDES |
| `ANDES_Origin/source/andes-master/README.md` | Điểm vào tài liệu Andes gốc |
| `ANDES_Origin/source/andes-master/documentation/` | `sgg.txt` (Bubble Graph/SGG), `develop.md` (lệnh Lisp), `install.md`, `server.md`, `research.md`, `data_structures.html`, `Adding new knowledge to Andes.doc`, `Creating problem files for the Andes Workbench.doc`, `AndesScriptUserManual1.html` (script automation), `arch.jpg`/`architecture.fig` (sơ đồ kiến trúc), `vec1ay-screenshot.png` |
| `PyANDES/GioiThieu_Andes.docx` | Tài liệu giới thiệu Andes (bản dịch/tóm tắt tiếng Việt) |
| `ANDES_Origin/references/docs/` | Tài liệu thiết kế Andes3 + AndysComet: `Andes3_Proposal_Narrative_VanLehn_vanDeSande.pdf`, `Andes3_Stage1_specification-v2.doc`, `Andes3_UseCases_ASUUC01v1_0.doc`, `Andes3_ToolbarElementUseCases.doc`, `Andes3_HelpWindowMockUps.pdf`, `Andes3_Zoom-Wireframes.pdf`, `AndesScriptUserManual1.html`, `AndysComet_Whiteboard_Documentation.pdf`, `AndysComet_Whiteboard_Poster.pdf`, `andes3intro.mod2.ppt`, `Adding new knowledge to Andes.doc`, `Creating problem files for the Andes Workbench.doc` |
| `ANDES_Origin/references/papers/` | Bài báo nghiên cứu gốc: `VanLehn_2005_Andes_Five_Years.pdf`, `Gertner_Conati_VanLehn_1998_Procedural_Help_Andes.pdf`, `Conati_Gertner_VanLehn_2002_Bayesian_Student_Modeling.pdf`, `Hausmann_vanDeSande_VanLehn_2008_Collaborative_Andes.pdf`, `Ranganathan_VanLehn_vanDeSande_2014_Step_Based_Tutoring.pdf`, `3-540-68716-5_31.pdf`, `Andes_Download_2009.html` |
| `ANDES_Origin/references/archives/` | Bản nén nguồn: `andes-master.zip`, `bvds_andes_stable.zip`, `AndysComet-master.zip`, `MattSmithASU_Andyscomet.zip` |
| `ANDES_Origin/references/installer/` | `Andes1311.exe` (installer Andes desktop 2011 + license) — bản quyền, không public |
| `ANDES_Origin/references/problems/` | Bộ đề `.prb`/ảnh + `Review/` HTML (bản quyền — chỉ đối chiếu, KHÔNG copy) |
| `ANDES_Origin/scripts/` | `start_server.lisp`, `serve_andes.py`, `patch_model_cl.sh`, `problems.asd` (dựng help server/web-UI gốc) |

---

## 12. Quy tắc cho agent khi sửa repo này

**Nên:**
- Đọc file liên quan + test tương ứng trước khi sửa.
- Thêm luật → thêm test (qua `coverage_cases.py` hoặc test riêng) + key i18n VI/EN + cập nhật `KB_CATALOG`/`KB_CHANGELOG`; theo lát cắt + DoD `docs/KB_PARITY_PLAN.md`, ưu tiên luật **đổi-đích-bất-kỳ** (`(or …)` ở LHS) và ghi rõ gap còn lại so với Andes.
- Thêm môn mới → `register_subject_profile` + thư mục `kb/<subject>/` + `scenarios.json` (scope theo môn) + test cô lập.
- Thêm text UI → dùng `tr("...")` + thêm key vào **cả** `vi.json` và `en.json`.
- Giữ `ui/` ↔ `engine/` tách rời; nếu UI cần dữ liệu engine, mở rộng **protocol**, không import trực tiếp.
- Chạy `python -m pytest pyandes/tests -q` trước khi kết thúc; chạy `python -m pyandes.evaluate` nếu đụng KB; chạy `python -m pyandes.evaluate_steps` (+ `--benchmark ...heldout.json`) nếu đụng `engine/algebra.py`.
- Khi triển khai provider/engine mới: theo định hướng E4 ở §1.2 — provider qua `IKnowledgeProvider`, service chạy nền, parity gate + oracle fixture; không claim "bằng Andes" khi chưa có số đo.

**Không:**
- Không sửa `ANDES_Origin/` (mã gốc, chỉ tham khảo).
- Không đặt chữ Việt/Anh hiển thị trong `.clp`; không hardcode đáp số.
- Không phá anti-loop guard, không dùng `ProblemRepository.get` với id có thể sai (nó fallback im lặng).
- Không copy `.prb` (bản quyền); không port 1-1 `defoperator`; không coi CLIPS là "Lisp nâng cấp"; không gọi subprocess mới mỗi request cho provider.
- Không commit dữ liệu runtime (`data/settings.json`, `workspaces/`, `*.db`, `*.log`), `__pycache__`, `.pytest_cache`.
- Không tự ý `git commit`/`push` trừ khi được yêu cầu rõ.
- Không trộn với thư viện "ANDES hệ thống điện" (`CURENT/andes`).

**Các lệnh kiểm tra nhanh trước khi báo xong:**
```powershell
cd D:\ANDES\PyANDES
python -m pytest pyandes/tests -q
python -m pyandes.evaluate
python -m pyandes.evaluate_steps
```