# Handoff Check

[English](README.md) · 简体中文 · v0.3 预览

换个 AI 接着做项目时，交接文档里写的「已经测过了」，有时就只是一句话。

我们拿一份真实的交接 ZIP 试过：30 个文件全都对得上，但找不到能确认浏览器导出完成的记录。后来在副本里改了一行交接文档，工具也指出了具体哪份文件变了。原包没动。

## 打包、检查

在这个仓库目录里跑。需要 Python 3.11+，不用装第三方包。Windows 上可以用 `py -3` 替换 `python3`。

```sh
python3 handoff.py pack handoff.zip --root ./my-project --file README.md
python3 handoff.py verify handoff.zip
```

`my-project` 换成你的项目目录；想多带一个文件，就多加一个 `--file`。打包时会自动写好校验清单，不会把整个项目塞进去。对方拿到 ZIP 后，跑第二条就能看到哪些文件对不上。

还想检查测试结果有没有带来？照着[这个例子](docs/workflow.zh-CN.md)把实际跑出的测试日志附进去，再用接手方自己保存的检查要求验一次。

把工作交给 AI 时，可以给它[这段任务说明](docs/agent-task.md)。原来的 ZIP / Git 检查命令仍然可用，见[参数和文件格式](docs/reference.zh-CN.md)。

[MIT](LICENSE)
