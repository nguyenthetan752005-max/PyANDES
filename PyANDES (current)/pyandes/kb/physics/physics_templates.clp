;;; ============================================================================
;;; PyANDES KB -- Physics fact templates (CLIPSpy)
;;; Purpose : Physics-specific `deftemplate`s (body, surface, applied-force,
;;;           gravity-field, circuit-element).
;;; Source  : mapped from Andes `KB/Ontology.cl`, `KB/dynamics.cl`,
;;;           `KB/circuit-ontology.cl`.
;;; Order   : after general templates, before any physics rule.
;;; Notes   : English symbols only; prose via `data/i18n/*.json`.
;;; ============================================================================

(deftemplate body
   (slot name (type STRING) (default "block"))
   (slot mass-var (type STRING) (default "m"))
   (slot accel-var (type STRING) (default "a"))
   (slot weight-var (type STRING) (default "P"))
   (slot normal-var (type STRING) (default "N"))
   (slot friction-var (type STRING) (default "f_ms")))

;;; Multi-body modelling (optional; asserted only by multi-object problems).
;;; Presence of `(multi-body)` disables the legacy single-body dynamics rules,
;;; which are replaced by per-body rule variants producing unique equation ids.
(deftemplate multi-body
   (slot note (type STRING) (default "")))

(deftemplate force-on-body
   (slot force (type STRING))
   (slot body (type STRING)))

(deftemplate solved-body
   (slot rule (type STRING))
   (slot body (type STRING)))

;;; N-element resistor network (optional). The author supplies the symbolic sum
;;; explicitly (CLIPSpy lacks `$?multifield` matching / `str-explode`), e.g.
;;;   (resistor-network (kind series) (name "net1") (sum "R1 + R2 + R3"))
;;;   (resistor-network (kind parallel) (name "net1") (sum "1/R1 + 1/R2 + 1/R3"))
(deftemplate resistor-network
   (slot kind (type SYMBOL))
   (slot name (type STRING))
   (slot sum (type STRING)))

(deftemplate solved-network
   (slot kind (type SYMBOL))
   (slot name (type STRING)))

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
