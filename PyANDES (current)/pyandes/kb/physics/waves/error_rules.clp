;;; ============================================================================
;;; PyANDES KB -- Waves error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common wave misconceptions (e.g., inverted wave-speed formula).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-wave-speed-inverted.
;;; Order   : after wave rules; emits `error-diagnosis` facts.
;;; Notes   : English symbols only; messages via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-err-wave-speed-inverted
   "Common misconception: using wavelength/frequency instead of v = f * wavelength"
   (given (symbol "f"))
   (given (symbol "wl"))
   (goal (symbol "v"))
   (not (error-diagnosis (id "err_wave_speed_inv")))
   =>
   (assert (error-diagnosis
      (id "err_wave_speed_inv")
      (step-key "equation")
      (kind "eq_contains")
      (needle "wl/f")
      (msg-key "kb.err.wave_speed_inv")
      (rule "r-err-wave-speed-inverted"))))