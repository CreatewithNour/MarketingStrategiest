# Operating guide

For new video campaigns use the [video strategy workflow](VIDEO.md). The following v1 instructions support existing report projects and non-video assets.

Work from the repository root. Keep research, project files and reviews inside ignored private directories. For agency work, use the [contract guide](INTEGRATIONS.md). Collect research in Repository 1 and use this repository for decisions. Review one project at a time during changes.

## 1. Import and plan

Start with a new private location. This example imports the fictional package for inspection. Use the complete [rehearsal](README.md) to see all stages. For real work replace both inputs with actual authorized files.

```sh
P=$(mktemp -d)/campaign
R=examples/fold/research-package.v1.json
C=examples/fold/campaign.json
python tools/agency.py import "$P" "$R" "$C"
python tools/agency.py plan "$P" --mode video
python tools/workflow.py status "$P"
```

Plan shows dependencies, owner, research gaps, holds and available economics. Map the business request to the narrowest goal. The director reviews the [strategy memo](skills/00-marketing-strategy-director/memo.md), then selects the required work. It is an agent decision. Python does not generate marketing prose.

|Mode|Route|
|---|---|
|full, launch, existing|Director selects the highest-priority path through strategy and copy. Reuse accepted ancestors.|
|offer|Evaluate merchant terms and financial scope through report 08. Recheck descendants if terms change.|
|angles, messages, concepts|Stop at the buying reasons, awareness matrix or concepts respectively.|
|video, image, carousel|Use the writer for the requested format. Preserve unrelated current rows.|
|hooks, refresh|Develop new hook candidates or refresh the affected execution. Change report 11 if the concept changes.|
|testing|Coordinate the testing strategist with report 11. Confirm IDs and production feasibility before release.|
|performance, optimization|Analyze measured rows against actual test labels. Director routes a supported change to the earliest affected decision.|

## 2. Run the required reports

The [skill map](README.md) and [dependencies](workflow.json) use separate namespaces. Use two-digit report numbers on the command line. Work on 02 and 03 independently after 01. After 04, process 05 and 06 independently when their prerequisites are current. Then review positioning, offer, angle, message, concept and copy in order.

```sh
python tools/workflow.py packet "$P" 01 > "$P/input-01.json"
# The report owner now writes 01.json and a readable decision from that exact packet.
python tools/workflow.py check "$P/input-01.json" 01 --output "$P/01.json"
# Only after review, supply the real reviewer's identifier in REVIEWER.
python tools/workflow.py accept "$P" 01 --packet "$P/input-01.json" --reviewer "$REVIEWER"
python tools/workflow.py status "$P"
```

Repeat for the required reports. Never batch accept a live project. Stop on material gaps and record the precise missing evidence. Standalone check accepts supplied packets with no project history. It cannot certify upstream approval. Use independent review even after success.

## 3. Review and hand off

```sh
python tools/workflow.py verify "$P"
python tools/agency.py review "$P" > "$P/review-draft.json"
# Have the independent reviewer complete the form and save a new review.json.
python tools/agency.py export "$P" "$P/review.json" "$P/handoff-v1"
```

Review starts on hold. For live projects record explicit user approval of product and offer in user_decision using the generated IDs and fingerprint, both approval flags and a dated record reference. Editorial review cannot substitute for this decision. Follow the [asset audit](skills/12-advertising-quality-reviewer/audit.md). Resolve each question or return to the owning report. Keep the reviewer, reasoning and private evidence in this repository. Export creates a new directory only. Keep both legacy files local. Use the [native adapter](PRODUCTION.md) for new video handoffs. No export grants publishing or spending authority.

## 4. Revise and measure

Update the private source files first. Use `python tools/agency.py refresh "$P" "$R" "$C"` to replace the intake while retaining the prior version. Research changes need a higher revision. An offer-only refresh uses identical research. Run status, inspect changes, redo affected reports and refresh the review. New assets and incompatible variants require new IDs. Retain unaffected rows. No automatic reacceptance.

For an approved concept plan, run `python tools/agency.py performance "$P" ROWS.json` with an array of [measurement rows](shared-schemas/performance.json). Use [experiment guidance](evaluation/EXPERIMENTS.md) to decide if comparisons are warranted. Submit a de-identified evidence update to the research owner before revising strategic assumptions.

## Existing projects

The original brief.json plus findings.json workflow and `python tools/replay.py NEW_DIRECTORY` still work. Use the original workflow.py commands. For the new agency export, create a separate project from verified research and merchant inputs. Copy only relevant draft reports, check and re-review them against current packets. Preserve the old directory and history. Never convert simulation data into live findings.
