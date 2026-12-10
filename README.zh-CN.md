# Resume Check · v0.2 技术预览

[English](README.md) · 简体中文

**交接包里的文件都对得上，不代表上一个 AI 把活干完了。**

Resume Check 是一个 Agent Skill，也可以作为独立的 Python 命令行工具使用。它分别报告文件完整性和交接证据是否满足接收方的验收要求。它不会生成交接文档、执行包内文件、监控会话或上传资料。

## 30 秒试用

需要 Python 3.11 或更新版本。ZIP 演示不需要第三方依赖、Git 或网络。Windows 上可用 `py -3` 代替 `python3`。

```sh
python3 demo_archive.py
```

演示会自己生成一个 ZIP。文件通过了校验，但包内没有足够的证据证明真实浏览器导出已完成，所以结果是 **hold（暂缓）**。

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

## 怎么读结果

输出为 JSON。退出码 `0` 表示所请求的检查通过（未提供策略时只查完整性），`1` 表示暂缓，`2` 表示输入无效或不受支持。

即使声明的证据满足策略，工具也不能证明测试真跑过、任务确实已结束，或批准发布。ZIP 模式不验证 Git 工作区；Git 模式不检查被忽略的文件。摘要也不能识别同时替换了证据和其摘要的人。

## 相关项目

- [agent-handoff](https://github.com/jensvanbellen/agent-handoff)：跨 Agent 的摘要与续跑。
- [agents-handoff](https://github.com/Ryujin-Labs/agents-handoff)：结构化交接、Git 元数据和凭据检查。
- [aga-verify-agent](https://github.com/agakadela/aga-verify-agent)：审查任务完成度与证据。
- [review-evidence-publisher](https://github.com/nick-cobra/review-evidence-publisher) 和 [AgentReceipt](https://github.com/ametel01/agentreceipt)：证据传输或记录与校验。

Resume Check 专注于接收端：由接手的人独立指定验收要求，再离线核对文件与声明的证据。

[MIT 许可证](LICENSE)
