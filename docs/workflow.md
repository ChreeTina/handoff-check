# Pass a test log to the next agent

[简体中文](workflow.zh-CN.md)

Here is a workflow you can run in this repo. Substitute your own project and test command when you use it elsewhere.

1. Run `python3 -m unittest -v > test-output.txt 2>&1`. Check its exit code before recording a result.
2. If it passed and no jobs are pending, make a ZIP:

   ```sh
   python3 handoff.py pack tested.zip --file README.md --file test-output.txt --evidence tests unit pass test-output.txt --jobs-finished
   ```

   If it failed, use `fail` instead of `pass`. If you don't know whether jobs are still running, omit `--jobs-finished`. Pack copies files and writes records; it doesn't run tests.

3. On the receiving side, save this as `receiver.json`, **outside the ZIP**. The receiver chooses which checks to require.

   ```json
   {"version": 1, "required": {"tests": "unit"}}
   ```

   ```sh
   python3 handoff.py verify tested.zip --policy receiver.json
   ```

   A matching result looks like this:

   ```text
   Files: 3/3 checksums match.
   Evidence: declared results match.
   ```

The third file is the generated `receipts.json`. A ZIP containing only the README still passes the file check, but the same policy reports `hold` with `tests: no receipt`. Open the test log for details or rerun the tests if you need a result from your own machine.
