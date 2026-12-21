"""Private, local video strategy compiler. Codex writes decisions and scripts."""

import argparse
import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from zipfile import BadZipFile

from behavior import CRITERIA, PRINCIPLES, assess_creative, check_judgments
from continuity import feedback, memory
from contracts import save
from economics import evaluate
from frameworks import REGISTRY, evaluate_selection
from intake import (
    SCHEMAS,
    check_reuse,
    decision_form,
    health,
    require_decision,
    validate_intake,
)
from production import produce
from style_library import discover, recommend
from video_contracts import CHECKS
from workflow import digest, index, read, require, validate

GROUPS = {
    "business-and-product": "product-strategy market-strategy pricing-strategy",
    "customer-intelligence": "customer-personas customer-psychology",
    "marketing-strategy": "brand-strategy positioning-strategy offer-strategy awareness-matrix funnel-strategy messaging-strategy marketing-angles",
    "ad-campaign": "framework-selection creative-concepts creative-style-recommendations advertising-copy video-ad-scripts creative-briefs",
    "testing-and-optimization": "creative-testing-matrix quality-control-report",
}
METRICS = [
    "hook_rate",
    "hold_rate",
    "retention",
    "CTR",
    "CVR",
    "CPA",
    "ROAS",
    "contribution_margin",
]


def research_request(r, c, project, questions):
    request = {
        "version": "request.v2",
        "project_id": project,
        "product_id": r["product_id"],
        "package_id": r["package_id"],
        "revision": r["revision"],
        "market": r["market"],
        "fresh_days": c["fresh_days"],
        "questions": questions,
    }
    validate(SCHEMAS / "research-request.v2.json", request)
    return request


def assess(r, c, p):
    facts = index(r["evidence"])
    questions = []

    def ask(decision, question, acceptable, ids=()):
        questions.append(
            {
                "decision": decision,
                "question": question,
                "acceptable": acceptable,
                "evidence": list(ids),
                "priority": "blocking",
            }
        )

    for gap in dict.fromkeys(r["gaps"] + r["conflicts"]):
        ask(
            "research sufficiency",
            gap,
            "Resolve with dated sources and opposing evidence IDs",
        )
    for kind, question in [
        ("verified-product", "What can this exact variant demonstrate?"),
        ("customer", "How do buyers describe the occasion and objection?"),
        ("competitor", "Which alternatives and promises do buyers encounter?"),
    ]:
        if not any(f["kind"] == kind for f in facts.values()):
            ask(kind, question, "Dated " + kind + " finding with source ID")
    if r["mode"] == "live" and not any(
        f["kind"] == "policy" and f["date"] and f["url"] for f in facts.values()
    ):
        ask(
            "platform",
            "Which current policies govern "
            + c["brief"]["platform"]
            + " in "
            + r["market"]
            + "?",
            "Dated policy finding with URL",
        )
    if not r["voice"]:
        ask(
            "language",
            "Which original words describe this need?",
            "VOC records with context, rights and linked findings",
        )
    for key, f in facts.items():
        if r["mode"] == "live" and (
            not f["date"]
            or (date.today() - date.fromisoformat(f["date"])).days > c["fresh_days"]
        ):
            ask(
                "recency",
                "Recheck this finding",
                "Dated observation within freshness window",
                [key],
            )
    if p:
        require(set(p["source_ids"]) <= facts.keys(), "unknown finding in source map")
        for key, f in facts.items():
            if key not in p["source_ids"]:
                ask(
                    "lineage",
                    "Supply original source identifiers",
                    "One or more source IDs",
                    [key],
                )

        for key, row in p["strategy"]["product-strategy"]["scorecard"].items():
            if row["rating"] == "unknown" and key != "profitability":
                ask(
                    key,
                    row["reason"],
                    "Supply dated evidence for " + key,
                    row["evidence"],
                )
            elif row["rating"] != "unknown":
                require(row["evidence"], "unsupported rating " + key)
                kinds = {
                    "demand": {"market", "customer", "performance", "search"},
                    "need": {"customer"},
                    "competition": {"competitor", "advertising"},
                    "differentiation": {"competitor", "verified-product"},
                    "advertising": {"verified-product", "advertising", "performance"},
                    "scalability": {"market", "performance", "search"},
                }
                if key in kinds and not any(
                    facts.get(k, {}).get("kind") in kinds[key] for k in row["evidence"]
                ):
                    ask(
                        key,
                        "What observed evidence supports this rating?",
                        ", ".join(sorted(kinds[key])),
                        row["evidence"],
                    )
    return questions


