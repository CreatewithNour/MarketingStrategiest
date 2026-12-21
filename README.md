# MarketingStrategiest · AI marketing agency

[Ownership audit](OWNERSHIP-AUDIT.md) · [User decisions, project history and creative feedback](VIDEO.md#decision-rights-and-continuity)

Repo 1 supplies research and descriptive analysis. Repo 2 interprets evidence, sets strategy and writes creative recommendations. Repo 3 owns styles and production. The user approves final product choices, commercial offers and any financial commitment. Campaign collection, financial reporting, publishing, bidding, budget management and media buying belong to future specialists.

Turn a product research package, current merchant offer and business objective into a campaign strategy, customer-led scripts, image or carousel copy and a reviewed creative brief. Codex runs the 15 specialist skills. Local Python commands validate records, calculate profitability, route work and prepare files for the creative team.

**Start with the [simulated campaign](project-outputs/demo/README.md)** or read the [agency operating guide](WORKFLOW.md). The example has no real reviews or merchant approval. Its research and copy are exclusively for rehearsal.

## New video campaigns

Use the [native Repo 3 handoff](PRODUCTION.md) to discover compatible treatments and run single or mixed ads through the verified production planner. Inspect the [single](examples/fold/requests/single.json) and [mixed](examples/fold/requests/mixed.json) simulation requests.

See the [capability audit](evaluation/STRATEGY-AUDIT.md), [customer decision guide](shared-knowledge/advertising-psychology/decisions.md) and [review exercises](evaluation/JUDGMENT.md). Each video connects a buyer need to a supported outcome, a Big Idea, a scene and a test. Approvals require a separate judgment for every ad. Sales impact requires measured campaign results.

Start with the [video workflow](VIDEO.md). Give the director a research package, current product link, confirmed offer, budget and objective. The 15 skills create one strategy with customer evidence, angles, framework choices, scripts, external copy and a ranked test plan. Inspect the [provisional example](examples/fold/video-plan.v2.json). Missing evidence or unverified production styles hold the handoff.

> Use $00-marketing-strategy-director for video.v2. Show the strongest supported customer need, a competing hypothesis and the proof each requires. Recommend up to three verified Repo 3 treatments and wait for my choice before final scripting. Keep unsupported work provisional.

## Try the legacy workflow locally

From the repository root with Python 3.11+ and requirements.txt installed, run the following. A fresh checkout can use `python -m venv .venv`, `. .venv/bin/activate` and `python -m pip install -r requirements.txt`.

```sh
RUN=$(mktemp -d)/fold
python tools/rehearse_agency.py "$RUN"
python tools/agency.py plan "$RUN" --mode hooks
python tools/agency.py economics examples/fold/scenario.json
python tools/agency.py performance "$RUN" examples/fold/performance.json
python -m unittest discover -s testing
```

View the [sample creative brief](examples/fold/handoff/creative-brief.md) and [machine-readable handoff](examples/fold/handoff/creative-package.v1.json). The rehearsal checks the saved example against a fixed simulation review. Inspect `$RUN/handoff/creative-brief.md` and `creative-package.v1.json`. These files contain one 15-second spot, one still and 19 external copy components per asset. Rehearsal never approves custom work.

## Start a v1 campaign in Codex

Open this repository root so Codex can discover the skills through `.agents/skills`. If links are unavailable, open the relevant SKILL.md directly. Supply a [research package](shared-schemas/research-package.v1.json) and [campaign input](shared-schemas/campaign.v1.json) in a private location. You can also give Codex the product URL, actual offer, language, audience market and constraints in chat to prepare the campaign file. Never supply secrets.

> Use $00-marketing-strategy-director. Import my research package and current offer. Focus on the most credible customer occasion for purchases. Prepare two video concepts, one static ad and external copy. Keep the approved terms unchanged. Show me the evidence, any gaps and an experiment plan before creative handoff.

[Repository boundaries and exchange contract](INTEGRATIONS.md) · [Coordinator instructions](ORCHESTRATOR.md) · [Evaluation](evaluation/RUBRIC.md) · [Tests](testing/README.md) · [Manifest](MANIFEST.md)

## Agency roles

Skill numbers select a specialist. **Report numbers stay stable** for existing projects and the Python workflow. For example, skill 11 writes report 12. Skill 12 independently reviews it.

|Skill|Deliverable|Report or record|
|---|---|---|
|[00 Strategy director](skills/00-marketing-strategy-director/SKILL.md)|Priorities, constraints and learning objective|strategy.md|
|[01 Product value](skills/01-product-value-strategy/SKILL.md)|Benefits tied to verifiable mechanisms|01|
|[02 Competitive strategy](skills/02-competitive-strategy/SKILL.md)|Differentiation against actual alternatives|02|
|[03 Voice of customer](skills/03-voc-messaging-intelligence/SKILL.md)|Situations, language, rights and messaging applications|03|
|[04 Personas and psychology](skills/04-customer-personas-psychology/SKILL.md)|Segment priorities, switching forces, objections and proof|04 and 05|
|[05 Sophistication](skills/05-market-sophistication/SKILL.md)|Market history and strategy|06|
|[06 Positioning](skills/06-product-positioning/SKILL.md)|Category, buyer and value|07|
|[07 Offer engineering](skills/07-offer-engineering/SKILL.md)|Existing, optimized or new offers and economics|08|
|[08 Marketing angles](skills/08-marketing-angles/SKILL.md)|Distinct buying reasons|09|
|[09 Awareness messaging](skills/09-awareness-messaging/SKILL.md)|Belief changes and actions|10|
|[10 Creative strategist](skills/10-creative-strategist/SKILL.md)|Concepts with testable hypotheses|11|
|[11 Direct response copywriter](skills/11-direct-response-copywriter/SKILL.md)|Hooks, scripts, stills, carousels and external variants|12|
|[12 Independent reviewer](skills/12-advertising-quality-reviewer/SKILL.md)|Asset audit and decision|review.json|
|[13 Testing strategist](skills/13-advertising-testing-strategist/SKILL.md)|Experiment ledger and controls|experiments.md and report 11 tests|
|[14 Creative Performance Interpretation & Iteration](skills/14-creative-performance-interpretation-iteration/SKILL.md)|Descriptive results, competing explanations and next test|performance.md|

## Compatibility and limits

[agency.json](agency.json) maps old invocation names to their replacements. Existing report files, project snapshots and the [original report graph](workflow.json) retain their IDs. The [native research adapter](RESEARCH-EXCHANGE.md) reads Repo 1's product export and targeted answers. The earlier local intake remains available. Video export uses Repo 3's native request schema. No providers, paid requests, publishing, ad account access or automatic spending. [Methodology provenance](shared-knowledge/SOURCES.md) identifies unverified conceptual summaries. Human review remains essential for legal scope, customer rights, commercial authorization and meaning.

## Hooks and viewer psychology

The [Hook Strategist](skills/11-direct-response-copywriter/hook-strategist/guide.md) provides 40 opening tactics. Ask the copywriter for five openings against a fixed body or specify another count. See [five simulated candidates and the control's scene map](examples/fold/openings.json). Apply the matching psychology object to each video scene in report 12. Adapt the first beat and payoff if the selected opening changes.

The [viewer journey](shared-knowledge/advertising-psychology/guide.md) connects attention, connection, retention, persuasion and action. The optional psychology extension travels in both handoff formats. A plan must cover every scene once started. Curiosity and anticipation require a valid payoff scene. A reviewer checks whether the scene delivers. Original unannotated scripts remain compatible. Consumers with older strict schemas need the updated creative schema before importing annotated scripts.
