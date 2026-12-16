# Nhật ký thay đổi Cơ sở tri thức / KB Changelog

Định dạng: `[YYYY-MM-DD]` — thay đổi. Ghi các thay đổi ảnh hưởng đến tập luật, loader, i18n, catalog.

---

## 2026-12-15

**Cây nguyên lý 2 cấp + BKT theo nguyên lý cha (M2)**
- `core/principle_tree.py`: cây **14 nhóm cha → 85 `principle-key`** (mô phỏng `*principle-tree*` của Andes gốc) + `group_of`, `aggregate_group`, `display_rows`.
- `tutor/base.py`: BKT riêng theo `principle-key` (`principle_model`, `principle_mastery`, `_record_principle`).
- `tutor/expert_service.py`: ghi nhận nguyên lý khi phương trình đúng — khớp canonical qua `engine/algebra.equations_equivalent`.
- `ui/panels.py`: tab **Kỹ năng** hiển thị cây 2 cấp (nhóm cha + nguyên lý con) với % nắm vững.
- i18n: thêm 14 khóa `kb.tree.*` (VI/EN). Test: `tests/test_principle_tree.py` (5 test).

---

## 2026-12-13

**Củng cố KB — chống bắn nhầm, ký hiệu tùy biến, đa vật, N điện trở, matcher lỗi**

**Scenario guard (H1)**
- Thêm `(problem-scenario (kind …))` cho luật "công thức chuyên biệt": Atwood (`atwood`), va chạm đàn hồi/không đàn hồi (`elastic-collision`/`inelastic-collision`), rơi tự do (`mechanical-energy-drop`), nút Kirchhoff (`junction`). Định luật **phổ quát** (Newton, p=mv, W=F·s, U=IR, kinematics…) **không** guard.
- `engine/coverage_cases.py`: thêm `CASE_SCENARIOS` gán scenario cho ca tương ứng. `tests/test_kb_guards.py` chứng minh bài `m1,m2,g → a` (không phải Atwood) **không** sinh `atwood_a`.

**Ánh xạ ký hiệu (H2)**
- `core/schemas.py`: `ProblemData.symbol_map` (canonical → ký hiệu hiển thị). `engine/inference.py` assert thêm `given/goal` canonical và `_displayize_graph` đổi lại ký hiệu của đề trong SolutionGraph. Map rỗng = hành vi cũ. `tests/test_kb_symbol_map.py`.

**Đa vật (H3)**
- `physics_templates.clp`: `multi-body`, `force-on-body`, `solved-body`; `body` thêm `weight-var`/`normal-var`/`friction-var`.
- `mechanics/dynamics.clp`: luật `*-multi` (trọng lực; Newton không/có ma sát; nghiêng) sinh **id theo vật**; luật đơn vật tắt bằng `(not (multi-body))`.
- `engine/algebra.py`: định danh có chữ số cuối (`a1`, `P1`) coi là **ký hiệu nguyên tử** (trước bị hiểu `P2 → 2*P`).
- `tests/test_multi_body.py`, `tests/test_multi_body_ext.py`.

**Mạng N điện trở (A)**
- `physics_templates.clp` + `electricity/circuits.clp`: fact `resistor-network` (kind/name/sum) + `r-series-network-equivalent`, `r-parallel-network-equivalent`, `r-network-current`. Opt-in, **không** đụng mạch 2 điện trở.
- Lưu ý CLIPSpy: không khớp `$?multifield`, thiếu `str-explode` → tác giả cung cấp chuỗi tổng. `tests/test_kb_network.py`.

**Chẩn đoán lỗi (H4 + C)**
- Thêm luật lỗi: `err_incline_friction_sign`, `err_junction_subtract`, `err_mass_as_weight`, `err_normal_incline_equals_weight`.
- `engine/error_matching.py::pattern_matches` khớp `needle` bằng **biểu thức con SymPy** (lhs/rhs/lhs−rhs) + fallback chuỗi; thay matcher substring ở `tutor/base.py` và `tutor/expert_service.py`. Needle lượng giác cập nhật thành `B*I*L*cos(theta)`.
- `tests/test_kb_error_taxonomy.py`.

