;;; ============================================================================
;;; PyAndes Knowledge Base -- Fact Templates (CLIPSpy)
;;; Language-agnostic ontology mapped from Andes `Knowledge/Ontology.cl` & `Problem.cl`.
;;; All user-facing prose lives in `pyandes/data/i18n/*.json` (Separation of Concerns).
;;; ============================================================================

(deftemplate problem-scenario
   (slot id (type STRING))
   (slot kind (type SYMBOL))) ; horizontal-pull | inclined-plane | vector-projection | kinematics

(deftemplate body
   (slot name (type STRING) (default "block"))
   (slot mass-var (type STRING) (default "m")))

(deftemplate surface
   (slot kind (type SYMBOL)) ; horizontal | inclined
   (slot has-friction (type SYMBOL) (default no)) ; yes | no
   (slot angle-var (type STRING) (default "alpha"))
   (slot mu-var (type STRING) (default "mu")))

(deftemplate applied-force
   (slot symbol (type STRING))
   (slot direction (type SYMBOL) (default right))) ; right | left | up | down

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
