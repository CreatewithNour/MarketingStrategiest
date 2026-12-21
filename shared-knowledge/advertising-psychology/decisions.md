# From customer evidence to a video decision

Read the [source notes](principles.json), [viewer journey](guide.md) and [review exercises](../../evaluation/JUDGMENT.md). Use one private `ads[].reasoning` record in the [video plan](../../examples/fold/treatments.json). The same record follows the selected angle through its awareness row to the persona. The compiled framework selection includes the principle notes and supporting IDs. Keep this analysis private.

## Find the outcome

1. **Start with a decision.** Identify who is trying to do what, when, the current alternative, the cost of switching and the strongest reason to decline. Keep the original excerpt, permission, source and dissent in research. Write interpretations separately. An observation can suggest several explanations.
2. **Trace the value.** Use Means-End Chain to connect an exact feature with a consequence in use and then a personal value. Cite the selected persona's finding and the exact product test for the functional outcome. For each additional level, cite the customer finding that justifies considering it. A reported experience requires an exact-product record describing that change. Even then it is one account. Mark inference as hypothesis. Omit unsupported levels.
3. **Rank desires.** Give each a stable ID and a distinct priority, with 1 first. Compare urgency in context, independent origins, contrary accounts, intent, product fit and risk. Explain missing or biased coverage. Select one desire. Justify any departure from the first choice. Never invent a second desire to fill the list.
4. **Describe a small transformation.** Write the observable before and after plus the current belief and the smallest credible next belief. Identify what evidence could change the buyer's mind. No promised life transformation or guaranteed emotional result.
5. **Develop the Big Idea.** Compare two explanations of the same tension. Keep one proposition a viewer could repeat. In `idea` cite the customer, the tested mechanism and a documented alternative. State a specific difference and what the viewer learns at the reveal. Reject a generic benefit that survives swapping in any competitor.

|Possible consequence in a fictional card-holder exercise|Evidence needed|
|---|---|
|Functional — the next line stays visible on this dry card|A card-fit demonstration and an account of losing the line|
|Emotional — feeling less interrupted|An account about interruption or relief. A fit test alone says nothing about relief.|
|Social — a second cook can follow along|Accounts of sharing instructions and a check of visibility from both positions|
|Identity — keeping a family cooking tradition|A buyer who voluntarily describes this value and connects it to the occasion|

The example plan omits social and identity outcomes. Its simulated buyer problem has no real original voice. The exercise must stay provisional.

## Choose a principle

Use the smallest defensible intervention. Select the framework for message structure separately. Determine whether the obstacle is understanding, uncertainty about effort, relevance, trust or terms. Consider awareness, market sophistication, funnel, competing claims and available proof. Compare a plain explanation with one proposed change. If no principle fits the evidence, keep the draft on hold.

For each choice, name its one-based scene, cite customer evidence and a finding used in that scene, explain why the cue fits this audience now, and describe the changed message. State a plausible competing explanation, a limitation and a safeguard. Keep the material facts equally clear in both variants. A lack of attention may reflect an irrelevant outcome. More curiosity cannot repair a misleading promise.

For example, a buyer unsure how to use the slot could mentally rehearse the insertion. Test showing that use step against naming the slot. If buyers already understand insertion and doubt size, choose legible dimensions and test accurate fit recall instead. A narrative could distract from the exclusion. Avoid shame, inferred vulnerabilities, fabricated urgency, fake reference prices and selective evidence. Leave visual, format and audio execution to Repo 3.

## Make the prediction testable

Complete the existing test fields plus reasoning.prediction. Specify one control, the isolated change, why it should affect the primary metric, direction, practical success criterion, falsifying result, safety measure, window and stopping rule. A noisy result may remain inconclusive. An increase in views alone says nothing about purchases. Reconcile the test with the [experiment ledger](../../skills/13-advertising-testing-strategist/ledger.md).

|sample.design|Required decision|
|---|---|
|exploratory|State scope and stopping_basis. Use for discovery, bundled changes or a feasibility run. No confirmatory inference. Blocked in validate mode.|
|two-proportions|For one binary event per independent randomized unit, equal allocation and a fixed horizon, supply baseline, baseline_source, alternative, two-sided alpha, power, per_arm, unit and horizon. Use fractions. The alternative is the smallest useful target rate.|
|external|For continuous, rare, clustered, repeated, sequential or adjusted tests, document method, assumptions, calculation_reference, unit, horizon and per_arm. Independent review must verify the attached calculation.|

The two-rate check uses the normal approximation with the pooled rate under the null and arm-specific variances under the alternative. With m = (p+q)/2, round up the square of
`(z(1-alpha/2) sqrt(2m(1-m)) + z(power) sqrt(p(1-p)+q(1-q))) / (q-p)`.
For synthetic rates 0.10 and 0.12, alpha 0.05 and power 0.80, this gives 3,841 per arm before attrition. Check expected event counts, multiplicity, randomization, realistic traffic, conversion lag and approved costs. A sample requirement grants no spending authority.
