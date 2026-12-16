;;; ============================================================================
;;; PyANDES KB -- Momentum and impulse rule set (CLIPSpy IF-THEN)
;;; Purpose : Momentum, impulse, conservation of momentum and 1-D collisions.
;;; Source  : mapped from Andes `KB/momentum-impulse.cl`.
;;; Rules   : r-momentum-definition, r-impulse-definition,
;;;           r-inelastic-collision, r-elastic-collision-v1f,
;;;           r-elastic-collision-v2f.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-momentum-definition
   "Momentum of a body: p = m * v"
   (given (symbol "m"))
   (given (symbol "v"))
   (goal (symbol "p"))
   (not (equation-derived (id "momentum")))
   =>
   (assert (equation-derived
      (id "momentum")
      (principle-key "kb.p.momentum")
      (expr "p = m * v")
      (rule "r-momentum-definition")
      (deps "p" "m" "v")
      (hint-key "kb.hint.momentum")))
   (assert (trace-step
      (rule "r-momentum-definition")
      (principle-key "kb.p.momentum")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p = m * v"))))

(defrule r-impulse-definition
   "Impulse of a constant force: J = F * dt"
   (given (symbol "F"))
   (given (symbol "dt"))
   (goal (symbol "J"))
   (not (equation-derived (id "impulse")))
   =>
   (assert (equation-derived
      (id "impulse")
      (principle-key "kb.p.impulse")
      (expr "J = F * dt")
      (rule "r-impulse-definition")
      (deps "J" "F" "dt")
      (hint-key "kb.hint.impulse")))
   (assert (trace-step
      (rule "r-impulse-definition")
      (principle-key "kb.p.impulse")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=J = F * dt"))))

(defrule r-inelastic-collision
   "Perfectly inelastic collision: m1*v1 + m2*v2 = (m1 + m2)*vf"
   (problem-scenario (kind inelastic-collision))
   (given (symbol "m1"))
   (given (symbol "v1"))
   (given (symbol "m2"))
   (given (symbol "v2"))
   (goal (symbol "vf"))
   (not (equation-derived (id "inelastic_vf")))
   =>
   (assert (equation-derived
      (id "inelastic_vf")
      (principle-key "kb.p.momentum_conservation")
      (expr "m1*v1 + m2*v2 = (m1 + m2)*vf")
      (rule "r-inelastic-collision")
      (deps "vf" "m1" "v1" "m2" "v2")
      (hint-key "kb.hint.momentum_conservation")))
   (assert (trace-step
      (rule "r-inelastic-collision")
      (principle-key "kb.p.momentum_conservation")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=m1*v1 + m2*v2 = (m1 + m2)*vf"))))

(defrule r-elastic-collision-v1f
   "Elastic 1-D collision: final velocity of body 1"
   (problem-scenario (kind elastic-collision))
   (given (symbol "m1"))
   (given (symbol "v1"))
   (given (symbol "m2"))
   (given (symbol "v2"))
   (goal (symbol "v1f"))
   (not (equation-derived (id "elastic_v1f")))
   =>
   (assert (equation-derived
      (id "elastic_v1f")
      (principle-key "kb.p.elastic_collision")
      (expr "v1f = ((m1 - m2)*v1 + 2*m2*v2) / (m1 + m2)")
      (rule "r-elastic-collision-v1f")
      (deps "v1f" "m1" "v1" "m2" "v2")
      (hint-key "kb.hint.collision")))
   (assert (trace-step
      (rule "r-elastic-collision-v1f")
      (principle-key "kb.p.elastic_collision")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v1f = ((m1 - m2)*v1 + 2*m2*v2) / (m1 + m2)"))))

(defrule r-elastic-collision-v2f
   "Elastic 1-D collision: final velocity of body 2"
   (problem-scenario (kind elastic-collision))
   (given (symbol "m1"))
   (given (symbol "v1"))
   (given (symbol "m2"))
   (given (symbol "v2"))
   (goal (symbol "v2f"))
   (not (equation-derived (id "elastic_v2f")))
   =>
   (assert (equation-derived
      (id "elastic_v2f")
      (principle-key "kb.p.elastic_collision")
      (expr "v2f = ((m2 - m1)*v2 + 2*m1*v1) / (m1 + m2)")
      (rule "r-elastic-collision-v2f")
      (deps "v2f" "m1" "v1" "m2" "v2")
      (hint-key "kb.hint.collision")))
   (assert (trace-step
      (rule "r-elastic-collision-v2f")
      (principle-key "kb.p.elastic_collision")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v2f = ((m2 - m1)*v2 + 2*m1*v1) / (m1 + m2)"))))