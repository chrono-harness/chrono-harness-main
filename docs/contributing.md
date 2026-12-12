# 在 chrono-harness 组织贡献

开始工作时，从负责仓的 `AGENTS.md` 读取该仓选用的规则与检查命令。Issue 分类、工作分支正则、提交与 PR 标题的写法由指令库维护。[共用贡献约定](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)

## 事项归属和排期

产品事项在负责仓建立。跨仓目标在入口仓的路线图关联各产品的事项，由各仓交付和验收。网页表单带入所选类别的主标签，CLI 和 API 使用同一套标签。排期使用 GitHub Milestone。路线图用 P0 表示当前故障或交付阻塞，P1 表示缺少的能力，P2 表示依赖上游交付的验收。正文给出阻塞关系。

发布工作流按运行 ID 管理 `release-failure` 事项。同次运行重试成功由工作流关闭，后续版本修复时引用原故障单和成功运行。正文首个运行标记供工作流定位该事项。

新功能、工程任务和路线图使用「提出改进」表单，缺陷修复使用「报告缺陷」表单。研发 Issue 正文必须为每个可观察的验收结果写一行 `- [ ]` 任务项，至少一项。通过 CLI 或 API 创建时也使用相同格式。逐项取得验收结果后，在正文勾选对应项。跨仓路线图的每一项可以链接负责仓的 Issue 或验收结果。

### 怎样用 ASCII 图解释一次交接

写文档、Issue 或 PR 时，先挑读者要回答的问题。想知道「改哪个仓」，画关系或架构，标出谁维护配置、谁产生文件、谁读取它。想知道「升级后哪一步变了」，沿同一个输入并列画出改动前后的路径，标出行为发生变化的位置。想知道「失败后谁接手」，画流程，在分支上写触发条件，在末端写读者能观察到的结果。选能回答问题的画法即可，简单的改动可以直接用文字说明。

