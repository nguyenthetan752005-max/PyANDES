# Hướng dẫn thêm và bảo trì tập luật — PyANDES

Tài liệu này hướng dẫn cách thêm/sửa tập luật CLIPS trong `pyandes/kb/`. Nội dung bám theo quy trình gốc của Andes (*Adding new knowledge to Andes*), đặc tả `docs/KNOWLEDGE_BASE_SPEC.md` và bảng ánh xạ `docs/ANDES_MAPPING.md`, đã điều chỉnh cho PyANDES (CLIPS + SymPy + Python).

---

## 1. "Tập luật" là gì

- **Một luật** = một `defrule`.
- **Một tập luật** = nhóm `defrule` cùng phục vụ một chủ đề, thường gói trong **một tệp `.clp`** (ví dụ `physics/mechanics/dynamics.clp`).
- **Cơ sở tri thức (KB)** = toàn bộ cây `pyandes/kb/`.

Tiêu chí chất lượng được xét ở cả ba mức: luật → tập luật → toàn KB.

---

## 2. Cấu trúc KB

```text
pyandes/kb/
├── general/                 # dùng chung mọi môn, nạp trước
│   ├── templates.clp        # khuôn mẫu sự kiện chung
│   └── general_rules.clp    # luật suy luận/đại số chung
├── physics/
│   ├── physics_templates.clp    # nạp trước mọi chuyên đề
│   ├── mechanics/
│   │   ├── vectors.clp
│   │   ├── kinematics.clp
│   │   ├── dynamics.clp
│   │   ├── work_energy.clp
│   │   └── error_rules.clp
│   └── electricity/
│       ├── circuits.clp
│       └── error_rules.clp
├── math/
│   └── geometry_algebra.clp
└── chemistry/
    └── stoichiometry.clp
```

Nguyên tắc:

- Hai tầng: `general/` (luôn nạp) + `<subject>/` (nạp theo `problem.subject`).
- Tách *template* khỏi *rule*.
- Tách ngôn ngữ hiển thị khỏi logic (chỉ ký hiệu + khóa i18n).
- Hướng mở (OCP): thêm tệp `.clp` mới chỉ cần đặt đúng thư mục, không sửa engine.

> Bộ nạp đã quét **đệ quy** `physics/` và mọi thư mục con: mọi tệp `*template*.clp` nạp trước, rồi tới các tệp luật. Có thể mở rộng thêm `fluids/`, `waves/`, `optics/`, `electromagnetism/` mà không phải sửa engine.

---

## 3. Cách biểu diễn luật

### 3.1. Khuôn mẫu sự kiện (`deftemplate`)

Các sự kiện chuẩn: `problem-scenario`, `given`, `goal`, `equation-derived`, `vector-goal`, `trace-step`, `error-diagnosis`.

```clips
(deftemplate equation-derived
   (slot id (type STRING))            ; định danh duy nhất, chống sinh trùng
   (slot principle-key (type STRING)) ; khóa i18n tên định luật
   (slot expr (type STRING))          ; biểu thức cho SymPy
   (slot rule (type STRING))          ; tên luật đã kích hoạt
   (multislot deps)                   ; biến phụ thuộc
   (slot hint-key (type STRING))      ; khóa gốc cho thang gợi ý
   (multislot hint-params))
```

### 3.2. Luật (`defrule`)

Mỗi luật sinh kết luận **phải** kèm điều kiện chống lặp (`not`) để suy diễn dừng và mỗi nút chỉ sinh một lần.

```clips
(defrule r-mech-newton2-horizontal
   "Newton II: a = F / m"
   (problem-scenario (subject physics) (kind horizontal-pull))
   (given (symbol "F"))
   (given (symbol "m"))
   (goal  (symbol "a"))
   (not (equation-derived (id "mech_newton2_h")))
   =>
   (assert (equation-derived
      (id "mech_newton2_h")
      (principle-key "kb.p.newton2")
      (expr "a = F / m")
      (rule "r-mech-newton2-horizontal")
      (deps "a" "F" "m")
      (hint-key "kb.hint.newton2")))
   (assert (trace-step
      (rule "r-mech-newton2-horizontal")
      (principle-key "kb.p.newton2")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=a = F / m"))))
```

