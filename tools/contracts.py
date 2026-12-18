"""Generate self-contained, portable JSON Schemas from the field catalog."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENCY = json.loads((ROOT / "agency.json").read_text())
OWNERS = {step: name for name, steps in AGENCY["reports"].items() for step in steps}
STEPS = [f"{i:02}" for i in range(1, 13)]
DEPS = dict(
    zip(
        STEPS,
        [
            s.split()
            for s in (
                "",
                "01",
                "01",
                "01 03",
                "03 04",
                "02 03 04",
                "01 02 04 05 06",
                "01 02 05 07",
                "01 03 04 05 06 07 08",
                "01 04 05 06 07 08 09",
                "01 04 06 08 09 10",
                " ".join(STEPS[:-1]),
            )
        ],
    )
)
DIR = {s: ROOT / "skills" / OWNERS[s] for s in STEPS}
DIR["05"] /= "psychology"
TEXT = {"type": "string", "pattern": r"\S"}
NUMBER = {"type": "number", "minimum": 0}
POS = {"type": "integer", "minimum": 1}


def enum(*values):
    return {"enum": list(values)}


def obj(**props):
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


def array(items, minimum=1):
    return {"type": "array", "items": items, "minItems": minimum, "uniqueItems": True}


def ident(prefix):
    return {"type": "string", "pattern": f"^{prefix}-[A-Za-z0-9_-]+$"}


def fields(names):
    return dict.fromkeys(names.split(), TEXT)


CONF = enum("low", "medium", "high")
AWARE = enum("unaware", "problem", "solution", "product", "most")
STAGE = enum(1, 2, 3, 4, 5, "uncertain")
BRIEF = obj(
    product_id=ident("PR"),
    mode=enum("simulation", "live"),
    **fields(
        "product raw_information market category platform objective brand production constraints"
    ),
)
FINDING = obj(
    id=ident("F"),
    simulation={"type": "boolean"},
    steps=array(enum(*STEPS)),
    source=TEXT,
    url={"anyOf": [{"type": "string", "pattern": "^https?://.+"}, {"type": "null"}]},
    date={"anyOf": [{"type": "string", "format": "date"}, {"type": "null"}]},
    category=enum(
        "product",
        "first-party",
        "third-party",
        "customer",
        "competitor",
        "interpretation",
        "assumption",
        "hypothesis",
        "terms",
        "policy",
        "performance",
    ),
    quality=CONF,
    confidence=CONF,
    **fields(
        "evidence reliability relevance recency representativeness limitations implications"
    ),
)
TEST = obj(
    id=ident("T"),
    mode=enum("isolated", "exploratory"),
    variables=array(TEXT),
    variations=array(TEXT, 2),
    **fields("hypothesis audience control response metrics success next"),
)
SCENE = obj(
    start=NUMBER,
    end=NUMBER,
    **fields("objective voice visual text camera audio transition"),
)


def row(prefix, names, **extra):
    return obj(
        id=ident(prefix),
        sources=array(ident("F")),
        rationale=TEXT,
        confidence=CONF,
        limitations=TEXT,
        **fields(names),
        **extra,
    )


def report(**sections):
    return obj(
        summary=TEXT,
        open_questions=array(TEXT, 0),
        **{k: array(v) for k, v in sections.items()},
    )


CHAIN = {"persona": ident("P"), "angle": ident("A"), "awareness": AWARE}
CREATIVE = dict(**CHAIN, message=ident("M"))
ASSET = dict(
    **CREATIVE,
    concept=ident("C"),
    offer=ident("O"),
    stage=STAGE,
    platform=TEXT,
    ratio=TEXT,
    proof=TEXT,
    cta=TEXT,
    production=TEXT,
    hypothesis=TEXT,
    claims=array(ident("CL")),
)
REPORTS = dict(
    zip(
        STEPS,
        [
            report(
                products=row(
                    "PR",
                    "features capabilities product_limits problems uses advantages disadvantages barriers perceived_value differentiators usp",
                ),
                mechanisms=row("ME", "how condition"),
                benefits=row("B", "functional emotional social", mechanism=ident("ME")),
                claims=row(
                    "CL",
                    "wording proof_scope",
                    benefit=ident("B"),
                    status=enum("candidate", "approved", "rejected"),
                ),
            ),
            report(
                competitors=row(
                    "CO",
                    "name product pricing offer bundle positioning usp message angle format hook proof strengths weaknesses",
                    kind=enum("direct", "indirect", "alternative"),
                ),
                opportunities=row(
                    "G",
                    "gap difference counterexample validation",
                    alternatives=array(ident("CO")),
                ),
            ),
            report(
                insights=row(
                    "I",
                    "problem frustration fear aspiration motivation trigger previous failure expectation criteria vocabulary satisfaction dissatisfaction frequency intensity context",
                    pain=ident("PA"),
                    desire=ident("D"),
                    objection=ident("OB"),
                ),
                language=row(
                    "VOC",
                    "wording context rights",
                    insight=ident("I"),
                    kind=enum("verbatim", "paraphrase", "unavailable"),
                ),
            ),
            report(
                personas=row(
                    "P",
                    "name demographics psychographics lifestyle behavior situation problem desire_text job motivation trigger criteria uses barriers relevance potential accessibility",
                    insight=ident("I"),
                    priority=POS,
                )
            ),
            report(
                psychology=row(
                    "PS",
                    "surface deeper functional emotional social identity fears frustrations beliefs aspirations objections risks triggers rational biases trust proof transformation principle safeguard",
                    persona=ident("P"),
                    pain=ident("PA"),
                    desire=ident("D"),
                    objection=ident("OB"),
                )
            ),
            report(
                markets=row(
                    "S",
                    "segment promises repeats mechanisms familiarity saturation skepticism categories differentiation fatigue strategy avoid opportunity approach alternative_stage",
                    persona=ident("P"),
                    stage=STAGE,
                    competitors=array(ident("CO")),
                )
            ),
            report(
                positions=row(
                    "POS",
                    "statement category attribute value benefits reasons usp difference pillars criteria weakness opportunity tradeoff",
                    persona=ident("P"),
                    gap=ident("G"),
                    benefit=ident("B"),
                    priority=POS,
                )
            ),
            report(
                offers=row(
                    "O",
                    "terms pricing discount bundle quantity upsell cross_sell bonus guarantee reversal stack shipping urgency scarcity incentive outcome likelihood delay effort attractiveness value difference profitability feasibility trust sustainability",
                    position=ident("POS"),
                    status=enum("proposed", "approved", "rejected"),
                    priority=POS,
                )
            ),
            report(
                angles=row(
                    "A",
                    "name motivation supporting differentiation hypothesis",
                    persona=ident("P"),
                    pain=ident("PA"),
                    desire=ident("D"),
                    objection=ident("OB"),
                    benefit=ident("B"),
                    mechanism=ident("ME"),
                    position=ident("POS"),
                    offer=ident("O"),
                    levels=array(AWARE),
                    formats=array(TEXT),
                    priority=POS,
                )
            ),
            report(
                messages=row(
                    "M",
                    "current desired objective core promise arguments benefits proof objections cta constraints",
                    **CHAIN,
                    mechanism=ident("ME"),
                    market=ident("S"),
                    offer=ident("O"),
                )
            ),
            report(
                concepts=row(
                    "C",
                    "name format idea narrative visual emotion demo proof hooks suitability production evaluation",
                    **CREATIVE,
                    priority=POS,
                    test=TEST,
                )
            ),
            report(
                hooks=row(
                    "H",
                    "type copy visual text audio hypothesis",
                    **CREATIVE,
                    concept=ident("C"),
                ),
                videos=row(
                    "V",
                    "format selection demo terms",
                    **ASSET,
                    hook=ident("H"),
                    framework=TEXT,
                    duration=POS,
                    scenes=array(SCENE),
                ),
                images=row(
                    "IMG",
                    "visual_hook headline supporting placement background composition offer_placement design brand primary secondary headline_position supporting_position proof_position cta_position hierarchy space readability safe_areas",
                    **ASSET,
                    hook=ident("H"),
                ),
                copy=row(
                    "COPY",
                    "voice",
                    asset=ident("(V|IMG)"),
                    **{
                        k: array(TEXT, n)
                        for k, n in {
                            "short": 3,
                            "medium": 3,
                            "long": 3,
                            "headlines": 5,
                            "descriptions": 3,
                            "ctas": 2,
                        }.items()
                    },
                ),
            ),
        ],
    )
)
PSYCHOLOGY = obj(
    goals=array(
        enum(
            "attention",
            "curiosity",
            "connection",
            "relevance",
            "emotion",
            "anticipation",
            "understanding",
            "desire",
            "belief",
            "trust",
            "value",
            "action",
        )
    ),
    **fields("before after retention"),
    payoff_scene={"anyOf": [POS, {"type": "null"}]},
)
SCENE["properties"]["psychology"] = PSYCHOLOGY

# Optional extensions preserve the original report contract.
LANGUAGE = REPORTS["03"]["properties"]["language"]["items"]
LANGUAGE["properties"]["application"] = obj(
    **fields("situation motivation direction hook headline objection guardrail")
)
IMAGE_RECORD = REPORTS["12"]["properties"]["images"]["items"]
IMAGE_RECORD["properties"]["cards"] = array(
    obj(**fields("headline supporting visual transition_goal")), 2
)
# Allow single-format work and platform-specific copy counts with a documented exception.
FINAL = REPORTS["12"]
for key in ("videos", "images"):
    FINAL["properties"][key]["minItems"] = 0
FINAL["anyOf"] = [{"properties": {k: {"minItems": 1}}} for k in ("videos", "images")]
COPY = FINAL["properties"]["copy"]["items"]
COPY["properties"]["exception"] = TEXT
COPY["if"] = {"required": ["exception"]}
COPY["then"] = {}
COPY["else"] = {
    "properties": {
        k: {"minItems": v.pop("minItems")}
        for k, v in COPY["properties"].items()
        if k in ("short", "medium", "long", "headlines", "descriptions", "ctas")
    }
}
for key in COPY["else"]["properties"]:
    COPY["properties"][key]["minItems"] = 1

COUNTS = {
    key: {"type": "integer", "minimum": 0}
    for key in [
        "impressions",
        "starts",
        "hooks",
        "retained",
        "clicks",
        "sessions",
        "orders",
    ]
}
PERFORMANCE = obj(
    test=ident("T"),
    **fields(
        "variant window currency attribution hook_definition retention_point source"
    ),
    **COUNTS,
    spend=NUMBER,
    net_revenue={"type": "number"},
    variable_cost=NUMBER,
)


def packet(step):
    from agency_contracts import agency_context

    spec = obj(
        brief=BRIEF,
        findings=array(FINDING),
        upstream=obj(**{s: {"$ref": f"#/$defs/{s}"} for s in DEPS[step]}),
    )
    spec["properties"]["agency"] = agency_context(step)
    return spec


def schema(body, defs=None):
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **body,
        **({"$defs": defs} if defs else {}),
    }


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    for key, body in {
        "brief": BRIEF,
        "findings": array(FINDING),
        "test": TEST,
        "performance": PERFORMANCE,
    }.items():
        save(ROOT / "shared-schemas" / f"{key}.json", schema(body))
    for s, path in DIR.items():
        save(path / "schemas/output.json", schema(REPORTS[s]))
        save(
            path / "schemas/input.json",
            schema(packet(s), {d: REPORTS[d] for d in DEPS[s]}),
        )
    save(ROOT / "workflow.json", DEPS)
