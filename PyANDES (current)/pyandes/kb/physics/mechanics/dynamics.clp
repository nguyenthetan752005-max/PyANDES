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
   (not (multi-body))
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
   (not (multi-body))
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
   (not (multi-body))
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
   (not (multi-body))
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
   (not (multi-body))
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
   (not (multi-body))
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
   (problem-scenario (kind atwood))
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
   (problem-scenario (kind atwood))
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

;;; --------------------------------------------------------------------------
;;; 4. MULTI-BODY (OPTIONAL) -- per-body equations with unique ids.
;;;    Only active when a problem asserts `(multi-body)` (+ `force-on-body`).
;;;    Legacy single-body rules are disabled via `(not (multi-body))`, so the
;;;    default one-body behaviour (and its ids) is unchanged.
;;; --------------------------------------------------------------------------

(defrule r-weight-force-multi
   "Per-body weight P_<body> = m * g for multi-body problems"
   (multi-body)
   (body (name ?b) (mass-var ?m) (weight-var ?p))
   (gravity-field (symbol ?g))
   (given (symbol ?m))
   (given (symbol ?g))
   (surface (kind ?sk))
   (test (or (eq ?sk inclined) (eq ?sk horizontal)))
   (not (solved-body (rule "weight") (body ?b)))
   =>
   (bind ?wid (str-cat "weight_" ?b))
   (bind ?eq (str-cat ?p " = " ?m " * " ?g))
   (assert (equation-derived
      (id ?wid)
      (principle-key "kb.p.weight")
      (expr ?eq)
      (rule "r-weight-force-multi")
      (deps ?p ?m ?g)
      (hint-key "kb.hint.weight")
      (hint-params (str-cat "eq=" ?eq))))
   (assert (trace-step
      (rule "r-weight-force-multi")
      (principle-key "kb.p.weight")
      (detail-key "kb.trace.eq_weight")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-body (rule "weight") (body ?b))))

(defrule r-newton2-horizontal-frictionless-multi
   "Per-body Newton II on frictionless horizontal surface: F_b = m_b * a_b"
   (multi-body)
   (surface (kind horizontal) (has-friction no))
   (force-on-body (force ?f) (body ?b))
   (applied-force (symbol ?f))
   (body (name ?b) (mass-var ?m) (accel-var ?a))
   (given (symbol ?f))
   (given (symbol ?m))
   (goal (symbol ?a))
   (not (solved-body (rule "newton2_x") (body ?b)))
   =>
   (bind ?wid (str-cat "newton2_x_" ?b))
   (bind ?eq (str-cat ?f " = " ?m " * " ?a))
   (assert (equation-derived
      (id ?wid)
      (principle-key "kb.p.newton2_x")
      (expr ?eq)
      (rule "r-newton2-horizontal-frictionless-multi")
      (deps ?f ?m ?a)
      (hint-key "kb.hint.newton2_x")
      (hint-params (str-cat "eq=" ?eq) (str-cat "f=" ?f) (str-cat "m=" ?m))))
   (assert (trace-step
      (rule "r-newton2-horizontal-frictionless-multi")
      (principle-key "kb.p.newton2")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-body (rule "newton2_x") (body ?b))))

(defrule r-normal-and-friction-horizontal-multi
   "Per-body N = P and f = mu*N on horizontal plane (multi-body)"
   (multi-body)
   (surface (kind horizontal) (has-friction yes) (mu-var ?mu))
   (body (name ?b) (mass-var ?m) (weight-var ?p) (normal-var ?n) (friction-var ?fk))
   (solved-body (rule "weight") (body ?b))
   (given (symbol ?mu))
   (given (symbol ?m))
   (not (solved-body (rule "normal") (body ?b)))
   =>
   (bind ?neq (str-cat ?n " = " ?p))
   (bind ?feq (str-cat ?fk " = " ?mu " * " ?n))
   (assert (equation-derived
      (id (str-cat "normal_y_" ?b))
      (principle-key "kb.p.normal_y")
      (expr ?neq)
      (rule "r-normal-and-friction-horizontal-multi")
      (deps ?n ?p)
      (hint-key "kb.hint.normal_y")
      (hint-params (str-cat "eq=" ?neq))))
   (assert (equation-derived
      (id (str-cat "friction_x_" ?b))
      (principle-key "kb.p.kinetic_friction")
      (expr ?feq)
      (rule "r-normal-and-friction-horizontal-multi")
      (deps ?fk ?mu ?n)
      (hint-key "kb.hint.friction_x")
      (hint-params (str-cat "eq=" ?feq) (str-cat "mu=" ?mu))))
   (assert (trace-step
      (rule "r-normal-and-friction-horizontal-multi")
      (principle-key "kb.p.normal_friction")
      (detail-key "kb.trace.normal_friction")
      (detail-params (str-cat "eq=" ?feq))))
   (assert (solved-body (rule "normal") (body ?b))))

