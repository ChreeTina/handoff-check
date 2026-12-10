# Handoff Check

[English](README.md) · 简体中文 · v0.3 预览

换个 AI 接着做项目时，交接文档里写的「已经测过了」，有时就只是一句话。

我们拿一份真实的交接 ZIP 试过：30 个文件全都对得上，但找不到能确认浏览器导出完成的记录。后来在副本里改了一行交接文档，工具也指出了具体哪份文件变了。原包没动。

## 打包、检查

在仓库目录里运行，需要 Python 3.11 或更新版本。Windows 上可以用 `py -3` 替换 `python3`。

```sh
python3 handoff.py pack handoff.zip --file README.md
python3 handoff.py verify handoff.zip
```

```text
Files: 1/1 checksums match.
Evidence: not checked.
  No receiver-supplied evidence policy.
```

README 的校验和对得上。这次没检查测试记录。[这个例子](docs/workflow.zh-CN.md)演示了接手方要求测试日志时，两种包会分别查出什么。

给自己的项目打包时，用 `--root` 指定项目目录，重复写 `--file` 或传入一份[文件清单](docs/reference.zh-CN.md#用文件清单打包)。如果 ZIP 已存在，换个名字。

把工作交给 AI 时，可以给它[这段任务说明](docs/agent-task.md)。原来的 ZIP / Git 检查命令仍然可用，见[参数和文件格式](docs/reference.zh-CN.md)。

[MIT](LICENSE)
