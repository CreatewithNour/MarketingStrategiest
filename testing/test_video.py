"""Contract exercises. No real review, product, customer or production style."""

import sys
import tempfile
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from continuity import feedback
from contracts import ROOT
from frameworks import REGISTRY
from style_library import discover, recommend
from video import assess, compile_plan, research_request, write
from video_contracts import CHECKS, PLAN
from workflow import read


class Video(unittest.TestCase):
    def setUp(self):
        fold = ROOT / "examples/fold"
        self.r = read(fold / "research-package.v1.json")
        self.c = read(fold / "campaign.json")
        self.p = read(fold / "video-plan.v2.json")
        self.ad = self.p["ads"][0]
        self.lib = discover(None)

    def draft(self, review=None):
        return compile_plan(self.r, self.c, self.p, self.lib, review)

    def fit(self):
        self.lib = {"skills": []}
        fits = self.ad["style"]["assessments"]
        for i in range(4):
            path = f"{i}/SKILL.md"
            self.lib["skills"].append(
                {
                    "name": str(i),
                    "identifier": str(i),
                    "path": path,
                    "revision": "test",
                    "kind": "style",
                    "durations": [15],
                    "ratios": ["9:16"],
                    "demo": True,
                }
            )
            fits.append(
                dict(
                    path=path,
                    revision="test",
                    objectives=[self.c["brief"]["objective"]],
                    **dict.fromkeys(
                        [
                            "rationale",
                            "advantages",
                            "limitations",
                            "feasibility",
                            "audience_fit",
                            "brand_fit",
                            "concept_fit",
                            "constraints",
                        ],
                        "exercise",
                    ),
                )
            )
        return lambda: recommend(self.lib, self.ad, self.c["brief"])

    def exercise(self):
        self.fit()
        self.ad["style"].update(mode="automatic", authorized=True)
        self.ad["script"]["style_path"] = "0/SKILL.md"
        today = date.today().isoformat()
        self.r.update(mode="live", generated=today, gaps=[])
        self.c["brief"]["mode"] = "live"
        self.c["approved_offer"]["approved_on"] = today
        self.c["economics"] = [read(ROOT / "examples/fold/scenario.json")]
        self.r["evidence"].append(
            dict(
                self.r["evidence"][1],
                id="F-policy",
                kind="policy",
                url="https://example.invalid/policy",
            )
        )
        for f in self.r["evidence"]:
            f.update(date=today)
            self.p["source_ids"][f["id"]] = ["exercise"]
            if f["id"] == "F-cook":
                f.update(kind="customer")
        self.r["voice"] = [
            {
                "id": "VOC-test",
                "finding": "F-cook",
                "original": "under utensils",
                "translation": None,
                "rights": "paraphrase",
                "language": "en",
                "context": "exercise",
                "pain": "exercise",
                "desire": "exercise",
                "emotion": "exercise",
                "objection": "exercise",
            }
        ]
        self.p["strategy"]["customer-personas"][0]["voice"] = ["VOC-test"]
        self.p["strategy"]["positioning-strategy"]["evidence"].append("F-direct")
        product = self.p["strategy"]["product-strategy"]
        product["decision"] = "test"
        for key, score in product["scorecard"].items():
            score.update(
                rating="mixed",
                evidence=[
                    {
                        "demand": "F-sub",
                        "need": "F-cook",
                        "competition": "F-direct",
                        "scalability": "F-sub",
                    }.get(key, "F-slot")
                ],
            )
        result = self.draft()
        self.assertFalse(result["views"]["quality-control-report"]["blocks"])
        return {
            "version": "video.v2",
            "fingerprint": result["fingerprint"],
            "reviewer": "exercise reviewer",
            "judgments": {
                key: {
                    item: {
                        "verdict": "pass",
                        "scene": 3 if item == "cta" else 2,
                        "evidence": ["F-slot", "F-cook", "F-direct"],
                        "reason": "synthetic branch exercise",
                    }
                    for item in criteria
                }
                for key, criteria in result["views"]["quality-control-report"][
                    "review"
                ]["judgments"].items()
            },
            "user_decision": dict(
                result["views"]["quality-control-report"]["review"]["user_decision"],
                record="exercise",
                product_approved=True,
                offer_approved=True,
            ),
            "verified_cost_record": "exercise",
            "approved": True,
            "checks": dict.fromkeys(CHECKS, "exercise"),
        }

    def test_legacy_plan_needs_reasoning_before_release(self):
        self.exercise()
        del self.ad["reasoning"]
        self.assertIn(
            "C1 missing behavioral reasoning",
            self.draft()["views"]["quality-control-report"]["blocks"],
        )

    def test_contextual_links_and_unsupported_outcomes(self):
        self.exercise()
        record = self.ad["reasoning"]
        result = self.draft()["views"]["framework-selection"]["C1"][
            "behavioral_reasoning"
        ]
        self.assertIn("mental-simulation", result["sources"])
        self.assertEqual(
            result["big_idea"], self.p["strategy"]["marketing-angles"][0]["big_idea"]
        )
        record["idea"]["evidence"].remove("F-direct")
        record["outcomes"].append(
            {
                "level": "identity",
                "meaning": "Proud host",
                "status": "hypothesis",
                "evidence": ["F-slot"],
            }
        )
        blocks = self.draft()["views"]["quality-control-report"]["blocks"]
        self.assertIn("C1 link decisions to selected customer evidence", blocks)
        self.assertIn("C1 supply comparison for differentiation", blocks)
        record["outcomes"][-1]["evidence"] = ["F-unknown"]
        with self.assertRaisesRegex(ValueError, "unknown decision evidence"):
            self.draft()

    def test_principle_requires_scene_evidence_and_limits(self):
        self.exercise()
        principle = self.ad["reasoning"]["principles"][0]
        for field, value, reason in (
            ("principle", "unknown", "video-plan"),
            ("limitation", " ", "video-plan"),
            ("scene", 4, "unknown intervention"),
            ("evidence", ["F-cook"], "disconnected"),
        ):
            with self.subTest(field=field):
                old = principle[field]
                principle[field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    self.draft()
                principle[field] = old
        change = self.ad["reasoning"]["transformation"]
        change["next_belief"] = change["current_belief"]
        with self.assertRaisesRegex(ValueError, "belief shift"):
            self.draft()

    def test_judgment_requires_each_criterion_and_correct_scene(self):
        review = self.exercise()
        for criterion, item in review["judgments"]["C1"].items():
            item["verdict"] = "revise"
            with self.assertRaisesRegex(ValueError, criterion):
                self.draft(review)
            item["verdict"] = "pass"
        for key, change, reason in [
            ("proof", {"scene": 1, "evidence": ["F-cook", "F-slot"]}, "approved proof"),
            ("persuasion", {"reason": "PENDING"}, "explain persuasion"),
            ("cta", {"scene": 2}, "CTA scene"),
            ("hook_payoff", {"scene": 3}, "actual hook payoff"),
            ("customer_relevance", {"evidence": ["F-slot"]}, "selected customer"),
            ("differentiation", {"evidence": ["F-slot"]}, "alternative"),
        ]:
            altered = deepcopy(review)
            altered["judgments"]["C1"][key].update(change)
            with self.assertRaisesRegex(ValueError, reason):
                self.draft(altered)
        with self.assertRaisesRegex(ValueError, "every creative"):
            self.draft(dict(review, judgments={}))

    def test_power_and_direction(self):
        self.exercise()
        self.p["mode"] = "validate"
        self.assertIn(
            "C1 validation needs an explicit sample calculation",
            self.draft()["views"]["quality-control-report"]["blocks"],
        )
        plan = {
            "design": "two-proportions",
            "baseline": 0.1,
            "alternative": 0.12,
            "alpha": 0.05,
            "power": 0.8,
            "per_arm": 3840,
            "baseline_source": "synthetic control",
            "unit": "visitor",
            "horizon": "14 days",
        }
        self.ad["reasoning"]["sample"] = plan
        views = self.draft()["views"]
        self.assertEqual(
            views["creative-testing-matrix"]["tests"][0]["minimum_per_arm"], 3841
        )
        self.assertIn(
            "C1 plan at least 3841 independent units per arm",
            views["quality-control-report"]["blocks"],
        )
        plan["per_arm"] = 3841
        self.assertFalse(
            any(
                "per arm" in b
                for b in self.draft()["views"]["quality-control-report"]["blocks"]
            )
        )
        plan["alternative"] = 0.08
        with self.assertRaisesRegex(ValueError, "direction"):
            self.draft()
        plan["alternative"] = 0.1
        with self.assertRaisesRegex(ValueError, "effect"):
            self.draft()

    def test_external_calculation_and_falsifier(self):
        self.exercise()
        self.p["mode"] = "validate"
        record = self.ad["reasoning"]
        record["sample"] = {
            "design": "external",
            "unit": "store",
            "horizon": "four weeks",
            "method": "cluster simulation",
            "assumptions": "synthetic store-level assignment",
            "per_arm": 25,
            "calculation_reference": "exercise-ledger",
        }
        row = self.draft()["views"]["creative-testing-matrix"]["tests"][0]
        self.assertIsNone(row["minimum_per_arm"])
        self.assertEqual(row["sample"]["per_arm"], 25)
        record["prediction"]["falsifier"] = self.ad["test"]["hypothesis"]
        with self.assertRaisesRegex(ValueError, "distinct falsifier"):
            self.draft()
        del record["sample"]["calculation_reference"]
        with self.assertRaisesRegex(ValueError, "video-plan"):
            self.draft()

    def test_artifacts(self):
        self.assertEqual(PLAN, read(ROOT / "shared-schemas/video-plan.v2.json"))
        d = self.draft()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "artifacts"
            write(d, out)
            self.assertEqual(len(list(out.glob("*.json"))), 21)
            self.assertEqual(len(list(out.glob("*.md"))), 5)
            self.assertFalse((out / "handoff").exists())
            self.assertTrue(read(out / "private/research-request.json")["questions"])
            with self.assertRaises(FileExistsError):
                write(d, out)
        self.assertIn("Simulation only", d["views"]["quality-control-report"]["blocks"])

    def test_review(self):
        review = self.exercise()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "approved"
            write(self.draft(review), out)
            handoff = read(out / "handoff/creative-briefs.json")
            self.assertEqual(handoff["status"], "approved")
            self.assertNotIn("research", handoff)
        with self.assertRaisesRegex(ValueError, "independent"):
            self.draft(dict(review, reviewer=self.p["author"]))
        self.lib["skills"][0]["revision"] = "changed"
        with self.assertRaisesRegex(ValueError, "stale"):
            self.draft(review)
        self.assertTrue(self.draft()["views"]["quality-control-report"]["blocks"])

    def test_styles(self):
        run = self.fit()
        self.assertEqual(len(run()["recommendations"]), 3)
        self.assertIsNone(run()["selected"])
        settings = self.ad["style"]
        settings.update(mode="automatic")
        self.assertIsNone(run()["selected"])
        settings.update(authorized=True)
        self.assertEqual(run()["selected"]["skill"]["name"], "0")
        settings.update(mode="manual", choice="absent")
        self.assertIsNone(run()["selected"])
        settings.update(choice="3/SKILL.md")
        self.assertTrue(run()["selected"])
        for k, v in [
            ("ratios", []),
            ("durations", None),
            ("demo", False),
            ("kind", None),
        ]:
            skill = self.lib["skills"][3]
            old = skill[k]
            skill[k] = v
            self.assertIsNone(run()["selected"])
            skill[k] = old

    def test_discovery_only_reads(self):
        with patch(
            "style_library.subprocess.check_output",
            side_effect=[
                b"true",
                b"https://github.com/CreatewithNour/ai-video-creative-skills.git",
                b"rev",
                b"100644 blob x\tSKILL.md\0",
                b"---\nname: fixture\ndescription: contract exercise\n---\n",
            ],
        ) as git:
            self.assertEqual(discover(".")["skills"][0]["path"], "SKILL.md")
            self.assertEqual(
                [x.args[0][3] for x in git.call_args_list],
                ["rev-parse", "remote", "rev-parse", "ls-tree", "cat-file"],
            )

    def test_budget_and_modes(self):
        self.p["ads"].append(dict(deepcopy(self.ad), id="C2"))
        d = self.draft()["views"]
        self.assertEqual(
            d["creative-testing-matrix"]["tests"][1]["priority_group"], "backlog"
        )
        self.assertIn(
            "C2 minor variation in exploration", d["quality-control-report"]["blocks"]
        )
        self.p["mode"] = "iterate"
        self.assertIn(
            "C1 requires prior result",
            self.draft()["views"]["quality-control-report"]["blocks"],
        )

    def test_script(self):
        self.assertTrue(all(all(x.values()) for x in REGISTRY.values()))
        self.ad["frameworks"]["selected"] = ["undefined"]
        with self.assertRaisesRegex(ValueError, "registered"):
            self.draft()
        self.ad["frameworks"]["selected"] = ["FBO"]
        self.ad["script"]["scenes"][0]["psychology"]["payoff_scene"] = None
        with self.assertRaisesRegex(ValueError, "curiosity"):
            self.draft()
        self.ad["script"]["offer"] = "Invented"
        with self.assertRaisesRegex(ValueError, "offer mismatch"):
            self.draft()

    def test_claim_scope(self):
        self.ad["claims"][0]["proof"] = "F-cook"
        with self.assertRaisesRegex(ValueError, "exact product proof"):
            self.draft()

    def test_policy_and_demand(self):
        self.exercise()
        self.r["evidence"][-1]["url"] = None
        self.p["strategy"]["product-strategy"]["scorecard"]["demand"]["evidence"] = [
            "F-slot"
        ]
        self.assertEqual(
            {q["decision"] for q in assess(self.r, self.c, self.p)},
            {"platform", "demand"},
        )

    def test_language_and_risk(self):
        self.exercise()
        self.r["conflicts"] = ["opposing evidence"]
        self.r["evidence"][0]["date"] = "2001-01-01"
        self.assertEqual(len(assess(self.r, self.c, self.p)), 2)
        self.c["economics"][0]["cpa"] = 1000
        self.assertIn(
            "Confirm positive contribution and currency",
            self.draft()["views"]["quality-control-report"]["blocks"],
        )
        self.ad["copy"]["primary"] = "under utensils"
        with self.assertRaisesRegex(ValueError, "restricted"):
            self.draft()

    def test_decisions(self):
        review = self.exercise()
        for change in (
            {"product_approved": False},
            {"offer_approved": False},
            {"offer_id": "old"},
            {"fingerprint": "old"},
        ):
            with self.assertRaisesRegex(ValueError, "user approval"):
                self.draft(
                    dict(review, user_decision=dict(review["user_decision"], **change))
                )
        with self.assertRaisesRegex(ValueError, "verified cost"):
            self.draft(dict(review, verified_cost_record="PENDING"))

    def test_feedback_and_history(self):
        previous = self.draft(self.exercise())
        row = read(ROOT / "examples/fold/performance.json")[0]
        for field in ("spend", "net_revenue", "variable_cost"):
            del row[field]
        packet = {
            "version": "feedback.v2",
            "project_id": self.p["project_id"],
            "product_id": self.r["product_id"],
            "fingerprint": previous["fingerprint"],
            "results": [{"id": "prior", "creative_id": "C1", "measurement": row}],
        }
        self.assertEqual(
            feedback(previous, packet)["prior"]["signals"]["hook_rate"], 0.5
        )
        self.p["mode"] = "iterate"
        self.ad["test"]["prior_result"] = "prior"
        self.p["strategy"]["brand-strategy"]["tone"] = "Updated"
        d = compile_plan(
            self.r, self.c, self.p, self.lib, previous=previous, packet=packet
        )
        self.assertEqual(d["knowledge"]["version"], 2)
        self.assertEqual(d["knowledge"]["changed"], ["brand-strategy"])
        self.assertFalse(d["views"]["quality-control-report"]["blocks"])
        with self.assertRaisesRegex(ValueError, "identity"):
            feedback(previous, dict(packet, fingerprint="old"))
        packet["results"][0]["creative_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown creative"):
            feedback(previous, packet)
        self.p["project_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "different project"):
            compile_plan(self.r, self.c, self.p, self.lib, previous=previous)

    def test_strategic_evidence(self):
        self.ad["frameworks"]["selected"] = ["STOP–FEEL–ACT"]
        d = self.draft()
        self.assertIn(
            "F-cook",
            d["views"]["framework-selection"]["C1"]["framework_support"][
                "STOP–FEEL–ACT"
            ]["evidence"],
        )
        req = research_request(self.r, self.c, "project", assess(self.r, self.c, None))
        self.assertEqual(req["project_id"], "project")
        self.assertTrue(req["questions"])

    def test_conflicting_style_identity(self):
        run = self.fit()
        for row in self.lib["skills"]:
            row["identifier"] = "same"
        self.assertFalse(run()["recommendations"])
