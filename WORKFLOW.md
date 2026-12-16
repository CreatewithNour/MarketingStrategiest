# Operating sequence

|Phase|Ready work|Gate before continuing|
|---|---|---|
|Research|01 then 02 and 03 independently|Variant and claim boundaries, sampled alternatives, customer coding and rights|
|Understanding|04 after 03, then 05 and 06 independently once their dependencies exist|Behavioral segments, credible proof, category history separate from awareness|
|Strategy|07 → 08 → 09 → 10|Defensible frame, term eligibility, differentiated motives, one belief shift per cell|
|Creative|11 → 12|Testable concepts, production feasibility, approved claims and terms|
|Evaluation|Review, controlled experiments and scoped revisions|Human release decision, comparable data and measured outcomes|

## Project layout and commands

Use a private working directory. Examples below assume a POSIX shell in the repository root and a reviewed project in P. For contract details see [exchange](shared-schemas/README.md).

```sh
P=project-outputs/my-product
python tools/workflow.py status "$P"
python tools/workflow.py packet "$P" 01 > "$P/input-01.json"
# Write 01.json from this packet and review 01.md with the rubric.
python tools/workflow.py check "$P/input-01.json" 01 --output "$P/01.json"
# Set REVIEWER to the actual authorized reviewer's identifier after review.
python tools/workflow.py accept "$P" 01 --packet "$P/input-01.json" --reviewer "$REVIEWER"
python tools/workflow.py status "$P"
```

Repeat for the required ready steps. The packet command requires accepted ancestors. status is informational. verify fails unless the whole project is current. To run just one skill without history, provide a complete standalone input JSON and use check. Example invocation for a Codex session follows.

> Use $09-marketing-angles with the supplied stage 09 packet. Separate buying motivations, return JSON and a readable priority matrix, and run standalone validation. Flag missing evidence.

A new interview assigned only to 03 leaves independent competitor work intact. Revisit 03, then 04, 05 and 06, onward through affected strategy and creative. If only a shot changes, keep the approved concept, issue a new H or V and update its copy links and test mapping in 12. If the concept itself changes reopen 11. For another platform fork the project context and revalidate placement, audience, policy and release conditions.
