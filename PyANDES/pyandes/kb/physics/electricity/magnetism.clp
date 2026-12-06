;;; ============================================================================
;;; PyANDES KB -- Magnetism rule set (CLIPSpy IF-THEN)
;;; Purpose : Magnetic force on a wire, field of a straight wire, flux and
;;;           Faraday induction.
;;; Source  : mapped from Andes `KB/electromagnetism.cl` (magnetism part).
;;; Rules   : r-magnetic-force-wire, r-magnetic-field-wire, r-magnetic-flux,
;;;           r-faraday-law.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-magnetic-force-wire
   "Magnetic force on a current-carrying wire: F = B * I * L * sin(theta)"
   (given (symbol "B"))
   (given (symbol "I"))
   (given (symbol "L"))
   (given (symbol "theta"))
   (not (given (symbol "q")))
   (goal (symbol "F"))
   (not (equation-derived (id "magnetic_force")))
   =>
   (assert (equation-derived
      (id "magnetic_force")
      (principle-key "kb.p.magnetic_force")
      (expr "F = B * I * L * sin(theta)")
      (rule "r-magnetic-force-wire")
      (deps "F" "B" "I" "L" "theta")
      (hint-key "kb.hint.magnetic_force")))
   (assert (trace-step
      (rule "r-magnetic-force-wire")
      (principle-key "kb.p.magnetic_force")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F = B * I * L * sin(theta)"))))

(defrule r-magnetic-field-wire
   "Magnetic field of a long straight wire: B = mu0 * I / (2 * pi * r)"
   (given (symbol "mu0"))
   (given (symbol "I"))
   (given (symbol "r"))
   (not (given (symbol "N")))
   (goal (symbol "B"))
   (not (equation-derived (id "b_wire")))
   =>
   (assert (equation-derived
      (id "b_wire")
      (principle-key "kb.p.magnetic_field_wire")
      (expr "B = mu0 * I / (2 * pi * r)")
      (rule "r-magnetic-field-wire")
      (deps "B" "mu0" "I" "r")
      (hint-key "kb.hint.magnetic_field")))
   (assert (trace-step
      (rule "r-magnetic-field-wire")
      (principle-key "kb.p.magnetic_field_wire")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=B = mu0 * I / (2 * pi * r)"))))

(defrule r-magnetic-flux
   "Magnetic flux through an area: Phi = B * A * cos(theta)"
   (given (symbol "B"))
   (given (symbol "A"))
   (given (symbol "theta"))
   (goal (symbol "Phi"))
   (not (equation-derived (id "flux")))
   =>
   (assert (equation-derived
      (id "flux")
      (principle-key "kb.p.magnetic_flux")
      (expr "Phi = B * A * cos(theta)")
      (rule "r-magnetic-flux")
      (deps "Phi" "B" "A" "theta")
      (hint-key "kb.hint.magnetic_field")))
   (assert (trace-step
      (rule "r-magnetic-flux")
      (principle-key "kb.p.magnetic_flux")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=Phi = B * A * cos(theta)"))))

(defrule r-faraday-law
   "Faraday induced emf (flux driven to zero): emf = -N * B * A / dt"
   (given (symbol "N"))
   (given (symbol "B"))
   (given (symbol "A"))
   (given (symbol "dt"))
   (not (given (symbol "v")))
   (goal (symbol "emf"))
   (not (equation-derived (id "faraday")))
   =>
   (assert (equation-derived
      (id "faraday")
      (principle-key "kb.p.faraday")
      (expr "emf = -N * B * A / dt")
      (rule "r-faraday-law")
      (deps "emf" "N" "B" "A" "dt")
      (hint-key "kb.hint.faraday")))
   (assert (trace-step
      (rule "r-faraday-law")
      (principle-key "kb.p.faraday")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=emf = -N * B * A / dt"))))

(defrule r-magnetic-force-charge
   "Magnetic force on a moving charge: F = q * v * B * sin(theta)"
   (given (symbol "q"))
   (given (symbol "v"))
   (given (symbol "B"))
   (given (symbol "theta"))
   (goal (symbol "F"))
   (not (given (symbol "I")))
   (not (equation-derived (id "mag_force_charge")))
   =>
   (assert (equation-derived
      (id "mag_force_charge")
      (principle-key "kb.p.magnetic_force_charge")
      (expr "F = q * v * B * sin(theta)")
      (rule "r-magnetic-force-charge")
      (deps "F" "q" "v" "B" "theta")
      (hint-key "kb.hint.magnetic_force_charge")))
   (assert (trace-step
      (rule "r-magnetic-force-charge")
      (principle-key "kb.p.magnetic_force_charge")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F = q * v * B * sin(theta)"))))

(defrule r-motional-emf
   "Motional emf: emf = B * L * v"
   (given (symbol "B"))
   (given (symbol "L"))
   (given (symbol "v"))
   (goal (symbol "emf"))
   (not (given (symbol "N")))
   (not (equation-derived (id "motional_emf")))
   =>
   (assert (equation-derived
      (id "motional_emf")
      (principle-key "kb.p.motional_emf")
      (expr "emf = B * L * v")
      (rule "r-motional-emf")
      (deps "emf" "B" "L" "v")
      (hint-key "kb.hint.motional_emf")))
   (assert (trace-step
      (rule "r-motional-emf")
      (principle-key "kb.p.motional_emf")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=emf = B * L * v"))))

(defrule r-solenoid-field
   "Solenoid magnetic field: B = mu0 * N * I / L"
   (given (symbol "mu0"))
   (given (symbol "N"))
   (given (symbol "L"))
   (given (symbol "I"))
   (goal (symbol "B"))
   (not (given (symbol "r")))
   (not (equation-derived (id "solenoid_b")))
   =>
   (assert (equation-derived
      (id "solenoid_b")
      (principle-key "kb.p.solenoid_field")
      (expr "B = mu0 * N * I / L")
      (rule "r-solenoid-field")
      (deps "B" "mu0" "N" "L" "I")
      (hint-key "kb.hint.solenoid_field")))
   (assert (trace-step
      (rule "r-solenoid-field")
      (principle-key "kb.p.solenoid_field")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=B = mu0 * N * I / L"))))
