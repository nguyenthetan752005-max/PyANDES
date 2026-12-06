;;; ============================================================================
;;; PyANDES KB -- Chemistry rule set (CLIPSpy IF-THEN)
;;; Purpose : Stoichiometry and solution concentration (moles from mass and
;;;           molar mass; molarity from moles and volume).
;;; Source  : PyANDES extension (no direct Andes KB source).
;;; Rules   : r-chem-moles-from-mass, r-chem-molarity.
;;; Order   : after `general/`.
;;; Notes   : isolated from physics/math symbols; prose via i18n.
;;; ============================================================================

(defrule r-chem-moles-from-mass
   "Amount of substance from mass and molar mass: n = m / M"
   (problem-scenario (subject chemistry) (kind ?k))
   (test (or (eq ?k molarity) (eq ?k stoichiometry)))
   (given (symbol "m"))
   (given (symbol "M"))
   (not (equation-derived (id "chem_moles")))
   =>
   (assert (equation-derived
      (id "chem_moles")
      (principle-key "kb.p.chem_moles")
      (expr "n = m / M")
      (rule "r-chem-moles-from-mass")
      (deps "n" "m" "M")
      (hint-key "kb.hint.chem_moles")))
   (assert (trace-step
      (rule "r-chem-moles-from-mass")
      (principle-key "kb.p.chem_moles")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=n = m / M"))))

(defrule r-chem-molarity
   "Molar concentration of solution: C = n / V"
   (problem-scenario (subject chemistry) (kind molarity))
   (equation-derived (id "chem_moles"))
   (given (symbol "V"))
   (goal (symbol "C"))
   (not (equation-derived (id "chem_molarity")))
   =>
   (assert (equation-derived
      (id "chem_molarity")
      (principle-key "kb.p.chem_molarity")
      (expr "C = n / V")
      (rule "r-chem-molarity")
      (deps "C" "n" "V")
      (hint-key "kb.hint.chem_molarity")))
   (assert (trace-step
      (rule "r-chem-molarity")
      (principle-key "kb.p.chem_molarity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=C = n / V"))))

