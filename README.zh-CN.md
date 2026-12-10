# Handoff Check

[English](README.md)

写代码写到一半换另一个 AI 接手时，把需要交接的文件挑出来打成 ZIP；接手的 AI 用同一个脚本核对收到的包，确认文件没缺没乱。不用装第三方依赖。

## 试一下

刚克隆或下载完仓库的话，在当前目录直接跑这两行就能看到效果：

```bash
python3 handoff.py pack handoff.zip --file README.md
python3 handoff.py verify handoff.zip
```

要求 Python 3.11 及以上版本。如果你在用 Windows，把命令里的 `python3` 换成 `py -3` 就行。

## 用在自己的项目里

通过 `--root` 指定你的项目目录，要带走哪些文件就多写几个 `--file`：

```bash
python3 handoff.py pack project-handoff.zip --root /path/to/your/project --file src/main.py --file pyproject.toml
```

如果当前目录已经存在同名的 ZIP 文件，换个文件名再打包。

## 进阶用法与许可

- 想把测试日志也一并附进交接包：[工作流说明](docs/workflow.zh-CN.md)
- 想直接维护一份固定的交接文件清单：[参数与清单参考](docs/reference.zh-CN.md)
- 开源协议：[MIT](LICENSE)
