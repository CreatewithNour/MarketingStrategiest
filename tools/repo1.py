"""Read the actual Repo 1 product and targeted contracts. No collection or spending."""

import argparse
import json
from datetime import UTC, date, datetime
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from intake import validate_intake
from workflow import digest, read, require

try:
    from market_research.contracts import Response, Scope, Target
    from market_research.reporting import Package, check_private, files, verify
except ImportError as exc:
    raise SystemExit(
        "Install requirements-research.txt with Python 3.12+ for Repo 1 imports"
    ) from exc

VERSION = "repo1-adapter.v1"
USAGE = "Research only. No testimonial permission."


def parse(model, data):
    # JSON strict mode admits ISO dates and rejects stringified booleans.
    return model.model_validate_json(json.dumps(data), strict=True)


def scope_of(data):
    return {k: data[k] for k in Scope.model_fields}


def targeted(request, response, synthetic):
    q = parse(Target, request)
    r = parse(Response, response)
    check_private(r.model_dump_json().encode())
    require(r.synthetic == q.synthetic == synthetic, "synthetic scope mismatch")
    require(
        scope_of(request) == scope_of(response)
        and q.request_id == r.request_id
        and q.questions == [a.question for a in r.answers],
        "different request, questions or scope",
    )
    require(
        r.product_id is None or r.product_id == r.subject_id, "product scope mismatch"
    )
    require(response.get("usage") == USAGE, "missing response usage restriction")
    seen = {}
    for answer in response["answers"]:
        for item in answer["observations"]:
            if answer["status"] == "supported":
                require(
                    item["basis"] not in ("estimate", "assumption")
                    and item["reliability"] == "supported"
                    and item["relevance"] == "direct",
                    "limited observation marked supported",
                )
            key = item["observation_id"]
            require(
                seen.setdefault(key, item) == item,
                "inconsistent observation across questions",
            )
            require(
                item["basis"]
                in ("observed", "reported", "confirmed", "estimate", "assumption"),
                "unsupported basis",
            )
    return r


def product(path, synthetic):
    if path.suffix.lower() == ".zip":
        verify(path)
        with ZipFile(path) as archive:
            data = json.loads(archive.read("research-package.v1.json"))
    else:
        data = read(path)
    package = parse(Package, data)
    check_private(package.model_dump_json().encode())
    require(
        package.audience == "handoff" and package.synthetic == synthetic,
        "private or synthetic scope mismatch",
    )
    require(USAGE in package.usage_restrictions, "missing usage restriction")
    require(
        synthetic or "Do not use in production." not in package.usage_restrictions,
        "restricted package",
    )
    # The canonical package omits the partner's voice IDs. Reuse its serializer
    # to recover the exact bank, including multiple spans per source.
    members = files(package)
    bank = json.loads(members.get("voice-of-customer/voc-bank.json", b"[]"))
    manifest = (
        json.loads(members["manifest.json"]) if path.suffix.lower() == ".zip" else None
    )
    return data, bank, manifest


def receive(package, request, response, synthetic):
    require(package or response, "provide a package or response")
    require(
        (request is None) == (response is None),
        "pair the original request and response",
    )
    scope = None
    p, bank, manifest = None, [], None
    if package:
        p, bank, manifest = product(package, synthetic)
        scope = {
            "project_id": p["project_id"],
            "subject_id": p["product_id"],
            "product_id": p["product_id"],
            "market": p["target_market"],
            "language": p["target_language"],
            "synthetic": synthetic,
        }
        parse(Scope, scope)
    if response is not None:
        targeted(request, response, synthetic)
        require(
            not scope or scope == scope_of(response),
            "product and response scope mismatch",
        )
        scope = scope_of(response)
    return {
        "adapter": VERSION,
        "scope": scope,
        "package": p,
        "voice_bank": bank,
        "manifest": manifest,
        "request": request,
        "response": response,
    }


def refresh(receipt):
    response = receipt["response"]
    pending = response["refresh_questions"]
    if not pending:
        return None
    questions = [
        q for q in receipt["request"]["questions"] if q["question_id"] in pending
    ]
    return parse(Target, dict(receipt["request"], questions=questions)).model_dump(
        mode="json"
    )


