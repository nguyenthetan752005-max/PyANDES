;;; ============================================================================
;;; PyANDES KB -- Mathematics rule set (CLIPSpy IF-THEN)
;;; Purpose : Geometry and algebra basics (Pythagorean theorem, linear equation).
;;; Source  : PyANDES extension (no direct Andes KB source).
;;; Rules   : r-math-pythagoras-hypotenuse, r-math-linear-equation.
;;; Order   : after `general/`.
;;; Notes   : isolated from physics/chemistry symbols; prose via i18n.
;;; ============================================================================

(defrule r-math-pythagoras-hypotenuse
   "Pythagorean theorem for a right triangle: c^2 = a^2 + b^2"
   (problem-scenario (subject math) (kind right-triangle))
   (given (symbol "a"))
   (given (symbol "b"))
   (goal (symbol "c"))
   (not (equation-derived (id "math_pythagoras")))
   =>
   (assert (equation-derived
      (id "math_pythagoras")
      (principle-key "kb.p.math_pythagoras")
      (expr "c^2 = a^2 + b^2")
      (rule "r-math-pythagoras-hypotenuse")
      (deps "c" "a" "b")
      (hint-key "kb.hint.math_pythagoras")))
   (assert (trace-step
      (rule "r-math-pythagoras-hypotenuse")
      (principle-key "kb.p.math_pythagoras")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=c^2 = a^2 + b^2"))))

(defrule r-math-linear-equation
   "Single-variable linear equation: a * x + b = c"
   (problem-scenario (subject math) (kind linear-equation))
   (given (symbol "a"))
   (given (symbol "b"))
   (given (symbol "c"))
   (goal (symbol "x"))
   (not (equation-derived (id "math_linear")))
   =>
   (assert (equation-derived
      (id "math_linear")
      (principle-key "kb.p.math_linear")
      (expr "a * x + b = c")
      (rule "r-math-linear-equation")
      (deps "a" "x" "b" "c")
      (hint-key "kb.hint.math_linear")))
   (assert (trace-step
      (rule "r-math-linear-equation")
      (principle-key "kb.p.math_linear")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=a * x + b = c"))))

