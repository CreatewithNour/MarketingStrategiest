"""Rehearse only the checked-in fictional example. Never approve a user's campaign."""

import sys
from pathlib import Path
from shutil import copyfile

from contracts import ROOT, STEPS
from handoff import export, review_form
from intake import import_package
from workflow import read, require, visit

EXAMPLE = ROOT / "examples/fold"


def prepare(root):
    research = read(EXAMPLE / "research-package.v1.json")
    require(research["mode"] == "simulation", "simulation only")
    import_package(root, research, read(EXAMPLE / "campaign.json"))
    for s in STEPS:
        copyfile(ROOT / f"project-outputs/demo/{s}.json", root / f"{s}.json")
        visit(root, "accept", s, "simulated reviewer")
    return review_form(root)


if __name__ == "__main__":
    project = Path(sys.argv[1])
    prepare(project)
    export(project, read(EXAMPLE / "review.json"), project / "handoff")
    print(
        "Validated the simulation and wrote the creative package to",
        project / "handoff",
    )
