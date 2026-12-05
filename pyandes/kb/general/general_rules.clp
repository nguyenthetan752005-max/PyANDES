;;; ============================================================================
;;; PyAndes General Knowledge Base -- Cross-Subject General Rules
;;; Applies to any subject when generic mathematical patterns are asserted.
;;; ============================================================================

(defrule r-general-direct-proportion
   "Universal proportionality relation: y = k * x"
   (problem-scenario (kind direct-proportion))
   (given (symbol "k"))
   (given (symbol "x"))
   (goal (symbol "y"))
   (not (equation-derived (id "gen_prop")))
   =>
   (assert (equation-derived
      (id "gen_prop")
      (principle-key "kb.p.direct_proportion")
      (expr "y = k * x")
      (rule "r-general-direct-proportion")
      (deps "y" "k" "x")
      (hint-key "kb.hint.direct_proportion")))
   (assert (trace-step
      (rule "r-general-direct-proportion")
      (principle-key "kb.p.direct_proportion")
      (detail-key "kb.trace.eq_derived")
      (detail-params "eq=y = k * x"))))

