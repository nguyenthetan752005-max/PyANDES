# Kế hoạch lát cắt đưa KB PyANDES tiến gần Andes gốc (`KB_PARITY_PLAN.md`)

> **Mục đích:** định nghĩa "lát cắt" (slice) cho việc port tri thức từ Andes gốc sang PyANDES, cách biết một lát cắt đã hoàn tất, thứ tự làm, file nào cần chạm và tài liệu nào phải cập nhật.
> **Đo hiện trạng lần cuối:** 2026-12-29 (đo trực tiếp từ `ANDES_Origin/` và `PyANDES/`).
> **Nguyên tắc gốc:** không copy bộ đề `.prb` của Andes gốc (bản quyền) — chỉ đối chiếu ý tưởng; không sửa `ANDES_Origin/` (`AGENTS.md` §1.1 A, §12).

## 0. Tài liệu cần đọc kèm

| Tài liệu | Dùng cho phần nào |
|---|---|
| `../../AGENTS.md` §1.1 (kiến trúc KB Andes gốc), §5 (KB PyANDES), §8 (bất biến), §9 (kiểm thử), §12 (quy tắc cho agent) | Bất biến, cấu trúc 2 tầng, checklist §5.6, nguồn số liệu gốc |
| `RULE_AUTHORING_GUIDE.md` §4 (quy trình 5 bước thêm kiến thức), §5 (quy ước), §8 (checklist hợp nhất), §9 (ánh xạ Andes), §10 (scenario/registry/guard/`symbol_map`/đa vật) | Cách viết luật, i18n, test, scenario |
| `KNOWLEDGE_BASE_SPEC.md` §1 (tổ chức thư mục), §2.2 (định dạng chuẩn), §4 (5 tiêu chí đánh giá) | Hợp đồng KB & tiêu chí chất lượng |
| `ANDES_MAPPING.md` §3 (ánh xạ module), §4 (cải tiến riêng), §5 (thành phần chưa ánh xạ) | Khoảng trống kiến trúc so với bản gốc |
| `KB_CATALOG.md`, `KB_CHANGELOG.md` | Ghi "trước/sau" mỗi lát cắt |
| `KB_EVALUATION.md`, `KB_HELDOUT.md`, `STEP_VERIFICATION_REPORT.md`, `STEP_VERIFICATION_HELDOUT.md` | Báo cáo tự sinh để xác nhận không hồi quy |
| `README.md` (mục "Chạy Andes gốc", "Ánh xạ kiến trúc") | Ngữ cảnh vận hành, không phải hướng dẫn port luật |
| `docs/reference/*.docx` + `ANDES_Origin/.../documentation/` | Tài liệu gốc để đối chiếu ngữ nghĩa (chỉ đọc) |

## 1. "Như Andes gốc" nghĩa là gì

Phân biệt hai mức:

- **Functional parity (mục tiêu của các lát cắt):** PyANDES giải và chẩn đoán đúng các lớp bài đại diện như Andes gốc, cho phép đổi biến mục tiêu, có điều kiện áp dụng cần thiết, không kích hoạt sai ngữ cảnh — đo bằng bộ test parity.
- **Structural parity (KHÔNG đặt mục tiêu):** bắt chước nguyên xi ontology đối tượng–thời điểm–hệ trục, SGG/bubble graph nhiều hướng giải, 948 `defoperator`. Đây là khoảng cách kiến trúc đã liệt kê ở `ANDES_MAPPING.md` §5 và mục 6 dưới đây; muốn đủ mức này thì phương án adapter Lisp rẻ hơn port lại.

Vì vậy **không port 1-1 `defoperator`**: trong 948 toán tử có nhiều bước phụ quản lý đối tượng/thời điểm/hint. Ở PyANDES ký hiệu phẳng, một `def-psmclass` (nguyên lý) thường tương ứng 1 luật (hoặc 1 nhóm luật nhỏ) — xem bảng ánh xạ ở `RULE_AUTHORING_GUIDE.md` §9.

## 2. Số đo hiện trạng (2026-12-29)

### 2.1 Andes gốc (`ANDES_Origin/source/andes-master/`)

| Thư mục | File | Dòng `.cl` | TB dòng/file `.cl` |
|---|---:|---:|---:|
| `KB/` (21 `.cl` + `static2.xcf`, `Status.htm`) | 23 | 32.621 | 1.553 |
| `Knowledge/` (lõi suy luận Lisp) | 11 | 5.439 | 495 |
| **Tổng** | **34 (32 `.cl`)** | **38.060** | **~1.189** |

