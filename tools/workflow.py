"""Local handoffs for Codex. No network calls, ad delivery or automated sign-off."""

import argparse
import hashlib
import json
from pathlib import Path

from contracts import DEPS, DIR, ROOT, STEPS
from jsonschema import Draft202012Validator, FormatChecker


def read(path):
    return json.loads(path.read_text())


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(path, value):
    validator = Draft202012Validator(read(path), format_checker=FormatChecker())
    error = next(validator.iter_errors(value), None)
    if error:
        raise ValueError(f"{path.name} {error.json_path}: {error.message[:220]}")


def rows(report):
    for section, items in report.items():
        if section not in ("summary", "open_questions"):
            yield from items


def index(items):
    items = list(items)
    lookup = {item["id"]: item for item in items}
    require(len(lookup) == len(items), "duplicate ID")
    return lookup


def check_packet(s, p):
    validate(DIR[s] / "schemas/input.json", p)
    findings = index(p["findings"])
    if p["brief"]["mode"] == "live":
        require(
            not any(f["simulation"] for f in findings.values()),
            "simulation evidence in live project",
        )
    require(any(s in f["steps"] for f in findings.values()), "missing scoped research")
    for d, report in p["upstream"].items():
        require(not report["open_questions"], f"resolve {d} blockers")
        for item in rows(report):
            require(
                set(item["sources"]) <= findings.keys(),
                f"{item['id']} lacks original findings",
            )
    if s == "12":
        if "agency" in p:
            require(not p["agency"]["holds"], "resolve research or offer holds")
        # Standalone final packets must also satisfy the upstream semantic checks.
        for d in STEPS[:-1]:
            parent_packet = dict(p, upstream={k: p["upstream"][k] for k in DEPS[d]})
            if "agency" in p:
                from agency_contracts import agency_context

                parent_packet["agency"] = {
                    k: p["agency"][k] for k in agency_context(d)["properties"]
                }
            check(d, parent_packet, p["upstream"][d])
        require(
            any(x["status"] == "approved" for x in p["upstream"]["08"]["offers"]),
            "no approved offer",
        )
        require(
            any(x["status"] == "approved" for x in p["upstream"]["01"]["claims"]),
            "no approved claim",
        )


def match(row, other, *fields):
    for field in fields:
        require(row[field] == other[field], f"{row['id']} inconsistent {field}")


