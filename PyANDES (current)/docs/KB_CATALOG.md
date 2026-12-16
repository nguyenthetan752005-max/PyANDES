# Danh mục tập luật KB / Knowledge Base Rule Catalog

Tài liệu song ngữ mô tả từng tệp luật trong `pyandes/kb/`. Header trong chính các tệp `.clp` **chỉ dùng tiếng Anh (ASCII)** vì test `test_kb_clp_files_are_strictly_english_language_agnostic` quét toàn bộ nội dung `.clp` để đảm bảo mã luật không lẫn ngôn ngữ hiển thị; phần giải thích tiếng Việt được đặt ở đây.

Bilingual catalog of the rule files under `pyandes/kb/`. The `.clp` headers are **English-only (ASCII)** by design; Vietnamese explanations live here.

---

## 1. Quy ước nạp / Load order

- `general/templates.clp` → `general/general_rules.clp`
- `physics/physics_templates.clp` (mọi `*template*.clp` nạp trước luật)
- `physics/**/<rules>.clp` (đệ quy, theo thư mục chuyên đề)
- `math/**/*.clp`, `chemistry/**/*.clp` (nạp theo `problem.subject`)

Bộ nạp quét đệ quy (`rglob`) và luôn nạp tệp `*template*` trước tệp luật. Fact mặc định theo kịch bản nằm trong `data/scenarios.json` (scenario → facts), không hardcode trong Python.

---

## 2. Bảng danh mục / Catalog table