Theo `Andes-KnowledgeBase-Dictionary.docx` (`AGENTS.md` §1.1 E): ~948 `defoperator`, ~149 `def-qexp`, ~224 `def-psmclass`, ~119 `def-error-class`.

| File gốc | Dòng | `defoperator` | `def-psmclass` | `def-qexp` |
|---|---:|---:|---:|---:|
| `kinematics.cl` | 4.014 | 150 | 12 | 0 |
| `electromagnetism.cl` | 3.941 | 147 | 38 | 10 |
| `errors.cl` | 3.902 | — | — | — |
| `dynamics.cl` | 3.284 | 132 | 3 | 0 |
| `vectors.cl` | 2.617 | 106 | 18 | 6 |
| `circuits.cl` | 2.301 | 97 | 33 | 2 |
| `Ontology.cl` | 1.820 | — | 53 | 71 |
| `principles.cl` | 1.651 | — | — | — |
| `waves.cl` | 1.639 | 72 | 24 | 23 |
| `work-energy.cl` | 1.614 | 77 | 2 | 0 |
| `optics.cl` | 1.202 | 53 | 16 | 10 |
| `momentum-impulse.cl` | 1.124 | 41 | 8 | 1 |
| `problem-solving.cl` | 944 | 45 | — | — |
| `fluids.cl` | 677 | 28 | 9 | 5 |
| `Physics-Funcs.cl` | 651 | — | — | — |
| `makeprob.cl` | 439 | — | — | — |
| `circuit-ontology.cl` | 278 | — | — | 25 |
| `NewtonsNogoods.cl` | 234 | — | — | — |
| `quantities.cl` | 164 | — | — | — |
| `constants.cl` | 79 | — | — | — |
| `reset-KB.cl` | 46 | — | — | — |

> Lưu ý: các nguyên lý tịnh tiến của Newton (`NSL`, `NFL`, `NTL`, `wt-law`, `kinetic-friction`, `static-friction`, `free-fall-accel`…) nằm trong **`Ontology.cl`** (53 psmclass), không phải `dynamics.cl` (chỉ có 3 psmclass quay). Vì vậy lát cắt động lực học phải đọc cả hai file.

### 2.2 PyANDES (`PyANDES/pyandes/kb/`)

- **25 file `.clp`** (2 file template + 23 file luật), **2.802 dòng**, **111 `defrule`**.
- Cơ học: 9 file chuyên đề, **47 luật phát vết** (kinematics 5, dynamics 16, vectors 1, work_energy 6, momentum_impulse 5, circular_motion 5, gravitation 4, hooke 1, rotational 4) + 4 luật chẩn đoán lỗi trong `mechanics/error_rules.clp`.
- Chất lượng đo được (chạy 2026-12-29): `pytest` **204 passed, 1 xfailed**; `python -m pyandes.evaluate` **5/5 tiêu chí, 100/100 độ phủ luật** (23 file luật, 111 luật khai báo); benchmark kiểm chứng bước giải 250 mẫu + held-out 100 mẫu đều **Accuracy 1.000, FAR 0** (`STEP_VERIFICATION_REPORT.md`, `STEP_VERIFICATION_HELDOUT.md`).

### 2.3 Cách đo lại

- Số dòng/defoperator/psmclass gốc: quét `ANDES_Origin/source/andes-master/KB/*.cl` và `Knowledge/*.cl` bằng regex/đếm dòng (đã làm khi lập kế hoạch).
- PyANDES: đếm `(defrule` trong `pyandes/kb/**/*.clp`; hoặc chạy `python -m pyandes.evaluate` (in "Tệp luật", "Tổng luật khai báo", "Luật phát vết đã kích hoạt").
- Test: `python -m pytest pyandes/tests -q`; benchmark bước giải: `python -m pyandes.evaluate_steps` (và `--benchmark pyandes/data/benchmark/steps_mechanics_heldout.json`).

Các số trên có thể trôi theo thời gian — luôn lấy số mới từ lệnh, không chép số cũ vào paper.

## 3. "Lát cắt" là gì và khi nào coi là hoàn tất

**Lát cắt** = một phần nhỏ, trọn vẹn, tự kiểm tra được của việc port: luật + i18n + catalog + ca test + tài liệu cho **một chủ đề** (hoặc một nhóm nguyên lý liên quan chặt), làm xong hẳn rồi mới sang lát cắt sau.

### Definition of Done (DoD) — áp dụng cho mọi lát cắt