- Không có văn bản tiếng Việt/Anh trong `.clp`; chỉ ký hiệu và khóa `kb.*`.
- CLIPS lo chọn nguyên lý/lập phương trình; **SymPy** lo giải và kiểm tra tương đương.

---

## 4. Quy trình thêm kiến thức (5 bước)

### Bước 1 — Thêm tệp luật

- Đặt tệp `.clp` vào đúng thư mục môn/chuyên đề.
- Ưu tiên **mỗi chủ đề một tệp** (theo khuyến nghị của Andes), khai báo template gần luật dùng nó.
- Không cần sửa engine: `ClipsInferenceEngine` tự quét `general/` rồi `<subject>/`.

### Bước 2 — Thêm đại lượng

- Bổ sung mục vào `pyandes/core/catalog.py` (tên, đơn vị, mô tả, khóa i18n).
- Thêm khóa vào `pyandes/data/i18n/vi.json` và `en.json` (phải khớp khóa).
- Nếu có ràng buộc vật lý (dương/không âm, thứ nguyên), khai báo trong `core/units.py`/catalog để SymPy và bộ kiểm tra thứ nguyên dùng.

> Tương ứng Andes: `def-qexp` (`:units`, `:restrictions`, `:english`, `:fromWorkbench`). PyANDES biểu diễn qua catalog + i18n thay vì macro Lisp.

### Bước 3 — Thêm phương trình

PyANDES hiện gộp "đề xuất" và "sinh phương trình" vào một `defrule`. Nếu cần lọc sớm như Andes, có thể tách 2 luật:

- Luật **đề xuất** (`eqn-contains`-tương đương): kiểm tra PSM có thể áp dụng cho đại lượng cần tìm.
- Luật **sinh phương trình** (`eqn`-tương đương): dựng biểu thức cụ thể.

Việc cần làm:

1. Viết `defrule` sinh `equation-derived` (kèm `principle-key`, `expr`, `rule`, `deps`, `hint-key`).
2. Thêm khóa `kb.p.*` (tên định luật) và `kb.hint.*` vào `vi.json`/`en.json`.
3. Đăng ký nguyên lý trong `core/catalog.py` để hiện trong menu tra cứu.

> Tương ứng Andes: `def-psmclass` (`:complexity major/minor`, `:english`, `:ExpFormat`, `:EqnFormat`) + luật `eqn-contains` + luật `eqn`.

### Bước 4 — Thêm bài toán

- Thêm tệp JSON vào `pyandes/data/problems/` với các trường: `id`, `subject`, `scenario`, `statement`, `givens`, `target`, `unit`, `i18n`.
- Đăng ký/kiểm tra qua `storage/problem_repo.py` (`validate_problem_dict`).
- Thêm bài mẫu vào test để kiểm chứng suy diễn.

> Tương ứng Andes: `defproblem` (`:statement`, `:times`, `:choices`, `:graphic`, `:features`) và `.prb`/autolayout.

### Bước 5 — Thêm gợi ý

- Mỗi luật gắn `hint-key`, với 3 mức trong PyANDES (mở rộng từ 4 mức Andes: Point/Teach/Apply/Bottom-Out).
- Thêm chuỗi gợi ý vào `vi.json`/`en.json` theo khóa `kb.hint.<ten>`.

---

## 5. Quy ước

