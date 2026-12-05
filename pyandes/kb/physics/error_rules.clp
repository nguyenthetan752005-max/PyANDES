;;; ============================================================================
;;; PyAndes Physics Knowledge Base -- Declarative Error Diagnosis Rules
;;; Mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Fires alongside solution rules to diagnose common domain misconceptions
;;; without requiring per-problem hardcoded `buggy_rules` in JSON.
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