1. **Inventory rõ ràng:** liệt kê `def-psmclass` / công thức gốc sẽ port (kèm file gốc + dòng) và ghi rõ cái nào *cố ý* chưa port.
2. **Luật:** thêm/cập nhật `.clp` đúng thư mục môn; mỗi luật có anti-loop guard; `id`/`principle-key`/`rule` duy nhất; không chữ Việt/Anh hiển thị; luật chuyên biệt có `(problem-scenario (kind ...))`, luật phổ quát không guard (`AGENTS.md` §5.2–§5.3; `RULE_AUTHORING_GUIDE.md` §5, §10.3).
3. **i18n + catalog:** đủ key `kb.p.*`, `kb.hint.*.1/.2/.3`, `kb.trace.*` trong **cả** `vi.json` và `en.json`; thêm mục vào `core/catalog.py` (và `core/principle_tree.py` nếu là nguyên lý mới).
4. **Kiểm thử:** có ca trong `engine/coverage_cases.py` (hoặc test riêng) cho **mọi đích** và mọi dạng biểu diễn quan trọng; `python -m pytest pyandes/tests -q` xanh, không hồi quy.
5. **Chất lượng KB không giảm:** `python -m pyandes.evaluate` vẫn 5/5 tiêu chí, 100/100 độ phủ; không luật chết; test chống bắn nhầm xanh.
6. **Tài liệu:** cập nhật `docs/KB_CATALOG.md` (rule id → nguồn Andes + số luật trước/sau), `docs/KB_CHANGELOG.md` (mục `[YYYY-MM-DD]`), và bảng trạng thái §4 của file này.
7. **Không sửa engine trừ khi thực sự cần:** nếu phải sửa `engine/*` hay `core/*`, ghi lý do vào `docs/ERROR_LOG.md` + thêm test hồi quy; tôn trọng bất biến `AGENTS.md` §8 (UI không import engine; `.clp` thuần tiếng Anh; i18n parity; chống DoS; cô lập môn).
8. **Ghi nhận khoảng cách còn lại:** nêu rõ những gì lát cắt *chưa* làm được so với Andes gốc (ví dụ: chưa có nhiều hướng giải / chưa có ontology thời điểm) để tránh hiểu nhầm là parity hoàn toàn.

## 4. Lộ trình lát cắt (ưu tiên cơ học trước)

| # | Lát cắt | Nguồn Andes gốc | Hiện trạng PyANDES | Mục tiêu tối thiểu | Trạng thái |
|---|---|---|---|---|---|
| 1 | **Động học 1D + quay cơ bản** (`kinematics`) | `KB/kinematics.cl`: 12 psmclass, 150 ops; `Ontology.cl` (`avg-velocity`, `free-fall-accel`) | `kinematics.clp`: 5 luật (3 thẳng + 2 projectile), đích cố định | 9–10 luật **đổi đích bất kỳ** {v0, v, a, t, s}; thêm `s = v·t`, vận tốc trung bình, tương đối, động học góc; ~20 ca test | **Chưa bắt đầu** (kế hoạch chi tiết §5) |
| 2 | **Vectơ & hình học** | `KB/vectors.cl`: 18 psmclass, 6 qexp, 106 ops (magnitude/direction, mômen quán tính, diện tích/chu vi) | `vectors.clp`: 1 luật (`dy = d·cos θ`) | Tổng hợp/tách thành phần vectơ, độ lớn–hướng, unit vector; ~12–15 luật | Chưa bắt đầu |
| 3 | **Động lực học & Newton** | `KB/dynamics.cl` (3 psmclass quay, 132 ops) + `Ontology.cl` (`NSL`, `NFL`, `NTL`, `wt-law`, ma sát tĩnh/động, `free-fall`, `connected-accels`) | `dynamics.clp`: 16 luật (gắn đích `a`); thiếu `NFL`/`NTL` tổng quát, ma sát tĩnh, liên kết vật, drag | Mở rộng đổi đích; thêm ma sát tĩnh, liên kết vật, Newton III; giữ guard Atwood/nghiêng | Chưa bắt đầu |
| 4 | **Công – Năng lượng** | `KB/work-energy.cl`: 77 ops, 2 psmclass + `Ontology.cl` (`work`, `work-energy`, `cons-energy`, `power`, `change-ME`) | `work_energy.clp`: 6 luật | Bảo toàn cơ năng dạng phương trình, công của ma sát, động năng quay, công suất đổi đích | Chưa bắt đầu |
| 5 | **Động lượng – Xung lượng** | `KB/momentum-impulse.cl`: 8 psmclass, 41 ops | `momentum_impulse.clp`: 5 luật (va chạm 1D) | Động lượng vector, tâm khối lượng, bảo toàn theo phương, đổi đích | Chưa bắt đầu |
| 6 | **Điện–từ, Sóng, Quang, Chất lưu** | `circuits.cl` (33 psmclass), `electromagnetism.cl` (38), `waves.cl` (24), `optics.cl` (16), `fluids.cl` (9) | Đã có 10–8 luật/file, có mạch N điện trở, tụ, Faraday, Snell, thấu kính… | Bổ sung theo khoảng trống từng chủ đề (quang học tia, cảm ứng, RC/RLC…) | Chưa bắt đầu |

