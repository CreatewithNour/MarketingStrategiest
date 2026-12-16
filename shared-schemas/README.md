# Exchange contract

Draft 2020-12. [Brief](brief.json) contains product ID, raw information and commercial context. The [register](findings.json) is a list of unique source records scoped by two-digit steps. Every input contains brief, findings and upstream, an object keyed by required stage number. Include scoped findings and those cited by upstream rows. Supply the entire register to 12. Each report contains summary, open_questions (blocking issues only) and typed row arrays. Each row has immutable ID, F sources, rationale, confidence and limitations. Use explicit unknown with consequence for nonessential gaps. Never invent a row to satisfy validation.

|Prefix|Meaning and links|
|---|---|
|PR, F|Single SKU and research finding|
|ME, B, CL|Mechanism, benefit → ME, claim → B|
|CO, G|Competitor or alternative, gap → CO list|
|I, PA, D, OB, VOC|Insight defines unique pain (problem), desire (aspiration), objection (criteria or veto) IDs and their context. Language points to I|
|P, PS, S|Persona → anchor I. Psychology carries that P and its PA/D/OB. Market assessment carries P and CO|
|POS, O|Position → P, G and B. Offer → POS|
|A, M|Angle binds P, friction, benefit, mechanism, position and offer. Message adds S and awareness|
|C, T|Concept → M with embedded test ID and variations|
|H, V, IMG, COPY|Hook → C. Video or image → H, C, M, A, P, O and CL. External copy inherits via V or IMG|

Use prefix, hyphen and stable unique suffix. Keep IDs project-local. Priority 1 is first. Cite original findings alongside decision links. Read human-readable labels by resolving IDs, never guessing from slugs. Copy variants can be logged as COPY ID plus field and index within a fixed snapshot. Issue new IDs when reordering published variants.

[tools/contracts.py](../tools/contracts.py) owns the field catalog. Run it from the root to rebuild portable self-contained schemas and the graph. Update related templates, examples and tests when changing fields. Editable templates show patterns and enum options. Expand arrays to schema counts, replace all instructions and use [] for resolved open_questions. See the [complete fixture](../project-outputs/demo).

Imported agency packets additionally contain scoped agency metadata, including language permissions and commercial terms where applicable. See the [integration contracts](../INTEGRATIONS.md).
