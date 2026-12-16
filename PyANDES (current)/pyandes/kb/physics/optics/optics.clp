;;; ============================================================================
;;; PyANDES KB -- Optics rule set (CLIPSpy IF-THEN)
;;; Purpose : Refraction (Snell), thin lens and magnification.
;;; Source  : mapped from Andes `KB/optics.cl`.
;;; Rules   : r-snell-law, r-thin-lens, r-magnification.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-snell-law
   "Snell's law: n1*sin(theta1) = n2*sin(theta2), solved for theta2"
   (given (symbol "n1"))
   (given (symbol "n2"))
   (given (symbol "theta1"))
   (goal (symbol "theta2"))
   (not (equation-derived (id "snell")))
   =>
   (assert (equation-derived
      (id "snell")
      (principle-key "kb.p.snell")
      (expr "theta2 = asin(n1 * sin(theta1) / n2)")
      (rule "r-snell-law")
      (deps "theta2" "n1" "n2" "theta1")
      (hint-key "kb.hint.snell")))
   (assert (trace-step
      (rule "r-snell-law")
      (principle-key "kb.p.snell")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=theta2 = asin(n1 * sin(theta1) / n2)"))))

(defrule r-thin-lens
   "Thin lens equation: 1/f = 1/do + 1/di"
   (given (symbol "f"))
   (given (symbol "do"))
   (not (problem-scenario (kind mirror)))
   (goal (symbol "di"))
   (not (equation-derived (id "thin_lens")))
   =>
   (assert (equation-derived
      (id "thin_lens")
      (principle-key "kb.p.lens")
      (expr "1/f = 1/do + 1/di")
      (rule "r-thin-lens")
      (deps "di" "f" "do")
      (hint-key "kb.hint.lens")))
   (assert (trace-step
      (rule "r-thin-lens")
      (principle-key "kb.p.lens")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=1/f = 1/do + 1/di"))))

(defrule r-magnification
   "Lens magnification: mag = -di / do"
   (given (symbol "di"))
   (given (symbol "do"))
   (goal (symbol "mag"))
   (not (equation-derived (id "magnification")))
   =>
   (assert (equation-derived
      (id "magnification")
      (principle-key "kb.p.magnification")
      (expr "mag = -di / do")
      (rule "r-magnification")
      (deps "mag" "di" "do")
      (hint-key "kb.hint.magnification")))
   (assert (trace-step
      (rule "r-magnification")
      (principle-key "kb.p.magnification")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=mag = -di / do"))))

(defrule r-critical-angle
   "Critical angle: theta_c = asin(n2 / n1)"
   (given (symbol "n1"))
   (given (symbol "n2"))
   (goal (symbol "theta_c"))
   (not (equation-derived (id "critical_angle")))
   =>
   (assert (equation-derived
      (id "critical_angle")
      (principle-key "kb.p.critical_angle")
      (expr "theta_c = asin(n2 / n1)")
      (rule "r-critical-angle")
      (deps "theta_c" "n1" "n2")
      (hint-key "kb.hint.critical_angle")))
   (assert (trace-step
      (rule "r-critical-angle")
      (principle-key "kb.p.critical_angle")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=theta_c = asin(n2 / n1)"))))

(defrule r-lens-power
   "Lens power: P_lens = 1 / f"
   (given (symbol "f"))
   (goal (symbol "P_lens"))
   (not (equation-derived (id "lens_power")))
   =>
   (assert (equation-derived
      (id "lens_power")
      (principle-key "kb.p.lens_power")
      (expr "P_lens = 1 / f")
      (rule "r-lens-power")
      (deps "P_lens" "f")
      (hint-key "kb.hint.lens_power")))
   (assert (trace-step
      (rule "r-lens-power")
      (principle-key "kb.p.lens_power")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=P_lens = 1 / f"))))

(defrule r-mirror-equation
   "Spherical mirror equation: 1/f = 1/do + 1/di"
   (problem-scenario (kind mirror))
   (given (symbol "f"))
   (given (symbol "do"))
   (goal (symbol "di"))
   (not (equation-derived (id "mirror_image")))
   =>
   (assert (equation-derived
      (id "mirror_image")
      (principle-key "kb.p.mirror")
      (expr "1/f = 1/do + 1/di")
      (rule "r-mirror-equation")
      (deps "di" "f" "do")
      (hint-key "kb.hint.mirror")))
   (assert (trace-step
      (rule "r-mirror-equation")
      (principle-key "kb.p.mirror")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=1/f = 1/do + 1/di"))))
