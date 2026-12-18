---
name: 14-creative-performance-interpretation-iteration
description: Interpret supplied advertising results and recommend evidence-linked revisions to messaging, angles, hooks, concepts and scripts.
---


For new video campaigns follow the [v2 role guide](../../VIDEO.md#decisions-by-role) and [framework registry](../../shared-knowledge/frameworks.psv). Interpret measured results and identify fatigue or iteration candidates. Use the v2 plan in place of legacy report instructions below.
# Creative Performance Interpretation & Iteration

Use authorized exports only. For v2 follow the feedback instructions in VIDEO.md. For legacy projects require a reviewed test in report 11, the experimental ledger, denominators, window, currency, attribution, cohort, creative revision and actual cost basis. No ad account access or automated spend.

1. Map each arm to a [performance row](../../shared-schemas/performance.json). Use an array for `python tools/agency.py performance PROJECT ROWS.json`. Preserve the original protected source. The tool rejects unknown tests and variants. See [definitions](../../evaluation/EXPERIMENTS.md).
2. Ask the reporting owner about discrepancies, lag, allocation and eligibility. Never collect campaign data, reconcile accounts, manage budgets or report financials. Reject comparisons across incompatible definitions. Report each metric with its denominator. Undefined rates remain unknown.
3. Compare against the predeclared decision rule with uncertainty bounds when justified by the design and data. Distinguish exposure, retention, click quality, purchase and contribution. A descriptive difference alone cannot establish lift.
4. Write performance.md using the [diagnostic guide](diagnosis.md). Map recommendation to T, asset, hypothesis, effect, confidence, confounds, next action, owning report and what would disprove it. Include a negative result. Do not label a winner without causal support.
5. Return reviewable findings to the director. Send de-identified research questions to Repository 1 for the next revision. Never insert speculative diagnoses into the live evidence register.

**Challenge** — If clicks improve while contribution turns negative, check pricing, refund timing and customer mix before proposing a creative change.
