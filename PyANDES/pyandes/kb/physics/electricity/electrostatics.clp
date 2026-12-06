;;; ============================================================================
;;; PyANDES KB -- Electrostatics rule set (CLIPSpy IF-THEN)
;;; Purpose : Coulomb force, electric field, potential and capacitance.
;;; Source  : mapped from Andes `KB/electromagnetism.cl` (electrostatics part).
;;; Rules   : r-coulomb-force, r-electric-field-point, r-electric-potential,
;;;           r-capacitor-charge, r-capacitance-parallel-plate.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-coulomb-force
   "Coulomb force between two point charges: F = k * q1 * q2 / r^2"
   (given (symbol "k"))
   (given (symbol "q1"))
   (given (symbol "q2"))
   (given (symbol "r"))
   (goal (symbol "F"))
   (not (equation-derived (id "coulomb")))
   =>
   (assert (equation-derived
      (id "coulomb")
      (principle-key "kb.p.coulomb")
      (expr "F = k * q1 * q2 / r^2")
      (rule "r-coulomb-force")
      (deps "F" "k" "q1" "q2" "r")
      (hint-key "kb.hint.coulomb")))
   (assert (trace-step
      (rule "r-coulomb-force")
      (principle-key "kb.p.coulomb")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F = k * q1 * q2 / r^2"))))

(defrule r-electric-field-point
   "Electric field of a point charge: E = k * q / r^2"
   (given (symbol "k"))
   (given (symbol "q"))
   (given (symbol "r"))
   (goal (symbol "E"))
   (not (equation-derived (id "e_field")))
   =>
   (assert (equation-derived
      (id "e_field")
      (principle-key "kb.p.electric_field")
      (expr "E = k * q / r^2")
      (rule "r-electric-field-point")
      (deps "E" "k" "q" "r")
      (hint-key "kb.hint.electric_field")))
   (assert (trace-step
      (rule "r-electric-field-point")
      (principle-key "kb.p.electric_field")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=E = k * q / r^2"))))

(defrule r-electric-potential
   "Electric potential of a point charge: V = k * q / r"
   (given (symbol "k"))
   (given (symbol "q"))
   (given (symbol "r"))
   (goal (symbol "V"))
   (not (equation-derived (id "e_potential")))
   =>
   (assert (equation-derived
      (id "e_potential")
      (principle-key "kb.p.electric_potential")
      (expr "V = k * q / r")
      (rule "r-electric-potential")
      (deps "V" "k" "q" "r")
      (hint-key "kb.hint.electric_potential")))
   (assert (trace-step
      (rule "r-electric-potential")
      (principle-key "kb.p.electric_potential")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=V = k * q / r"))))

(defrule r-capacitor-charge
   "Charge on a capacitor: Q = C * U"
   (given (symbol "C"))
   (given (symbol "U"))
   (goal (symbol "Q"))
   (not (equation-derived (id "capacitor_q")))
   =>
   (assert (equation-derived
      (id "capacitor_q")
      (principle-key "kb.p.capacitance")
      (expr "Q = C * U")
      (rule "r-capacitor-charge")
      (deps "Q" "C" "U")
      (hint-key "kb.hint.capacitance")))
   (assert (trace-step
      (rule "r-capacitor-charge")
      (principle-key "kb.p.capacitance")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=Q = C * U"))))

(defrule r-capacitance-parallel-plate
   "Parallel-plate capacitance: C = epsilon0 * A / d"
   (given (symbol "epsilon0"))
   (given (symbol "A"))
   (given (symbol "d"))
   (goal (symbol "C"))
   (not (equation-derived (id "capacitance")))
   =>
   (assert (equation-derived
      (id "capacitance")
      (principle-key "kb.p.capacitance")
      (expr "C = epsilon0 * A / d")
      (rule "r-capacitance-parallel-plate")
      (deps "C" "epsilon0" "A" "d")
      (hint-key "kb.hint.capacitance")))
   (assert (trace-step
      (rule "r-capacitance-parallel-plate")
      (principle-key "kb.p.capacitance")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=C = epsilon0 * A / d"))))