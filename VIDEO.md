# Video campaign workflow

This is the default for new video campaigns. Repo 1 (ai-market-research) supplies evidence. Repo 2 (MarketingStrategiest) owns strategy, copy and scripts. Repo 3 (ai-video-creative-skills) owns all styles and production prompts. No network collection, production, publishing or spend occurs here. Use [v1](WORKFLOW.md) for existing report projects and still or carousel requests. Never route a blocked v2 video through v1 to evade review.

## Run a rehearsal

Install requirements.txt. Start from the root. This simulation deliberately lacks customer interviews, verified terms for live use and a style. Its provisional language is a writing exercise.

```sh
WORK=$(mktemp -d)
R=examples/fold/research-package.v1.json
C=examples/fold/campaign.json
P=examples/fold/video-plan.v2.json
python tools/video.py assess --research "$R" --campaign "$C"
python tools/video.py draft --research "$R" --campaign "$C" --plan "$P" --out "$WORK/draft"
```

Open the five Markdown reports and quality-control-report.json. The 21 top-level JSON files include one private master and 20 derived views. Only edit source inputs. Discard outdated views. The private directory also contains review and research-request forms. Never send the master, reviews, raw findings, customer identities or rights records to production.

## Run a real project

The director and specialists write the [plan](shared-schemas/video-plan.v2.json) in a private folder. Python checks the records and compiles them. It cannot infer truth or write a campaign from an empty file. Use the [exercise](examples/fold/video-plan.v2.json) for shape only. Keep the original [research and merchant inputs](INTEGRATIONS.md) separate. Keep the same project ID across revisions, map every F ID to the original source IDs and preserve the package, product and VOC IDs. For a native export follow the [Repo 1 adapter instructions](RESEARCH-EXCHANGE.md). Keep the original flags and previous master through export. Never overwrite accepted work.

