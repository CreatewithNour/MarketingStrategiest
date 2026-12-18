import csv

from contracts import ROOT
from video_contracts import CONTEXT
from workflow import require

with (ROOT / "shared-knowledge/frameworks.psv").open() as source:
    REGISTRY = {r["name"]: r for r in csv.DictReader(source, delimiter="|")}


def evaluate_selection(selection, context, scenes):
    """The strategist records contextual reasoning. Apply hard format exclusions here."""
    require(set(context) == set(CONTEXT), "incomplete selection context")
    choices = selection["selected"]
    rejected = selection["rejected"]
    require(
        rejected in REGISTRY and rejected not in choices,
        "supply a distinct registered alternative",
    )
    require(
        set(choices) <= REGISTRY.keys() and len(choices) <= 5,
        "select a focused set of registered frameworks",
    )
    require(
        any(
            REGISTRY[k]["category"] == "copy"
            and k not in ("4C", "Open loops", "Slippery Slide")
            for k in choices
        ),
        "missing script structure",
    )
    for k in choices:
        require(
            all(context[i] for i in REGISTRY[k]["inputs"].split(",")),
            f"{k} missing input",
        )
        if k in ("PASTOR", "QUEST"):
            require(context["duration"] >= 20, "insufficient time for long structure")
        if k == "Open loops":
            require(
                any(s["psychology"]["payoff_scene"] for s in scenes),
                "missing open loop",
            )
        if k == "4U":
            require(context["offer"].get("expires"), "verify genuine deadline")
    return dict(selection, inputs=context)
