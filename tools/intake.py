"""One private intake per project. No file paths or URLs from packages are followed."""

import os
import tempfile
from datetime import date
from pathlib import Path

from agency_contracts import ROUTES
from contracts import ROOT, save
from economics import evaluate
from workflow import digest, index, read, require, validate

SCHEMAS = ROOT / "shared-schemas"


def validate_intake(data):
    require(
        isinstance(data, dict) and set(data) == {"research", "campaign"},
        "expected research and campaign",
    )
    r, c = data["research"], data["campaign"]
    validate(SCHEMAS / "research-package.v1.json", r)
    validate(SCHEMAS / "campaign.v1.json", c)
    for k in ("product_id", "product", "market", "mode"):
        require(r[k] == c["brief"][k], f"research and brief disagree on {k}")
    for k in ("product_url", "language"):
        require(r[k] == c[k], f"cross-check {k} with research")
    evidence = index(r["evidence"])
    require("F-terms" not in evidence, "F-terms reserved for merchant authorization")
    for e in evidence.values():
        require(
            e["kind"] != "verified-product" or e["relationship"] == "exact",
            f"{e['id']} cannot prove performance for another product",
        )
        if e["date"]:
            require(e["date"] <= r["generated"], "observation after collection window")
    for row in index(r["voice"]).values():
        e = evidence.get(row["finding"])
        require(
            e
            and (
                e["kind"] == "customer"
                or (row["rights"] == "internal" and e["kind"] == "hypothesis")
            )
            and row["original"] in e["evidence"],
            f"{row['id']} missing customer original",
        )
    offer = c["approved_offer"]
    require(
        offer or c["offer_mode"] == "create",
        "supply merchant-approved terms or use create mode",
    )
    if offer and offer["expires"]:
        require(offer["expires"] >= offer["approved_on"], "invalid approval dates")
    require(
        len({a["offer_id"] for a in c["economics"]}) == len(c["economics"]),
        "duplicate offer scenario",
    )
    for scenario in c["economics"]:
        evaluate(scenario)
    return r, c


def import_package(root, r, c, update=False):
    data = {"research": r, "campaign": c}
    validate_intake(data)
    path = root / "intake.json"
    if update:
        old = read(path)
        prev, _ = validate_intake(old)
        for k in (
            "package_id",
            "product_id",
            "product",
            "market",
            "language",
            "mode",
            "product_url",
        ):
            require(prev[k] == r[k], f"new {k} needs a new project")
        require(
            r == prev
            or (
                r["revision"] > prev["revision"] and r["generated"] >= prev["generated"]
            ),
            "research changed without increasing version or date went backwards",
        )
        for field in ("evidence", "voice"):
            prior = index(prev[field])
            for item in r[field]:
                if item["id"] in prior:
                    for k in (
                        ("source", "relationship", "kind")
                        if field == "evidence"
                        else ("finding", "original")
                    ):
                        require(
                            item[k] == prior[item["id"]][k],
                            f"reassigned {field} ID, issue a new ID",
                        )
        history = root / "history" / f"intake-{digest(old)}.json"
        if not history.exists():
            save(history, old)
    else:
        require(
            not root.exists() or (root.is_dir() and not any(root.iterdir())),
            "choose an empty project or use refresh",
        )
        root.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        save(temp, data)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def health(r, c, today=None):
    today = today or date.today()
    problems = list(r["conflicts"])
    if r["mode"] == "live":
        age = (today - date.fromisoformat(r["generated"])).days
        if age < 0 or age > c["fresh_days"]:
            problems.append("refresh research or correct generation date")
        offer = c["approved_offer"]
        if offer and (
            offer["approved_on"] > today.isoformat()
            or (offer["expires"] and offer["expires"] < today.isoformat())
        ):
            problems.append("merchant approval outside validity window")
    return problems


