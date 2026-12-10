# Handoff Check

English · [简体中文](README.zh-CN.md) · v0.3 preview

When another coding agent picks up a project, “tests passed” sometimes turns out to be a line in the handoff notes.

We tried this on a real handoff ZIP. All 30 files matched their checksums, but the package had no record to back up a browser export. We changed one line of the notes in a copy, and the checker named the file that had changed.

## Pack and check

From this repo, using Python 3.11 or later (on Windows, use `py -3` instead of `python3`):

```sh
python3 handoff.py pack handoff.zip --file README.md
python3 handoff.py verify handoff.zip
```

```text
Files: 1/1 checksums match.
Evidence: not checked.
  No receiver-supplied evidence policy.
```

The README matches its checksum. No test records were checked. To see what happens when the next agent asks for a test log, follow the [worked example](docs/workflow.md).

For your own project, add `--root ./my-project` with the actual project path. Repeat `--file` or use a [file list](docs/reference.md#pack-from-a-file-list). Pick a new ZIP name if one already exists.

There's an [agent task prompt](docs/agent-task.md) you can paste into a coding session. The [reference](docs/reference.md) covers the ZIP format and existing Git-checkout command.

[MIT](LICENSE)
