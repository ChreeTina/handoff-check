# Resume Check · v0.2 technical preview

English · [简体中文](README.zh-CN.md)

**A handoff can say “tests passed” and still carry yesterday's build.**
Resume Check is an Agent Skill plus a local Python CLI. It checks evidence before the next agent acts. It does not write a handoff, replay logs, watch sessions, or upload anything.

### Try it in 30 seconds

Requires Python 3.11+. The ZIP demo needs no third-party dependencies, network, or Git.

```sh
python3 demo_archive.py
```

The demo builds its own ZIP. Its files match their checksums, but the gate
still returns **hold** because it lacks structured evidence for the required
live browser export. This is the distinction Resume Check is designed to make.

### Check a Git checkout and evidence directory

This mode also requires Git. Use the checked-out repo, an already unpacked evidence directory outside the repo, and a policy from the receiver. On Windows use `py -3` instead of `python3` if needed.

```sh
python3 resume-check/scripts/check.py --repo /path/to/project --bundle /path/to/evidence --policy /path/to/trusted-policy.json
python3 demo.py
python3 -m unittest -v
```

Policy: `{"version":1,"required":{"browser-export":"live"}}`.
Accepted kinds: `live`, `fixture`, `unit`. The receiving team defines the meaning of each gate.

The bundle's `receipts.json` has `version: 1`, `commit` (full Git HEAD), `pending_jobs` (an array, empty if none are reported), and `checks` (gate name to object). Each gate object has `kind`, `result`, `file` (relative to the bundle), and `sha256` (lowercase hex for the exact file). The passing result must be `pass`. See `test_resume_check.py` for a complete generated example.

Exit codes: 0 = checks matched, 1 = hold, 2 = invalid input. Output is JSON.

Hashes detect drift against a supplied receipt, not who made it. This CLI checks declared evidence type and reported jobs; it cannot prove a site was visited, verify a claimed job state, or catch a malicious sender who replaces both an artifact and its digest. It does not inspect ignored working-tree files or promise reproducibility. Use stable directories you control, and never use a receipt alone to authorize a release.

## Related projects

- [agent-handoff](https://github.com/jensvanbellen/agent-handoff): cross-agent summaries and resumption.
- [agents-handoff](https://github.com/Ryujin-Labs/agents-handoff): structured handoffs, Git metadata, and credential checks.
- [aga-verify-agent](https://github.com/agakadela/aga-verify-agent): review of completion claims and evidence.
- [review-evidence-publisher](https://github.com/nick-cobra/review-evidence-publisher) and [AgentReceipt](https://github.com/ametel01/agentreceipt): evidence transport or evidence records and validation.

Resume Check focuses on the receiver: supply acceptance rules separately, then check files and declared evidence offline.

## v0.2: check a legacy ZIP directly

No extraction, Git checkout, or network is needed for ZIP mode:

    python3 resume-check/scripts/check.py --archive handoff.zip
    python3 resume-check/scripts/check.py --archive handoff.zip --policy trusted-policy.json

The ZIP must contain one SHA256SUMS.txt at the root or under one wrapper
directory. Entries are standard SHA-256 checksum lines with member paths
relative to the manifest. The manifest must cover every file except itself.
Nested archives are checked as bytes, not recursively opened.

- integrity reports missing, modified and unlisted files. Optionally supply
  --expected-archive-sha256 from an independent receiver record. A matching
  embedded manifest alone cannot authenticate the archive.
- evidence is not_assessed without a policy. With an independent policy,
  a ZIP that matches all hashes but has no receipts returns evidence hold.
  Matching declared evidence does not verify a checkout, prove a test ran
  or approve release.

Exit 0 means requested mechanical checks matched (integrity only if no
policy); 1 means hold; 2 means invalid or unsupported input. The archive
reader rejects ambiguous manifests, duplicate or unsafe names, links and
encrypted entries. Limits: 10,000 entries, 512 MiB of declared uncompressed
data, 1 MiB per metadata file. It does not parse prose as proof.

Run python3 -m unittest -v for the synthetic regression suite.

[MIT License](LICENSE)
