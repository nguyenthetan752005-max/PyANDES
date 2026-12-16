;;; ============================================================================
;;; PyANDES KB -- Vectors rule set (CLIPSpy IF-THEN)
;;; Purpose : Vector representation, axis choice and projection / components.
;;; Source  : mapped from Andes `KB/vectors.cl`.
;;; Rules   : r-vector-projection-west-of-north.
;;; Order   : after `general/` and `physics_templates.clp`.
;;; Notes   : variable-agnostic; prose via `data/i18n/*.json`.
;;; ============================================================================

;;; --------------------------------------------------------------------------
;;; 4. VECTOR PROJECTION (ANDES VEC1AY BENCHMARK)
;;; --------------------------------------------------------------------------

(defrule r-vector-projection-west-of-north
   "Displacement vector projection at angle theta west of north (+Oy)"
   (problem-scenario (kind vector-projection))
   (given (symbol "d"))
   (given (symbol "theta") (value ?th))
   (goal (symbol "dy"))
   (not (equation-derived (id "vec_proj_y")))
   =>
   (bind ?math-ang (+ 90.0 ?th))
   (assert (vector-goal
      (symbol "d")
      (quantity-kind "displacement")
      (direction "angle")
      (angle-deg ?math-ang)
      (angle-tol 25.0)
      (optional no)
      (rule "r-vector-projection-west-of-north")
      (hint-key "kb.hint.vec_proj_d")
      (hint-params (str-cat "angle=" ?math-ang))))
   (assert (equation-derived
      (id "vec_proj_y")
      (principle-key "kb.p.vec_proj_y")
      (expr "dy = d * cos(theta)")
      (rule "r-vector-projection-west-of-north")
      (deps "dy" "d" "theta")
      (hint-key "kb.hint.vec_proj_y")))
   (assert (trace-step
      (rule "r-vector-projection-west-of-north")
      (principle-key "kb.p.vec_proj")
      (detail-key "kb.trace.vec_proj_y")
      (detail-params (str-cat "angle=" ?math-ang)))))
