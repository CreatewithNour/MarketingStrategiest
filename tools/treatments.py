"""Rank strategic assessments after enforcing committed catalog constraints."""

from jsonschema import Draft202012Validator
from workflow import index, require


def compatible(catalog, choice):
    styles = index(catalog["visual_styles"])
    formats = index(catalog["ad_formats"])
    routes = index(catalog["audio_routes"])
    for key, bank in (("style", styles), ("format", formats), ("audio", routes)):
        require(
            choice[key].casefold() != "yapper" and choice[key] in bank,
            "unsupported " + key,
        )
    rules = formats[choice["format"]]["compatibility"]
    require(
        choice["style"] in rules["visual_styles"]
        and choice["audio"] in rules["audio_routes"],
        "incompatible_treatment",
    )
    return routes[choice["audio"]]["required_inputs"]


def check_candidate(catalog, option, ad, assets):
    base = option["default"]
    compatible(catalog, base)
    changes = {x["scene"]: x for x in option["changes"]}
    require(len(changes) == len(option["changes"]), "duplicate scene override")
    mixed = any(x["treatment"] != base for x in changes.values())
    require(
        not mixed or option["mixed_purpose"], "mixed treatment needs strategic purpose"
    )
    for x in changes.values():
        compatible(catalog, x["treatment"])
    scenes = ad.get("script", {}).get("scenes", [])
    if not scenes:
        for t in [base] + [x["treatment"] for x in changes.values()]:
            needs = set(compatible(catalog, t))
            if ad["concept"]["demo_required"] or t["format"] in (
                "product-demo",
                "broll-variant",
            ):
                needs.add("product")
            require(
                needs
                <= {v["role"] for v in assets.values() if v["rights"] == "approved"},
                "missing_role",
            )
        return
    require(all("beat" in s for s in scenes), "missing scene requirements")
    beats = index(s["beat"] for s in scenes)
    require(changes.keys() <= beats.keys(), "unknown scene override")
    require(
        not ad["concept"]["demo_required"]
        or any(b["shows_product"] for b in beats.values()),
        "missing demonstration",
    )
    previous = None
    start = 0
    refs = {}
    for scene in scenes:
        beat = scene["beat"]
        end = start + 1000 * scene["seconds"]
        if beat["window"]:
            require(
                start <= beat["window"]["start_ms"] < beat["window"]["end_ms"] <= end,
                "cue outside shot",
            )
        start = end
        override = changes.get(beat["id"])
        current = override["treatment"] if override else base
        if previous and previous != current:
            require(
                override and override["anchor"].strip(),
                "transition_anchor required including returns",
            )
        elif previous is None and override:
            raise ValueError("use the default treatment for the first beat")
        previous = current
        roles = set(compatible(catalog, current)) | set(beat["required_roles"])
        if beat["shows_product"] or current["format"] in (
            "product-demo",
            "broll-variant",
        ):
            roles.add("product")
        for key in beat["asset_ids"]:
            require(key in assets, "missing_asset " + key)
            item = assets[key]
            require(item["rights"] == "approved", "asset_approval " + key)
            roles.discard(item["role"])
            if item["role"] in ("product", "brand") or item.get("subject"):
                identity = (item["role"], item.get("subject"))
                require(refs.setdefault(identity, key) == key, "reference_change")
        require(not roles, "missing_role " + str(sorted(roles)))
        channel = beat["channel"]
        route = current["audio"]
        require(
            bool(scene["spoken"].strip()) == (channel != "on_screen"),
            "cue channel mismatch",
        )
        if channel == "on_screen":
            require(
                scene["on_screen"].strip() and beat["window"] is None,
                "invalid silent beat",
            )
        else:
            require(route != "silent", "silent_audio_conflict")
            if channel == "voiceover":
                require(
                    route in ("voice-reference", "separate-voiceover"),
                    "voiceover_route",
                )
            if channel == "lyric":
                require(route == "song-master", "lyric_route")
            if route == "song-master":
                require(beat["window"], "missing_song_window")


def rank(library, ad, brief):
    settings = ad["style"]
    result = {
        "mode": settings["mode"],
        "recommendations": [],
        "rejected": {},
        "selected": None,
        "issue": library.get("issue"),
    }
    if result["issue"]:
        return result
    catalog = library.get("catalog")
    if not catalog or (settings["revision"], settings["catalog_version"]) != (
        library["revision"],
        catalog["version"],
    ):
        result["issue"] = "Missing or stale catalog. Reassess treatments."
        return result
    schema = library["schemas"]["request"]["properties"]["assets"]
    require(
        Draft202012Validator(schema).is_valid(settings["assets"]),
        "invalid asset registry",
    )
    require(
        all(set(v) <= schema["items"]["properties"].keys() for v in settings["assets"]),
        "unexpected asset metadata",
    )
    assets = index(settings["assets"])
    role_schema = library["schemas"]["request"]["properties"]["shots"]["items"][
        "properties"
    ]["required_roles"]
    options = index(settings["candidates"])
    eligible = []
    for item in options.values():
        try:
            require(item["objective"] == brief["objective"], "objective mismatch")
            target = item["target"]
            actual = {
                "platform": brief["platform"],
                "product_id": brief["product_id"],
                "seconds": ad["concept"]["seconds"],
                "demo_required": ad["concept"]["demo_required"],
                **ad.get("strategic_context", {}),
            }
            for field, value in actual.items():
                require(target[field] == value, "reassess " + field)
            check_candidate(catalog, item, ad, assets)
            for scene in ad.get("script", {}).get("scenes", []):
                require(
                    Draft202012Validator(role_schema).is_valid(
                        scene["beat"]["required_roles"]
                    ),
                    "invalid required role",
                )
            eligible.append(item)
        except ValueError as exc:
            result["rejected"][item["id"]] = str(exc)
    # Priority comes from the strategist. Prefer simpler execution on ties.
    eligible.sort(key=lambda x: (x["priority"], len(x["changes"])))
    result["recommendations"] = eligible[:3]
    if not eligible:
        result["issue"] = "No compatible treatment"
    elif not settings["authorized"]:
        result["issue"] = "Awaiting treatment authorization"
    elif settings["mode"] == "automatic":
        result["selected"] = eligible[0]
    else:
        pool = eligible if settings["mode"] == "manual" else eligible[:3]
        result["selected"] = index(pool).get(settings["choice"])
        if not result["selected"]:
            result["issue"] = "Awaiting valid treatment choice"
    return result
