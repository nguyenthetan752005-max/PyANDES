;;; ============================================================================
;;; PyANDES KB -- Rotational mechanics rule set (CLIPSpy IF-THEN)
;;; Purpose : Torque, angular acceleration, rotational kinetic energy and
;;;           angular momentum.
;;; Source  : mapped from Andes `KB/dynamics.cl` (rigid-body rotation).
;;; Rules   : r-torque, r-angular-acceleration, r-rotational-kinetic-energy,
;;;           r-angular-momentum.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

(defrule r-torque
   "Torque about an axis: tau = F * r * sin(theta)"
   (given (symbol "F"))
   (given (symbol "r"))
   (given (symbol "theta"))
   (goal (symbol "tau"))
   (not (equation-derived (id "torque")))
   =>
   (assert (equation-derived
      (id "torque")
      (principle-key "kb.p.torque")
      (expr "tau = F * r * sin(theta)")
      (rule "r-torque")
      (deps "tau" "F" "r" "theta")
      (hint-key "kb.hint.torque")))
   (assert (trace-step
      (rule "r-torque")
      (principle-key "kb.p.torque")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=tau = F * r * sin(theta)"))))

(defrule r-angular-acceleration
   "Newton's second law for rotation: alpha_ang = tau / I"
   (given (symbol "tau"))
   (given (symbol "I"))
   (goal (symbol "alpha_ang"))
   (not (equation-derived (id "newton2_rotation")))
   =>
   (assert (equation-derived
      (id "newton2_rotation")
      (principle-key "kb.p.newton2_rotation")
      (expr "alpha_ang = tau / I")
      (rule "r-angular-acceleration")
      (deps "alpha_ang" "tau" "I")
      (hint-key "kb.hint.newton2_rotation")))
   (assert (trace-step
      (rule "r-angular-acceleration")
      (principle-key "kb.p.newton2_rotation")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=alpha_ang = tau / I"))))

(defrule r-rotational-kinetic-energy
   "Rotational kinetic energy: K_rot = 0.5 * I * omega^2"
   (given (symbol "I"))
   (given (symbol "omega"))
   (goal (symbol "K_rot"))
   (not (equation-derived (id "rotational_ke")))
   =>
   (assert (equation-derived
      (id "rotational_ke")
      (principle-key "kb.p.rotational_ke")
      (expr "K_rot = 0.5 * I * omega^2")
      (rule "r-rotational-kinetic-energy")
      (deps "K_rot" "I" "omega")
      (hint-key "kb.hint.rotational_ke")))
   (assert (trace-step
      (rule "r-rotational-kinetic-energy")
      (principle-key "kb.p.rotational_ke")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=K_rot = 0.5 * I * omega^2"))))

(defrule r-angular-momentum
   "Angular momentum: L_ang = I * omega"
   (given (symbol "I"))
   (given (symbol "omega"))
   (goal (symbol "L_ang"))
   (not (equation-derived (id "angular_momentum")))
   =>
   (assert (equation-derived
      (id "angular_momentum")
      (principle-key "kb.p.angular_momentum")
      (expr "L_ang = I * omega")
      (rule "r-angular-momentum")
      (deps "L_ang" "I" "omega")
      (hint-key "kb.hint.angular_momentum")))
   (assert (trace-step
      (rule "r-angular-momentum")
      (principle-key "kb.p.angular_momentum")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=L_ang = I * omega"))))