- **id duy nhất**: `equation-derived.id`, `principle-key`, `rule` không trùng; psm-id (nếu có) phải đủ tham số xác định một instance.
- **i18n**: mọi chuỗi hiển thị nằm trong `vi.json`/`en.json`; `.clp` chỉ chứa khóa.
- **Comment đầu tệp**: mô tả chủ đề, phạm vi, ràng buộc, thứ tự nạp nếu đặc biệt.
- **Tắt gợi ý**: có thể giữ luật trong KB nhưng loại khỏi gợi ý (ghi chú trong comment).
- **Không hardcode đáp án** trong luật.
- **Phạm vi hoá ngữ cảnh**: luật là *công thức chuyên biệt* (Atwood, va chạm đàn hồi/không đàn hồi, rơi tự do, nút Kirchhoff…) **phải** có `(problem-scenario (kind ...))` ở LHS; luật là *định luật phổ quát* (Newton, p=mv, W=F·s, K=½mv², U=IR…) **không** cần guard để vẫn giải theo ký hiệu.

---

## 6. Thành phần đi kèm tập luật

- **Schema/khuôn mẫu** (`core/schemas.py`, `templates.clp`): kiểu dữ liệu dùng chung.
- **Assumptions/nogood** (tương ứng `NewtonsNogoods.cl`): ràng buộc cấm tổ hợp không hợp lệ (ví dụ hai hệ trục, dạng phương trình trùng). Ở PyANDES thể hiện bằng điều kiện `(not ...)` trong luật và kiểm tra ở `engine/algebra.py`.
- **Chẩn đoán lỗi** (`error_rules.clp`): sinh `error-diagnosis`, được `tutor`/`engine` diễn giải. Phân loại (taxonomy) hiện có:
  1. **Sai dấu `+`/`−`** — vd `err_friction_plus`, `err_incline_friction_sign`, `err_junction_subtract`.
  2. **Nhầm công thức** (series ↔ parallel) — vd `err_series_parallel_mix`.
  3. **Nhầm lượng giác** (sin ↔ cos) — vd `err_magnetic_cos`.
  4. **Sai hướng / đại lượng** — vd `err_buoyancy_g`, `err_snell_inv`, `err_wave_speed_inv`.
  5. **Khối lượng ↔ trọng lượng** — vd `err_mass_as_weight` (needle `P-m`).
  6. **Phản lực nghiêng = trọng lượng** — vd `err_normal_incline_equals_weight` (needle `N-P`).
  - ✅ **Bộ khớp hiện tại là cấu trúc**: `engine/error_matching.py::pattern_matches` kiểm tra biểu thức con bằng SymPy trên `lhs`, `rhs`, `lhs−rhs` (tránh khớp tiền tố kiểu `p=m` khớp `p=m*g`), **fallback** khớp chuỗi con khi không parse được. `needle` là **biểu thức** (vd `P*sin(alpha)+f_ms`, `N-P`). Kiểm thử: `tests/test_kb_error_taxonomy.py`.
- **Catalog/registries** (`core/catalog.py`): đăng ký nguyên lý, đại lượng, hằng số, đơn vị để hiển thị.
- **Bài toán mẫu** (`data/problems/*.json`): dùng cho kiểm thử và đối chiếu.

---

## 7. Đánh giá chất lượng và kiểm thử

Xem chi tiết 5 tiêu chí trong `docs/KNOWLEDGE_BASE_SPEC.md`. Tóm tắt:

1. **Đúng đắn** — kết luận đúng vật lý/thứ nguyên; đáp số khớp trong sai số.
2. **Độ phủ** — tự giải được mọi dạng bài trong phạm vi chủ đề.
3. **Nhất quán & dừng** — không sinh phương trình mâu thuẫn; suy diễn hữu hạn.
4. **Không dư thừa** — không luật chết, không trùng kết luận.
5. **Mô-đun & tách ngôn ngữ** — thêm tệp không sửa engine; `.clp` không chứa chuỗi hiển thị.

Chạy kiểm thử:

```powershell
cd D:\ANDES\PyANDES
python -m pytest pyandes/tests -q
```

---

## 8. Checklist trước khi hợp nhất một tập luật