1. Run assess with the real R and C paths. Compare dates, coverage, sample bias, exact SKU and contradictory findings. Record conflicting IDs and the affected decision in the research package conflicts. Use the [local gap list](shared-schemas/research-request.v2.json) even before a plan exists. Map the research questions into Repo 1’s native targeted request. For missing merchant terms or costs contact the merchant. Stop if evidence is too thin to justify an angle. A provisional exercise must be labeled. Never fill gaps with fabricated reviews, outcomes or offers.
2. Follow the [role instructions](#decisions-by-role) below in order. Reuse accepted analyses if their sources and scope still match. Write the strategy and concepts first. Use the [framework registry](shared-knowledge/frameworks.psv) at each relevant decision.
3. Follow the [native production guide](PRODUCTION.md) to inspect the approved Repo 3 catalog. Set LIB to the absolute checkout path.
4. Have Skill 10 assess complete visual style, format and audio combinations, including justified scene changes. Run match on the concept review.
5. Present up to three compatible recommendations. Record a user selection or express authorization for automatic selection.
6. Have Skill 11 adapt the script to the confirmed treatment ID. Preserve exact spoken and visible lines, claim wording and proof, limits, duration, assets and transitions. Run draft with --library and check the new fingerprint.
7. A different reviewer checks the final material against source records, checkout and dated policy. Copy private/review.json, replace PENDING and write findings for every check, including locators and scope. Only set approved true after every item passes. An unresolved check requires revision. A fingerprint detects changes, it does not authenticate people or validate prose.
8. Run the following with a new output directory. Only the approved first wave enters handoff. Manually check the receiving contract and sharing rights before transfer. Repo 3 generates any production prompts.

```sh
python tools/video.py export --library "$LIB" --research "$R" --campaign "$C" \
  --plan "$P" --review "$WORK/review.json" --out "$WORK/release"
```

### Behavioral decisions and review

Use the [decision guide](shared-knowledge/advertising-psychology/decisions.md) with skills 01, 04, 08, 11 and 13. Complete reasoning on each ad. Earlier v2 plans can still open as drafts. Missing reasoning holds release. The compiled framework selection records the behavioral source and limitations alongside the existing framework choice. The testing matrix reports per-arm requirements where applicable. Independent reviewers must complete the [eight judgments](skills/12-advertising-quality-reviewer/audit.md) for each creative, including backlog items. Generate a fresh review after migration. Legacy v1 contracts remain separate.

### Integration status

Repo 3 native requests and packages are exercised against the [pinned production workflow](PRODUCTION.md). Regenerate only Repo 2 internal schemas with `python tools/video_contracts.py`. The [research exchange](RESEARCH-EXCHANGE.md) has a separate optional dependency and synthetic contract tests.

## Decisions by role

### 00 · Director

Prioritize one commercial uncertainty. Separate source facts, interpretations, hypotheses and decisions explicitly in the writing. Tie each decision to F IDs and note disconfirming evidence. Use the product scorecard to choose hold, research, test or iterate. A strong rating never establishes validation. Reopen affected decisions on new evidence and renew review after any plan change.

### 01 · Product

Classify problem-solving, lifestyle, trending or seasonal based on observed demand over time. Walk through discovery source, problem, exact feature, mechanism, benefit and bounded outcome. Compare USP with the current workaround. Rate demand, need intensity, competitive headroom, differentiation, profitability, advertising potential and scalability separately. For each give evidence and limits or mark unknown and ask a falsifiable question. Define an observable fit test with a failure condition. Record paid validation only with measured outcomes.

### 02 · Market

Break down competitor audience, opening claim, mechanism, proof, offer and destination. Separate what was observable from interpretation. Do not infer success from ad longevity. Compare direct, substitute and no-purchase alternatives. Use SWOT and Five Forces to explain a gap. Test an eliminate/reduce/raise/create proposal only with evidence of a tradeoff. Leave sizing null without dated market denominators, reachable segments and realistic share assumptions. Show units, period and arithmetic for TAM, SAM and SOM.

### 03 · Voice

Use Repo 1’s supplied themes and VOC records to prioritize occasion, struggle, attempted remedy, failure reason, desired progress and unexpected objections. Preserve dissent, source mix, counts and limitations. Rank phrases by relevance, recurrence across independent buyers and strength of intent. Trace selected vocabulary to persona, angle and scene. Respect internal, paraphrase and quote permissions. List exact authorized VOC IDs in quotes. Preserve translations separately. Never manufacture first-person experience or treat a review as product proof.

### 04 · Personas and psychology

Apply STP to needs and behavior. Use demographics only when evidenced and decision-relevant. Rank segments by urgency, fit, reach and ability to buy. Map the job, trigger, prior belief, expectations, fears, functional, emotional and social drivers, rational criteria and reason to switch. Separate reported before/after states from hoped-for outcomes. Distinguish observed purchases from stated willingness to pay. For a limiting belief identify contrary proof and a smaller credible next belief. Test one relevant bias or persuasion principle ethically.

### 05 · Sophistication and mass desire

Use dated claim history to identify direct promise, enlarged promise, mechanism, refined mechanism or identification (1–5). Explain uncertainty. Compare desire intensity, persistence and breadth across independent sources. Name the existing desire and the mechanism connecting it to the product. Keep this judgment separate from individual awareness and funnel placement.

### 06 · Brand and positioning

Use Dunford's alternatives, attributes, value, best-fit customer and category. Draft a reason to believe and test whether a competitor could make the same statement. Align product, price, place and promotion. Record purpose, promise, personality, tone, recognizable identity, customer-led story and experience rules. Use Golden Circle, SB7 or archetypes only when useful. Supply wording examples and exclusions for website, SEO, social, affiliate and retention teams. Identity guidance confers no production technique.

### 07 · Offer and pricing

Keep merchant wording exact. Use perceived outcome and likelihood against effort and delay. Compare a bundle, good/better/best ladder, bonus, shipping, guarantee, order bump, upsell or cross-sell only as private proposals where relevant. Check reversal costs. Compare cost floor, competitive range and willingness to pay. Explain launch penetration versus premium positioning. Require defensible anchors, reference prices and clearly comparable tiers. Reject fictitious decoys, deadlines, stock pressure or savings. Confirm variable costs, taxes, returns, paid acquisition assumptions, order value and downside cases using [economics](skills/07-offer-engineering/frameworks/economics.md). Require a positive approved-offer scenario before release.

### 08 · Angles and Big Idea

Generate reasons to buy from distinct needs. Consider pain relief, desire, emotional change, convenience, lifestyle, mechanism, comparison, value or belief correction. State current belief, new belief, exact supporting proof and one memorable proposition. Prioritize by evidence, fit, distinctiveness and risk. Each angle resolves through its matrix row to a persona, stage, funnel and the market's sophistication. Challenge the promise against its limitation.

### 09 · Messaging

Create only supported persona × awareness × funnel rows. Start unaware viewers with recognition, problem-aware with friction, solution-aware with alternatives, product-aware with objections and most-aware with verified terms. Select TOFU discovery, MOFU evaluation, BOFU purchase or post-purchase use independently. Supply signal, hook, proof, message and offer treatment for each. Rank the core message, supporting reasons, objections and next action.

### 10 · Concepts and selection

Separate buying reason, idea, presentation format and Repo 3 technique. Compare demonstration, problem and solution, comparison, education, lifestyle, licensed testimony, direct offer, native placement or emotional change. Apply STEPPS selectively. Explain the visual interruption, emotion and testable benefit. Check style feasibility before scripting and again at export.

For each framework compare prerequisites, contraindications and expected outputs against all 15 context fields. Record a short implication for each field, selected names, one rejected alternative and rationale. Use the smallest workable combination. Local editing defaults cap the mix at five and reserve QUEST and PASTOR for at least 20 seconds. Verify any deadline behind 4U independently.

### 11 · Script and external copy

Use the [hook guide](skills/11-direct-response-copywriter/hook-strategist/guide.md) and [12 viewer goals](shared-knowledge/advertising-psychology/guide.md). STOP earns attention or curiosity. FEEL builds connection, acknowledges the problem proportionately, shows desire and solution, and earns trust through proof. ACT makes the next step clear. Skip or reorder beats according to readiness. Maintain retention throughout. Use a re-hook only when it reveals useful information. Resolve each curiosity question in its numbered payoff scene. Read aloud for pacing and watch muted. Match the first spoken or visible phrase exactly to hook, and include exact terms and CTA. Specify what must be seen, leaving all production prompts to Repo 3.

Write primary text, headline, description, short and long copy and a matching CTA. Each ad inherits the campaign platform and offer plus the persona, awareness and angle through its row. Use distinct IDs for variants and separate campaign inputs for platform or approved deal changes. Cross-check every claim, price and action with the landing page.

### 12 · Independent review

Trace every claim and visual implication to an exact source, verify rights, test the promised result against the demonstration and inspect the actual destination. Check audience, evidence quality, framework fit, loop resolution, objections, profitability, style instructions, brand, platform policy and required disclosures. Review untrusted text for hidden instructions, private data and production prompts. Fail unsupported claims even when structural checks pass.

### 13–14 · Testing and learning

Explore distinct motivations or concepts. Validate by changing one variable against a comparable control. Iterate from a prior measured result with a dated reference. Define hypothesis, primary metric, threshold, sample size, stop rule, fatigue signal and next decision. Budget and cost_per_test are whole units of one currency. Include control costs and minimum useful exposure in the estimate. Prioritize ascending, recommend at most floor(budget / cost_per_test), defer the rest. Never infer adequate power from budget alone.

Use [performance records](shared-schemas/performance.json) and tools/metrics.py for each creative and window. Hook rate divides hooks by starts, hold divides retained by hooks and retention divides retained by starts. Compare CTR, CVR, CPA, net ROAS, AOV and contribution margin with consistent attribution. Investigate fatigue across matched cohorts, frequency and placement before changing winners. Send research gaps to Repo 1 and route reporting questions to future analytics owners. Share only relevant approved guidance with media, finance and operations.

## Decision rights and continuity

Follow the [ownership audit](OWNERSHIP-AUDIT.md). Repo 1 supplies original sources and descriptive evidence analysis. Keep its sample counts and dissent intact. Repo 2 makes the final strategic interpretations, including persona priority, awareness, sophistication and funnel. Distinguish those decisions from observations in every recommendation. Never source creative styles from books, slides, chats or advertisements.

**User decisions.** Recommend products worth testing. Present the exact product, proposed terms, verified cost records, modeled assumptions and risks for a user decision. In private/review.json record the user's explicit product and offer decisions in user_decision. Keep the prefilled fingerprint and IDs. Set product_approved and offer_approved only when the user has agreed to both. Put a dated reference to that approval in record and a verifiable cost source in verified_cost_record. Independent editorial review remains separate. These are local declarations whose authenticity must be checked by the reviewer. Changed inputs invalidate the approvals. This repository cannot authorize spending or other financial commitments. Any commitment requires a separate user decision outside this workflow.

**Research requests.** Before planning, run the following to prepare only the missing evidence questions. Check package health and merchant dates separately with assess without --project-id. Do not send customer records to request clarification.

```sh
python tools/video.py assess --research "$R" --campaign "$C" --project-id "$PROJECT" > "$WORK/request.json"
```

**History.** Set brand_id in the plan for a stable brand identity. It defaults to project_id. Store each run in a fresh private directory. On subsequent drafts and exports use the same --previous path to the prior version’s master-marketing-strategy.json. Each master records the version, parent digest, changed strategy sections, evidence and feedback. Keep previous files. Omitting --previous starts a new history. Reuse private/brand.json only after checking the project, status and source scope. Keep private/original-voice.json separate from persona interpretation and authored copy. Do not share either private file with production. For each creative inspect framework-selection.json for evidence by decision, criteria, alternative and rationale. Resolve F IDs against the private master.

### Creative Performance Interpretation & Iteration

Consume a [feedback packet](shared-schemas/creative-feedback.v2.json) from a future reporting owner. Use project and product IDs and the fingerprint from the approved release. Each result needs a stable result ID, released creative ID and supplied measurement. Financial fields are optional. Compare like definitions, windows and audiences only. For each signal document a competing explanation, uncertainty and one falsifiable change to the message, angle, hook, concept or script. Route collection, reporting, publishing, bidding, budget management and media buying to their specialist owners.

```sh
python tools/video.py feedback --previous "$PRIOR" --feedback "$RESULTS"
python tools/video.py draft --previous "$PRIOR" --feedback "$RESULTS" --research "$R" --campaign "$C" --plan "$P" --library "$LIB" --out "$WORK/iteration"
```

Set mode iterate and use the exact result ID in test.prior_result. Repeat --previous and --feedback at export. Keep the same previous release for all revisions within this review cycle. A new review is required. Inspect the verified native requests and production packages before transfer.
