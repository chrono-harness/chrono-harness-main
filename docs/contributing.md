# 在 chrono-harness 组织贡献

各仓采用指令库的 Issue 分类、分支命名、PR 标题与关联约定。完整规则、分支正则和示例在[指令库的贡献指南](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)。开始工作时，从负责仓的 `AGENTS.md` 读取该仓选用的规则与检查命令。

## 本仓默认开发流程

本节适用于修改 `chrono-harness-main` 的文档和配置。组件改动从对应仓库的根指南开始。[组件索引](../README.md#开发组件)

1. **定目标。** 确认谁会使用成果、现在遇到什么问题、怎样观察到改动已生效。已有 SPEC 或 Issue 时先核对。需要开 Issue 时，写明现状及证据、实施方案和可观察的验收条件。涉及组件职责或交接变化时，用 ASCII 图标出变更前后的负责方和数据流。
2. **实现并检查。** 从最新 `dev` 建立隔离工作分支。日常改动用 `feature/`，有本仓 Issue 时带编号。规则、门控和稳定性改动先在 `integration/` 分支验证。修改后运行本仓登记的 `mise run harness-check`。[本仓使用说明](../.chrono-harness/USAGE.md)
3. **提交 PR。** 日常 PR 的目标是 `dev`。记录实际检查结果和待验收项，有 Issue 时用 `Refs #编号` 关联，直到落地验收完成。先接通完成事件，再等 GitHub 上本次 PR 的 `check`。收到运行完成事件后，核对它对应当前 PR head，并读取原结果。候选更新后，按新 head 核对。[接收 GitHub 完成事件](project-principles.md#进度怎样让人看明白)
4. **核对落地。** PR 的 `check` 通过后按分支保护合入。用合并事件里的实际合并 SHA 找到 `dev` 的 push 运行，收到完成事件后核对分支、SHA 和原始结果。记录合并提交及检查链接，验收条件都满足后关闭 Issue。事件暂不可用时，保留 PR 的 head、已知的合并 SHA 或运行 ID，待取得原结果再完成验收。[本仓 GitHub Actions](../.github/workflows/harness-check.yml)

```text
Goal / Issue --> Branch --> Local harness-check --> PR to dev
                                                      |
                                                      v
Close Issue <-- Verify dev push check <-- Merge SHA <-- PR check
```

## 事项归属和排期

产品事项在负责仓建立。跨仓目标在入口仓的路线图关联各产品的事项，由各仓交付和验收。网页表单带入所选类别的主标签，CLI 和 API 使用同一套标签。排期使用 GitHub Milestone。路线图用 P0 表示当前故障或交付阻塞，P1 表示缺少的能力，P2 表示依赖上游交付的验收。正文给出阻塞关系。

发布工作流按运行 ID 管理 `release-failure` 事项。同次运行重试成功由工作流关闭，后续版本修复时引用原故障单和成功运行。正文首个运行标记供工作流定位该事项。

## 开发与发行分支

各产品独立维护 `dev` 和 `main`。日常 PR 进入 `dev`。需要集成验收的变更先合入短期 `integration/` 分支，再向 `dev` 提 PR。已验收的正式版本按各仓发布流程晋升到 `main`。各仓分支保护决定必需检查和可用的合并方式。示例仓的长期配置分支各自承担登记的验收用途。

手动晋升正式版前，先读产品仓的 `AGENTS.md`、发布登记和工作流，分别确认启动工作流的 ref、发布器选择预览源码的方式和真实下游的验收要求。chrono-harness-pr 和 chrono-harness-copier 的 `Release` 都从各自的 `dev` 派发，由发布器根据真实下游的验收选定预览标签和源码提交。其他仓（含 fixture）按各自登记选择派发 ref。[chrono-harness-pr 正式发布运行](https://github.com/chrono-harness/chrono-harness-pr/actions/runs/46131895417) · [chrono-harness-copier 正式发布运行](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46132228312)

派发前先查目标版本和预览源码是否已有发布运行。来源相同就接续原运行。若运行因派发 ref 错误而失败，按产品仓登记的 ref 重新派发。

下游用独立工作流验收时，在产品 Issue 里同时链接采用 PR 和验收运行。核对 PR 的实际合并提交、工作流检出的业务提交，以及各平台作业的结果。例如，example 采用 judge-projects v0.1.14 后，工作流从 `92332673fe1b` 读取验收程序，从 `cfcec15163fd` 检出已合入的业务代码，macOS 和 Ubuntu 各执行了正常、两种错误及恢复四组输入。[采用 PR](https://github.com/chrono-harness/chrono-harness-example/pull/653) · [工作流的两个检出](https://github.com/chrono-harness/chrono-harness-example/blob/92332673fe1bf5d101d257fc3d424f0ea50f2001/.github/workflows/portable-full.yml) · [双平台结果](https://github.com/chrono-harness/chrono-harness-example/actions/runs/46219477862)

## 更新组织路线图

跨仓工作优先复用[置顶路线图](https://github.com/chrono-harness/chrono-harness-main/issues/15)中链接的负责事项。子事项开关由 GitHub 自动展示。某个 SPEC 场景取得验收、原有验收失效，或当前优先工作改变时，在同次交付中更新置顶 Issue 正文的进度、日期、当前工作和下一步，并链接负责仓的原始结果。验收数字取自 93 项逐行矩阵。
