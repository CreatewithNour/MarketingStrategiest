"""Generate the private video strategy and review contracts."""

import json

from agency_contracts import USER_DECISION
from behavior import JUDGMENTS, REASONING
from contracts import POS, PSYCHOLOGY, ROOT, TEXT, array, enum, fields, ident, obj, save

DIMENSIONS = [
    "demand",
    "need",
    "competition",
    "differentiation",
    "profitability",
    "advertising",
    "scalability",
]
CHECKS = [
    "sources",
    "rights",
    "claims",
    "voice",
    "personas",
    "maturity",
    "funnel",
    "frameworks",
    "offer",
    "costs",
    "hooks",
    "payoff",
    "outcomes",
    "objections",
    "proof",
    "brand",
    "destination",
    "platform",
    "style",
    "script",
    "diversity",
    "budget",
]
CONTEXT = [
    "product",
    "persona",
    "psychology",
    "awareness",
    "sophistication",
    "funnel",
    "angle",
    "objective",
    "evidence",
    "objection",
    "offer",
    "platform",
    "concept",
    "format",
    "duration",
]
NULL = {"type": "null"}


def optional(schema):
    return {"anyOf": [schema, NULL]}


refs = array(ident("F"))


def decision(names, **kwargs):
    return obj(**fields(names), evidence=refs, **kwargs)


score = obj(
    rating=enum("weak", "mixed", "strong", "unknown"),
    reason=TEXT,
    evidence=array(ident("F"), 0),
)
strategy = {
    "product-strategy": decision(
        "classification discovery fit strengths limitations feature benefit outcome usp mechanism validation_test",
        scorecard=obj(**dict.fromkeys(DIMENSIONS, score)),
        decision=enum("hold", "research", "test", "iterate"),
    ),
    "market-strategy": decision(
        "observations alternatives interpretation segments maturity gaps swot competition ad_analysis mass_desire",
        sizing=optional(decision("tam sam som method")),
        sophistication=enum(1, 2, 3, 4, 5),
    ),
    "customer-personas": array(
        decision(
            "id segment job targeting pain desire motivation trigger objection belief criteria awareness_signal",
            priority=POS,
            voice=array(ident("VOC"), 0),
        )
    ),
    "customer-psychology": array(
        decision(
            "persona frustration fears needs failed_attempts before after decision_journey emotions rational social willingness_to_pay belief_shift"
        )
    ),
    "brand-strategy": decision(
        "purpose promise personality tone story identity experience messaging"
    ),
    "positioning-strategy": decision(
        "category best_fit alternatives difference primary_benefit value reason_to_believe mix"
    ),
    "offer-strategy": decision("value friction risk proposals"),
    "pricing-strategy": decision("basis alternatives assumptions cost_authority"),
    "awareness-matrix": array(
        decision(
            "id persona signal message hook proof offer",
            awareness=enum("unaware", "problem", "solution", "product", "most"),
            funnel=enum("TOFU", "MOFU", "BOFU", "post-purchase"),
        )
    ),
    "funnel-strategy": decision("journey next_action retention"),
    "messaging-strategy": decision("hierarchy reasons objections vocabulary"),
    "marketing-angles": array(
        decision(
            "id row need motivation promise reason_to_believe rationale limitations big_idea",
            priority=POS,
        )
    ),
}
fit = obj(
    **fields("path revision rationale advantages limitations feasibility"),
    objectives=array(TEXT),
    **fields("audience_fit brand_fit concept_fit constraints"),
)
legacy_style = obj(
    mode=enum("recommend", "automatic", "manual"),
    choice=optional(TEXT),
    authorized={"type": "boolean"},
    assessments=array(fit, 0),
)
# Internal strategy only. Wire schemas are loaded directly from Repo 3.
treatment = obj(**fields("style format audio"))
change = obj(scene=TEXT, treatment=treatment, anchor=TEXT)
suitability = obj(
    **fields(
        "product audience psychology awareness sophistication funnel angle concept objective demonstration brand platform duration feasibility"
    )
)
candidate = obj(
    target=obj(
        **fields("persona angle awareness funnel platform product_id"),
        sophistication=POS,
        seconds=POS,
        demo_required={"type": "boolean"},
    ),
    id=TEXT,
    default=treatment,
    changes=array(change, 0),
    mixed_purpose=optional(TEXT),
    fit=suitability,
    rationale=TEXT,
    advantages=TEXT,
    limitations=TEXT,
    priority=POS,
    objective=TEXT,
)
native_style = obj(
    mode=enum("recommend", "automatic", "manual"),
    choice=optional(TEXT),
    authorized={"type": "boolean"},
    revision=TEXT,
    catalog_version=TEXT,
    candidates=array(candidate, 0),
    assets=array({"type": "object"}, 0),
)
style = {"oneOf": [legacy_style, native_style]}
selection = obj(
    selected=array(TEXT),
    rejected=TEXT,
    rationale=TEXT,
    context=obj(**fields(" ".join(CONTEXT))),
)
concept = obj(
    **fields("idea format visual_hook emotion demonstration ratio constraints"),
    demo_required={"type": "boolean"},
    seconds=POS,
)
scene = obj(
    seconds=POS,
    **fields("spoken on_screen visual"),
    psychology=PSYCHOLOGY,
    evidence=refs,
)
scene["properties"]["spoken"] = {"type": "string"}
scene["properties"]["on_screen"] = {"type": "string"}
scene["properties"]["beat"] = obj(
    id=TEXT,
    purpose=TEXT,
    speaker=TEXT,
    channel=enum("spoken", "voiceover", "lyric", "on_screen"),
    window=optional(obj(start_ms={"type": "integer", "minimum": 0}, end_ms=POS)),
    asset_ids=array(TEXT, 0),
    required_roles=array(TEXT, 0),
    shows_product={"type": "boolean"},
)
script = obj(
    **fields("title hook message progression benefit outcome proof objection cta"),
    offer=optional(TEXT),
    scenes=array(scene),
    style_path=optional(TEXT),
)
script["properties"]["treatment_id"] = TEXT
copy = obj(**fields("primary headline description short long cta"))
test = obj(
    **fields("hypothesis variable control metric success stop iteration fatigue"),
    priority=POS,
    prior_result=optional(TEXT),
)
ad = obj(
    id=TEXT,
    angle=TEXT,
    concept=concept,
    frameworks=selection,
    style=style,
    script=script,
    copy=copy,
    test=test,
    claims=array(obj(wording=TEXT, proof=ident("F"), limit=TEXT)),
    quotes=array(ident("VOC"), 0),
)
ad["properties"]["reasoning"] = REASONING
PLAN = obj(
    version=enum("video.v2"),
    project_id=TEXT,
    author=TEXT,
    source_ids={"type": "object", "additionalProperties": array(TEXT)},
    mode=enum("explore", "validate", "iterate"),
    budget=optional({"type": "integer", "minimum": 0}),
    cost_per_test=optional(POS),
    currency={"type": "string", "pattern": "^[A-Z]{3}$"},
    strategy=obj(**strategy),
    ads=array(ad),
)
PLAN["properties"]["brand_id"] = TEXT
MEASUREMENT = json.loads((ROOT / "shared-schemas/performance.json").read_text())
for field in ("spend", "net_revenue", "variable_cost"):
    MEASUREMENT["required"].remove(field)