> Thứ tự 1→6 ưu tiên cơ học vì dùng nhiều trong bài thi và là nơi lỗi "gắn đích" lộ rõ nhất. Có thể đổi thứ tự sau khi hoàn tất lát cắt 1 nếu phát sinh nhu cầu.

## 5. Lát cắt 1 — Động học 1D (kế hoạch chi tiết)

### 5.1 Nguyên lý cần port (đối chiếu `KB/kinematics.cl` + `KB/Ontology.cl`)

| `def-psmclass` gốc | Công thức / nguyên lý | PyANDES hiện có | Việc cần làm |
|---|---|---|---|
| `lk-no-s` | `v = v0 + a·t` | `r-kinematics-velocity-time` (chỉ đích `v`, cần given v0,a,t) | Mở rộng 4 đích `{v, v0, a, t}` |
| `lk-no-vf` | `s = v0·t + ½·a·t²` | `r-kinematics-displacement-time` (chỉ đích `s`) | Mở rộng 4 đích `{s, v0, a, t}` |
| `lk-no-t` | `v² − v0² = 2·a·s` | `r-kinematics-velocity-displacement` (chỉ đích `v`) | Mở rộng 4 đích `{v, v0, a, s}` |
| `const-v` / `sdd-constvel` | `s = v·t` (chuyển động đều) | Chưa có | Luật mới, 3 đích `{s, v, t}` |
| `avg-velocity` (trong `Ontology.cl`) | `v_tb = (v0 + v)/2`, `v_tb = s/t` | Chưa có | Luật mới (đặt tên đại lượng thống nhất, vd `v_tb`) |
| `relative-vel` | `v21 = v2 − v1` | Chưa có | Luật mới, 3 đích |
| `rdiff`, `relative-position-displacement` | `r21 = r2 − r1` | Chưa có | Luật mới, 3 đích |
| `ang-sdd`, `rk-no-s` | `omega = omega0 + alpha_ang·t` | Chưa có (chỉ có `alpha_ang = tau/I`, `omega = 2π/T`) | Luật mới, 4 đích |
| `rk-no-vf` | `theta = omega0·t + ½·alpha_ang·t²` | Chưa có | Luật mới, 4 đích |
| `rk-no-t` | `omega² − omega0² = 2·alpha_ang·theta` | Chưa có | Luật mới, 4 đích |
| `rdiff` dạng thành phần (`compo x/y`), hệ trục, object/time | (Andes dùng ontology đối tượng–thời điểm) | Không có | **Không port 1-1** — giữ ký hiệu phẳng; ghi nhận khoảng cách |

Ghi chú: 12 psmclass gốc gồm cả các biến thể thành phần/đối tượng; phần "công thức lõi" ở bảng trên là phạm vi lát cắt 1. Các biến cần thêm vào catalog/units nếu chưa có: `v_tb`, `omega0`, `alpha_ang`, `theta` (kiểm tra `core/catalog.py`, `core/units.py`, `_PROTECTED_MULTI_VARS` trong `engine/algebra.py` — `alpha_ang`/`theta`/`omega` đã có).

### 5.2 Mẫu luật đổi đích bất kỳ (không sửa engine)

CLIPS hỗ trợ `(or …)` trong LHS; SymPy trong `engine/algebra.py` đã giải hệ cho **bất kỳ biến mục tiêu** nào, nên một luật phục vụ mọi đích:

