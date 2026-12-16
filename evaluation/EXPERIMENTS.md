# Creative testing and feedback

Every C carries a [test plan](../shared-schemas/test.json). Before launch map T to concrete asset and variant IDs, hypothesis, audience, randomization unit, exclusion window, control or explicit absence, expected behavior, primary metric, guardrails, attribution, minimum useful effect, sample, stopping rule, success threshold and next action. Use actual baseline, variability, desired power, error tolerance and business costs. Without them request inputs and keep the plan provisional.

|Question|Vary|Hold stable|
|---|---|---|
|Persona or awareness cohorts|One eligibility definition|Delivery and message. Observational audience differences may confound causal claims|
|Angle|Buying reason|Audience, offer and production grammar|
|Message|Belief bridge|Reason and proof|
|Offer|One authorized term|Creative, audience and channel. Mirror term at checkout|
|Concept|Staging idea|Message and format|
|Format|Static versus video treatment|Message, proof and comparable inventory. Document placement confounds|
|Hook, headline, primary text or CTA|One named component per test|Body, objective, destination, delivery and all other copy|
|Demonstration or visual style|One physical view or one treatment|Conditions, script, offer and time|

Randomize comparable traffic where possible. Deduplicate users, watch allocation drift, audience overlap, learning changes and seasonality. Freeze budget rules and attribution. Label bundled changes exploratory. A package difference cannot identify which element caused it. Predeclare comparison corrections for many variants. Wait for the planned horizon and conversion lag. Check intervals and guardrails before a decision. Insufficient sample, tracking gaps or broken randomization imply inconclusive. Keep control or repeat. No universal thresholds or inferred winner from clicks.

## Measurement

Supply one [row](../shared-schemas/performance.json) per arm to `python tools/metrics.py ROW.json`. Use the same timezone, currency, dates, attribution model and denominators. For a still use zero starts, hooks and retained. Undefined ratios return null. Source counts must be nonduplicated under the chosen event definitions.

- Hook rate = plays reaching the defined hook time / starts. Retention = plays reaching a later defined point / starts. Use nested counts.
- CTR = outbound clicks / impressions. CPC = ad spend / outbound clicks. Landing conversion = attributed orders / landing sessions. CPA here = spend / attributed orders, distinct from new-customer cost.
- ROAS = attributed net revenue / spend. AOV = net revenue / orders. Reconcile cancellations, refunds and taxes consistently. Contribution after ads = net revenue less non-ad variable costs and spend. Margin divides this contribution by positive net revenue.
- Custom metrics such as qualified visits per randomized viewer need their own event definition and denominator. Attach raw denominators, uncertainty and window to every conclusion. Descriptive arithmetic does not establish lift.

Store measured exports privately. Add a performance finding with T, assets, observed effect, bounds, confounds, interpretation and scope. If first-frame retention falls, inspect H and opening continuity. If clicks rise and qualified visits fall, inspect promise mismatch at 10–12. If orders rise and contribution falls, revisit 08 and returns. Route repeated objection signals to 03. Scope findings to the affected steps and rerun descendants. Document negative results and retest before transferring a learning to another audience.
