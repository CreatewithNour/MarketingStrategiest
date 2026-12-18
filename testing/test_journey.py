"""Rehearse a separate creative refresh without overwriting the original fixture."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from contracts import save
from handoff import build, render, review_form
from rehearse_agency import EXAMPLE, prepare
from workflow import check, inputs, read, visit


class Journey(unittest.TestCase):
    def test_openings_and_payoffs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            prepare(root)
            packet = inputs(root, "12")
            out = read(root / "12.json")
            data = read(EXAMPLE / "openings.json")
            self.assertEqual(len({h["copy"] for h in data["hooks"]}), 5)
            out["hooks"] = data["hooks"] + out["hooks"][1:]
            scenes = out["videos"][0]["scenes"]
            scenes[0]["psychology"] = data["psychology"][0]
            with self.assertRaisesRegex(ValueError, "incomplete scene"):
                check("12", packet, out)
            for scene, intent in zip(scenes, data["psychology"], strict=True):
                scene["psychology"] = intent
            for bad in [None, 1, 5]:
                scenes[1]["psychology"]["payoff_scene"] = bad
                with self.assertRaisesRegex(ValueError, "payoff"):
                    check("12", packet, out)
            scenes[1]["psychology"]["payoff_scene"] = 3
            save(root / "12.json", out)
            visit(root, "accept", "12", "simulation-only")
            review = read(EXAMPLE / "review.json")
            review["fingerprint"] = review_form(root)["fingerprint"]
            package = build(root, review)
            self.assertEqual(
                package["ads"][0]["asset"]["scenes"][0]["psychology"],
                data["psychology"][0],
            )
            self.assertIn("Resolve in scene 3", render(package))
            self.assertNotIn("H-option2", render(package))
