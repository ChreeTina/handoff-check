"""Build and verify a synthetic handoff ZIP without Git."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

CHECK = Path(__file__).resolve().parent / "resume-check/scripts/check.py"

with TemporaryDirectory() as folder:
    root = Path(folder)
    archive = root / "handoff.zip"
    policy = root / "trusted-policy.json"
    handoff = b"# Demo handoff\nThe notes claim that the browser export worked.\n"
    with ZipFile(archive, "w") as bundle:
        bundle.writestr("HANDOFF.md", handoff)
        bundle.writestr(
            "SHA256SUMS.txt",
            f"{hashlib.sha256(handoff).hexdigest()}  HANDOFF.md\n",
        )
    policy.write_text(
        json.dumps({"version": 1, "required": {"browser-export": "live"}}),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, str(CHECK), "--archive", str(archive), "--policy", str(policy)],
        capture_output=True, text=True, check=False,
    )
    print(result.stdout, end="")
    if result.returncode != 1:
        raise SystemExit(f"Expected a hold (1), got {result.returncode}: {result.stderr}")
