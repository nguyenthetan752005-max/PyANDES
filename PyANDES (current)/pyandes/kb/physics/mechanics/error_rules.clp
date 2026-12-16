;;; ============================================================================
;;; PyANDES KB -- Mechanics error-diagnosis rules (CLIPSpy IF-THEN)
;;; Purpose : Diagnose common mechanics misconceptions (e.g., adding kinetic
;;;           friction instead of subtracting it).
;;; Source  : mapped from Andes `KB/errors.cl` (`def-error-class`).
;;; Rules   : r-err-friction-added-instead-of-subtracted,
;;;           r-err-incline-friction-sign,
;;;           r-err-mass-as-weight,
;;;           r-err-normal-incline-equals-weight.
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

(defrule r-err-incline-friction-sign
   "Common misconception: adding kinetic friction instead of subtracting it along an incline"
   (surface (kind inclined) (has-friction yes) (angle-var ?alpha) (friction-var ?fms))
   (gravity-field (weight-var ?p))
   (not (error-diagnosis (id "err_incline_friction_sign")))
   =>
   (assert (error-diagnosis
      (id "err_incline_friction_sign")
      (step-key "equation")
      (kind "eq_contains")
      (needle (str-cat ?p "*sin(" ?alpha ")+" ?fms))
      (msg-key "kb.err.incline_friction_sign")
      (msg-params (str-cat "alpha=" ?alpha) (str-cat "fms=" ?fms))
      (rule "r-err-incline-friction-sign"))))

(defrule r-err-mass-as-weight
   "Common misconception: using mass instead of weight (P = m instead of P = m*g)"
   (surface (kind ?sk))
   (body (mass-var ?m))
   (gravity-field (symbol ?g) (weight-var ?p))
   (given (symbol ?m))
   (given (symbol ?g))
   (not (error-diagnosis (id "err_mass_as_weight")))
   =>
   (assert (error-diagnosis
      (id "err_mass_as_weight")
      (step-key "equation")
      (kind "eq_contains")
      (needle (str-cat ?p "-" ?m))
      (msg-key "kb.err.mass_as_weight")
      (msg-params (str-cat "P=" ?p) (str-cat "m=" ?m))
      (rule "r-err-mass-as-weight"))))

(defrule r-err-normal-incline-equals-weight
   "Common misconception: normal force equals weight on an incline (N = P instead of N = P*cos(alpha))"
   (surface (kind inclined) (angle-var ?alpha) (normal-var ?n))
   (gravity-field (weight-var ?p))
   (not (error-diagnosis (id "err_normal_incline_equals_weight")))
   =>
   (assert (error-diagnosis
      (id "err_normal_incline_equals_weight")
      (step-key "equation")
      (kind "eq_contains")
      (needle (str-cat ?n "-" ?p))
      (msg-key "kb.err.normal_incline_equals_weight")
      (msg-params (str-cat "alpha=" ?alpha))
      (rule "r-err-normal-incline-equals-weight"))))
