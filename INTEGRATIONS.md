# Repository boundaries and contracts

[Ownership audit](OWNERSHIP-AUDIT.md) · [User decisions, project history and creative feedback](VIDEO.md#decision-rights-and-continuity)

Repo 1 supplies research and descriptive analysis. Repo 2 interprets evidence, sets strategy and writes creative recommendations. Repo 3 owns styles and production. The user approves final product choices, commercial offers and any financial commitment. Campaign collection, financial reporting, publishing, bidding, budget management and media buying belong to future specialists.

For new video campaigns use the [video strategy workflow](VIDEO.md). The following v1 instructions support existing report projects and non-video assets.

These are proposed v1 file interfaces. During the audit, ai-market-research had no published branch and ai-video-creative-skills had only a license. Interoperability has been exercised against local schemas and fixtures. Verify the same files in each external repository when implementations exist. No credentials or network calls are needed here.

## Repository 1 → MarketingStrategiest

Use one [research-package.v1.json](shared-schemas/research-package.v1.json) and an independent merchant [campaign.v1.json](shared-schemas/campaign.v1.json). See [sample research](examples/fold/research-package.v1.json) and [campaign](examples/fold/campaign.json). URLs and image references are inert metadata. Use public product URLs and shareable asset references only. Never include a signed access token, private identifier or unlicensed image.

- Require a stable package_id, increasing revision, generation date, mode, exact product ID, label, URL, market and language. The campaign supplies matching identity, brand, platform, constraints, objective, allowed research age in days and production envelope. Reject mismatches. Open separate projects for different markets or modes.
- Evidence IDs begin F-. Use source, URL or internal locator, date if known, evidence, reliability, relevance, recency, representativeness, quality, confidence, limitations and implications. Gaps document bounded coverage issues. Put material conflicts into conflicts to block handoff. Preserve original IDs across revisions. Issue a new ID when changing source or relationship. F-terms is reserved for supplied merchant authority.
- Separate kind from relationship. Only verified-product with exact relationship may substantiate the selected SKU. Supplier, customer, competitor, advertising, market, search, policy, performance and hypothesis observations have distinct routes. Use product-hypothesis for unresolved product questions. [ROUTES](tools/agency_contracts.py) determines direct consumers. Upstream citations accompany each packet and the final report receives the complete register.
- Attach voice rows with a stable VOC ID, customer finding ID, original excerpt, language, separate optional translation, situation, emotional cues and rights. Original must occur in the cited evidence. Mark inferred fields as uncertain where applicable. Keep internal-only words out of creative work. Paraphrase rights permit an original restatement. Quote rights still require exact-product relevance, consumer consent, context and disclosure review. Reproduce no translated passage as testimony.
- In report 03 preserve rights, VOC ID and F linkage. Map each usable live entry to its application. Use [the messaging guide](skills/03-voc-messaging-intelligence/frameworks/messaging.md). In report 12 include the source F IDs for each asset. The review links those assets back to the same persona's VOC IDs. A live handoff requires at least one usable record per asset. If unavailable, request evidence instead of inventing voices.
- Use ISO dates. Campaign fresh_days is user-selected. Package age, unresolved conflicts and offer validity are checked on use. A fresh package can contain older individual records. Assess each record for currency separately, particularly policy and claims. Dated exact claim wording and adequate product evidence are required for live approval.

### Merchant inputs and private data

The approved_offer field is an explicit declaration from the authorized merchant. Preserve its ID, wording, authority, approval date and expiry. Use existing to keep the current deal, optimize for private alternatives or create with null terms to propose a new deal. Production waits for an approved offer, which may be product only. The CLI cannot authenticate the named person. Verify them and the actual checkout separately. Never let a comparison price or scenario authorize a discount.

Use [scenario inputs](shared-schemas/offer-scenario.v1.json) for financial calculations, with [definitions and limitations](skills/07-offer-engineering/frameworks/economics.md). Omit unrelated scenarios. The synthetic calculation fixture is independent of the Fold offer. Incomplete costs produce unknowns. Review acquisition viability separately from authorization.

The private intake is stored as a single intake.json. Refresh preserves the previous intake in history. Normalized findings, scoped packet context and review snapshots also contain restricted data. Manage retention, consent withdrawal, backup and access controls across all copies. A local digest detects changes and offers no proof of identity. Never commit private projects. No software check can detect all paraphrases, short quotations, misleading visual implications or confidential information embedded in free text.

## MarketingStrategiest → Repository 3

The independent [quality review](shared-schemas/quality-review.v1.json) is bound to the intake and final accepted snapshot including parent hashes. All 16 checks must pass. Any revision requires a matching review. A dated, sourced policy finding is required in live mode. Document current policy and high-risk human decisions in the private review. A pass permits creative development only.

[creative-package.v1.json](shared-schemas/creative-package.v1.json) is authoritative. Each ad resolves the selected persona, objections, position, mechanism, authorized offer and claims, angle, message, concept, hook, scoped proof, test, copy, voice IDs and supporting evidence IDs. Video beats contain time, action, voice and text. Images carry headline, visual hook and supporting language. An optional ordered cards array describes a carousel. The accompanying creative-brief.md is for people.

Consumer checklist for Repository 3:

1. Validate the schema version, simulation flag, scope and review fingerprint before ingesting assets. Reject an unknown version. Never release a simulation.
2. Keep the product, asset, claim, offer, test and source IDs unchanged. Request clarification if evidence expires or a proof moment cannot be shown.
3. Own detailed styling, shot composition, audio, imagery, motion and editing. Do not invent endorsements, new benefits or new commercial terms. Return script changes to the writer for review.
4. The sender excludes raw evidence, internal financial scenarios, reviewer notes and detailed camera and editing instructions by field selection. Manually inspect free text and permissions before sharing externally.

The proposed [v2 creative brief contract](shared-schemas/creative-briefs.v2.json) covers the approved local handoff. Its scope is creative development only. No rights to publish, spend or make financial commitments are granted.
