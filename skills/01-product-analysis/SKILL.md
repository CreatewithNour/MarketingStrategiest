---
name: 01-product-analysis
description: "Analyze a SKU and separate verified features from benefit hypotheses and defensible claims. Use for product intelligence requests or stage 01 of e-commerce campaign planning."
---

# Product intelligence

Analyze a SKU and separate verified features from benefit hypotheses and defensible claims. Own only **products, mechanisms, benefits, claims**. Leave upstream decisions unchanged.

1. Resolve this skill's real directory. Read [workflow rules](../../ORCHESTRATOR.md) and [evidence protocol](../../shared-knowledge/RESEARCH.md). Require a brief, scoped findings and reports **none** under [input contract](schemas/input.json). Optional evidence includes sample tests, packing list, returns and service terms. Ask for missing essentials before approval.
2. Follow [execution](methodology/run.md) with [selection rules](decision-rules/select.md). Consult the [field guide](frameworks/guide.md) for techniques and [references](references/index.md) for attribution.
3. Fill [report template](templates/report.json) per [output contract](schemas/output.json). Expand repeated rows, choose enums, replace patterns with IDs, and use an empty open_questions array only when no blockers remain. Include the readable decision or production tables. See [example](examples/worked.md).
4. Run [review](checklists/review.md), [cases](tests/cases.md) and the workflow check. Complete when every required deliverable is traceable, usable and accepted. Otherwise return the gap and next research action.