**Đánh giá & tài liệu**
- `docs/KB_EVALUATION.md` §4 nêu rõ **coverage ≠ generalization**; tái sinh báo cáo.
- Cập nhật `KB_CATALOG.md`, `KNOWLEDGE_BASE_SPEC.md`, `RULE_AUTHORING_GUIDE.md`, `GLOSSARY.md`, `ANDES_MAPPING.md`, `README.md`.
- Kết quả: **111 luật (100 phát vết + 10 lỗi)**, độ phủ **100/100** trên 84 ca; **177 test pass**.

---

## 2026-12-09

**Mô hình người học — Bayesian Knowledge Tracing (BKT)**
- Thêm `tutor/bkt.py`: `BKTParams` (P(L0), P(T), P(S), P(G)), `BayesianKnowledgeTracing` (cập nhật Bayes + bước học tập) và `StudentModel` bọc BKT giữ nguyên API cũ (`reset`/`record`/`record_hint`/`snapshot`).
- Hint được mô hình hóa như bằng chứng yếu (không áp dụng bước học tập) để tránh tụt điểm quá mạnh.
- `tutor/base.py` chuyển sang `StudentModel` dựa trên BKT; không đổi chữ ký dịch vụ gia sư.
- Thêm `tests/test_bkt.py` (tiên nghiệm, đơn điệu, hội tụ, hint, kiểm tra tham số, tương thích API).

**Đánh giá định lượng Cơ sở Tri thức**
- Thêm `engine/evaluation.py` (`KnowledgeBaseEvaluator`, `EvaluationReport`) chấm 5 tiêu chí của `KNOWLEDGE_BASE_SPEC.md` §4 trên toàn bộ bộ đề.
- Thêm CLI `python -m pyandes.evaluate [--write]` sinh `docs/KB_EVALUATION.md` (bảng điểm, kết quả từng bài, độ phủ luật).
- Thêm `tests/test_kb_evaluation.py` khóa ngưỡng 100% cho các tiêu chí trên bộ đề mẫu.
- Kết quả: **130 test pass**; 5/5 tiêu chí đạt 100% trên 15 bài mẫu (xem `docs/KB_EVALUATION.md`).

**Độ phủ luật — dùng chung test corpus (không port đề Andes)**
- Tách bộ ca test Vật lý/Toán mở rộng sang `engine/coverage_cases.py` (`CASES`, `PARALLEL_FACTS`, `make_problem`, `coverage_problems`) để **một nguồn dữ liệu** dùng cho cả golden test và báo cáo đánh giá.
- `tests/test_physics_extended_rules.py` import từ module chung; bổ sung ca cho các luật còn thiếu (động học, động năng, công, Ôm, công suất điện, mặt phẳng nghiêng có ma sát, tỉ lệ thuận, phương trình bậc nhất).
- `engine/evaluation.py`: `evaluate(..., coverage_problems=...)` gộp luật kích hoạt từ bộ đề **và** test corpus; báo cáo `docs/KB_EVALUATION.md` nay ghi độ phủ **91/91 luật phát vết**.
- Không dùng/không port 583 file `.prb` của Andes gốc (định dạng riêng + bản quyền); bài mẫu PyANDES vẫn có thể tự soạn sau nếu cần demo.
- Kết quả: **140 test pass**.

---

## 2026-12-06

**Tái cấu trúc repo**
- Tách thành `PyANDES/` (bản Python + tài liệu tự tạo) và `ANDES_Origin/` (Andes gốc: `source/`, `references/`, `scripts/`).
- `pyandes/` giữ tên package chữ thường để import ổn định.

**Loader**
- `engine/inference.py`: `_order_clp_files` nạp **đệ quy** (`rglob`), ưu tiên mọi `*template*.clp` trước tệp luật; giữ fallback thư mục phẳng (test OCP).