def check(s, p, out):
    check_packet(s, p)
    validate(DIR[s] / "schemas/output.json", out)
    if "agency" in p:
        from intake import check_alignment

        check_alignment(s, p, out)
    sources = index(p["findings"])
    reports = {**p["upstream"], s: out}
    by_id = index(x for r in reports.values() for x in rows(r))
    if "01" in reports:
        require(
            [i["id"] for i in reports["01"]["products"]] == [p["brief"]["product_id"]],
            "product mismatch",
        )
    if s == "03":
        for key in ("pain", "desire", "objection"):
            require(
                len({x[key] for x in out["insights"]}) == len(out["insights"]),
                f"duplicate {key}",
            )
    for x in rows(out):
        key = x["id"]
        require(set(x["sources"]) <= sources.keys(), f"{key} unknown source")
        evidence = [sources[f] for f in x["sources"]]
        credible = [
            f
            for f in evidence
            if "low" not in (f["quality"], f["confidence"])
            and f["category"] not in ("assumption", "hypothesis", "interpretation")
        ]
        if x["confidence"] == "high":
            require(
                any(f["quality"] == f["confidence"] == "high" for f in credible),
                f"{key} weak evidence",
            )
        if x.get("status") == "approved":
            kind = "terms" if key.startswith("O-") else "product"
            require(
                any(f["category"] == kind for f in credible),
                f"{key} missing {kind} substantiation",
            )
            if p["brief"]["mode"] == "live":
                wording = x["terms"] if kind == "terms" else x["wording"]
                require(
                    any(
                        f["category"] == kind and f["date"] and wording in f["evidence"]
                        for f in credible
                    ),
                    f"{key} needs dated exact wording",
                )
        if x.get("kind") == "verbatim":
            require(
                any(
                    f["category"] == "customer" and x["wording"] in f["evidence"]
                    for f in evidence
                ),
                f"{key} unverifiable quote",
            )
        for field in (
            "benefit",
            "mechanism",
            "insight",
            "persona",
            "gap",
            "position",
            "offer",
            "angle",
            "market",
            "message",
            "concept",
            "hook",
            "asset",
        ):
            if field in x and not (
                s == "02" and field in ("offer", "angle", "message", "hook", "gap")
            ):
                require(x[field] in by_id, f"{key} missing {field} {x[field]}")
        for field in ("alternatives", "competitors", "claims"):
            require(all(i in by_id for i in x.get(field, [])), f"{key} broken {field}")

        if s in ("05", "09"):
            insight_id = by_id[x["persona"]]["insight"]
            require(insight_id in by_id, f"{key} unknown persona insight")
            insight = by_id[insight_id]
            match(x, insight, "pain", "desire", "objection")
        if s == "09":
            match(x, by_id[x["benefit"]], "mechanism")
            match(x, by_id[x["position"]], "persona")
            match(x, by_id[x["offer"]], "position")
        if s == "10":
            angle = by_id[x["angle"]]
            match(x, angle, "persona", "mechanism", "offer")
            match(x, by_id[x["market"]], "persona")
            require(x["awareness"] in angle["levels"], f"{key} unsuitable awareness")
        if s == "11":
            match(x, by_id[x["message"]], "persona", "angle", "awareness")
            test = x["test"]
            require(
                test["mode"] == "exploratory" or len(test["variables"]) == 1,
                "confounded isolated test",
            )
        if s == "12" and "concept" in x:
            match(x, by_id[x["concept"]], "message", "persona", "angle", "awareness")
            message = by_id[x["message"]]
            match(x, message, "persona", "angle", "awareness")
            if "claims" in x:
                match(x, message, "offer")
                match(
                    x,
                    by_id[x["hook"]],
                    "concept",
                    "message",
                    "persona",
                    "angle",
                    "awareness",
                )
                match(x, by_id[message["market"]], "stage")
                match(x, p["brief"], "platform")
                require(
                    all(
                        by_id[i]["status"] == "approved"
                        for i in [*x["claims"], x["offer"]]
                    ),
                    f"{key} unapproved claim or offer",
                )
                hook = by_id[x["hook"]]["copy"]
                if "scenes" in x:
                    opening = x["scenes"][0]
                    require(
                        hook in (opening["voice"], opening["text"], "—"),
                        f"{key} hook mismatch",
                    )
                    require(
                        x["terms"] == by_id[x["offer"]]["terms"], f"{key} changed offer"
                    )
                    require(
                        x["format"] == by_id[x["concept"]]["format"],
                        f"{key} changed format",
                    )
                    cursor = 0
                    scenes = x["scenes"]
                    planned = any("psychology" in scene for scene in scenes)
                    for number, scene in enumerate(scenes, 1):
                        if planned:
                            require(
                                "psychology" in scene,
                                f"{key} incomplete scene psychology",
                            )
                            intent = scene["psychology"]
                            payoff = intent["payoff_scene"]
                            if set(intent["goals"]) & {"curiosity", "anticipation"}:
                                require(payoff is not None, f"{key} missing payoff")
                            if payoff is not None:
                                require(
                                    number <= payoff <= len(scenes),
                                    f"{key} invalid payoff scene",
                                )
                        require(
                            scene["start"] == cursor < scene["end"],
                            f"{key} timeline gap or overlap",
                        )
                        words = (
                            0 if scene["voice"] == "—" else len(scene["voice"].split())
                        )
                        require(
                            words <= 3 * (scene["end"] - cursor),
                            f"{key} voice too fast",
                        )
                        cursor = scene["end"]
                    require(cursor == x["duration"], f"{key} duration mismatch")
                else:
                    require(hook in (x["headline"], "—"), f"{key} headline mismatch")
    if s == "11":
        index(x["test"] for x in out["concepts"])
    if s == "12":
        assets = {a["id"] for a in out["videos"] + out["images"]}
        require({x["asset"] for x in out["copy"]} == assets, "missing external copy")


