# Native video handoff

The supported [Repo 3 revision](https://github.com/CreatewithNour/ai-video-creative-skills/tree/ad6d37bc452b1a9f669a0143eef052693c5da1fd) supplies catalog 1.0.0, request 1.0 and package 1.0. Use a trusted clean checkout with its original GitHub origin. Set REPO3 to the checkout root. Repo 2 reads committed data, verifies the planner files against the pinned commit and runs the existing local planner with bytecode writes disabled. A bare repository supports discovery only. No provider, renderer or account is contacted.

## Reproduce both examples

Install requirements.txt. From Repo 2 run the following against the approved checkout.

```sh
export REPO3=/absolute/path/to/ai-video-creative-skills
git -C "$REPO3" rev-parse HEAD
python tools/video.py discover --library "$REPO3"
WORK=$(mktemp -d)
R=examples/fold/research-package.v1.json
C=examples/fold/campaign.json
P=examples/fold/treatments.json
python tools/video.py rehearse --research "$R" --campaign "$C" --plan "$P" \
  --library "$REPO3" --out "$WORK/exercise"
python -B -m unittest discover -s testing
```

[The strategy plan](examples/fold/treatments.json) exercises two presentations of the same claim. In the [single request](examples/fold/requests/single.json) the viewer sees the card throughout. In the [mixed request](examples/fold/requests/mixed.json) a cook introduces the question, a product insert shows the answer, then the cook clarifies the offer. Each runs for 15 seconds. The exercise uses synthetic assets and no real customer testimony. Its research and commercial holds are intentional. Rehearsal accepts simulation inputs only. It writes simulation/ad-1 and simulation/ad-2, never a live handoff. Compare each request.json and package.json. Without REPO3 the external integration tests skip.

## Skill 10 · Choose a treatment

Read creative_production/catalog.json via discover. Use visual_styles, ad_formats and audio_routes, including use cases, required inputs, limitations and the chosen format's compatibility lists. Do not copy the catalog into this repository or infer styles from books or examples. Yapper is excluded. Treat presentation ideas separately from actual format IDs.

1. Prepare concept and style using the [concept review](shared-schemas/concept-review.v2.json). Record revision and catalog_version. List only relevant production assets with their opaque references, versions, rights and consistent performer subjects. Do not assume a research image has production rights.
2. Build best-first candidates with distinct local IDs. Each default uses an exact style, format and audio ID. Record the objective exactly. Fill target from the selected strategic row. For each fit field explain the implication of the product, audience, psychology, awareness, competitive maturity, funnel, angle, concept, goal, demonstration, brand, platform, duration and production feasibility. Cite evidence in the rationale. Explain advantages and limitations. Reject unsupported choices. Priority 1 is the strongest defensible fit. Ties favor fewer changes. This is editorial judgment. No performance is predicted.
3. Keep changes empty and mixed_purpose null unless a specific change improves recognition, explanation, proof or another identified need. Every change names a scene, the complete treatment and a concrete anchor connecting adjacent beats. Overrides apply to one shot. Repeat them to continue a segment. Explicitly anchor a return to the default. Keep the initial beat on the default.
4. Run match with the concept review file. It checks catalog membership, format rules, campaign objective, delivery context and available reference roles. Full draft checks the selected persona, angle, awareness, maturity, funnel, scene assignments, audio and continuity. Use mode recommend with choice null and authorized false initially. Present up to three eligible options with reasons and tradeoffs. After a selection set choice to its local ID and authorized true. Manual can choose any valid assessed option. Automatic requires explicit permission and selects the first eligible priority. If none fit, revise the plan or request missing inputs.

```sh
python tools/video.py match --library "$REPO3" --research "$R" --campaign "$C" --plan "$WORK/concept.json"
```

## Skill 11 · Write the approved script

Preserve the [strategic writing process](VIDEO.md#decisions-by-role) and copy framework. Set script.treatment_id to the chosen local ID and legacy style_path to null. Each scene becomes one shot. Give it a stable beat.id, strategic purpose, high-level visible action in visual, viewer psychology, evidence, duration in whole seconds and asset requirements. Keep a consistent speaker label. Split speaker turns into separate beats. Use spoken for the exact audible line and on_screen for an optional simultaneous overlay. For an overlay alone use channel on_screen and an empty spoken string. Use an empty overlay string for voice alone.

Use spoken, voiceover or lyric according to the actual route. Set beat.window to null for estimated timing or supply absolute start_ms and end_ms inside the shot. Song-master requires explicit audible windows and a song reference. Voice-reference requires a voice asset. Set shows_product accurately. Link every required approved asset by ID. Keep the full offer and CTA each within an individual cue. Never rewrite approved wording to fit. Return any change for approval. Detailed prompt writing, camera, animation and sound production stay with Repo 3.

## Skill 12 · Verify and release

Run draft and export with identical inputs and checkout following [user decisions and editorial review](VIDEO.md#decision-rights-and-continuity). Preserve previous project history and feedback parameters. Only the approved first wave enters handoff/ad-N. Each directory contains one native request.json and the verified package.json. Ad numbers reflect testing priority. Identify the creative by approved_brief.id. Legacy files remain local strategy records. Never send them to the native planner.

The adapter validates against Repo 3's committed schemas/request-v1.json and schemas/package-v1.json. The native approved_brief allows metadata and is copied intact. It carries the approved product brief, product details and URL, brand, script context, claim support, approved external copy, asset registry and selection identifiers. Cue text carries authorized quotations verbatim. Private research originals, financial scenarios and reviewer records stay internal. Inspect free text and sharing permissions before transmission.

Every shot must preserve treatment, reference versions, dialogue, claimed wording, overlays, timing, transition anchors and order. The planner must produce nonempty prompts and plan_ready_for_review. A blocking finding, needs_input, material change request, nonzero exit or round-trip mismatch stops handoff. Resolve the cause and repeat in a fresh directory. A missing reference is detected by ID or rights. No check opens an asset or verifies its actual content. Human review of recording pace, provider support, visual implications and rendered continuity remains necessary.

A new upstream commit, unsupported catalog or changed wire version requires reinspection and regression tests before updating VERIFIED in tools/style_library.py. The release fingerprint covers the catalog, schemas, strategy, script, asset versions and treatment decisions.
