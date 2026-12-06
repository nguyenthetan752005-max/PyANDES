;;; ============================================================================
;;; PyANDES KB -- Waves and oscillations rule set (CLIPSpy IF-THEN)
;;; Purpose : Wave speed, period, simple pendulum and wave on a string.
;;; Source  : mapped from Andes `KB/waves.cl`.
;;; Rules   : r-wave-speed, r-wave-period, r-pendulum-period,
;;;           r-string-wave-speed.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-wave-speed
   "Wave speed: v = f * wavelength"
   (given (symbol "f"))
   (given (symbol "wl"))
   (goal (symbol "v"))
   (not (equation-derived (id "wave_speed")))
   =>
   (assert (equation-derived
      (id "wave_speed")
      (principle-key "kb.p.wave_speed")
      (expr "v = f * wl")
      (rule "r-wave-speed")
      (deps "v" "f" "wl")
      (hint-key "kb.hint.wave_speed")))
   (assert (trace-step
      (rule "r-wave-speed")
      (principle-key "kb.p.wave_speed")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v = f * wl"))))

(defrule r-wave-period
   "Wave period from frequency: T = 1 / f"
   (given (symbol "f"))
   (goal (symbol "T"))
   (not (equation-derived (id "wave_period")))
   =>
   (assert (equation-derived
      (id "wave_period")
      (principle-key "kb.p.wave_period")
      (expr "T = 1 / f")
      (rule "r-wave-period")
      (deps "T" "f")
      (hint-key "kb.hint.wave_period")))
   (assert (trace-step
      (rule "r-wave-period")
      (principle-key "kb.p.wave_period")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=T = 1 / f"))))

(defrule r-pendulum-period
   "Simple pendulum period: T = 2 * pi * sqrt(L / g)"
   (given (symbol "L"))
   (given (symbol "g"))
   (goal (symbol "T"))
   (not (equation-derived (id "pendulum")))
   =>
   (assert (equation-derived
      (id "pendulum")
      (principle-key "kb.p.pendulum")
      (expr "T = 2 * pi * sqrt(L / g)")
      (rule "r-pendulum-period")
      (deps "T" "L" "g")
      (hint-key "kb.hint.pendulum")))
   (assert (trace-step
      (rule "r-pendulum-period")
      (principle-key "kb.p.pendulum")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=T = 2 * pi * sqrt(L / g)"))))

(defrule r-string-wave-speed
   "Wave speed on a string: v = sqrt(Ft / mu)"
   (given (symbol "Ft"))
   (given (symbol "mu"))
   (goal (symbol "v"))
   (not (equation-derived (id "string_wave")))
   =>
   (assert (equation-derived
      (id "string_wave")
      (principle-key "kb.p.string_wave")
      (expr "v = sqrt(Ft / mu)")
      (rule "r-string-wave-speed")
      (deps "v" "Ft" "mu")
      (hint-key "kb.hint.string_wave")))
   (assert (trace-step
      (rule "r-string-wave-speed")
      (principle-key "kb.p.string_wave")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v = sqrt(Ft / mu)"))))