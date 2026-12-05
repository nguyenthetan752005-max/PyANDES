;;; ============================================================================
;;; PyAndes Physics Knowledge Base -- Physics-Specific Fact Templates
;;; Loaded only when `subject = physics` to keep domain ontologies isolated.
;;; Mapped from Andes `KB/Ontology.cl`, `KB/dynamics.cl`, `KB/circuit-ontology.cl`.
;;; ============================================================================

(deftemplate body
   (slot name (type STRING) (default "block"))
   (slot mass-var (type STRING) (default "m"))
   (slot accel-var (type STRING) (default "a")))

(deftemplate surface
   (slot kind (type SYMBOL)) ; horizontal | inclined
   (slot has-friction (type SYMBOL) (default no)) ; yes | no
   (slot angle-var (type STRING) (default "alpha"))
   (slot mu-var (type STRING) (default "mu"))
   (slot normal-var (type STRING) (default "N"))
   (slot friction-var (type STRING) (default "f_ms")))

(deftemplate applied-force
   (slot symbol (type STRING))
   (slot direction (type SYMBOL) (default right))) ; right | left | up | down

(deftemplate gravity-field
   (slot symbol (type STRING) (default "g"))
   (slot weight-var (type STRING) (default "P")))

(deftemplate circuit-element
   (slot kind (type SYMBOL)) ; source | resistor
   (slot name (type STRING))
   (slot value-var (type STRING))
   (slot connection (type SYMBOL) (default series))) ; series | parallel
