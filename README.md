# Handoff Check

English · [简体中文](README.zh-CN.md) · v0.3 preview

When another coding agent picks up a project, “tests passed” sometimes turns out to be a line in the handoff notes.

We tried this on a real handoff ZIP. All 30 files matched their checksums, but the package had no record to back up a browser export. We changed one line of the notes in a copy, and the checker named the file that had changed.

## Pack and check

Run this from the downloaded repo with Python 3.11 or later. On Windows, use `py -3` instead of `python3`.

```sh
python3 handoff.py pack handoff.zip --root ./my-project --file README.md
python3 handoff.py verify handoff.zip
```

Replace `my-project` with your project directory. Repeat `--file` for each file to include. The pack command writes the checksum list; the check command tells the person receiving the ZIP which files don't match.

Want to include test results? The [worked example](docs/workflow.md) uses an actual test log and a separately saved list of what the receiver expects.

There's an [agent task prompt](docs/agent-task.md) you can paste into a coding session. The [reference](docs/reference.md) covers the ZIP format and existing Git-checkout command.

[MIT](LICENSE)