```clips
(defrule r-kinematics-velocity-time-any
   "Constant-acceleration velocity-time: v = v0 + a*t (any target)"
   (not (equation-derived (id "kin_v")))
   (or (and (given (symbol "v0")) (given (symbol "a")) (given (symbol "t")) (goal (symbol "v")))
       (and (given (symbol "v"))  (given (symbol "a")) (given (symbol "t")) (goal (symbol "v0")))
       (and (given (symbol "v"))  (given (symbol "v0")) (given (symbol "t")) (goal (symbol "a")))
       (and (given (symbol "v"))  (given (symbol "v0")) (given (symbol "a")) (goal (symbol "t"))))
   =>
   (assert (equation-derived
      (id "kin_v")
      (principle-key "kb.p.kinematics")
      (expr "v = v0 + a * t")
      (rule "r-kinematics-velocity-time-any")
      (deps "v" "v0" "a" "t")
      (hint-key "kb.hint.kin_v")))
   (assert (trace-step
      (rule "r-kinematics-velocity-time-any")
      (principle-key "kb.p.kinematics")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v = v0 + a * t"))))
```

Quy ước theo `RULE_AUTHORING_GUIDE.md` §3.2/§5: giữ guard `(not (equation-derived (id "...")))`, không hardcode đáp số, `.clp` chỉ ký hiệu + khóa i18n, `deps` khai báo đủ biến để SymPy giải và để giao diện/trace dùng.

Có hai cách thay thế tương thích nếu muốn giữ 3 luật cũ: (a) thêm luật `*-any` mới với `id` mới; hoặc (b) thay điều kiện `given/goal` cũ bằng khối `(or …)` trong cùng luật và cập nhật rule id/catalog — chọn (b) để tránh trùng lặp, nhưng phải cập nhật mọi chỗ tham chiếu rule cũ (grep `r-kinematics-velocity-time`).

### 5.3 Điều kiện áp dụng & scenario

- `AGENTS.md` §5.3 và `RULE_AUTHORING_GUIDE.md` §10.3: định luật **phổ quát** (kinematics) **không** guard; công thức chuyên biệt mới guard `(problem-scenario (kind …))`.
- Andes gốc kiểm tra tường minh "gia tốc không đổi"; PyANDES hiện ngầm định. Trong lát cắt 1: giữ mặc định không guard để **không phá hành vi/test hiện tại**; nếu muốn siết, thêm fact opt-in `(const-accel yes)` qua `data/scenarios.json` §10.1 cho các scenario như `free-fall` — ghi rõ trong catalog/CHANGELOG và kiểm tra lại `test_kb_guards.py`.

### 5.4 File sẽ chạm & ước lượng

| File | Loại thay đổi | Ước lượng |
|---|---|---|
| `pyandes/kb/physics/mechanics/kinematics.clp` | Thêm 6–7 luật mới; nâng 3 luật cũ thành đổi-đích-bất-kỳ | ~150–250 dòng |
| `pyandes/engine/coverage_cases.py` | Thêm ~20 ca (mỗi phương trình × các đích, chuyển động đều, vận tốc trung bình, tương đối, góc) | ~40–60 dòng |
| `pyandes/tests/test_physics_extended_rules.py` (hoặc test mới) | Test golden cho ca mới; test đổi đích | ~40–80 dòng |
| `pyandes/data/i18n/vi.json`, `en.json` | Key `kb.p.*`, `kb.hint.*` (3 mức), `kb.trace.*` cho nguyên lý/đại lượng mới | ~30–60 key mỗi file |
| `pyandes/core/catalog.py` (+ `core/principle_tree.py` nếu nguyên lý mới) | Mục nguyên lý/đại lượng | ~10–20 dòng |
| `pyandes/data/scenarios.json` | Chỉ thêm nếu chọn guard `const-accel` | 0–10 dòng |
| `core/schemas.py` / `core/units.py` / `engine/algebra.py` | Chỉ sửa nhẹ nếu thêm đại lượng có thứ nguyên/ký hiệu mới | 0–20 dòng |
| `engine/inference.py`, `engine/algebra.py` (lõi suy diễn) | **Dự kiến không đụng** | 0 |
| `docs/KB_CATALOG.md`, `docs/KB_CHANGELOG.md`, file này (§4) | Cập nhật trạng thái + trước/sau | ~10–20 dòng |

Nếu cần chaining nhiều bước tự động (biến trung gian không `given` mà do luật khác sinh ra) hoặc kiểm tra điều kiện áp dụng tổng quát → khi đó mới sửa `engine/inference.py`/`algebra.py`, kèm `ERROR_LOG.md` + test hồi quy.

### 5.5 Danh sách ca kiểm thử tối thiểu (20+)