def normalize(receipt, campaign, previous=None, supplement=None):
    """Project a complete received snapshot onto existing v2 inputs. Retain the originals."""
    require(receipt["adapter"] == VERSION, "unsupported adapter")
    scope = receipt["scope"]
    package = receipt["package"]
    response = receipt["response"]
    require(
        scope["product_id"],
        "discovery only. Select the product before opening a campaign",
    )
    product_id = "PR-" + scope["product_id"]
    mode = "simulation" if scope["synthetic"] else "live"
    brief = campaign["brief"]
    require(
        (product_id, mode, scope["market"], scope["language"])
        == (brief["product_id"], brief["mode"], brief["market"], campaign["language"]),
        "campaign scope mismatch",
    )
    revision = 1
    if previous:
        prior = previous["knowledge"].get("repo1")
        require(prior and prior["scope"] == scope, "different prior scope")
        old = prior["response"]
        if old and response and old["research_version"] != response["research_version"]:
            require(
                response["parent_version"] == old["research_version"],
                "unrelated targeted revision",
            )
        if old and response:
            require(
                {a["question"]["question_id"] for a in old["answers"]}
                <= {a["question"]["question_id"] for a in response["answers"]},
                "supply a complete response for the updated run",
            )
            require(
                response["as_of"] >= old["as_of"], "targeted response moved backwards"
            )
            prior_questions = {
                a["question"]["question_id"]: a["question"] for a in old["answers"]
            }
            for answer in response["answers"]:
                question = answer["question"]
                require(
                    prior_questions.get(question["question_id"], question) == question,
                    "reassigned question ID",
                )
            prior_rows = {
                x["observation_id"]: x
                for a in old["answers"]
                for x in a["observations"]
            }
            for a in response["answers"]:
                for x in a["observations"]:
                    prior_row = prior_rows.get(x["observation_id"])
                    if prior_row:
                        require(
                            dict(prior_row, age_days=x["age_days"]) == x,
                            "changed observation within a revision",
                        )
        if prior["package"] and package:
            old_package = prior["package"]
            require(
                datetime.fromisoformat(package["generated_at"])
                >= datetime.fromisoformat(old_package["generated_at"]),
                "product export moved backwards",
            )
            for key, source in package["evidence"].items():
                require(
                    old_package["evidence"].get(key, source) == source,
                    "reassigned source ID",
                )
        require(
            not prior["package"] or package, "include the complete product snapshot"
        )
        require(not old or response, "include the complete targeted snapshot")
        revision = previous["revision"] + int(
            receipt != prior or supplement != previous["knowledge"].get("supplement")
        )
    facts = {}
    voices = []
    refs = {}
    gaps = []
    conflicts = []
    dates = []

    def add(key, row, source, kind, field, when, confidence, uncertainty):
        fid = "F-" + key
        ref = row["evidence_id"]
        rel = source["relation"]
        origin = source["source"]
        value = {
            "id": fid,
            "source": origin,
            "kind": kind,
            "url": None,
            "date": when,
            "evidence": row["span"],
            "relationship": {
                "exact": "exact",
                "similar": "similar",
                "close": "similar",
                "alternative": "alternative",
                "direct": "competitor",
                "indirect": "competitor",
            }.get(rel, "market"),
            "quality": "low",
            "confidence": confidence
            if confidence in ("low", "medium", "high")
            else "low",
            "reliability": source.get("reliability", "Requires source review"),
            "relevance": source.get("relevance", field),
            "recency": when or "Unknown",
            "representativeness": "Bounded to the cited sample",
            "limitations": uncertainty,
            "implications": row.get("summary", row.get("assessment")),
        }
        if fid in facts:
            require(
                facts[fid] == value and refs[fid] == [ref], "conflicting observation ID"
            )
            return
        facts[fid] = value
        refs[fid] = [ref]
        if row.get("section") != 39 and (
            kind == "customer"
            or (
                kind == "hypothesis"
                and source["category"]
                in ("review", "interview", "support", "survey", "community", "social")
            )
        ):
            voices.append(
                {
                    "id": "VOC-" + key,
                    "finding": fid,
                    "rights": "internal",
                    "original": row["span"],
                    "language": source["language"],
                    "translation": None,
                    "context": field,
                    "pain": "Uncoded",
                    "desire": "Uncoded",
                    "emotion": "Uncoded",
                    "objection": "Uncoded",
                }
            )

    today = datetime.now(UTC).date()
    if package:
        dates.append(package["generated_at"][:10])
        gaps.extend(package["gaps"])
        if set(package["usage_restrictions"]) - {USAGE, "Do not use in production."}:
            gaps.append("Review additional source restrictions")
        conflicts.extend(package["contradictions"])
        for key, row in package["findings"].items():
            source = package["evidence"][row["evidence_id"]]
            category = source["category"]
            kind = {
                "competitor": "competitor",
                "ad": "advertising",
                "search": "search",
                "product": "supplier",
            }.get(category, "market")
            if category in (
                "review",
                "interview",
                "support",
                "survey",
                "community",
                "social",
            ):
                kind = "customer"
            if row["classification"] in (
                "hypothesis",
                "interpretation",
                "contradiction",
            ):
                kind = "hypothesis"
            if row["classification"] == "contradiction":
                conflicts.append(key)
            add(
                key,
                row,
                source,
                kind,
                row["field"],
                source["published"],
                row["confidence"],
                row["classification"] + " / " + row["rationale"],
            )
    if response:
        dates.append(response["as_of"])
        for answer in response["answers"]:
            q = answer["question"]
            if answer["status"] != "supported":
                gaps.append(
                    q["question_id"]
                    + " / "
                    + answer["status"]
                    + " / "
                    + str(answer["gaps"])
                )
            for row in answer["observations"]:
                if (
                    mode == "live"
                    and (today - date.fromisoformat(row["observed_on"])).days
                    > q["max_age_days"]
                ):
                    gaps.append(
                        q["question_id"] + " / observation expired since response"
                    )
                domain = q["domain"]
                kind = {
                    "commercial": "supplier",
                    "product": "supplier",
                    "seo": "search",
                    "social": "market",
                }.get(domain, domain)
                if row["conflicts"]:
                    conflicts.append(row["observation_id"])
                if row["basis"] in ("assumption", "estimate"):
                    kind = "hypothesis"
                add(
                    row["observation_id"],
                    row,
                    row,
                    kind,
                    q["topic"],
                    row["observed_on"],
                    row["confidence"],
                    row["basis"] + " / " + USAGE,
                )
    if supplement:
        validate_intake({"research": supplement, "campaign": campaign})
        dates.append(supplement["generated"])
        for item in supplement["evidence"]:
            require(item["id"] not in facts, "cannot replace imported findings")
            facts[item["id"]] = item
        require(
            not any(v["finding"] in refs for v in supplement["voice"]),
            "cannot upgrade source permissions",
        )
        voices.extend(supplement["voice"])
        gaps.extend(supplement["gaps"])
        conflicts.extend(supplement["conflicts"])
    require(
        mode == "simulation" or max(dates) <= today.isoformat(),
        "future research snapshot",
    )
    require(
        facts,
        "no eligible observations. Inspect the response and refresh blocked questions",
    )
    normalized = {
        "schema_version": "research-package.v1",
        "product_id": product_id,
        "product": brief["product"],
        "package_id": "repo1-" + digest(scope),
        "revision": revision,
        "generated": max(dates),
        "market": scope["market"],
        "language": scope["language"],
        "mode": mode,
        "product_url": campaign["product_url"],
        "images": supplement["images"] if supplement else [],
        "evidence": list(facts.values()),
        "voice": voices,
        "gaps": list(dict.fromkeys(gaps)),
        "conflicts": list(dict.fromkeys(conflicts)),
    }
    validate_intake({"research": normalized, "campaign": campaign})
    return normalized, refs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("request", "inspect", "refresh"))
    for name in ("package", "request", "response", "scope", "questions"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--request-id")
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    if args.action == "request":
        require(
            args.scope and args.questions and args.request_id,
            "supply scope, questions and request ID",
        )
        scope = parse(Scope, read(args.scope))
        require(scope.synthetic == args.synthetic, "synthetic scope mismatch")
        output = parse(
            Target,
            dict(
                scope.model_dump(),
                schema_version="targeted-request.v1",
                request_id=args.request_id,
                questions=read(args.questions),
                budget_micro_usd=0,
            ),
        ).model_dump(mode="json")
    else:
        output = receive(
            args.package,
            read(args.request) if args.request else None,
            read(args.response) if args.response else None,
            args.synthetic,
        )
        if args.action == "refresh":
            require(output["response"], "supply targeted request and response")
            output = refresh(output)
    check_private(json.dumps(output, ensure_ascii=False).encode())
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, BadZipFile, KeyError, TypeError) as error:
        raise SystemExit(str(error))
