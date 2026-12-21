# Native research exchange for video

`repo1-adapter.v1` uses the actual [Repo 1 validators at 86030e9](https://github.com/CreatewithNour/ai-market-research/tree/86030e973f252fd4fb2ccf8755e360a97ba9fde0). Install with Python 3.12+ and read access to that revision. Installation requires dependency access. Exchanges run locally. Keep project files private.

## Try both contracts

```sh
python -m pip install -r requirements-research.txt
umask 077
WORK=$(mktemp -d)
D=testing/fixtures/repo1
python tools/repo1.py inspect --package "$D/research-package.zip" --synthetic > "$WORK/receipt.json"
python tools/video.py assess --repo1-package "$D/research-package.zip" \
  --campaign "$D/campaign.json" --out "$WORK/check"
python tools/repo1.py refresh --request "$D/request.json" --response "$D/before.json" --synthetic
python tools/repo1.py refresh --request "$D/request.json" --response "$D/after.json" --synthetic
python -B -m unittest discover -s testing -p test_research_exchange.py
```

The ZIP comes from Repo 1's synthetic report demo. Its matching campaign is an unapproved exercise. The separate discovery request and both answers come from its exchange demo. One question needs refreshing initially. After correction the command returns null. Never combine these unrelated scopes. A discovery subject can be inspected and refreshed. Select a product with the user and obtain its product scope before creating a campaign.

## Read product evidence

Use `--repo1-package` for the handoff ZIP, which passes through Repo 1's archive verifier, or its standalone research-package.v1.json (schema 1.0, document checks only). Use `--target-request` and `--target-response` together for a product-specific answer. Combine only within the same project, product, language, market and synthetic scope. The native research file differs from the local [v1 intake](INTEGRATIONS.md) despite the similar filename.

1. Inspect the receipt. Confirm sender, exact variant, user selection, product URL, restrictions, research versions and source limitations manually. Set campaign brief.product_id to PR- followed by the raw product ID. Supply the merchant label and URL separately. Set the plan's project_id to the original project ID. Use simulation for synthetic data. For live exchanges omit --synthetic and use an explicitly live campaign.
2. Run assess with a new --out directory. Review research-preview.json, provenance.json and the printed questions. Repeat the native input flags on draft, match and export. Use --research only for an independent matching local supplement such as exact verified SKU proof, usable customer evidence and current policy. Never relabel a preview as a supplement. Keep images and offers separately authorized.
3. Prefix original finding or observation IDs with F- and voice IDs with VOC-. Imported source_ids are filled from original evidence IDs. Supply source mappings for local findings. The original voice_bank preserves the partner voc_id, finding_id and testimonial restriction for each span. ZIP receipts also retain the verified manifest. The private master stores the full package, request, response, original versions, parent, corrections, rights, references, uncertainty and comparison data under knowledge.repo1. The local package ID identifies scope. Its integer revision tracks changed snapshots. Protect the original ZIP and previous masters separately.
4. Include --previous with the previous master for updates. Keep the complete product snapshot and full targeted answers. Updated targeted runs must name the previous run as parent. Old question IDs retain their meaning. The ZIP exposes no parent chain, so check lineage separately. Renew review after changes.

Customer spans stay internal. Redistribution for research gives no testimonial rights. Interpretations, estimates and assumptions stay provisional. Product observations alone never become approved claims. Resolve gaps, restrictions, expired evidence, conflicting results and partial answers before release. If nothing can be projected, inspect the original response and request missing support. The adapter verifies contracts and links. It cannot authenticate senders, verify permissions in the real world or detect every disguised quotation.

## Request only missing evidence

Read private/research-request.json as a local decision worksheet. Route merchant approvals and costs to their owner. Map descriptive gaps to supported topics from Repo 1's `research topics`. Obtain scope.json from its `research scope RUN`. Choose independent origin requirements and age limits based on the decision. For example, questions.json could contain the following.

```json
[{"question_id":"fit-risk","domain":"customer","topic":"objection","relation":"exact","min_origins":2,"max_age_days":90}]
```

```sh
python tools/repo1.py request --scope scope.json --questions questions.json \
  --request-id fit-v1 > request.json
python tools/repo1.py inspect --request request.json --response response.json
python tools/repo1.py refresh --request request.json --response response.json
```

The operator passes targeted-request.v1 to Repo 1 for an answer. Pair the returned targeted-response.v1 with the exact request. Refresh emits only outstanding questions. Once corrected, ask Repo 1 to answer the full original request from the updated snapshot. This reuses collected evidence. No automatic transfer, collection, purchase or spending takes place. For full regression testing install the optional dependency and set REPO3 as described in [production integration](PRODUCTION.md).
