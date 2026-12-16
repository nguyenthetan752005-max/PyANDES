# Đặc tả Cơ sở Tri thức (Knowledge Base Specification) — PyANDES

Tài liệu này mô tả chính thức cấu trúc tổ chức, cách biểu diễn, đặc điểm, định dạng Input/Output, tiêu chí đánh giá chất lượng tập luật, cũng như kiến trúc ứng dụng tập luật khi kết hợp với mô hình AI (LLM) theo hướng **Neuro-Symbolic Intelligent Tutoring System (ITS)**.

---

## 1. Phân loại và Tổ chức Thư mục Tập luật Đa môn

Để hệ thống mở rộng mượt mà từ Vật lý sang Toán học, Hóa học và các môn KHTN khác mà **không xung đột ký hiệu** (ví dụ `m` là *khối lượng kg* trong Vật lý nhưng là *khối lượng chất tan g* trong Hóa học; `P` là *Trọng lực* trong Vật lý nhưng là *Áp suất* trong Hóa học), Cơ sở tri thức `pyandes/kb/` được tổ chức theo mô hình **2 tầng (General + Subject)**:

```text
pyandes/kb/
├── general/                      # Tầng chung (luôn được nạp cho mọi môn)
│   ├── templates.clp             # Khuôn mẫu sự kiện tổng quát (problem-scenario, given, goal, equation-derived, vector-goal, trace-step)
│   └── general_rules.clp         # Các luật toán học / suy luận tổng quát (tỉ lệ thuận, đồng nhất...)
├── physics/                      # Tầng chuyên ngành Vật lý (chỉ nạp khi subject = "physics")
│   ├── physics_templates.clp     # Khuôn mẫu riêng của Vật lý (body, surface, applied-force, gravity-field, circuit-element)
│   ├── mechanics/                # Cơ học
│   │   ├── vectors.clp           # Biểu diễn/phân tích vectơ (ánh xạ KB/vectors.cl)
│   │   ├── kinematics.clp        # Động học (ánh xạ KB/kinematics.cl)
│   │   ├── dynamics.clp          # Động lực học: Newton, trọng lực, ma sát, mặt phẳng nghiêng (ánh xạ KB/dynamics.cl)
│   │   ├── work_energy.clp       # Công – Năng lượng – Bảo toàn cơ năng (ánh xạ KB/work-energy.cl)
│   │   ├── momentum_impulse.clp  # Động lượng, xung lượng, va chạm (ánh xạ KB/momentum-impulse.cl)
│   │   ├── circular_motion.clp   # Gia tốc/lực hướng tâm, tốc độ góc
│   │   ├── gravitation.clp       # Định luật hấp dẫn Newton
│   │   ├── hooke.clp             # Định luật Hooke
│   │   ├── rotational.clp        # Mômen lực, gia tốc góc, động năng quay, mômen động lượng
│   │   └── error_rules.clp       # Chẩn đoán lỗi riêng cơ học
│   ├── fluids/                   # Chất lưu
│   │   ├── fluids.clp            # Áp suất, Archimedes, liên tục, Bernoulli (ánh xạ KB/fluids.cl)
│   │   └── error_rules.clp       # Chẩn đoán lỗi riêng chất lưu
│   ├── electricity/              # Điện – Từ
│   │   ├── circuits.clp          # Mạch điện DC – Ôm – Nối tiếp – Công suất (ánh xạ KB/circuits.cl)
│   │   ├── electrostatics.clp    # Coulomb, điện trường, điện thế, điện dung
│   │   ├── magnetism.clp         # Lực từ, từ trường, từ thông, Faraday
│   │   └── error_rules.clp       # Chẩn đoán lỗi riêng điện – từ
│   ├── waves/                    # Dao động – Sóng
│   │   ├── waves.clp             # Vận tốc sóng, chu kỳ, con lắc, sóng trên dây (ánh xạ KB/waves.cl)
│   │   └── error_rules.clp       # Chẩn đoán lỗi riêng sóng
│   └── optics/                   # Quang học
│       ├── optics.clp            # Snell, thấu kính mỏng, phóng đại (ánh xạ KB/optics.cl)
│       └── error_rules.clp       # Chẩn đoán lỗi riêng quang học
├── math/                         # Tầng chuyên ngành Toán học (chỉ nạp khi subject = "math")
│   └── geometry_algebra.clp      # Tập luật Hình học & Đại số (Pytago, phương trình bậc nhất...)
└── chemistry/                    # Tầng chuyên ngành Hóa học (chỉ nạp khi subject = "chemistry")
    └── stoichiometry.clp         # Tập luật Hóa học dung dịch & tỉ lượng (số mol n = m/M, nồng độ C = n/V...)
```

