;;; ============================================================================
;;; PyAndes Knowledge Base -- Generalized Mechanics Rule Set (CLIPSpy IF-THEN)
;;; Principled body-forces-surface rules mapped from Andes `KB/dynamics.cl`,
;;; `KB/vectors.cl`, and `KB/kinematics.cl`.
;;; Variable symbols are bound dynamically from ontology templates rather than
;;; hardcoded names; all user-facing prose is resolved via `data/i18n/*.json`.
;;; ============================================================================

;;; --------------------------------------------------------------------------
;;; 0. ONTOLOGY HELPERS (GRAVITY FIELD)
;;; --------------------------------------------------------------------------

(defrule r-default-gravity-field
   "Assert a standard gravity field whenever g is given without an explicit gravity-field fact"
   (given (symbol "g"))
   (not (gravity-field))
   =>
   (assert (gravity-field (symbol "g") (weight-var "P"))))

;;; --------------------------------------------------------------------------
;;; 1. HORIZONTAL DYNAMICS (FRICTIONLESS -- VARIABLE-AGNOSTIC)
;;; --------------------------------------------------------------------------

(defrule r-applied-force-vector
   "Infer required applied force vector on the FBD"
   (applied-force (symbol ?f) (direction ?dir))
   (not (vector-goal (symbol ?f)))
   =>
   (bind ?dir-str (str-cat ?dir))
   (assert (vector-goal
      (symbol ?f)
      (quantity-kind "force")
      (direction ?dir-str)
      (optional no)
      (rule "r-applied-force-vector")
      (hint-key "kb.hint.vec_applied")
      (hint-params (str-cat "sym=" ?f) (str-cat "dir=" ?dir-str))))
   (assert (trace-step
      (rule "r-applied-force-vector")
      (principle-key "kb.p.fbd")
      (detail-key "kb.trace.vec_required")
      (detail-params (str-cat "sym=" ?f) (str-cat "dir=" ?dir-str)))))

