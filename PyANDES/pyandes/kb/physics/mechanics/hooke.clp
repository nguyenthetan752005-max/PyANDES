;;; ============================================================================
;;; PyANDES KB -- Hooke's law rule set (CLIPSpy IF-THEN)
;;; Purpose : Elastic restoring force of an ideal spring.
;;; Source  : mapped from Andes `KB/dynamics.cl` (Hooke's law).
;;; Rules   : r-hooke-law.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-hooke-law
   "Hooke's law: F_s = k * x"
   (given (symbol "k"))
   (given (symbol "x"))
   (goal (symbol "F_s"))
   (not (equation-derived (id "hooke")))
   =>
   (assert (equation-derived
      (id "hooke")
      (principle-key "kb.p.hooke")
      (expr "F_s = k * x")
      (rule "r-hooke-law")
      (deps "F_s" "k" "x")
      (hint-key "kb.hint.hooke")))
   (assert (trace-step
      (rule "r-hooke-law")
      (principle-key "kb.p.hooke")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F_s = k * x"))))