**Quy tắc nạp tự động (Open/Closed Principle):**
Khi mở một bài toán có `subject = S`, [`ClipsInferenceEngine`](../pyandes/engine/inference.py) nạp theo thứ tự nghiêm ngặt:
1. `kb/general/**/*template*.clp` → `kb/general/**/*.clp`
2. `kb/<S>/**/*template*.clp` → `kb/<S>/**/*.clp`

(Bộ nạp quét **đệ quy** mọi thư mục con; mọi tệp `*template*.clp` được nạp trước các tệp luật.)

Nhờ đó: thêm chuyên đề mới (vd `kb/physics/mechanics/work_energy.clp` hay `kb/chemistry/gas_laws.clp`) **không cần sửa mã Python**, đồng thời cách ly hoàn toàn không gian tên giữa các môn.

---

## 2. Cách biểu diễn Tập luật & Đặc điểm Thiết kế

Tập luật của PyANDES được biểu diễn bằng ngôn ngữ **CLIPS (C Language Integrated Production System)** thực thi qua **CLIPSpy** (thuật toán **Rete** suy diễn tiến — forward chaining).

### 2.1. Đặc điểm cốt lõi
1. **Thuần ký hiệu tiếng Anh, tách biệt ngôn ngữ hiển thị (Language-Agnostic):** Toàn bộ tệp `.clp` chỉ chứa ký hiệu toán/khoa học và mã khóa i18n (`principle-key`, `hint-key`, `detail-key`, `*-params`). Toàn bộ văn bản tiếng Việt / tiếng Anh nằm riêng trong `pyandes/data/i18n/vi.json` & `en.json`. Điều này được khóa cứng bởi bài test tự động `test_kb_clp_files_are_strictly_english_language_agnostic`.
2. **Khai báo (Declarative) & Phi thủ tục:** Mỗi luật chỉ mô tả *"Khi hệ có các điều kiện X thì suy ra tri thức Y"*, không phụ thuộc thứ tự viết bài của sinh viên.
3. **Chống lặp vô hạn (Idempotent Firing):** Mọi luật sinh kết luận đều kèm điều kiện phủ định `(not (equation-derived (id "...")))` hoặc `(not (vector-goal (symbol ...)))` để đảm bảo mỗi nút trên `SolutionGraph` chỉ được sinh đúng 1 lần và suy diễn luôn dừng.
4. **Kết hợp suy diễn ký hiệu với Đại số SymPy:** CLIPS chịu trách nhiệm **suy luận nguyên lý** (chọn đúng định luật và lập hệ phương trình chuẩn), còn **SymPy** chịu trách nhiệm **giải đại số & kiểm tra tương đương** (nên 1 luật CLIPS gọn tương đương 5–10 `defoperator` trong Andes Lisp gốc).
5. **Phạm vi hoá theo ngữ cảnh (Scenario Guard):** luật là **công thức chuyên biệt** (Atwood, va chạm đàn hồi/không đàn hồi, rơi tự do, nút Kirchhoff…) phải có `(problem-scenario (kind ...))` để **không bắn nhầm** sang bài khác trùng ký hiệu; luật là **định luật phổ quát** (Newton, p=mv, W=F·s, K=½mv², U=IR, P=UI, kinematics…) không cần guard để giữ khả năng giải theo ký hiệu. Kiểm thử: `tests/test_kb_guards.py`.
6. **Hỗ trợ đa vật (multi-body, tùy chọn & tương thích ngược):** khi bài khai báo `(multi-body)` + `(body … (weight-var …))` + `(force-on-body (force …) (body …))`, các luật `*-multi` sinh **id theo vật** (`weight_b1`, `newton2_x_b1`…) và luật đơn vật cũ bị tắt bằng `(not (multi-body))`; bài đơn vật giữ nguyên id cũ. Bộ đại số coi định danh có chữ số cuối (`a1`, `P1`) là ký hiệu nguyên tử. Kiểm thử: `tests/test_multi_body.py`, `tests/test_multi_body_ext.py`.
7. **Mạng N điện trở (tùy chọn):** bài khai báo `(resistor-network (kind series|parallel) (name …) (sum "…"))` (tác giả cung cấp chuỗi tổng) → luật `r-series/parallel-network-equivalent` + `r-network-current` sinh `R_eq_<net>` và `U = I·R_eq_<net>`; không đụng mạch 2 điện trở cũ. Kiểm thử: `tests/test_kb_network.py`.
8. **Chẩn đoán lỗi cấu trúc:** `engine/error_matching.py::pattern_matches` khớp `needle` bằng biểu thức con SymPy trên `lhs`/`rhs`/`lhs−rhs` (tránh dương tính giả tiền tố), fallback chuỗi con khi không parse được. `needle` là **biểu thức** (vd `P*sin(alpha)+f_ms`, `N-P`). Kiểm thử: `tests/test_kb_error_taxonomy.py`.

