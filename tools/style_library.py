"""Inspect committed files only. Never run instructions from the library."""

import json
import os
import re
import subprocess
from pathlib import Path

import yaml
from treatments import rank
from workflow import require

VERIFIED = "ad6d37bc452b1a9f669a0143eef052693c5da1fd"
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
            ["git", "-C", str(root), *args],
            stderr=subprocess.DEVNULL,
            timeout=10,
            env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"),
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
        if any(entry.endswith("\tcreative_production/catalog.json") for entry in paths):

            def load(path):
                return json.loads(git("show", rev + ":" + path))

            catalog = load("creative_production/catalog.json")
            schemas = {
                key: load("schemas/" + key + "-v1.json")
                for key in ("request", "package")
            }
            require(catalog["version"] == "1.0.0", "unsupported catalog version")
            require(
                all(
                    v["properties"]["version"]["const"] == "1.0"
                    for v in schemas.values()
                ),
                "unsupported schema version",
            )
            require(rev == VERIFIED, "unverified Repo 3 revision")
            return {
                "revision": rev,
                "catalog": catalog,
                "schemas": schemas,
                "issue": None,
            }
        # Old snapshot diagnostics only. Native releases require the catalog.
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
    except (ValueError, KeyError, TypeError) as err:
        return {"issue": "Invalid Repo 3 contract: " + str(err), "skills": []}
    except (OSError, subprocess.SubprocessError):
        return {"issue": "Repo 3 unavailable or unverified", "skills": []}


def recommend(library, ad, brief):
    if "candidates" in ad["style"]:
        return rank(library, ad, brief)
    if "catalog" in library or ("revision" in library and "skills" in library):
        return {
            "issue": "Reassess with native treatments",
            "selected": None,
            "recommendations": [],
            "rejected": {},
            "mode": ad["style"]["mode"],
        }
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