**Cấu trúc KB Vật lý**
- Tách `mechanics.clp` → `mechanics/{vectors,kinematics,dynamics}.clp`.
- Chuyển `work_energy.clp` → `mechanics/work_energy.clp`.
- Chuyển `circuits.clp` → `electricity/circuits.clp`.
- Tách `error_rules.clp` theo chuyên đề: `mechanics/error_rules.clp`, `electricity/error_rules.clp`.
- `physics_templates.clp` giữ ở gốc `physics/` để nạp trước mọi chuyên đề.

**Tài liệu / quy ước**
- Chuẩn hoá header tiếng Anh cho toàn bộ `.clp` (Purpose / Source / Rules / Order / Notes). Lý do: test i18n-clean quét toàn bộ `.clp`.
- Thêm `docs/KB_CATALOG.md` (danh mục song ngữ VI/EN) và `docs/KB_CHANGELOG.md`.
- Cập nhật `README.md`, `docs/KNOWLEDGE_BASE_SPEC.md`, `docs/ANDES_MAPPING.md`, `docs/RULE_AUTHORING_GUIDE.md` theo cấu trúc mới.

**Registry scenario (P0)**
- Thêm `pyandes/data/scenarios.json`: ánh xạ `scenario → fact mặc định`, hỗ trợ placeholder `{fric}`, `{direction}` và điều kiện `when_given`.
- `engine/inference.py`: `_assert_problem_facts` đọc registry thay vì hardcode fact theo scenario → thêm chuyên đề mới không cần sửa Python.

**Quality gates (P0)**
- Thêm `pyandes/tests/test_kb_quality.py`:
  - `test_clp_i18n_keys_present_in_vi_and_en` — khóa `kb.*` trong `.clp` phải có ở VI + EN (hint dùng `<key>.1`).
  - `test_defrule_names_and_equation_ids_are_unique` — tên luật và id phương trình không trùng.
  - `test_all_subject_kb_files_load_in_clips` — nạp toàn bộ KB từng môn.
  - `test_scenario_registry_is_valid` — `data/scenarios.json` hợp lệ.
- Kết quả: **42 test pass**.

**Bổ sung toàn bộ chuyên đề Vật lý**
- Thêm tệp luật: `mechanics/momentum_impulse.clp` (5), `fluids/fluids.clp` (6) + `fluids/error_rules.clp` (1), `electricity/electrostatics.clp` (5), `electricity/magnetism.clp` (4), `waves/waves.clp` (4) + `waves/error_rules.clp` (1), `optics/optics.clp` (3) + `optics/error_rules.clp` (1).
- Mở rộng `electricity/error_rules.clp` thêm `r-err-magnetic-force-uses-cos`.
- Tổng: **52 luật Vật lý** (46 luật suy diễn + 6 luật chẩn đoán lỗi).
- `engine/algebra.py`: bảo vệ thêm ký hiệu nhiều ký tự (`m1`, `v2`, `vf`, `di`, `mag`, `wl`, `epsilon0`, `mu0`, `theta1/2`, `Phi`, `emf`, `Ft`…) khỏi bị implicit-multiplication tách sai; thêm `asin/acos/atan`; quy đổi kết quả góc radian → độ khi đại lượng mục tiêu là góc.
- i18n: thêm khóa `kb.p.*`, `kb.hint.*.1/.2`, `kb.err.*` cho toàn bộ chuyên đề mới (VI + EN).
- Thêm 6 bài mẫu JSON: `momentum_collision`, `fluid_buoyancy`, `electrostatic_coulomb`, `magnetic_force`, `wave_speed`, `optics_snell`.
- Thêm `tests/test_physics_extended_rules.py`: 27 ca vàng phủ toàn bộ luật mới.
- Kết quả: **69 test pass**.