### 2.2. Định dạng chuẩn (Format)

#### Khuôn mẫu sự kiện (`deftemplate`)
```clips
(deftemplate equation-derived
   (slot id (type STRING))            ; Định danh duy nhất tránh sinh trùng
   (slot principle-key (type STRING)) ; Khóa i18n tên định luật/nguyên lý
   (slot expr (type STRING))          ; Biểu thức toán học chuẩn hóa cho SymPy
   (slot rule (type STRING))          ; Tên luật đã kích hoạt
   (multislot deps)                   ; Danh sách biến phụ thuộc
   (slot hint-key (type STRING))      ; Khóa gốc cho thang gợi ý 3 mức (.1, .2, .3)
   (multislot hint-params))           ; Tham số nội suy dạng "key=value"
```

#### Luật sản xuất (`defrule`)
```clips
(defrule r-chem-molarity
   "Molar concentration of solution: C = n / V"
   (problem-scenario (subject chemistry) (kind molarity))
   (equation-derived (id "chem_moles"))
   (given (symbol "V"))
   (goal (symbol "C"))
   (not (equation-derived (id "chem_molarity")))
   =>
   (assert (equation-derived
      (id "chem_molarity")
      (principle-key "kb.p.chem_molarity")
      (expr "C = n / V")
      (rule "r-chem-molarity")
      (deps "C" "n" "V")
      (hint-key "kb.hint.chem_molarity")))
   (assert (trace-step
      (rule "r-chem-molarity")
      (principle-key "kb.p.chem_molarity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=C = n / V"))))
```

---

## 3. Hợp đồng Input – Output của Bộ suy diễn Tập luật

| Chiều | Kiểu dữ liệu | Cấu trúc chi tiết |
|---|---|---|
| **Input** | `ProblemData` (từ JSON bài tập) | - `subject`: môn học (`physics` \| `math` \| `chemistry` \| `general`)<br>- `scenario`: tên kịch bản chuẩn (vd `horizontal-pull`, `right-triangle`, `molarity`); registry `data/scenarios.json` được **scope theo môn** (`scenarios.<subject>.<scenario>`) nên không lẫn fact giữa các môn<br>- `facts`: danh sách sự kiện CLIPS tường minh *(tùy chọn)*<br>- `givens`: danh sách `(name, value, unit)` → sinh `(given ...)`<br>- `target`, `unit`: đại lượng cần tìm → sinh `(goal ...)`<br>- `symbol_map`: ánh xạ *canonical (luật dùng) → ký hiệu hiển thị của đề* (tùy chọn, vd `{"F": "F_net", "a": "a_net"}`). Engine assert thêm `given/goal` canonical để luật khớp, còn `SolutionGraph` hiển thị lại ký hiệu của đề. |
| **Xử lý** | `ClipsInferenceEngine.solve()` | 1. Nạp `kb/general/` + `kb/<subject>/` (có cache theo mtime)<br>2. Assert sự kiện đầu vào (bọc chống crash với fact lỗi)<br>3. Chạy `env.run()` (thuật toán Rete)<br>4. Giải hệ `equation-derived` bằng SymPy để tìm nghiệm ký hiệu & đáp số số học |
| **Output** | `SolutionGraph` | - `input_facts`: toàn bộ sự kiện đã nạp<br>- `vectors`: danh sách `VectorNode` (yêu cầu FBD + khóa gợi ý)<br>- `equations`: danh sách `EquationNode` (hệ phương trình chuẩn + `deps` + khóa gợi ý)<br>- `error_rules`: danh sách `ErrorRuleNode` (luật chẩn đoán lỗi sai sinh từ `error_rules.clp`)<br>- `trace`: danh sách `TraceEntry` (vết từng bước luật đã kích hoạt, dịch động VI/EN)<br>- `symbolic_solutions`: nghiệm ký hiệu do SymPy giải<br>- `derived_answer`: đáp số số học do máy tự tính |