- [ ] Tệp đặt đúng thư mục môn/chuyên đề; nạp không lỗi.
- [ ] Mỗi luật sinh kết luận có guard chống lặp.
- [ ] Công thức chuyên biệt ngữ cảnh có `(problem-scenario (kind ...))`; bài mẫu/ca coverage khai báo đúng `scenario`.
- [ ] `id`/`principle-key`/`rule` duy nhất.
- [ ] Có khóa i18n cho tên nguyên lý, gợi ý, vết suy diễn (đủ cả `vi` và `en`).
- [ ] Có ít nhất một bài test phủ luật mới.
- [ ] Chạy toàn bộ test, không hồi quy.
- [ ] Cập nhật `docs/KB_CATALOG.md` (nếu có) và `docs/KB_CHANGELOG.md`.

---

## 9. Ánh xạ với Andes gốc

| Andes gốc | PyANDES |
|---|---|
| `def-qexp` | mục trong `core/catalog.py` + khóa i18n |
| `def-psmclass` (`:complexity`, `:english`, `:ExpFormat`, `:EqnFormat`) | `principle-key` + mục catalog + `defrule` |
| `eqn-contains` operator | điều kiện "đề xuất" trong `defrule` (hoặc luật riêng) |
| `eqn` operator | `assert (equation-derived ...)` |
| `def-error-class` / `EntryTest` | `error_rules.clp` → `error-diagnosis` |
| `defnogood` | điều kiện `(not ...)` + kiểm tra trong `engine/algebra.py` |
| `scalars.tsv`, `features.tsv`, `principles.tsv` | `core/catalog.py` + menu UI |
| `defproblem` / `.prb` | `data/problems/*.json` |
| `AMFile.cl` (đăng ký tệp) | tự động nạp theo thư mục (OCP) |

---

## 10. Registry scenario và quality gates

### 10.1. `data/scenarios.json` — scenario → facts

Fact mặc định theo kịch bản nằm ở **dữ liệu**, không hardcode trong Python:

```json
{
  "defaults": { "physics": [ { "when_given": "m", "fact": "(body (name \"block\") (mass-var \"m\"))" } ] },
  "scenarios": {
    "physics": {
      "horizontal-pull": [
        { "fact": "(surface (kind horizontal) (has-friction {fric}))" },
        { "fact": "(applied-force (symbol \"F\") (direction {direction}))" }
      ],
      "inclined-plane": [
        { "fact": "(surface (kind inclined) (has-friction {fric}) (angle-var \"alpha\"))" }
      ]
    }
  }
}
```

- **Scope theo môn**: `scenarios` lồng theo môn (`scenarios.<subject>.<scenario>`) — engine chỉ áp scenario của đúng môn, không lẫn fact sang môn khác.
- Placeholder: `{fric}` (yes/no theo có `mu`), `{direction}` (theo `vector_specs`).
- `when_given`: chỉ thêm fact nếu bài có đại lượng đó.
- Thêm chuyên đề mới = thêm entry + tệp `.clp` + template + khóa i18n; **không sửa engine**.
- Bài có `facts` riêng trong JSON sẽ bỏ qua registry.

### 10.2. Quality gates tự động (`tests/test_kb_quality.py`)

- `test_clp_i18n_keys_present_in_vi_and_en`: mọi khóa `kb.*` trong `.clp` phải có ở VI + EN (hint dùng `<key>.1`).
- `test_defrule_names_and_equation_ids_are_unique`: tên `defrule` và `assert (equation-derived (id ...))` không trùng.
- `test_all_subject_kb_files_load_in_clips`: nạp toàn bộ KB từng môn (bắt lỗi cú pháp / thiếu template).
- `test_scenario_registry_is_valid`: `data/scenarios.json` đúng cấu trúc.

### 10.3. Phạm vi hoá luật theo ngữ cảnh (scenario guard)

Engine luôn assert `(problem-scenario (id ...) (subject ...) (kind <scenario>))`, nên luật chuyên biệt thêm pattern:

```clips
(defrule r-atwood-acceleration
   "Atwood machine: a = (m1 - m2) * g / (m1 + m2)"
   (problem-scenario (kind atwood))   ; <-- chỉ chạy khi bài khai báo scenario=atwood
   (given (symbol "m1")) ...)
```

