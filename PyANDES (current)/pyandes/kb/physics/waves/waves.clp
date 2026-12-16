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

(defrule r-young-fringe-spacing
   "Young double-slit fringe spacing: i = wl * D / a"
   (given (symbol "wl"))
   (given (symbol "D"))
   (given (symbol "a"))
   (goal (symbol "i"))
   (not (equation-derived (id "fringe")))
   =>
   (assert (equation-derived
      (id "fringe")
      (principle-key "kb.p.fringe_spacing")
      (expr "i = wl * D / a")
      (rule "r-young-fringe-spacing")
      (deps "i" "wl" "D" "a")
      (hint-key "kb.hint.fringe_spacing")))
   (assert (trace-step
      (rule "r-young-fringe-spacing")
      (principle-key "kb.p.fringe_spacing")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=i = wl * D / a"))))

(defrule r-standing-wave-frequency
   "Standing wave frequency: f = n * v / (2 * L)"
   (given (symbol "n"))
   (given (symbol "v"))
   (given (symbol "L"))
   (goal (symbol "f"))
   (not (equation-derived (id "standing_f")))
   =>
   (assert (equation-derived
      (id "standing_f")
      (principle-key "kb.p.standing_wave")
      (expr "f = n * v / (2 * L)")
      (rule "r-standing-wave-frequency")
      (deps "f" "n" "v" "L")
      (hint-key "kb.hint.standing_wave")))
   (assert (trace-step
      (rule "r-standing-wave-frequency")
      (principle-key "kb.p.standing_wave")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=f = n * v / (2 * L)"))))

(defrule r-doppler-observer
   "Doppler (observer moving toward source): f_prime = f * (v + vo) / v"
   (given (symbol "f"))
   (given (symbol "v"))
   (given (symbol "vo"))
   (goal (symbol "f_prime"))
   (not (equation-derived (id "doppler")))
   =>
   (assert (equation-derived
      (id "doppler")
      (principle-key "kb.p.doppler")
      (expr "f_prime = f * (v + vo) / v")
      (rule "r-doppler-observer")
      (deps "f_prime" "f" "v" "vo")
      (hint-key "kb.hint.doppler")))
   (assert (trace-step
      (rule "r-doppler-observer")
      (principle-key "kb.p.doppler")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=f_prime = f * (v + vo) / v"))))

(defrule r-path-difference
   "Path difference: delta = d2 - d1"
   (given (symbol "d1"))
   (given (symbol "d2"))
   (goal (symbol "delta"))
   (not (equation-derived (id "path_diff")))
   =>
   (assert (equation-derived
      (id "path_diff")
      (principle-key "kb.p.path_difference")
      (expr "delta = d2 - d1")
      (rule "r-path-difference")
      (deps "delta" "d1" "d2")
      (hint-key "kb.hint.path_difference")))
   (assert (trace-step
      (rule "r-path-difference")
      (principle-key "kb.p.path_difference")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=delta = d2 - d1"))))
