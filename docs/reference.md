# ZIP and Git reference

[Back to README](../README.md) · [简体中文](reference.zh-CN.md)

## Pack from a file list

```sh
python3 handoff.py pack handoff.zip --root ./my-project --file README.md --files-from ./my-project/files.txt
```

The list path is relative to your working directory; each entry is relative to `--root`. Use one path per line in UTF-8 (a BOM and CRLF are allowed). Blank lines are ignored. Write paths with `/` and without quotes, even if they contain spaces. You can repeat either option; duplicates, including case-insensitive matches, are errors. All lists combined are limited to 1 MiB. A list isn't included unless you select it as a file.

## Check a ZIP

No extraction, Git checkout, or network is needed for ZIP mode:

```sh
python3 resume-check/scripts/check.py --archive handoff.zip
python3 resume-check/scripts/check.py --archive handoff.zip --policy trusted-policy.json
```

The ZIP must contain one SHA256SUMS.txt at the root or under one wrapper
directory. Entries are standard SHA-256 checksum lines with member paths
relative to the manifest. The manifest must cover every file except itself.
Nested archives are checked as bytes, not recursively opened.

- integrity reports missing, modified and unlisted files. Optionally supply
  --expected-archive-sha256 from an independent receiver record. A matching
  embedded manifest alone cannot authenticate the archive.
- evidence is not_assessed without a policy. With an independent policy,
  a ZIP that matches all hashes but has no receipts returns evidence hold.
  
Exit 0 means requested mechanical checks matched (integrity only if no
policy); 1 means hold; 2 means invalid or unsupported input. The archive
reader rejects ambiguous manifests, duplicate or unsafe names, links and
encrypted entries. Limits: 10,000 entries, 512 MiB of declared uncompressed
data, 1 MiB per metadata file.

## Check a Git checkout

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

A match means the files and records line up. To see whether a test actually ran, open the result file or run the test again.

[MIT License](../LICENSE)

The new ZIP command accepts `--json` for automation. Use the ZIP workflow for archives written with `handoff.py pack`; the legacy Git mode expects a separately prepared receipt with the Git commit.
