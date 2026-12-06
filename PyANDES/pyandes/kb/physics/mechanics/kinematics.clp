;;; ============================================================================
;;; PyANDES KB -- Kinematics rule set (CLIPSpy IF-THEN)
;;; Purpose : Constant-acceleration relations (velocity-time, displacement-time,
;;;           time-independent velocity-displacement).
;;; Source  : mapped from Andes `KB/kinematics.cl`.
;;; Rules   : r-kinematics-velocity-time, r-kinematics-displacement-time,
;;;           r-kinematics-velocity-displacement.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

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
