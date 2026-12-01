;;; ============================================================================
;;; PyAndes Knowledge Base — Tập luật chuyên gia Cơ học (CLIPSpy IF-THEN)
;;; Rút gọn và Việt hóa theo tư duy `KB/dynamics.cl`, `KB/vectors.cl`, `KB/kinematics.cl`
;;; ============================================================================

;;; --------------------------------------------------------------------------
;;; 1. ĐỘNG LỰC HỌC NGANG (KHÔNG MA SÁT)
;;; --------------------------------------------------------------------------

(defrule r-applied-force-vector
   "Suy diễn yêu cầu vẽ vectơ lực kéo tác dụng lên vật"
   (applied-force (symbol ?f) (direction ?dir))
   (not (vector-goal (symbol ?f)))
   =>
   (bind ?dir-str (str-cat ?dir))
   (bind ?dir-vi (if (eq ?dir right) then "sang phải"
                  else (if (eq ?dir left) then "sang trái"
                  else (if (eq ?dir up) then "lên trên"
                  else (if (eq ?dir down) then "xuống dưới" else ?dir-str)))))
   (assert (vector-goal
      (symbol ?f)
      (quantity-kind "Lực")
      (direction ?dir-str)
      (optional no)
      (rule "r-applied-force-vector")
      (hint1 "Xác định ngoại lực kéo tác dụng lên vật theo phương chuyển động.")
      (hint2 (str-cat "Chọn công cụ Vectơ bên trái và vẽ lực '" ?f "' theo chiều chuyển động."))
      (hint3 (str-cat "Vẽ vectơ lực ký hiệu '" ?f "' hướng " ?dir-vi "."))))
   (assert (trace-step
      (rule "r-applied-force-vector")
      (principle "Sơ đồ phân tích lực (FBD)")
      (detail (str-cat "Suy diễn vectơ bắt buộc: " ?f " (hướng " ?dir-vi ")")))))

(defrule r-newton2-horizontal-frictionless
   "Định luật II Newton theo phương ngang không ma sát: F = m * a"
   (problem-scenario (kind horizontal-pull))
   (surface (kind horizontal) (has-friction no))
   (applied-force (symbol ?f))
   (body (mass-var ?m))
   (given (symbol ?f))
   (given (symbol ?m))
   (goal (symbol "a"))
   (not (equation-derived (id "newton2_x")))
   =>
   (bind ?eq (str-cat ?f " = " ?m " * a"))
   (assert (equation-derived
      (id "newton2_x")
      (principle "Định luật II Newton (phương ngang)")
      (expr ?eq)
      (rule "r-newton2-horizontal-frictionless")
      (deps ?f ?m "a")
      (hint1 "Định luật II Newton liên hệ giữa hợp lực F, khối lượng m và gia tốc a như thế nào?")
      (hint2 "Vì bỏ qua ma sát, hợp lực theo phương ngang chính là F: F = m * a.")
      (hint3 (str-cat "Nhập phương trình '" ?eq "' (hoặc 'a = " ?f " / " ?m "')."))))
   (assert (trace-step
      (rule "r-newton2-horizontal-frictionless")
      (principle "Định luật II Newton")
      (detail (str-cat "Thiết lập phương trình: " ?eq)))))

;;; --------------------------------------------------------------------------
;;; 2. ĐỘNG LỰC HỌC NGANG CÓ MA SÁT TRƯỢT (ĐA PHƯƠNG TRÌNH)
;;; --------------------------------------------------------------------------

(defrule r-weight-force
   "Trọng lực P = m * g khi bài toán có khối lượng m và gia tốc trọng trường g"
   (body (mass-var ?m))
   (given (symbol ?m))
   (given (symbol "g"))
   (surface (kind ?sk))
   (test (or (eq ?sk inclined) (eq ?sk horizontal)))
   (not (equation-derived (id "weight")))
   =>
   (bind ?eq (str-cat "P = " ?m " * g"))
   (assert (vector-goal
      (symbol "P")
      (quantity-kind "Lực")
      (direction "down")
      (optional (if (eq ?sk inclined) then no else yes))
      (rule "r-weight-force")
      (hint1 "Trọng lực P tác dụng lên vật có phương chiều thế nào?")
      (hint2 "Trọng lực P luôn hướng thẳng đứng xuống dưới.")
      (hint3 "Vẽ vectơ ký hiệu 'P' hướng thẳng đứng xuống dưới.")))
   (assert (equation-derived
      (id "weight")
      (principle "Công thức Trọng lực")
      (expr ?eq)
      (rule "r-weight-force")
      (deps "P" ?m "g")
      (hint1 "Trọng lực P liên hệ với khối lượng m và g như thế nào?")
      (hint2 "Công thức trọng lực: P = m * g.")
      (hint3 (str-cat "Viết phương trình '" ?eq "'."))))
   (assert (trace-step
      (rule "r-weight-force")
      (principle "Trọng lực")
      (detail (str-cat "Thiết lập phương trình trọng lực: " ?eq)))))

