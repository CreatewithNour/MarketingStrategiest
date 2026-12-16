"""Contract, regression, simulation and dependency tests. Run via unittest discover."""

import re
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from contracts import DEPS, OWNERS, REPORTS, packet, save, schema
from metrics import metrics
from replay import replay
from workflow import DIR, ROOT, STEPS, check, inputs, read, visit

DEMO = ROOT / "project-outputs/demo"


def fixture(s):
    return inputs(DEMO, s), read(DEMO / f"{s}.json")


class Contracts(unittest.TestCase):
    def test_definitions_and_discovery(self):
        for s, path in DIR.items():
            body = (ROOT / ".agents/skills" / OWNERS[s] / "SKILL.md").read_text()
            self.assertTrue(body.startswith(f"---\nname: {OWNERS[s]}\ndescription: "))
            self.assertEqual(read(path / "schemas/output.json"), schema(REPORTS[s]))
            self.assertEqual(
                read(path / "schemas/input.json"),
                schema(packet(s), {d: REPORTS[d] for d in DEPS[s]}),
            )
        for path in [
            *ROOT.glob("shared-schemas/*.json"),
            *ROOT.glob("skills/**/schemas/*.json"),
        ]:
            Draft202012Validator.check_schema(read(path))

    def test_local_links(self):
        for doc in ROOT.rglob("*.md"):
            if ".venv" in doc.parts:
                continue
            for link in re.findall(r"\]\(([^)#]+)\)", doc.read_text()):
                if "://" not in link:
                    self.assertTrue((doc.parent / link).exists(), (doc, link))


def stage_test(s):
    def case(self):
        p, out = fixture(s)
        check(s, p, out)
        for missing in ("brief", "findings", "upstream"):
            with self.assertRaises(ValueError):
                check(s, {k: v for k, v in p.items() if k != missing}, out)
        with self.assertRaises(ValueError):
            check(s, dict(p, findings=[]), out)
        section = next(k for k in out if k not in ("summary", "open_questions"))
        row = out[section][0]
        row["sources"] = ["F-missing"]
        with self.assertRaisesRegex(ValueError, "unknown source"):
            check(s, p, out)
        del row["id"]
        with self.assertRaisesRegex(ValueError, "required"):
            check(s, p, out)

    return case


for step in STEPS:
    setattr(Contracts, "test_packet_" + step, stage_test(step))


