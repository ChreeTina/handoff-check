import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

CLI = Path(__file__).resolve().parent / "handoff.py"


class PackCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root / "handoff.zip"
        (self.root / "notes.md").write_text("Build still needs review.", encoding="utf-8")
        (self.root / "tests.txt").write_text("Tests ran successfully.", encoding="utf-8")
        (self.root / ".env").write_text("not selected", encoding="utf-8")
        self.policy = self.root / "policy.json"
        self.policy.write_text(json.dumps({"version": 1, "required": {"tests": "unit"}}))

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)],
                              capture_output=True, text=True)

    def pack(self, *args):
        return self.run_cli("pack", self.archive, "--root", self.root, *args)

    def verify(self, *args):
        run = self.run_cli("verify", self.archive, "--json", *args)
        return run.returncode, json.loads(run.stdout)

    def test_only_selected_files(self):
        self.assertEqual(self.pack("--file", "notes.md").returncode, 0)
        with ZipFile(self.archive) as z:
            self.assertEqual(set(z.namelist()), {"notes.md", "SHA256SUMS.txt"})
        code, report = self.verify()
        self.assertEqual(code, 0)
        self.assertEqual(report["integrity"]["matched"], 1)
        self.assertEqual(report["evidence"]["status"], "not_assessed")
        code, report = self.verify("--policy", self.policy)
        self.assertEqual(code, 1)
        self.assertEqual(report["evidence"]["status"], "hold")

    def test_receiver_policy_matches_explicit_evidence(self):
        run = self.pack("--file", "tests.txt", "--file", "notes.md",
                        "--evidence", "tests", "unit", "pass", "tests.txt", "--jobs-finished")
        self.assertEqual(run.returncode, 0, run.stderr)
        code, report = self.verify("--policy", self.policy)
        self.assertEqual(code, 0)
        self.assertEqual(report["evidence"]["status"], "declared_evidence_matched")
        self.assertFalse(report["evidence"]["release_approved"])

    def test_unknown_jobs_hold_even_with_a_result(self):
        self.assertEqual(self.pack("--file", "tests.txt", "--evidence", "tests",
                                   "unit", "pass", "tests.txt").returncode, 0)
        self.assertEqual(self.verify("--policy", self.policy)[0], 1)

    def test_reported_failure_stays_failure(self):
        self.assertEqual(self.pack("--file", "tests.txt", "--evidence", "tests",
                                   "unit", "fail", "tests.txt", "--jobs-finished").returncode, 0)
        self.assertIn("tests: no declared pass", self.verify("--policy", self.policy)[1]["evidence"]["issues"])

    def test_unselected_result_is_rejected(self):
        self.assertEqual(self.pack("--file", "notes.md", "--evidence", "tests", "unit",
                                   "pass", "tests.txt").returncode, 2)
        self.assertFalse(self.archive.exists())

    def test_reservations_and_no_directories(self):
        (self.root / "sub").mkdir()
        for name in (".env", "sub", "SHA256SUMS.txt", "receipts.json", "missing"):
            with self.subTest(name=name):
                self.assertEqual(self.pack("--file", name).returncode, 2)
                self.assertFalse(self.archive.exists())

    def test_non_ascii_and_spaces(self):
        name = "测试 report.txt"
        (self.root / name).write_text("结果", encoding="utf-8")
        self.assertEqual(self.pack("--file", name).returncode, 0)
        self.assertEqual(self.verify()[1]["integrity"]["matched"], 1)

    def test_no_overwrite(self):
        self.archive.write_bytes(b"already here")
        self.assertEqual(self.pack("--file", "notes.md").returncode, 2)
        self.assertEqual(self.archive.read_bytes(), b"already here")

    def test_human_output(self):
        self.assertEqual(self.pack("--file", "notes.md").returncode, 0)
        result = self.run_cli("verify", self.archive)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Files: 1/1 checksums match.", result.stdout)
        self.assertIn("Evidence: not checked.", result.stdout)
