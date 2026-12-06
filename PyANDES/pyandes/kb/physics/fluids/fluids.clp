;;; ============================================================================
;;; PyANDES KB -- Fluid mechanics rule set (CLIPSpy IF-THEN)
;;; Purpose : Pressure, hydrostatics, buoyancy, continuity and Bernoulli flow.
;;; Source  : mapped from Andes `KB/fluids.cl`.
;;; Rules   : r-pressure-definition, r-hydrostatic-gauge, r-absolute-pressure,
;;;           r-buoyancy, r-continuity, r-bernoulli-horizontal.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-pressure-definition
   "Pressure from force and area: p = F / A"
   (given (symbol "F"))
   (given (symbol "A"))
   (goal (symbol "p"))
   (not (equation-derived (id "pressure")))
   =>
   (assert (equation-derived
      (id "pressure")
      (principle-key "kb.p.pressure")
      (expr "p = F / A")
      (rule "r-pressure-definition")
      (deps "p" "F" "A")
      (hint-key "kb.hint.pressure")))
   (assert (trace-step
      (rule "r-pressure-definition")
      (principle-key "kb.p.pressure")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p = F / A"))))

(defrule r-hydrostatic-gauge
   "Gauge hydrostatic pressure: p = rho * g * h (no p0 given)"
   (given (symbol "rho"))
   (given (symbol "g"))
   (given (symbol "h"))
   (not (given (symbol "p0")))
   (goal (symbol "p"))
   (not (equation-derived (id "hydrostatic_p")))
   =>
   (assert (equation-derived
      (id "hydrostatic_p")
      (principle-key "kb.p.hydrostatic")
      (expr "p = rho * g * h")
      (rule "r-hydrostatic-gauge")
      (deps "p" "rho" "g" "h")
      (hint-key "kb.hint.hydrostatic")))
   (assert (trace-step
      (rule "r-hydrostatic-gauge")
      (principle-key "kb.p.hydrostatic")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p = rho * g * h"))))

(defrule r-absolute-pressure
   "Absolute hydrostatic pressure: p = p0 + rho * g * h"
   (given (symbol "p0"))
   (given (symbol "rho"))
   (given (symbol "g"))
   (given (symbol "h"))
   (goal (symbol "p"))
   (not (equation-derived (id "absolute_p")))
   =>
   (assert (equation-derived
      (id "absolute_p")
      (principle-key "kb.p.hydrostatic")
      (expr "p = p0 + rho * g * h")
      (rule "r-absolute-pressure")
      (deps "p" "p0" "rho" "g" "h")
      (hint-key "kb.hint.hydrostatic")))
   (assert (trace-step
      (rule "r-absolute-pressure")
      (principle-key "kb.p.hydrostatic")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p = p0 + rho * g * h"))))

(defrule r-buoyancy
   "Archimedes buoyant force: F_A = rho * g * V"
   (given (symbol "rho"))
   (given (symbol "g"))
   (given (symbol "V"))
   (goal (symbol "F_A"))
   (not (equation-derived (id "buoyancy")))
   =>
   (assert (equation-derived
      (id "buoyancy")
      (principle-key "kb.p.buoyancy")
      (expr "F_A = rho * g * V")
      (rule "r-buoyancy")
      (deps "F_A" "rho" "g" "V")
      (hint-key "kb.hint.buoyancy")))
   (assert (trace-step
      (rule "r-buoyancy")
      (principle-key "kb.p.buoyancy")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F_A = rho * g * V"))))

(defrule r-continuity
   "Continuity equation: A1 * v1 = A2 * v2"
   (given (symbol "A1"))
   (given (symbol "v1"))
   (given (symbol "A2"))
   (goal (symbol "v2"))
   (not (equation-derived (id "continuity")))
   =>
   (assert (equation-derived
      (id "continuity")
      (principle-key "kb.p.continuity")
      (expr "A1 * v1 = A2 * v2")
      (rule "r-continuity")
      (deps "v2" "A1" "v1" "A2")
      (hint-key "kb.hint.continuity")))
   (assert (trace-step
      (rule "r-continuity")
      (principle-key "kb.p.continuity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=A1 * v1 = A2 * v2"))))

(defrule r-bernoulli-horizontal
   "Bernoulli along a horizontal pipe: p1 + 0.5*rho*v1^2 = p2 + 0.5*rho*v2^2"
   (given (symbol "p1"))
   (given (symbol "rho"))
   (given (symbol "v1"))
   (given (symbol "v2"))
   (not (given (symbol "h1")))
   (not (given (symbol "h2")))
   (goal (symbol "p2"))
   (not (equation-derived (id "bernoulli_h")))
   =>
   (assert (equation-derived
      (id "bernoulli_h")
      (principle-key "kb.p.bernoulli")
      (expr "p1 + 0.5*rho*v1^2 = p2 + 0.5*rho*v2^2")
      (rule "r-bernoulli-horizontal")
      (deps "p2" "p1" "rho" "v1" "v2")
      (hint-key "kb.hint.bernoulli")))
   (assert (trace-step
      (rule "r-bernoulli-horizontal")
      (principle-key "kb.p.bernoulli")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p1 + 0.5*rho*v1^2 = p2 + 0.5*rho*v2^2"))))

(defrule r-flow-rate
   "Volume flow rate: Q_flow = A * v"
   (given (symbol "A"))
   (given (symbol "v"))
   (goal (symbol "Q_flow"))
   (not (equation-derived (id "flow_rate")))
   =>
   (assert (equation-derived
      (id "flow_rate")
      (principle-key "kb.p.flow_rate")
      (expr "Q_flow = A * v")
      (rule "r-flow-rate")
      (deps "Q_flow" "A" "v")
      (hint-key "kb.hint.flow_rate")))
   (assert (trace-step
      (rule "r-flow-rate")
      (principle-key "kb.p.flow_rate")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=Q_flow = A * v"))))

(defrule r-bernoulli-general
   "Bernoulli with height: p1 + 0.5*rho*v1^2 + rho*g*h1 = p2 + 0.5*rho*v2^2 + rho*g*h2"
   (given (symbol "p1"))
   (given (symbol "rho"))
   (given (symbol "v1"))
   (given (symbol "h1"))
   (given (symbol "g"))
   (given (symbol "v2"))
   (given (symbol "h2"))
   (goal (symbol "p2"))
   (not (equation-derived (id "bernoulli_g")))
   =>
   (assert (equation-derived
      (id "bernoulli_g")
      (principle-key "kb.p.bernoulli")
      (expr "p1 + 0.5*rho*v1^2 + rho*g*h1 = p2 + 0.5*rho*v2^2 + rho*g*h2")
      (rule "r-bernoulli-general")
      (deps "p2" "p1" "rho" "v1" "h1" "g" "v2" "h2")
      (hint-key "kb.hint.bernoulli")))
   (assert (trace-step
      (rule "r-bernoulli-general")
      (principle-key "kb.p.bernoulli")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=p1 + 0.5*rho*v1^2 + rho*g*h1 = p2 + 0.5*rho*v2^2 + rho*g*h2"))))
