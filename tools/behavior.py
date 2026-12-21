"""Decision records for one creative and its independent editorial review."""

import json
from math import ceil, isfinite, sqrt
from statistics import NormalDist

from contracts import POS, ROOT, TEXT, array, enum, fields, ident, obj
from workflow import index, require

PRINCIPLES = json.loads(
    (ROOT / "shared-knowledge/advertising-psychology/principles.json").read_text()
)
CRITERIA = [
    "customer_relevance",
    "meaningful_outcome",
    "differentiation",
    "hook_payoff",
    "persuasion",
    "objections",
    "proof",
    "cta",
]
EVIDENCE = array(ident("F"))
LEVELS = ("functional", "emotional", "social", "identity")
RATE = {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 1}
SAMPLE = {
    "oneOf": [
        obj(design=enum("exploratory"), **fields("scope stopping_basis")),
        obj(
            design=enum("external"),
            **fields("method assumptions calculation_reference unit horizon"),
            per_arm=POS,
        ),
        obj(
            design=enum("two-proportions"),
            baseline=RATE,
            alternative=RATE,
            alpha=RATE,
            power=RATE,
            per_arm=POS,
            **fields("baseline_source unit horizon"),
        ),
    ]
}
REASONING = obj(
    outcomes=array(
        obj(
            level=enum(*LEVELS),
            meaning=TEXT,
            status=enum("reported", "hypothesis"),
            evidence=EVIDENCE,
        )
    ),
    desires=array(
        obj(id=TEXT, priority=POS, desire=TEXT, reason=TEXT, evidence=EVIDENCE)
    ),
    selected_desire=TEXT,
    transformation=obj(
        **fields("before after current_belief next_belief"),
        status=enum("reported", "hypothesis"),
        evidence=EVIDENCE,
    ),
    idea=obj(**fields("tension mechanism difference reveal"), evidence=EVIDENCE),
    principles=array(
        obj(
            principle=enum(*PRINCIPLES),
            scene=POS,
            **fields("rationale application limitation safeguard"),
            evidence=EVIDENCE,
        )
    ),
    prediction=obj(
        direction=enum("increase", "decrease"),
        **fields("mechanism falsifier guardrail"),
    ),
    sample=SAMPLE,
)
JUDGMENT = obj(
    verdict=enum("pass", "revise", "hold"), scene=POS, evidence=EVIDENCE, reason=TEXT
)
JUDGMENTS = {
    "type": "object",
    "additionalProperties": obj(
        **{k: {"anyOf": [JUDGMENT, {"type": "null"}]} for k in CRITERIA}
    ),
}


def minimum_per_arm(plan):
    """Normal approximation, equal allocation, independent two-sided rate test."""
    p, q = plan["baseline"], plan["alternative"]
    require(
        0 < p < 1
        and 0 < q < 1
        and p != q
        and 0.5 < plan["power"] < 1
        and 0 < plan["alpha"] / 2 < 0.25,
        "check effect, alpha and power",
    )
    z = NormalDist().inv_cdf
    pooled = (p + q) / 2
    numerator = -z(plan["alpha"] / 2) * sqrt(2 * pooled * (1 - pooled)) + z(
        plan["power"]
    ) * sqrt(p * (1 - p) + q * (1 - q))
    ratio = numerator / (q - p)
    require(isfinite(ratio * ratio), "effect too small for this approximation")
    return ceil(ratio * ratio)


