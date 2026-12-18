"""Exchange formats. Generate with python tools/agency_contracts.py."""

from contracts import (
    BRIEF,
    CONF,
    POS,
    REPORTS,
    ROOT,
    SCENE,
    TEST,
    TEXT,
    array,
    enum,
    fields,
    ident,
    obj,
    save,
    schema,
)
from economics import SCENARIO

DATE = {"type": "string", "format": "date"}
URL = {"type": "string", "pattern": r"^https?://[^/\s?#@]+(?:[/?#][^\s]*)?$"}


def nullable(t):
    return {"anyOf": [t, {"type": "null"}]}


def section(step, name):
    return REPORTS[step]["properties"][name]["items"]


def project(spec, *keys):
    return obj(**{k: spec["properties"][k] for k in keys})


# Source categories map to the existing finding vocabulary and their direct consumers.
ROUTES = {
    "verified-product": ("product", "01 08 12"),
    "supplier": ("third-party", "01 02"),
    "customer": ("customer", "03 04 05 09 10 11 12"),
    "competitor": ("competitor", "02 06 07"),
    "advertising": ("competitor", "02 06 11"),
    "market": ("third-party", "02 06 07"),
    "search": ("third-party", "03 04 10"),
    "policy": ("policy", "11 12"),
    "product-hypothesis": ("hypothesis", "01 03 04 05 06 09 10 11"),
    "hypothesis": ("hypothesis", "03 04 05 09"),
    "performance": ("performance", "09 10 11 12"),
}
EVIDENCE = obj(
    id=ident("F"),
    kind=enum(*ROUTES),
    relationship=enum("exact", "similar", "competitor", "alternative", "market"),
    date=nullable(DATE),
    url=nullable(URL),
    quality=CONF,
    confidence=CONF,
    **fields(
        "source evidence reliability relevance recency representativeness limitations implications"
    ),
)
VOICE = obj(
    id=ident("VOC"),
    finding=ident("F"),
    rights=enum("internal", "paraphrase", "quote"),
    translation=nullable(TEXT),
    **fields("original language context pain desire emotion objection"),
)
RESEARCH = obj(
    schema_version=enum("research-package.v1"),
    package_id=TEXT,
    revision=POS,
    generated=DATE,
    mode=enum("simulation", "live"),
    product_id=ident("PR"),
    product=TEXT,
    market=TEXT,
    language=TEXT,
    product_url=URL,
    images=array(TEXT, 0),
    evidence=array(EVIDENCE),
    voice=array(VOICE, 0),
    gaps=array(TEXT, 0),
    conflicts=array(TEXT, 0),
)
TERMS = obj(
    id=ident("O"), terms=TEXT, authority=TEXT, approved_on=DATE, expires=nullable(DATE)
)
CAMPAIGN = obj(
    brief=BRIEF,
    product_url=URL,
    language=TEXT,
    offer_mode=enum("existing", "optimize", "create"),
    approved_offer=nullable(TERMS),
    economics=array(SCENARIO, 0),
    fresh_days=POS,
)


def agency_context(step):
    props = {"product_url": URL, "language": TEXT}
    if step in ("03", "04", "05", "09", "10", "11", "12"):
        props.update(voice=array(VOICE, 0))
    if step in ("08", "12"):
        props.update(
            offer_mode=CAMPAIGN["properties"]["offer_mode"],
            approved_offer=nullable(TERMS),
            economics=array(SCENARIO, 0),
        )
    if step == "12":
        props.update(
            images=array(TEXT, 0),
            research_gaps=array(TEXT, 0),
            holds=array(TEXT, 0),
            fresh_days=POS,
        )
    return obj(**props)