---

## 4. Bộ tiêu chí Đánh giá Chất lượng Tập luật (Rule Base Evaluation)

Để đánh giá định lượng chất lượng cơ sở tri thức trong báo cáo NCKH và khi mở rộng thêm luật mới, PyANDES áp dụng **5 tiêu chí chuẩn của Kỹ nghệ Tri thức**:

| # | Tiêu chí | Định nghĩa & Cách đo lường | Cơ chế kiểm chứng trong PyANDES |
|---|---|---|---|
| 1 | **Tính đúng đắn (Soundness / Accuracy)** | Tỉ lệ bài toán có `abs(derived_answer - answer) <= tolerance` và hệ phương trình hợp lệ về vật lý/thứ nguyên. Mục tiêu: **100%**. | `test_clips_inference_and_sympy_solve_*` + kiểm tra thứ nguyên SI trong `core/units.py`. |
| 2 | **Độ phủ (Completeness / Coverage)** | Tỉ lệ dạng bài trong chương trình mục tiêu mà KB tự suy diễn được `SolutionGraph` (`has_inferred_solution = True`) không cần hardcode `equation_patterns`. | Kiểm thử trên các bài không có pattern như `newton_friction.json`, `math_pythagoras.json`, `chem_molarity.json`. |
| 3 | **Tính nhất quán & Dừng (Consistency & Termination)** | Không phát sinh hai phương trình mâu thuẫn trên cùng 1 kịch bản; số bước kích hoạt Rete hữu hạn (không lặp vô tận). | Ràng buộc guard `(not (equation-derived (id ...)))` trên mọi luật + kiểm tra nghiệm duy nhất bằng SymPy. |
| 4 | **Tính không dư thừa (Non-redundancy)** | Không tồn tại luật chết (*dead rule* không bao giờ kích hoạt) hoặc hai luật sinh cùng một `id`/kết luận trùng nhau; mỗi luật gọn, rõ nguyên lý. | Rà soát `trace` thực thi trên toàn bộ bộ đề chuẩn; mỗi luật phải xuất hiện trong ít nhất 1 bài test. |
| 5 | **Tính mô-đun & Tách ngôn ngữ (Modularity & i18n-Clean)** | Thêm tệp `.clp` mới không phải sửa mã Python (OCP); 0 chuỗi ngôn ngữ tự nhiên gắn cứng trong `.clp`; không vỡ test cũ (regression). | `test_architecture.py` (tự động quét ký tự tiếng Việt trong `*.clp`, kiểm chứng OCP tự nạp file luật mới, kiểm chứng parity `vi.json`/`en.json`). |

### 4.1. Công cụ đánh giá tự động

[`pyandes/engine/evaluation.py`](../pyandes/engine/evaluation.py) (`KnowledgeBaseEvaluator`) hiện thực hóa cả 5 tiêu chí trên toàn bộ bộ đề mẫu và sinh báo cáo:

```powershell
python -m pyandes.evaluate --write   # -> docs/KB_EVALUATION.md
```

Báo cáo gồm bảng điểm 5 tiêu chí, kết quả từng bài, và **độ phủ luật**. Độ phủ được đo trên **bộ đề mẫu + test corpus dùng chung** (`engine/coverage_cases.py`, 84 ca) chứ không chỉ bộ đề mẫu — nhờ đó mọi luật phát vết đều có bằng chứng kiểm chứng (hiện **100/100**). `tests/test_kb_evaluation.py` khóa ngưỡng: mọi tiêu chí phải đạt 100% và toàn bộ luật phát vết phải được phủ.

> **Lưu ý diễn giải:** đây là **độ phủ luật (rule coverage)**, **không** đồng nghĩa đã chứng minh **tổng quát hoá (generalization)** cho bài mới nằm ngoài tập mẫu/test. Các ca "adversarial"/held-out và kiểm thử chống bắn nhầm nằm ở `tests/test_kb_guards.py`.

