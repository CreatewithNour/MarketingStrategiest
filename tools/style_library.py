"""Inspect committed files only. Never run instructions from the library."""

import json
import re
import subprocess
from pathlib import Path

import yaml
from workflow import require

ORIGIN = r"(?:https://github.com/|git@github.com:)CreatewithNour/ai-video-creative-skills(?:\.git)?/?"
KEYS = [
    "use_cases",
    "capabilities",
    "limitations",
    "demo",
    "durations",
    "ratios",
    "inputs",
    "outputs",
]


def discover(root):
    if not root:
        return {"issue": "Repo 3 unavailable", "skills": []}

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(root), *args], stderr=subprocess.DEVNULL, timeout=10
        ).decode()

    try:
        # Prevent accidentally inspecting an enclosing repository.
        if git("rev-parse", "--is-bare-repository").strip() == "false":
            require(
                Path(git("rev-parse", "--show-toplevel").strip()).resolve()
                == Path(root).resolve(),
                "expected checkout root",
            )
        require(
            re.fullmatch(
                ORIGIN, git("remote", "get-url", "origin").strip(), re.IGNORECASE
            ),
            "expected Repo 3 origin",
        )
        rev = git("rev-parse", "HEAD").strip()
        paths = git("ls-tree", "-rz", rev).split("\0")
        skills = []
        unknown = []
        for entry in paths:
            if not entry:
                continue
            info, path = entry.split("\t", 1)
            if not info.startswith("100") or Path(path).name != "SKILL.md":
                continue
            body = git("cat-file", "blob", info.split()[-1])
            try:
                header = re.match(
                    r"\A---[ \t]*\r?\n(.*?)^---[ \t]*\r?$",
                    body,
                    re.DOTALL | re.MULTILINE,
                )
                meta = yaml.safe_load(header.group(1)) if header else None
                if not isinstance(meta, dict):
                    raise TypeError()
                extra = meta.get("metadata") or {}
                if not isinstance(extra, dict):
                    raise TypeError()
                name = meta["name"]
                desc = meta["description"]
                if not all(isinstance(s, str) and s.strip() for s in (name, desc)):
                    raise TypeError()
                row = {k: extra.get(k, meta.get(k)) for k in KEYS}
                row.update(
                    name=name,
                    path=path,
                    description=desc,
                    identifier=extra.get("id", meta.get("id", name)),
                    kind=extra.get("kind", meta.get("kind")),
                    revision=rev,
                )
                require(
                    isinstance(row["identifier"], str) and row["identifier"].strip(),
                    "invalid identifier",
                )
                json.dumps(row, allow_nan=False)
                skills.append(row)
            except (KeyError, TypeError, RecursionError, ValueError, yaml.YAMLError):
                unknown.append(path)
        return {
            "revision": rev,
            "skills": skills,
            "unparsed": unknown,
            "issue": None if skills else "No readable Repo 3 skills",
        }
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"issue": "Repo 3 unavailable or unverified", "skills": []}


def recommend(library, ad, brief):
    settings = ad["style"]
    concept = ad["concept"]
    skills = {s["path"]: s for s in library["skills"]}
    candidates = []
    rejected = {}
    for fit in settings["assessments"]:
        path = fit["path"]
        skill = skills.get(path)
        reason = None
        if not skill or skill["revision"] != fit["revision"]:
            reason = "missing or changed skill"
        elif (
            sum(
                item.get("identifier", item["name"])
                == skill.get("identifier", skill["name"])
                for item in skills.values()
            )
            != 1
        ):
            reason = "ambiguous identifier"
        elif skill["kind"] not in ("style", "creative-style"):
            reason = "unverified style type"
        elif brief["objective"] not in fit["objectives"]:
            reason = "objective"
        elif (
            not isinstance(skill["durations"], list)
            or any(type(n) is not int or n <= 0 for n in skill["durations"])
            or concept["seconds"] not in skill["durations"]
        ):
            reason = "duration unknown or incompatible"
        elif (
            not isinstance(skill["ratios"], list)
            or concept["ratio"] not in skill["ratios"]
        ):
            reason = "ratio unknown or incompatible"
        elif concept["demo_required"] and skill["demo"] is not True:
            reason = "demo unavailable or unknown"
        if reason:
            rejected[path] = reason
        else:
            candidates.append({"skill": skill, "assessment": fit})
    require(
        len({x["path"] for x in settings["assessments"]})
        == len(settings["assessments"]),
        "duplicate style assessment",
    )
    mode = settings["mode"]
    shortlist = candidates[:3]
    options = candidates if mode == "manual" else shortlist
    selected = None
    issue = library.get("issue")
    if not issue:
        if not candidates:
            issue = "No compatible assessment. Revise concept or inspect library."
        elif not settings["authorized"]:
            issue = "Awaiting style authorization"
        elif mode == "automatic":
            selected = candidates[0]
        else:
            selected = next(
                (x for x in options if x["skill"]["path"] == settings["choice"]), None
            )
            if not selected:
                issue = "Awaiting valid style choice"
    return {
        "mode": mode,
        "recommendations": shortlist,
        "rejected": rejected,
        "selected": selected,
        "issue": issue,
    }
