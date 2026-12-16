"""Rehearse the fictional project in a new directory without changing the source."""

import shutil
import sys
from pathlib import Path

from contracts import save
from workflow import ROOT, STEPS, inputs, visit


def replay(dest):
    shutil.copytree(ROOT / "project-outputs/demo", dest)
    for step in STEPS:
        visit(dest, "accept", step, "simulation-fixture")
        save(dest / "packets" / f"{step}.json", inputs(dest, step))
    return visit(dest, "verify")


if __name__ == "__main__":
    print(replay(Path(sys.argv[1])))