| Tệp / File | Môn / Subject | Mục đích (VI) | Purpose (EN) | Rules | Nguồn Andes |
|---|---|---|---|---|---|
| `general/templates.clp` | all | Khai báo khuôn mẫu sự kiện dùng chung: tình huống, dữ kiện, mục tiêu, vectơ, phương trình suy ra, vết suy diễn, chẩn đoán lỗi. | Shared `deftemplate`s: scenario, given, goal, vector, derived equation, trace, error diagnosis. | — | `Knowledge/Ontology.cl` |
| `general/general_rules.clp` | all | Luật suy luận độc lập môn (tỉ lệ thuận...). | Subject-independent rules (direct proportionality). | `r-general-direct-proportion` | solver/algebra helpers |
| `physics/physics_templates.clp` | physics | Khuôn mẫu riêng Vật lý: vật, mặt phẳng, lực tác dụng, trường trọng lực, phần tử mạch. | Physics templates: body, surface, applied force, gravity field, circuit element. | — | `KB/Ontology.cl`, `KB/dynamics.cl`, `KB/circuit-ontology.cl` |
| `physics/mechanics/vectors.clp` | physics | Biểu diễn/phân tích vectơ, chọn trục và chiếu. | Vector representation and projection onto axes. | `r-vector-projection-west-of-north` | `KB/vectors.cl` |
| `physics/mechanics/kinematics.clp` | physics | Động học gia tốc không đổi: v–t, s–t, v–s. | Constant-acceleration kinematics relations. | `r-kinematics-velocity-time`, `r-kinematics-displacement-time`, `r-kinematics-velocity-displacement`, `r-projectile-velocity-x`, `r-projectile-velocity-y` | `KB/kinematics.cl` |
| `physics/mechanics/dynamics.clp` | physics | Định luật Newton, trọng lực, phản lực, ma sát, mặt phẳng nghiêng; biến thể **đa vật** (per-body id) khi có `(multi-body)`. | Newton's laws, gravity, weight, normal force, friction, inclined plane; **multi-body** per-body variants gated by `(multi-body)`. | `r-default-gravity-field`, `r-applied-force-vector`, `r-newton2-horizontal-frictionless`, `r-weight-force`, `r-normal-and-friction-horizontal`, `r-newton2-horizontal-with-friction`, `r-incline-frictionless`, `r-incline-with-friction`, `r-atwood-acceleration`, `r-atwood-tension`, `r-weight-force-multi`, `r-newton2-horizontal-frictionless-multi`, `r-normal-and-friction-horizontal-multi`, `r-newton2-horizontal-with-friction-multi`, `r-incline-frictionless-multi`, `r-incline-with-friction-multi` | `KB/dynamics.cl` |
| `physics/mechanics/work_energy.clp` | physics | Công, động năng, thế năng, bảo toàn cơ năng. | Work, kinetic/potential energy, conservation of mechanical energy. | `r-work-constant-force`, `r-kinetic-energy`, `r-mechanical-energy-drop`, `r-spring-potential-energy`, `r-mechanical-power`, `r-work-energy-theorem` | `KB/work-energy.cl` |
| `physics/mechanics/circular_motion.clp` | physics | Gia tốc/lực hướng tâm, tốc độ góc. | Centripetal acceleration/force, angular velocity. | `r-centripetal-acceleration`, `r-centripetal-force`, `r-angular-velocity`, `r-circular-speed`, `r-centripetal-force-omega` | `KB/dynamics.cl` |
| `physics/mechanics/gravitation.clp` | physics | Định luật hấp dẫn Newton. | Newton's universal gravitation. | `r-newton-gravitation`, `r-orbital-velocity`, `r-gravitational-potential-energy`, `r-escape-velocity` | `KB/dynamics.cl` |
| `physics/mechanics/hooke.clp` | physics | Định luật Hooke cho lò xo. | Hooke's law for a spring. | `r-hooke-law` | `KB/dynamics.cl` |
| `physics/mechanics/rotational.clp` | physics | Mômen lực, gia tốc góc, động năng quay, mômen động lượng. | Torque, angular acceleration, rotational KE, angular momentum. | `r-torque`, `r-angular-acceleration`, `r-rotational-kinetic-energy`, `r-angular-momentum` | `KB/dynamics.cl` |
| `physics/mechanics/error_rules.clp` | physics | Chẩn đoán lỗi cơ học (cộng thay vì trừ ma sát; dùng khối lượng thay trọng lượng; phản lực nghiêng = trọng lượng). | Mechanics misconception diagnosis (add vs subtract friction; mass as weight; incline normal = weight). | `r-err-friction-added-instead-of-subtracted`, `r-err-incline-friction-sign`, `r-err-mass-as-weight`, `r-err-normal-incline-equals-weight` | `KB/errors.cl` |
| `physics/electricity/circuits.clp` | physics | Mạch DC: Ôm, nối tiếp, song song, Kirchhoff (nút), công suất; **mạng N điện trở** (tác giả cung cấp chuỗi tổng `resistor-network`). | DC circuits: Ohm, series, parallel, Kirchhoff junction, power; **N-resistor networks** via author-provided `resistor-network` sum. | `r-ohm-law-single`, `r-series-equivalent-resistance`, `r-series-circuit-current`, `r-electric-power`, `r-parallel-equivalent-resistance`, `r-parallel-circuit-current`, `r-kirchhoff-junction`, `r-series-network-equivalent`, `r-parallel-network-equivalent`, `r-network-current` | `KB/circuits.cl`, `KB/circuit-ontology.cl` |
| `physics/mechanics/momentum_impulse.clp` | physics | Động lượng, xung lượng, bảo toàn động lượng, va chạm. | Momentum, impulse, conservation, collisions. | `r-momentum-definition`, `r-impulse-definition`, `r-inelastic-collision`, `r-elastic-collision-v1f`, `r-elastic-collision-v2f` | `KB/momentum-impulse.cl` |
| `physics/fluids/fluids.clp` | physics | Áp suất, thủy tĩnh, Archimedes, liên tục, Bernoulli. | Pressure, hydrostatics, buoyancy, continuity, Bernoulli. | `r-pressure-definition`, `r-hydrostatic-gauge`, `r-absolute-pressure`, `r-buoyancy`, `r-continuity`, `r-bernoulli-horizontal`, `r-flow-rate`, `r-bernoulli-general` | `KB/fluids.cl` |
| `physics/fluids/error_rules.clp` | physics | Lỗi chất lưu (quên g trong lực đẩy). | Fluid misconception diagnosis. | `r-err-buoyancy-missing-g` | `KB/errors.cl` |
| `physics/electricity/electrostatics.clp` | physics | Coulomb, điện trường, điện thế, điện dung, năng lượng tụ. | Coulomb, field, potential, capacitance, capacitor energy. | `r-coulomb-force`, `r-electric-field-point`, `r-electric-potential`, `r-capacitor-charge`, `r-capacitance-parallel-plate`, `r-capacitor-energy`, `r-electric-potential-energy`, `r-uniform-field-voltage`, `r-capacitors-series`, `r-capacitors-parallel` | `KB/electromagnetism.cl` |
| `physics/electricity/magnetism.clp` | physics | Lực từ, từ trường dây dẫn, từ thông, cảm ứng Faraday. | Magnetic force/field, flux, induction. | `r-magnetic-force-wire`, `r-magnetic-field-wire`, `r-magnetic-flux`, `r-faraday-law`, `r-magnetic-force-charge`, `r-motional-emf`, `r-solenoid-field` | `KB/electromagnetism.cl` |
| `physics/electricity/error_rules.clp` | physics | Chẩn đoán lỗi điện–từ (nhầm nối tiếp/song song; dùng cos thay sin; trừ thay vì cộng dòng tại nút). | Electricity/magnetism misconception diagnosis (series/parallel mix; cos instead of sin; subtracting junction currents). | `r-err-series-resistor-parallel-formula`, `r-err-magnetic-force-uses-cos`, `r-err-junction-subtract` | `KB/errors.cl` |
| `physics/waves/waves.clp` | physics | Vận tốc sóng, chu kỳ, con lắc đơn, sóng trên dây. | Wave speed, period, pendulum, string wave. | `r-wave-speed`, `r-wave-period`, `r-pendulum-period`, `r-string-wave-speed`, `r-young-fringe-spacing`, `r-standing-wave-frequency`, `r-doppler-observer`, `r-path-difference` | `KB/waves.cl` |
| `physics/waves/error_rules.clp` | physics | Lỗi sóng (công thức vận tốc ngược). | Wave misconception diagnosis. | `r-err-wave-speed-inverted` | `KB/errors.cl` |
| `physics/optics/optics.clp` | physics | Khúc xạ Snell, thấu kính mỏng, phóng đại. | Snell, thin lens, magnification. | `r-snell-law`, `r-thin-lens`, `r-magnification`, `r-critical-angle`, `r-lens-power`, `r-mirror-equation` | `KB/optics.cl` |
| `physics/optics/error_rules.clp` | physics | Lỗi quang học (đảo tỉ số chiết suất). | Optics misconception diagnosis. | `r-err-snell-index-inverted` | `KB/errors.cl` |
| `math/geometry_algebra.clp` | math | Hình học & đại số: Pytago, phương trình bậc nhất. | Geometry/algebra: Pythagoras, linear equation. | `r-math-pythagoras-hypotenuse`, `r-math-linear-equation` | PyANDES extension |
| `chemistry/stoichiometry.clp` | chemistry | Tỉ lượng & nồng độ: số mol từ khối lượng, nồng độ mol. | Stoichiometry and molarity. | `r-chem-moles-from-mass`, `r-chem-molarity` | PyANDES extension |