(defrule r-normal-and-friction-horizontal
   "Phản lực N = P và lực ma sát trượt f_ms = mu * N trên mặt phẳng ngang"
   (problem-scenario (kind horizontal-pull))
   (surface (kind horizontal) (has-friction yes) (mu-var ?mu))
   (given (symbol ?mu))
   (equation-derived (id "weight"))
   (not (equation-derived (id "friction_x")))
   =>
   (assert (equation-derived
      (id "normal_y")
      (principle "Cân bằng lực theo phương thẳng đứng Oy")
      (expr "N = P")
      (rule "r-normal-and-friction-horizontal")
      (deps "N" "P")
      (hint1 "Theo phương thẳng đứng, vật không chuyển động nên phản lực N bằng lực nào?")
      (hint2 "N - P = 0 suy ra N = P = m * g.")
      (hint3 "Nhập phương trình 'N = P' (hoặc 'N = m * g').")))
   (assert (equation-derived
      (id "friction_x")
      (principle "Định luật lực ma sát trượt")
      (expr (str-cat "f_ms = " ?mu " * N"))
      (rule "r-normal-and-friction-horizontal")
      (deps "f_ms" ?mu "N")
      (hint1 "Độ lớn lực ma sát trượt phụ thuộc hệ số ma sát và phản lực N thế nào?")
      (hint2 "Công thức ma sát trượt: f_ms = mu * N.")
      (hint3 (str-cat "Nhập phương trình 'f_ms = " ?mu " * N'."))))
   (assert (trace-step
      (rule "r-normal-and-friction-horizontal")
      (principle "Phản lực & Ma sát trượt")
      (detail (str-cat "Suy diễn: N = P và f_ms = " ?mu " * N")))))

(defrule r-newton2-horizontal-with-friction
   "Định luật II Newton theo phương ngang có ma sát: F - f_ms = m * a"
   (problem-scenario (kind horizontal-pull))
   (surface (kind horizontal) (has-friction yes))
   (applied-force (symbol ?f))
   (body (mass-var ?m))
   (equation-derived (id "friction_x"))
   (goal (symbol "a"))
   (not (equation-derived (id "newton2_x_friction")))
   =>
   (bind ?eq (str-cat ?f " - f_ms = " ?m " * a"))
   (assert (equation-derived
      (id "newton2_x_friction")
      (principle "Định luật II Newton (phương ngang có ma sát)")
      (expr ?eq)
      (rule "r-newton2-horizontal-with-friction")
      (deps ?f "f_ms" ?m "a")
      (hint1 "Chiếu các lực lên phương ngang: lực kéo cùng chiều, lực ma sát ngược chiều chuyển động.")
      (hint2 "Hợp lực ngang: F - f_ms = m * a (hoặc gộp thành a = (F - mu*m*g)/m).")
      (hint3 (str-cat "Nhập phương trình '" ?eq "' hoặc 'a = (" ?f " - mu * " ?m " * g) / " ?m "'."))))
   (assert (trace-step
      (rule "r-newton2-horizontal-with-friction")
      (principle "Định luật II Newton (có ma sát)")
      (detail (str-cat "Thiết lập phương trình: " ?eq)))))

;;; --------------------------------------------------------------------------
;;; 3. MẶT PHẲNG NGHIÊNG (KHÔNG MA SÁT & CÓ MA SÁT)
;;; --------------------------------------------------------------------------

(defrule r-incline-frictionless
   "Mặt phẳng nghiêng không ma sát: m * a = P * sin(alpha) và a = g * sin(alpha)"
   (problem-scenario (kind inclined-plane))
   (surface (kind inclined) (has-friction no) (angle-var ?alpha))
   (body (mass-var ?m))
   (given (symbol ?alpha))
   (given (symbol "g"))
   (equation-derived (id "weight"))
   (goal (symbol "a"))
   (not (equation-derived (id "newton2_incline")))
   =>
   (bind ?eq (str-cat ?m " * a = P * sin(" ?alpha ")"))
   (assert (equation-derived
      (id "newton2_incline")
      (principle "Định luật II Newton dọc mặt phẳng nghiêng")
      (expr ?eq)
      (rule "r-incline-frictionless")
      (deps ?m "a" "P" ?alpha)
      (hint1 "Thành phần trọng lực kéo vật trượt xuống dọc mặt phẳng nghiêng góc α là gì?")
      (hint2 "P_x = P * sin(α) = m * g * sin(α), suy ra a = g * sin(α).")
      (hint3 (str-cat "Nhập phương trình 'a = g * sin(" ?alpha ")' hoặc '" ?eq "'."))))
   (assert (trace-step
      (rule "r-incline-frictionless")
      (principle "Định luật II Newton trên mặt phẳng nghiêng")
      (detail (str-cat "Thiết lập: " ?eq " (tương đương a = g * sin(" ?alpha "))")))))

