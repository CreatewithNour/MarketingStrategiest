"""Translate approved strategy to the pinned Repo 3 contract and verify its CLI response."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from contracts import save
from intake import check_reuse
from jsonschema import Draft202012Validator
from style_library import VERIFIED, discover
from workflow import index, require


def validate_native(library, kind, value):
    require(
        library.get("revision") == VERIFIED
        and library["catalog"]["version"] == "1.0.0",
        "unsupported catalog",
    )
    schema = library["schemas"][kind]
    require(
        schema["properties"]["version"].get("const") == value.get("version") == "1.0",
        "unsupported schema version",
    )
    error = next(Draft202012Validator(schema).iter_errors(value), None)
    if error:
        raise ValueError(f"{kind} {error.json_path}: {error.message[:180]}")


def request_for(result, key, library):
    simulation = result["mode"] == "simulation"
    require(simulation or result["status"] == "approved", "review required")
    views = result["views"]
    brief = views["creative-briefs"][key]
    script = brief["script"]
    selected = brief["style"]
    require(
        selected
        and selected.get("id")
        and selected["id"] == script.get("treatment_id")
        and script["style_path"] is None,
        "unconfirmed script treatment",
    )
    require(
        all(item["rights"] == "approved" for item in brief["assets"]),
        "resolve pending asset rights before handoff",
    )
    changes = {item["scene"]: item for item in selected["changes"]}
    claims = [
        {"id": f"claim-{n}", "text": c["wording"]}
        for n, c in enumerate(brief["claims"], 1)
    ]
    cues = []
    shots = []
    for scene in script["scenes"]:
        beat = scene["beat"]
        name = beat["id"]
        shot = {
            "id": "shot-" + name,
            "scene_id": name,
            "purpose": beat["purpose"],
            "action": scene["visual"],
            "duration_ms": 1000 * scene["seconds"],
            "cue_ids": [],
            **{k: beat[k] for k in ("asset_ids", "required_roles", "shows_product")},
        }
        if name in changes:
            shot.update(
                treatment=changes[name]["treatment"],
                transition_anchor=changes[name]["anchor"],
            )
        for field in ("spoken", "on_screen"):
            text = scene[field]
            if not text:
                continue
            audible = field == "spoken"
            cue = {
                "id": name + "-" + field,
                "text": text,
                "channel": beat["channel"] if audible else "on_screen",
                "speaker": beat["speaker"] if audible else "screen",
                "claim_ids": [c["id"] for c in claims if c["text"] in text],
            }
            if audible and beat["window"]:
                cue.update(beat["window"])
            cues.append(cue)
            shot["cue_ids"].append(cue["id"])
        shots.append(shot)
    # Both native schemas allow approved_brief metadata. The planner copies it
    # verbatim. Exclude research originals, reviewer records and merchant authority.
    approved = {
        "id": key,
        "version": str(result["knowledge"]["version"]),
        "approval_ref": ("simulation-only:" if simulation else "")
        + result["fingerprint"],
        "persona": brief["persona"]["segment"],
        "awareness_level": brief["context"]["awareness"],
        "angle": brief["angle"]["promise"],
        "concept": brief["concept"]["idea"],
        "positioning": views["positioning-strategy"]["value"],
        "message": script["message"],
        "offer": script["offer"],
        "cta": script["cta"],
        "claims": claims,
        "script": cues,
        "product": brief["product"],
        "product_id": brief["product_id"],
        "product_url": brief["destination"],
        "project_id": brief["project_id"],
        "brand": brief["brand"],
        "claim_support": brief["claims"],
        "customer_language_ids": brief["quotes"],
        "external_copy": views["advertising-copy"][key],
        "offer_id": (brief["context"]["offer"] or {}).get("id"),
        "treatment_id": selected["id"],
        "catalog_version": library["catalog"]["version"],
        "catalog_revision": library["revision"],
    }
    delivery = {
        "duration_ms": brief["concept"]["seconds"] * 1000,
        "language": brief["language"],
        "aspect_ratio": brief["concept"]["ratio"],
        "channel": brief["product"]["platform"],
    }
    request = {
        "version": "1.0",
        "approved_brief": approved,
        "delivery": delivery,
        "treatment": selected["default"],
        "assets": brief["assets"],
        "shots": shots,
    }
    approved["product_details"] = {
        k: views["product-strategy"][k]
        for k in ("feature", "mechanism", "benefit", "outcome", "limitations")
    }
    approved["script_title"] = script["title"]
    approved["scene_requirements"] = [
        {"scene_id": s["beat"]["id"], "psychology": s["psychology"]}
        for s in script["scenes"]
    ]
    approved["demonstration"] = brief["concept"]["demonstration"]
    approved["asset_registry"] = brief["assets"]
    approved["script_details"] = {
        k: script[k]
        for k in ("hook", "progression", "benefit", "outcome", "proof", "objection")
    }
    approved["mixed_purpose"] = selected["mixed_purpose"]
    check_reuse(
        approved,
        result["research"]["voice"],
        {e for s in script["scenes"] for e in s["evidence"]},
        brief["quotes"],
    )
    validate_native(library, "request", request)
    return request


def verify(request, package, library):
    validate_native(library, "package", package)
    require(
        package["catalog_version"] == library["catalog"]["version"], "catalog mismatch"
    )
    require(
        package["approved_brief"] == request["approved_brief"]
        and package["delivery"] == request["delivery"],
        "approved content changed",
    )
    blockers = [row["code"] for row in package["quality"] if row["blocking"]]
    require(
        package["status"] == "plan_ready_for_review"
        and not blockers
        and not package["material_change_requests"],
        "incomplete production request: " + str(blockers),
    )
    assets = index(request["assets"])
    require(
        package["scenes"] == [s["scene_id"] for s in request["shots"]],
        "scene order changed",
    )
    cues = index(request["approved_brief"]["script"])
    order = [s["id"] for s in request["shots"]]
    require(
        package["assembly"]["shot_order"] == order
        and [s["id"] for s in package["shots"]] == order,
        "shot order changed",
    )
    start = 0
    for shot, out in zip(request["shots"], package["shots"], strict=True):
        end = start + shot["duration_ms"]
        require(
            (out["start_ms"], out["end_ms"], out["duration_ms"])
            == (start, end, end - start),
            "shot timing changed",
        )
        require(
            out["treatment"] == {**request["treatment"], **shot.get("treatment", {})}
            and out["edit"]["anchor"] == shot.get("transition_anchor"),
            "treatment or anchor changed",
        )
        require(
            out["scene_id"] == shot["scene_id"]
            and out["purpose"] == shot["purpose"]
            and out["motion"] == shot["action"],
            "scene changed",
        )
        require(
            out["assets"]
            == [
                {k: assets[i][k] for k in ("id", "role", "ref", "version")}
                for i in shot["asset_ids"]
            ],
            "asset changed",
        )
        require(
            all(out["prompts"][k].strip() for k in ("scene_image", "image_to_video")),
            "missing production prompt",
        )
        actual = out["audio"]["cues"]
        require([c["id"] for c in actual] == shot["cue_ids"], "cue order changed")
        require(
            out["edit"]["approved_overlays"]
            == [c for c in actual if c["channel"] == "on_screen"],
            "overlay changed",
        )
        for cue in actual:
            require(
                all(cue.get(k) == v for k, v in cues[cue["id"]].items()),
                "dialogue or claim changed",
            )
            require(start <= cue["start_ms"] < cue["end_ms"] <= end, "cue outside shot")
        start = end
    require(
        start
        == package["assembly"]["duration_ms"]
        == request["delivery"]["duration_ms"],
        "delivery timing changed",
    )


def execute(root, library, request):
    """Run only the reviewed checkout. Ignore local bytecode and Python path."""
    root = Path(root).resolve()
    validate_native(library, "request", request)
    require(discover(root) == library, "library changed")
    folder = root / "creative_production"
    expected = {
        "__init__.py",
        "__main__.py",
        "planner.py",
        "catalog.json",
        "templates.json",
    }
    require(
        not folder.is_symlink()
        and {p.name for p in folder.iterdir() if p.name != "__pycache__"} == expected,
        "unexpected production files",
    )
    for filename in expected:
        path = folder / filename
        committed = subprocess.check_output(
            [
                "git",
                "--no-replace-objects",
                "-C",
                str(root),
                "show",
                VERIFIED + ":creative_production/" + filename,
            ]
        )
        require(
            not path.is_symlink() and path.read_bytes() == committed,
            "modified production checkout",
        )
    with tempfile.TemporaryDirectory() as cache:
        command = [
            sys.executable,
            "-I",
            "-B",
            "-S",
            "-X",
            "pycache_prefix=" + cache,
            "-c",
            "import sys,runpy;sys.path.append(sys.argv.pop(1));runpy.run_module('creative_production',run_name='__main__',alter_sys=True)",
            str(root),
            "plan",
            "-",
        ]
        try:
            proc = subprocess.run(
                command,
                input=json.dumps(request),
                text=True,
                capture_output=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired as e:
            raise ValueError("Repo 3 planner timeout") from e
    require(proc.returncode == 0, "Repo 3 rejected request: " + proc.stderr[:300])
    package = json.loads(proc.stdout)
    verify(request, package, library)
    return package


def produce(result, library, root, dest):
    simulation = result["mode"] == "simulation"
    require(simulation or result["status"] == "approved", "live approval required")
    require(
        root and not dest.resolve().is_relative_to(Path(root).resolve()),
        "invalid output location",
    )
    require(not dest.exists(), "use a new output directory")
    requests = []
    for row in result["views"]["creative-testing-matrix"]["tests"]:
        if simulation or row["priority_group"] == "first wave":
            request = request_for(result, row["id"], library)
            requests.append((request, execute(root, library, request)))
    require(requests, "no eligible ads")
    # Release nothing until every execution has passed the round-trip checks.
    for n, (request, package) in enumerate(requests, 1):
        save(dest / f"ad-{n}" / "request.json", request)
        save(dest / f"ad-{n}" / "package.json", package)
