;;; ============================================================================
;;; PyANDES KB -- Dynamics rule set (CLIPSpy IF-THEN)
;;; Purpose : Newton's laws, gravity, weight, normal force, kinetic friction and
;;;           inclined-plane motion.
;;; Source  : mapped from Andes `KB/dynamics.cl`.
;;; Rules   : r-default-gravity-field, r-applied-force-vector,
;;;           r-newton2-horizontal-frictionless, r-weight-force,
;;;           r-normal-and-friction-horizontal, r-newton2-horizontal-with-friction,
;;;           r-incline-frictionless, r-incline-with-friction.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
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

(defrule r-atwood-acceleration
   "Atwood machine acceleration: a = (m1 - m2) * g / (m1 + m2)"
   (given (symbol "m1"))
   (given (symbol "m2"))
   (given (symbol "g"))
   (goal (symbol "a"))
   (not (equation-derived (id "atwood_a")))
   =>
   (assert (equation-derived
      (id "atwood_a")
      (principle-key "kb.p.atwood")
      (expr "a = (m1 - m2) * g / (m1 + m2)")
      (rule "r-atwood-acceleration")
      (deps "a" "m1" "m2" "g")
      (hint-key "kb.hint.atwood")))
   (assert (trace-step
      (rule "r-atwood-acceleration")
      (principle-key "kb.p.atwood")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=a = (m1 - m2) * g / (m1 + m2)"))))

(defrule r-atwood-tension
   "Atwood machine tension: T = 2 * m1 * m2 * g / (m1 + m2)"
   (given (symbol "m1"))
   (given (symbol "m2"))
   (given (symbol "g"))
   (goal (symbol "T"))
   (not (equation-derived (id "atwood_t")))
   =>
   (assert (equation-derived
      (id "atwood_t")
      (principle-key "kb.p.atwood")
      (expr "T = 2 * m1 * m2 * g / (m1 + m2)")
      (rule "r-atwood-tension")
      (deps "T" "m1" "m2" "g")
      (hint-key "kb.hint.atwood")))
   (assert (trace-step
      (rule "r-atwood-tension")
      (principle-key "kb.p.atwood")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=T = 2 * m1 * m2 * g / (m1 + m2)"))))