(defrule r-newton2-horizontal-with-friction-multi
   "Per-body Newton II on horizontal surface with kinetic friction: F - f = m * a (multi-body)"
   (multi-body)
   (surface (kind horizontal) (has-friction yes))
   (force-on-body (force ?f) (body ?b))
   (applied-force (symbol ?f))
   (body (name ?b) (mass-var ?m) (accel-var ?a) (friction-var ?fk))
   (solved-body (rule "normal") (body ?b))
   (given (symbol ?f))
   (given (symbol ?m))
   (goal (symbol ?a))
   (not (solved-body (rule "newton2_x_friction") (body ?b)))
   =>
   (bind ?eq (str-cat ?f " - " ?fk " = " ?m " * " ?a))
   (assert (equation-derived
      (id (str-cat "newton2_x_friction_" ?b))
      (principle-key "kb.p.newton2_x_friction")
      (expr ?eq)
      (rule "r-newton2-horizontal-with-friction-multi")
      (deps ?f ?fk ?m ?a)
      (hint-key "kb.hint.newton2_x_friction")
      (hint-params (str-cat "eq=" ?eq) (str-cat "f=" ?f) (str-cat "m=" ?m))))
   (assert (trace-step
      (rule "r-newton2-horizontal-with-friction-multi")
      (principle-key "kb.p.newton2_x_friction")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-body (rule "newton2_x_friction") (body ?b))))

(defrule r-incline-frictionless-multi
   "Per-body frictionless incline: m * a = P * sin(alpha) (multi-body)"
   (multi-body)
   (surface (kind inclined) (has-friction no) (angle-var ?alpha))
   (body (name ?b) (mass-var ?m) (accel-var ?a) (weight-var ?p))
   (solved-body (rule "weight") (body ?b))
   (given (symbol ?alpha))
   (goal (symbol ?a))
   (not (solved-body (rule "incline") (body ?b)))
   =>
   (bind ?eq (str-cat ?m " * " ?a " = " ?p " * sin(" ?alpha ")"))
   (assert (equation-derived
      (id (str-cat "newton2_incline_" ?b))
      (principle-key "kb.p.newton2_incline")
      (expr ?eq)
      (rule "r-incline-frictionless-multi")
      (deps ?m ?a ?p ?alpha)
      (hint-key "kb.hint.incline_frictionless")
      (hint-params (str-cat "eq=" ?eq) (str-cat "alpha=" ?alpha))))
   (assert (trace-step
      (rule "r-incline-frictionless-multi")
      (principle-key "kb.p.newton2_incline")
      (detail-key "kb.trace.incline_frictionless")
      (detail-params (str-cat "eq=" ?eq) (str-cat "alpha=" ?alpha))))
   (assert (solved-body (rule "incline") (body ?b))))

(defrule r-incline-with-friction-multi
   "Per-body incline with friction: N = P*cos, f = mu*N, m*a = P*sin - f (multi-body)"
   (multi-body)
   (surface (kind inclined) (has-friction yes) (angle-var ?alpha) (mu-var ?mu))
   (body (name ?b) (mass-var ?m) (accel-var ?a) (weight-var ?p) (normal-var ?n) (friction-var ?fk))
   (solved-body (rule "weight") (body ?b))
   (given (symbol ?alpha))
   (given (symbol ?mu))
   (goal (symbol ?a))
   (not (solved-body (rule "incline_f") (body ?b)))
   =>
   (assert (equation-derived
      (id (str-cat "normal_incline_" ?b))
      (principle-key "kb.p.normal_incline")
      (expr (str-cat ?n " = " ?p " * cos(" ?alpha ")"))
      (rule "r-incline-with-friction-multi")
      (deps ?n ?p ?alpha)))
   (assert (equation-derived
      (id (str-cat "friction_incline_" ?b))
      (principle-key "kb.p.kinetic_friction")
      (expr (str-cat ?fk " = " ?mu " * " ?n))
      (rule "r-incline-with-friction-multi")
      (deps ?fk ?mu ?n)))
   (assert (equation-derived
      (id (str-cat "newton2_incline_f_" ?b))
      (principle-key "kb.p.newton2_incline_f")
      (expr (str-cat ?m " * " ?a " = " ?p " * sin(" ?alpha ") - " ?fk))
      (rule "r-incline-with-friction-multi")
      (deps ?m ?a ?p ?alpha ?fk)
      (hint-key "kb.hint.incline_friction")
      (hint-params (str-cat "alpha=" ?alpha) (str-cat "mu=" ?mu))))
   (assert (trace-step
      (rule "r-incline-with-friction-multi")
      (principle-key "kb.p.newton2_incline_f")
      (detail-key "kb.trace.incline_friction")))
   (assert (solved-body (rule "incline_f") (body ?b))))
