# Resume Check

[English](README.md) · 简体中文 · v0.2 预览

检查 AI 写代码时留下的交接 ZIP。比如，交接笔记写着「网页已经导出了」，但 ZIP 里没有导出的文件。Resume Check 可以告诉你：目前包里有哪些文件能对上清单，以及你要求的结果还缺什么。

## 跑个例子

下载这个仓库，在仓库目录运行：

```powershell
py -3 demo_archive.py
```

用的是 Python 3.11 或更新版本。macOS、Linux 上用 `python3 demo_archive.py`。不用装 Python 包，不用联网。

例子会生成一个 ZIP：里面有一份写着「导出成功」的笔记和一份文件清单，没放导出结果。输出里这两行最有用（省略了其他字段）：

```text
integrity.status = checksums_matched
evidence.status  = hold
```

第一行说笔记和清单对得上；第二行说还不能凭这个 ZIP 确认导出成功。只想检查文件有没有变的话，不用提供验收规则。

## 直接检查 ZIP 交接包

无需解压，也不需要 Git：

```sh
python3 resume-check/scripts/check.py --archive handoff.zip
python3 resume-check/scripts/check.py --archive handoff.zip --policy trusted-policy.json
```

- ZIP 根目录或外层文件夹内必须有且只有一个 `SHA256SUMS.txt`，使用标准 SHA-256 校验行，路径以清单所在目录为基准。除清单自身外，所有文件都必须列出。嵌套压缩包只校验其文件内容，不递归解包。
- `integrity` 会报告缺失、改动或未列入清单的文件。如果接收方另有可信的 ZIP 摘要，可传入 `--expected-archive-sha256`。包内文件与包内清单一致，不代表来源可信。
- 没有传入策略时，`evidence` 是 `not_assessed`（未评估）。如果传入策略但没有通过校验的 `receipts.json`，即使文件完好，证据结论也仍是 `hold`。
- ZIP 模式会拒绝有歧义的清单、重复或不安全的路径、链接和加密条目。上限为 10,000 个条目、512 MiB 声明解压大小、每个元数据文件 1 MiB。

## 对照 Git 工作区和证据目录

此模式还需要 Git。证据目录应已解包，放在被检查的仓库之外；验收策略由交接接收方提供。

```sh
python3 resume-check/scripts/check.py --repo /path/to/project --bundle /path/to/evidence --policy /path/to/trusted-policy.json
python3 demo.py
python3 -m unittest -v
```

策略示例：`{"version":1,"required":{"browser-export":"live"}}`。接受的证据类型为 `live`、`fixture`、`unit`。

证据目录中的 `receipts.json` 包含 `version: 1`、`commit`（完整 Git HEAD）、`pending_jobs`（未报告有待完成任务时用空数组）和 `checks`（以验收项名称为键的对象）。每项提供 `kind`、`result`、`file`（证据目录内的相对路径）和 `sha256`（小写十六进制）；通过时 `result` 必须为 `pass`。完整的合成示例见 [测试](test_resume_check.py)。接收方定义每个验收项的含义。

## 返回值和限制

输出为 JSON。退出码 `0` 表示所请求的检查通过（未提供策略时只查完整性），`1` 表示暂缓，`2` 表示输入无效或不受支持。

即使声明的证据满足策略，工具也不能证明测试真跑过、任务确实已结束，或批准发布。ZIP 模式不验证 Git 工作区；Git 模式不检查被忽略的文件。摘要也不能识别同时替换了证据和其摘要的人。

[MIT 许可证](LICENSE)
