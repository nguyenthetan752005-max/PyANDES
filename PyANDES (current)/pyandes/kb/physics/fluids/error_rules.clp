;;; ============================================================================
;;; PyANDES KB -- Fluid mechanics error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common fluid misconceptions (e.g., omitting g in buoyancy).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-buoyancy-missing-g.
;;; Order   : after fluid rules; emits `error-diagnosis` facts.
;;; Notes   : English symbols only; messages via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-err-buoyancy-missing-g
   "Common misconception: omitting g in the buoyant force"
   (given (symbol "rho"))
   (given (symbol "V"))
   (goal (symbol "F_A"))
   (not (error-diagnosis (id "err_buoyancy_g")))
   =>
   (assert (error-diagnosis
      (id "err_buoyancy_g")
      (step-key "equation")
      (kind "eq_contains")
      (needle "rho*V")
      (msg-key "kb.err.buoyancy_g")
      (rule "r-err-buoyancy-missing-g"))))