**Bổ sung chiều sâu Vật lý**
- `electricity/circuits.clp`: thêm `r-parallel-equivalent-resistance`, `r-parallel-circuit-current`, `r-kirchhoff-junction` (song song + Kirchhoff nút).
- `electricity/electrostatics.clp`: thêm `r-capacitor-energy` (năng lượng tụ).
- Thêm `mechanics/circular_motion.clp` (gia tốc/lực hướng tâm, tốc độ góc), `mechanics/gravitation.clp` (hấp dẫn), `mechanics/hooke.clp` (Hooke).
- `engine/algebra.py`: bảo vệ thêm `a_c`, `F_c`, `F_g`, `F_s`, `W_e`, `omega`.
- Thêm bài mẫu `circuit_parallel.json` và golden test `tests/test_problems_golden.py` (mọi bài phải suy diễn đúng `answer`).
- Tổng: **61 luật Vật lý** (55 suy diễn + 6 lỗi); **79 test pass**.

**Hoàn tất toàn bộ Vật lý (depth pass)**
- Cơ học: projectile components; Atwood (a, T); thế năng đàn hồi, công suất, định lý động năng; `rotational.clp` (torque, α, K_rot, L_ang); quỹ đạo/thế năng hấp dẫn/vận tốc thoát; tốc độ tròn và lực hướng tâm theo ω.
- Chất lưu: lưu lượng `Q=Av`; Bernoulli đầy đủ có độ cao (bản ngang được guard để không trùng).
- Điện–từ: thế năng điện, `U=E.d`, tụ nối tiếp/song song; lực từ lên điện tích, motional emf, từ trường ống dây (có guard tránh trùng).
- Sóng: khoảng vân Young, tần số sóng dừng, Doppler (người quan sát), hiệu đường đi.
- Quang: góc tới hạn, độ tụ, gương cầu (scenario `mirror`, guard để không trùng thấu kính).
- `engine/algebra.py`: bảo vệ thêm nhiều ký hiệu (`v0x`, `v0y`, `U_s`, `K_rot`, `L_ang`, `tau`, `alpha_ang`, `v_orb`, `U_g`, `v_esc`, `Q_flow`, `U_e`, `C1/2`, `C_s/p`, `f_prime`, `theta_c`, `P_lens`, `vo`, `d1/2`); `theta_c` xử lý như góc.
- Tổng: **93 luật Vật lý** (87 suy diễn + 6 lỗi); **111 test pass**.

**Tài liệu**
- Thêm `docs/GLOSSARY.md`: thuật ngữ PyANDES song ngữ VI/EN (khớp `KB_CATALOG.md`).

**UI (P0)**
- Thêm `ui/dialogs/help_viewer.py` + mục menu **Help → Tài liệu dự án**: xem `GLOSSARY.md`, `KB_CATALOG.md`, `RULE_AUTHORING_GUIDE.md`, `KNOWLEDGE_BASE_SPEC.md`, `ANDES_MAPPING.md`, `KB_CHANGELOG.md` ngay trong app.
- `TutorPanel`: thêm badge **phạm vi trả lời** ("chỉ bài hiện tại + câu hỏi trước; không đưa đáp án") và tooltip cho nút Kiểm tra / ô hỏi.
- Thêm khóa i18n VI/EN tương ứng. (Async solve chuyển sang P1 để không phá test headless đồng bộ.)

**UI (P1 — không gồm AI)**
- **Subject selector**: thêm menu **Môn học** (Tất cả / physics / math / chemistry / general), lọc danh sách bài theo môn; nhãn **môn hiện tại** trên thanh trên.
- **Busy state**: khóa nút Kiểm tra/Gợi ý + đổi con trỏ khi xử lý (`_set_busy`), tránh thao tác lặp.
- Xác nhận **highlight lỗi phương trình** đã có sẵn (viền/nền + tooltip ở `EquationPanel.apply_updates`).
- Tạm **bỏ qua tích hợp AI** theo yêu cầu; async solve thật (đa luồng) vẫn để sau vì sẽ phá test headless đồng bộ.

**UI (P2 — không gồm AI)**
- **Tra cứu KB**: `CatalogDialog` thêm ô tìm kiếm lọc bảng (mọi cột).
- **Lưu trạng thái UI**: lưu/khôi phục kích thước cửa sổ, bài đang mở, bộ lọc môn vào `settings.json` (thêm trường `window_geometry`, `last_problem_id`, `subject_filter` trong `AppOptions`).
- **Tối ưu canvas**: `MinimalViewportUpdate` + `DontSavePainterState` + `DontAdjustForAntialiasing`.
- Kết quả: **117 test pass**.

