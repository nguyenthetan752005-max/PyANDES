;;; ============================================================================
;;; PyANDES KB -- Circular motion rule set (CLIPSpy IF-THEN)
;;; Purpose : Centripetal acceleration/force and angular velocity.
;;; Source  : mapped from Andes `KB/dynamics.cl` (uniform circular motion).
;;; Rules   : r-centripetal-acceleration, r-centripetal-force,
;;;           r-angular-velocity.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-centripetal-acceleration
   "Centripetal acceleration: a_c = v^2 / r"
   (given (symbol "v"))
   (given (symbol "r"))
   (goal (symbol "a_c"))
   (not (equation-derived (id "centripetal_a")))
   =>
   (assert (equation-derived
      (id "centripetal_a")
      (principle-key "kb.p.centripetal_acceleration")
      (expr "a_c = v^2 / r")
      (rule "r-centripetal-acceleration")
      (deps "a_c" "v" "r")
      (hint-key "kb.hint.centripetal_a")))
   (assert (trace-step
      (rule "r-centripetal-acceleration")
      (principle-key "kb.p.centripetal_acceleration")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=a_c = v^2 / r"))))

(defrule r-centripetal-force
   "Centripetal force: F_c = m * v^2 / r"
   (given (symbol "m"))
   (given (symbol "v"))
   (given (symbol "r"))
   (goal (symbol "F_c"))
   (not (equation-derived (id "centripetal_f")))
   =>
   (assert (equation-derived
      (id "centripetal_f")
      (principle-key "kb.p.centripetal_force")
      (expr "F_c = m * v^2 / r")
      (rule "r-centripetal-force")
      (deps "F_c" "m" "v" "r")
      (hint-key "kb.hint.centripetal_f")))
   (assert (trace-step
      (rule "r-centripetal-force")
      (principle-key "kb.p.centripetal_force")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F_c = m * v^2 / r"))))

(defrule r-angular-velocity
   "Angular velocity from period: omega = 2 * pi / T"
   (given (symbol "T"))
   (goal (symbol "omega"))
   (not (equation-derived (id "angular_velocity")))
   =>
   (assert (equation-derived
      (id "angular_velocity")
      (principle-key "kb.p.angular_velocity")
      (expr "omega = 2 * pi / T")
      (rule "r-angular-velocity")
      (deps "omega" "T")
      (hint-key "kb.hint.angular_velocity")))
   (assert (trace-step
      (rule "r-angular-velocity")
      (principle-key "kb.p.angular_velocity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=omega = 2 * pi / T"))))

(defrule r-circular-speed
   "Uniform circular speed: v = 2 * pi * r / T"
   (given (symbol "r"))
   (given (symbol "T"))
   (goal (symbol "v"))
   (not (equation-derived (id "circ_speed")))
   =>
   (assert (equation-derived
      (id "circ_speed")
      (principle-key "kb.p.circular_speed")
      (expr "v = 2 * pi * r / T")
      (rule "r-circular-speed")
      (deps "v" "r" "T")
      (hint-key "kb.hint.circular_speed")))
   (assert (trace-step
      (rule "r-circular-speed")
      (principle-key "kb.p.circular_speed")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v = 2 * pi * r / T"))))

(defrule r-centripetal-force-omega
   "Centripetal force from angular velocity: F_c = m * omega^2 * r"
   (given (symbol "m"))
   (given (symbol "omega"))
   (given (symbol "r"))
   (goal (symbol "F_c"))
   (not (given (symbol "v")))
   (not (equation-derived (id "centripetal_f_omega")))
   =>
   (assert (equation-derived
      (id "centripetal_f_omega")
      (principle-key "kb.p.centripetal_force")
      (expr "F_c = m * omega^2 * r")
      (rule "r-centripetal-force-omega")
      (deps "F_c" "m" "omega" "r")
      (hint-key "kb.hint.centripetal_f")))
   (assert (trace-step
      (rule "r-centripetal-force-omega")
      (principle-key "kb.p.centripetal_force")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F_c = m * omega^2 * r"))))