---

## 5. Ứng dụng Bộ luật & Kiến trúc Kết hợp Model AI (Neuro-Symbolic ITS)

### 5.1. Các ứng dụng thực tiễn của Bộ luật
1. **Chấm bài linh hoạt theo quá trình:** Hỗ trợ chấp nhận mọi phép biến đổi tương đương đại số và gộp bước mà giáo viên không phải nhập thủ công từng mẫu đáp án.
2. **Chẩn đoán lỗi sai có căn cứ (Explainable Feedback):** Phân biệt rõ lỗi hướng vectơ, lỗi dấu `+`/`−`, nhầm `sin`↔`cos`, sai thứ nguyên đơn vị, thiếu bước trung gian.
3. **Dẫn dắt Socratic & Gợi ý theo ngữ cảnh:** Xác định chính xác bước còn thiếu trên `SolutionGraph` để hỏi ngược và hướng dẫn người học.
4. **Minh bạch hóa lời giải cho giảng dạy:** Hiển thị toàn bộ vết suy diễn (`ExpertTraceDialog`) giúp sinh viên hiểu *tại sao* lại dùng công thức đó.

### 5.2. Kiến trúc kết hợp Model AI (LLM) với Bộ luật CLIPSpy + SymPy

Dùng **LLM đơn thuần** để dạy KHTN có 3 rủi ro lớn: *(i)* dễ tính sai/ảo giác công thức, *(ii)* dễ bị học sinh "mồi" tiết lộ thẳng đáp số, *(iii)* thiếu nhất quán giữa các bước. PyANDES giải quyết bằng mô hình lai **Neuro-Symbolic**:

```mermaid
flowchart LR
    U["Sinh viên<br/>(Vẽ FBD · Viết PT · Đặt câu hỏi)"]
    KB["Tầng Ký hiệu (Ground Truth)<br/>CLIPSpy + SymPy + SI Units"]
    SG["Ngữ cảnh an toàn (SafeContext)<br/>Đề bài · Bước đang thiếu · Lỗi sai · Lịch sử Q&A<br/>(ĐÃ LOẠI BỎ đáp số cuối)"]
    AI["Tầng Đối thoại Socratic<br/>IConversationalAdvisor<br/>(Offline Rule-Based hoặc LLM Adapter)"]
    GUARD["AntiSpoilerGuard<br/>(Chặn câu hỏi xin đáp án & lọc số đáp án)"]

    U --> KB
    KB --> SG
    U --> AI
    SG --> AI
    AI --> GUARD
    GUARD --> U
```

### 5.3. Những điều chỉnh của Bộ luật để phối hợp tốt với Model AI
1. **Xuất ngữ cảnh có cấu trúc từ `SolutionGraph` (không đưa raw `.clp` thô):** Mỗi nút trong `SolutionGraph` đã chuẩn hóa thành `(principle_key, expr, deps, hints)` giúp đóng gói thành prompt JSON ngắn gọn, chính xác, tiết kiệm token cho LLM.
2. **Tách riêng trường `derived_answer` khỏi ngữ cảnh truyền vào AI:** Khi gọi model AI để trả lời câu hỏi của người học, hệ thống **tuyệt đối không truyền đáp số cuối** (hoặc chỉ truyền công thức tổng quát + danh sách biến đang thiếu), kết hợp thêm lớp hậu kiểm **`AntiSpoilerGuard`** trong [`pyandes/tutor/socratic.py`](../pyandes/tutor/socratic.py) để đảm bảo AI không bao giờ vô tình để lộ đáp án.
3. **Khóa phạm vi hội thoại (Strict Context Scoping):** Chỉ truyền `(đề bài hiện tại + các lượt hỏi đáp trước của riêng bài này + câu hỏi hiện tại)` và xóa sạch bộ đệm khi đổi bài.
4. **Hỗ trợ AI làm trợ lý biên soạn đề (NL-to-Facts):** Trong giai đoạn mở rộng, có thể dùng LLM sinh bản nháp JSON (`givens`, `scenario`, `facts`) từ đề bài văn bản tiếng Việt, sau đó đưa thẳng qua `validate_problem_dict()` + `ClipsInferenceEngine.solve()` để kiểm chứng toán học trước khi lưu vào kho đề.