def script_check(ad, r, c, facts, persona):
    script = ad["script"]
    scenes = script["scenes"]
    if "candidates" not in ad["style"]:
        require(
            all(s["spoken"].strip() and s["on_screen"].strip() for s in scenes),
            "incomplete legacy scene",
        )
    require(
        sum(s["seconds"] for s in scenes) == ad["concept"]["seconds"],
        "duration mismatch",
    )
    require(
        all(scene["spoken"].strip() or scene["on_screen"].strip() for scene in scenes),
        "empty scene",
    )
    require(
        script["hook"] in (scenes[0]["spoken"], scenes[0]["on_screen"]),
        "opening mismatch",
    )
    require(script["cta"] == ad["copy"]["cta"], "CTA mismatch")
    text = " ".join(s["spoken"] + " " + s["on_screen"] for s in scenes)
    offer = c["approved_offer"]
    require(
        script["offer"] == (offer and offer["terms"])
        and (not offer or offer["terms"] in text),
        "offer mismatch",
    )
    require(script["cta"] in text, "missing CTA")
    for i, s in enumerate(scenes, 1):
        psy = s["psychology"]
        target = psy["payoff_scene"]
        require(target is None or i <= target <= len(scenes), "invalid payoff")
        require(
            not {"curiosity", "anticipation"}.intersection(psy["goals"]) or target,
            "unresolved curiosity or anticipation",
        )
    refs = {k for s in scenes for k in s["evidence"]}
    require(refs <= facts.keys(), "unknown scene evidence")
    require(
        any(facts[k]["kind"] == "verified-product" for k in refs),
        "missing product proof",
    )
    for claim in ad["claims"]:
        proof = claim["proof"]
        require(
            facts.get(proof, {}).get("kind") == "verified-product",
            "claim requires exact product proof",
        )
        matches = [
            s
            for s in scenes
            if any(claim["wording"] in s[k] for k in ("spoken", "on_screen"))
        ]
        require(
            matches or any(claim["wording"] in line for line in ad["copy"].values()),
            "claim absent from creative",
        )
        require(
            all(proof in s["evidence"] for s in matches),
            "claim proof missing from scene",
        )
    require(set(ad["quotes"]) <= set(persona["voice"]), "quote outside persona")
    check_reuse([script, ad["copy"]], r["voice"], refs, ad["quotes"])
    for v in r["voice"]:
        if v["id"] in ad["quotes"]:
            require(
                v["rights"] == "quote"
                and facts[v["finding"]]["relationship"] == "exact"
                and v["finding"] in refs
                and v["original"] in text + " " + " ".join(ad["copy"].values()),
                "invalid quote",
            )


