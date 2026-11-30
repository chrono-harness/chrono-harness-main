# 在 chrono-harness 组织贡献

各仓采用指令库的 Issue 分类、分支命名、PR 标题与关联约定。完整规则、分支正则和示例在[指令库的贡献指南](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)。开始工作时，从负责仓的 `AGENTS.md` 读取该仓选用的规则与检查命令。

## 事项归属和排期

产品事项在负责仓建立。跨仓目标在入口仓的路线图关联各产品的事项，由各仓交付和验收。网页表单带入所选类别的主标签，CLI 和 API 使用同一套标签。排期使用 GitHub Milestone。路线图用 P0 表示当前故障或交付阻塞，P1 表示缺少的能力，P2 表示依赖上游交付的验收。正文给出阻塞关系。

发布工作流按运行 ID 管理 `release-failure` 事项。同次运行重试成功由工作流关闭，后续版本修复时引用原故障单和成功运行。正文首个运行标记供工作流定位该事项。

新功能、工程任务和路线图使用「提出改进」表单，缺陷修复使用「报告缺陷」表单。研发 Issue 正文必须为每个可观察的验收结果写一行 `- [ ]` 任务项，至少一项。通过 CLI 或 API 创建时也使用相同格式。逐项取得验收结果后，在正文勾选对应项。跨仓路线图的每一项可以链接负责仓的 Issue 或验收结果。

## 开发与发行分支

新增、修改或退役公开行为时，在实现 PR 中同步修改负责仓的 `spec/catalog.json`。沿用原条款 ID，登记发生变化的前置条件、可观察的验收和该产品的目标版本。实现进入发行后，以公开 Release 标签所指提交的登记为准。需要更新跨仓视图时，向入口仓提交对应产品的新固定引用，检查完整依赖图。[条款与索引](../spec/graph.md) · [版本选择、预览和正式交付](../spec/versions.md)

各产品独立维护 `dev` 和 `main`。日常 PR 进入 `dev`。需要集成验收的变更先合入短期 `integration/` 分支，再向 `dev` 提 PR。已验收的正式版本按各仓发布流程晋升到 `main`。各仓分支保护决定必需检查和可用的合并方式。示例仓的长期配置分支各自承担登记的验收用途。

手动晋升正式版前，先读产品仓的 `AGENTS.md`、发布登记和工作流，分别确认启动工作流的 ref、发布器选择预览源码的方式和真实下游的验收要求。chrono-harness-pr 和 chrono-harness-copier 的 `Release` 都从各自的 `dev` 派发，由发布器根据真实下游的验收选定预览标签和源码提交。其他仓（含 fixture）按各自登记选择派发 ref。[chrono-harness-pr 正式发布运行](https://github.com/chrono-harness/chrono-harness-pr/actions/runs/46131895417) · [chrono-harness-copier 正式发布运行](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46132228312)

派发前先查目标版本和预览源码是否已有发布运行。来源相同就接续原运行。若运行因派发 ref 错误而失败，按产品仓登记的 ref 重新派发。

下游用独立工作流验收时，在产品 Issue 里同时链接采用 PR 和验收运行。核对 PR 的实际合并提交、工作流检出的业务提交，以及各平台作业的结果。例如，example 采用 judge-projects v0.1.14 后，工作流从 `92332673fe1b` 读取验收程序，从 `cfcec15163fd` 检出已合入的业务代码，macOS 和 Ubuntu 各执行了正常、两种错误及恢复四组输入。[采用 PR](https://github.com/chrono-harness/chrono-harness-example/pull/653) · [工作流的两个检出](https://github.com/chrono-harness/chrono-harness-example/blob/92332673fe1bf5d101d257fc3d424f0ea50f2001/.github/workflows/portable-full.yml) · [双平台结果](https://github.com/chrono-harness/chrono-harness-example/actions/runs/46219477862)

## 更新组织路线图

跨仓工作优先复用[置顶路线图](https://github.com/chrono-harness/chrono-harness-main/issues/15)中链接的负责事项。子事项开关由 GitHub 自动展示。某项能力取得验收、原有验收失效或当前优先工作改变时，在同次交付中更新路线图，列出产品能力 ID、实际检查的范围、日期和负责仓的原始结果。维护者从[产品 SPEC 协议](../spec/graph.md)找到当前行为及验收条件，从产品发行记录核对交付版本。
