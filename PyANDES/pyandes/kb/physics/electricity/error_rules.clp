;;; ============================================================================
;;; PyANDES KB -- Electricity error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common electricity misconceptions (e.g., confusing the
;;;           series formula with the parallel formula).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-series-resistor-parallel-formula,
;;;           r-err-magnetic-force-uses-cos,
;;;           r-err-junction-subtract.
;;; Order   : after circuit rules; emits `error-diagnosis` facts.
;;; Notes   : English symbols only; messages via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-err-series-resistor-parallel-formula
   "Common misconception: confusing series resistance (R1 + R2) with parallel formula (1/R1 + 1/R2)"
   (circuit-element (kind resistor) (name ?n1) (value-var ?r1) (connection series))
   (circuit-element (kind resistor) (name ?n2&:(< (str-compare ?n1 ?n2) 0)) (value-var ?r2) (connection series))
   (not (error-diagnosis (id "err_series_parallel_mix")))
   =>
   (assert (error-diagnosis
      (id "err_series_parallel_mix")
      (step-key "equation")
      (kind "eq_contains")
      (needle (str-cat "1/" ?r1 "+1/" ?r2))
      (msg-key "kb.err.series_parallel_mix")
      (msg-params (str-cat "r1=" ?r1) (str-cat "r2=" ?r2))
      (rule "r-err-series-resistor-parallel-formula"))))

(defrule r-err-magnetic-force-uses-cos
   "Common misconception: using cos instead of sin in the magnetic force F = B*I*L*sin(theta)"
   (given (symbol "B"))
   (given (symbol "I"))
   (given (symbol "L"))
   (given (symbol "theta"))
   (goal (symbol "F"))
   (not (error-diagnosis (id "err_magnetic_cos")))
   =>
   (assert (error-diagnosis
      (id "err_magnetic_cos")
      (step-key "equation")
      (kind "eq_contains")
      (needle "B*I*L*cos(theta)")
      (msg-key "kb.err.magnetic_cos")
      (rule "r-err-magnetic-force-uses-cos"))))

(defrule r-err-junction-subtract
   "Common misconception: subtracting instead of adding branch currents at a junction"
   (problem-scenario (kind junction))
   (given (symbol "I1"))
   (given (symbol "I2"))
   (goal (symbol "I"))
   (not (error-diagnosis (id "err_junction_subtract")))
   =>
   (assert (error-diagnosis
      (id "err_junction_subtract")
      (step-key "equation")
      (kind "eq_contains")
      (needle "I1-I2")
      (msg-key "kb.err.junction_subtract")
      (rule "r-err-junction-subtract"))))
