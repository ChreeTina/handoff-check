# Handoff Check

[English](README.md)

写代码写到一半换另一个 AI 接手时，把需要交接的文件挑出来打成 ZIP；接手的 AI 用同一个脚本核对收到的包，确认文件没缺没乱。不用装第三方依赖。

## 打包和检查

在 Handoff Check 仓库目录运行：

```bash
python3 handoff.py pack handoff.zip --file README.md
python3 handoff.py verify handoff.zip
```

要求 Python 3.11 及以上版本。如果你在用 Windows，把命令里的 `python3` 换成 `py -3` 就行。

## 指定项目目录

通过 `--root` 指定你的项目目录，要带走哪些文件就多写几个 `--file`：

```bash
python3 handoff.py pack project-handoff.zip --root /path/to/your/project --file src/main.py --file pyproject.toml
```

如果当前目录已经存在同名的 ZIP 文件，换个文件名再打包。

## 文件清单和测试日志

- [附上测试日志](docs/workflow.zh-CN.md)
- [用文件清单打包](docs/reference.zh-CN.md#用文件清单打包)：把文件路径写进文本文件，每行一个，不用重复写 `--file`。

[MIT 许可证](LICENSE)
