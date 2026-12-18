"""Simulations only. Live-path checks exercise controls on synthetic in-memory data."""

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from agency import analyze, plan, run
from agency_contracts import CAMPAIGN, CREATIVE, RESEARCH, REVIEW
from contracts import AGENCY, ROOT, STEPS, save, schema
from economics import evaluate
from handoff import build, export, review_form
from intake import SCHEMAS, health, import_package
from rehearse_agency import EXAMPLE, prepare
from workflow import check, inputs, read, validate, visit


def data():
    return read(EXAMPLE / "research-package.v1.json"), read(EXAMPLE / "campaign.json")


def with_voice(r):
    # Synthetic token for exact-copy detection, not a purported customer statement.
    r["evidence"].append(
        dict(
            r["evidence"][0],
            kind="customer",
            id="F-example",
            evidence="TEST ORIGINAL 123",
            relationship="competitor",
        )
    )
    r["voice"] = [
        {
            "id": "VOC-test",
            "finding": "F-example",
            "original": "TEST ORIGINAL 123",
            "translation": "TEST TRANSLATION 345",
            "rights": "paraphrase",
            "language": "xx",
            "context": "fixture",
            "pain": "fixture",
            "desire": "fixture",
            "emotion": "fixture",
            "objection": "fixture",
        }
    ]


