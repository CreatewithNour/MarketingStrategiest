"""Review the actual accepted campaign and project only the permitted creative context."""

from pathlib import Path
from tempfile import TemporaryDirectory

from agency_contracts import AD, COMMON, QUALITY
from contracts import save
from intake import (
    SCHEMAS,
    check_reuse,
    decision_form,
    health,
    require_decision,
    validate_intake,
)
from workflow import digest, index, read, require, rows, validate, visit


def capture(root):
    visit(root, "verify")
    # Use the exact reviewed snapshot as the source, including its parent revisions.
    record = read(root / "history" / ((root / "history/12.head").read_text() + ".json"))
    package = read(root / "intake.json")
    r, c = validate_intake(package)
    reports = {**record["packet"]["upstream"], "12": record["output"]}
    all_rows = index(item for report in reports.values() for item in rows(report))
    assets = reports["12"]["videos"] + reports["12"]["images"]
    return r, c, all_rows, assets, digest([package, record])


def review_form(root):
    r, c, _, assets, token = capture(root)
    return {
        "fingerprint": token,
        "reviewer": "",
        "user_decision": decision_form(r, c, token),
        "decision": "human-review",
        "notes": "",
        "checks": dict.fromkeys(QUALITY, "hold"),
        "assets": [
            {
                "id": a["id"],
                "voice_ids": [],
                "voice_application": "",
                "claim_review": "",
                "policy_review": "",
            }
            for a in assets
        ],
    }


def select(spec, row):
    return {key: row[key] for key in spec["properties"] if key in row}


def make_ad(asset, db, audit, r):
    persona = db[asset["persona"]]
    insight = db[persona["insight"]]
    psychology = [
        row
        for row in db.values()
        if row["id"].startswith("PS-") and row["persona"] == persona["id"]
    ]
    require(len(psychology) == 1, f"{asset['id']} needs one unambiguous psychology row")
    message = db[asset["message"]]
    angle = db[asset["angle"]]
    concept = db[asset["concept"]]
    offer = db[asset["offer"]]
    position = db[angle["position"]]
    claims = [db[k] for k in asset["claims"]]
    require(
        position["benefit"] == angle["benefit"]
        and any(x["benefit"] == angle["benefit"] for x in claims),
        "claim, position and angle need a common supported benefit",
    )
    copies = [row for row in db.values() if row.get("asset") == asset["id"]]
    parts = {
        "hook": db[asset["hook"]],
        "persona": persona,
        "psychology": psychology[0],
        "positioning": position,
        "offer": offer,
        "angle": angle,
        "message": message,
        "concept": concept,
        "mechanism": db[message["mechanism"]],
    }
    trace = [
        *parts.values(),
        asset,
        insight,
        db[message["market"]],
        db[angle["benefit"]],
        *copies,
        *claims,
    ]
    bank = index(r["voice"])
    for vid in audit["voice_ids"]:
        voice = bank.get(vid)
        require(
            voice and voice["rights"] != "internal",
            f"{vid} unavailable for advertising",
        )
        require(
            vid in db
            and db[vid]["insight"] == insight["id"]
            and db[vid]["kind"] != "unavailable",
            f"{vid} unrelated to selected persona",
        )
        require(
            voice["finding"] in asset["sources"], f"{vid} needs a direct asset citation"
        )
        trace.append(db[vid])
    if r["mode"] == "live":
        require(audit["voice_ids"], "live handoff needs a permitted customer insight")
    props = AD["properties"]
    ad = {name: select(props[name], row) for name, row in parts.items()}
    if "scenes" in asset:
        ad["asset"] = {
            k: asset[k]
            for k in COMMON
            + ["format", "selection", "framework", "duration", "demo", "terms"]
        }
        ad["asset"]["scenes"] = [
            {
                k: s[k]
                for k in (
                    "start",
                    "end",
                    "objective",
                    "voice",
                    "visual",
                    "text",
                    "psychology",
                )
                if k in s
            }
            for s in asset["scenes"]
        ]
    else:
        ad["asset"] = select(props["asset"]["oneOf"][1], asset)
    ad.update(
        test=concept["test"],
        claims=[select(props["claims"]["items"], x) for x in claims],
        copy=[select(props["copy"]["items"], x) for x in copies],
        evidence_ids=sorted({f for x in trace for f in x["sources"]}),
        voice_ids=audit["voice_ids"],
    )
    check_reuse(
        ad,
        r["voice"],
        {f["id"] for f in r["evidence"] if f["relationship"] == "exact"},
        audit["voice_ids"],
    )
    return ad