- `v = v0 + a·t`: `(v0,a,t → v)`, `(v,a,t → v0)`, `(v,v0,t → a)`, `(v,v0,a → t)`.
- `s = v0·t + ½a·t²`: `(v0,a,t → s)`, `(s,a,t → v0)`, `(s,v0,t → a)`, `(s,v0,a → t)`.
- `v² − v0² = 2a·s`: `(v0,a,s → v)`, `(v,a,s → v0)`, `(v,v0,s → a)`, `(v,v0,a → s)`.
- `s = v·t` (chuyển động đều): `(v,t → s)`, `(s,t → v)`, `(s,v → t)`.
- Vận tốc trung bình: `v_tb` từ `(v0,v)`, từ `(s,t)`.
- Tương đối: `(v2,v1 → v21)`; `(r2,r1 → r21)`.
- Động học góc: 3 phương trình × ít nhất 2 đích mỗi cái.
- Âm/guard: bài Atwood/nghiêng không sinh nhầm luật kinematics; phương trình sai (`s = v0·t − ½a·t²`) không được chấp nhận; đồng nhất thức `v = v` báo `trivial`.
- Chạy lại test cũ: không bài nào trong bộ đề mẫu/coverage bị đổi đáp số.

### 5.6 Lệnh kiểm tra trước khi chốt lát cắt

```powershell
cd D:\ANDES\PyANDES
python -m pytest pyandes/tests -q
python -m pyandes.evaluate
python -m pyandes.evaluate_steps
python -m pyandes.evaluate_steps --benchmark pyandes/data/benchmark/steps_mechanics_heldout.json
```

Kỳ vọng: test xanh (không hồi quy); `evaluate` 5/5 tiêu chí, 100/100 độ phủ (hoặc cao hơn); benchmark bước giải không giảm.

## 6. Khoảng cách kiến trúc cần ghi nhận (không do lát cắt giải quyết)

Theo `ANDES_MAPPING.md` §5 và phân tích khi lập kế hoạch:

1. **Ontology đối tượng–thời điểm–khoảng thời gian–hệ trục:** Andes gốc `def-qexp` gắn `objects`/`time`; PyANDES dùng ký hiệu phẳng → chỉ tương đương *chức năng* cho bài phổ thông.
2. **SGG/bubble graph + tìm kiếm mục tiêu:** Andes có nhiều hướng giải, điểm/độ ưu tiên; PyANDES forward-chaining + SymPy giải hệ.
3. **Chẩn đoán lỗi & gợi ý:** 119 `def-error-class` + 4 mức Point/Teach/Apply/Bottom-Out vs ~10 error rules + 3 mức hint; nogood (`NewtonsNogoods.cl`) chỉ mô phỏng cục bộ.
4. **Độ phủ tri thức:** 948 `defoperator` / 224 nguyên lý vs 111 luật — lát cắt nâng dần con số nhưng không tiến tới "bằng" về số lượng; thước đo là **bộ bài đại diện**, không phải số luật.

Nếu một ngày cần structural parity thật sự: cân nhắc adapter tới bộ suy luận Lisp (phương án B trong phân tích), nhưng đó là nhánh riêng, không thuộc lộ trình lát cắt này.

## 7. Vai trò AI và người khi làm một lát cắt

- **AI làm nhanh:** trích `def-psmclass`/`defoperator` từ `.cl` thành bảng (tên, điều kiện, biến, hint); dựng khung luật CLIPS theo mẫu §5.2; sinh ca coverage + key i18n VI/EN; rà grep rule id cũ bị tham chiếu; viết mục catalog/changelog.
- **Người chốt:** ngữ nghĩa vật lý & điều kiện áp dụng (vd constant acceleration), chính sách guard, chất lượng 3 mức gợi ý, kiểm tra không bắn nhầm, chấp nhận độ phủ "đủ" cho lớp bài.

## 8. Quy ước cập nhật trạng thái

- Mỗi lát cắt khi xong: cập nhật cột **Trạng thái** ở bảng §4 (`Chưa bắt đầu` → `Hoàn tất YYYY-MM-DD`), thêm dòng vào `KB_CATALOG.md` dạng `Tệp | ... | Rules (trước → sau) | Nguồn Andes` và mục `[YYYY-MM-DD]` trong `KB_CHANGELOG.md`.
- Nếu phát sinh quyết định thiết kế (guard mới, ký hiệu mới, engine change): ghi ngay vào `KB_CHANGELOG.md` và (nếu lỗi/khắc phục) `ERROR_LOG.md`.
- Checklist tóm tắt khi mở PR/commit: dán DoD §3 mục 1–8 kèm kết quả lệnh §5.6.
