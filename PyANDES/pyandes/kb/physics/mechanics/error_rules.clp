;;; ============================================================================
;;; PyANDES KB -- Mechanics error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common mechanics misconceptions (e.g., adding kinetic
;;;           friction instead of subtracting it).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-friction-added-instead-of-subtracted.
;;; Order   : after mechanics rules; emits `error-diagnosis` facts.
;;; Notes   : English symbols only; messages via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-err-friction-added-instead-of-subtracted
   "Common misconception: adding kinetic friction instead of subtracting it from pulling force"
   (surface (kind horizontal) (has-friction yes) (friction-var ?fms))
   (applied-force (symbol ?f))
   (not (error-diagnosis (id "err_friction_plus")))
   =>
   (assert (error-diagnosis
      (id "err_friction_plus")
      (step-key "equation")
      (kind "eq_contains")
      (needle (str-cat ?f "+" ?fms))
      (msg-key "kb.err.friction_plus")
      (msg-params (str-cat "f=" ?f) (str-cat "fms=" ?fms))
      (rule "r-err-friction-added-instead-of-subtracted"))))
