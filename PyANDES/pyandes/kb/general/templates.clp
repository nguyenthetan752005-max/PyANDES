;;; ============================================================================
;;; PyANDES KB -- General fact templates (CLIPSpy)
;;; Purpose : Domain-agnostic `deftemplate` declarations shared by all subjects
;;;           (problem-scenario, given, goal, vector-goal, equation-derived,
;;;           trace-step, error-diagnosis).
;;; Source  : mapped from Andes `Knowledge/Ontology.cl` and solver data structures.
;;; Order   : loaded first, before any subject rule.
;;; Notes   : English symbols only; all display text resolved via `data/i18n/*.json`.
;;; ============================================================================

(deftemplate problem-scenario
   (slot id (type STRING))
   (slot subject (type SYMBOL) (default physics))
   (slot kind (type SYMBOL)))

(deftemplate given
   (slot symbol (type STRING))
   (slot value (type FLOAT))
   (slot unit (type STRING) (default "")))

(deftemplate goal
   (slot symbol (type STRING))
   (slot unit (type STRING) (default "")))

;;; Inferred SolutionGraph nodes (pure symbols + i18n keys)
(deftemplate vector-goal
   (slot symbol (type STRING))
   (slot quantity-kind (type STRING) (default "force"))
   (slot direction (type STRING) (default "any")) ; right | left | up | down | angle
   (slot angle-deg (type FLOAT) (default -1.0))
   (slot angle-tol (type FLOAT) (default 20.0))
   (slot optional (type SYMBOL) (default no))
   (slot rule (type STRING))
   (slot hint-key (type STRING) (default ""))
   (multislot hint-params))

(deftemplate equation-derived
   (slot id (type STRING))
   (slot principle-key (type STRING))
   (slot expr (type STRING))
   (slot rule (type STRING))
   (multislot deps)
   (slot hint-key (type STRING) (default ""))
   (multislot hint-params))

(deftemplate trace-step
   (slot rule (type STRING))
   (slot principle-key (type STRING))
   (slot detail-key (type STRING))
   (multislot detail-params))

;;; Declarative KB error diagnosis rules (mapped from Andes `KB/errors.cl`)
(deftemplate error-diagnosis
   (slot id (type STRING))
   (slot step-key (type STRING) (default "equation"))
   (slot kind (type STRING) (default "eq_contains"))
   (slot needle (type STRING) (default ""))
   (slot msg-key (type STRING))
   (multislot msg-params)
   (slot rule (type STRING)))