- Công thức **chuyên biệt** (Atwood, elastic/inelastic collision, mechanical-energy-drop, junction) → **bắt buộc** guard.
- Định luật **phổ quát** (Newton, kinematics, p=mv, J=F·dt, W=F·s, K=½mv², U=IR, P=UI) → **không** guard để tác giả chỉ cần dùng đúng ký hiệu là giải được.
- Bài mẫu/coverage phải khai báo `scenario` khớp kind (xem `engine/coverage_cases.py::CASE_SCENARIOS`).
- Kiểm thử chống bắn nhầm: `tests/test_kb_guards.py` (bài `m1,m2,g → a` không phải Atwood thì **không** sinh `atwood_a`).

### 10.4. `symbol_map` — cho phép đề dùng ký hiệu riêng

Bài JSON có thể ánh xạ *ký hiệu canonical (luật dùng) → ký hiệu hiển thị của đề*:

```json
"symbol_map": { "F": "F_net", "a": "a_net" }
```

- Engine vẫn assert thêm `given`/`goal` theo ký hiệu **canonical** để luật ký hiệu khớp; `SolutionGraph` tự đổi lại **ký hiệu hiển thị** (expr/deps/trace) cho khớp đề.
- `symbol_map` rỗng ⇒ hành vi y như cũ. Kiểm thử: `tests/test_kb_symbol_map.py`.
- Ưu điểm: không phải viết lại luật cho từng bộ ký hiệu; vẫn giữ được tính "variable-agnostic" ở tầng fact (body/surface/circuit-element).

### 10.5. Đa vật (multi-body) — tùy chọn, tương thích ngược

Bài nhiều vật khai báo thêm fact `(multi-body)` cùng fact theo từng vật:

```clips
(multi-body)
(surface (kind horizontal) (has-friction no))
(body (name "b1") (mass-var "m1") (accel-var "a1") (weight-var "P1"))
(body (name "b2") (mass-var "m2") (accel-var "a2") (weight-var "P2"))
(applied-force (symbol "F1") (direction right))
(force-on-body (force "F1") (body "b1"))
```

- Khi có `(multi-body)`, các luật đơn vật cũ bị tắt bằng `(not (multi-body))` để tránh trùng; luật `*-multi` sinh **id theo vật** (`weight_b1`, `newton2_x_b1`, …) nên không đụng id cũ (`weight`, `newton2_x`) và không xung đột khi nhiều vật.
- Biến có chữ số cuối (`a1`, `P1`, `m1`, …) nay được bộ đại số coi là **ký hiệu nguyên tử** (trước đây `P2` bị hiểu thành `2*P`).
- Kiểm thử: `tests/test_multi_body.py`, ca coverage `multi_body_a1`.

### 10.6. Mạng N điện trở (tùy chọn)

CLIPSpy trong repo không khớp `$?multifield` và thiếu `str-explode`, nên mạng N phần tử dùng **chuỗi tổng do tác giả cung cấp**:

```clips
(resistor-network (kind series)   (name "net1") (sum "R1 + R2 + R3"))
(resistor-network (kind parallel) (name "net1") (sum "1/R1 + 1/R2 + 1/R3"))
(circuit-element (kind source) (value-var "U"))
```

- Luật `r-series-network-equivalent` / `r-parallel-network-equivalent` sinh `R_eq_<net> = sum` (id `req_series_<net>`/`req_parallel_<net>`); `r-network-current` sinh `U = I * R_eq_<net>`.
- Không đụng mạch 2 điện trở cũ (`series_req`…); đây là tính năng opt-in.
- Kiểm thử: `tests/test_kb_network.py`, ca `series_three` / `parallel_three`.

---

*Cập nhật lần cuối: thêm scenario guard, `symbol_map`, đa vật (multi-body), mạng N điện trở, matcher lỗi cấu trúc (AST) + taxonomy mở rộng; sửa parser ký hiệu có chữ số; registry scenario + quality gates.*