def assess_creative(ad, persona, angle, facts, voices, mode):
    record = ad.get("reasoning")
    if not record:
        return None, ["missing behavioral reasoning"]
    scenes = ad["script"]["scenes"]
    holds = []
    customer = {
        voices[v]["finding"]
        for v in persona["voice"]
        if facts[voices[v]["finding"]]["kind"] == "customer"
    } & set(angle["evidence"])
    proof = {k for k in angle["evidence"] if facts[k]["kind"] == "verified-product"}
    cited = set()

    def support(row, product=False):
        ids = set(row["evidence"])
        require(ids <= facts.keys(), "unknown decision evidence")
        cited.update(ids)
        if not ids & customer:
            holds.append("link decisions to selected customer evidence")
        if product and not ids & proof:
            holds.append("link mechanism to exact product proof")
        if row.get("status") == "reported" and not any(
            facts[k]["relationship"] == "exact" for k in ids & customer
        ):
            holds.append("reported change needs an exact product experience")

    levels = [x["level"] for x in record["outcomes"]]
    require(
        "functional" in levels and len(levels) == len(set(levels)),
        "supply one functional outcome and distinct supported levels",
    )
    for outcome in record["outcomes"]:
        support(outcome, outcome["level"] == "functional")
    desires = index(record["desires"])
    require(record["selected_desire"] in desires, "unknown selected desire")
    require(
        len({x["priority"] for x in desires.values()}) == len(desires),
        "rank desires distinctly",
    )
    for desire in desires.values():
        support(desire)
    change = record["transformation"]
    for first, last in [("before", "after"), ("current_belief", "next_belief")]:
        require(
            change[first].strip().casefold() != change[last].strip().casefold(),
            "specify a distinct transformation and belief shift",
        )
    support(change)
    support(record["idea"], True)
    comparison = {
        k
        for k in record["idea"]["evidence"]
        if facts[k]["kind"] in ("competitor", "market")
    }
    if not comparison:
        holds.append("supply comparison for differentiation")
    for choice in record["principles"]:
        support(choice)
        require(choice["scene"] <= len(scenes), "unknown intervention scene")
        require(
            set(choice["evidence"]) & set(scenes[choice["scene"] - 1]["evidence"]),
            "intervention evidence disconnected from scene",
        )
    test = ad["test"]
    require(
        test["hypothesis"].strip().casefold()
        != record["prediction"]["falsifier"].strip().casefold(),
        "specify a distinct falsifier",
    )
    plan = record["sample"]
    minimum = None
    if plan["design"] == "two-proportions":
        minimum = minimum_per_arm(plan)
        require(
            (plan["alternative"] > plan["baseline"])
            == (record["prediction"]["direction"] == "increase"),
            "effect direction mismatch",
        )
        if plan["per_arm"] < minimum:
            holds.append(f"plan at least {minimum} independent units per arm")
    elif mode == "validate" and plan["design"] == "exploratory":
        holds.append("validation needs an explicit sample calculation")
    return dict(
        record,
        big_idea=angle["big_idea"],
        test=test,
        minimum_per_arm=minimum,
        customer_evidence=sorted(customer),
        comparison_evidence=sorted(comparison),
        sources={
            i["principle"]: PRINCIPLES[i["principle"]] for i in record["principles"]
        },
        citations=sorted(cited),
    ), list(dict.fromkeys(holds))


def check_judgments(review, ads, decisions):
    require(set(review) == {ad["id"] for ad in ads}, "judge every creative")
    for ad in ads:
        key = ad["id"]
        scenes = ad["script"]["scenes"]
        support = set(decisions[key]["citations"])
        for scene in scenes:
            support.update(scene["evidence"])
        for criterion, item in review[key].items():
            require(item and item["verdict"] == "pass", f"{key} unresolved {criterion}")
            require(
                item["scene"] <= len(scenes) and set(item["evidence"]) <= support,
                "review outside creative evidence",
            )
            require(
                item["reason"].strip().casefold()
                not in ("pending", "pass", "ok", "n/a", "todo"),
                f"{key} explain {criterion}",
            )
            scene = scenes[item["scene"] - 1]
            ids = set(item["evidence"])
            require(ids & set(scene["evidence"]), "cite the reviewed scene's evidence")
            if criterion == "customer_relevance":
                require(
                    ids & set(decisions[key]["customer_evidence"]),
                    "cite the selected customer",
                )
            if criterion == "differentiation":
                require(
                    ids & set(decisions[key]["comparison_evidence"]),
                    "cite the alternative",
                )
            if criterion == "hook_payoff":
                payoff = scenes[0]["psychology"]["payoff_scene"]
                require(
                    not payoff or item["scene"] == payoff,
                    "judge the actual hook payoff",
                )
            if criterion == "cta":
                require(
                    any(
                        ad["script"]["cta"] in scene[k] for k in ("spoken", "on_screen")
                    ),
                    "judge the CTA scene",
                )
            if criterion == "proof":
                require(
                    ids
                    & set(scene["evidence"])
                    & {claim["proof"] for claim in ad["claims"]},
                    "review must cite approved proof",
                )
