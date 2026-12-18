"""Campaign commands. Run from repository root with python tools/agency.py --help."""

import argparse
import json
from pathlib import Path

from contracts import OWNERS, STEPS
from economics import evaluate
from handoff import export, review_form
from intake import SCHEMAS, health, import_package, validate_intake
from metrics import metrics
from workflow import ancestors, index, read, require, validate, visit

MODES = {
    "full": "12",
    "launch": "12",
    "existing": "12",
    "offer": "08",
    "angles": "09",
    "messages": "10",
    "concepts": "11",
    "video": "12",
    "image": "12",
    "carousel": "12",
    "hooks": "12",
    "refresh": "12",
    "testing": "11",
    "performance": None,
    "optimization": None,
}


def plan(root, mode):
    states = visit(root)
    target = MODES[mode]
    result = {"mode": mode, "target": target, "prerequisites": []}
    if target:
        needed = ancestors(target)
        result["prerequisites"] = [
            {"report": s, "skill": OWNERS[s], "state": states[s]}
            for s in STEPS
            if s in needed and states[s] != "accepted"
        ]
        result.update(owner=OWNERS[target], state=states[target])
    else:
        result.update(owner="14-creative-performance-interpretation-iteration")
    if mode in ("full", "launch", "existing", "optimization"):
        result["director"] = "00-marketing-strategy-director"
    if mode == "testing":
        result.update(
            owner="13-advertising-testing-strategist", concept_owner=OWNERS["11"]
        )
    if mode in ("full", "launch", "existing", "video", "image", "carousel", "refresh"):
        result["review"] = "12-advertising-quality-reviewer"
    if (root / "intake.json").exists():
        r, c = validate_intake(read(root / "intake.json"))
        result.update(
            package=r["package_id"],
            revision=r["revision"],
            gaps=r["gaps"],
            holds=health(r, c),
            economics=[evaluate(x) for x in c["economics"]],
        )
        if not r["voice"]:
            result["gaps"] = result["gaps"] + ["No customer language supplied"]
    return result


def analyze(root, records):
    require(visit(root)["11"] == "accepted", "test plan is missing or stale")
    tests = index(c["test"] for c in read(root / "11.json")["concepts"])
    require(
        isinstance(records, list) and records, "supply a JSON array of performance rows"
    )
    results = []
    seen = set()
    for record in records:
        outcome = metrics(record)
        test = tests.get(record["test"])
        require(
            test and record["variant"] in test["variations"],
            "unknown test or variation",
        )
        key = (record["test"], record["variant"], record["window"])
        require(key not in seen, "duplicate performance arm")
        seen.add(key)
        results.append(
            dict(
                outcome,
                source=record["source"],
                window=record["window"],
                currency=record["currency"],
                review="08" if outcome["contribution"] < 0 else "10–12",
                hypothesis=test["hypothesis"],
            )
        )
    return {
        "results": results,
        "scope": "Descriptive only. Check allocation, attribution and uncertainty before comparing arms.",
    }


def run(args):
    commands = argparse.ArgumentParser(description=__doc__)
    subs = commands.add_subparsers(dest="action", required=True)
    for action, params in {
        "import": ["project", "research", "campaign"],
        "refresh": ["project", "research", "campaign"],
        "plan": ["project"],
        "economics": ["scenario"],
        "review": ["project"],
        "performance": ["project", "rows"],
        "export": ["project", "review", "destination"],
    }.items():
        sub = subs.add_parser(action)
        for key in params:
            sub.add_argument(key, type=Path)
        if action == "plan":
            sub.add_argument("--mode", choices=MODES, default="full")
    a = commands.parse_args(args)
    if a.action == "economics":
        data = read(a.scenario)
        validate(SCHEMAS / "offer-scenario.v1.json", data)
        return evaluate(data)
    if a.action in ("import", "refresh"):
        import_package(
            a.project, read(a.research), read(a.campaign), a.action == "refresh"
        )
        return plan(a.project, "full")
    if a.action == "plan":
        return plan(a.project, a.mode)
    if a.action == "performance":
        return analyze(a.project, read(a.rows))
    if a.action == "review":
        return review_form(a.project)
    export(a.project, read(a.review), a.destination)
    return {"exported": str(a.destination)}


if __name__ == "__main__":
    try:
        print(json.dumps(run(None), ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Cannot complete operation — {exc}") from exc