QUALITY = (
    "hook",
    "relevance",
    "natural_language",
    "customer_voice",
    "emotion",
    "clarity",
    "product_accuracy",
    "proof",
    "differentiation",
    "awareness",
    "offer",
    "cta",
    "policy",
    "feasibility",
    "rights",
    "economics",
)
DECISIONS = ("approved", "revise", "research", "human-review", "rejected")
REVIEW = obj(
    fingerprint={"type": "string", "pattern": "^[a-f0-9]{64}$"},
    reviewer=TEXT,
    decision=enum(*DECISIONS),
    notes=TEXT,
    checks=obj(**dict.fromkeys(QUALITY, enum("pass", "hold", "fail"))),
    assets=array(
        obj(
            id=ident("(V|IMG)"),
            voice_ids=array(ident("VOC"), 0),
            voice_application=TEXT,
            claim_review=TEXT,
            policy_review=TEXT,
        )
    ),
)
USER_DECISION = obj(
    fingerprint=TEXT,
    product_id=TEXT,
    offer_id=TEXT,
    product_approved={"type": "boolean"},
    offer_approved={"type": "boolean"},
    record=TEXT,
)
REVIEW["properties"]["user_decision"] = USER_DECISION
# Project only high-level creative fields. Never include a raw packet in a handoff.
BEAT = project(SCENE, "start", "end", "objective", "voice", "visual", "text")
BEAT["properties"]["psychology"] = SCENE["properties"]["psychology"]
COMMON = [
    "id",
    "persona",
    "awareness",
    "angle",
    "message",
    "concept",
    "offer",
    "stage",
    "platform",
    "ratio",
    "proof",
    "cta",
    "hypothesis",
    "claims",
    "hook",
]
VIDEO = project(
    section("12", "videos"),
    *COMMON,
    "format",
    "selection",
    "framework",
    "duration",
    "demo",
    "terms",
)
VIDEO = obj(**VIDEO["properties"], scenes=array(BEAT))
IMAGE = project(
    section("12", "images"),
    *COMMON,
    "headline",
    "supporting",
    "visual_hook",
    "offer_placement",
)
IMAGE["properties"]["cards"] = section("12", "images")["properties"]["cards"]
AD = obj(
    asset={"oneOf": [VIDEO, IMAGE]},
    hook=project(section("12", "hooks"), "id", "type", "copy", "visual", "text"),
    copy=array(
        project(
            section("12", "copy"),
            "id",
            "asset",
            "short",
            "medium",
            "long",
            "headlines",
            "descriptions",
            "ctas",
        )
    ),
    persona=project(
        section("04", "personas"),
        "id",
        "name",
        "situation",
        "job",
        "problem",
        "desire_text",
        "barriers",
    ),
    psychology=project(
        section("05", "psychology"), "objections", "transformation", "proof"
    ),
    positioning=project(section("07", "positions"), "id", "statement", "value"),
    offer=project(section("08", "offers"), "id", "terms"),
    angle=project(section("09", "angles"), "id", "name", "motivation"),
    message=project(
        section("10", "messages"), "id", "core", "promise", "desired", "constraints"
    ),
    concept=project(
        section("11", "concepts"),
        "id",
        "format",
        "name",
        "idea",
        "narrative",
        "emotion",
        "demo",
    ),
    mechanism=project(section("01", "mechanisms"), "id", "how", "condition"),
    claims=array(
        project(section("01", "claims"), "id", "wording", "proof_scope", "sources")
    ),
    test=TEST,
    evidence_ids=array(ident("F")),
    voice_ids=array(ident("VOC"), 0),
)
CREATIVE = obj(
    schema_version=enum("creative-package.v1"),
    mode=enum("live", "simulation"),
    release=enum("creative-development-only", "simulation-only"),
    package_id=TEXT,
    revision=POS,
    product=TEXT,
    product_id=ident("PR"),
    product_url=URL,
    images=array(TEXT, 0),
    market=TEXT,
    language=TEXT,
    brand=TEXT,
    objective=TEXT,
    quality=obj(
        fingerprint=REVIEW["properties"]["fingerprint"],
        decision=enum("approved"),
        checks=obj(**dict.fromkeys(QUALITY, enum("pass"))),
    ),
    ads=array(AD),
)
CREATIVE["oneOf"] = [
    {"properties": {"mode": enum("simulation"), "release": enum("simulation-only")}},
    {
        "properties": {
            "mode": enum("live"),
            "release": enum("creative-development-only"),
            "ads": {"items": {"properties": {"voice_ids": {"minItems": 1}}}},
        }
    },
]

if __name__ == "__main__":
    for name, value in {
        "research-package.v1": RESEARCH,
        "campaign.v1": CAMPAIGN,
        "creative-package.v1": CREATIVE,
        "quality-review.v1": REVIEW,
        "offer-scenario.v1": SCENARIO,
    }.items():
        save(ROOT / "shared-schemas" / f"{name}.json", schema(value))
