# PyANDES — Báo cáo Đánh giá Cơ sở Tri thức

- Thư mục KB: `pyandes/kb`
- Số bài đánh giá: **15**
- Sinh tự động bởi: `python -m pyandes.evaluate --write`

## 1. Năm tiêu chí chất lượng

| # | Tiêu chí | Điểm | Đạt | Chi tiết |
|---|---|---|---|---|
| 1 | Tính đúng đắn | 100% | ✅ | 15/15 bài khớp đáp số |
| 2 | Độ phủ | 100% | ✅ | 15/15 bài suy diễn được |
| 3 | Nhất quán & Dừng | 100% | ✅ | 15/15 đồ thị hợp lệ |
| 4 | Không dư thừa | 100% | ✅ | Không trùng tên luật/id |
| 5 | Mô-đun & Tách ngôn ngữ | 100% | ✅ | CLP thuần tiếng Anh; đủ khóa VI/EN |

## 2. Kết quả từng bài

| Bài | Môn | Suy diễn | Đáp số | Kỳ vọng | Đúng | Nhất quán |
|---|---|---|---|---|---|---|
| `chem_molarity` | chemistry | ✓ | 0.4 | 0.4 | ✓ | ✓ |
| `circuit_parallel` | physics | ✓ | 9 | 9 | ✓ | ✓ |
| `circuit_series` | physics | ✓ | 2 | 2 | ✓ | ✓ |
| `electrostatic_coulomb` | physics | ✓ | 1.8 | 1.8 | ✓ | ✓ |
| `energy_drop` | physics | ✓ | 9.899 | 9.9 | ✓ | ✓ |
| `fluid_buoyancy` | physics | ✓ | 19.6 | 19.6 | ✓ | ✓ |
| `fma` | physics | ✓ | 5 | 5 | ✓ | ✓ |
| `incline` | physics | ✓ | 4.9 | 4.9 | ✓ | ✓ |
| `magnetic_force` | physics | ✓ | 0.15 | 0.15 | ✓ | ✓ |
| `math_pythagoras` | math | ✓ | 5 | 5 | ✓ | ✓ |
| `momentum_collision` | physics | ✓ | 1 | 1 | ✓ | ✓ |
| `newton_friction` | physics | ✓ | 4.04 | 4.04 | ✓ | ✓ |
| `optics_snell` | physics | ✓ | 19.47 | 19.47 | ✓ | ✓ |
| `vec1ay` | physics | ✓ | 163.8 | 163.8 | ✓ | ✓ |
| `wave_speed` | physics | ✓ | 100 | 100 | ✓ | ✓ |

## 3. Độ phủ luật so với bộ đề mẫu

- Tệp luật: **23**
- Tổng luật khai báo: **98** (phát vết: 91, chẩn đoán lỗi: 6)
- Luật đã kích hoạt trên bộ đề: **21**
- Luật chưa phủ bởi bộ đề mẫu (70): `r-absolute-pressure`, `r-angular-acceleration`, `r-angular-momentum`, `r-angular-velocity`, `r-atwood-acceleration`, `r-atwood-tension`, `r-bernoulli-general`, `r-bernoulli-horizontal`, `r-capacitance-parallel-plate`, `r-capacitor-charge`, `r-capacitor-energy`, `r-capacitors-parallel`, `r-capacitors-series`, `r-centripetal-acceleration`, `r-centripetal-force`, `r-centripetal-force-omega`, `r-circular-speed`, `r-continuity`, `r-critical-angle`, `r-doppler-observer`, `r-elastic-collision-v1f`, `r-elastic-collision-v2f`, `r-electric-field-point`, `r-electric-potential`, `r-electric-potential-energy`, `r-electric-power`, `r-escape-velocity`, `r-faraday-law`, `r-flow-rate`, `r-general-direct-proportion`, `r-gravitational-potential-energy`, `r-hooke-law`, `r-hydrostatic-gauge`, `r-impulse-definition`, `r-incline-with-friction`, `r-kinematics-displacement-time`, `r-kinematics-velocity-displacement`, `r-kinematics-velocity-time`, `r-kinetic-energy`, `r-kirchhoff-junction`, `r-lens-power`, `r-magnetic-field-wire`, `r-magnetic-flux`, `r-magnetic-force-charge`, `r-magnification`, `r-math-linear-equation`, `r-mechanical-power`, `r-mirror-equation`, `r-momentum-definition`, `r-motional-emf`, `r-newton-gravitation`, `r-ohm-law-single`, `r-orbital-velocity`, `r-path-difference`, `r-pendulum-period`, `r-pressure-definition`, `r-projectile-velocity-x`, `r-projectile-velocity-y`, `r-rotational-kinetic-energy`, `r-solenoid-field`, `r-spring-potential-energy`, `r-standing-wave-frequency`, `r-string-wave-speed`, `r-thin-lens`, `r-torque`, `r-uniform-field-voltage`, `r-wave-period`, `r-work-constant-force`, `r-work-energy-theorem`, `r-young-fringe-spacing`

