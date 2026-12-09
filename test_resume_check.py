import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parent / "resume-check/scripts/check.py"


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("-c", "user.email=test@example.invalid", "-c", "user.name=Test",
                 "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "baseline")
        self.bundle = root / "evidence"
        self.bundle.mkdir()
        self.policy = root / "policy.json"
        self.policy.write_text('{"version":1,"required":{"browser-export":"live"}}')
        self.artifact = self.bundle / "output.log"
        self.artifact.write_bytes(b"synthetic test data; not a real browser run")
        self.entry = {"kind":"live", "result":"pass", "file":"output.log",
                      "sha256":hashlib.sha256(self.artifact.read_bytes()).hexdigest()}
        self.receipts = {"version":1, "commit":self.git("rev-parse","HEAD").strip(),
                         "pending_jobs":[], "checks":{"browser-export":self.entry}}

    def git(self, *args):
        return subprocess.check_output(["git","-C",str(self.repo),*args], text=True)

    def run_check(self, expected, includes):
        (self.bundle / "receipts.json").write_text(json.dumps(self.receipts))
        result = subprocess.run([sys.executable, str(CLI), "--repo", str(self.repo),
            "--bundle", str(self.bundle), "--policy", str(self.policy)], text=True,
            capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertIn(includes, result.stdout)

    def test_matching(self):
        self.run_check(0, "checks_matched")

    def test_fixture_is_not_live(self):
        self.entry["kind"] = "fixture"
        self.run_check(1, "expected live evidence")

    def test_changed_bytes(self):
        self.artifact.write_text("changed")
        self.run_check(1, "SHA-256 mismatch")

    def test_stale_commit(self):
        self.receipts["commit"] = "0" * 40
        self.run_check(1, "differs from checkout HEAD")

    def test_dirty_checkout(self):
        (self.repo / "dirty.txt").touch()
        self.run_check(1, "untracked changes")

    def test_pending_or_unknown_jobs(self):
        for value in (["job-1"], None):
            with self.subTest(value=value):
                self.receipts["pending_jobs"] = value
                self.run_check(1, "pending jobs")

    def test_traversal(self):
        self.entry["file"] = "../policy.json"
        self.run_check(1, "inside the bundle")

    def test_missing_required_receipt(self):
        self.receipts["checks"].clear()
        self.run_check(1, "missing receipt")

    def test_missing_artifact(self):
        self.artifact.unlink()
        self.run_check(1, "file missing")

    def test_duplicate_keys(self):
        self.policy.write_text('{"version":1,"required":{"a":"live","a":"fixture"}}')
        self.run_check(2, "duplicate JSON key")
