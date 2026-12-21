"""Integration with an external, unmodified checkout. REPO3 must point to the verified revision."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import test_video
from contracts import ROOT
from production import execute, request_for, validate_native, verify
from style_library import VERIFIED, discover, recommend
from video import compile_plan, write
from workflow import read

FOLD = ROOT / "examples/fold"


@unittest.skipUnless(
    os.environ.get("REPO3"), "Set REPO3 to the approved read-only checkout"
)
class NativeProduction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["REPO3"])
        cls.lib = discover(cls.root)
        if cls.lib.get("issue"):
            raise ValueError(cls.lib["issue"])

    def setUp(self):
        self.p = read(FOLD / "treatments.json")
        self.r = read(FOLD / "research-package.v1.json")
        self.c = read(FOLD / "campaign.json")
        self.ad = self.p["ads"][1]
        self.settings = self.ad["style"]
        self.option = self.settings["candidates"][0]

    def draft(self):
        return compile_plan(self.r, self.c, self.p, self.lib)

    def match(self):
        return recommend(self.lib, self.ad, self.c["brief"])

    def test_catalog(self):
        self.assertEqual(self.lib["revision"], VERIFIED)
        catalog = self.lib["catalog"]
        self.assertEqual(
            [len(catalog[k]) for k in ("visual_styles", "ad_formats", "audio_routes")],
            [12, 11, 5],
        )
        self.assertNotIn("yapper", json.dumps(catalog).lower())

    def test_cli_examples_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            cmd = [
                sys.executable,
                "-B",
                str(ROOT / "tools/video.py"),
                "rehearse",
                "--library",
                str(self.root),
                "--plan",
                str(FOLD / "treatments.json"),
                "--research",
                str(FOLD / "research-package.v1.json"),
                "--campaign",
                str(FOLD / "campaign.json"),
                "--out",
                str(out),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertFalse((out / "handoff").exists())
            for n, ad in enumerate(self.p["ads"], 1):
                folder = out / "simulation" / f"ad-{n}"
                req = read(folder / "request.json")
                example = "single.json" if n == 1 else "mixed.json"
                self.assertEqual(req, read(FOLD / "requests" / example))
                resp = read(folder / "package.json")
                verify(req, resp, self.lib)
                brief = resp["approved_brief"]
                script = ad["script"]
                self.assertEqual(brief["product"], self.c["brief"])
                self.assertEqual(brief["product_url"], self.c["product_url"])
                self.assertEqual(brief["external_copy"], ad["copy"])
                self.assertEqual(brief["claims"][0]["text"], ad["claims"][0]["wording"])
                self.assertEqual(brief["script"][2]["claim_ids"], ["claim-1"])
                self.assertEqual(brief["offer"], self.c["approved_offer"]["terms"])
                self.assertEqual(brief["cta"], script["cta"])
                self.assertEqual(
                    [cue["text"] for cue in brief["script"]],
                    [s[k] for s in script["scenes"] for k in ("spoken", "on_screen")],
                )
                self.assertEqual(
                    [s["end_ms"] for s in resp["shots"]], [3000, 10000, 15000]
                )
                self.assertEqual(
                    [s["treatment"]["format"] for s in resp["shots"]],
                    ["product-demo"] * 3 if n == 1 else ["ugc", "product-demo", "ugc"],
                )
                self.assertTrue(
                    all(
                        s["assets"][0]["ref"] == "synthetic/fold/rail"
                        for s in resp["shots"]
                    )
                )
                if n == 2:
                    self.assertTrue(all(s["edit"]["anchor"] for s in resp["shots"][1:]))

    def test_approval_and_quote_preservation(self):
        # Reuse the synthetic live-branch exercise, never approve a real campaign.
        t = test_video.Video()
        t.setUp()
        review = t.exercise()
        t.p["ads"] = self.p["ads"]
        t.p["budget"] = 160
        t.lib = self.lib
        t.r["voice"][0].update(rights="quote")
        next(f for f in t.r["evidence"] if f["id"] == "F-cook")["relationship"] = (
            "exact"
        )
        ad = t.p["ads"][0]
        ad["script"]["scenes"][0]["on_screen"] = t.r["voice"][0]["original"]
        ad["quotes"] = ["VOC-test"]
        draft = t.draft()
        with self.assertRaisesRegex(ValueError, "review required"):
            request_for(draft, "C1", self.lib)
        with self.assertRaisesRegex(ValueError, "stale"):
            t.draft(review)
        review["fingerprint"] = review["user_decision"]["fingerprint"] = draft[
            "fingerprint"
        ]
        review["judgments"]["C2"] = deepcopy(review["judgments"]["C1"])
        approved = t.draft(review)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "delivery"
            write(approved, dest, self.lib, self.root)
            pkg = read(dest / "handoff/ad-1/package.json")
            self.assertEqual(
                pkg["approved_brief"]["script"][1]["text"], t.r["voice"][0]["original"]
            )
            self.assertNotIn("verified_cost_record", str(pkg))
            self.assertNotIn("research", pkg["approved_brief"])
        self.option["rationale"] = "Changed"
        with self.assertRaisesRegex(ValueError, "stale"):
            t.draft(review)

    def test_modes(self):
        self.settings.update(authorized=False, mode="recommend")
        self.assertIsNone(self.match()["selected"])
        self.settings.update(authorized=True, choice=self.option["id"])
        self.assertEqual(self.match()["selected"], self.option)
        self.settings.update(mode="manual", choice="absent")
        self.assertIsNone(self.match()["selected"])
        self.settings.update(choice=self.option["id"])
        self.assertEqual(self.match()["selected"], self.option)
        self.settings.update(mode="automatic", choice=None)
        self.assertEqual(self.match()["selected"], self.option)

    def test_incompatible(self):
        self.option["default"]["format"] = "podcast-solo"
        self.assertIn("incompatible_treatment", self.match()["rejected"].values())
        self.option["default"]["format"] = "yapper"
        self.assertIsNone(self.match()["selected"])

    def test_transition_and_purpose(self):
        self.option["mixed_purpose"] = None
        self.assertIsNone(self.match()["selected"])
        self.option["mixed_purpose"] = "Show fit"
        self.option["changes"].pop()
        self.assertIsNone(self.match()["selected"])

    def test_asset_rights_and_continuity(self):
        asset = self.settings["assets"][0]
        asset["rights"] = "pending"
        self.assertIsNone(self.match()["selected"])
        asset["rights"] = "approved"
        self.settings["assets"].append(dict(asset, id="new", version="2"))
        self.ad["script"]["scenes"][1]["beat"]["asset_ids"] = ["new"]
        self.assertIn("reference_change", self.match()["rejected"].values())

    def test_missing_assets_and_blocking_responses(self):
        request = request_for(self.draft(), "C2", self.lib)
        request["assets"] = []
        with self.assertRaisesRegex(ValueError, "missing_asset"):
            execute(self.root, self.lib, request)
        self.settings["assets"] = []
        self.assertIsNone(self.match()["selected"])

    def test_versions(self):
        request = request_for(self.draft(), "C1", self.lib)
        with self.assertRaisesRegex(ValueError, "schema version"):
            validate_native(self.lib, "request", dict(request, version="2.0"))
        self.settings["catalog_version"] = "2.0.0"
        self.assertIsNone(self.match()["selected"])
        self.settings["catalog_version"] = "1.0.0"
        self.settings["revision"] = "stale"
        self.assertIsNone(self.match()["selected"])

    def test_response_tampering(self):
        req = request_for(self.draft(), "C2", self.lib)
        out = execute(self.root, self.lib, req)
        for change in (
            lambda p: p.update(version="2.0"),
            lambda p: p.update(status="needs_input"),
            lambda p: p["quality"][0].update(blocking=True),
            lambda p: p["approved_brief"].update(offer="Changed"),
            lambda p: p["shots"][1]["audio"]["cues"][0].update(text="Changed"),
            lambda p: p["shots"][1].update(start_ms=77),
            lambda p: p["shots"][1]["edit"].update(anchor=None),
        ):
            copy = deepcopy(out)
            change(copy)
            with self.assertRaises(ValueError):
                verify(req, copy, self.lib)

    def test_audio_timing(self):
        shot = self.ad["script"]["scenes"][0]
        shot["beat"]["window"] = {"start_ms": 0, "end_ms": 3500}
        self.assertIsNone(self.match()["selected"])
        shot["beat"]["window"]["end_ms"] = 100
        req = request_for(self.draft(), "C2", self.lib)
        with self.assertRaisesRegex(ValueError, "audio_timing_review"):
            execute(self.root, self.lib, req)

    def test_strategy_and_preflight(self):
        self.option["target"]["awareness"] = "most"
        self.assertIn(
            "reassess awareness",
            self.draft()["views"]["creative-style-recommendations"]["C2"][
                "rejected"
            ].values(),
        )
        self.option["target"]["awareness"] = "problem"
        self.option["target"]["seconds"] = 5
        self.assertIn("reassess seconds", self.match()["rejected"].values())
        self.option["target"]["seconds"] = 15
        preflight = {k: self.ad[k] for k in ("concept", "style")}
        self.assertEqual(
            recommend(self.lib, preflight, self.c["brief"])["selected"], self.option
        )

    def test_song_requires_asset_and_window(self):
        self.option["default"]["audio"] = "song-master"
        self.option["changes"][-1]["treatment"]["audio"] = "song-master"
        self.assertIsNone(self.match()["selected"])
        self.settings["assets"].append(
            {
                "id": "master",
                "role": "song",
                "ref": "exercise/audio",
                "version": "1",
                "rights": "approved",
            }
        )
        for scene in self.ad["script"]["scenes"][::2]:
            scene["beat"]["asset_ids"].append("master")
            scene["beat"]["channel"] = "lyric"
        self.assertIn("missing_song_window", self.match()["rejected"].values())

    def test_simulation_cannot_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "draft"
            write(self.draft(), out, self.lib, self.root)
            self.assertFalse((out / "handoff").exists())
            self.assertFalse((out / "simulation").exists())
