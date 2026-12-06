;;; ============================================================================
;;; PyANDES KB -- Work and mechanical energy rule set (CLIPSpy IF-THEN)
;;; Purpose : Work done by a constant force, kinetic/potential energy and
;;;           conservation of mechanical energy.
;;; Source  : mapped from Andes `KB/work-energy.cl`.
;;; Rules   : r-work-constant-force, r-kinetic-energy, r-mechanical-energy-drop.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-work-constant-force
   "Work done by constant force parallel to displacement: W = F * s"
   (given (symbol "F"))
   (given (symbol "s"))
   (goal (symbol "W"))
   (not (given (symbol "theta")))
   (not (equation-derived (id "work_fs")))
   =>
   (assert (equation-derived
      (id "work_fs")
      (principle-key "kb.p.work_def")
      (expr "W = F * s")
      (rule "r-work-constant-force")
      (deps "W" "F" "s")
      (hint-key "kb.hint.work_fs")))
   (assert (trace-step
      (rule "r-work-constant-force")
      (principle-key "kb.p.work_def")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=W = F * s"))))

(defrule r-kinetic-energy
   "Translational kinetic energy: K = 0.5 * m * v^2"
   (given (symbol "m"))
   (given (symbol "v"))
   (goal (symbol "K"))
   (not (equation-derived (id "kinetic_energy")))
   =>
   (assert (equation-derived
      (id "kinetic_energy")
      (principle-key "kb.p.kinetic_energy")
      (expr "K = 0.5 * m * v^2")
      (rule "r-kinetic-energy")
      (deps "K" "m" "v")
      (hint-key "kb.hint.kinetic_energy")))
   (assert (trace-step
      (rule "r-kinetic-energy")
      (principle-key "kb.p.kinetic_energy")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=K = 0.5 * m * v^2"))))

(defrule r-mechanical-energy-drop
   "Conservation of mechanical energy for free drop from rest at height h: 0.5 * m * v^2 = m * g * h"
   (given (symbol "m"))
   (given (symbol "h"))
   (given (symbol "g"))
   (goal (symbol "v"))
   (not (surface))
   (not (equation-derived (id "energy_drop")))
   =>
   (assert (equation-derived
      (id "potential_top")
      (principle-key "kb.p.potential_energy")
      (expr "U_g = m * g * h")
      (rule "r-mechanical-energy-drop")
      (deps "U_g" "m" "g" "h")
      (hint-key "kb.hint.potential_energy")))
   (assert (equation-derived
      (id "kinetic_bottom")
      (principle-key "kb.p.kinetic_energy")
      (expr "K = 0.5 * m * v^2")
      (rule "r-mechanical-energy-drop")
      (deps "K" "m" "v")
      (hint-key "kb.hint.kinetic_energy")))
   (assert (equation-derived
      (id "energy_drop")
      (principle-key "kb.p.energy_conservation")
      (expr "K = U_g")
      (rule "r-mechanical-energy-drop")
      (deps "K" "U_g")
      (hint-key "kb.hint.energy_conservation")))
   (assert (trace-step
      (rule "r-mechanical-energy-drop")
      (principle-key "kb.p.energy_conservation")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=0.5 * m * v^2 = m * g * h"))))