class Boundaries(unittest.TestCase):
    def test_research_quality_and_approval(self):
        p, o = fixture("01")
        p["findings"][0]["quality"] = "low"
        with self.assertRaisesRegex(ValueError, "substantiation"):
            check("01", p, o)
        o["products"][0]["confidence"] = "high"
        with self.assertRaisesRegex(ValueError, "weak evidence"):
            check("01", p, o)

    def test_quote(self):
        p, o = fixture("03")
        o["language"][0]["kind"] = "verbatim"
        with self.assertRaisesRegex(ValueError, "quote"):
            check("03", p, o)

    def test_project_modes(self):
        p, o = fixture("01")
        p["brief"]["mode"] = "live"
        with self.assertRaisesRegex(ValueError, "simulation"):
            check("01", p, o)
        for f in p["findings"]:
            f["simulation"] = False
        with self.assertRaisesRegex(ValueError, "dated exact"):
            check("01", p, o)

    def test_second_category(self):
        p, o = fixture("01")
        p["brief"].update(
            product_id="PR-T",
            product="Illustrative index",
            category="Digital downloads",
            raw_information="Index with clickable links",
            platform="Pinterest",
        )
        ev = dict(
            p["findings"][0],
            source="Synthetic PDF",
            evidence="Index links to sections",
            implications="Inspect navigation",
            reliability="Fixture",
            relevance="PDF navigation",
        )
        p["findings"] = [ev]
        o["claims"] = o["claims"][:1]
        for group in ("products", "mechanisms", "benefits", "claims"):
            for row in o[group]:
                row["sources"] = ["F-slot"]
                for key in row.keys() - {
                    "sources",
                    "id",
                    "benefit",
                    "mechanism",
                    "confidence",
                    "status",
                }:
                    row[key] = "Unknown in navigation fixture"
        o["summary"] = "Simulation of PDF navigation"
        o["products"][0].update(id="PR-T", features="Clickable index")
        o["mechanisms"][0]["how"] = "Section hyperlinks"
        o["benefits"][0]["functional"] = "Navigate to a section"
        o["claims"][0].update(status="candidate", wording="Index links to sections")
        check("01", p, o)

    def test_cross_persona(self):
        p, o = fixture("05")
        self.assertEqual(len(o["psychology"]), 2)
        o["psychology"][0]["persona"] = "P-pair"
        with self.assertRaisesRegex(ValueError, "pain"):
            check("05", p, o)

    def test_awareness(self):
        p, o = fixture("10")
        self.assertEqual(len({x["awareness"] for x in o["messages"]}), 5)
        o["messages"][0]["awareness"] = "most"
        with self.assertRaisesRegex(ValueError, "awareness"):
            check("10", p, o)

    def test_exploration(self):
        p, o = fixture("11")
        plan = o["concepts"][0]["test"]
        plan["variables"].append("offer")
        with self.assertRaisesRegex(ValueError, "confounded"):
            check("11", p, o)
        plan["mode"] = "exploratory"
        check("11", p, o)

    def test_stage_and_platform_consistency(self):
        p, o = fixture("12")
        p["brief"]["platform"] = "TikTok"
        with self.assertRaisesRegex(ValueError, "platform"):
            check("12", p, o)
        for level in range(1, 6):
            p["upstream"]["06"]["markets"][0]["stage"] = level
            for a in o["videos"] + o["images"]:
                a.update(stage=level, platform="TikTok")
            check("12", p, o)
        o["images"][0]["stage"] = 1
        with self.assertRaisesRegex(ValueError, "stage"):
            check("12", p, o)

    def test_final_guards(self):
        p, o = fixture("12")
        for field, value, error in [
            ("claims", ["CL-share"], "unapproved"),
            ("claims", ["CL-absent"], "broken"),
            ("terms", "Changed terms", "changed offer"),
            ("duration", 19, "duration"),
            ("offer", "O-guide", "inconsistent"),
            ("concept", "C-still", "inconsistent"),
        ]:
            changed = deepcopy(o)
            changed["videos"][0][field] = value
            with self.assertRaisesRegex(ValueError, error):
                check("12", p, changed)
        p["upstream"]["08"]["offers"][0]["status"] = "proposed"
        with self.assertRaisesRegex(ValueError, "no approved offer"):
            check("12", p, o)

    def test_missing_copy(self):
        p, o = fixture("12")
        o["copy"].pop()
        with self.assertRaisesRegex(ValueError, "external copy"):
            check("12", p, o)

    def test_timing_and_copy(self):
        p, o = fixture("12")
        scene = o["videos"][0]["scenes"][1]
        scene["start"] = 4
        with self.assertRaisesRegex(ValueError, "timeline"):
            check("12", p, o)
        scene.update(start=3, voice="too long " * 20)
        with self.assertRaisesRegex(ValueError, "too fast"):
            check("12", p, o)
        o["videos"] = []
        with self.assertRaisesRegex(ValueError, "missing asset"):
            check("12", p, o)
        o["copy"].pop(0)
        o["copy"][0]["headlines"].pop()
        with self.assertRaisesRegex(ValueError, "too short"):
            check("12", p, o)
        o["copy"][0]["exception"] = "Four slots in simulated brief"
        check("12", p, o)

    def test_feedback_math(self):
        row = {
            "test": "T-1",
            "variant": "control",
            "window": "fixture",
            "currency": "USD",
            "attribution": "fixture",
            "hook_definition": "2s",
            "retention_point": "5s",
            "source": "synthetic arithmetic",
            "impressions": 100,
            "starts": 80,
            "hooks": 40,
            "retained": 20,
            "clicks": 10,
            "sessions": 8,
            "orders": 2,
            "spend": 10,
            "net_revenue": 40,
            "variable_cost": 20,
        }
        result = metrics(row)
        self.assertEqual(
            [
                result[k]
                for k in [
                    "hook_rate",
                    "retention",
                    "ctr",
                    "cpc",
                    "conversion",
                    "cpa",
                    "roas",
                    "aov",
                    "contribution",
                    "margin",
                ]
            ],
            [0.5, 0.25, 0.1, 1, 0.25, 5, 4, 20, 10, 0.25],
        )
        self.assertIsNone(metrics(dict(row, orders=0))["cpa"])


class Workflow(unittest.TestCase):
    def test_replay_revision_and_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "run"
            result = replay(dest)
            self.assertEqual(list(result.values()), ["accepted"] * 12)
            with self.assertRaisesRegex(ValueError, "current input packet"):
                visit(dest, "accept", "03", "fixture", read(dest / "packets/02.json"))
            file = dest / "03.json"
            old = read(file)
            save(file, dict(old, open_questions=["Resolve conflicting sources"]))
            with self.assertRaisesRegex(ValueError, "open questions"):
                visit(dest, "accept", "03", "fixture")
            states = visit(dest)
            self.assertEqual(states["02"], "accepted")
            self.assertIn("stale", states["03"])
            self.assertIn("blocked", states["12"])
            save(file, dict(old, summary="Revised simulation"))
            visit(dest, "accept", "03", "fixture")
            self.assertIn("stale", visit(dest)["04"])
            with self.assertRaises(ValueError):
                visit(dest, "verify")
            save(file, old)
            visit(dest, "accept", "03", "simulation-fixture")
            self.assertEqual(visit(dest, "verify"), result)
            fs = read(dest / "findings.json")
            fs[2]["limitations"] = "New category evidence"
            save(dest / "findings.json", fs)
            states = visit(dest)
            self.assertIn("stale", states["02"])
            self.assertEqual(states["03"], "accepted")
