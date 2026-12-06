# Nhật ký thay đổi Cơ sở tri thức / KB Changelog

Định dạng: `[YYYY-MM-DD]` — thay đổi. Ghi các thay đổi ảnh hưởng đến tập luật, loader, i18n, catalog.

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

**Sửa sau review**
- `.gitignore`: thêm ngoại lệ `!/ANDES_Origin/source/` để mã Andes gốc vẫn được Git theo dõi sau tái cấu trúc (tránh bị coi là deleted).
- `engine/inference.py`: registry scenario cache theo mtime; báo lỗi rõ ràng khi `scenarios.json` hỏng thay vì bỏ qua im lặng.
- `tests/test_kb_quality.py`: quét RHS của mỗi `defrule` để bắt mọi id `equation-derived` được assert (kể cả khi `vector-goal` đứng trước).
- Kết quả: **69 test pass**.

---

## Đang chờ / Next

- Mở rộng chiều sâu: song song/Kirchhoff/tụ cho mạch; chuyển động tròn, Hooke, hấp dẫn; giao thoa sóng; gương cầu.
- Đồng bộ `core/catalog.py` và sinh tự động `KB_CATALOG.md` (P2).