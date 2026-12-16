# Marketing intelligence for Codex

Twelve linked Agent Skills take an e-commerce brief through research, strategy and advertising production. Codex performs the analysis and writes the deliverables. Local Python tools validate handoffs, track review revisions and calculate descriptive metrics. No external model key or advertising account is required for the rehearsal.

**Start with [the Fold campaign](project-outputs/demo/README.md)** for an annotated example, a 15-second shooting table and a static layout. [Stage 12](project-outputs/demo/12.json) contains the full scripts, hooks and 38 external copy components. The project is fictional.

## Run locally

Open this repository root in Codex. The repository link `.agents/skills` points to [skills](skills). If your checkout cannot preserve symbolic links, open the relevant SKILL.md explicitly. Keep the shared directories alongside the skills.

Use Python 3.11+ with jsonschema. The following runs the suite and replays all stages in a new disposable directory.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s testing -v
RUN=$(mktemp -d)/fold
python tools/replay.py "$RUN"
python tools/workflow.py verify "$RUN"
python tools/workflow.py check "$RUN/packets/12.json" 12 --output "$RUN/12.json"
```

Replay checks a fixed example. It neither generates new research nor substitutes for live review. Start a real project with [intake](research-data/README.md), [exchange contracts](shared-schemas/README.md) and [operating commands](WORKFLOW.md). Ask Codex to follow [ORCHESTRATOR.md](ORCHESTRATOR.md) for a campaign or invoke a skill by name.

> Use $01-product-analysis with my supplied product sheet. Separate verified features from proposed benefits, list the evidence needed for approval, and save the first report. Follow ORCHESTRATOR.md to continue through the ready stages.

## Skill map

|Research|Understanding|Strategy|Production|
|---|---|---|---|
|[01 Product](skills/01-product-analysis/SKILL.md)|[04 Personas](skills/04-persona-identification/SKILL.md)|[07 Positioning](skills/07-product-positioning/SKILL.md)|[11 Concepts](skills/11-creative-concepts/SKILL.md)|
|[02 Competitors](skills/02-competitor-research/SKILL.md)|[05 Psychology](skills/05-persona-psychology/SKILL.md)|[08 Offers](skills/08-offer-engineering/SKILL.md)|[12 Ad scripting](skills/12-ad-scripting/SKILL.md)|
|[03 Customers](skills/03-customer-research/SKILL.md)|[06 Sophistication](skills/06-market-sophistication/SKILL.md)|[09 Angles](skills/09-marketing-angles/SKILL.md)|[Review](evaluation/RUBRIC.md)|
|||[10 Awareness](skills/10-awareness-messaging/SKILL.md)|[Experiments](evaluation/EXPERIMENTS.md)|

[Build manifest](MANIFEST.md) · [Knowledge limits](shared-knowledge/SOURCES.md) · [Test plan](testing/README.md)

Marketing books and live policies were unavailable for direct verification. The system uses labeled conceptual summaries, editable evidence records and human review. Never use the exercise as factual research or publish an asset based solely on passing automated checks.
