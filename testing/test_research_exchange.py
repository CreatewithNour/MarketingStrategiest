"""Use Repo 1's own validators and generator against isolated synthetic data."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from contracts import ROOT
from workflow import read

DATA = ROOT / "testing/fixtures/repo1"
AVAILABLE = importlib.util.find_spec("market_research") is not None
if AVAILABLE:
    from market_research.contracts import Batch, Target
    from market_research.exchange import annotate, answer, scope
    from market_research.models import Record, Request
    from market_research.store import digest, ingest, open_db, start
    from repo1 import normalize, receive, refresh


@unittest.skipUnless(
    AVAILABLE, "Install requirements-research.txt to test upstream exchange"
)
class Exchange(unittest.TestCase):
    def setUp(self):
        self.zip = DATA / "research-package.zip"
        self.c = read(DATA / "campaign.json")
        self.request = read(DATA / "request.json")
        self.first = read(DATA / "before.json")
        self.second = read(DATA / "after.json")

    def test_existing_product_archive_and_video_entry(self):
        receipt = receive(self.zip, None, None, True)
        r, refs = normalize(receipt, self.c)
        p = receipt["package"]
        key = next(iter(p["findings"]))
        self.assertEqual(refs["F-" + key], [p["findings"][key]["evidence_id"]])
        with ZipFile(self.zip) as archive:
            self.assertEqual(
                receipt["voice_bank"],
                json.loads(archive.read("voice-of-customer/voc-bank.json")),
            )
            self.assertEqual(
                receipt["manifest"], json.loads(archive.read("manifest.json"))
            )
        self.assertFalse(receipt["voice_bank"][0]["testimonial_authorized"])
        self.assertEqual(receipt["voice_bank"][0]["finding_id"], key)
        self.assertEqual(r["voice"][0]["rights"], "internal")
        self.assertEqual(r["voice"][0]["original"], p["findings"][key]["span"])
        self.assertEqual(r["evidence"][0]["kind"], "hypothesis")
        self.assertEqual(r["gaps"], p["gaps"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "check"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools/video.py"),
                    "assess",
                    "--repo1-package",
                    str(self.zip),
                    "--campaign",
                    str(DATA / "campaign.json"),
                    "--out",
                    str(out),
                ],
                check=True,
                capture_output=True,
            )
            self.assertEqual(read(out / "provenance.json")["repo1"], receipt)
            self.assertEqual(read(out / "research-preview.json"), r)

    def test_permission_identity_and_synthetic_isolation(self):
        with self.assertRaises(ValueError):
            receive(self.zip, None, None, False)
        with self.assertRaises(ValueError):
            receive(None, self.request, self.first, False)
        with ZipFile(self.zip) as f:
            raw = json.loads(f.read("research-package.v1.json"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "canonical.json"
            path.write_text(json.dumps(raw))
            self.assertEqual(receive(path, None, None, True)["package"], raw)
            for change in (
                {"audience": "private"},
                {"schema_version": "2.0"},
                {"package_id": "wrong"},
                {"synthetic": "true"},
            ):
                path.write_text(json.dumps(dict(raw, **change)))
                with self.assertRaises(ValueError):
                    receive(path, None, None, True)
            next(iter(raw["evidence"].values()))["rights"] = "internal"
            path.write_text(json.dumps(raw))
            with self.assertRaises(ValueError):
                receive(path, None, None, True)

    def test_targeted_roundtrip(self):
        initial = receive(None, self.request, self.first, True)
        follow = receive(None, self.request, self.second, True)
        self.assertEqual(
            follow["response"]["parent_version"], self.first["research_version"]
        )
        self.assertEqual(
            [x["question_id"] for x in refresh(initial)["questions"]],
            self.first["refresh_questions"],
        )
        self.assertIsNone(refresh(follow))
        with self.assertRaisesRegex(ValueError, "discovery"):
            normalize(initial, self.c)
        with self.assertRaises(ValueError):
            receive(None, dict(self.request, request_id="different"), self.first, True)
        with self.assertRaises(ValueError):
            receive(None, dict(self.request, budget_micro_usd=1), self.first, True)
        for key, val in (
            ("rights", "internal"),
            ("basis", "estimate"),
            ("age_days", -1),
            ("evidence_id", "a" * 64),
        ):
            damaged = deepcopy(self.first)
            damaged["answers"][0]["observations"][0][key] = val
            with self.assertRaises(ValueError):
                receive(None, self.request, damaged, True)

    def test_product_targeted_answer_and_child_revision(self):
        req = Request(
            max_records=20,
            project="synthetic-demo",
            product=self.c["brief"]["product"],
            market="US",
            language="en",
            synthetic=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "scope.json").write_text(scope(req).model_dump_json())
            (directory / "questions.json").write_text(
                json.dumps(
                    [
                        {
                            "domain": "customer",
                            "topic": "pain",
                            "question_id": "issue",
                            "max_age_days": 30,
                        }
                    ]
                )
            )
            generated = subprocess.check_output(
                [
                    sys.executable,
                    str(ROOT / "tools/repo1.py"),
                    "request",
                    "--scope",
                    str(directory / "scope.json"),
                    "--questions",
                    str(directory / "questions.json"),
                    "--request-id",
                    "issue-v1",
                    "--synthetic",
                ]
            )
            target = Target.model_validate_json(generated)
            engine = open_db(directory / "db", True)
            self.addCleanup(engine.dispose)
            run = start(engine, req)
            row = Record(
                text="Exercise: hard to carry.",
                source="exercise",
                category="review",
                relation="exact",
                locator="synthetic",
                synthetic=True,
                language="en",
                rights="redistributable",
            )
            ingest(engine, run, req, [row])
            eid = digest([req.project, row.model_dump(mode="json")])
            note = {
                "evidence_id": eid,
                "entity": "bag",
                "domain": "customer",
                "topic": "pain",
                "span": row.text,
                "summary": row.text,
                "observed_market": "US",
                "observed_on": date.today(),
                "verified_on": date.today(),
                "verification": "checked",
                "reliability": "supported",
                "relevance": "direct",
                "origin": "exercise",
                "basis": "reported",
                "rationale": "Synthetic exercise",
            }
            annotate(
                engine,
                run,
                req,
                Batch(
                    schema_version="observations.v1",
                    synthetic=True,
                    observations=[note],
                ),
            )

            def get(run):
                with engine.connect() as conn:
                    response = answer(conn, run, req, target).model_dump(mode="json")
                return receive(self.zip, json.loads(generated), response, True)

            initial = get(run)
            _, refs = normalize(initial, self.c)
            self.assertIn([eid], refs.values())
            previous = {"revision": 1, "knowledge": {"repo1": initial}}
            self.assertEqual(normalize(initial, self.c, previous)[0]["revision"], 1)
            child = get(start(engine, req, run))
            self.assertEqual(normalize(child, self.c, previous)[0]["revision"], 2)
            child["response"]["parent_version"] = "different"
            with self.assertRaisesRegex(ValueError, "revision"):
                normalize(child, self.c, previous)

    def test_native_target_to_private_video_revision(self):
        fold = ROOT / "examples/fold"
        c = read(fold / "campaign.json")
        supplement = read(fold / "research-package.v1.json")
        req = Request(
            project="fold-test",
            max_records=20,
            product=c["brief"]["product"],
            market=c["brief"]["market"],
            language=c["language"],
            synthetic=True,
        )
        ids = scope(req)
        target = Target(
            **ids.model_dump(),
            schema_version="targeted-request.v1",
            request_id="fold-pain",
            questions=[
                {
                    "domain": "customer",
                    "topic": "pain",
                    "question_id": "issue",
                    "max_age_days": 30,
                }
            ],
        )
        supplement["product_id"] = c["brief"]["product_id"] = "PR-" + ids.product_id
        text = "I lose my place when the spoon rolls onto the card."
        row = Record(
            text=text,
            source="simulation",
            category="review",
            relation="exact",
            locator="synthetic",
            synthetic=True,
            language=req.language,
            rights="redistributable",
        )
        eid = digest([req.project, row.model_dump(mode="json")])
        note = {
            "evidence_id": eid,
            "entity": "rail",
            "domain": "customer",
            "topic": "pain",
            "span": text,
            "summary": text,
            "observed_market": req.market,
            "observed_on": date.today(),
            "verified_on": date.today(),
            "verification": "checked",
            "reliability": "supported",
            "relevance": "direct",
            "origin": "exercise",
            "basis": "reported",
            "rationale": "Synthetic exercise",
        }
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            engine = open_db(directory / "db", True)
            self.addCleanup(engine.dispose)
            run = start(engine, req)
            ingest(engine, run, req, [row])
            annotate(
                engine,
                run,
                req,
                Batch(
                    schema_version="observations.v1",
                    synthetic=True,
                    observations=[note],
                ),
            )

            def call(name, run, previous=None):
                with engine.connect() as conn:
                    response = answer(conn, run, req, target).model_dump(mode="json")
                oid = response["answers"][0]["observations"][0]["observation_id"]
                finding = "F-" + oid
                plan = json.loads(
                    (fold / "video-plan.v2.json").read_text().replace("F-cook", finding)
                )
                plan["project_id"] = ids.project_id
                plan["strategy"]["customer-personas"][0]["voice"] = ["VOC-" + oid]
                if name == "override":
                    plan["source_ids"][finding] = ["fake"]
                if name == "reuse":
                    plan["ads"][0]["copy"]["primary"] = text
                cmd = [
                    sys.executable,
                    str(ROOT / "tools/video.py"),
                    "draft",
                    "--out",
                    str(directory / name),
                ]
                for key, value in (
                    ("target-request", target.model_dump(mode="json")),
                    ("target-response", response),
                    ("campaign", c),
                    ("research", supplement),
                    ("plan", plan),
                ):
                    path = directory / (key + ".json")
                    path.write_text(json.dumps(value))
                    cmd.extend(["--" + key, str(path)])
                if previous:
                    cmd.extend(["--previous", str(previous)])
                proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
                if name in ("override", "reuse"):
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn(
                        "restricted" if name == "reuse" else "provenance", proc.stderr
                    )
                    return
                self.assertEqual(proc.returncode, 0, proc.stderr)
                path = directory / name / "master-marketing-strategy.json"
                master = read(path)
                self.assertEqual(master["source_ids"][finding], [eid])
                self.assertEqual(master["knowledge"]["repo1"]["response"], response)
                self.assertIn(
                    "Simulation only",
                    master["views"]["quality-control-report"]["blocks"],
                )
                self.assertNotIn(text, str(master["views"]["creative-briefs"]))
                self.assertIn(
                    finding,
                    master["views"]["framework-selection"]["C1"][
                        "behavioral_reasoning"
                    ]["customer_evidence"],
                )
                return path

            first = call("first", run)
            call("reuse", run)
            call("override", run)
            second = call("second", start(engine, req, run), first)
            self.assertEqual(read(second)["revision"], 2)
            self.assertEqual(read(second)["knowledge"]["version"], 2)
            self.assertNotEqual(read(second)["fingerprint"], read(first)["fingerprint"])