def compile_plan(
    r, c, p, library, review=None, previous=None, packet=None, exchange=None
):
    r, c, p, library, review = deepcopy((r, c, p, library, review))
    validate_intake({"research": r, "campaign": c})
    validate(SCHEMAS / "video-plan.v2.json", p)
    knowledge = memory(r, p, previous)
    if re.fullmatch(r"repo1-[a-f0-9]{64}", r["package_id"]) or (
        previous and previous["knowledge"].get("repo1")
    ):
        require(exchange, "preserve the Repo 1 receipt with native input flags")
    if exchange:
        require(
            p["project_id"] == exchange["repo1"]["scope"]["project_id"],
            "wrong Repo 1 project",
        )
        knowledge.update(exchange)
        for key, ids in exchange["upstream_sources"].items():
            require(
                p["source_ids"].setdefault(key, ids) == ids,
                "cannot override upstream provenance",
            )
    signals = feedback(previous, packet) if packet is not None else {}
    questions = assess(r, c, p)
    blocks = health(r, c)
    if questions:
        blocks.append("Outstanding research requests")
    if r["mode"] != "live":
        blocks.append("Simulation only")
    facts = index(r["evidence"])
    voices = index(r["voice"])
    s = p["strategy"]

    def verify(row):
        require(set(row["evidence"]) <= facts.keys(), "unknown evidence")

    for group in s.values():
        for row in group if isinstance(group, list) else [group]:
            verify(row)
    product = s["product-strategy"]
    for row in product["scorecard"].values():
        verify(row)
    if product["decision"] in ("hold", "research"):
        blocks.append("Product decision pending")
    market = s["market-strategy"]
    if market["sizing"]:
        verify(market["sizing"])
        require(
            any(facts[k]["kind"] == "market" for k in market["sizing"]["evidence"]),
            "unsupported sizing",
        )
    for section, expected in [
        ("positioning-strategy", {"competitor", "customer"}),
        ("brand-strategy", {"customer"}),
        ("messaging-strategy", {"customer"}),
    ]:
        missing = expected - {facts[k]["kind"] for k in s[section]["evidence"]}
        if missing:
            blocks.append(
                section + " needs linked " + ", ".join(sorted(missing)) + " evidence"
            )
    if not any(
        facts[k]["kind"] in ("competitor", "advertising") for k in market["evidence"]
    ):
        blocks.append("Supply competitive observations")
    if not any(facts[k]["kind"] == "verified-product" for k in product["evidence"]):
        blocks.append("Missing exact product evidence")
    personas = index(s["customer-personas"])
    psych = {row["persona"]: row for row in s["customer-psychology"]}
    require(
        len(psych) == len(s["customer-psychology"]) and psych.keys() == personas.keys(),
        "psychology mismatch",
    )
    for person in personas.values():
        if not person["voice"]:
            blocks.append("Missing customer language for " + person["id"])
        for v in person["voice"]:
            require(
                v in voices and voices[v]["finding"] in person["evidence"],
                "persona voice mismatch",
            )
            if voices[v]["finding"] not in psych[person["id"]]["evidence"]:
                blocks.append("Psychology needs persona evidence")
    matrix = index(s["awareness-matrix"])
    angles = index(s["marketing-angles"])
    for row in matrix.values():
        require(row["persona"] in personas, "unknown persona")
    for a in angles.values():
        require(a["row"] in matrix, "unknown messaging row")
        row = matrix[a["row"]]
        person = personas[row["persona"]]
        if not any(voices[v]["finding"] in a["evidence"] for v in person["voice"]):
            blocks.append("Missing buyer evidence for " + a["id"])
        if not any(facts[k]["kind"] == "verified-product" for k in a["evidence"]):
            blocks.append("Missing product support for " + a["id"])
    offer = c["approved_offer"]
    scenario = next(
        (x for x in c["economics"] if offer and x["offer_id"] == offer["id"]), None
    )
    economics = evaluate(scenario) if scenario else None
    if not offer:
        blocks.append("Merchant approval required")
    if (
        not economics
        or economics["status"] != "positive"
        or economics["currency"] != p["currency"]
    ):
        blocks.append("Confirm positive contribution and currency")
    views = dict(s)
    views["pricing-strategy"] = dict(s["pricing-strategy"], economics=economics)
    views["offer-strategy"] = dict(s["offer-strategy"], approved=offer)
    identity = {
        "version": p["version"],
        "project_id": p["project_id"],
        "product_id": r["product_id"],
        "package_id": r["package_id"],
        "revision": r["revision"],
        "mode": r["mode"],
    }
    brief = c["brief"]
    capacity = (
        p["budget"] // p["cost_per_test"] if p["budget"] and p["cost_per_test"] else 0
    )
    if (
        p["mode"] == "validate"
        and min(capacity, len(p["ads"])) < 2
        and p["ads"][0]["test"]["prior_result"] not in signals
    ):
        blocks.append("Validation requires comparison data or a control arm")
    if not capacity:
        blocks.append("No funded test")
    decisions = {}
    tests = []
    seen = set()
    for key in GROUPS["ad-campaign"].split():
        views[key] = {}
    index(p["ads"])
    for ad in sorted(p["ads"], key=lambda a: a["test"]["priority"]):
        key = ad["id"]
        require(ad["angle"] in angles, "unknown angle")
        a = angles[ad["angle"]]
        row = matrix[a["row"]]
        person = personas[row["persona"]]
        concept = ad["concept"]
        script = ad["script"]
        script_check(ad, r, c, facts, person)
        decisions[key], holds = assess_creative(ad, person, a, facts, voices, p["mode"])
        blocks.extend(key + " " + reason for reason in holds)
        support = {k for scene in script["scenes"] for k in scene["evidence"]}
        if not any(
            voices[v]["finding"] in support and voices[v]["rights"] != "internal"
            for v in person["voice"]
        ):
            blocks.append(key + " needs usable customer evidence")
        if not any(
            facts[k]["kind"] == "verified-product" and k in a["evidence"]
            for k in support
        ):
            blocks.append(key + " proof differs from angle")
        target = {
            "persona": person["id"],
            "angle": a["id"],
            "awareness": row["awareness"],
            "funnel": row["funnel"],
            "sophistication": market["sophistication"],
        }
        style = recommend(library, dict(ad, strategic_context=target), brief)
        if style["issue"]:
            blocks.append(key + " " + style["issue"])
            if style["rejected"]:
                blocks.append(key + " " + str(style["rejected"]))
        native = "candidates" in ad["style"]
        if native:
            if (
                not style["selected"]
                or script.get("treatment_id") != style["selected"]["id"]
                or script["style_path"] is not None
            ):
                blocks.append(key + " requires treatment adaptation")
        elif (
            not style["selected"]
            or script["style_path"] != style["selected"]["skill"]["path"]
        ):
            blocks.append(key + " requires style adaptation")
        ctx = {
            "product": brief["product"],
            "persona": person["id"],
            "psychology": psych[person["id"]],
            "awareness": row["awareness"],
            "sophistication": market["sophistication"],
            "funnel": row["funnel"],
            "angle": a["id"],
            "objective": brief["objective"],
            "evidence": a["evidence"],
            "objection": person["objection"],
            "offer": offer,
            "platform": brief["platform"],
            "concept": concept["idea"],
            "format": concept["format"],
            "duration": concept["seconds"],
        }
        selection = evaluate_selection(ad["frameworks"], ctx, script["scenes"])
        trace = {
            "product": product["evidence"],
            "offer": s["offer-strategy"]["evidence"],
            "persona": person["evidence"],
            "psychology": psych[person["id"]]["evidence"],
            "awareness_and_funnel": row["evidence"],
            "sophistication": market["evidence"],
            "positioning": s["positioning-strategy"]["evidence"],
            "angle": a["evidence"],
        }
        if not any(voices[v]["finding"] in row["evidence"] for v in person["voice"]):
            blocks.append(key + " awareness needs persona evidence")
        selection["evidence_by_decision"] = trace
        selection["framework_support"] = {
            name: {
                "criteria": REGISTRY[name]["select_when"],
                "evidence": sorted(
                    set(a["evidence"]).union(
                        *(trace.get(k, []) for k in REGISTRY[name]["inputs"].split(","))
                    )
                ),
            }
            for name in selection["selected"]
        }
        signature = tuple(
            " ".join(v.casefold().split())
            for v in (
                person["job"],
                a["need"],
                a["motivation"],
                a["promise"],
                row["awareness"],
                concept["idea"],
                concept["format"],
            )
        )
        test = ad["test"]
        if p["mode"] == "explore" and signature in seen:
            blocks.append(key + " minor variation in exploration")
        if p["mode"] == "iterate" and test["prior_result"] not in signals:
            blocks.append(key + " requires prior result")
        seen.add(signature)
        tests.append(
            dict(
                test,
                id=key,
                priority_group="first wave" if len(tests) < capacity else "backlog",
            )
        )
        selection["behavioral_reasoning"] = decisions[key]
        if decisions[key]:
            tests[-1]["sample"] = decisions[key]["sample"]
            tests[-1]["minimum_per_arm"] = decisions[key]["minimum_per_arm"]
        views["framework-selection"][key] = selection
        views["creative-concepts"][key] = concept
        views["creative-style-recommendations"][key] = style
        views["advertising-copy"][key] = ad["copy"]
        views["video-ad-scripts"][key] = script
        views["creative-briefs"][key] = dict(
            identity,
            claims=ad["claims"],
            quotes=ad["quotes"],
            sources={
                k: p["source_ids"].get(k, [])
                for k in sorted(
                    support
                    | set().union(*trace.values())
                    | set(a["evidence"])
                    | {claim["proof"] for claim in ad["claims"]}
                )
            },
            creative_id=key,
            decision_evidence=trace,
            framework_rationale=selection["rationale"],
            release="creative-development-only",
            product=brief,
            context=ctx,
            persona=person,
            angle=a,
            concept=concept,
            style=style["selected"],
            frameworks=selection["selected"],
            script=script,
            brand=s["brand-strategy"],
            destination=c["product_url"],
            language=c["language"],
        )
        if native:
            views["creative-briefs"][key]["assets"] = ad["style"]["assets"]
        check_reuse(views["creative-briefs"][key], r["voice"], support, ad["quotes"])
        if exchange:
            # Even a non-customer research topic can contain a verbatim review.
            restricted = [
                {
                    "id": k,
                    "rights": "internal",
                    "original": facts[k]["evidence"],
                    "translation": None,
                }
                for k in exchange["upstream_sources"]
            ]
            check_reuse([script, ad["copy"]], restricted, support)
    views["creative-testing-matrix"] = {
        "mode": p["mode"],
        "budget": p["budget"],
        "currency": p["currency"],
        "cost_per_test": p["cost_per_test"],
        "capacity": capacity,
        "metrics": METRICS,
        "tests": tests,
    }
    fingerprint = digest([r, c, p, library, REGISTRY, PRINCIPLES, knowledge, signals])
    form = {
        "version": p["version"],
        "fingerprint": fingerprint,
        "reviewer": "PENDING",
        "judgments": {k: dict.fromkeys(CRITERIA) for k in decisions},
        "user_decision": decision_form(r, c, fingerprint),
        "verified_cost_record": "PENDING",
        "approved": False,
        "checks": dict.fromkeys(CHECKS),
    }
    if review is not None:
        validate(SCHEMAS / "video-review.v2.json", review)
        require(review["fingerprint"] == fingerprint, "stale review")
        require(
            review["reviewer"].strip().casefold()
            not in ("pending", p["author"].strip().casefold()),
            "independent reviewer required",
        )
        require(
            review["approved"] and all(review["checks"].values()), "incomplete review"
        )
        require_decision(r, c, review)
        require(
            review["verified_cost_record"].strip().casefold() != "pending",
            "supply verified cost record",
        )
        require(not blocks, "blocked: " + str(blocks))
        check_judgments(review["judgments"], p["ads"], decisions)
        form = review
    status = "approved" if review else "provisional"
    request = research_request(r, c, p["project_id"], questions)
    views["quality-control-report"] = {
        "blocks": blocks,
        "review": form,
        "request": request,
    }
    return dict(
        identity,
        status=status,
        knowledge=knowledge,
        feedback=signals,
        fingerprint=fingerprint,
        source_ids=p["source_ids"],
        research=r,
        campaign=c,
        views=views,
    )