FEEDBACK = obj(
    version=enum("feedback.v2"),
    project_id=TEXT,
    product_id=TEXT,
    fingerprint=TEXT,
    results=array(obj(id=TEXT, creative_id=TEXT, measurement=MEASUREMENT)),
)
REVIEW = obj(
    version=enum("video.v2"),
    fingerprint=TEXT,
    reviewer=TEXT,
    judgments=JUDGMENTS,
    user_decision=USER_DECISION,
    verified_cost_record=TEXT,
    approved={"type": "boolean"},
    checks=obj(**dict.fromkeys(CHECKS, optional(TEXT))),
)
REQUEST = obj(
    version=enum("request.v2"),
    **fields("project_id product_id package_id market"),
    revision=POS,
    fresh_days=POS,
    questions=array(
        obj(**fields("decision question acceptable priority"), evidence=array(TEXT, 0)),
        0,
    ),
)
CONCEPT_REVIEW = obj(concept=concept, style=style)
ENVELOPE = obj(
    version=enum("video.v2"),
    **fields("project_id product_id package_id fingerprint"),
    revision=POS,
    mode=enum("live", "simulation"),
    status=enum("approved", "provisional"),
    data={"type": ["object", "array"]},
)
BRIEF_EXPORT = obj(
    version=enum("video.v2"),
    mode=enum("live"),
    revision=POS,
    **fields(
        "project_id product_id package_id creative_id framework_rationale destination language"
    ),
    release=enum("creative-development-only"),
    claims=ad["properties"]["claims"],
    quotes=ad["properties"]["quotes"],
    sources={"type": "object", "additionalProperties": array(TEXT)},
    decision_evidence={"type": "object", "additionalProperties": refs},
    product={"type": "object"},
    context={"type": "object", "required": CONTEXT},
    persona=strategy["customer-personas"]["items"],
    angle=strategy["marketing-angles"]["items"],
    concept=concept,
    style=obj(
        skill={
            "type": "object",
            "required": ["name", "path", "revision", "identifier"],
        },
        assessment=fit,
    ),
    frameworks=array(TEXT),
    script=script,
    brand=strategy["brand-strategy"],
)
HANDOFF = obj(
    **{
        **ENVELOPE["properties"],
        "mode": enum("live"),
        "status": enum("approved"),
        "data": {
            "type": "object",
            "minProperties": 1,
            "additionalProperties": BRIEF_EXPORT,
        },
    }
)
if __name__ == "__main__":
    for key, value in [
        ("creative-briefs.v2", HANDOFF),
        ("creative-feedback.v2", FEEDBACK),
        ("video-view.v2", ENVELOPE),
        ("concept-review.v2", CONCEPT_REVIEW),
        ("video-plan.v2", PLAN),
        ("video-review.v2", REVIEW),
        ("research-request.v2", REQUEST),
    ]:
        save(ROOT / "shared-schemas" / (key + ".json"), value)
