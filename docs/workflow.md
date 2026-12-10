# Pass a test log to the next agent

[简体中文](workflow.zh-CN.md)

Run these from this repo. On Windows, use `py -3` instead of `python3`. If a ZIP already exists, pick a new name.

## Start with a ZIP that has no test log

On the receiving side, save this as `receiver.json`. Keep it outside the ZIP.

```json
{"version": 1, "required": {"tests": "unit"}}
```

```sh
python3 handoff.py pack no-tests.zip --file README.md
python3 handoff.py verify no-tests.zip --policy receiver.json
```

```text
Files: 1/1 checksums match.
Evidence: hold.
  No checksummed receipts.json; required gates cannot be assessed.
  tests: no receipt
```

The file is intact. The receiver asked for a test record and didn't get one. The check exits with code `1`.

## Run the tests and send a new ZIP

```sh
python3 -m unittest -v > test-output.txt 2>&1
```

Check the exit code before packing (`$?` in a POSIX shell, `$LASTEXITCODE` in PowerShell). The command below assumes the tests passed and you checked that no jobs are still running. Use `fail` if the tests failed, and omit `--jobs-finished` if jobs are pending or their status is unknown.

```sh
python3 handoff.py pack tested.zip --file README.md --file test-output.txt --evidence tests unit pass test-output.txt --jobs-finished
python3 handoff.py verify tested.zip --policy receiver.json
```

```text
Files: 3/3 checksums match.
Evidence: declared results match.
```

The third file is the generated `receipts.json`. This checks the record against the receiver's policy. If you need your own test result, rerun the tests in a trusted checkout.
