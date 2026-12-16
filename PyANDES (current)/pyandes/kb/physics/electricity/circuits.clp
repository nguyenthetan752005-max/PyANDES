;;; ============================================================================
;;; PyANDES KB -- DC circuits rule set (CLIPSpy IF-THEN)
;;; Purpose : Ohm's law, series equivalent resistance, series circuit current and
;;;           electric power.
;;; Source  : mapped from Andes `KB/circuits.cl`, `KB/circuit-ontology.cl`.
;;; Rules   : r-ohm-law-single, r-series-equivalent-resistance,
;;;           r-series-circuit-current, r-electric-power,
;;;           r-parallel-equivalent-resistance, r-parallel-circuit-current,
;;;           r-kirchhoff-junction.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-ohm-law-single
   "Ohm's law for a single resistor: U = I * R"
   (given (symbol "U"))
   (given (symbol "R"))
   (goal (symbol "I"))
   (not (circuit-element (kind resistor) (connection series)))
   (not (equation-derived (id "ohm_single")))
   =>
   (assert (equation-derived
      (id "ohm_single")
      (principle-key "kb.p.ohm_law")
      (expr "U = I * R")
      (rule "r-ohm-law-single")
      (deps "U" "I" "R")
      (hint-key "kb.hint.ohm_law")))
   (assert (trace-step
      (rule "r-ohm-law-single")
      (principle-key "kb.p.ohm_law")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=U = I * R"))))

(defrule r-series-equivalent-resistance
   "Equivalent resistance of two resistors connected in series: R_eq = R1 + R2"
   (circuit-element (kind resistor) (name ?n1) (value-var ?r1) (connection series))
   (circuit-element (kind resistor) (name ?n2&:(< (str-compare ?n1 ?n2) 0)) (value-var ?r2) (connection series))
   (given (symbol ?r1))
   (given (symbol ?r2))
   (not (equation-derived (id "series_req")))
   =>
   (bind ?eq (str-cat "R_eq = " ?r1 " + " ?r2))
   (assert (equation-derived
      (id "series_req")
      (principle-key "kb.p.series_resistance")
      (expr ?eq)
      (rule "r-series-equivalent-resistance")
      (deps "R_eq" ?r1 ?r2)
      (hint-key "kb.hint.series_resistance")
      (hint-params (str-cat "r1=" ?r1) (str-cat "r2=" ?r2))))
   (assert (trace-step
      (rule "r-series-equivalent-resistance")
      (principle-key "kb.p.series_resistance")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

(defrule r-series-circuit-current
   "Ohm's law for total series circuit current: U = I * R_eq"
   (circuit-element (kind source) (value-var ?u))
   (given (symbol ?u))
   (equation-derived (id "series_req"))
   (goal (symbol ?i))
   (not (equation-derived (id "series_ohm")))
   =>
   (bind ?eq (str-cat ?u " = " ?i " * R_eq"))
   (assert (equation-derived
      (id "series_ohm")
      (principle-key "kb.p.ohm_law")
      (expr ?eq)
      (rule "r-series-circuit-current")
      (deps ?u ?i "R_eq")
      (hint-key "kb.hint.series_ohm")
      (hint-params (str-cat "u=" ?u) (str-cat "i=" ?i))))
   (assert (trace-step
      (rule "r-series-circuit-current")
      (principle-key "kb.p.ohm_law")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

(defrule r-electric-power
   "Electric power dissipated in a circuit element: P_e = U * I"
   (given (symbol "U"))
   (given (symbol "I"))
   (goal (symbol "P_e"))
   (not (equation-derived (id "elec_power")))
   =>
   (assert (equation-derived
      (id "elec_power")
      (principle-key "kb.p.electric_power")
      (expr "P_e = U * I")
      (rule "r-electric-power")
      (deps "P_e" "U" "I")
      (hint-key "kb.hint.electric_power")))
   (assert (trace-step
      (rule "r-electric-power")
      (principle-key "kb.p.electric_power")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=P_e = U * I"))))

(defrule r-parallel-equivalent-resistance
   "Equivalent resistance of two parallel resistors: 1/R_eq = 1/R1 + 1/R2"
   (circuit-element (kind resistor) (name ?n1) (value-var ?r1) (connection parallel))
   (circuit-element (kind resistor) (name ?n2&:(< (str-compare ?n1 ?n2) 0)) (value-var ?r2) (connection parallel))
   (given (symbol ?r1))
   (given (symbol ?r2))
   (not (equation-derived (id "parallel_req")))
   =>
   (bind ?eq (str-cat "1/R_eq = 1/" ?r1 " + 1/" ?r2))
   (assert (equation-derived
      (id "parallel_req")
      (principle-key "kb.p.parallel_resistance")
      (expr ?eq)
      (rule "r-parallel-equivalent-resistance")
      (deps "R_eq" ?r1 ?r2)
      (hint-key "kb.hint.parallel_resistance")
      (hint-params (str-cat "r1=" ?r1) (str-cat "r2=" ?r2))))
   (assert (trace-step
      (rule "r-parallel-equivalent-resistance")
      (principle-key "kb.p.parallel_resistance")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

(defrule r-parallel-circuit-current
   "Ohm's law for total parallel circuit current: U = I * R_eq"
   (circuit-element (kind source) (value-var ?u))
   (given (symbol ?u))
   (equation-derived (id "parallel_req"))
   (goal (symbol ?i))
   (not (equation-derived (id "parallel_ohm")))
   =>
   (bind ?eq (str-cat ?u " = " ?i " * R_eq"))
   (assert (equation-derived
      (id "parallel_ohm")
      (principle-key "kb.p.ohm_law")
      (expr ?eq)
      (rule "r-parallel-circuit-current")
      (deps ?u ?i "R_eq")
      (hint-key "kb.hint.parallel_ohm")
      (hint-params (str-cat "u=" ?u) (str-cat "i=" ?i))))
   (assert (trace-step
      (rule "r-parallel-circuit-current")
      (principle-key "kb.p.ohm_law")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq)))))

(defrule r-kirchhoff-junction
   "Kirchhoff's junction rule: I = I1 + I2"
   (problem-scenario (kind junction))
   (given (symbol "I1"))
   (given (symbol "I2"))
   (goal (symbol "I"))
   (not (equation-derived (id "junction")))
   =>
   (assert (equation-derived
      (id "junction")
      (principle-key "kb.p.kirchhoff")
      (expr "I = I1 + I2")
      (rule "r-kirchhoff-junction")
      (deps "I" "I1" "I2")
      (hint-key "kb.hint.kirchhoff")))
   (assert (trace-step
      (rule "r-kirchhoff-junction")
      (principle-key "kb.p.kirchhoff")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=I = I1 + I2"))))

;;; --------------------------------------------------------------------------
;;; N-ELEMENT RESISTOR NETWORKS (OPTIONAL)
;;;   Author supplies the symbolic sum explicitly (CLIPSpy lacks multifield
;;;   matching / str-explode):
;;;     (resistor-network (kind series)   (name "net1") (sum "R1 + R2 + R3"))
;;;     (resistor-network (kind parallel) (name "net1") (sum "1/R1 + 1/R2 + 1/R3"))
;;;   Generalises the fixed two-resistor rules above without changing them.
;;; --------------------------------------------------------------------------

(defrule r-series-network-equivalent
   "N series resistors: R_eq_<net> = sum(Ri) (author-provided sum string)"
   (resistor-network (kind series) (name ?net) (sum ?sum))
   (not (solved-network (kind series) (name ?net)))
   =>
   (bind ?req (str-cat "R_eq_" ?net))
   (bind ?eq (str-cat ?req " = " ?sum))
   (assert (equation-derived
      (id (str-cat "req_series_" ?net))
      (principle-key "kb.p.series_resistance")
      (expr ?eq)
      (rule "r-series-network-equivalent")
      (deps ?req)
      (hint-key "kb.hint.series_resistance")))
   (assert (trace-step
      (rule "r-series-network-equivalent")
      (principle-key "kb.p.series_resistance")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-network (kind series) (name ?net))))

(defrule r-parallel-network-equivalent
   "N parallel resistors: 1/R_eq_<net> = sum(1/Ri) (author-provided sum string)"
   (resistor-network (kind parallel) (name ?net) (sum ?sum))
   (not (solved-network (kind parallel) (name ?net)))
   =>
   (bind ?req (str-cat "R_eq_" ?net))
   (bind ?eq (str-cat "1/" ?req " = " ?sum))
   (assert (equation-derived
      (id (str-cat "req_parallel_" ?net))
      (principle-key "kb.p.parallel_resistance")
      (expr ?eq)
      (rule "r-parallel-network-equivalent")
      (deps ?req)
      (hint-key "kb.hint.parallel_resistance")))
   (assert (trace-step
      (rule "r-parallel-network-equivalent")
      (principle-key "kb.p.parallel_resistance")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-network (kind parallel) (name ?net))))

(defrule r-network-current
   "Total current from source through an N-resistor network: U = I * R_eq_<net>"
   (resistor-network (kind ?kind) (name ?net) (sum ?sum))
   (solved-network (kind ?kind) (name ?net))
   (circuit-element (kind source) (value-var ?u))
   (given (symbol ?u))
   (goal (symbol "I"))
   (not (solved-network (kind current) (name ?net)))
   =>
   (bind ?req (str-cat "R_eq_" ?net))
   (bind ?eq (str-cat ?u " = I * " ?req))
   (assert (equation-derived
      (id (str-cat "req_current_" ?net))
      (principle-key "kb.p.ohm_law")
      (expr ?eq)
      (rule "r-network-current")
      (deps ?u "I" ?req)
      (hint-key "kb.hint.ohm_law")))
   (assert (trace-step
      (rule "r-network-current")
      (principle-key "kb.p.ohm_law")
      (detail-key "kb.trace.eq_derived")
      (detail-params (str-cat "eq=" ?eq))))
   (assert (solved-network (kind current) (name ?net))))

