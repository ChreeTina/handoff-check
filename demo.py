"""Generate a synthetic handoff and run Resume Check against it."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

CHECK = Path(__file__).resolve().parent / "resume-check/scripts/check.py"
with TemporaryDirectory() as folder:
    root = Path(folder)
    repo, bundle, policy = root / "repo", root / "evidence", root / "policy.json"
    repo.mkdir()
    bundle.mkdir()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
    git("init", "-q")
    git("-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "demo")
    policy.write_text(json.dumps({"version": 1, "required": {"browser-export": "live"}}))
    artifact = bundle / "browser-output.txt"
    artifact.write_bytes(b"This is a synthetic fixture, not a real browser export.")
    (bundle / "receipts.json").write_text(json.dumps({
        "version": 1, "commit": git("rev-parse", "HEAD"), "pending_jobs": [],
        "checks": {"browser-export": {"kind": "fixture", "result": "pass",
        "file": artifact.name, "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()}}
    }))
    run = subprocess.run([sys.executable, str(CHECK), "--repo", str(repo),
                         "--bundle", str(bundle), "--policy", str(policy)],
                         text=True, capture_output=True, check=False)
    print(run.stdout.strip())
    assert run.returncode == 1
    assert "expected live evidence" in run.stdout