class Agency(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.r, self.c = data()
        self.review = read(EXAMPLE / "review.json")

    def test_roles_and_schemas(self):
        roles = AGENCY["reports"]
        self.assertEqual(len(roles), 15)
        self.assertEqual([s for steps in roles.values() for s in steps], STEPS)
        self.assertEqual(
            set(roles), {f.parent.name for f in ROOT.glob("skills/*/SKILL.md")}
        )
        for name, body in (
            ("research-package", RESEARCH),
            ("campaign", CAMPAIGN),
            ("creative-package", CREATIVE),
            ("quality-review", REVIEW),
        ):
            self.assertEqual(read(SCHEMAS / f"{name}.v1.json"), schema(body))

    def test_import_identity_and_missing_sources(self):
        for key in (
            "market",
            "product",
            "product_id",
            "mode",
            "language",
            "product_url",
            "schema_version",
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                import_package(self.root, dict(self.r, **{key: "other"}), self.c)
        with self.assertRaisesRegex(ValueError, "duplicate ID"):
            duplicate = dict(self.r["evidence"][0], limitations="duplicate")
            import_package(
                self.root,
                dict(self.r, evidence=self.r["evidence"] + [duplicate]),
                self.c,
            )
        self.r["evidence"][0]["relationship"] = "alternative"
        with self.assertRaisesRegex(ValueError, "another product"):
            import_package(self.root, self.r, self.c)
        self.assertFalse(self.root.exists())

    def test_bank_provenance(self):
        with_voice(self.r)
        self.r["voice"][0]["original"] = "altered"
        with self.assertRaisesRegex(ValueError, "customer original"):
            import_package(self.root, self.r, self.c)

    def test_rights_and_translation(self):
        with_voice(self.r)
        import_package(self.root, self.r, self.c)
        for stage in STEPS[:-1]:
            save(
                self.root / f"{stage}.json",
                read(ROOT / f"project-outputs/demo/{stage}.json"),
            )
        packet = inputs(self.root, "03")
        report = read(self.root / "03.json")
        lang = report["language"][0]
        lang.update(
            id="VOC-test",
            kind="verbatim",
            sources=["F-example"],
            wording="TEST ORIGINAL 123",
            rights="paraphrase",
        )
        check("03", packet, report)
        lang["wording"] = "TEST TRANSLATION 345"
        with self.assertRaisesRegex(ValueError, "altered quote"):
            check("03", packet, report)
        lang.update(wording="TEST ORIGINAL 123", rights="quote")
        with self.assertRaisesRegex(ValueError, "permission"):
            check("03", packet, report)
        for text in ("TEST ORIGINAL 123", "test translation 345"):
            out = read(ROOT / "project-outputs/demo/12.json")
            out["copy"][0]["short"][0] = f"Read {text} now"
            with self.assertRaisesRegex(ValueError, "restricted customer"):
                check("12", inputs(self.root, "12"), out)

    def test_update_and_history(self):
        prepare(self.root)
        with self.assertRaisesRegex(ValueError, "empty project"):
            import_package(self.root, self.r, self.c)
        self.r["evidence"][1]["limitations"] = "Revised rival coverage"
        with self.assertRaisesRegex(ValueError, "version"):
            import_package(self.root, self.r, self.c, True)
        self.r["revision"] += 1
        import_package(self.root, self.r, self.c, True)
        self.assertTrue(list((self.root / "history").glob("intake-*.json")))
        states = visit(self.root)
        self.assertEqual(states["03"], "accepted")
        self.assertIn("stale", states["02"])
        self.assertIn("blocked", states["12"])

    def test_offer_change_preserves_research(self):
        prepare(self.root)
        self.c["approved_offer"]["terms"] = "Different merchant terms"
        import_package(self.root, self.r, self.c, True)
        states = visit(self.root)
        self.assertEqual(states["07"], "accepted")
        self.assertIn("changed merchant terms", states["08"])
        with self.assertRaises(ValueError):
            build(self.root, self.review)

    def test_create_and_expiry(self):
        self.c["approved_offer"] = None
        with self.assertRaisesRegex(ValueError, "merchant"):
            import_package(self.root, self.r, self.c)
        self.c["offer_mode"] = "create"
        import_package(self.root, self.r, self.c)
        r, c = data()
        r["mode"] = "live"
        c["approved_offer"]["expires"] = "2026-01-03"
        self.assertEqual(len(health(r, c, date(2027, 1, 1))), 2)
        r["conflicts"] = ["pending"]
        self.assertIn("pending", health(r, c, date(2026, 1, 2)))

    def test_economics(self):
        s = read(EXAMPLE / "scenario.json")
        res = run(["economics", str(EXAMPLE / "scenario.json")])
        self.assertEqual(
            [
                res[k]
                for k in (
                    "before_ads",
                    "after_ads",
                    "break_even_roas",
                    "margin_percent",
                )
            ],
            [20, 8, 2.15, 18.6],
        )
        self.assertEqual(evaluate(dict(s, fees=None))["status"], "incomplete")
        self.assertIsNone(evaluate(dict(s, units=3))["break_even_roas"])
        self.assertIsNone(evaluate(dict(s, cpa=None))["after_ads"])
        self.assertEqual(evaluate(dict(s, units=2))["before_ads"], 6)

    def test_routing(self):
        run(
            [
                "import",
                str(self.root),
                str(EXAMPLE / "research-package.v1.json"),
                str(EXAMPLE / "campaign.json"),
            ]
        )
        self.assertEqual(plan(self.root, "offer")["target"], "08")
        self.assertEqual(plan(self.root, "hooks")["prerequisites"][0]["report"], "01")
        self.assertEqual(
            plan(self.root, "testing")["owner"], "13-advertising-testing-strategist"
        )
        self.assertEqual(
            plan(self.root, "optimization")["owner"],
            "14-creative-performance-interpretation-iteration",
        )

    def test_review_hold_and_staleness(self):
        form = prepare(self.root)
        self.assertEqual(set(form["checks"].values()), {"hold"})
        self.assertEqual(form["fingerprint"], self.review["fingerprint"])
        for review in (
            dict(self.review, decision="research"),
            dict(self.review, assets=self.review["assets"][:1]),
            dict(self.review, checks=dict(self.review["checks"], proof="hold")),
        ):
            with self.assertRaises(ValueError):
                build(self.root, review)
        draft = read(self.root / "12.json")
        draft["summary"] = "Revised"
        save(self.root / "12.json", draft)
        visit(self.root, "accept", "12", "new simulated reviewer")
        with self.assertRaisesRegex(ValueError, "stale"):
            build(self.root, self.review)

    def test_export_and_performance(self):
        prepare(self.root)
        dest = self.root / "delivery"
        export(self.root, self.review, dest)
        result = read(dest / "creative-package.v1.json")
        self.assertEqual(result["release"], "simulation-only")
        self.assertEqual(len(result["ads"]), 2)
        with self.assertRaises(ValueError):
            validate(
                SCHEMAS / "creative-package.v1.json",
                dict(result, release="creative-development-only"),
            )
        with self.assertRaises(ValueError):
            validate(
                SCHEMAS / "creative-package.v1.json",
                dict(result, quality=dict(result["quality"], decision="revise")),
            )
        self.assertIn("F-slot", result["ads"][0]["evidence_ids"])
        for key in (
            "camera",
            "audio",
            "transition",
            "authority",
            "economics_input",
            "original",
            "source",
        ):
            self.assertNotIn(f'"{key}":', json.dumps(result))
        self.assertIn(
            "Recipe under the spoon?", (dest / "creative-brief.md").read_text()
        )
        with self.assertRaisesRegex(ValueError, "new directory"):
            export(self.root, self.review, dest)
        records = read(EXAMPLE / "performance.json")
        self.assertEqual(analyze(self.root, records)["results"][0]["roas"], 4)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze(self.root, records * 2)
        with self.assertRaisesRegex(ValueError, "unknown"):
            analyze(self.root, [dict(records[0], variant="unassigned")])

    def test_live_controls_on_synthetic_packet(self):
        # Exercise the live branch in isolation. No network or provider data.
        r, c = self.r, self.c
        today = date.today().isoformat()
        r.update(mode="live", generated=today)
        c["brief"]["mode"] = "live"
        claim = read(ROOT / "project-outputs/demo/01.json")["claims"][0]["wording"]
        r["evidence"][0].update(date=today, evidence=claim)
        r["evidence"].append(
            dict(
                r["evidence"][0],
                id="F-rules",
                kind="policy",
                url="https://example.invalid/rules",
            )
        )
        with_voice(r)
        import_package(self.root, r, c)
        for s in STEPS:
            report = read(ROOT / f"project-outputs/demo/{s}.json")
            if s == "03":
                report["language"][0].update(
                    id="VOC-test",
                    kind="paraphrase",
                    rights="paraphrase",
                    wording="Synthetic wording",
                    sources=["F-example"],
                    application=dict.fromkeys(
                        [
                            "situation",
                            "motivation",
                            "direction",
                            "hook",
                            "headline",
                            "objection",
                            "guardrail",
                        ],
                        "Fixture",
                    ),
                )
            if s == "12":
                for asset in report["videos"] + report["images"]:
                    asset["sources"].append("F-example")
                img = report["images"][0]
                img["cards"] = [
                    {
                        "headline": h,
                        "supporting": "Fixture",
                        "visual": "Fixture",
                        "transition_goal": "Fixture",
                    }
                    for h in (img["headline"], "See details")
                ]
            save(self.root / f"{s}.json", report)
            visit(self.root, "accept", s, "test-only", inputs(self.root, s))
        self.review["fingerprint"] = review_form(self.root)["fingerprint"]
        with self.assertRaisesRegex(ValueError, "user approval"):
            build(self.root, self.review)
        self.review["user_decision"] = dict(
            review_form(self.root)["user_decision"],
            product_approved=True,
            offer_approved=True,
            record="exercise",
        )
        with self.assertRaisesRegex(ValueError, "customer insight"):
            build(self.root, self.review)
        for asset in self.review["assets"]:
            asset["voice_ids"] = ["VOC-test"]
        result = build(self.root, self.review)
        self.assertEqual(len(result["ads"][1]["asset"]["cards"]), 2)
        self.assertNotIn("TEST ORIGINAL", json.dumps(result))
        self.assertEqual(result["release"], "creative-development-only")