---

## 3. Trạng thái chuyên đề / Topic status

Đã hoàn tất toàn bộ chuyên đề Vật lý theo cấu trúc: `mechanics/` (vectors, kinematics, dynamics, work_energy, momentum_impulse, circular_motion, gravitation, hooke, rotational, error_rules), `fluids/`, `electricity/` (circuits, electrostatics, magnetism, error_rules), `waves/`, `optics/`. Tổng cộng **106 luật Vật lý** (96 luật suy diễn + 10 luật chẩn đoán lỗi), chưa kể `physics_templates.clp`.

Mở rộng tiếp theo (ngoài Vật lý): thêm chuyên đề Toán/Hóa theo cùng khuôn, không cần sửa engine.

---

## 4. Quy ước header / Header convention

Mỗi `.clp` mở đầu bằng block comment tiếng Anh:

```clips
;;; ============================================================================
;;; PyANDES KB -- <Topic> rule set (CLIPSpy IF-THEN)
;;; Purpose : <what problems this set solves>
;;; Source  : mapped from Andes `KB/<file>.cl`
;;; Rules   : <rule ids / principles covered>
;;; Order   : loaded after `general/` + `physics_templates.clp`
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`
;;; ============================================================================
```

Lý do chỉ tiếng Anh: test i18n-clean quét toàn bộ `.clp` để chặn ký tự tiếng Việt, tránh lẫn ngôn ngữ hiển thị vào mã luật.