def project_inputs(root, s):
    r, c = validate_intake(read(root / "intake.json"))
    findings = []
    for e in r["evidence"]:
        category, steps = ROUTES[e["kind"]]
        findings.append(
            dict(
                {k: v for k, v in e.items() if k not in ("kind", "relationship")},
                simulation=r["mode"] == "simulation",
                category=category,
                steps=steps.split(),
                relevance=f"{e['kind']} / {e['relationship']} — {e['relevance']}",
            )
        )
    offer = c["approved_offer"]
    if offer:
        findings.append(
            {
                "id": "F-terms",
                "source": offer["authority"],
                "category": "terms",
                "steps": ["08", "12"],
                "date": offer["approved_on"],
                "evidence": offer["terms"],
                "url": None,
                "simulation": r["mode"] == "simulation",
                "quality": "high",
                "confidence": "high",
                "reliability": "Supplied merchant authorization, verify scope",
                "relevance": offer["id"],
                "recency": "Check expiry before use",
                "representativeness": "This campaign alone",
                "limitations": "No other incentives authorized",
                "implications": "Preserve exact terms",
            }
        )
    context = {"product_url": r["product_url"], "language": r["language"]}
    if s in ("03", "04", "05", "09", "10", "11", "12"):
        context["voice"] = r["voice"]
    if s in ("08", "12"):
        context.update(
            offer_mode=c["offer_mode"], approved_offer=offer, economics=c["economics"]
        )
    if s == "12":
        context.update(
            images=r["images"],
            research_gaps=r["gaps"],
            holds=health(r, c),
            fresh_days=c["fresh_days"],
        )
    return c["brief"], findings, context


def check_alignment(step, p, out):
    context = p["agency"]
    if step == "03":
        bank = index(context["voice"])
        for row in out["language"]:
            if row["kind"] == "unavailable":
                continue
            original = bank.get(row["id"])
            require(
                original and original["finding"] in row["sources"],
                "language lacks imported VoC reference",
            )
            require(row["rights"] == original["rights"], "changed language permission")
            if p["brief"]["mode"] == "live":
                require("application" in row, "map VoC to a messaging application")
            if row["kind"] == "verbatim":
                require(
                    row["wording"] == original["original"],
                    "translation or altered quote",
                )
    if step == "08":
        authorized = context["approved_offer"]
        approved = [x for x in out["offers"] if x["status"] == "approved"]
        require(
            [x["id"] for x in approved] == ([authorized["id"]] if authorized else []),
            "approval must match the merchant offer",
        )
        if approved:
            require(
                approved[0]["terms"] == authorized["terms"], "changed merchant terms"
            )
    if step == "12":
        for image in out["images"]:
            if image.get("cards"):
                require(
                    image["headline"] == image["cards"][0]["headline"],
                    "first carousel card must match hook",
                )

        check_reuse(
            out,
            context["voice"],
            {
                e["id"]
                for e in p["findings"]
                if e["relevance"].startswith("customer / exact ")
            },
        )


def check_reuse(value, bank, exact, attributed=None):
    """Catch verbatim reuse. Paraphrases and implied endorsements need a reviewer."""

    def strings(item):
        if isinstance(item, str):
            yield " ".join(item.casefold().split())
        elif isinstance(item, list):
            for part in item:
                yield from strings(part)
        elif isinstance(item, dict):
            for part in item.values():
                yield from strings(part)

    corpus = set(strings(value))
    for voice in bank:
        for field in ("original", "translation"):
            if not voice[field]:
                continue
            phrase = " ".join(voice[field].casefold().split())
            # Short generic fragments can match parts of unrelated words. Compare whole fields.
            if phrase in corpus or (
                len(phrase) >= 12 and any(phrase in v for v in corpus)
            ):
                require(
                    field == "original"
                    and voice["rights"] == "quote"
                    and voice["finding"] in exact,
                    f"{voice['id']} restricted customer language reproduced",
                )
                if attributed is not None:
                    require(voice["id"] in attributed, "unattributed customer quote")


def decision_form(r, c, token):
    return {
        "fingerprint": token,
        "product_id": r["product_id"],
        "offer_id": (c["approved_offer"] or {}).get("id", "PENDING"),
        "product_approved": False,
        "offer_approved": False,
        "record": "PENDING",
    }


def require_decision(r, c, review):
    decision = review.get("user_decision")
    require(
        c["approved_offer"]
        and decision
        and decision["record"].strip().casefold() != "pending",
        "record user approval of product and offer",
    )
    expected = decision_form(r, c, review["fingerprint"])
    expected.update(
        product_approved=True, offer_approved=True, record=decision["record"]
    )
    require(decision == expected, "user approval missing or stale")
