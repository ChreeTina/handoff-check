# 把测试结果交给下一个 AI

[English](workflow.md)

下面用本仓库跑一遍。换成自己的项目时，把测试命令和文件换成你的。

1. 跑 `python3 -m unittest -v > test-output.txt 2>&1`，先看退出码，再记录测试结果。
2. 如果测试通过，且没有任务还在跑：

   ```sh
   python3 handoff.py pack tested.zip --file README.md --file test-output.txt --evidence tests unit pass test-output.txt --jobs-finished
   ```

   测试失败就填 `fail`。不清楚后台任务状态，就别加 `--jobs-finished`。打包命令只收文件和记录，不替你跑测试。

3. 接手的人自己决定要查什么。比如把下面的内容另存为 `receiver.json`，放在 ZIP 外面：

   ```json
   {"version": 1, "required": {"tests": "unit"}}
   ```

   ```sh
   python3 handoff.py verify tested.zip --policy receiver.json
   ```

   预期输出：

   ```text
   Files: 3/3 checksums match.
   Evidence: declared results match.
   ```

第三个文件是工具生成的 `receipts.json`。如果只打包 README，再用同一份要求来检查，就会看到 `tests: no receipt`，即使文件本身完好。想看测试细节就打开附带的日志；想要自己机器上的结果就重跑测试。