def build(root, review):
    r, c, db, assets, token = capture(root)
    validate(SCHEMAS / "quality-review.v1.json", review)
    require(token == review["fingerprint"], "review is stale")
    require(
        review["decision"] == "approved"
        and all(v == "pass" for v in review["checks"].values()),
        "independent review has unresolved checks",
    )
    require(not health(r, c), "resolve research and approval holds")
    if r["mode"] == "live":
        require_decision(r, c, review)
        require(
            any(
                f["kind"] == "policy"
                and f["date"]
                and f["url"]
                and f["quality"] != "low"
                for f in r["evidence"]
            ),
            "supply dated platform policy evidence",
        )
    audits = index(review["assets"])
    require(audits.keys() == index(assets).keys(), "review every asset exactly once")
    result = {
        k: r[k]
        for k in (
            "mode",
            "package_id",
            "revision",
            "product",
            "product_id",
            "product_url",
            "images",
            "market",
            "language",
        )
    }
    result.update(
        schema_version="creative-package.v1",
        brand=c["brief"]["brand"],
        objective=c["brief"]["objective"],
        release="simulation-only"
        if r["mode"] == "simulation"
        else "creative-development-only",
        quality={k: review[k] for k in ("fingerprint", "decision", "checks")},
        ads=[make_ad(a, db, audits[a["id"]], r) for a in assets],
    )
    validate(SCHEMAS / "creative-package.v1.json", result)
    return result


def render(p):
    lines = [
        f"# {p['product']} · {p['release']}",
        f"{p['market']} · {p['language']} · {p['objective']}",
        p["brand"],
        p["product_url"],
        *p["images"],
        f"Research {p['package_id']} v{p['revision']}",
        "Creative development only. No publishing or spending authority.",
    ]
    for ad in p["ads"]:
        a = ad["asset"]
        lines.extend(
            [
                f"## {a['id']} · {ad['concept']['name']}",
                f"{a['platform']} · {a['ratio']} · {ad['concept']['format']}",
                f"{ad['persona']['name']} · {a['awareness']} awareness · market stage {a['stage']}",
                "Problem — " + ad["persona"]["problem"],
                "Desire — " + ad["persona"]["desire_text"],
                "Objection — " + ad["psychology"]["objections"],
                ad["positioning"]["statement"],
                ad["angle"]["motivation"],
                ad["message"]["core"],
                ad["message"]["constraints"],
                ad["concept"]["idea"],
                ad["mechanism"]["how"],
                "### Approved scope",
                *[f"- {x['wording']} ({x['proof_scope']})" for x in ad["claims"]],
                ad["offer"]["terms"],
                a["proof"],
                f"**Hook** {ad['hook']['copy']}",
            ]
        )
        if "scenes" in a:
            lines += [f"### {a['duration']} seconds · {a['framework']}", a["selection"]]
            for number, s in enumerate(a["scenes"], 1):
                lines += [
                    f"**{s['start']}–{s['end']} s · {s['objective']}**",
                    f"Voice — {s['voice']}",
                    f"Action — {s['visual']}",
                    f"Text — {s['text']}",
                ]
                if "psychology" in s:
                    intent = s["psychology"]
                    lines += [
                        f"Scene {number} intent — {', '.join(intent['goals'])}",
                        f"Expected shift — {intent['before']} → {intent['after']}",
                        f"Retention — {intent['retention']}",
                    ]
                    if intent["payoff_scene"]:
                        lines.append(f"Resolve in scene {intent['payoff_scene']}")
        else:
            lines += [
                a[k]
                for k in ("visual_hook", "headline", "supporting", "offer_placement")
            ]
            for i, card in enumerate(a.get("cards", []), 1):
                lines += [
                    f"**Card {i}** {card['headline']}",
                    card["supporting"],
                    card["visual"],
                    card["transition_goal"],
                ]
        lines += [f"**CTA** {a['cta']}", "### External copy"]
        for copy in ad["copy"]:
            for key in ("short", "medium", "long", "headlines", "descriptions", "ctas"):
                lines += [
                    f"**{copy['id']} · {key}**",
                    "\n".join(f"- {line}" for line in copy[key]),
                ]
        lines += [
            "### Experiment",
            a["hypothesis"],
            ad["test"]["hypothesis"],
            ad["test"]["success"],
            "Evidence — " + ", ".join(ad["evidence_ids"] + ad["voice_ids"]),
        ]
    lines += ["### Review", p["quality"]["decision"], p["quality"]["fingerprint"]]
    return "\n\n".join(lines) + "\n"


def export(root, review, dest):
    data = build(root, review)
    require(not dest.exists(), "export to a new directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "handoff"
        save(folder / "creative-package.v1.json", data)
        (folder / "creative-brief.md").write_text(render(data))
        folder.rename(dest)