def render(data, level=0):
    if isinstance(data, (list, dict)) and not data:
        return "None"
    if isinstance(data, list):
        data = {str(i): row for i, row in enumerate(data, 1)}
    if isinstance(data, dict):
        lines = []
        for key, value in data.items():
            label = str(key).replace("_", " ")
            label = label[:1].upper() + label[1:]
            lines.append(
                "  " * level + "- **" + label + "** " + render(value, level + 1)
            )
        return "\n" + "\n".join(lines)
    return "Unknown" if data is None else str(data)


def write(result, dest, library=None, root=None, rehearse=False):
    if root:
        require(
            not dest.resolve().is_relative_to(Path(root).resolve()),
            "cannot write into Repo 3",
        )
    if rehearse:
        require(result["mode"] == "simulation", "simulation only")
    dest.mkdir(parents=True, exist_ok=False)
    save(dest / "master-marketing-strategy.json", result)
    meta = {
        k: v
        for k, v in result.items()
        if k
        not in ("research", "campaign", "source_ids", "views", "knowledge", "feedback")
    }
    views = result["views"]
    for key, value in views.items():
        envelope = dict(meta, data=value)
        validate(SCHEMAS / "video-view.v2.json", envelope)
        save(dest / (key + ".json"), envelope)
    for title, keys in GROUPS.items():
        report = (
            "# "
            + title.replace("-", " ").title()
            + "\n\n"
            + result["project_id"]
            + " · "
            + result["mode"]
            + " · "
            + result["status"]
            + "\n"
        )
        for key in keys.split():
            report += "\n## " + key.replace("-", " ").title() + "\n"
            if key == "creative-briefs":
                report += (
                    "See creative-briefs.json for combined scripts and constraints.\n"
                )
                continue
            report += render(views[key]) + "\n"
        (dest / (title + ".md")).write_text(report)
    qc = views["quality-control-report"]
    save(
        dest / "private" / "brand.json",
        {
            "brand_id": result["knowledge"]["brand_id"],
            "version": result["knowledge"]["version"],
            "project_id": result["project_id"],
            "status": result["status"],
            "fingerprint": result["fingerprint"],
            "brand": views["brand-strategy"],
            "positioning": views["positioning-strategy"],
        },
    )
    save(dest / "private" / "original-voice.json", result["research"]["voice"])
    save(dest / "private" / "review.json", qc["review"])
    save(dest / "private" / "research-request.json", qc["request"])
    if rehearse or (result["status"] == "approved" and library is not None):
        produce(result, library, root, dest / ("simulation" if rehearse else "handoff"))
    elif result["status"] == "approved":
        funded = {
            t["id"]
            for t in views["creative-testing-matrix"]["tests"]
            if t["priority_group"] == "first wave"
        }
        package = dict(
            meta,
            data={k: v for k, v in views["creative-briefs"].items() if k in funded},
        )
        validate(SCHEMAS / "creative-briefs.v2.json", package)
        save(dest / "handoff" / "creative-briefs.json", package)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "discover",
            "match",
            "assess",
            "draft",
            "export",
            "feedback",
            "rehearse",
        ],
    )
    parser.add_argument("--project-id")
    for key in (
        "repo1_package",
        "target_request",
        "target_response",
        "previous",
        "feedback",
        "library",
        "research",
        "campaign",
        "plan",
        "review",
        "out",
    ):
        parser.add_argument("--" + key.replace("_", "-"), type=Path)
    args = parser.parse_args()
    previous = read(args.previous) if args.previous else None
    packet = read(args.feedback) if args.feedback else None
    if args.action == "feedback":
        print(json.dumps(feedback(previous, packet), indent=2))
        return
    library = discover(args.library)
    if args.action == "discover":
        print(json.dumps(library, indent=2))
        return
    require(args.campaign, "provide campaign")
    c = read(args.campaign)
    validate(SCHEMAS / "campaign.v1.json", c)
    research = read(args.research) if args.research else None
    exchange = None
    if args.repo1_package or args.target_request or args.target_response:
        if args.out and args.library:
            require(
                not args.out.resolve().is_relative_to(args.library.resolve()),
                "cannot write into Repo 3",
            )
        from repo1 import normalize, receive

        receipt = receive(
            args.repo1_package,
            read(args.target_request) if args.target_request else None,
            read(args.target_response) if args.target_response else None,
            c["brief"]["mode"] == "simulation",
        )
        r, sources = normalize(receipt, c, previous, research)
        exchange = {
            "repo1": receipt,
            "upstream_sources": sources,
            "supplement": research,
        }
        require(
            not args.project_id or args.project_id == receipt["scope"]["project_id"],
            "wrong project",
        )
        if args.action == "assess" and args.out:
            args.out.mkdir(parents=True, exist_ok=False)
            save(args.out / "research-preview.json", r)
            save(args.out / "provenance.json", exchange)
    else:
        require(research, "provide research")
        r, c = validate_intake({"research": research, "campaign": c})
    if args.action == "match":
        require(args.plan, "supply concept-review.v2 via --plan")
        concept = read(args.plan)
        validate(SCHEMAS / "concept-review.v2.json", concept)
        print(json.dumps(recommend(library, concept, c["brief"]), indent=2))
        return
    if args.action == "assess":
        print(
            json.dumps(
                research_request(r, c, args.project_id, assess(r, c, None))
                if args.project_id
                else {"questions": assess(r, c, None), "issues": health(r, c)},
                indent=2,
            )
        )
        return
    require(args.plan and args.out, "provide plan and new output directory")
    review = None
    if args.action in ("export", "rehearse"):
        require("catalog" in library, "verified Repo 3 checkout required")
    if args.action == "export":
        require(args.review, "provide independent review")
        review = read(args.review)
        require(review, "empty review")
    result = compile_plan(
        r, c, read(args.plan), library, review, previous, packet, exchange
    )
    write(result, args.out, library, args.library, args.action == "rehearse")
    print(result["status"], result["views"]["quality-control-report"]["blocks"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, BadZipFile, KeyError) as err:
        raise SystemExit(str(err))