(defrule r-incline-with-friction
   "Mặt phẳng nghiêng có ma sát: N = P*cos(alpha), f_ms = mu*N, m*a = P*sin(alpha) - f_ms"
   (problem-scenario (kind inclined-plane))
   (surface (kind inclined) (has-friction yes) (angle-var ?alpha) (mu-var ?mu))
   (body (mass-var ?m))
   (given (symbol ?alpha))
   (given (symbol ?mu))
   (equation-derived (id "weight"))
   (goal (symbol "a"))
   (not (equation-derived (id "newton2_incline_f")))
   =>
   (assert (equation-derived
      (id "normal_incline")
      (principle "Cân bằng lực vuông góc mặt phẳng nghiêng")
      (expr (str-cat "N = P * cos(" ?alpha ")"))
      (rule "r-incline-with-friction")
      (deps "N" "P" ?alpha)))
   (assert (equation-derived
      (id "friction_incline")
      (principle "Lực ma sát trượt")
      (expr (str-cat "f_ms = " ?mu " * N"))
      (rule "r-incline-with-friction")
      (deps "f_ms" ?mu "N")))
   (assert (equation-derived
      (id "newton2_incline_f")
      (principle "Định luật II Newton dọc mặt phẳng nghiêng có ma sát")
      (expr (str-cat ?m " * a = P * sin(" ?alpha ") - f_ms"))
      (rule "r-incline-with-friction")
      (deps ?m "a" "P" ?alpha "f_ms")
      (hint1 "Trên mặt phẳng nghiêng có ma sát, lực kéo xuống là P*sin(α), lực cản là f_ms = μ*N.")
      (hint2 "Chiếu hai trục: N = m*g*cos(α) và m*a = m*g*sin(α) - μ*N.")
      (hint3 (str-cat "Nhập 'a = g * (sin(" ?alpha ") - " ?mu " * cos(" ?alpha "))'."))))
   (assert (trace-step
      (rule "r-incline-with-friction")
      (principle "Mặt phẳng nghiêng có ma sát")
      (detail "Suy diễn hệ 3 phương trình: N, f_ms, Newton II dọc mặt nghiêng"))))

;;; --------------------------------------------------------------------------
;;; 4. PHÂN TÍCH VECTƠ ĐỘ DỜI (MẪU ANDES VEC1AY)
;;; --------------------------------------------------------------------------

(defrule r-vector-projection-west-of-north
   "Phân tích vectơ độ dời lệch góc theta về phía Tây so với hướng Bắc (+Oy)"
   (problem-scenario (kind vector-projection))
   (given (symbol "d"))
   (given (symbol "theta") (value ?th))
   (goal (symbol "dy"))
   (not (equation-derived (id "vec_proj_y")))
   =>
   (bind ?math-ang (+ 90.0 ?th))
   (assert (vector-goal
      (symbol "d")
      (quantity-kind "Độ dời")
      (direction "angle")
      (angle-deg ?math-ang)
      (angle-tol 25.0)
      (optional no)
      (rule "r-vector-projection-west-of-north")
      (hint1 "Vectơ độ dời d nằm ở góc phần tư thứ hai (lệch sang trái so với hướng Bắc +Oy).")
      (hint2 (str-cat "Vẽ vectơ độ dời 'd' tạo góc khoảng " ?math-ang "° so với trục +Ox."))
      (hint3 "Chọn công cụ Vectơ, ký hiệu 'd', kéo chếch lên trên-trái.")))
   (assert (equation-derived
      (id "vec_proj_y")
      (principle "Chiếu vectơ lên trục tọa độ Oy")
      (expr "dy = d * cos(theta)")
      (rule "r-vector-projection-west-of-north")
      (deps "dy" "d" "theta")
      (hint1 "Góc θ đo so với hướng Bắc (+Oy), tức là kề trục Oy hay Ox?")
      (hint2 "Vì θ kề trục +Oy, thành phần chiếu lên Oy là dy = d * cos(theta).")
      (hint3 "Nhập phương trình 'dy = d * cos(theta)'.")))
   (assert (trace-step
      (rule "r-vector-projection-west-of-north")
      (principle "Phân tích vectơ")
      (detail (str-cat "Suy diễn vectơ d (góc " ?math-ang "°) và phương trình dy = d * cos(theta)")))))

;;; --------------------------------------------------------------------------
;;; 5. ĐỘNG HỌC BIẾN ĐỔI ĐỀU (MỞ RỘNG TỪ KB/kinematics.cl)
;;; --------------------------------------------------------------------------

(defrule r-kinematics-velocity-time
   "Công thức vận tốc chuyển động thẳng biến đổi đều: v = v0 + a * t"
   (given (symbol "v0"))
   (given (symbol "a"))
   (given (symbol "t"))
   (goal (symbol "v"))
   (not (equation-derived (id "kin_v")))
   =>
   (assert (equation-derived
      (id "kin_v")
      (principle "Động học thẳng biến đổi đều")
      (expr "v = v0 + a * t")
      (rule "r-kinematics-velocity-time")
      (deps "v" "v0" "a" "t")
      (hint1 "Vận tốc tại thời điểm t liên hệ với v0, a, t theo công thức nào?")
      (hint2 "Công thức vận tốc: v = v0 + a * t.")
      (hint3 "Nhập phương trình 'v = v0 + a * t'.")))
   (assert (trace-step
      (rule "r-kinematics-velocity-time")
      (principle "Động học thẳng biến đổi đều")
      (detail "Thiết lập phương trình: v = v0 + a * t"))))