*Async solve* vẫn chưa làm (lý do: CLIPSpy `Environment` không an toàn đa luồng và test headless gọi đồng bộ; busy-state đã xử lý phản hồi UI).

**Cô lập môn học (không lẫn môn)**
- `data/scenarios.json`: đổi `scenarios` thành **theo môn** (`scenarios.<subject>.<scenario>`); `engine/inference.py` chỉ áp scenario của đúng môn.
- `core/subject_profile.py`: dùng nhãn trung tính `menu.constants` thay vì `menu.physics.constants` cho mọi môn.
- Thêm `tests/test_subject_isolation.py`: tệp luật mỗi môn không lẫn nhau; nhãn catalog không của môn khác; scenario registry scope theo môn.
- Sửa lưu/khôi phục state UI: chỉ bật khi có `settings_repo` truyền vào (tránh ghi nhầm vào settings thật khi dựng cửa sổ test).
- **Chọn môn đổi cả workbench**: menu Môn học giờ áp `SubjectProfile` (công cụ vẽ, ký hiệu nhanh, menu tra cứu, nhãn môn) chứ không chỉ lọc danh sách bài; mở bài sẽ đồng bộ môn theo bài — hết cảnh "ấn Vật lý nhưng menu vẫn của Hóa".
- **Hằng số tách theo môn**: `Constants` (Vật lý), `MathConstants` (Toán), `ChemConstants` (Hóa) thay vì dùng chung.
- Kết quả: **122 test pass**.

**Dọn trùng lặp UI**
- Bỏ danh sách từng bài trong menu **Bài toán** (trùng với **Thư viện bài tập** / Problem Browser). Menu giờ chỉ còn: Thư viện (Ctrl+O), Soạn đề, Lịch sử, Đặt lại bài, Thoát.
- **Thư viện** lọc theo môn đang chọn; danh sách bài chỉ tồn tại một nơi.
- Bỏ dòng nhắc **phạm vi** ở khung Gia sư (không cần thiết); xóa khóa i18n `socratic.scope_notice`.
- Lược text khung Gia sư: bỏ nhãn **"Bạn"** (phân biệt bằng khung/viền), **ẩn "Điểm"** đến lần Kiểm tra đầu, rút gọn tiền tố gợi ý thành `Gợi ý {cur}/{max}: {text}`, bỏ ký tự `▶` ở tiêu đề; xóa khóa `panel.tutor.you`.
- Bỏ mục **"Tổng quát"** khỏi menu Môn học: `general` chỉ còn là hồ sơ tổng quát dự phòng cho "Tất cả môn" (trước đây trùng lặp và lọc ra danh sách rỗng).
- Làm sạch **intro bài mẫu**: bỏ câu mang tính demo/nội bộ (nhắc `kb/...`, "chứng minh kiến trúc", "ánh xạ Andes") ở 6 bài; thay bằng hướng dẫn cho người học; đổi tiêu đề `vec1ay` bỏ "(mẫu Andes vec1ay)".

**Sửa sau review**
- `.gitignore`: thêm ngoại lệ `!/ANDES_Origin/source/` để mã Andes gốc vẫn được Git theo dõi sau tái cấu trúc (tránh bị coi là deleted).
- `engine/inference.py`: registry scenario cache theo mtime; báo lỗi rõ ràng khi `scenarios.json` hỏng thay vì bỏ qua im lặng.
- `tests/test_kb_quality.py`: quét RHS của mỗi `defrule` để bắt mọi id `equation-derived` được assert (kể cả khi `vector-goal` đứng trước).
- Kết quả: **69 test pass**.

---

## Đang chờ / Next

- Mở rộng chiều sâu: song song/Kirchhoff/tụ cho mạch; chuyển động tròn, Hooke, hấp dẫn; giao thoa sóng; gương cầu.
- Đồng bộ `core/catalog.py` và sinh tự động `KB_CATALOG.md` (P2).