例如，读者想判断一份成本报告能否用于当前 PR。沿图应能找到改动文件的基线与候选提交、同时读取两份报告的判官，以及沿用旧报告时的报错位置。图旁链接相应的版本、工作流或验收记录，方便读者核对箭头上的文件和条件。[README 中的文件变更与判官报告](../README.md#文件变更与判官报告)

## 开发与发行分支

新增、修改或退役公开行为时，在实现 PR 中同步修改负责仓的 `spec/catalog.json`。沿用原条款 ID，登记发生变化的前置条件、可观察的验收和该产品的目标版本。实现进入发行后，以公开 Release 标签所指提交的登记为准。需要更新跨仓视图时，向入口仓提交对应产品的新固定引用，检查完整依赖图。[条款与索引](../spec/graph.md) · [版本选择、预览和正式交付](../spec/versions.md)

各产品沿用 Gitflow 的两个长期分支，开发分支名为 `dev`，正式发行分支名为 `main`。各仓独立选版，组合版另有版本号，发行附件 `selection.json` 固定本次组合使用的组件版本。[Gitflow 原始分支模型](https://nvie.com/posts/a-successful-git-branching-model/) · [产品版本政策](https://github.com/chrono-harness/chrono-harness-host-release/blob/dev/spec/catalog.json)

| 来源 | 何时发布 | Git 标签 | GitHub Release |
| --- | --- | --- | --- |
| `dev` | 合入开发分支并通过负责仓登记的检查，选定该提交做测试版 | `vX.Y.Z-alpha.N`，N 由发布流程分配，同一目标版本的后续预览递增 | 公开预发行，勾选 **Pre-release** |
| `main` | 预览通过登记的下游验收，将同一固定提交晋升到正式分支 | `vX.Y.Z`，沿用已验收预览的版本核心 | 公开正式发行，清除 **Pre-release** |

**怎样选 X.Y.Z。** 按 SemVer 2.0.0，以该产品上一个正式版的公共接口为基准。例如从 `1.4.2` 出发，兼容修复用 `1.4.3`，兼容新增或弃用公开功能用 `1.5.0`，不兼容变更用 `2.0.0`。多项变更一起发时取影响最大的一项。`0.x` 产品按本仓计划选版，并为接口变化说明受影响的用户、替代方案和迁移步骤。[语义化版本 2.0.0](https://semver.org/lang/zh-CN/) · [产品版本与规格记录](../spec/versions.md)

**从 Issue 到发布。** 从最新 `dev` 开短期分支。单项功能、修复和文档用 `feature/`，规则、门控及稳定性验证用 `integration/`。例如 Issue #42 的修复可以用 `feature/42-report-pr-conflicts`，提交与 PR 标题写 `fix(pr): 冲突时立即结束等待`。在 PR 正文关联 Issue，运行负责仓的登记检查（本入口仓为 `mise run harness-check`），向 `dev` 提 PR。收到完成事件后核对落地 SHA 和 push 检查，再按上表发布。紧急修复同样要核对候选内的变更范围。下游验收失败时，修复进入 `dev`，使用新的预发行号重新验收。已公开版本的标签和资产保留原样，正式版出错时用新版本交付修复。[提交和 PR 的完整命名约定](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md#pr-和交付)

手动晋升正式版前，先读产品仓的 `AGENTS.md`、发布登记和工作流，分别确认启动工作流的 ref、发布器选择预览源码的方式和真实下游的验收要求。chrono-harness-pr 和 chrono-harness-copier 的 `Release` 都从各自的 `dev` 派发，由发布器根据真实下游的验收选定预览标签和源码提交。其他仓（含 fixture）按各自登记选择派发 ref。[chrono-harness-pr 正式发布运行](https://github.com/chrono-harness/chrono-harness-pr/actions/runs/46131895417) · [chrono-harness-copier 正式发布运行](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46132228312)

派发前先查目标版本和预览源码是否已有发布运行。来源相同就接续原运行。若运行因派发 ref 错误而失败，按产品仓登记的 ref 重新派发。

使用标签触发发布的组件（例如 instructions）在工作流中检出标签提交，调用 `chrono-host-release check-pushed-tag`。公开组合版前，在入口仓的发布检出中也可用同一判官。先取回当前 `origin/dev`、`origin/main` 和本次标签，检出该标签，再运行 `mise exec -- chrono-host-release check-pushed-tag "$tag"`。测试版提交必须在开发分支历史中，正式版提交必须等于此时的 `origin/main`。拒绝时按诊断修正发布来源，再继续该仓的发布步骤。[组件的标签发布入口](https://github.com/chrono-harness/chrono-harness-instructions/blob/v0.1.14/.github/workflows/release.yml) · [判官实现](https://github.com/chrono-harness/chrono-harness-host-release/blob/v0.1.0-alpha.24/crates/host-release/src/identity.rs)

下游用独立工作流验收时，在产品 Issue 里同时链接采用 PR 和验收运行。核对 PR 的实际合并提交、工作流检出的业务提交，以及各平台作业的结果。例如，example 采用 judge-projects v0.1.14 后，工作流从 `92332673fe1b` 读取验收程序，从 `cfcec15163fd` 检出已合入的业务代码，macOS 和 Ubuntu 各执行了正常、两种错误及恢复四组输入。[采用 PR](https://github.com/chrono-harness/chrono-harness-example/pull/653) · [工作流的两个检出](https://github.com/chrono-harness/chrono-harness-example/blob/92332673fe1bf5d101d257fc3d424f0ea50f2001/.github/workflows/portable-full.yml) · [双平台结果](https://github.com/chrono-harness/chrono-harness-example/actions/runs/46219477862)

### 核对一次组合版晋升

在本仓检出中，用 Git 和已登录的 GitHub CLI 核对组合版 `v1.1.0`。将下面两个标签换成另一对已发布标签，也可复核相应的组合版。

```sh
preview=v1.1.0-alpha.1
stable=v1.1.0
git fetch origin refs/heads/dev:refs/remotes/origin/dev refs/heads/main:refs/remotes/origin/main tag "$preview" tag "$stable"
git rev-parse "$preview^{commit}" "$stable^{commit}"
git merge-base --is-ancestor "$preview^{commit}" origin/dev
git merge-base --is-ancestor "$stable^{commit}" origin/main
for tag in "$preview" "$stable"; do
  gh release view "$tag" --json tagName,isDraft,isPrerelease,assets \
    --jq '{tagName,isDraft,isPrerelease,selection:[.assets[]|select(.name=="selection.json")|.digest]}'
done
```

两个标签都应解析为同一提交，两条祖先检查应分别退出 0。两个 Release 的 `isDraft` 均为 `false`，`isPrerelease` 依次为 `true` 和 `false`，各含一份摘要相同的安装清单。组合版 `v1.1.0` 两次解析均为 `27daacdae4ec41a0afcc1645979f848fc619036c`。[组合预览](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0-alpha.1) · [组合正式版和双平台验收](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0)

### 首次接入检查后怎样复核跨版本删除

从未登记的版本直接晋升时，先核对旧版是否有 `.chrono-harness/ci/check.json`。缺少登记且范围内又删除过文件时，不能把 `adoption_base` 改成旧标签来代替被删文件的登记。按首次接入提交分段，保留接入前各次落地检查、首次登记的原始报告，以及从该登记到候选的检查结果。

例如，`v1.2.0` 没有登记，后来迁出的 SPEC 工作流和五个 Python 文件在 [#122](https://github.com/chrono-harness/chrono-harness-main/pull/122) 有过登记。[首次接入检查](https://github.com/chrono-harness/chrono-harness-main/actions/runs/47005300066) 使用当时的开发分支基线。复核后续删除时，在包含候选的分支上派发已登记的 Harness check，给出首次登记和候选的完整提交。

```sh
gh workflow run harness-check.yml --ref dev \
  -f base=1563c9845c08e31608889761e3d785e963211baf \
  -f candidate=91b1a2ddf15bf107e4759a9cc76919ba7bab23e9 \
  -f initial=false
```

在[这次复验](https://github.com/chrono-harness/chrono-harness-main/actions/runs/48973444119)的 `check.json` 中核对 `request.base`、`request.candidate` 与 `response.status`。这份报告只覆盖所列区间。后续已有登记的两个端点继续按实际推送的前后提交检查。

## 更新组织路线图

跨仓工作优先复用[置顶路线图](https://github.com/chrono-harness/chrono-harness-main/issues/15)中链接的负责事项。子事项开关由 GitHub 自动展示。某项能力取得验收、原有验收失效或当前优先工作改变时，在同次交付中更新路线图，列出产品能力 ID、实际检查的范围、日期和负责仓的原始结果。维护者从[产品 SPEC 协议](../spec/graph.md)找到当前行为及验收条件，从产品发行记录核对交付版本。
