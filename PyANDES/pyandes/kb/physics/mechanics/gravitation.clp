;;; ============================================================================
;;; PyANDES KB -- Gravitation rule set (CLIPSpy IF-THEN)
;;; Purpose : Newton's law of universal gravitation.
;;; Source  : mapped from Andes `KB/dynamics.cl` (gravitation).
;;; Rules   : r-newton-gravitation.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-newton-gravitation
   "Newton's law of universal gravitation: F_g = G * m1 * m2 / r^2"
   (given (symbol "G"))
   (given (symbol "m1"))
   (given (symbol "m2"))
   (given (symbol "r"))
   (goal (symbol "F_g"))
   (not (equation-derived (id "gravitation")))
   =>
   (assert (equation-derived
      (id "gravitation")
      (principle-key "kb.p.gravitation")
      (expr "F_g = G * m1 * m2 / r^2")
      (rule "r-newton-gravitation")
      (deps "F_g" "G" "m1" "m2" "r")
      (hint-key "kb.hint.gravitation")))
   (assert (trace-step
      (rule "r-newton-gravitation")
      (principle-key "kb.p.gravitation")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=F_g = G * m1 * m2 / r^2"))))

(defrule r-orbital-velocity
   "Orbital velocity: v_orb = sqrt(G * M / r)"
   (given (symbol "G"))
   (given (symbol "M"))
   (given (symbol "r"))
   (goal (symbol "v_orb"))
   (not (equation-derived (id "orbital_v")))
   =>
   (assert (equation-derived
      (id "orbital_v")
      (principle-key "kb.p.orbital_velocity")
      (expr "v_orb = sqrt(G * M / r)")
      (rule "r-orbital-velocity")
      (deps "v_orb" "G" "M" "r")
      (hint-key "kb.hint.orbital_velocity")))
   (assert (trace-step
      (rule "r-orbital-velocity")
      (principle-key "kb.p.orbital_velocity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v_orb = sqrt(G * M / r)"))))

(defrule r-gravitational-potential-energy
   "Gravitational potential energy: U_g = -G * M * m / r"
   (given (symbol "G"))
   (given (symbol "M"))
   (given (symbol "m"))
   (given (symbol "r"))
   (goal (symbol "U_g"))
   (not (equation-derived (id "grav_pe")))
   =>
   (assert (equation-derived
      (id "grav_pe")
      (principle-key "kb.p.gravitational_pe")
      (expr "U_g = -G * M * m / r")
      (rule "r-gravitational-potential-energy")
      (deps "U_g" "G" "M" "m" "r")
      (hint-key "kb.hint.gravitational_pe")))
   (assert (trace-step
      (rule "r-gravitational-potential-energy")
      (principle-key "kb.p.gravitational_pe")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=U_g = -G * M * m / r"))))

(defrule r-escape-velocity
   "Escape velocity: v_esc = sqrt(2 * G * M / R)"
   (given (symbol "G"))
   (given (symbol "M"))
   (given (symbol "R"))
   (goal (symbol "v_esc"))
   (not (equation-derived (id "escape_v")))
   =>
   (assert (equation-derived
      (id "escape_v")
      (principle-key "kb.p.escape_velocity")
      (expr "v_esc = sqrt(2 * G * M / R)")
      (rule "r-escape-velocity")
      (deps "v_esc" "G" "M" "R")
      (hint-key "kb.hint.escape_velocity")))
   (assert (trace-step
      (rule "r-escape-velocity")
      (principle-key "kb.p.escape_velocity")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=v_esc = sqrt(2 * G * M / R)"))))