(defrule r-newton2-horizontal-frictionless
   "Newton's Second Law along frictionless horizontal axis: F = m * a"
   (surface (kind horizontal) (has-friction no))
   (applied-force (symbol ?f))
   (body (mass-var ?m) (accel-var ?a))
   (given (symbol ?f))
   (given (symbol ?m))
   (goal (symbol ?a))
   (not (equation-derived (id "newton2_x")))
   =>
   (bind ?eq (str-cat ?f " = " ?m " * " ?a))
   (assert (equation-derived
      (id "newton2_x")
      (principle-key "kb.p.newton2_x")
      (expr ?eq)
      (rule "r-newton2-horizontal-frictionless")
      (deps ?f ?m ?a)
      (hint-key "kb.hint.newton2_x")
      (hint-params (str-cat "eq=" ?eq) (str-cat "f=" ?f) (str-cat "m=" ?m))))
   (assert (trace-step
      (rule "r-newton2-horizontal-frictionless")
      (principle-key "kb.p.newton2")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

;;; --------------------------------------------------------------------------
;;; 2. WEIGHT, NORMAL FORCE & KINETIC FRICTION (VARIABLE-AGNOSTIC)
;;; --------------------------------------------------------------------------

(defrule r-weight-force
   "Gravitational weight P = m * g whenever body mass and gravity field are present on a surface"
   (body (mass-var ?m))
   (gravity-field (symbol ?g) (weight-var ?p))
   (given (symbol ?m))
   (given (symbol ?g))
   (surface (kind ?sk))
   (test (or (eq ?sk inclined) (eq ?sk horizontal)))
   (not (equation-derived (id "weight")))
   =>
   (bind ?eq (str-cat ?p " = " ?m " * " ?g))
   (assert (vector-goal
      (symbol ?p)
      (quantity-kind "force")
      (direction "down")
      (optional (if (eq ?sk inclined) then no else yes))
      (rule "r-weight-force")
      (hint-key "kb.hint.vec_weight")
      (hint-params (str-cat "sym=" ?p))))
   (assert (equation-derived
      (id "weight")
      (principle-key "kb.p.weight")
      (expr ?eq)
      (rule "r-weight-force")
      (deps ?p ?m ?g)
      (hint-key "kb.hint.weight")
      (hint-params (str-cat "eq=" ?eq))))
   (assert (trace-step
      (rule "r-weight-force")
      (principle-key "kb.p.weight")
      (detail-key "kb.trace.eq_weight")
      (detail-params (str-cat "eq=" ?eq)))))

(defrule r-normal-and-friction-horizontal
   "Vertical equilibrium N = P and kinetic friction f = mu * N on horizontal plane"
   (surface (kind horizontal) (has-friction yes) (mu-var ?mu) (normal-var ?n) (friction-var ?fms))
   (gravity-field (weight-var ?p))
   (given (symbol ?mu))
   (equation-derived (id "weight"))
   (not (equation-derived (id "friction_x")))
   =>
   (bind ?norm-eq (str-cat ?n " = " ?p))
   (bind ?fric-eq (str-cat ?fms " = " ?mu " * " ?n))
   (assert (equation-derived
      (id "normal_y")
      (principle-key "kb.p.normal_y")
      (expr ?norm-eq)
      (rule "r-normal-and-friction-horizontal")
      (deps ?n ?p)
      (hint-key "kb.hint.normal_y")
      (hint-params (str-cat "eq=" ?norm-eq))))
   (assert (equation-derived
      (id "friction_x")
      (principle-key "kb.p.kinetic_friction")
      (expr ?fric-eq)
      (rule "r-normal-and-friction-horizontal")
      (deps ?fms ?mu ?n)
      (hint-key "kb.hint.friction_x")
      (hint-params (str-cat "eq=" ?fric-eq) (str-cat "mu=" ?mu))))
   (assert (trace-step
      (rule "r-normal-and-friction-horizontal")
      (principle-key "kb.p.normal_friction")
      (detail-key "kb.trace.normal_friction")
      (detail-params (str-cat "eq=" ?fric-eq)))))

(defrule r-newton2-horizontal-with-friction
   "Newton's Second Law along horizontal axis with kinetic friction: F - f = m * a"
   (surface (kind horizontal) (has-friction yes) (friction-var ?fms))
   (applied-force (symbol ?f))
   (body (mass-var ?m) (accel-var ?a))
   (equation-derived (id "friction_x"))
   (goal (symbol ?a))
   (not (equation-derived (id "newton2_x_friction")))
   =>
   (bind ?eq (str-cat ?f " - " ?fms " = " ?m " * " ?a))
   (assert (equation-derived
      (id "newton2_x_friction")
      (principle-key "kb.p.newton2_x_friction")
      (expr ?eq)
      (rule "r-newton2-horizontal-with-friction")
      (deps ?f ?fms ?m ?a)
      (hint-key "kb.hint.newton2_x_friction")
      (hint-params (str-cat "eq=" ?eq) (str-cat "f=" ?f) (str-cat "m=" ?m))))
   (assert (trace-step
      (rule "r-newton2-horizontal-with-friction")
      (principle-key "kb.p.newton2_x_friction")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

;;; --------------------------------------------------------------------------
;;; 3. INCLINED PLANE (FRICTIONLESS & WITH FRICTION -- VARIABLE-AGNOSTIC)
;;; --------------------------------------------------------------------------

(defrule r-incline-frictionless
   "Frictionless inclined plane: m * a = P * sin(alpha)"
   (surface (kind inclined) (has-friction no) (angle-var ?alpha))
   (body (mass-var ?m) (accel-var ?a))
   (gravity-field (symbol ?g) (weight-var ?p))
   (given (symbol ?alpha))
   (given (symbol ?g))
   (equation-derived (id "weight"))
   (goal (symbol ?a))
   (not (equation-derived (id "newton2_incline")))
   =>
   (bind ?eq (str-cat ?m " * " ?a " = " ?p " * sin(" ?alpha ")"))
   (assert (equation-derived
      (id "newton2_incline")
      (principle-key "kb.p.newton2_incline")
      (expr ?eq)
      (rule "r-incline-frictionless")
      (deps ?m ?a ?p ?alpha)
      (hint-key "kb.hint.incline_frictionless")
      (hint-params (str-cat "eq=" ?eq) (str-cat "alpha=" ?alpha))))
   (assert (trace-step
      (rule "r-incline-frictionless")
      (principle-key "kb.p.newton2_incline")
      (detail-key "kb.trace.incline_frictionless")
      (detail-params (str-cat "eq=" ?eq) (str-cat "alpha=" ?alpha)))))

(defrule r-incline-with-friction
   "Inclined plane with kinetic friction: N = P*cos(alpha), f = mu*N, m*a = P*sin(alpha) - f"
   (surface (kind inclined) (has-friction yes) (angle-var ?alpha) (mu-var ?mu) (normal-var ?n) (friction-var ?fms))
   (body (mass-var ?m) (accel-var ?a))
   (gravity-field (weight-var ?p))
   (given (symbol ?alpha))
   (given (symbol ?mu))
   (equation-derived (id "weight"))
   (goal (symbol ?a))
   (not (equation-derived (id "newton2_incline_f")))
   =>
   (assert (equation-derived
      (id "normal_incline")
      (principle-key "kb.p.normal_incline")
      (expr (str-cat ?n " = " ?p " * cos(" ?alpha ")"))
      (rule "r-incline-with-friction")
      (deps ?n ?p ?alpha)))
   (assert (equation-derived
      (id "friction_incline")
      (principle-key "kb.p.kinetic_friction")
      (expr (str-cat ?fms " = " ?mu " * " ?n))
      (rule "r-incline-with-friction")
      (deps ?fms ?mu ?n)))
   (assert (equation-derived
      (id "newton2_incline_f")
      (principle-key "kb.p.newton2_incline_f")
      (expr (str-cat ?m " * " ?a " = " ?p " * sin(" ?alpha ") - " ?fms))
      (rule "r-incline-with-friction")
      (deps ?m ?a ?p ?alpha ?fms)
      (hint-key "kb.hint.incline_friction")
      (hint-params (str-cat "alpha=" ?alpha) (str-cat "mu=" ?mu))))
   (assert (trace-step
      (rule "r-incline-with-friction")
      (principle-key "kb.p.newton2_incline_f")
      (detail-key "kb.trace.incline_friction"))))

;;; --------------------------------------------------------------------------
;;; 4. VECTOR PROJECTION (ANDES VEC1AY BENCHMARK)
;;; --------------------------------------------------------------------------

(defrule r-vector-projection-west-of-north
   "Displacement vector projection at angle theta west of north (+Oy)"
   (problem-scenario (kind vector-projection))
   (given (symbol "d"))
   (given (symbol "theta") (value ?th))
   (goal (symbol "dy"))
   (not (equation-derived (id "vec_proj_y")))
   =>
   (bind ?math-ang (+ 90.0 ?th))
   (assert (vector-goal
      (symbol "d")
      (quantity-kind "displacement")
      (direction "angle")
      (angle-deg ?math-ang)
      (angle-tol 25.0)
      (optional no)
      (rule "r-vector-projection-west-of-north")
      (hint-key "kb.hint.vec_proj_d")
      (hint-params (str-cat "angle=" ?math-ang))))
   (assert (equation-derived
      (id "vec_proj_y")
      (principle-key "kb.p.vec_proj_y")
      (expr "dy = d * cos(theta)")
      (rule "r-vector-projection-west-of-north")
      (deps "dy" "d" "theta")
      (hint-key "kb.hint.vec_proj_y")))
   (assert (trace-step
      (rule "r-vector-projection-west-of-north")
      (principle-key "kb.p.vec_proj")
      (detail-key "kb.trace.vec_proj_y")
      (detail-params (str-cat "angle=" ?math-ang)))))

;;; --------------------------------------------------------------------------
;;; 5. CONSTANT-ACCELERATION KINEMATICS (MAPPED FROM KB/kinematics.cl)
;;; --------------------------------------------------------------------------

(defrule r-kinematics-velocity-time
   "Constant acceleration velocity-time relation: v = v0 + a * t"
   (given (symbol "v0"))
   (given (symbol "a"))
   (given (symbol "t"))
   (goal (symbol "v"))
   (not (equation-derived (id "kin_v")))
   =>
   (assert (equation-derived
      (id "kin_v")
      (principle-key "kb.p.kinematics")
      (expr "v = v0 + a * t")
      (rule "r-kinematics-velocity-time")
      (deps "v" "v0" "a" "t")
      (hint-key "kb.hint.kin_v")))
   (assert (trace-step
      (rule "r-kinematics-velocity-time")
      (principle-key "kb.p.kinematics")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v = v0 + a * t"))))

(defrule r-kinematics-displacement-time
   "Constant acceleration displacement-time relation: s = v0 * t + 0.5 * a * t^2"
   (given (symbol "v0"))
   (given (symbol "a"))
   (given (symbol "t"))
   (goal (symbol "s"))
   (not (equation-derived (id "kin_s")))
   =>
   (assert (equation-derived
      (id "kin_s")
      (principle-key "kb.p.kinematics")
      (expr "s = v0 * t + 0.5 * a * t^2")
      (rule "r-kinematics-displacement-time")
      (deps "s" "v0" "a" "t")
      (hint-key "kb.hint.kin_s")))
   (assert (trace-step
      (rule "r-kinematics-displacement-time")
      (principle-key "kb.p.kinematics")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=s = v0 * t + 0.5 * a * t^2"))))

(defrule r-kinematics-velocity-displacement
   "Time-independent kinematics relation: v^2 - v0^2 = 2 * a * s"
   (given (symbol "v0"))
   (given (symbol "a"))
   (given (symbol "s"))
   (goal (symbol "v"))
   (not (equation-derived (id "kin_v2")))
   =>
   (assert (equation-derived
      (id "kin_v2")
      (principle-key "kb.p.kinematics")
      (expr "v^2 - v0^2 = 2 * a * s")
      (rule "r-kinematics-velocity-displacement")
      (deps "v" "v0" "a" "s")
      (hint-key "kb.hint.kin_v2")))
   (assert (trace-step
      (rule "r-kinematics-velocity-displacement")
      (principle-key "kb.p.kinematics")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v^2 - v0^2 = 2 * a * s"))))
