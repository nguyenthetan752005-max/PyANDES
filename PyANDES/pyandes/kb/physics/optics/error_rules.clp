;;; ============================================================================
;;; PyANDES KB -- Optics error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common optics misconceptions (e.g., inverted Snell ratio).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-snell-index-inverted.
;;; Order   : after optics rules; emits `error-diagnosis` facts.
;;; Notes   : English symbols only; messages via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-err-snell-index-inverted
   "Common misconception: placing n1/n2 directly instead of n1*sin(theta1)=n2*sin(theta2)"
   (given (symbol "n1"))
   (given (symbol "n2"))
   (given (symbol "theta1"))
   (goal (symbol "theta2"))
   (not (error-diagnosis (id "err_snell_inv")))
   =>
   (assert (error-diagnosis
      (id "err_snell_inv")
      (step-key "equation")
      (kind "eq_contains")
      (needle "n1/n2")
      (msg-key "kb.err.snell_inv")
      (rule "r-err-snell-index-inverted"))))