def inputs(root, s):
    context = {}
    if (root / "intake.json").exists():
        from intake import project_inputs

        brief, evidence, context["agency"] = project_inputs(root, s)
    else:
        brief = read(root / "brief.json")
        evidence = read(root / "findings.json")
    validate(ROOT / "shared-schemas/brief.json", brief)
    validate(ROOT / "shared-schemas/findings.json", evidence)
    index(evidence)
    upstream = {d: read(root / f"{d}.json") for d in DEPS[s]}
    used = {
        i
        for report in upstream.values()
        for row in rows(report)
        for i in row["sources"]
    }
    return {
        **context,
        "brief": brief,
        "findings": [
            f for f in evidence if s == "12" or s in f["steps"] or f["id"] in used
        ],
        "upstream": upstream,
    }


def snapshot(root, s, packet, out, parents, reviewer):
    require(reviewer.strip(), "record reviewer")
    require(not out["open_questions"], "resolve open questions before acceptance")
    check(s, packet, out)
    record = {
        "step": s,
        "packet": packet,
        "output": out,
        "parents": parents,
        "reviewer": reviewer,
    }
    token = digest(record)
    history = root / "history"
    history.mkdir(exist_ok=True)
    file = history / f"{token}.json"
    if file.exists():
        require(digest(read(file)) == token, "damaged history")
    else:
        with file.open("x") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
    (history / f"{s}.head").write_text(token)
    return token


def visit(root, action="status", target=None, reviewer="", reviewed_packet=None):
    states = {}
    heads = {}
    for s in STEPS:
        if target and s != target and s not in ancestors(target):
            continue
        waiting = [d for d in DEPS[s] if d not in heads]
        if waiting:
            states[s] = "blocked by " + " ".join(waiting)
            continue
        try:
            p = inputs(root, s)
            check_packet(s, p)
            parents = {d: heads[d] for d in DEPS[s]}
            if target == s and action == "packet":
                print(json.dumps(p, ensure_ascii=False, indent=2))
                return
            file = root / f"{s}.json"
            if not file.exists():
                states[s] = "ready to draft"
                continue
            out = read(file)
            check(s, p, out)
            if target == s and action == "accept":
                if reviewed_packet is not None or p["brief"]["mode"] == "live":
                    require(
                        p == reviewed_packet,
                        "review the current input packet before acceptance",
                    )
                heads[s] = snapshot(root, s, p, out, parents, reviewer)
            else:
                head = root / "history" / f"{s}.head"
                if not head.exists():
                    states[s] = "needs review"
                    continue
                token = head.read_text()
                require(
                    len(token) == 64 and all(c in "0123456789abcdef" for c in token),
                    "invalid head",
                )
                record = read(head.parent / f"{token}.json")
                require(digest(record) == token, "damaged snapshot")
                require(
                    record["packet"] == p
                    and record["output"] == out
                    and record["parents"] == parents
                    and record["step"] == s,
                    "stale revision, review again",
                )
                heads[s] = token
            states[s] = "accepted"
        except (ValueError, OSError) as exc:
            states[s] = f"hold: {exc}"
    if target:
        require(target in heads, states[target])
    if action == "verify":
        require(len(heads) == 12, str(states))
    return states


def ancestors(s):
    return {parent for d in DEPS[s] for parent in {d, *ancestors(d)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["packet", "accept", "verify", "status", "check"]
    )
    parser.add_argument(
        "path", type=Path, help="project directory or standalone packet for check"
    )
    parser.add_argument("step", nargs="?", choices=STEPS)
    parser.add_argument(
        "--packet",
        type=Path,
        help="reviewed input packet, required for live acceptance",
    )
    parser.add_argument("--reviewer", default="")
    parser.add_argument("--output", type=Path, help="standalone report to check")
    args = parser.parse_args()
    try:
        if args.action in ("packet", "accept", "check"):
            require(args.step, "provide two-digit step")
        else:
            require(not args.step, "omit step for whole project")
        if args.action == "check":
            require(args.output, "provide --output")
            check(args.step, read(args.path), read(args.output))
            print("Contract checks passed")
        else:
            result = visit(
                args.path,
                args.action,
                args.step,
                args.reviewer,
                read(args.packet) if args.packet else None,
            )
            if result:
                for s, state in result.items():
                    print(s, state)
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
