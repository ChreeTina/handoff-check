# 把测试结果交给下一个 AI

[English](workflow.md)

在本仓库目录里运行。Windows 上用 `py -3` 替换 `python3`。如果 ZIP 已存在，换个名字。

## 先试一个没带测试记录的包

在接收方把下面的内容存成 `receiver.json`，放在 ZIP 外面。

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

文件没问题，但接手方要求的测试记录没有带上。这次检查的退出码是 `1`。

## 跑完测试，再打一个包

```sh
python3 -m unittest -v > test-output.txt 2>&1
```

先看测试的退出码（POSIX shell 用 `$?`，PowerShell 用 `$LASTEXITCODE`）。下面假设测试已通过，并且你确认没有任务还在跑。如果测试失败，把 `pass` 换成 `fail`；如果还有任务在跑或状态未知，去掉 `--jobs-finished`。

```sh
python3 handoff.py pack tested.zip --file README.md --file test-output.txt --evidence tests unit pass test-output.txt --jobs-finished
python3 handoff.py verify tested.zip --policy receiver.json
```

```text
Files: 3/3 checksums match.
Evidence: declared results match.
```

第三个文件是打包时生成的 `receipts.json`。这一步查的是包里的记录是否符合接手方的要求。想拿到自己的测试结果，可以在可信的工作区重跑测试。
